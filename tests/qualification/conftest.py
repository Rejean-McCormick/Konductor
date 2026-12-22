import pytest
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.contracts.ids import FakeClock,ref
from konductor.protocol.demo import DOCUMENTS
from konductor.protocol.commands import mission_command,run_command

@pytest.fixture
def case(tmp_path):
    rt=build_runtime(Config(tmp_path/"runtime"),clock=FakeClock())
    p=local_principal()
    refs=[rt.artifacts.put(p,text.encode()) for text in DOCUMENTS.values()]
    return rt,p,refs

@pytest.fixture
def admit(case):
    rt,p,refs=case
    def create(workflow="audit-docs-readonly"):
        return rt.kernel.submit(p,mission_command(rt,refs,"Synthetic qualification",workflow=workflow))["run_id"]
    return create

@pytest.fixture
def approve(case):
    rt,p,_=case
    def decision(rid,verdict="APPROVE",*,digest=None):
        a=next(x for x in rt.kernel.approvals(p,rid) if x["status"]=="PENDING")
        return rt.kernel.command(p,run_command(rt.kernel,p,rid,"RESOLVE_APPROVAL",{
            "approval_ref":ref("approval",a["approval_id"]),"operation_id":a["operation_id"],
            "digest":digest or a["digest"],"decision":verdict,"reason":"Synthetic review"}))
    return decision
