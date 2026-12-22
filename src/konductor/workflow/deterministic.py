"""Bounded native deterministic operations; no eval, filesystem, network or model calls."""
from konductor.contracts.canonical import digest, canonical_bytes
from konductor.contracts.errors import require,ErrorCode

OPERATIONS={"literal","select","count","project","merge","digest","filter_equals"}

def _path(value,path):
    require(isinstance(path,list) and len(path)<=16,ErrorCode.INVALID_CONTRACT,"path bound")
    for part in path:
        if isinstance(value,dict) and isinstance(part,str) and part in value:
            value=value[part]
        elif isinstance(value,list) and type(part) is int and 0<=part<len(value):
            value=value[part]
        else:
            require(False,ErrorCode.INVALID_CONTRACT,"deterministic path not found")
    return value

def validate_config(config):
    op=config.get("operation","literal")
    require(op in OPERATIONS,ErrorCode.INVALID_CONTRACT,"deterministic operation")
    if op=="literal":return
    require(isinstance(config.get("channel"),str) and 0<len(config["channel"])<=128,
            ErrorCode.INVALID_CONTRACT,"source channel required")
    if "path" in config:
        require(isinstance(config["path"],list) and len(config["path"])<=16 and all(isinstance(x,str) or type(x) is int for x in config["path"]),ErrorCode.INVALID_CONTRACT,"invalid source path")
    if op=="project":
        require(isinstance(config.get("fields"),list) and 0<len(config["fields"])<=128 and all(isinstance(x,str) for x in config["fields"]),ErrorCode.INVALID_CONTRACT,"projection fields")
    if op=="filter_equals":
        require(isinstance(config.get("field"),str) and "equals" in config,ErrorCode.INVALID_CONTRACT,"filter criterion")
    if op=="merge":
        require(isinstance(config.get("other_channel"),str),ErrorCode.INVALID_CONTRACT,"second source")

def execute(config,channels):
    validate_config(config)
    op=config.get("operation","literal")
    if op=="literal":
        value=config.get("value",{})
    else:
        require(config["channel"] in channels,ErrorCode.INVALID_CONTRACT,"source channel unavailable")
        source=_path(channels[config["channel"]],config.get("path",[]))
        require(len(canonical_bytes(source))<=1_000_000,ErrorCode.BUDGET_EXHAUSTED,"deterministic input bound")
        if op=="select":value=source
        elif op=="count":
            require(isinstance(source,(list,dict,str)),ErrorCode.INVALID_CONTRACT,"count requires container")
            value=len(source)
        elif op=="digest":value=digest(source)
        elif op=="project":
            require(isinstance(source,dict) and set(config["fields"])<=set(source),ErrorCode.INVALID_CONTRACT,"projection unavailable")
            value={k:source[k] for k in config["fields"]}
        elif op=="filter_equals":
            require(isinstance(source,list) and len(source)<=10000,ErrorCode.INVALID_CONTRACT,"filter requires bounded array")
            value=[item for item in source if isinstance(item,dict) and config["field"] in item and canonical_bytes(item[config["field"]])==canonical_bytes(config["equals"])]
        elif op=="merge":
            other=channels.get(config["other_channel"])
            require(isinstance(source,dict) and isinstance(other,dict) and not set(source)&set(other),ErrorCode.CONFLICT,"merge collision")
            value={**source,**other}
    require(len(canonical_bytes(value))<=1_000_000,ErrorCode.BUDGET_EXHAUSTED,"deterministic result bound")
    return value
