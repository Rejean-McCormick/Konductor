"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_pending_recovery(case,admit):
    rt,p,_=case;k=rt.kernel;rid=admit()
    lease=k.scheduler.claim(p,rid)
    from konductor.domain.models import StepResult
    result=StepResult(output={"synthetic":True},used={"task_count":1,"wall_ms":1})
    k.committer.pending(p,lease,result)
    watermark=k.inspect(p,rid)["sequence"]
    k.committer.barrier(p,rid)
    end=k.inspect(p,rid)
    assert end["sequence"]>watermark
    assert not k.committer.barrier(p,rid)
