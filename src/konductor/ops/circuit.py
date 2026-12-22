"""Thread-safe circuit breaker with a single half-open probe."""
from dataclasses import dataclass,field
from threading import Lock
from konductor.contracts.errors import require,ErrorCode

@dataclass
class CircuitBreaker:
    failure_threshold:int=3
    cooldown_ms:int=30000
    failures:int=0
    opened_at:int|None=None
    _probing:bool=False
    _lock:Lock=field(default_factory=Lock,repr=False)

    def allow(self,now_ms):
        with self._lock:
            return self.opened_at is None or (now_ms-self.opened_at>=self.cooldown_ms and not self._probing)

    def before(self,now_ms):
        with self._lock:
            require(self.opened_at is None or (now_ms-self.opened_at>=self.cooldown_ms and not self._probing),ErrorCode.RETRYABLE_DEPENDENCY,"circuit open")
            if self.opened_at is not None:self._probing=True

    def success(self):
        with self._lock:
            self.failures=0
            self.opened_at=None
            self._probing=False

    def failure(self,now_ms):
        with self._lock:
            self.failures+=1
            if self._probing or self.failures>=self.failure_threshold:self.opened_at=now_ms
            self._probing=False
