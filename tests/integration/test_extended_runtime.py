"""Regression cases for the second construction batch; full campaign deferred."""
import pytest
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.protocol.demo import DOCUMENTS
from konductor.protocol.commands import mission_command,run_command
from konductor.contracts.ids import ref
from konductor.contracts.canonical import dumps
from konductor.domain.models import Node
from konductor.contracts.errors import KonductorError
from konductor.memory.retention import Retention

@pytest.fixture
def setup(tmp_path):
    rt=build_runtime(Config(tmp_path));p=local_principal()
    refs=[rt.artifacts.put(p,x.encode()) for x in DOCUMENTS.values()]
    return rt,p,refs

@pytest.mark.parametrize("name",["audit-agent","audit-conditional","audit-map-reduce","audit-delegated"])
def test_extended_modes(setup,name):
    rt,p,refs=setup;k=rt.kernel
    rid=k.submit(p,mission_command(rt,refs,"Synthetic audit",workflow=name))["run_id"]
    result=k.run_until_blocked(p,rid)
    assert result["status"]=="SUCCEEDED"
    if name=="audit-conditional":
        assert any(x["status"]=="SUPERSEDED" for x in result["state"]["tasks"])
    if name=="audit-delegated":
        assert len(k.children(p,rid))==1

def test_plan_extension(setup):
    rt,p,refs=setup;k=rt.kernel
    ack=k.submit(p,mission_command(rt,refs,"Synthetic audit"))
    k.extend_plan(p,ack["run_id"],[Node("extra","DETERMINISTIC",("inventory",),config={"value":{"checked":True}})],ack["sequence"])
    result=k.run_until_blocked(p,ack["run_id"])
    assert result["status"]=="SUCCEEDED"
    assert "extra" in result["state"]["data"]["results"]

def test_approval_response_binding(setup):
    rt,p,refs=setup;k=rt.kernel
    rid=k.submit(p,mission_command(rt,refs,"Synthetic audit",workflow="audit-human-review"))["run_id"]
    assert k.run_until_blocked(p,rid)["status"]=="WAITING"
    iid=k.interrupts(p,rid)[0]["interrupt_id"]
    invalid=rt.artifacts.put(p,dumps({"decision":"APPROVE","interrupt_id":"unrelated"}).encode())
    with pytest.raises(KonductorError):k.command(p,run_command(k,p,rid,"RESUME_RUN",{"interrupt_ref":ref("interrupt",iid),"response_ref":invalid}))
    response=rt.artifacts.put(p,dumps({"decision":"APPROVE","interrupt_id":iid}).encode())
    k.command(p,run_command(k,p,rid,"RESUME_RUN",{"interrupt_ref":ref("interrupt",iid),"response_ref":response}))
    assert k.run_until_blocked(p,rid)["status"]=="SUCCEEDED"

def test_revoked_source_blocks_history(setup):
    rt,p,refs=setup;k=rt.kernel
    rid=k.submit(p,mission_command(rt,refs,"Synthetic audit"))["run_id"]
    assert k.run_until_blocked(p,rid)["status"]=="SUCCEEDED"
    Retention(rt.store,rt.artifacts.blobs,rt.clock).revoke_artifact(p,refs[0]["id"],refs[0]["version"])
    with pytest.raises(KonductorError):k.replay(p,rid)

def test_versioned_plan_replacement(setup):
    from konductor.domain.models import Workflow
    rt,p,refs=setup;k=rt.kernel
    wf=Workflow("optional-computation","2.0",(
       Node("inventory","INVENTORY"),
       Node("original","DETERMINISTIC",("inventory",),required=False,config={"value":1}),
       Node("evaluate","EVALUATE",("original",)),
       Node("finalize","FINALIZE",("evaluate",)),
    ))
    rt.registry.register(wf)
    ack=k.submit(p,mission_command(rt,refs,"Synthetic replacement",workflow=wf.id))
    result=k.extend_plan(p,ack["run_id"],[Node("replacement","DETERMINISTIC",("inventory",),config={"value":2})],ack["sequence"],replacements={"original":"replacement"})
    assert result["revision"]==2
    assert len(k.plans(p,ack["run_id"]))==2
    result=k.run_until_blocked(p,ack["run_id"])
    assert result["status"]=="SUCCEEDED"
    assert next(t for t in result["state"]["tasks"] if t["node_id"]=="original")["status"]=="SUPERSEDED"
    assert result["state"]["data"]["channels"]["result.replacement"]==2
