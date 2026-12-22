"""Next-phase smoke and regression cases. Intentionally not executed in this delivery."""
import pytest
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.protocol.demo import seed
from konductor.protocol.commands import run_command, mission_command
from konductor.contracts.ids import ref
from konductor.contracts.errors import KonductorError

@pytest.fixture
def local(tmp_path):
    return build_runtime(Config(tmp_path)), local_principal()

def test_readonly_pipeline(local):
    rt, p = local
    rid = seed(rt, p)["run_id"]
    result = rt.kernel.run_until_blocked(p, rid)
    assert result["status"] == "SUCCEEDED"
    assert result["state"]["data"]["channels"]["fact.report"]["kind"] == "artifact"
    assert not rt.kernel.effects(p, rid)

def test_approval_before_dispatch(local):
    rt, p = local
    k = rt.kernel
    rid = seed(rt, p, export=True)["run_id"]
    result = k.run_until_blocked(p, rid)
    assert result["status"] != "SUCCEEDED"
    pending = [a for a in k.approvals(p, rid) if a["status"] == "PENDING"]
    assert len(pending) == 1
    a = pending[0]
    payload = {"approval_ref":ref("approval", a["approval_id"]), "operation_id":a["operation_id"],
               "digest":a["digest"], "decision":"APPROVE", "reason":"Synthetic regression case"}
    cmd = run_command(k, p, rid, "RESOLVE_APPROVAL", payload)
    first=k.command(p,cmd);duplicate=k.command(p,cmd)
    assert duplicate.pop("duplicate") is True and duplicate==first
    assert k.run_until_blocked(p, rid)["status"] == "SUCCEEDED"
    assert len(k.effects(p, rid)) == 1

def test_submit_idempotence(local):
    rt, p = local
    a = rt.artifacts.put(p, b"Synthetic fixture")
    cmd = mission_command(rt, [a], "Check idempotence", workflow="audit-docs-readonly")
    first=rt.kernel.submit(p,cmd);duplicate=rt.kernel.submit(p,cmd)
    assert duplicate.pop("duplicate") is True and duplicate==first

def test_reopen_persistent_runtime(local):
    rt, p = local
    rid = seed(rt, p)["run_id"]
    result = rt.kernel.run_until_blocked(p, rid)
    restored = build_runtime(rt.config)
    assert restored.kernel.inspect(p, rid)["sequence"] == result["sequence"]
    assert restored.kernel.inspect(p, rid)["status"] == result["status"]

def test_tenant_artifact_owner_boundary(local):
    rt, p = local
    a = rt.artifacts.put(p, b"private synthetic fixture")
    from konductor.domain.models import Principal
    with pytest.raises(KonductorError):
        rt.artifacts.get(Principal("other-tenant", "operator"), a)

def test_parallel_workflow(local):
    rt, p = local
    rid = seed(rt, p, parallel=True)["run_id"]
    result = rt.kernel.run_until_blocked(p, rid)
    assert result["status"] in {"WAITING","SUCCEEDED"}
    nodes = {t["node_id"]: t for t in result["state"]["tasks"]}
    assert nodes["analyze-a"]["wave"] == nodes["analyze-b"]["wave"]
