from pathlib import Path
from konductor.contracts.canonical import loads
from konductor.contracts.errors import require,ErrorCode
from konductor.domain.models import Node,Workflow
from .registry import compile_workflow
from .validation import valid_id

def parse_node(n):
    require(isinstance(n,dict) and set(n)<={"id","kind","depends","required","config","max_attempts"} and {"id","kind"}<=set(n),ErrorCode.INVALID_CONTRACT,"node shape")
    deps=n.get("depends",[])
    require(valid_id(n["id"]) and isinstance(n["kind"],str) and isinstance(deps,list) and
            all(valid_id(d) for d in deps) and type(n.get("required",True)) is bool and
            isinstance(n.get("config",{}),dict) and type(n.get("max_attempts",1)) is int,
            ErrorCode.INVALID_CONTRACT,"node field types")
    return Node(n["id"],n["kind"],tuple(deps),n.get("required",True),n.get("config",{}),n.get("max_attempts",1))

def parse_bundle(value):
    require(isinstance(value,dict) and set(value)<={"id","version","nodes","required_criteria","allow_partial"} and {"id","version","nodes"}<=set(value),ErrorCode.INVALID_CONTRACT,"bundle shape")
    require(isinstance(value["nodes"],list) and 0<len(value["nodes"])<=256,ErrorCode.INVALID_CONTRACT,"node count")
    criteria=value.get("required_criteria",["contract","evidence"])
    require(valid_id(value["id"]) and isinstance(value["version"],str) and isinstance(criteria,list) and
            all(valid_id(c) for c in criteria) and type(value.get("allow_partial",False)) is bool,
            ErrorCode.INVALID_CONTRACT,"bundle field types")
    workflow=Workflow(value["id"],value["version"],tuple(parse_node(n) for n in value["nodes"]),tuple(criteria),value.get("allow_partial",False))
    compile_workflow(workflow)
    return workflow

def load_bundle(path):
    raw=Path(path).read_bytes()
    require(len(raw)<=1_000_000,ErrorCode.INVALID_CONTRACT,"bundle too large")
    return parse_bundle(loads(raw))
