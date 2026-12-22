"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_projection_lag_does_not_advance_kernel(case,admit):
    rt,p,_=case;rid=admit();k=rt.kernel
    before=k.inspect(p,rid)
    assert rt.matrix.get(p,rid)["lag"]==before["sequence"]
    assert rt.matrix.refresh(p,rid)["lag"]==0
    assert k.inspect(p,rid)==before
