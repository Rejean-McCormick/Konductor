"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_missing_owner_profiles_stay_disabled(tmp_path):
    from konductor.adapters.integrations.catalog import inspect_profiles
    status=inspect_profiles(tmp_path)
    assert len(status["profiles"])==7
    assert not status["live_enabled"] and all(not x["activation"] for x in status["profiles"])
