"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_wrong_binding_no_dispatch(case,admit,approve):
    rt,p,_=case;k=rt.kernel;rid=admit("audit-docs")
    k.run_until_blocked(p,rid)
    with pytest.raises(KonductorError):approve(rid,digest="0"*64)
    assert k.effects(p,rid)[0]["dispatch_count"]==0
    approve(rid,"REJECT");k.run_until_blocked(p,rid)
    assert k.effects(p,rid)[0]["dispatch_count"]==0
