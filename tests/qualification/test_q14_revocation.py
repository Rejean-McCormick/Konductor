"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_fresh_policy_blocks_dispatch(case,admit,approve):
    rt,p,_=case;k=rt.kernel;rid=admit("audit-docs")
    k.run_until_blocked(p,rid);approve(rid)
    rt.policy.revoke(p.tenant_id,"FAKE_EXPORT")
    k.run_until_blocked(p,rid)
    assert k.effects(p,rid)[0]["dispatch_count"]==0
