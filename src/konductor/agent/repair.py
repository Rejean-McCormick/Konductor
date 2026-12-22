from konductor.contracts.canonical import digest
def repair_decision(verdict,history,max_iterations,budget_remaining):
    issues=[x for x in verdict.get("criteria_results",[]) if x.get("status")!="PASS"]
    signature=digest(issues)
    if not issues:return {"action":"ACCEPT","signature":signature}
    if len(history)>=max_iterations or signature in history or budget_remaining<=0:return {"action":"STOP","signature":signature}
    return {"action":"REPAIR","signature":signature,"criteria":[x["criterion_id"] for x in issues]}
