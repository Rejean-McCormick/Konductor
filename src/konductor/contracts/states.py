from __future__ import annotations
from importlib.resources import files
from functools import lru_cache
import json
from .errors import ErrorCode, require

@lru_cache
def tables():
    return json.loads(files("konductor.resources").joinpath("TRANSITIONS.json").read_text(encoding="utf-8"))
def terminal(group,status): return status in tables()[group]["terminal"]
def guard_for(group,old,new):
    return next((e["guard"] for e in tables()[group]["transitions"] if e["from"]==old and e["to"]==new),None)
def transition(group,old,new,guard:bool):
    require(bool(guard_for(group,old,new)) and guard,ErrorCode.ILLEGAL_TRANSITION,f"{group}: {old} -> {new}")
    return new
