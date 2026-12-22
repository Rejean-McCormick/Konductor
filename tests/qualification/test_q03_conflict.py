"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_stale_command_has_no_mutation(case,admit):
    rt,p,_=case;rid=admit();k=rt.kernel
    cmd=run_command(k,p,rid,"REQUEST_PAUSE",{"reason":"synthetic"})
    k.tick(p,rid)
    before=k.inspect(p,rid)
    with pytest.raises(KonductorError) as err:k.command(p,cmd)
    assert err.value.code==ErrorCode.CONFLICT
    assert k.inspect(p,rid)==before
