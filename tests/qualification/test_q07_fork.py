"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_simulation_fork_retains_parent(case,admit):
    rt,p,_=case;k=rt.kernel;rid=admit()
    k.run_until_blocked(p,rid)
    source=k.inspect(p,rid);cp=k.checkpoints(p,rid)[-1]
    ack=k.command(p,run_command(k,p,rid,"FORK_SIMULATION",{"checkpoint_ref":ref("checkpoint",cp["checkpoint_id"]),"simulation_profile_ref":ref("profile","local-sim")}))
    assert ack["run_id"]!=rid
    assert k.inspect(p,rid)==source
    assert k.inspect(p,ack["run_id"])["state"]["parent_run"]==rid
