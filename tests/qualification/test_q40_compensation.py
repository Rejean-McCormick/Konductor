"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_compensation_requires_new_authorization(case,admit,approve):
    from konductor.hands.compensation import create
    rt,p,_=case;k=rt.kernel;rid=admit("audit-docs")
    k.run_until_blocked(p,rid);approve(rid)
    parent=k.run_until_blocked(p,rid)
    op=k.effects(p,rid)[0]
    assert op["status"]=="CONFIRMED"
    child=create(k,p,rid,op["operation_id"],parent["sequence"])["run_id"]
    assert child!=rid
    assert k.run_until_blocked(p,child)["status"]=="WAITING"
    assert k.effects(p,child)[0]["dispatch_count"]==0
    assert k.effects(p,rid)[0]["status"]=="CONFIRMED"
