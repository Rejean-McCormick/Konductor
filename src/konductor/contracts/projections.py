"""Persist normative ABI projections at admission. Internal scheduling rows remain private."""
from konductor.contracts.records import put,scope
from konductor.contracts.abi import validate
from konductor.contracts.canonical import digest,loads
from konductor.contracts.budgets import vector,quantities
from konductor.contracts.ids import ref
from konductor.domain.channels import Channels

KINDS={"INVENTORY":"DETERMINISTIC","ANALYZE":"MODEL","EVALUATE":"EVALUATOR","EXPORT":"TOOL","FINALIZE":"FINALIZER"}
def publish_plan(tx,p,run_id,workflow,mission,revision,*,parent_task=None,prior=None):
    from konductor.kernel.scheduler import request_quantities
    roots=[n.id for n in workflow.nodes if not n.depends]
    sc=scope(p,mission["input_refs"])
    records=Channels(workflow)
    def save(kind,suffix,value,schema=None):
        return put(tx,p,kind,run_id+"-"+digest(suffix)[:24]+"-"+str(revision),value,run_id=run_id,schema=schema)

    channels=[]
    for c in records.entries.values():
        value_schema=save("schema","channel-"+c.id,{"type":{"list":"array","dict":"object"}[c.value_type]} if c.value_type!="any" else {})
        x={"channel_id":c.id,"value_schema_ref":value_schema,"kind":"APPEND" if c.kind=="APPEND" else "LAST_VALUE","writer_mode":"MULTI" if c.kind=="APPEND" else "SINGLE","visibility":c.visibility,"durability":"CHECKPOINTED","read_scope":sc,"write_scope":sc}
        if c.kind=="APPEND":x["reducer_ref"]=save("reducer","append",{"name":"APPEND","version":"2.0"})
        channels.append(validate("ChannelSpec",x))
    state_schema=save("state-schema","state",{"schema_id":run_id+"-state","version":"2.0","channels":channels},"StateSchema")
    acceptance=mission["acceptance_ref"]
    stop=save("stop-rules","stop",{"criteria":list(workflow.required_criteria),"partial":workflow.allow_partial,"terminal_requires_no_unknown_effects":True})
    policy=save("policy","policy",{"local_only":True,"authority":"runtime-policy"})
    specs=[];edges=[];fan=[]
    tasks=tx.all("SELECT task_id,node_id FROM tasks WHERE tenant=? AND run_id=?",(p.tenant_id,run_id));ids={r["node_id"]:r["task_id"] for r in tasks}
    task_specs=[]
    for n in workflow.nodes:
        contract=save("node-contract",n.id,{"kind":n.kind,"config":n.config,"required":n.required})
        budget=vector(mission["requested_budget"]["currency"],**quantities(request_quantities(n.kind,n.config)))
        specs.append(validate("NodeSpec",{"node_id":n.id,"kind":KINDS.get(n.kind,n.kind),"input_contract":contract,"output_contract":contract,"read_scope":sc,"write_scope":sc,"capability_ref":ref("capability","audit-docs"),"budget_limit":budget,"retry_policy":{"max_attempts":n.max_attempts,"backoff_initial_ms":1000,"backoff_max_ms":60000,"jitter_max_ms":0,"retry_codes":["RETRYABLE_DEPENDENCY","RATE_LIMITED"]}}))
        for dep in n.depends:
            edge={"from_node":dep,"to_node":n.id}
            if n.config.get("when",{}).get("decision")==dep:edge["guard_ref"]=save("guard",n.id,n.config["when"])
            edges.append(edge)
        if n.kind=="FANIN":
            x={"node_id":n.id,"strategy":n.config.get("strategy","ALL_REQUIRED")}
            if "quorum" in n.config:x["quorum"]=n.config["quorum"]
            fan.append(x)
        ts={"task_id":ids[n.id],"plan_revision":revision,"dependencies":[ids[d] for d in n.depends],"input_refs":mission["input_refs"],"output_contract":contract,"acceptance_ref":acceptance,"capability_scope":sc,"reserved_budget":budget,"deadline":mission["deadline"]}
        if parent_task:ts["parent_task_id"]=parent_task
        task_specs.append(validate("TaskSpec",ts))
    # The native DAG may have multiple roots; the entry node is the first stable root and the complete graph is retained.
    wf=save("workflow-spec","workflow",{"workflow_id":workflow.id,"version":workflow.version,"state_schema":state_schema,"entry_node":sorted(roots)[0],"node_specs":specs,"transitions":edges,"stop_rules":stop,"policies":[policy],"fan_in_strategies":fan},"WorkflowSpec")
    rationale=save("rationale","plan",{"kind":"initial" if revision==1 else "extension","workflow_ref":wf})
    pr={"plan_id":run_id+"-plan","revision":revision,"tasks":task_specs,"rationale":rationale,"estimates":mission["requested_budget"],"created_by":p.as_ref()}
    if prior:pr["prior_ref"]=prior
    plan=save("plan","plan",pr,"PlanRevision")
    return {"workflow":wf,"state_schema":state_schema,"plan":plan,"policy":policy,"reducer":save("reducer","journal",{"name":"structural-delta","version":"2.0"})}
def publish_run(tx,p,run_id,thread,workflow,mission,manifest,mandate,parent=None,checkpoint_id=None):
    mf=publish_plan(tx,p,run_id,workflow,mission,1)
    mref=put(tx,p,"mission",run_id,mission,run_id=run_id,schema="MissionRequest")
    policy=mf["policy"]
    rm={"run_id":run_id,"principal_refs":[p.as_ref()],"permitted_scopes":[scope(p,mission["input_refs"])],"allowed_capabilities":mission["requested_capabilities"],"export_policy":policy,"deadline":mission["deadline"],"budget":mission["requested_budget"],"policy_ref":policy}
    mand=put(tx,p,"mandate",run_id,rm,run_id=run_id,schema="RunMandate")
    mode=manifest["mode"] if manifest["mode"] in {"NORMAL","RERUN","FORK_LIVE","FORK_SIMULATION"} else "NORMAL"
    obj={"run_id":run_id,"thread_id":thread,"workflow_ref":mf["workflow"],"schema_refs":[mf["state_schema"]],"reducer_refs":[mf["reducer"]],"agent_refs":manifest.get("agent_refs",[]),"tool_catalog_ref":put(tx,p,"tool-catalog",run_id,{"allowed":mission["requested_capabilities"],"pins":manifest.get("tool_pins",[])},run_id=run_id),"model_profiles":manifest.get("model_profile_refs",[ref("model-profile","local-audit")]),"mode":mode}
    if parent:obj["parent_run_id"]=parent["run_id"]
    if checkpoint_id:obj["fork_checkpoint_id"]=checkpoint_id
    manifest_ref=put(tx,p,"manifest",run_id,obj,run_id=run_id,schema="RunManifest")
    return {"mission_ref":mref,"mandate_ref":mand,"manifest_ref":manifest_ref,"plan_ref":mf["plan"]}
def run_projection(tx,p,row):
    run_id=row["run_id"];refs=loads(row["manifest"]).get("abi_refs")
    if not refs:return None
    result={"run_id":run_id,"thread_id":row["thread_id"],"mission_ref":refs["mission_ref"],"mandate_ref":refs["mandate_ref"],"manifest_ref":refs["manifest_ref"],"status":row["status"],"committed_sequence":row["sequence"],"lifecycle_times":{"created_at":row["created_at"],"updated_at":row["updated_at"]}}
    cp=tx.one("SELECT checkpoint_id,state_hash FROM checkpoints WHERE tenant=? AND run_id=? AND seq=?",(p.tenant_id,run_id,row["sequence"]))
    if cp:result["current_checkpoint_ref"]=ref("checkpoint",cp["checkpoint_id"],"2.0",cp["state_hash"])
    return validate("Run",result)
