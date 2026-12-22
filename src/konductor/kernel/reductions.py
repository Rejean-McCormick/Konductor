"""Versioned event reduction independent of full snapshots; deterministic structural delta."""
from copy import deepcopy
from konductor.contracts.canonical import digest
from konductor.contracts.errors import require,ErrorCode

VERSION="2.0"
def diff(previous,current):
    if previous is None:return [{"op":"SET","path":[],"value":current}]
    out=[]
    def walk(a,b,path):
        if digest(a)==digest(b):return
        if isinstance(a,dict) and isinstance(b,dict):
            for k in sorted(set(a)-set(b)):out.append({"op":"DELETE","path":path+[k]})
            for k in sorted(set(b)-set(a)):out.append({"op":"SET","path":path+[k],"value":b[k]})
            for k in sorted(set(a)&set(b)):walk(a[k],b[k],path+[k])
        else:out.append({"op":"SET","path":path,"value":b})
    walk(previous,current,[])
    return out
def reduce(previous,operations,version=VERSION):
    require(version==VERSION and isinstance(operations,list) and len(operations)<=100000,ErrorCode.REPLAY_UNAVAILABLE,"unsupported reducer")
    result=deepcopy(previous)
    for op in operations:
        path=op["path"];require(isinstance(path,list) and all(isinstance(k,str) for k in path) and len(path)<=64,ErrorCode.INVALID_CONTRACT,"reduction path")
        if not path:
            require(op["op"]=="SET",ErrorCode.INVALID_CONTRACT,"root reduction")
            result=deepcopy(op["value"]);continue
        cursor=result
        for key in path[:-1]:
            require(isinstance(cursor,dict) and key in cursor,ErrorCode.INTEGRITY_VIOLATION,"delta missing parent")
            cursor=cursor[key]
        require(isinstance(cursor,dict),ErrorCode.INTEGRITY_VIOLATION,"delta parent not map")
        if op["op"]=="SET":cursor[path[-1]]=deepcopy(op["value"])
        elif op["op"]=="DELETE":
            require(path[-1] in cursor,ErrorCode.INTEGRITY_VIOLATION,"delta missing key")
            del cursor[path[-1]]
        else:require(False,ErrorCode.INVALID_CONTRACT,"delta operation")
    return result
