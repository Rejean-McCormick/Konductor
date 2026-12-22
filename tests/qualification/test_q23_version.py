"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_catalog_revision_immutable(case):
    from dataclasses import replace
    rt,_,_=case;wf=rt.registry.get("audit-docs-readonly","2.0")
    with pytest.raises(KonductorError):rt.registry.register(replace(wf,allow_partial=True))
