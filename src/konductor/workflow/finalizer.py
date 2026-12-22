"""Assemble a proof-carrying report; cannot manufacture success."""
from konductor.contracts.canonical import dumps,digest
from konductor.contracts.errors import require,ErrorCode
from konductor.domain.models import StepResult

def finalize(artifacts,lease,context,p):
    data=context["data"];channels=data.get("channels",{});mission=context["mission"]
    verdict=channels.get("fact.verdict",{})
    report={"run_id":lease.run_id,"mission_id":mission["mission_id"],"goal":mission["goal"],"locales":mission["locales"],
            "manifest_digest":context["manifest"]["digest"],"workflow":context["manifest"]["workflow"],
            "plan_revision":context.get("plan_revision",1),"active_plan":context.get("plan_workflow",context["manifest"]["workflow"]),"active_plan_digest":digest(context.get("plan_workflow",context["manifest"]["workflow"])),"input_refs":mission["input_refs"],
            "inventory":channels.get("fact.inventory",[]),"findings":channels.get("findings",[]),
            "verdict":verdict,"results":data.get("results",{}),"budget_before_finalization":context.get("budgets",[]),
            "limitations":["Local simulation; no live export"]+list(verdict.get("limitations",[])),
            "evidence_refs":data.get("evidence",[])}
    raw=dumps(report).encode()
    require(len(raw)<=lease.config.get("max_report_bytes",1000000),ErrorCode.BUDGET_EXHAUSTED,"report bound")
    artifact=artifacts.put(p,raw,media_type="application/json",metadata={"run_id":lease.run_id,"kind":"audit-report","manifest_digest":context["manifest"]["digest"]})
    return StepResult(output={"artifact_ref":artifact,"verdict":verdict,"report_digest":digest(report)},
      writes=[{"channel":"fact.report","producer":lease.node_id,"value":artifact}],used={"storage_bytes":len(raw)})
