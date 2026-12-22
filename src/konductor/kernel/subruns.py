"""Read-only delegated subruns with separate durable lineage and a parent reservation."""
from dataclasses import replace
from konductor.contracts.budgets import UNITS,vector
from konductor.contracts.canonical import dumps,loads
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import new_id,ref,parse_utc
from konductor.domain.models import StepResult
from konductor.kernel.journal import owner_run,event
from konductor.workflow.registry import compile_workflow

FORBIDDEN={"EXPORT","TOOL","APPROVAL"}

def check_child(registry,node,parent_budget):
    cfg=node.config;b=cfg["child_budget"]
    require(all(b[u]<=parent_budget[u] for u in UNITS) and b["max_depth"]<parent_budget["max_depth"],ErrorCode.BUDGET_EXHAUSTED,"child mandate must decrease depth")
    child=registry.get(cfg["workflow_id"],cfg["workflow_version"])
    require(not any(n.kind in FORBIDDEN for n in child.nodes),ErrorCode.UNAUTHORIZED,"child profile permits bounded local read-only work")
    from konductor.kernel.planner import validate_bounds
    validate_bounds(child,b)
    # Recursive admission decreases the depth bound at each level.
    for n in child.nodes:
        if n.kind=="SUBWORKFLOW":check_child(registry,n,b)
    return child

def execute_child(kernel,p,lease,context):
    cfg=lease.config;mission=context["mission"];budget=cfg["child_budget"]
    child_scope=replace(p,actions=p.actions & frozenset({"READ","SUBMIT","CONTROL"}),destinations=frozenset())
    # Parent reservation covers all child consumables. No child-controlled destinations or capabilities.
    child=kernel.registry.get(cfg["workflow_id"],cfg["workflow_version"])
    require(not any(n.kind in FORBIDDEN for n in child.nodes),ErrorCode.UNAUTHORIZED,"child side effects forbidden")
    compiled=compile_workflow(child)
    with kernel.store.transaction() as tx:
        parent=owner_run(tx,p,lease.run_id)
        attempt=tx.must("SELECT * FROM attempts WHERE tenant=? AND attempt_id=?",(p.tenant_id,lease.attempt_id))
        require(parent["status"]=="RUNNING" and parent["generation"]==lease.generation and attempt["status"]=="STARTED" and attempt["fence"]==lease.fence and parse_utc(attempt["lease_until"])>parse_utc(kernel.clock.now()),ErrorCode.STALE_FENCE,"subrun lease expired")
        old=tx.one("SELECT * FROM subruns WHERE tenant=? AND parent_run_id=? AND parent_task_id=?",(p.tenant_id,lease.run_id,lease.task_id))
        if old:
            require(old["workflow_digest"]==compiled["digest"],ErrorCode.INTEGRITY_VIOLATION,"child revision changed")
            child_id=old["child_run_id"]
        else:
            scoped={**mission,"mission_id":new_id("mission"),"goal":cfg.get("goal",mission["goal"]),
                    "requested_budget":vector(mission["requested_budget"]["currency"],**budget),"deadline":parent["deadline"],
                    "workflow_ref":ref("workflow",child.id,child.version,compiled["digest"]),
                    "requested_capabilities":[ref("capability","audit-docs")]}
            ack=kernel._create_tx(tx,child_scope,scoped,child,compiled,parent=parent,mode="SUBRUN")
            child_id=ack["run_id"]
            tx.execute("INSERT INTO subruns VALUES(?,?,?,?,?,?)",(p.tenant_id,lease.run_id,lease.task_id,child_id,compiled["digest"],dumps(budget)))
            event(tx,p.tenant_id,lease.run_id,"ChildRunAdmitted",{"child_run_id":child_id,"parent_task":lease.task_id},kernel.clock.now())
    # No lock/transaction held during child evaluation.
    status=kernel.run_until_blocked(child_scope,child_id,max_ticks=min(budget["task_count"]+10,256),_parent_lease=lease)
    consumed={b["unit"]:b["used"] for b in status["state"]["budgets"]}
    unknown={b["unit"]:b["uncertain"]+b["reserved"] for b in status["state"]["budgets"]}
    consumed["task_count"]+=1
    consumed["wall_ms"]=0 # outer Kernel records elapsed wall time once
    unknown["wall_ms"]=0
    output={"child_run_id":child_id,"status":status["status"],"report_ref":status["state"]["data"]["channels"].get("fact.report"),
            "verdict":status["state"]["data"]["channels"].get("fact.verdict")}
    if status["status"]!="SUCCEEDED":
        from konductor.kernel.cancellation import request_cancel_tree,close_tree
        from konductor.contracts.states import terminal
        if not terminal("run",status["status"]):
            with kernel.store.transaction() as tx:
                request_cancel_tree(tx,p.tenant_id,child_id,kernel.clock.now(),"child did not reach terminal within delegated execution")
                close_tree(tx,p.tenant_id,child_id,kernel.clock.now())
        return StepResult(output=output,failure="CHILD_RUN_NOT_ACCEPTED",used=consumed,uncertain=unknown)
    return StepResult(output=output,writes=[{"channel":"result."+lease.node_id,"producer":lease.node_id,"value":output}],
                      evidence=status["state"]["data"].get("evidence",[]),used=consumed,uncertain=unknown)
