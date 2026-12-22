"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_locale_not_authority(case):
    rt,p,refs=case
    cmd=mission_command(rt,refs,"Synthetic",locale="en")
    a=rt.kernel.submit(p,cmd)
    other=mission_command(rt,refs,"Synthetic",locale="fr-CA")
    b=rt.kernel.submit(p,other)
    assert rt.kernel.run_until_blocked(p,a["run_id"])["status"]==rt.kernel.run_until_blocked(p,b["run_id"])["status"]
