from dataclasses import asdict
from konductor.contracts.errors import require,ErrorCode
from konductor.workflow.registry import compile_workflow
from konductor.domain.models import Workflow,Node
from dataclasses import replace
def validate_delta(workflow:Workflow,add_nodes,completed:set[str],max_fanout:int,max_depth:int,max_tasks:int):
    existing={n.id for n in workflow.nodes}
    require(len(workflow.nodes)+len(add_nodes)<=max_tasks,ErrorCode.BUDGET_EXHAUSTED,"task bound")
    require(len(add_nodes)<=max_fanout,ErrorCode.BUDGET_EXHAUSTED,"fanout bound")
    for n in add_nodes:require(n.id not in existing and n.id not in completed,ErrorCode.CONFLICT,"task identity immutable")
    additions=tuple(add_nodes)
    updated=tuple(replace(n,depends=n.depends+tuple(x.id for x in additions)) if n.kind in {"EVALUATE","EVALUATOR"} else n for n in workflow.nodes)
    # New work must be covered by evaluation before finalization; cycle check rejects post-evaluation dependencies.
    w=Workflow(workflow.id,workflow.version,updated+additions,workflow.required_criteria,workflow.allow_partial)
    compiled=compile_workflow(w)
    by={n.id:n for n in w.nodes}
    memo={}
    def depth(k):
        if k not in memo:memo[k]=1+max((depth(d) for d in by[k].depends),default=0)
        return memo[k]
    require(max(depth(k) for k in by)<=max_depth,ErrorCode.BUDGET_EXHAUSTED,"depth bound")
    return compiled

def validate_bounds(workflow,budget):
    compiled=compile_workflow(workflow)
    by={n.id:n for n in workflow.nodes};memo={}
    def depth(n):
        if n not in memo:memo[n]=1+max((depth(d) for d in by[n].depends),default=0)
        return memo[n]
    require(len(by)<=budget["task_count"] and max(depth(n) for n in by)<=budget["max_depth"],ErrorCode.BUDGET_EXHAUSTED,"graph exceeds mandate")
    for n in workflow.nodes:
        if n.kind=="FANOUT":require(n.config["shards"]<=budget["max_fanout"],ErrorCode.BUDGET_EXHAUSTED,"fanout exceeds mandate")
    return compiled
