from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.ids import new_id,parse_utc,add_seconds
from konductor.contracts.errors import KonductorError,ErrorCode,require
from konductor.contracts.states import terminal
from konductor.domain.models import StepLease
from konductor.kernel.journal import event,get_run,set_status,owner_run
from konductor.kernel import reservations
from konductor.kernel.transitions import change

def _conditions(tasks,task):
    ids={t["node_id"]:t for t in tasks};deps=loads(task["depends"])
    return all(ids[d]["status"] in {"COMPLETED","SUPERSEDED"} or (ids[d]["status"] in {"FAILED","CANCELLED"} and not ids[d]["required"]) for d in deps)

def refresh_ready(tx,tenant,run_id):
    rows=tx.all("SELECT * FROM tasks WHERE tenant=? AND run_id=? ORDER BY node_id",(tenant,run_id))
    # Cascade non-selected branch nodes; never execute a guard as code.
    changed=True
    while changed:
        changed=False
        by={t["node_id"]:t for t in rows}
        for t in rows:
            if t["status"]!="PLANNED" or not _conditions(rows,t):continue
            guard=loads(t["config"]).get("when")
            target="READY"
            if guard:
                gate=by[guard["decision"]]
                outcome=loads(gate["output"] or "{}")
                if gate["status"]=="SUPERSEDED" or outcome.get("route")!=guard["route"]:target="SUPERSEDED"
            change(tx,tenant,run_id,"task",t["task_id"],target)
            t["status"]=target;changed=True

def request_quantities(kind,config):
    base={"task_count":1,"wall_ms":1000}
    if kind in {"ANALYZE","MODEL","AGENT"}:
        iterations=config.get("iterations",3) if kind=="AGENT" else 1
        base.update(model_calls=iterations,model_input_tokens=config.get("input_tokens",5000)*iterations,model_output_tokens=config.get("max_output_tokens",500)*iterations,wall_ms=5000*iterations)
        base["cost_micros"]=config.get("cost_limit_micros",0)
        if kind=="AGENT":base["storage_bytes"]=config.get("proposal_bytes",1000000)
    if kind in {"EXPORT","TOOL"}:base.update(tool_calls=1,wall_ms=5000)
    if kind=="SUBWORKFLOW":
        base.update(config["child_budget"])
        base["task_count"]+=1;base["wall_ms"]+=5000
        # depth and fanout are structural limits, not consumable quantities
        base["max_depth"]=0;base["max_fanout"]=0
    if kind in {"FINALIZE","FINALIZER"}:base.update(storage_bytes=config.get("max_report_bytes",1000000),wall_ms=5000)
    return base
class Scheduler:
    def __init__(self,store,clock,lease_seconds=60,quotas=None):self.store=store;self.clock=clock;self.lease_seconds=lease_seconds;self.quotas=quotas
    def claim(self,p,run_id,worker="local-worker"):
        p.check("CONTROL")
        tenant=p.tenant_id;now=self.clock.now()
        with self.store.transaction() as tx:
            run=owner_run(tx,p,run_id)
            require(run["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"scheduler owner required")
            if run["status"] not in {"READY","RUNNING"}:return None
            if self.quotas and not self.quotas.allow_attempt(tx,tenant,run_id):return None
            if parse_utc(run["deadline"])<=parse_utc(now):
                set_status(tx,tenant,run_id,"FAILED",now=now)
                event(tx,tenant,run_id,"RunFailed",{"code":"DEADLINE_EXCEEDED"},now);return None
            refresh_ready(tx,tenant,run_id)
            # Serialize batches, but allow independent tasks in the same wave to be claimed concurrently.
            wave=run["wave"]
            outstanding=tx.one("SELECT task_id FROM tasks WHERE tenant=? AND run_id=? AND wave=? AND status IN ('READY','RUNNING','RESULT_RECORDED') LIMIT 1",(tenant,run_id,wave)) if wave else None
            if not outstanding:
                tasks=tx.all("SELECT * FROM tasks WHERE tenant=? AND run_id=? AND status='READY' ORDER BY node_id",(tenant,run_id))
                if not tasks:return None
                limits=tx.all("SELECT * FROM budgets WHERE tenant=? AND run_id=?",(tenant,run_id))
                remaining={b["unit"]:b["limit_value"]-b["used"]-b["reserved"]-b["uncertain"] for b in limits}
                maxfan=remaining["max_fanout"]
                # Select only a jointly affordable wave. Other independent tasks remain READY
                # for a later barrier, after actual usage has released reservation headroom.
                selected=[]
                for t in tasks:
                    if len(selected)>=maxfan:break
                    request=request_quantities(t["kind"],loads(t["config"]))
                    if all(n<=remaining[u] for u,n in request.items()):
                        selected.append(t)
                        for u,n in request.items():remaining[u]-=n
                if not selected:
                    from konductor.kernel.transitions import bulk
                    bulk(tx,tenant,run_id,"task",("READY","PLANNED","RETRY_WAIT","WAITING"),"FAILED",now=now)
                    set_status(tx,tenant,run_id,"FAILED",now=now)
                    event(tx,tenant,run_id,"RunFailed",{"code":"BUDGET_EXHAUSTED","unit":"wave_reservation"},now)
                    return None
                wave+=1;tx.execute("UPDATE runs SET wave=? WHERE tenant=? AND run_id=?",(wave,tenant,run_id))
                for t in selected:tx.execute("UPDATE tasks SET wave=? WHERE tenant=? AND run_id=? AND task_id=?",(wave,tenant,run_id,t["task_id"]))
            task=tx.one("SELECT * FROM tasks WHERE tenant=? AND run_id=? AND wave=? AND status='READY' ORDER BY node_id LIMIT 1",(tenant,run_id,wave))
            if not task:return None
            config=loads(task["config"])
            try:rid=reservations.reserve(tx,tenant,run_id,request_quantities(task["kind"],config))
            except KonductorError as exc:
                if exc.code!=ErrorCode.BUDGET_EXHAUSTED:raise
                set_status(tx,tenant,run_id,"FAILED",now=now);event(tx,tenant,run_id,"RunFailed",{"code":str(exc.code),"unit":exc.message},now);return None
            fence=task["fence"]+1;attempt_id=new_id("attempt")
            change(tx,tenant,run_id,"task",task["task_id"],"RUNNING",extra={"tries":task["tries"]+1,"fence":fence},now=now)
            tx.execute("INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(tenant,run_id,attempt_id,task["task_id"],fence,run["generation"],wave,run["sequence"],min(run["deadline"],add_seconds(now,self.lease_seconds)),worker,"STARTED",rid))
            if run["status"]=="READY":set_status(tx,tenant,run_id,"RUNNING",now=now)
            event(tx,tenant,run_id,"AttemptStarted",{"task_id":task["task_id"],"attempt_id":attempt_id,"fence":fence,"wave":wave},now)
            return StepLease(tenant,run_id,task["task_id"],task["node_id"],attempt_id,fence,run["generation"],run["sequence"],run["deadline"],rid,{**config,"kind":task["kind"]})
    def renew(self,p,lease):
        p.check("CONTROL")
        require(lease.tenant_id==p.tenant_id,ErrorCode.UNAUTHORIZED,"lease tenant differs")
        with self.store.transaction() as tx:
            run=owner_run(tx,p,lease.run_id)
            a=tx.must("SELECT * FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
            require(run["owner"]==p.principal_id and a["run_id"]==lease.run_id and a["task_id"]==lease.task_id and a["reservation_id"]==lease.resource_reservation_id and a["generation"]==lease.generation and run["status"]=="RUNNING" and a["status"]=="STARTED" and a["fence"]==lease.fence and run["generation"]==lease.generation and parse_utc(a["lease_until"])>parse_utc(self.clock.now()),ErrorCode.STALE_FENCE,"lease unavailable")
            tx.execute("UPDATE attempts SET lease_until=? WHERE tenant=? AND attempt_id=?",(min(run["deadline"],add_seconds(self.clock.now(),self.lease_seconds)),p.tenant_id,lease.attempt_id))
