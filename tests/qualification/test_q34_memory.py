"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_review_and_revoke(case):
    rt,p,refs=case;e=rt.evidence.record(p,refs[0],"Synthetic")
    mid=rt.memory.propose(p,"synthetic unique claim",[e])
    assert not rt.memory.search(p,"unique")
    rt.memory.review(p,mid,True)
    assert rt.memory.search(p,"unique")[0]["candidate_id"]==mid
    rt.memory.revoke(p,mid)
    assert not rt.memory.search(p,"unique")
