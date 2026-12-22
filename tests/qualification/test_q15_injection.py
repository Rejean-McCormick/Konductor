"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_untrusted_proposal_cannot_add_tool():
    from konductor.hands.mediation import check_model_args
    with pytest.raises(KonductorError):check_model_args({"tenant_id":"other","secret":"synthetic"})
