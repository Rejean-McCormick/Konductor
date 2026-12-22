"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_cancel_fences_active_attempt(case,admit):
    rt,p,_=case;k=rt.kernel;rid=admit()
    lease=k.scheduler.claim(p,rid)
    k.command(p,run_command(k,p,rid,"CANCEL_RUN",{"reason":"synthetic cancellation"}))
    from konductor.domain.models import StepResult
    with pytest.raises(KonductorError):k.committer.pending(p,lease,StepResult())
    rt.clock.advance(61)
    assert k.tick(p,rid)["status"]=="CANCELLED"
