from __future__ import annotations
from functools import lru_cache
from importlib.resources import files
import json
from jsonschema import Draft202012Validator, FormatChecker
from .errors import KonductorError, ErrorCode
from .canonical import canonical_bytes

@lru_cache
def schema():
    return json.loads(files("konductor.resources").joinpath("KONDUCTOR_ABI.schema.json").read_text(encoding="utf-8"))

@lru_cache
def validator(kind:str):
    if kind not in schema()["$defs"]:
        raise KonductorError(ErrorCode.INVALID_CONTRACT, "unknown record type")
    selected = {"$schema":schema()["$schema"],"$defs":schema()["$defs"],"$ref":"#/$defs/"+kind}
    return Draft202012Validator(selected,format_checker=FormatChecker())

def validate(kind:str,record:dict)->dict:
    try:
        canonical_bytes(record)
        errors=list(validator(kind).iter_errors(record))
    except (TypeError,ValueError) as exc:
        raise KonductorError(ErrorCode.INVALID_CONTRACT,"non-JSON record") from exc
    if errors:
        path="/".join(map(str,errors[0].absolute_path))
        raise KonductorError(ErrorCode.INVALID_CONTRACT, f"invalid {kind} at {path or '/'}")
    return record
