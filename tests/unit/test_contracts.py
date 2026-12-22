"""Prepared for the next qualification phase; not executed in the code-writing batch."""
import pytest
from konductor.contracts.canonical import dumps, digest
from konductor.contracts.errors import KonductorError
from konductor.domain.models import Workflow, Node
from konductor.workflow.registry import compile_workflow

def test_canonical_order():
    assert dumps({"z": 1, "a": [True, None]}) == '{"a":[true,null],"z":1}'
    assert digest({"z": 1, "a": 2}) == digest({"a": 2, "z": 1})

def test_unsafe_number():
    with pytest.raises(KonductorError):
        dumps({"unsafe": 2**53})

def test_compiler_cycle():
    w = Workflow("cycle", "2.0", (Node("a", "DETERMINISTIC", ("b",)), Node("b", "DETERMINISTIC", ("a",))))
    with pytest.raises(KonductorError):
        compile_workflow(w)

def test_compiler_missing_dependency():
    with pytest.raises(KonductorError):
        compile_workflow(Workflow("broken", "2.0", (Node("a", "DETERMINISTIC", ("missing",)),)))
