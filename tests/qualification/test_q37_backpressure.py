from konductor.ops.circuit import CircuitBreaker

def test_breaker_cooldown():
    b=CircuitBreaker(failure_threshold=2,cooldown_ms=100)
    b.failure(10);b.failure(20)
    assert not b.allow(119) and b.allow(120)
