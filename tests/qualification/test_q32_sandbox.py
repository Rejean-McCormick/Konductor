"""The isolated container test requires a separately authorized real runtime."""
import pytest
from konductor.contracts.errors import KonductorError
from konductor.adapters.integrations.mcp import Adapter

def test_unconfigured_external_adapter_fails_closed():
    with pytest.raises(KonductorError):Adapter().request({},{"decision":"ALLOW"})

@pytest.mark.sandbox_real
def test_real_container_gate():
    pytest.skip("Supply owner-pinned sandbox image and real isolation fixture; not a local simulated PASS.")
