"""Simulation fork from explicit checkpoint. Deltas may narrow, never expand the original mandate."""
from dataclasses import replace
from konductor.contracts.canonical import loads,digest
from konductor.contracts.budgets import UNITS
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import new_id,add_seconds,ref
from konductor.workflow.registry import from_record,compile_workflow

def fork_mission(kernel,p,run,checkpoint,payload):
    old=loads(run["mission"]);mandate=loads(run["mandate"])
    p=replace(p,actions=p.actions&frozenset(mandate["actions"]),destinations=p.destinations&frozenset(mandate["destinations"]))
    p.check("SUBMIT")
    require(not any(c["id"] in {"model-egress","sandbox-exec"} for c in old["requested_capabilities"]),ErrorCode.UNAUTHORIZED,"simulation fork cannot carry live egress or sandbox authority")
    mission={**old,"mission_id":new_id("mission"),"deadline":add_seconds(kernel.clock.now(),3600)}
    delta={}
    if "delta_ref" in payload:
        ref_=payload["delta_ref"];require(ref_["kind"]=="artifact",ErrorCode.INVALID_CONTRACT,"fork delta artifact")
        delta=loads(kernel.artifacts.get(p,ref_))
        require(isinstance(delta,dict) and set(delta)<={"goal","input_refs","requested_budget","locales","workflow_ref"},ErrorCode.UNAUTHORIZED,"delta expands mandate")
        if "input_refs" in delta:require(all(r in old["input_refs"] for r in delta["input_refs"]),ErrorCode.UNAUTHORIZED,"fork source expansion")
        if "requested_budget" in delta:
            b=delta["requested_budget"];a=old["requested_budget"]
            require(b["currency"]==a["currency"] and all(type(b[u]) is int and 0<=b[u]<=a[u] for u in UNITS),ErrorCode.BUDGET_EXHAUSTED,"fork budget expansion")
        if "workflow_ref" in delta:
            require(delta["workflow_ref"]["id"]==old.get("workflow_ref",{}).get("id") and delta["workflow_ref"]["version"]==old.get("workflow_ref",{}).get("version"),ErrorCode.UNAUTHORIZED,"fork cannot silently introduce capabilities")
        mission.update(delta)
    state=checkpoint["state"]
    workflow=from_record((state.get("active_plan") or state["manifest"])["workflow"])
    if any(t["status"]=="SUPERSEDED" and not next((n.config.get("when") for n in workflow.nodes if n.id==t["node_id"]),None) for t in state["tasks"]):
        require(False,ErrorCode.CONFLICT,"manual supersession requires explicit replan before fork")
    compiled=compile_workflow(workflow)
    kernel._admission(p,mission)
    from konductor.kernel.planner import validate_bounds
    validate_bounds(workflow,mission["requested_budget"])
    # Never inherit a historical effect, model output from changed sources or an unpinned old runtime.
    branch=checkpoint if not delta and checkpoint["state"]["manifest"].get("runtime_version")==__import__("konductor").__version__ else None
    return p,mission,workflow,compiled,branch
def inherit_pure(workflow,checkpoint):
    # Conservatively reuse only a dependency-closed deterministic inventory and literal steps.
    state=checkpoint["state"];tasks={x["node_id"]:x for x in state["tasks"]}
    selected=set()
    changed=True
    while changed:
        changed=False
        for n in workflow.nodes:
            t=tasks.get(n.id)
            if n.id not in selected and t and t["status"]=="COMPLETED" and n.kind in {"INVENTORY","DETERMINISTIC"} and set(n.depends)<=selected:
                selected.add(n.id);changed=True
    old=state["data"];channels={}
    if any(n.kind=="INVENTORY" and n.id in selected for n in workflow.nodes) and "fact.inventory" in old["channels"]:channels["fact.inventory"]=old["channels"]["fact.inventory"]
    for n in workflow.nodes:
        if n.id in selected and "result."+n.id in old["channels"]:channels["result."+n.id]=old["channels"]["result."+n.id]
    data={"channels":channels,"results":{k:v for k,v in old["results"].items() if k in selected},"evidence":old["evidence"] if "fact.inventory" in channels else []}
    return {k:tasks[k] for k in selected},data
