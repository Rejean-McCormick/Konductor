from __future__ import annotations
from dataclasses import asdict,replace
from konductor import __version__
from konductor.contracts.abi import validate
from konductor.contracts.budgets import default_budget
from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.errors import require,KonductorError,ErrorCode
from konductor.contracts.ids import new_id,ref,parse_utc,add_seconds
from konductor.contracts.states import terminal
from konductor.domain.models import StepResult
from konductor.kernel.journal import owner_run,get_run,event,set_status,snapshot,replay
from konductor.kernel import reservations
from konductor.kernel.scheduler import Scheduler,refresh_ready
from konductor.kernel.commit import Committer
from konductor.kernel.recovery import recover
from konductor.workflow.registry import compile_workflow,from_record
from konductor.hands.approval_gate import list_approvals
from konductor.memory.retention import assert_history_available

class Kernel:
    def __init__(self,store,registry,artifacts,policy,hands,executor,clock,lease_seconds=60,quotas=None):
        self.store=store;self.registry=registry;self.artifacts=artifacts;self.policy=policy;self.hands=hands;self.executor=executor;self.clock=clock;self.quotas=quotas
        self.scheduler=Scheduler(store,clock,lease_seconds,quotas=quotas);self.committer=Committer(store,clock,artifacts)
    def _dedup(self,tx,p,cmd):
        existing=tx.one("SELECT digest,ack FROM commands WHERE tenant=? AND principal=? AND command_id=?",(p.tenant_id,p.principal_id,cmd["command_id"]))
        if not existing:return None
        require(existing["digest"]==digest(cmd),ErrorCode.CONFLICT,"command digest differs")
        ack=loads(existing["ack"])
        if ack.get("run_id"):owner_run(tx,p,ack["run_id"])
        return {**ack,"duplicate":True}
    def _ack(self,tx,p,cmd,ack):
        from konductor.contracts.records import command_envelope,put
        env=command_envelope(p,cmd,self.clock.now())
        put(tx,p,"command",cmd["command_id"],env,run_id=ack.get("run_id"),schema="CommandEnvelope")
        tx.execute("INSERT INTO commands VALUES(?,?,?,?,?)",(p.tenant_id,p.principal_id,cmd["command_id"],digest(cmd),dumps(ack)))
        return ack
    def _admission(self,p,mission):
        p.check("SUBMIT");validate("MissionRequest",mission)
        now=self.clock.now();require(parse_utc(mission["deadline"])>parse_utc(now),ErrorCode.DEADLINE_EXCEEDED,"mission deadline")
        from konductor.workflow.router import choose_workflow
        wr=mission.get("workflow_ref") or ref("workflow",choose_workflow(mission,registry=self.registry)["workflow"])
        workflow=self.registry.get(wr["id"],wr["version"]);compiled=compile_workflow(workflow)
        require(not wr.get("digest") or wr["digest"]==compiled["digest"],ErrorCode.CONFLICT,"workflow digest")
        require(mission["acceptance_ref"]["id"]=="audit-local",ErrorCode.INVALID_CONTRACT,"only audit-local acceptance is registered")
        require(len(mission["input_refs"])<=64,ErrorCode.BUDGET_EXHAUSTED,"too many sources")
        for r in mission["input_refs"]:
            require(r["kind"]=="artifact",ErrorCode.INVALID_CONTRACT,"inputs must be artifacts")
            self.artifacts.metadata(p,r)
        allowed=self.policy.decide(p,"SUBMIT","local",{"workflow":wr["id"]})
        require(allowed["decision"]=="ALLOW",ErrorCode.UNAUTHORIZED,"admission denied")
        requested={r["id"] for r in mission["requested_capabilities"]}
        require(requested<={"audit-docs","fake-export","deterministic","model-egress","sandbox-exec"},ErrorCode.UNAUTHORIZED,"capability unavailable")
        if "model-egress" in requested:require(p.has("MODEL_EGRESS"),ErrorCode.UNAUTHORIZED,"egress capability denied")
        for n in workflow.nodes:
            if n.kind in {"ANALYZE","MODEL","AGENT"}:
                require("audit-docs" in requested,ErrorCode.UNAUTHORIZED,"cognitive capability not requested")
                if n.config.get("provider_id","fake-local") not in {"fake-local","auto"}:
                    require("model-egress" in requested,ErrorCode.UNAUTHORIZED,"remote model capability not requested")
            if n.kind in {"EXPORT","TOOL"}:
                tool=self.hands.registry.get(n.config.get("tool","fake-export"))
                require(tool.capability in requested and p.has(tool.action) and tool.target in p.destinations,ErrorCode.UNAUTHORIZED,"tool capability not requested/allowed")
        from konductor.kernel.planner import validate_bounds
        from konductor.kernel.subruns import check_child
        validate_bounds(workflow,mission["requested_budget"])
        for n in workflow.nodes:
            if n.kind=="SUBWORKFLOW":check_child(self.registry,n,mission["requested_budget"])
        return workflow,compiled
    def _create_tx(self,tx,p,mission,workflow,compiled,parent=None,branch_state=None,mode=None):
        now=self.clock.now();tenant=p.tenant_id;rid=new_id("run");thread=new_id("thread") if not parent else parent["thread_id"]
        route_info={"workflow":workflow.id,"reason":"Explicit pinned workflow"}
        if not mission.get("workflow_ref"):
            from konductor.workflow.router import choose_workflow
            route_info=choose_workflow(mission)
        manifest={**compiled,"route_decision":route_info,"agent_refs":self.executor.agents.pins(),"model_profile_refs":self.executor.gateway.profiles.pins(),"tool_pins":self.hands.registry.list(),"runtime_version":__version__,"mode":mode or ("FORK_SIMULATION" if parent else "NORMAL"),"schema_version":"2.0","provider":"fake-local","parent_run_id":parent["run_id"] if parent else None,"fork_sequence":branch_state["sequence"] if branch_state else None}
        mission={**mission,"workflow_ref":ref("workflow",workflow.id,workflow.version,compiled["digest"]),"input_refs":[self.artifacts._ref(tx.must("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(tenant,r["id"],r["version"]))) for r in mission["input_refs"]]}
        mandate={"principal":p.as_ref(),"tenant":tenant,"actions":sorted(p.actions),"destinations":sorted(p.destinations),"input_refs":mission["input_refs"],"deadline":mission["deadline"],"budget":mission["requested_budget"],"local_only":not any(x["id"] in {"model-egress","sandbox-exec"} for x in mission["requested_capabilities"])}
        data={"channels":{},"results":{},"evidence":[]}
        inherited={}
        if branch_state:
            from konductor.kernel.forks import inherit_pure
            inherited,data=inherit_pure(workflow,branch_state)
        tx.execute("INSERT INTO runs(tenant,run_id,owner,thread_id,parent_run,status,manifest,mandate,mission,data,deadline,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (tenant,rid,p.principal_id,thread,parent["run_id"] if parent else None,"ADMITTED",dumps(manifest),dumps(mandate),dumps(mission),dumps(data),mission["deadline"],now,now))
        if self.quotas:self.quotas.admit(tx,p,rid)
        reservations.initialize(tx,tenant,rid,mission["requested_budget"])
        tx.execute("INSERT INTO plans VALUES(?,?,?,?)",(tenant,rid,1,dumps(compiled["workflow"])))
        for n in workflow.nodes:
            prior=inherited.get(n.id);status="COMPLETED" if prior else "PLANNED";output=dumps(prior["output"]) if prior else None
            tx.execute("INSERT INTO tasks(tenant,run_id,task_id,node_id,kind,status,depends,config,required,max_attempts,output) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                       (tenant,rid,new_id("task"),n.id,n.kind,status,dumps(list(n.depends)),dumps(n.config),int(n.required),n.max_attempts,output))
        from konductor.contracts.projections import publish_run
        manifest["abi_refs"]=publish_run(tx,p,rid,thread,workflow,mission,manifest,mandate,parent,branch_state.get("checkpoint_id") if branch_state else None)
        tx.execute("UPDATE runs SET manifest=? WHERE tenant=? AND run_id=?",(dumps(manifest),tenant,rid))
        refresh_ready(tx,tenant,rid)
        event(tx,tenant,rid,"RunAdmitted",{"workflow":workflow.id,"parent_run_id":manifest["parent_run_id"]},now)
        set_status(tx,tenant,rid,"READY",now=now);ev=event(tx,tenant,rid,"RunReady",{"plan_revision":1},now)
        return {"run_id":rid,"status":"READY","sequence":ev["sequence"],"accepted":True,"thread_id":thread}
    def submit(self,p,cmd):
        validate("ClientCommand",cmd);require(cmd["type"]=="SUBMIT_MISSION",ErrorCode.INVALID_CONTRACT,"submit command required")
        p.check("SUBMIT")
        with self.store.read() as tx:
            old=self._dedup(tx,p,cmd)
            if old:return old
        mission=cmd["payload"];workflow,compiled=self._admission(p,mission)
        with self.store.transaction() as tx:
            old=self._dedup(tx,p,cmd)
            if old:return old
            return self._ack(tx,p,cmd,self._create_tx(tx,p,mission,workflow,compiled))
    def inspect(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,r);s=snapshot(tx,p.tenant_id,run_id)
            from konductor.contracts.projections import run_projection
            return {"run_id":run_id,"status":r["status"],"sequence":r["sequence"],"owner":r["owner"],"created_at":r["created_at"],"updated_at":r["updated_at"],"deadline":r["deadline"],"state":s,"abi":run_projection(tx,p,r)}
    def list_runs(self,p):
        p.check("READ")
        with self.store.read() as tx:
            rows=tx.all("SELECT run_id,thread_id,parent_run,status,sequence,created_at,updated_at,owner FROM runs WHERE tenant=? ORDER BY created_at DESC",(p.tenant_id,))
            return [x for x in rows if p.can_read(x["owner"],x["run_id"])]
    def events(self,p,run_id,after=0,limit=200):
        p.check("READ");require(0<=after and 0<limit<=1000,ErrorCode.INVALID_CONTRACT,"invalid cursor")
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,r);require(after<=r["sequence"],ErrorCode.CURSOR_EXPIRED,"cursor ahead of journal")
            rows=tx.all("SELECT seq,event_id,event_type,ts,payload,state_hash,chain_hash FROM journal WHERE tenant=? AND run_id=? AND seq>? ORDER BY seq LIMIT ?",(p.tenant_id,run_id,after,limit))
            return [{**x,"payload":loads(x["payload"])} for x in rows]
    def checkpoints(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            owner_run(tx,p,run_id);return tx.all("SELECT checkpoint_id,seq,state_hash FROM checkpoints WHERE tenant=? AND run_id=? ORDER BY seq",(p.tenant_id,run_id))
    def replay(self,p,run_id,through=None):
        p.check("READ")
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,r);return replay(tx,p.tenant_id,run_id,through)
    def interrupts(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            owner_run(tx,p,run_id)
            return tx.all("SELECT interrupt_id,kind,target_id,expiry,status FROM interrupts WHERE tenant=? AND run_id=? ORDER BY interrupt_id",(p.tenant_id,run_id))
    def extend_plan(self,p,run_id,nodes,expected_sequence,*,replacements=None):
        from konductor.kernel.plan_service import extend_plan
        return extend_plan(self.store,p,run_id,nodes,expected_sequence,self.clock,replacements=replacements)
    def plans(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,r)
            return [{"revision":x["revision"],"workflow":loads(x["record"]),"digest":digest(loads(x["record"]))} for x in tx.all("SELECT revision,record FROM plans WHERE tenant=? AND run_id=? ORDER BY revision",(p.tenant_id,run_id))]
    def children(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            owner_run(tx,p,run_id)
            return tx.all("SELECT parent_task_id,child_run_id,workflow_digest FROM subruns WHERE tenant=? AND parent_run_id=?",(p.tenant_id,run_id))
    def approvals(self,p,run_id):return list_approvals(self.store,p,run_id)
    def effects(self,p,run_id):return self.hands.list(p,run_id)
    def tick(self,p,run_id,worker="local",_parent_lease=None):
        p.check("CONTROL")
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id)
            require(r["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"read grant is not control")
            assert_history_available(tx,p.tenant_id,r)
            require(loads(r["manifest"]).get("runtime_version")==__version__ or terminal("run",r["status"]),ErrorCode.CONFLICT,"active run requires explicit runtime-version migration")
            if loads(r["manifest"]).get("mode")=="SUBRUN" and not terminal("run",r["status"]) and r["status"]!="CANCEL_REQUESTED":
                link=tx.must("SELECT parent_run_id,parent_task_id FROM subruns WHERE tenant=? AND child_run_id=?",(p.tenant_id,run_id))
                require(_parent_lease and _parent_lease.run_id==link["parent_run_id"] and _parent_lease.task_id==link["parent_task_id"],ErrorCode.UNAUTHORIZED,"child executes only under parent lease")
                a=tx.must("SELECT status,lease_until FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,_parent_lease.attempt_id))
                require(a["status"]=="STARTED" and parse_utc(a["lease_until"])>parse_utc(self.clock.now()),ErrorCode.STALE_FENCE,"parent reservation expired")
            mandate=loads(r["mandate"])
            p=replace(p,actions=p.actions & frozenset(mandate["actions"]),destinations=p.destinations & frozenset(mandate["destinations"]))
            p.check("CONTROL")
        # Reclaim expired attempts; pending results can commit without recalling model/tool.
        recover(self.store,p,run_id,self.clock)
        self.committer.barrier(p,run_id)
        lease=self.scheduler.claim(p,run_id,worker)
        if not lease:return self.inspect(p,run_id)
        with self.store.read() as tx:
            r=owner_run(tx,p,run_id)
            cp=tx.must("SELECT checkpoint_id,state_hash FROM checkpoints WHERE tenant=? AND run_id=? AND seq=?",(p.tenant_id,run_id,lease.input_sequence))
            latest=tx.must("SELECT revision,record FROM plans WHERE tenant=? AND run_id=? ORDER BY revision DESC LIMIT 1",(p.tenant_id,run_id))
            context={"data":loads(r["data"]),"mission":loads(r["mission"]),"manifest":loads(r["manifest"]),
                     "checkpoint_ref":ref("checkpoint",cp["checkpoint_id"],"2.0",cp["state_hash"]),"plan_revision":latest["revision"],"plan_workflow":loads(latest["record"]),
                     "clarification_response":None,
                     "budgets":tx.all("SELECT * FROM budgets WHERE tenant=? AND run_id=? ORDER BY unit",(p.tenant_id,run_id))}
            answer=tx.one("SELECT response FROM interrupts WHERE tenant=? AND run_id=? AND target_id=? AND kind='CLARIFICATION' AND status='RESOLVED' ORDER BY interrupt_id DESC",(p.tenant_id,run_id,lease.task_id))
            if answer and answer["response"]:context["clarification_response"]=loads(answer["response"])
        start_ms=self.clock.monotonic_ms()
        try:
            if lease.config["kind"]=="APPROVAL":
                from konductor.kernel.interrupts import execute_approval
                result=execute_approval(self.store,p,lease)
            elif lease.config["kind"]=="SUBWORKFLOW":
                from konductor.kernel.subruns import execute_child
                result=execute_child(self,p,lease,context)
            else:result=self.executor.execute(lease,context,p)
        except KonductorError as exc:
            uncertain={}
            if lease.config["kind"] in {"ANALYZE","MODEL","AGENT"} and exc.retryability=="RECONCILE_FIRST":
                from konductor.kernel.scheduler import request_quantities
                uncertain={u:v for u,v in request_quantities(lease.config["kind"],lease.config).items() if u.startswith("model_") or u=="cost_micros"}
            result=StepResult(failure=exc.code.value,output={"error":exc.envelope()},used={"task_count":1},uncertain=uncertain)
        except Exception:
            from konductor.kernel.scheduler import request_quantities
            uncertain={u:v for u,v in request_quantities(lease.config["kind"],lease.config).items() if u.startswith("model_") or u=="cost_micros"} if lease.config["kind"] in {"ANALYZE","MODEL","AGENT"} else {}
            result=StepResult(failure="EXECUTION_FAILURE",used={"task_count":1},uncertain=uncertain)
        result.used["wall_ms"]=max(1,self.clock.monotonic_ms()-start_ms)
        self.committer.pending(p,lease,result)
        self.committer.barrier(p,run_id)
        return self.inspect(p,run_id)
    def run_until_blocked(self,p,run_id,max_ticks=256,_parent_lease=None):
        require(1<=max_ticks<=10000,ErrorCode.INVALID_CONTRACT,"tick bound")
        last=None
        for _ in range(max_ticks):
            state=self.tick(p,run_id,_parent_lease=_parent_lease)
            if state["status"] in {"WAITING","SUCCEEDED","PARTIAL","FAILED","CANCELLED","CANCEL_REQUESTED"}:return state
            cursor=(state["status"],state["sequence"])
            if cursor==last:return state
            last=cursor
        return self.inspect(p,run_id)
    def command(self,p,cmd):
        validate("ClientCommand",cmd)
        if cmd["type"]=="SUBMIT_MISSION":return self.submit(p,cmd)
        p.check("CONTROL");kind=cmd["type"];rid=cmd["target_ref"]["id"];payload=cmd["payload"];now=self.clock.now();tenant=p.tenant_id
        if kind=="RECONCILE_EFFECT":return self.reconcile(p,rid,payload["operation_id"],cmd=cmd)
        if kind=="FORK_LIVE":raise KonductorError(ErrorCode.UNAUTHORIZED,"live fork disabled in local simulation")

        if kind=="RERUN_MISSION":
            mission=payload["mission_request"];workflow,compiled=self._admission(p,mission)
        with self.store.transaction() as tx:
            old=self._dedup(tx,p,cmd)
            if old:return old
            r=owner_run(tx,p,rid)
            require(r["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"owner control required")
            require(r["sequence"]==cmd["expected_sequence"],ErrorCode.CONFLICT,"run sequence changed")
            if kind=="FORK_SIMULATION":
                cp=tx.must("SELECT seq,checkpoint_id,state_hash FROM checkpoints WHERE tenant=? AND run_id=? AND checkpoint_id=?",(tenant,rid,payload["checkpoint_ref"]["id"]))
                require(not payload["checkpoint_ref"].get("digest") or payload["checkpoint_ref"]["digest"]==cp["state_hash"],ErrorCode.INTEGRITY_VIOLATION,"checkpoint digest")
                assert_history_available(tx,tenant,r)
                original=replay(tx,tenant,rid,cp["seq"]);original["checkpoint_id"]=cp["checkpoint_id"]
                from konductor.kernel.forks import fork_mission
                scoped,mission,workflow,compiled,branch=fork_mission(self,p,r,original,payload)
                return self._ack(tx,p,cmd,self._create_tx(tx,scoped,mission,workflow,compiled,parent=r,branch_state=branch,mode="FORK_SIMULATION"))
            if kind=="RERUN_MISSION":return self._ack(tx,p,cmd,self._create_tx(tx,p,mission,workflow,compiled))
            if kind=="PROMOTE_ARTIFACT":
                p.check("MEMORY_REVIEW")
                target=payload["artifact_ref"];decision=payload["decision_ref"]
                require(decision["kind"]=="artifact",ErrorCode.INVALID_CONTRACT,"immutable review decision required")
                body=loads(self.artifacts.get(p,decision))
                require(body=={"artifact_ref":target,"expected_lifecycle":payload["expected_lifecycle"],"target_lifecycle":payload["target_lifecycle"]},ErrorCode.INVALID_CONTRACT,"review decision not bound")
                reviewed=self.artifacts.promote_tx(tx,p,target,payload["expected_lifecycle"],payload["target_lifecycle"],payload["evidence_refs"])
                return self._ack(tx,p,cmd,{"run_id":rid,"status":r["status"],"sequence":r["sequence"],"accepted":True,"review":reviewed})
            require(not terminal("run",r["status"]),ErrorCode.ILLEGAL_TRANSITION,"terminal run")
            if kind=="RESOLVE_APPROVAL":
                require(r["status"]=="WAITING",ErrorCode.ILLEGAL_TRANSITION,"run not waiting")
                op,state=self.hands.decide_tx(tx,p,rid,payload["approval_ref"]["id"],payload["digest"],payload["decision"],payload["operation_id"])
                t=tx.must("SELECT task_id FROM effect_intents WHERE tenant=? AND operation_id=?",(tenant,op))
                from konductor.kernel.transitions import change
                change(tx,tenant,rid,"task",t["task_id"],"READY",now=now)
                set_status(tx,tenant,rid,"READY",now=now);ev=event(tx,tenant,rid,"ApprovalDecided",{"approval_id":payload["approval_ref"]["id"],"status":state},now)
            elif kind=="REQUEST_PAUSE":
                require(r["status"]=="READY",ErrorCode.ILLEGAL_TRANSITION,"pause only at safe ready boundary")
                iid=new_id("interrupt")
                tx.execute("INSERT INTO interrupts VALUES(?,?,?,?,?,?,?,NULL)",(tenant,rid,iid,"PAUSE",rid,r["deadline"],"OPEN"))
                set_status(tx,tenant,rid,"WAITING",now=now);ev=event(tx,tenant,rid,"RunPaused",{"interrupt_id":iid},now)
            elif kind=="RESUME_RUN":
                require(r["status"]=="WAITING",ErrorCode.ILLEGAL_TRANSITION,"run not waiting")
                intr=tx.must("SELECT * FROM interrupts WHERE tenant=? AND run_id=? AND interrupt_id=?",(tenant,rid,payload["interrupt_ref"]["id"]))
                from konductor.kernel.interrupts import resolve
                resolve(tx,p,r,intr,payload["response_ref"],self.artifacts,self.clock)
                set_status(tx,tenant,rid,"READY",now=now);ev=event(tx,tenant,rid,"RunResumed",{"interrupt_id":intr["interrupt_id"]},now)
            elif kind=="CANCEL_RUN":
                from konductor.kernel.cancellation import request_cancel_tree
                request_cancel_tree(tx,tenant,rid,now,payload["reason"])
                ev={"sequence":get_run(tx,tenant,rid)["sequence"]}
            else:raise KonductorError(ErrorCode.INVALID_CONTRACT,"unsupported command")
            return self._ack(tx,p,cmd,{"run_id":rid,"status":get_run(tx,tenant,rid)["status"],"sequence":ev["sequence"],"accepted":True})
    def reconcile(self,p,run_id,operation_id,cmd=None):
        p.check("CONTROL")
        with self.store.read() as tx:
            if cmd:
                old=self._dedup(tx,p,cmd)
                if old:return old
            run=owner_run(tx,p,run_id)
            require(run["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"owner control required")
            if cmd:require(run["sequence"]==cmd["expected_sequence"],ErrorCode.CONFLICT,"sequence changed")
            e=tx.must("SELECT run_id FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,operation_id));require(e["run_id"]==run_id,ErrorCode.NOT_FOUND,"operation mismatch")
        receipt=self.hands.reconcile(p,operation_id);now=self.clock.now()
        with self.store.transaction() as tx:
            run=owner_run(tx,p,run_id)
            if receipt["status"] in {"CONFIRMED","FAILED_NO_EFFECT"} and run["status"]=="WAITING":
                from konductor.kernel.transitions import change
                change(tx,p.tenant_id,run_id,"task",receipt["task_id"],"READY",now=self.clock.now())
                set_status(tx,p.tenant_id,run_id,"READY",now=now);event(tx,p.tenant_id,run_id,"EffectReconciled",{"operation_id":operation_id,"status":receipt["status"]},now)
            ack={"run_id":run_id,"status":get_run(tx,p.tenant_id,run_id)["status"],"sequence":get_run(tx,p.tenant_id,run_id)["sequence"],"receipt":receipt}
            return self._ack(tx,p,cmd,ack) if cmd else ack
