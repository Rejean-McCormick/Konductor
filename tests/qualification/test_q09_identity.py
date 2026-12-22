"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_duplicate_and_changed_digest(case):
    rt,p,refs=case;k=rt.kernel
    cmd=mission_command(rt,refs,"same")
    first=k.submit(p,cmd);again=k.submit(p,cmd)
    assert again["duplicate"] and again["run_id"]==first["run_id"]
    cmd["payload"]["goal"]="different"
    with pytest.raises(KonductorError) as e:k.submit(p,cmd)
    assert e.value.code==ErrorCode.CONFLICT
