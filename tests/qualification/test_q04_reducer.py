"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_order_independent_append():
    from konductor.kernel.reducer import reduce_writes
    rows=[{"channel":"findings","operation":"APPEND","producer":"b","value":[2]},
          {"channel":"findings","operation":"APPEND","producer":"a","value":[1]}]
    assert reduce_writes({},rows)==reduce_writes({},list(reversed(rows)))
