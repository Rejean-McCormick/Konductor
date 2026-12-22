"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_reopen_schema_and_journal(case,admit):
    from konductor.bootstrap import build_runtime
    rt,p,_=case;rid=admit();rt.kernel.run_until_blocked(p,rid)
    before=rt.kernel.replay(p,rid)
    reopened=build_runtime(rt.config,clock=rt.clock)
    assert reopened.kernel.replay(p,rid)["chain_hash"]==before["chain_hash"]
