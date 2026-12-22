"""Deferred end-to-end acceptance candidates; not run during construction."""
import pytest
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.protocol.commands import mission_command
from konductor.protocol.demo import DOCUMENTS
from konductor.contracts.records import resolve
from konductor.contracts.errors import KonductorError
from konductor.contracts.ids import ref
@pytest.fixture
def runtime(tmp_path):
    rt=build_runtime(Config(tmp_path));p=local_principal();refs=[rt.artifacts.put(p,x.encode()) for x in DOCUMENTS.values()]
    return rt,p,refs
def test_abi_and_reducer(runtime):
    rt,p,refs=runtime;ack=rt.kernel.submit(p,mission_command(rt,refs,"Synthetic"))
    run=rt.kernel.inspect(p,ack["run_id"])
    with rt.store.read() as tx:
        assert resolve(tx,p,run["abi"]["manifest_ref"])["run_id"]==ack["run_id"]
    assert rt.kernel.run_until_blocked(p,ack["run_id"])["status"]=="SUCCEEDED"
    assert rt.kernel.replay(p,ack["run_id"])["reducer_verified"]
def test_relay_idempotency(runtime):
    rt,p,refs=runtime;rid=rt.kernel.submit(p,mission_command(rt,refs,"Synthetic"))["run_id"]
    rt.kernel.run_until_blocked(p,rid)
    while rt.relay.tick(p.tenant_id):pass
    assert rt.matrix.get(p,rid)["lag"]==0
def test_explicit_experience(runtime):
    rt,p,refs=runtime;e=rt.evidence.record(p,refs[0],"Synthetic source")
    x=rt.experience.propose(p,"Audit documentaire",["Inspecter le contrat"],[e])
    assert not rt.experience.search(p,"audit")
    rt.experience.review(p,x["id"],x["version"],x["digest"],True)
    assert rt.experience.search(p,"audit")[0]["digest"]==x["digest"]
    rt.retention.revoke_artifact(p,refs[0]["id"],refs[0]["version"])
    assert not rt.experience.search(p,"audit")
def test_restore_review_requires_quarantine(runtime,tmp_path):
    from konductor.ops.backup import backup_local,restore_quarantined,review_restore
    rt,p,refs=runtime;rid=rt.kernel.submit(p,mission_command(rt,refs,"Synthetic"))["run_id"]
    rt.kernel.run_until_blocked(p,rid)
    backup=tmp_path/"sibling-backup";dest=tmp_path/"sibling-restore"
    # backup destination must be outside the blob folder
    backup_local(rt,backup);restore_quarantined(backup,dest)
    assert review_restore(dest)["activation_allowed"]
