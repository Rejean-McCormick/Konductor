from __future__ import annotations
from enum import StrEnum
from uuid import uuid4

class ErrorCode(StrEnum):
    INVALID_CONTRACT="INVALID_CONTRACT"; UNAUTHORIZED="UNAUTHORIZED"; POLICY_UNAVAILABLE="POLICY_UNAVAILABLE"
    ILLEGAL_TRANSITION="ILLEGAL_TRANSITION"; STALE_FENCE="STALE_FENCE"; CONFLICT="CONFLICT"
    BUDGET_EXHAUSTED="BUDGET_EXHAUSTED"; DEADLINE_EXCEEDED="DEADLINE_EXCEEDED"
    RETRYABLE_DEPENDENCY="RETRYABLE_DEPENDENCY"; EFFECT_UNKNOWN="EFFECT_UNKNOWN"
    APPROVAL_EXPIRED="APPROVAL_EXPIRED"; INSUFFICIENT_EVIDENCE="INSUFFICIENT_EVIDENCE"
    REPLAY_UNAVAILABLE="REPLAY_UNAVAILABLE"; CURSOR_EXPIRED="CURSOR_EXPIRED"; CANCELLED="CANCELLED"
    NOT_FOUND="NOT_FOUND"; RATE_LIMITED="RATE_LIMITED"; INTEGRITY_VIOLATION="INTEGRITY_VIOLATION"

class KonductorError(Exception):
    def __init__(self, code: ErrorCode | str, message: str = "", retryability: str="NEVER"):
        self.code = ErrorCode(code)
        self.message = message or self.code.value
        self.retryability = retryability
        self.correlation_id = uuid4().hex
        super().__init__(f"{self.code}: {self.message}")
    def envelope(self) -> dict:
        return {"code": self.code.value, "message_key": self.code.value.lower(),
                "correlation_id": self.correlation_id, "retryability": self.retryability}

def require(condition: bool, code: ErrorCode | str, message: str) -> None:
    if not condition:
        raise KonductorError(code, message)
