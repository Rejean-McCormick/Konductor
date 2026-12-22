from konductor.domain.models import StepResult
from konductor.contracts.canonical import digest,dumps,blob_digest
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.workflow.router import select_mode
from konductor.workflow.control import decision,fanout,fanin
from konductor.workflow.finalizer import finalize
from konductor.agent.episode import AgentEpisode
from konductor.agent.registry import AgentSpec,AgentRegistry

class Executor:
    def __init__(self,artifacts,evidence,contexts,gateway,evaluator,hands,agents=None):
        self.artifacts=artifacts;self.evidence=evidence;self.contexts=contexts;self.gateway=gateway;self.evaluator=evaluator;self.hands=hands;self.agents=agents or AgentRegistry()
        if not agents:self.agents.add(AgentSpec("local-auditor","2.0","audit-docs",("D3",),8))
    def execute(self,lease,context,p):
        kind=lease.config["kind"];data=context["data"];channels=data.get("channels",{});mission=context["mission"];refs=mission["input_refs"]
        base={"task_count":1,"wall_ms":1}
        if kind=="INVENTORY":
            inventory=[];evidence=[]
            for r in refs:
                raw=self.artifacts.get(p,r);inventory.append({"ref":r,"sha256":blob_digest(raw),"size":len(raw)})
                evidence.append(self.evidence.record(p,r,"Source lue et digest vérifié."))
            return StepResult(output={"inventory":inventory},writes=[{"channel":"fact.inventory","producer":lease.node_id,"value":inventory}],evidence=evidence,used=base)
        if kind in {"DECISION","FANOUT","FANIN"}:
            result={"DECISION":decision,"FANOUT":fanout,"FANIN":fanin}[kind](lease,context)
            result.used.update(base);return result
        if kind in {"ANALYZE","MODEL","AGENT"}:
            shard=lease.config.get("shard",0);shards=lease.config.get("shards",1);selected=refs[shard::shards]
            if "fanout" in lease.config:
                partitions=channels.get("result.fanout."+lease.config["fanout"],{}).get("partitions",[])
                require(shard<len(partitions),ErrorCode.INVALID_CONTRACT,"missing partition")
                selected=partitions[shard]["refs"]
            pack=self.contexts.build(p,selected,mission["locales"],lease.config.get("input_tokens",5000))
            mode,reason=select_mode(kind,len(selected),mission["requested_budget"])
            if kind=="AGENT":
                from dataclasses import asdict
                spec=self.agents.resolve(lease.config.get("agent_id","local-auditor"),lease.config.get("agent_version","2.0"))
                require(any(x["id"]==spec.id and x["version"]==spec.version and x.get("digest")==digest(asdict(spec)) for x in context["manifest"].get("agent_refs",[])),ErrorCode.INTEGRITY_VIOLATION,"agent not pinned")
                require("D3" in spec.modes and spec.capability in {x["id"] for x in mission["requested_capabilities"]} and lease.config.get("provider_id","fake-local") in spec.model_profiles,ErrorCode.UNAUTHORIZED,"agent capability or model not permitted")
                episode=AgentEpisode(spec,self.gateway,self.artifacts,self.evaluator)
                result=episode.execute(p,lease,pack,context,lease.config.get("max_output_tokens",500),lease.config.get("iterations",3),selected)
                result.used.update(base);return result
            result=self.gateway.invoke(p,lease.run_id,lease.task_id,pack,lease.config.get("max_output_tokens",500),provider_id=lease.config.get("provider_id","fake-local"),lease=lease)
            if result["status"]!="SUCCESS":
                return StepResult(failure="MODEL_UNAVAILABLE",used={**base,**result.get("usage",{})},uncertain={} if result.get("usage") else {"model_calls":1,"model_input_tokens":pack["token_estimate"],"model_output_tokens":lease.config.get("max_output_tokens",500),"cost_micros":lease.config.get("cost_limit_micros",0)})
            findings=result["output"].get("findings",[])
            require(isinstance(findings,list),ErrorCode.INVALID_CONTRACT,"findings type")
            return StepResult(output={"findings":findings,"mode":mode,"reason":reason,"omitted":pack["omitted"]},writes=[{"channel":"findings","operation":"APPEND","producer":lease.node_id,"value":findings}],used={**base,**result.get("usage",{})})
        if kind in {"EVALUATE","EVALUATOR"}:
            omissions=[o for r in data.get("results",{}).values() for o in r.get("output",{}).get("omitted",[])]
            verdict=self.evaluator.evaluate(p,channels.get("findings",[]),data.get("evidence",[]),refs,omissions=omissions,
                    required_criteria=tuple(context["manifest"]["workflow"].get("required_criteria",["contract","evidence"])))
            return StepResult(output={"verdict":verdict},writes=[{"channel":"fact.verdict","producer":lease.node_id,"value":verdict}],used=base)
        if kind in {"EXPORT","TOOL"}:
            verdict=channels.get("fact.verdict",{});require(verdict.get("decision")=="ACCEPT",ErrorCode.INSUFFICIENT_EVIDENCE,"export requires valid evidence")
            args={"artifact_digest":digest({"inventory":channels.get("fact.inventory",[]),"findings":channels.get("findings",[]),"verdict":verdict}),
                  "simulate_timeout":bool(lease.config.get("simulate_timeout",False))}
            tool=lease.config.get("tool","fake-export")
            if tool=="fake-compensate":
                from konductor.hands.compensation import arguments
                args=arguments(self.hands.store,p,lease.run_id)
            if tool=="sandbox-inspect":
                args={"job_id":lease.config["job_id"],"manifest_digest":lease.config["manifest_digest"]}
            intent=self.hands.prepare(p,lease,tool,args)
            status=intent["status"];op=intent["operation_id"]
            if status=="CONFIRMED":return StepResult(output={"operation_id":op,"status":"CONFIRMED","simulation":self.hands.registry.get(tool).simulation},used=base)
            if status in {"UNKNOWN","DISPATCHED"}:return StepResult(output={"operation_id":op},interrupt="RECONCILIATION",used=base)
            if status in {"DENIED","FAILED_NO_EFFECT","CANCELLED","EXPIRED"}:return StepResult(output={"operation_id":op,"status":status},failure=status,used=base)
            approval=self.hands.approval_state(p,intent)
            if approval=="PENDING":return StepResult(output={"operation_id":op,"approval_id":intent["approval_id"]},interrupt="APPROVAL",used=base)
            if approval in {"REJECTED","EXPIRED"}:return StepResult(output={"operation_id":op},failure="APPROVAL_"+approval,used=base)
            result=self.hands.dispatch(p,lease,op)
            if result["status"]=="UNKNOWN":return StepResult(output=result,interrupt="RECONCILIATION",used={**base,"tool_calls":1})
            if result["status"]!="CONFIRMED":return StepResult(output=result,failure=result["status"],used={**base,"tool_calls":1})
            return StepResult(output=result,used={**base,"tool_calls":1})
        if kind in {"FINALIZE","FINALIZER"}:
            result=finalize(self.artifacts,lease,context,p);result.used.update(base);return result
        if kind=="DETERMINISTIC":
            from konductor.workflow.deterministic import execute
            value=execute(lease.config,channels);return StepResult(output={"value":value},writes=[{"channel":"result."+lease.node_id,"producer":lease.node_id,"value":value}],used=base)
        if kind in {"SUBWORKFLOW","APPROVAL"}:
            # These operations are dispatched only by the Kernel's durable control services.
            return StepResult(failure="KERNEL_CONTROL_REQUIRED",used=base)
        return StepResult(failure="UNSUPPORTED_NODE",used=base)
