"""Local console/API permission checks; graphical browser qualification deferred."""
import pytest
from konductor.protocol.api import create_app

def test_read_without_bearer_denied(case):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    rt,_,_=case
    c=TestClient(create_app(rt,"synthetic-token-for-local-qualification"))
    assert c.get("/v2/runs").status_code==401
    assert c.get("/").status_code==200
