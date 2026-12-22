from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.ids import new_id,parse_utc,Clock
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.contracts.budgets import quantities
from konductor.agent.profiles import local_profiles
from konductor.kernel.journal import owner_run

class ModelGateway:
    def __init__(self,store,providers,clock=None,policy=None,profiles=None,allow_remote=False,broker=None):
        self.store=store;self.providers=providers;self.clock=clock or Clock();self.policy=policy;self.profiles=profiles or local_profiles();self.allow_remote=allow_remote;self.broker=broker
        from konductor.ops.circuit import CircuitBreaker
        self.breakers={id:CircuitBreaker() for id in providers}
    def invoke(self,p,run_id,task_id,pack,max_output=500,provider_id="fake-local",scope=None,feedback=None,*,lease=None):
        require(lease is not None and run_id==lease.run_id and task_id==lease.task_id,ErrorCode.UNAUTHORIZED,"model invocation needs live reservation")
        classes={f.get("data_class","local") for f in pack["fragments"]}
        cost_limit=lease.config.get("cost_limit_micros",0)
        candidates=self.profiles.eligible("audit-docs",input_tokens=pack["token_estimate"],output_tokens=max_output,data_classes=classes,destinations=p.destinations,maximum_cost=cost_limit,local_only=not self.allow_remote)
        if provider_id!="auto":candidates=[x for x in candidates if x.provider_id==provider_id]
        candidates=[x for x in candidates if x.provider_id in self.providers and self.providers[x.provider_id].health() and self.breakers[x.provider_id].allow(self.clock.monotonic_ms())]
        require(bool(candidates),ErrorCode.RETRYABLE_DEPENDENCY,"no eligible healthy model profile")
        profile=candidates[0];provider_id=profile.provider_id;provider=self.providers[provider_id]
        remote=not profile.local_only
        if remote:
            require(self.allow_remote and p.has("MODEL_EGRESS") and profile.destination in p.destinations and classes=={"export-approved"},ErrorCode.UNAUTHORIZED,"remote data egress not authorized")
        cost_bound=(profile.cost_micros_per_1000*(lease.config.get("input_tokens",5000)+max_output)+999)//1000
        iid=new_id("invocation");record={"invocation_id":iid,"task_id":task_id,"attempt_id":lease.attempt_id,"context_digest":pack["digest"],"provider":provider_id,"max_output_tokens":max_output,"input_tokens":pack["token_estimate"],"input_bound":lease.config.get("input_tokens",5000),"cost_bound":cost_bound,"model_profile":profile.id,"model_version":profile.version}
        now=self.clock.now()
        with self.store.transaction() as tx:
            run=owner_run(tx,p,run_id);mandate=loads(run["mandate"])
            from konductor.memory.retention import assert_history_available
            assert_history_available(tx,p.tenant_id,run)
            pins=loads(run["manifest"]).get("model_profile_refs",[])
            from dataclasses import asdict
            require(any(x["id"]==profile.id and x["version"]==profile.version and x["digest"]==digest(asdict(profile)) for x in pins),ErrorCode.INTEGRITY_VIOLATION,"model profile not pinned at admission")
            a=tx.must("SELECT * FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
            require(run["status"]=="RUNNING" and a["status"]=="STARTED" and a["run_id"]==run_id and a["task_id"]==task_id and a["reservation_id"]==lease.resource_reservation_id and run["generation"]==a["generation"]==lease.generation and a["fence"]==lease.fence and parse_utc(a["lease_until"])>parse_utc(now),ErrorCode.STALE_FENCE,"model lease invalid")
            require(all(f["ref"] in mandate["input_refs"] for f in pack["fragments"]),ErrorCode.UNAUTHORIZED,"context exceeds mandate")
            reservation=tx.must("SELECT quantities,status FROM reservations WHERE tenant=? AND reservation_id=?",(p.tenant_id,lease.resource_reservation_id))
            q=loads(reservation["quantities"])
            require(reservation["status"]=="RESERVED",ErrorCode.BUDGET_EXHAUSTED,"reservation closed")
            previous=[loads(x["record"]) for x in tx.all("SELECT record FROM model_invocations WHERE tenant=? AND run_id=?",(p.tenant_id,run_id))]
            prior=[r for r in previous if r.get("attempt_id")==lease.attempt_id]
            require(len(prior)+1<=q["model_calls"] and sum(x.get("input_bound",x["input_tokens"]) for x in prior)+lease.config.get("input_tokens",5000)<=q["model_input_tokens"] and sum(x["max_output_tokens"] for x in prior)+max_output<=q["model_output_tokens"],ErrorCode.BUDGET_EXHAUSTED,"invocation cap")
            if remote:
                mission=loads(run["mission"])
                require("MODEL_EGRESS" in mandate["actions"] and profile.destination in mandate["destinations"] and "model-egress" in {x["id"] for x in mission["requested_capabilities"]},ErrorCode.UNAUTHORIZED,"egress not in run mandate")
            require(sum(x.get("cost_bound",0) for x in prior)+cost_bound<=q["cost_micros"],ErrorCode.BUDGET_EXHAUSTED,"model cost reservation")
            require(self.policy and self.policy.decide(p,"MODEL_EGRESS" if remote else "SUBMIT",profile.destination,{"task":task_id,"context_digest":pack["digest"]})["decision"]=="ALLOW",ErrorCode.UNAUTHORIZED,"model authority denied")
            self.breakers[provider_id].before(self.clock.monotonic_ms())
            tx.execute("INSERT INTO model_invocations VALUES(?,?,?,?,?)",(p.tenant_id,run_id,iid,"RECORDED",dumps(record)))
        try:
            request={"context":pack,"max_output_tokens":max_output,"task_id":task_id,"repair_feedback":feedback}
            if remote:
                require(self.broker is not None,ErrorCode.POLICY_UNAVAILABLE,"credential broker unavailable")
                handle=self.broker.issue(p,iid,profile.destination,provider.secret_name)
                result=provider.invoke(request,credential=self.broker.consume(p,handle,iid,profile.destination))
            else:result=provider.invoke(request)
            require(isinstance(result,dict) and result.get("status") in {"SUCCESS","FAILED","UNKNOWN_USAGE","INVALID_OUTPUT","TIMEOUT"},ErrorCode.INVALID_CONTRACT,"provider output")
            if result["status"]=="SUCCESS":
                require(isinstance(result.get("output"),dict),ErrorCode.INVALID_CONTRACT,"provider output shape")
                usage=quantities(result.get("usage",{}))
                require(usage["model_calls"]==1,ErrorCode.INVALID_CONTRACT,"usage missing")
                result["usage"]["cost_micros"]=(profile.cost_micros_per_1000*(usage["model_input_tokens"]+usage["model_output_tokens"])+999)//1000
                if usage["model_input_tokens"]>lease.config.get("input_tokens",5000) or usage["model_output_tokens"]>max_output:
                    result["status"]="INVALID_OUTPUT"
            result["invocation_id"]=iid
        except Exception as exc:
            self.breakers[provider_id].failure(self.clock.monotonic_ms())
            with self.store.transaction() as tx:tx.execute("UPDATE model_invocations SET status='UNKNOWN_USAGE' WHERE tenant=? AND invocation_id=?",(p.tenant_id,iid))
            raise KonductorError(ErrorCode.RETRYABLE_DEPENDENCY,"model outcome uncertain","RECONCILE_FIRST") from exc
        if result["status"]=="SUCCESS":self.breakers[provider_id].success()
        else:self.breakers[provider_id].failure(self.clock.monotonic_ms())
        with self.store.transaction() as tx:
            tx.execute("UPDATE model_invocations SET status=?,record=? WHERE tenant=? AND invocation_id=?",(result["status"],dumps({**record,"result":result}),p.tenant_id,iid))
        return result
