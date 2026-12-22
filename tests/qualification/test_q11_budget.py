"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_reservation_rejects_overspend(case,admit):
    from konductor.kernel.reservations import reserve
    rt,p,_=case;rid=admit()
    with rt.store.transaction() as tx:
        row=tx.must("SELECT limit_value FROM budgets WHERE tenant=? AND run_id=? AND unit='model_calls'",(p.tenant_id,rid))
        reserve(tx,p.tenant_id,rid,{"model_calls":row["limit_value"]})
        with pytest.raises(KonductorError) as e:reserve(tx,p.tenant_id,rid,{"model_calls":1})
        assert e.value.code==ErrorCode.BUDGET_EXHAUSTED
