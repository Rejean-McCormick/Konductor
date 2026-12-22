from dataclasses import asdict
from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.ids import parse_utc
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.kernel.journal import get_run,owner_run,set_status,event
from konductor.kernel.reducer import reduce_writes
from konductor.domain.channels import Channels
from konductor.workflow.registry import from_record
from konductor.kernel.transitions import change
from konductor.kernel import reservations
from konductor.kernel.scheduler import refresh_ready
from konductor.contracts.states import terminal

class Committer:
    def __init__(self,store,clock,artifacts=None):self.store=store;self.clock=clock;self.artifacts=artifacts
    def pending(self,p,lease,result):
        p.check("CONTROL")
        require(lease.tenant_id==p.tenant_id,ErrorCode.UNAUTHORIZED,"lease tenant differs")
        raw=asdict(result);h=digest(raw);now=self.clock.now()
        with self.store.transaction() as tx:
            run=owner_run(tx,p,lease.run_id)
            require(run["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"lease owner required")
            a=tx.must("SELECT * FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
            t=tx.must("SELECT * FROM tasks WHERE tenant=? AND run_id=? AND task_id=?",(p.tenant_id,lease.run_id,lease.task_id))
            require(a["run_id"]==lease.run_id and a["task_id"]==lease.task_id and a["reservation_id"]==lease.resource_reservation_id and a["generation"]==lease.generation and t["node_id"]==lease.node_id and t["status"]=="RUNNING" and run["status"]=="RUNNING" and run["generation"]==lease.generation and a["fence"]==lease.fence and t["fence"]==lease.fence and a["status"] in {"STARTED","RESULT_RECORDED"} and parse_utc(a["lease_until"])>parse_utc(now),ErrorCode.STALE_FENCE,"attempt expired/stale")
            old=tx.one("SELECT digest FROM pending_writes WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
            if old:require(old["digest"]==h,ErrorCode.CONFLICT,"pending result changed")
            else:tx.execute("INSERT INTO pending_writes VALUES(?,?,?,?,?,?)",(p.tenant_id,lease.attempt_id,lease.run_id,lease.task_id,dumps(raw),h))
            change(tx,p.tenant_id,lease.run_id,"attempt",lease.attempt_id,"RESULT_RECORDED",now=now)
            # Task remains RUNNING: pending results aren't committed state.
        return h
    def barrier(self,p,run_id):
        p.check("CONTROL")
        tenant=p.tenant_id;now=self.clock.now()
        with self.store.transaction() as tx:
            run=owner_run(tx,p,run_id)
            require(run["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"barrier owner required")
            if run["status"]!="RUNNING":return False
            tasks=tx.all("SELECT * FROM tasks WHERE tenant=? AND run_id=? AND wave=? ORDER BY node_id",(tenant,run_id,run["wave"]))
            active=[t for t in tasks if t["status"] in {"READY","RUNNING"}]
            if not active:return False
            rows=[]
            for t in active:
                if t["status"]!="RUNNING":return False
                a=tx.one("SELECT a.*,w.result,w.digest FROM attempts a JOIN pending_writes w ON w.tenant=a.tenant AND w.attempt_id=a.attempt_id WHERE a.tenant=? AND a.run_id=? AND a.task_id=? AND a.fence=? AND a.status='RESULT_RECORDED'",(tenant,run_id,t["task_id"],t["fence"]))
                if not a:return False
                require(a["generation"]==run["generation"] and a["fence"]==t["fence"],ErrorCode.STALE_FENCE,"barrier stale")
                r=loads(a["result"]);require(digest(r)==a["digest"],ErrorCode.INTEGRITY_VIOLATION,"pending result altered")
                rows.append((t,a,r))
            data=loads(run["data"]);channels=data.get("channels",{});all_writes=[]
            for t,a,r in rows:
                if not r["failure"] and not r["interrupt"]:
                    for w in r["writes"]:
                        require(w.get("producer")==t["node_id"],ErrorCode.UNAUTHORIZED,"writer identity mismatch")
                        all_writes.append(w)
            latest=tx.must("SELECT record FROM plans WHERE tenant=? AND run_id=? ORDER BY revision DESC LIMIT 1",(tenant,run_id))
            channels=Channels(from_record(loads(latest["record"]))).checked_reduce(tx,tenant,run_id,channels,all_writes);data["channels"]=channels
            waiting=[];hard_failure=False;plan_additions=[]
            for t,a,r in rows:
                reservations.settle(tx,tenant,a["reservation_id"],r.get("used",{}),r.get("uncertain",{}))
                for item in r.get("proposals",[]):
                    from konductor.agent.proposals import interpret,persist
                    proposal=item["proposal"];payload=loads(self.artifacts.get(p,proposal["payload_ref"]))
                    decision=interpret(proposal,payload,loads(t["config"]),t["node_id"])
                    require(decision==item["decision"],ErrorCode.CONFLICT,"proposal decision differs")
                    persist(tx,p,run_id,t["task_id"],proposal,decision)
                    if decision["kind"]=="PLAN_DELTA" and not r["failure"] and not r["interrupt"]:plan_additions.extend(decision["nodes"])
                if r["interrupt"]:
                    from konductor.kernel.interrupts import persist
                    new="WAITING";iid=persist(tx,tenant,run,t,r)
                    waiting.append({"node":t["node_id"],"kind":r["interrupt"],"interrupt_id":iid})
                elif r["failure"]:
                    from konductor.kernel.retries import enqueue
                    if enqueue(tx,tenant,run_id,t,r,now):new="RETRY_WAIT"
                    else:new="FAILED";hard_failure=hard_failure or bool(t["required"])
                else:new="COMPLETED"
                change(tx,tenant,run_id,"task",t["task_id"],new,extra={"output":dumps(r["output"])},now=now)
                change(tx,tenant,run_id,"attempt",a["attempt_id"],"COMMITTED",now=now)
                if r["evidence"] and not r["failure"] and not r["interrupt"]:
                    existing=data.setdefault("evidence",[])
                    existing.extend(e for e in r["evidence"] if e not in existing)
                data.setdefault("results",{})[t["node_id"]]={"status":new,"output":r["output"],"failure":r["failure"]}
            tx.execute("UPDATE runs SET data=? WHERE tenant=? AND run_id=?",(dumps(data),tenant,run_id))
            overrun=tx.one("SELECT unit FROM budgets WHERE tenant=? AND run_id=? AND used+reserved+uncertain>limit_value LIMIT 1",(tenant,run_id))
            if overrun:
                hard_failure=True
                data.setdefault("limitations",[]).append("BUDGET_OVERRUN:"+overrun["unit"])
                tx.execute("UPDATE runs SET data=? WHERE tenant=? AND run_id=?",(dumps(data),tenant,run_id))
            if hard_failure:
                set_status(tx,tenant,run_id,"FAILED",now=now);kind="RunFailed"
            elif waiting:
                set_status(tx,tenant,run_id,"WAITING",now=now);kind="RunWaiting"
            else:
                if plan_additions:
                    from konductor.kernel.plan_service import extend_plan_tx
                    from konductor.domain.models import Node
                    additions=[Node(n["id"],n["kind"],tuple(n["depends"]),config=n["config"]) for n in plan_additions]
                    tx.execute("SAVEPOINT plan_delta")
                    try:
                        extend_plan_tx(tx,p,run_id,additions,self.clock,expected_sequence=get_run(tx,tenant,run_id)["sequence"],from_barrier=True)
                    except KonductorError as exc:
                        tx.execute("ROLLBACK TO SAVEPOINT plan_delta")
                        data.setdefault("limitations",[]).append("PLAN_DELTA_REJECTED:"+exc.code.value)
                        tx.execute("UPDATE runs SET data=? WHERE tenant=? AND run_id=?",(dumps(data),tenant,run_id))
                        event(tx,tenant,run_id,"PlanRejected",{"reason":exc.code.value},now)
                    finally:tx.execute("RELEASE SAVEPOINT plan_delta")
                refresh_ready(tx,tenant,run_id)
                tasks2=tx.all("SELECT * FROM tasks WHERE tenant=? AND run_id=?",(tenant,run_id))
                if any(t["status"]=="WAITING" for t in tasks2):
                    set_status(tx,tenant,run_id,"WAITING",now=now);kind="RunWaiting"
                elif all(t["status"] in {"COMPLETED","FAILED","CANCELLED","SUPERSEDED"} for t in tasks2):
                    final=next((loads(t["output"] or "{}") for t in tasks2 if t["kind"] in {"FINALIZE","FINALIZER"}),{})
                    verdict=final.get("verdict",{}).get("decision")
                    effects=tx.all("SELECT status FROM effect_intents WHERE tenant=? AND run_id=?",(tenant,run_id))
                    required_failed=any(t["required"] and t["status"] not in {"COMPLETED","SUPERSEDED"} for t in tasks2)
                    optional_failed=any(not t["required"] and t["status"] not in {"COMPLETED","SUPERSEDED"} for t in tasks2)
                    unresolved=any(e["status"] in {"UNKNOWN","DISPATCHED","RECORDED","AUTHORIZED"} for e in effects)
                    allow_partial=loads(run["manifest"])["workflow"].get("allow_partial",False)
                    if verdict=="ACCEPT" and not required_failed and not unresolved and not optional_failed:
                        status="SUCCEEDED"
                    elif verdict=="ACCEPT" and not required_failed and not unresolved and allow_partial:
                        status="PARTIAL"
                    else:status="FAILED"
                    set_status(tx,tenant,run_id,status,now=now);kind={"SUCCEEDED":"RunSucceeded","PARTIAL":"RunPartial","FAILED":"RunFailed"}[status]
                else:
                    set_status(tx,tenant,run_id,"READY",now=now);kind="StateCommitted"
            event(tx,tenant,run_id,kind,{"wave":run["wave"],"tasks":[t["node_id"] for t,_,_ in rows],"waiting":waiting},now)
            return True
