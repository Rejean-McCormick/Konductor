"""Versioned, owner-controlled plan evolution at a durable safe boundary."""
from konductor.kernel.journal import owner_run,event
from konductor.kernel.planner import validate_delta, validate_bounds
from konductor.workflow.registry import from_record
from konductor.contracts.canonical import loads,dumps,digest
from konductor.contracts.ids import new_id
from konductor.contracts.errors import require,ErrorCode
from konductor.kernel.transitions import change

SAFE_KINDS={"DETERMINISTIC","ANALYZE","AGENT"}
def extend_plan(store,p,run_id,new_nodes,expected_sequence,clock,*,replacements=None):
    with store.transaction() as tx:
        return extend_plan_tx(tx,p,run_id,new_nodes,clock,expected_sequence=expected_sequence,replacements=replacements)

def extend_plan_tx(tx,p,run_id,new_nodes,clock,expected_sequence,from_barrier=False,*,replacements=None):
    p.check("CONTROL")
    replacements=replacements or {}
    require(all(n.kind in SAFE_KINDS for n in new_nodes),ErrorCode.UNAUTHORIZED,"unsafe delta capability")
    r=owner_run(tx,p,run_id)
    require(r["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"owner required")
    require(r["status"] in ({"READY","RUNNING"} if from_barrier else {"READY"}) and r["sequence"]==expected_sequence,ErrorCode.CONFLICT,"plan requires ready boundary")
    latest=tx.must("SELECT * FROM plans WHERE tenant=? AND run_id=? ORDER BY revision DESC LIMIT 1",(p.tenant_id,run_id))
    tasks=tx.all("SELECT * FROM tasks WHERE tenant=? AND run_id=?",(p.tenant_id,run_id))
    budget={x["unit"]:x["limit_value"] for x in tx.all("SELECT * FROM budgets WHERE tenant=? AND run_id=?",(p.tenant_id,run_id))}
    workflow=from_record(loads(latest["record"]))
    indexed={x["node_id"]:x for x in tasks}
    old_specs={n.id:n for n in workflow.nodes}
    incoming={n.id:n for n in new_nodes}
    require(new_nodes and len(incoming)==len(new_nodes) and not set(incoming)&set(indexed),ErrorCode.CONFLICT,"new nodes must have unique identities")
    require(not any(x["status"]=="RUNNING" for x in tasks),ErrorCode.CONFLICT,"active task blocks plan change")
    require(all(x["status"]=="PLANNED" for x in tasks if x["kind"] in {"EVALUATE","EVALUATOR","FINALIZE","FINALIZER"}),ErrorCode.CONFLICT,"evaluation or finalization already started")
    mission=loads(r["mission"])
    allowed={x["id"] for x in mission["requested_capabilities"]}
    for n in new_nodes:
        if n.kind in {"ANALYZE","AGENT"}:
            require("audit-docs" in allowed,ErrorCode.UNAUTHORIZED,"cognitive capability not admitted")
            require(n.config.get("provider_id","fake-local")=="fake-local",ErrorCode.UNAUTHORIZED,"delta cannot add remote model access")
        require(not n.config.get("when"),ErrorCode.INVALID_CONTRACT,"delta must be evaluated unconditionally")
    # Supersede only untouched optional leaf computation. Preserve the old task and its history;
    # a fresh required replacement must carry the same kind and dependencies.
    require(not from_barrier or not replacements,ErrorCode.UNAUTHORIZED,"model proposal cannot supersede")
    require(len(set(replacements.values()))==len(replacements),ErrorCode.INVALID_CONTRACT,"replacement must be unique")
    for old_id,new_id_value in replacements.items():
        require(old_id in indexed and new_id_value in incoming,ErrorCode.INVALID_CONTRACT,"unknown replacement endpoint")
        old=indexed[old_id]; spec=old_specs[old_id]; new=incoming[new_id_value]
        require(old["status"]=="PLANNED" and old["tries"]==0 and not old["required"] and spec.kind in SAFE_KINDS and
                not spec.config.get("when") and new.kind==spec.kind and new.required and set(spec.depends)<=set(new.depends),
                ErrorCode.CONFLICT,"replacement requires unstarted optional computation and equal-or-stricter prerequisites")
        require(all(old_id not in n.depends or n.kind in {"EVALUATE","EVALUATOR"} for n in workflow.nodes),
                ErrorCode.CONFLICT,"cannot supersede a referenced intermediate node")
        require(all(old_id not in n.depends for n in new_nodes),ErrorCode.CONFLICT,"new computation cannot consume superseded output")
    compiled=validate_delta(workflow,new_nodes,{x["node_id"] for x in tasks if x["status"]=="COMPLETED"},budget["max_fanout"],budget["max_depth"],budget["task_count"])
    # Verify every requirement on the complete new graph, not only the additions.
    resulting=from_record(compiled["workflow"])
    validate_bounds(resulting,budget)
    rev=latest["revision"]+1
    tx.execute("INSERT INTO plans VALUES(?,?,?,?)",(p.tenant_id,run_id,rev,dumps(compiled["workflow"])))
    for n in new_nodes:
        tx.execute("INSERT INTO tasks(tenant,run_id,task_id,node_id,kind,status,depends,config,required,max_attempts) VALUES(?,?,?,?,?,?,?,?,?,?)",(p.tenant_id,run_id,new_id("task"),n.id,n.kind,"PLANNED",dumps(list(n.depends)),dumps(n.config),int(n.required),n.max_attempts))
    for n in compiled["workflow"]["nodes"]:
        if n["kind"] in {"EVALUATE","EVALUATOR"}:
            tx.execute("UPDATE tasks SET depends=? WHERE tenant=? AND run_id=? AND node_id=?",(dumps(n["depends"]),p.tenant_id,run_id,n["id"]))
    for old_id in replacements:
        change(tx,p.tenant_id,run_id,"task",indexed[old_id]["task_id"],"SUPERSEDED",now=clock.now())
    from konductor.kernel.scheduler import refresh_ready
    if not from_barrier:refresh_ready(tx,p.tenant_id,run_id)
    from konductor.contracts.projections import publish_plan
    from konductor.contracts.ids import ref
    prior_id=run_id+"-"+digest("plan")[:24]+"-"+str(latest["revision"])
    prior=tx.must("SELECT digest FROM runtime_records WHERE tenant=? AND kind='plan' AND id=? AND version='2.0'",(p.tenant_id,prior_id))
    prov=publish_plan(tx,p,run_id,resulting,mission,rev,prior=ref("plan",prior_id,"2.0",prior["digest"]))
    event(tx,p.tenant_id,run_id,"PlanAccepted",{"revision":rev,"digest":compiled["digest"],"nodes":[n.id for n in new_nodes],"replacements":replacements,"abi_plan_ref":prov["plan"]},clock.now())
    return {"revision":rev,"digest":compiled["digest"],"plan_ref":prov["plan"],"replacements":replacements}
