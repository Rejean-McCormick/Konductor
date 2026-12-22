"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_changed_blob_rejected(case):
    rt,p,refs=case
    from konductor.contracts.canonical import blob_digest
    addr=blob_digest(rt.artifacts.get(p,refs[0]))
    rt.artifacts.blobs.path(p.tenant_id,addr).write_bytes(b"tampered synthetic blob")
    with pytest.raises(KonductorError):rt.artifacts.get(p,refs[0])
