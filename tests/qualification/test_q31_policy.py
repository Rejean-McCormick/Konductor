"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_authority_unavailable(case):
    rt,p,refs=case;rt.policy.available=False
    with pytest.raises(KonductorError):rt.kernel.submit(p,mission_command(rt,refs,"Synthetic"))
