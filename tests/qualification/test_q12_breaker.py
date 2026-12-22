"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_only_one_half_open_probe():
    from konductor.ops.circuit import CircuitBreaker
    breaker=CircuitBreaker(failure_threshold=1,cooldown_ms=10)
    breaker.failure(0)
    assert not breaker.allow(9)
    breaker.before(10)
    with pytest.raises(KonductorError):breaker.before(10)
    breaker.success()
    assert breaker.allow(11)
