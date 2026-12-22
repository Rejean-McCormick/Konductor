from konductor.contracts.ids import new_id,ref,add_seconds
from konductor.contracts.budgets import default_budget
def mission_command(runtime,refs,goal,*,workflow="audit-docs-readonly",locale="fr-CA",budget=None):
    caps=[ref("capability","audit-docs")]
    for n in runtime.registry.get(workflow,"2.0").nodes:
        if n.kind in {"EXPORT","TOOL"}:
            cap=ref("capability",runtime.hands.registry.get(n.config.get("tool","fake-export")).capability)
            if cap not in caps:caps.append(cap)
        if n.config.get("provider_id","fake-local") not in {"fake-local","auto"} and ref("capability","model-egress") not in caps:caps.append(ref("capability","model-egress"))
    return {"command_id":new_id("command"),"schema_version":"2.0","type":"SUBMIT_MISSION",
            "payload":{"schema_version":"2.0","mission_id":new_id("mission"),"goal":goal,"input_refs":refs,
                       "acceptance_ref":ref("acceptance","audit-local"),"requested_budget":budget or default_budget(),
                       "locales":{"ui":locale,"source":[locale],"lexical":locale,"production":locale},"requested_capabilities":caps,
                       "deadline":add_seconds(runtime.clock.now(),1800),"workflow_ref":ref("workflow",workflow)}}
def run_command(kernel,p,run_id,kind,payload):
    current=kernel.inspect(p,run_id)
    return {"schema_version":"2.0","type":kind,"command_id":new_id("command"),"target_ref":ref("run",run_id),"expected_sequence":current["sequence"],"payload":payload}
