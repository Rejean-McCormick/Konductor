"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_duplicate_and_fraction_reject():
    for raw in ('{"a":1,"a":2}','{"a":1.5}','{"a":1e1}'):
        with pytest.raises(KonductorError):loads(raw)
