"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_benchmark_has_all_modes():
    from konductor.ops.benchmark import benchmark
    report=benchmark(1)
    assert {x["mode"] for x in report["results"]}=={"D0","D1","D2","D3","D4"}
    assert not report["qualification"]
