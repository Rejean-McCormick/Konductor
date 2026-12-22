"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_revoked_source_disables_replay(case,admit):
    rt,p,refs=case;rid=admit();rt.kernel.run_until_blocked(p,rid)
    rt.retention.revoke_artifact(p,refs[0]["id"],refs[0]["version"])
    with pytest.raises(KonductorError):rt.kernel.replay(p,rid)
