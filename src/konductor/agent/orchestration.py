from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import digest
from konductor.contracts.abi import validate
class BoundedAgent:
    """Cognitive episode: produces proposals, never applies writes or dispatches tools."""
    def __init__(self,spec):self.spec=spec
    def run(self,initial,propose,check,budget_steps):
        require(type(budget_steps) is int and budget_steps>0,ErrorCode.BUDGET_EXHAUSTED,"episode bound")
        seen=set();history=[];feedback=initial
        for i in range(min(self.spec.max_iterations,budget_steps)):
            proposal=propose(feedback)
            validate("AgentProposal",proposal)
            h=digest(proposal)
            if h in seen:return {"status":"STAGNATED","history":history}
            seen.add(h);verdict=check(proposal);history.append({"iteration":i+1,"proposal":proposal,"verdict":verdict})
            if verdict.get("decision")=="ACCEPT":return {"status":"PROPOSED","proposal":proposal,"history":history}
            if verdict.get("decision") not in {"REPAIR"}:return {"status":"BLOCKED","history":history}
            feedback=verdict
        return {"status":"BUDGET_EXHAUSTED","history":history}
