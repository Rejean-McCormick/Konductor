"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_sdk_cursor_validation():
    from konductor.protocol.client import Client
    class Stub(Client):
        def inspect(self,run_id):return {"sequence":3}
        def events(self,run_id,after=0,limit=200,**kw):return [{"seq":1},{"seq":3}]
    with pytest.raises(KonductorError):list(Stub().iter_events("run"))
