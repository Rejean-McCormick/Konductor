"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_report_and_evidence(case,admit):
    rt,p,_=case;rid=admit()
    result=rt.kernel.run_until_blocked(p,rid)
    assert result["status"]=="SUCCEEDED"
    channels=result["state"]["data"]["channels"]
    assert channels["fact.verdict"]["decision"]=="ACCEPT"
    report=loads(rt.artifacts.get(p,channels["fact.report"]))
    assert report["evidence_refs"] and report["verdict"]["decision"]=="ACCEPT"
