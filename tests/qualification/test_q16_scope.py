"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_cross_tenant(case,admit):
    from konductor.domain.models import Principal
    rt,p,refs=case;rid=admit();intruder=Principal("foreign","operator")
    with pytest.raises(KonductorError):rt.kernel.inspect(intruder,rid)
    with pytest.raises(KonductorError):rt.artifacts.get(intruder,refs[0])
