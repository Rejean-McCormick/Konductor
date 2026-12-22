from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.ids import new_id,ref,parse_utc,add_seconds
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.kernel.journal import get_run,owner_run,event
from konductor.hands.mediation import check_model_args,authorize
from konductor.contracts.states import terminal
from konductor.kernel.transitions import change
class Hands:
    def __init__(self,store,registry,policy,clock):self.store=store;self.registry=registry;self.policy=policy;self.clock=clock
    def _lease(self,tx,p,lease):
        run=owner_run(tx,p,lease.run_id)
        from konductor.memory.retention import assert_history_available
        assert_history_available(tx,p.tenant_id,run)
        attempt=tx.must("SELECT * FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
        require(run["status"]=="RUNNING" and run["generation"]==lease.generation and attempt["run_id"]==lease.run_id and attempt["task_id"]==lease.task_id and attempt["generation"]==lease.generation and attempt["fence"]==lease.fence and attempt["status"] in {"CLAIMED","STARTED"} and parse_utc(attempt["lease_until"])>parse_utc(self.clock.now()),ErrorCode.STALE_FENCE,"invalid dispatch lease")
        return run
    def prepare(self,p,lease,tool_name,args):
        check_model_args(args);tool=self.registry.get(tool_name);now=self.clock.now()
        tool.validate_args(args)
        with self.store.read() as tx:
            run=owner_run(tx,p,lease.run_id);mandate=loads(run["mandate"]);mission=loads(run["mission"])
            require(any(t["name"]==tool.name and t["version"]==tool.version and t["digest"]==tool.digest for t in loads(run["manifest"]).get("tool_pins",[])),ErrorCode.INTEGRITY_VIOLATION,"tool not pinned at admission")
            require(tool.action in mandate["actions"] and tool.target in mandate["destinations"] and tool.capability in {r["id"] for r in mission["requested_capabilities"]},ErrorCode.UNAUTHORIZED,"tool outside original mandate")
            old=tx.one("SELECT * FROM effect_intents WHERE tenant=? AND run_id=? AND task_id=?",(p.tenant_id,lease.run_id,lease.task_id))
        if old:
            require(digest(args)==digest(loads(old["args"])),ErrorCode.CONFLICT,"effect args changed")
            return old
        op=new_id("operation");binding={"schema_version":"2.0","operation_id":op,"run_id":lease.run_id,"step_id":lease.task_id,
            "principal_ref":p.as_ref(),"scope":{"tenant_id":p.tenant_id,"resource_refs":[],"actions":[tool.action],"destinations":[tool.target]},
            "tool_ref":ref("tool",tool.name,tool.version,tool.digest),"target_ref":ref("target",tool.target),"args_hash":digest(args),"risk_class":tool.risk,
            "policy_ref":ref("policy","local-sim"),"deadline":run["deadline"]}
        authorize(self.policy,p,tool,binding,now);h=digest(binding)
        approval_id=new_id("approval") if tool.requires_approval else None
        with self.store.transaction() as tx:
            self._lease(tx,p,lease)
            old=tx.one("SELECT * FROM effect_intents WHERE tenant=? AND run_id=? AND task_id=?",(p.tenant_id,lease.run_id,lease.task_id))
            if old:
                require(digest(args)==digest(loads(old["args"])),ErrorCode.CONFLICT,"effect args changed")
                return old
            tx.execute("INSERT INTO effect_intents(tenant,run_id,operation_id,task_id,status,binding,digest,args,idempotency_key,approval_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (p.tenant_id,lease.run_id,op,lease.task_id,"RECORDED",dumps(binding),h,dumps(args),op,approval_id))
            if approval_id:
                expiry=min(run["deadline"],add_seconds(now,3600))
                tx.execute("INSERT INTO approvals(tenant,run_id,approval_id,operation_id,digest,status,expiry) VALUES(?,?,?,?,?,?,?)",(p.tenant_id,lease.run_id,approval_id,op,h,"PENDING",expiry))
                tx.execute("INSERT INTO interrupts VALUES(?,?,?,?,?,?,?,NULL)",(p.tenant_id,lease.run_id,approval_id,"APPROVAL",op,expiry,"OPEN"))
            event(tx,p.tenant_id,lease.run_id,"EffectIntentRecorded",{"operation_id":op,"digest":h,"approval_id":approval_id},now)
            return tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,op))
    def approval_state(self,p,row):
        if not row["approval_id"]:return "APPROVED"
        with self.store.read() as tx:
            ap=tx.must("SELECT * FROM approvals WHERE tenant=? AND approval_id=?",(p.tenant_id,row["approval_id"]))
            if parse_utc(ap["expiry"])<=parse_utc(self.clock.now()) and ap["status"]!="CONSUMED":return "EXPIRED"
            return ap["status"]
    def decide_tx(self,tx,p,run,approval_id,digest_value,decision,operation_id=None):
        p.check("APPROVE");now=self.clock.now();owner_run(tx,p,run)
        ap=tx.must("SELECT * FROM approvals WHERE tenant=? AND run_id=? AND approval_id=?",(p.tenant_id,run,approval_id))
        if operation_id:require(ap["operation_id"]==operation_id,ErrorCode.CONFLICT,"operation mismatch")
        require(ap["digest"]==digest_value and ap["status"]=="PENDING",ErrorCode.CONFLICT,"approval binding/status mismatch")
        require(parse_utc(ap["expiry"])>parse_utc(now),ErrorCode.APPROVAL_EXPIRED,"expired")
        require(decision in {"APPROVE","REJECT"},ErrorCode.INVALID_CONTRACT,"invalid approval")
        # The local simulation intentionally permits owner review of simulated effects.
        intent=tx.must("SELECT binding FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,ap["operation_id"]))
        binding=loads(intent["binding"]);tool=self.registry.get(binding["tool_ref"]["id"],binding["tool_ref"]["version"])
        authorize(self.policy,p,tool,binding,now)
        state="APPROVED" if decision=="APPROVE" else "REJECTED"
        tx.execute("UPDATE approvals SET status=?,approver=?,decision=? WHERE tenant=? AND approval_id=?",(state,p.principal_id,decision,p.tenant_id,approval_id))
        tx.execute("UPDATE interrupts SET status='RESOLVED',response=? WHERE tenant=? AND interrupt_id=?",(decision,p.tenant_id,approval_id))
        if decision=="REJECT":change(tx,p.tenant_id,run,"effect",ap["operation_id"],"DENIED",now=now)
        return ap["operation_id"],state
    def dispatch(self,p,lease,operation_id):
        now=self.clock.now()
        with self.store.read() as tx:row=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=? AND run_id=?",(p.tenant_id,operation_id,lease.run_id))
        if row["status"]=="CONFIRMED":return {"status":"CONFIRMED","operation_id":operation_id,"reused":True}
        if row["status"] in {"UNKNOWN","DISPATCHED"}:return {"status":"UNKNOWN","operation_id":operation_id}
        if row["status"] in {"DENIED","EXPIRED","FAILED_NO_EFFECT","CANCELLED"}:return {"status":row["status"],"operation_id":operation_id}
        binding=loads(row["binding"]);tool=self.registry.get(binding["tool_ref"]["id"],binding["tool_ref"]["version"])
        decision=authorize(self.policy,p,tool,binding,now)
        with self.store.transaction() as tx:
            self._lease(tx,p,lease)
            row=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,operation_id))
            require(row["status"]=="RECORDED" and digest(loads(row["binding"]))==row["digest"],ErrorCode.CONFLICT,"intent changed")
            require(row["task_id"]==lease.task_id and digest(loads(row["args"]))==binding["args_hash"] and loads(row["binding"])==binding,ErrorCode.INTEGRITY_VIOLATION,"effect binding or arguments changed")
            tool.validate_args(loads(row["args"]))
            decision=authorize(self.policy,p,tool,binding,self.clock.now())
            require(parse_utc(decision["expiry"])>parse_utc(self.clock.now()) and parse_utc(binding["deadline"])>parse_utc(self.clock.now()),ErrorCode.UNAUTHORIZED,"authorization expired")
            if row["approval_id"]:
                ap=tx.must("SELECT * FROM approvals WHERE tenant=? AND approval_id=?",(p.tenant_id,row["approval_id"]))
                require(ap["status"]=="APPROVED" and ap["digest"]==row["digest"] and parse_utc(ap["expiry"])>parse_utc(self.clock.now()),ErrorCode.UNAUTHORIZED,"approval not valid")
                tx.execute("UPDATE approvals SET status='CONSUMED',consumed_at=? WHERE tenant=? AND approval_id=?",(now,p.tenant_id,ap["approval_id"]))
            require(binding["tool_ref"].get("digest")==tool.digest,ErrorCode.INTEGRITY_VIOLATION,"tool catalog pin")
            change(tx,p.tenant_id,lease.run_id,"effect",operation_id,"AUTHORIZED",now=now)
            change(tx,p.tenant_id,lease.run_id,"effect",operation_id,"DISPATCHED",extra={"dispatch_count":row["dispatch_count"]+1},now=now)
            tx.execute("INSERT INTO effect_dispatches VALUES(?,?,?,?,?)",(p.tenant_id,operation_id,row["dispatch_count"]+1,now,lease.attempt_id))
            event(tx,p.tenant_id,lease.run_id,"EffectDispatched",{"operation_id":operation_id},now)
        args=loads(row["args"])
        try:
            result=tool.adapter.execute({"tenant":p.tenant_id,"idempotency_key":row["idempotency_key"],"args":args})
            tool.validate_result(result)
            # Fake ambiguity deliberately simulated only after durable fake effect.
            if args.get("simulate_timeout"):raise TimeoutError("simulated lost receipt")
        except Exception:
            result={"status":"UNKNOWN","reason":"receipt unavailable"}
        self.observe(p,operation_id,result)
        return {"operation_id":operation_id,**result}
    def observe(self,p,operation_id,observation):
        status=observation.get("status","UNKNOWN")
        require(status in {"CONFIRMED","UNKNOWN","FAILED_NO_EFFECT"},ErrorCode.INVALID_CONTRACT,"receipt status")
        with self.store.transaction() as tx:
            row=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,operation_id))
            owner_run(tx,p,row["run_id"]);now=self.clock.now()
            tx.execute("INSERT INTO effect_receipts VALUES(?,?,?,?,?,?)",(p.tenant_id,operation_id,new_id("receipt"),status,dumps(observation),now))
            if row["status"] not in {"CONFIRMED","DENIED","CANCELLED","FAILED_NO_EFFECT"}:
                change(tx,p.tenant_id,row["run_id"],"effect",operation_id,status,now=now)
            run=get_run(tx,p.tenant_id,row["run_id"])
            # A terminal run's historical journal is immutable; receipts remain queryable in the ledger.
            if not terminal("run",run["status"]):event(tx,p.tenant_id,row["run_id"],"EffectObserved",{"operation_id":operation_id,"status":status},now)
        return status
    def reconcile(self,p,operation_id):
        p.check("CONTROL")
        with self.store.read() as tx:
            row=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,operation_id));owner_run(tx,p,row["run_id"])
        require(row["status"] in {"DISPATCHED","UNKNOWN"},ErrorCode.ILLEGAL_TRANSITION,"effect not ambiguous")
        binding=loads(row["binding"]);tool=self.registry.get(binding["tool_ref"]["id"],binding["tool_ref"]["version"])
        decision=authorize(self.policy,p,tool,binding,self.clock.now())
        require(binding["tool_ref"].get("digest")==tool.digest and digest(binding)==row["digest"],ErrorCode.INTEGRITY_VIOLATION,"reconciliation pin changed")
        receipt=tool.adapter.reconcile({"tenant":p.tenant_id,"idempotency_key":row["idempotency_key"]})
        tool.validate_result(receipt)
        self.observe(p,operation_id,receipt)
        return {"run_id":row["run_id"],"task_id":row["task_id"],"operation_id":operation_id,**receipt}
    def list(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            owner_run(tx,p,run_id)
            return tx.all("SELECT operation_id,task_id,status,digest,approval_id,dispatch_count FROM effect_intents WHERE tenant=? AND run_id=? ORDER BY operation_id",(p.tenant_id,run_id))
