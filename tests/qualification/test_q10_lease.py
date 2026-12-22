"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_expired_lease_cannot_commit(case,admit):
    rt,p,_=case;rid=admit();k=rt.kernel
    lease=k.scheduler.claim(p,rid)
    rt.clock.advance(61)
    from konductor.kernel.recovery import recover
    recover(rt.store,p,rid,rt.clock)
    from konductor.domain.models import StepResult
    with pytest.raises(KonductorError) as e:k.committer.pending(p,lease,StepResult())
    assert e.value.code==ErrorCode.STALE_FENCE
