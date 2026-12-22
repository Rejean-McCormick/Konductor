"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_without_evidence_no_accept(case):
    rt,p,refs=case
    evaluator=rt.kernel.executor.evaluator
    assert evaluator.evaluate(p,[],[],refs)["decision"]!="ACCEPT"
