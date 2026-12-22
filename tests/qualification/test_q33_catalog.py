"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_tool_schema_rejects_unlisted_args(case):
    rt,p,_=case
    tool=rt.hands.registry.get("fake-export")
    with pytest.raises(KonductorError):tool.validate_args({"artifact_digest":"a"*64,"simulate_timeout":False,"destination":"unapproved"})
