"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_unknown_reconcile_without_second_dispatch(case,admit,approve):
    rt,p,_=case;k=rt.kernel;rid=admit("audit-docs")
    assert k.run_until_blocked(p,rid)["status"]=="WAITING"
    approve(rid);rt.fake_tool.timeout_once=True
    k.run_until_blocked(p,rid)
    effect=k.effects(p,rid)[0]
    assert effect["status"]=="UNKNOWN" and effect["dispatch_count"]==1
    k.command(p,run_command(k,p,rid,"RECONCILE_EFFECT",{"operation_id":effect["operation_id"],"reason":"synthetic reconciliation"}))
    k.run_until_blocked(p,rid)
    assert k.effects(p,rid)[0]["dispatch_count"]==1
    with rt.store.read() as tx:
        assert tx.must("SELECT COUNT(*) AS n FROM fake_effects WHERE tenant=?",(p.tenant_id,))["n"]==1
