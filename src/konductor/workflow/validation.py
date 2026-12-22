"""Compile-time safety checks for the native declarative subset."""
import re
from konductor.contracts.errors import require, ErrorCode
from konductor.contracts.budgets import UNITS
from konductor.contracts.canonical import digest

ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$")
def integer(value,min_value,max_value):
    return type(value) is int and min_value<=value<=max_value
def valid_id(x):
    return isinstance(x,str) and ID.fullmatch(x) is not None

def validate_nodes(workflow, nodes):
    require(valid_id(workflow.id) and isinstance(workflow.version,str),ErrorCode.INVALID_CONTRACT,"workflow identity")
    require(len(nodes)<=256 and {"contract","evidence"}<=set(workflow.required_criteria) and len(workflow.required_criteria)==len(set(workflow.required_criteria)),ErrorCode.INVALID_CONTRACT,"graph bound/criteria")
    finalizers=[n for n in nodes.values() if n.kind in {"FINALIZE","FINALIZER"}]
    require(len(finalizers)==1,ErrorCode.INVALID_CONTRACT,"one finalizer required")
    finalizer=finalizers[0]
    require(finalizer.required and not finalizer.config.get("when"),ErrorCode.INVALID_CONTRACT,"finalizer required and unconditional")
    def ancestors(node):
        seen=set(); todo=list(node.depends)
        while todo:
            nid=todo.pop()
            if nid not in seen:
                require(nid in nodes,ErrorCode.INVALID_CONTRACT,"unknown dependency")
                seen.add(nid);todo.extend(nodes[nid].depends)
        return seen
    require(ancestors(finalizer)==set(nodes)-{finalizer.id},ErrorCode.INVALID_CONTRACT,"finalizer must depend on every branch")
    evaluations=[n for n in nodes.values() if n.kind in {"EVALUATE","EVALUATOR"}]
    require(len(evaluations)==1 and evaluations[0].required and not evaluations[0].config.get("when"),ErrorCode.INVALID_CONTRACT,"one unconditional evaluator required")
    evaluator=evaluations[0]
    evaluated=ancestors(evaluator)
    require(all(n.id in evaluated for n in nodes.values() if n.kind in {"INVENTORY","ANALYZE","MODEL","AGENT","FANOUT","FANIN","SUBWORKFLOW"}),ErrorCode.INVALID_CONTRACT,"all evidence-producing work must precede evaluation")
    for n in nodes.values():
        c=n.config
        require(valid_id(n.id) and isinstance(c,dict) and "kind" not in c and len(n.depends)==len(set(n.depends)) and type(n.required) is bool,ErrorCode.INVALID_CONTRACT,"invalid node")
        if "when" in c:
            g=c["when"]
            require(isinstance(g,dict) and set(g)=={"decision","route"} and g["decision"] in n.depends and nodes[g["decision"]].kind in {"DECISION","AGENT"},ErrorCode.INVALID_CONTRACT,"guard must depend on decision")
            decision=nodes[g["decision"]].config
            require(g["route"] in {decision.get("then"),decision.get("otherwise"),*decision.get("eligible_routes",[])},ErrorCode.INVALID_CONTRACT,"unknown decision route")
        for k,lo,hi in (("input_tokens",1,100000),("max_output_tokens",1,40000),("max_report_bytes",1,10000000),("iterations",1,8)):
            if k in c:require(integer(c[k],lo,hi),ErrorCode.INVALID_CONTRACT,"node budget bound "+k)
        if n.kind=="DETERMINISTIC":
            from .deterministic import validate_config
            validate_config(c)
        if n.kind=="DECISION":
            require(isinstance(c.get("channel"),str) and c.get("operator","equals") in {"equals","exists","nonempty"} and (c.get("operator","equals")!="equals" or "equals" in c),ErrorCode.INVALID_CONTRACT,"decision rule")
            require(valid_id(c.get("then")) and valid_id(c.get("otherwise")) and c["then"]!=c["otherwise"],ErrorCode.INVALID_CONTRACT,"decision route labels")
        if n.kind=="FANOUT":
            require(integer(c.get("shards"),1,16),ErrorCode.INVALID_CONTRACT,"fanout bound")
        if n.kind in {"ANALYZE","MODEL","AGENT"}:
            require(integer(c.get("shards",1),1,16) and integer(c.get("shard",0),0,c.get("shards",1)-1),ErrorCode.INVALID_CONTRACT,"shard bound")
            if "fanout" in c:
                f=c["fanout"]
                require(f in n.depends and nodes[f].kind=="FANOUT" and c.get("shards",1)==nodes[f].config["shards"],ErrorCode.INVALID_CONTRACT,"invalid fanout consumer")
        if n.kind=="FANIN":
            m=c.get("members")
            require(isinstance(m,list) and len(m)>0 and len(m)==len(set(m)) and set(m)<=set(n.depends),ErrorCode.INVALID_CONTRACT,"fanin members")
            require(c.get("strategy","ALL_REQUIRED") in {"ALL_REQUIRED","QUORUM","BEST_EFFORT"} and integer(c.get("quorum",1),1,len(m)),ErrorCode.INVALID_CONTRACT,"fanin strategy")
        if n.kind=="SUBWORKFLOW":
            require(valid_id(c.get("workflow_id")) and isinstance(c.get("workflow_version"),str) and n.max_attempts==1,ErrorCode.INVALID_CONTRACT,"pinned subworkflow / no automatic retry")
            b=c.get("child_budget")
            require(isinstance(b,dict) and set(b)==set(UNITS) and all(integer(v,0,2**53-1) for v in b.values()) and b["max_depth"]>0 and b["task_count"]>0 and b["wall_ms"]>0,ErrorCode.INVALID_CONTRACT,"child budget vector")
        if n.kind=="APPROVAL":
            require(isinstance(c.get("question"),str) and 0<len(c["question"])<=1000,ErrorCode.INVALID_CONTRACT,"approval question")
        if n.kind in {"EXPORT","TOOL"}:
            require(evaluator.id in ancestors(n),ErrorCode.INVALID_CONTRACT,"effect requires prior evaluation")
            require(c.get("tool","fake-export") in {"fake-export","fake-compensate","sandbox-inspect"},ErrorCode.UNAUTHORIZED,"tool unavailable in local profile")
    require(any(n.kind in {"EVALUATE","EVALUATOR"} and n.required and not n.config.get("when") for n in nodes.values()),ErrorCode.INVALID_CONTRACT,"unconditional evaluation required")
