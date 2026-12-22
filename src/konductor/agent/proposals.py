"""Proposal validation and durable decisions; no agent receives direct access to the Kernel writer."""
from konductor.contracts.abi import validate
from konductor.contracts.canonical import loads,dumps
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.domain.models import Node

def interpret(proposal,payload,config,proposer):
    validate("AgentProposal",proposal);kind=proposal["kind"]
    require(isinstance(payload,dict),ErrorCode.INVALID_CONTRACT,"proposal payload")
    if kind=="RESULT":
        require(isinstance(payload.get("findings"),list),ErrorCode.INVALID_CONTRACT,"result findings")
        return {"kind":kind,"decision":"ACCEPTED_FOR_EVALUATION"}
    if kind=="PLAN_DELTA":
        require(config.get("allow_plan_delta") is True and set(payload)=={"nodes"} and isinstance(payload["nodes"],list) and 0<len(payload["nodes"])<=min(8,config.get("max_new_tasks",4)),ErrorCode.UNAUTHORIZED,"plan proposal not authorized")
        nodes=[]
        for n in payload["nodes"]:
            require(isinstance(n,dict) and {"id","kind"}<=set(n)<={"id","kind","depends","config"},ErrorCode.INVALID_CONTRACT,"proposed node")
            require(n["kind"] in {"DETERMINISTIC","ANALYZE"},ErrorCode.UNAUTHORIZED,"proposal cannot grant capability")
            cfg=n.get("config",{})
            require(set(cfg)<=({"value"} if n["kind"]=="DETERMINISTIC" else {"input_tokens","max_output_tokens","shard","shards"}),ErrorCode.UNAUTHORIZED,"proposal config exceeds scope")
            # Each addition depends on its proposer; only new computation, never mutate a completed task.
            dep=tuple(dict.fromkeys([proposer]+list(n.get("depends",[]))))
            nodes.append({"id":n["id"],"kind":n["kind"],"depends":list(dep),"config":cfg})
        return {"kind":kind,"decision":"ACCEPTED_FOR_PLANNING","nodes":nodes}
    if kind=="ROUTE":
        require(set(payload)=={"route"} and payload["route"] in config.get("eligible_routes",[]),ErrorCode.UNAUTHORIZED,"route not eligible")
        return {"kind":kind,"decision":"ACCEPTED_ROUTE","route":payload["route"]}
    if kind=="TOOL_INTENT":
        require(set(payload)=={"tool","target_node"} and payload["tool"] in config.get("allowed_tools",[]) and payload["target_node"] in config.get("allowed_tool_nodes",[]),ErrorCode.UNAUTHORIZED,"tool proposal not eligible")
        return {"kind":kind,"decision":"ADVISORY_TOOL_INTENT","tool":payload["tool"],"target_node":payload["target_node"],"dispatch":False}
    if kind=="CLARIFICATION":
        require(set(payload)=={"question"} and isinstance(payload["question"],str) and 0<len(payload["question"])<=1000,ErrorCode.INVALID_CONTRACT,"question")
        return {"kind":kind,"decision":"HUMAN_REQUIRED","question":payload["question"]}
    if kind=="VERDICT":
        require(set(payload)<={"decision","reason"} and payload.get("decision") in {"ACCEPT","REPAIR","REJECT","INSUFFICIENT_EVIDENCE"},ErrorCode.INVALID_CONTRACT,"verdict advisory")
        return {"kind":kind,"decision":"ADVISORY_ONLY","suggested":payload["decision"]}
    require(False,ErrorCode.INVALID_CONTRACT,"unsupported proposal")

def persist(tx,p,run_id,task_id,proposal,decision):
    validate("AgentProposal",proposal)
    require(proposal["task_id"]==task_id,ErrorCode.UNAUTHORIZED,"proposal task binding")
    old=tx.one("SELECT record,decision FROM proposal_ledger WHERE tenant=? AND proposal_id=?",(p.tenant_id,proposal["proposal_id"]))
    encoded=dumps(proposal);d=dumps(decision)
    if old:require(old["record"]==encoded and old["decision"]==d,ErrorCode.CONFLICT,"proposal changed")
    else:tx.execute("INSERT INTO proposal_ledger VALUES(?,?,?,?,?,?,?)",(p.tenant_id,run_id,proposal["proposal_id"],task_id,encoded,decision["decision"],d))
