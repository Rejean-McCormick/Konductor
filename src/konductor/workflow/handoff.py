from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.budgets import UNITS
from konductor.contracts.ids import new_id
def make_handoff(parent_scope,child_scope,goal,inputs,evidence,budget,parent_budget):
    require(set(child_scope.get("actions",[]))<=set(parent_scope.get("actions",[])) and set(child_scope.get("destinations",[]))<=set(parent_scope.get("destinations",[])) and child_scope["tenant_id"]==parent_scope["tenant_id"],ErrorCode.UNAUTHORIZED,"delegation expansion")
    require(all(budget.get(u,0)<=parent_budget.get(u,0) for u in UNITS),ErrorCode.BUDGET_EXHAUSTED,"child budget exceeds parent")
    require(child_scope.get("resource_refs",[])==[r for r in child_scope.get("resource_refs",[]) if r in parent_scope.get("resource_refs",[])],ErrorCode.UNAUTHORIZED,"child references exceed parent")
    return {"handoff_id":new_id("handoff"),"goal":goal,"inputs":inputs,"evidence_refs":evidence,"scope":child_scope,"budget":budget}
