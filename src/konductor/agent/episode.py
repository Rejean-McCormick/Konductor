"""Bounded cognitive execution: model output is a proposal, not a write or tool call."""
from konductor.contracts.canonical import digest,dumps
from konductor.contracts.ids import new_id,ref
from konductor.contracts.abi import validate
from konductor.contracts.errors import require,ErrorCode
from konductor.agent.repair import repair_decision
from konductor.domain.models import StepResult

class AgentEpisode:
    def __init__(self,spec,gateway,artifacts,evaluator):
        self.spec=spec;self.gateway=gateway;self.artifacts=artifacts;self.evaluator=evaluator
    def execute(self,p,lease,pack,context,max_output,iterations,selected):
        usage={"model_calls":0,"model_input_tokens":0,"model_output_tokens":0,"storage_bytes":0,"cost_micros":0}
        uncertain={};history=[];signatures=[];feedback=None;ledger=[]
        max_bytes=lease.config.get("proposal_bytes",1000000)
        previous=context.get("clarification_response")
        if previous:feedback={"human_response":previous}
        for _ in range(min(iterations,self.spec.max_iterations)):
            result=self.gateway.invoke(p,lease.run_id,lease.task_id,pack,max_output,scope=None,feedback=feedback,lease=lease,provider_id=lease.config.get("provider_id","fake-local"))
            if result["status"] in {"UNKNOWN_USAGE","TIMEOUT"} or not result.get("usage"):
                uncertain={"model_calls":1,"model_input_tokens":pack["token_estimate"],"model_output_tokens":max_output,"cost_micros":lease.config.get("cost_limit_micros",0)}
                break
            for k,v in result.get("usage",{}).items():
                if k in usage:usage[k]+=v
            if result["status"]!="SUCCESS":
                feedback={"reason":"INVALID_MODEL_OUTPUT"}
                if feedback in history:break
                history.append(feedback);continue
            body=result["output"]
            if body.get("proposal_kind") and body["proposal_kind"]!="RESULT":
                from konductor.agent.proposals import interpret
                payload=body.get("payload",{});raw=dumps(payload).encode()
                require(usage["storage_bytes"]+len(raw)<=max_bytes,ErrorCode.BUDGET_EXHAUSTED,"proposal storage")
                artifact=self.artifacts.put(p,raw,media_type="application/json",metadata={"run_id":lease.run_id,"kind":"agent-proposal"})
                usage["storage_bytes"]+=len(raw)
                proposal={"proposal_id":new_id("proposal"),"task_id":lease.task_id,"agent_ref":ref("agent",self.spec.id,self.spec.version),"kind":body["proposal_kind"],"payload_ref":artifact,"evidence_refs":context["data"].get("evidence",[]),"input_checkpoint_ref":context["checkpoint_ref"],"limitations":[]}
                dec=interpret(proposal,payload,lease.config,lease.node_id)
                ledger.append({"proposal":proposal,"decision":dec})
                output={"proposal":proposal,"decision":dec,"mode":"D3"}
                if dec["kind"]=="ROUTE":output["route"]=dec["route"]
                if dec["kind"]=="CLARIFICATION":
                    output["question"]=dec["question"]
                    return StepResult(output=output,interrupt="CLARIFICATION",used=usage,proposals=ledger)
                return StepResult(output=output,used=usage,proposals=ledger)
            findings=result["output"].get("findings")
            if not isinstance(findings,list):
                feedback={"reason":"FINDINGS_NOT_ARRAY"}
                if feedback in history:break
                history.append(feedback);continue
            payload={"findings":findings}
            raw=dumps(payload).encode()
            require(usage["storage_bytes"]+len(raw)<=max_bytes,ErrorCode.BUDGET_EXHAUSTED,"proposal storage")
            artifact=self.artifacts.put(p,raw,media_type="application/json",metadata={"run_id":lease.run_id,"kind":"agent-proposal"})
            usage["storage_bytes"]+=len(raw)
            proposal={"proposal_id":new_id("proposal"),"task_id":lease.task_id,"agent_ref":ref("agent",self.spec.id,self.spec.version),
                      "kind":"RESULT","payload_ref":artifact,"evidence_refs":context["data"].get("evidence",[]),
                      "input_checkpoint_ref":context["checkpoint_ref"],"limitations":[]}
            validate("AgentProposal",proposal)
            ledger.append({"proposal":proposal,"decision":{"kind":"RESULT","decision":"ACCEPTED_FOR_EVALUATION"}})
            verdict=self.evaluator.evaluate(p,findings,context["data"].get("evidence",[]),selected,omissions=pack["omitted"])
            history.append({"proposal":proposal,"verdict":verdict})
            if verdict["decision"]=="ACCEPT":
                return StepResult(output={"findings":findings,"mode":"D3","episode":history,"omitted":pack["omitted"]},
                    writes=[{"channel":"findings","operation":"APPEND","producer":lease.node_id,"value":findings}],used=usage,proposals=ledger)
            choice=repair_decision(verdict,signatures,iterations,iterations-len(history))
            if choice["action"]!="REPAIR":break
            signatures.append(choice["signature"]);feedback={"criteria":choice["criteria"]}
        return StepResult(output={"episode":history,"mode":"D3"},failure="AGENT_UNACCEPTED",used=usage,uncertain=uncertain,proposals=ledger)
