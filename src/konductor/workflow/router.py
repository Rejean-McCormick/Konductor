"""Deterministic candidate eligibility with explicit, non-authoritative semantic proposals."""
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.contracts.budgets import UNITS

def select_mode(task_kind,input_count,budget,needs_adaptive=False):
    if task_kind in {"INVENTORY","EVALUATE","EVALUATOR","FINALIZE","FINALIZER","DETERMINISTIC"}:return "D0","deterministic verified procedure"
    if task_kind=="AGENT":return "D3","bounded proposal/repair episode"
    if task_kind in {"FANOUT","FANIN","SUBWORKFLOW"}:return "D4","delegated work with join and budget"
    if task_kind in {"ANALYZE","MODEL"}:return "D1","one model invocation"
    return "D2","governed workflow coordination"

def estimate(workflow):
    from konductor.kernel.scheduler import request_quantities
    needed={u:0 for u in UNITS}
    for node in workflow.nodes:
        for unit,value in request_quantities(node.kind,node.config).items():
            if unit not in {"max_depth","max_fanout"}:needed[unit]+=value
    return needed

def choose_workflow(mission,*,registry=None,proposed=None):
    from konductor.workflow.registry import audit_workflow
    from konductor.workflow.local_catalog import catalog
    from konductor.kernel.planner import validate_bounds
    b=mission["requested_budget"];caps={r["id"] for r in mission["requested_capabilities"]};sources=len(mission["input_refs"])
    defaults={w.id:w for w in [audit_workflow(),audit_workflow(export=False),*catalog()]}
    candidates=[]
    if "deterministic" in caps and "audit-docs" not in caps and "fake-export" not in caps:
        candidates.append(("D0","audit-inventory",0,"explicit inventory-only capability"))
    if "audit-docs" in caps and "fake-export" not in caps:
        candidates.append(("D1","audit-docs-readonly",10,"single bounded model"))
        if sources>=2:candidates.append(("D3","audit-agent",8,"bounded cognitive verification and repair for multiple sources"))
        if sources>=4:candidates.append(("D4","audit-map-reduce",5,"independent source partitions"))
    if {"fake-export","audit-docs"}<=caps:
        candidates.append(("D2","audit-docs",0,"explicit simulated export requested"))
    eligible=[];rejected=[]
    for mode,name,score,why in candidates:
        try:
            wf=registry.get(name,"2.0") if registry else defaults[name]
            validate_bounds(wf,b)
            req=estimate(wf)
            require(all(req[u]<=b[u] for u in UNITS),ErrorCode.BUDGET_EXHAUSTED,"estimated initial execution exceeds mandate")
            eligible.append({"mode":mode,"workflow":name,"score":score,"reason":why,"estimate":req})
        except KonductorError as exc:rejected.append({"workflow":name,"code":exc.code.value})
    require(bool(eligible),ErrorCode.BUDGET_EXHAUSTED if candidates else ErrorCode.UNAUTHORIZED,"no eligible mode for mandate")
    chosen=min(eligible,key=lambda r:(r["score"],r["mode"],r["workflow"]))
    if proposed is not None:
        require(isinstance(proposed,str),ErrorCode.INVALID_CONTRACT,"route proposal")
        candidate=next((x for x in eligible if x["workflow"]==proposed),None)
        require(candidate is not None,ErrorCode.UNAUTHORIZED,"proposed workflow is not eligible")
        chosen={**candidate,"reason":"Eligible semantic proposal: "+candidate["reason"]}
    return {**chosen,"eligible":eligible,"rejected":rejected}

def route(eligible,proposed=None):
    require(bool(eligible),ErrorCode.ILLEGAL_TRANSITION,"no eligible route")
    if len(eligible)==1:return eligible[0]
    require(proposed in eligible,ErrorCode.ILLEGAL_TRANSITION,"invalid route")
    return proposed
