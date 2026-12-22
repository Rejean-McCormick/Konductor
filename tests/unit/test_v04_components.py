import pytest
from konductor.contracts.errors import KonductorError
from konductor.workflow.deterministic import execute
from konductor.protocol.client import Client
from konductor.protocol.http_guard import local_origin_allowed

def test_deterministic_operations():
    data={"input":[{"state":"ok"},{"state":"bad"}]}
    assert execute({"operation":"count","channel":"input"},data)==2
    assert execute({"operation":"filter_equals","channel":"input","field":"state","equals":"ok"},data)==[{"state":"ok"}]

def test_merge_conflict():
    with pytest.raises(KonductorError):execute({"operation":"merge","channel":"a","other_channel":"b"},{"a":{"x":1},"b":{"x":2}})

def test_remote_sdk_requires_tls():
    with pytest.raises(KonductorError):Client("http://example.invalid")

def test_local_origin_parser():
    assert local_origin_allowed("http://localhost:8765")
    assert not local_origin_allowed("http://localhost:8765@evil.invalid")
