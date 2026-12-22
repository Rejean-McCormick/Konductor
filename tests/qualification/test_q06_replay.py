"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_replay_no_provider_or_effect(case,admit):
    rt,p,_=case;k=rt.kernel;rid=admit()
    k.run_until_blocked(p,rid)
    def forbidden(*a,**kw):raise AssertionError("replay dispatched")
    rt.provider.invoke=forbidden;rt.fake_tool.execute=forbidden
    original=k.inspect(p,rid);r=k.replay(p,rid)
    assert r["reducer_verified"] and r["sequence"]==original["sequence"]
    assert k.inspect(p,rid)==original
