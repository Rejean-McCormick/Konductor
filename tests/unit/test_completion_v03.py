"""Written for the deferred qualification campaign. Not executed in V0.3 construction."""
import pytest
from konductor.contracts.canonical import loads,digest
from konductor.contracts.errors import KonductorError
from konductor.kernel.reductions import diff,reduce
from konductor.ops.cells import CellRouter,fair_turns
from konductor.ops.faults import FaultPlan
from konductor.memory.experience import terms
from konductor.hands.registry import ToolDefinition
from konductor.agent.proposals import interpret
from konductor.contracts.ids import ref
@pytest.mark.parametrize("raw",['{"a":1,"a":2}',"1.2","1e2","NaN",'"\\ud800"',"9007199254740992"])
def test_canonical_rejects_ambiguous_input(raw):
    with pytest.raises(KonductorError):loads(raw)
def test_reducer_independent_reconstruction():
    old={"a":{"x":1,"remove":2},"arr":[1]};new={"a":{"x":3,"add":4},"arr":[2]}
    assert reduce(old,diff(old,new))==new
    assert old=={"a":{"x":1,"remove":2},"arr":[1]}
    with pytest.raises(KonductorError):reduce(old,diff(old,new),"unknown")
def test_cells_no_cross_region():
    m={"revision":"1","cells":[{"id":"a","region":"ca","risk_classes":["R2"],"capacity":2}],"tenants":{"t":"a"}}
    router=CellRouter(m,digest(m))
    assert router.select("t",risk="R2",region="ca").id=="a"
    with pytest.raises(KonductorError):router.select("t",risk="R2",region="us")
def test_fair_turns():
    jobs=[{"tenant":"a","id":1},{"tenant":"a","id":2},{"tenant":"b","id":3}]
    assert [x["id"] for x in fair_turns(jobs,["a","b"],3)]==[1,3,2]
def test_fault_plan_deterministic():
    p=FaultPlan({"commit":2});p.hit("commit")
    with pytest.raises(OSError):p.hit("commit")
    p.hit("commit")
def test_unicode_terms():
    assert terms("ÉTÉ café café")=={"été":1,"café":2}
def test_tool_schema():
    tool=ToolDefinition("fake-export","2.1","FAKE_EXPORT","fake-local","R2",object())
    tool.validate_args({"artifact_digest":"a"*64,"simulate_timeout":False})
    with pytest.raises(KonductorError):tool.validate_args({"artifact_digest":"a","simulate_timeout":False,"secret":"bad"})
def test_tool_proposal_never_dispatches():
    proposal={"proposal_id":"proposal-1","task_id":"task-1","agent_ref":ref("agent","local-auditor"),"kind":"TOOL_INTENT","payload_ref":ref("artifact","a"),"evidence_refs":[],"input_checkpoint_ref":ref("checkpoint","c"),"limitations":[]}
    decision=interpret(proposal,{"tool":"fake-export","target_node":"export"},{"allowed_tools":["fake-export"],"allowed_tool_nodes":["export"]},"agent")
    assert decision["dispatch"] is False
