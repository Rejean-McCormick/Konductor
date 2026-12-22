"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_illegal_transition():
    from konductor.contracts.states import transition
    with pytest.raises(KonductorError) as err:transition("run","SUCCEEDED","READY",True)
    assert err.value.code==ErrorCode.ILLEGAL_TRANSITION

def test_empty_acceptance_cannot_compile():
    from dataclasses import replace
    from konductor.workflow.registry import audit_workflow,compile_workflow
    with pytest.raises(KonductorError):compile_workflow(replace(audit_workflow(export=False),required_criteria=()))
