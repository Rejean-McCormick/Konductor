"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_reserved_command_principal(case):
    rt,p,refs=case;cmd=mission_command(rt,refs,"Synthetic")
    cmd["principal_ref"]=ref("principal","invented")
    with pytest.raises(KonductorError):rt.kernel.submit(p,cmd)
