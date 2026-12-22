"""Canonical JSON profile for integral, finite JSON records (no floating point)."""
from __future__ import annotations
import hashlib, json
from .errors import ErrorCode, KonductorError
MAX_SAFE = 2**53-1

def _encode(value):
    if value is None: return "null"
    if value is True: return "true"
    if value is False: return "false"
    if isinstance(value, int):
        if abs(value)>MAX_SAFE: raise KonductorError(ErrorCode.INVALID_CONTRACT,"integer outside ABI safe range")
        return str(value)
    if isinstance(value,str):
        try: value.encode('utf-8',errors='strict')
        except UnicodeError as exc: raise KonductorError(ErrorCode.INVALID_CONTRACT,"invalid Unicode") from exc
        return json.dumps(value, ensure_ascii=False, separators=(',',':'))
    if isinstance(value,(list,tuple)): return '['+','.join(_encode(v) for v in value)+']'
    if isinstance(value,dict):
        if not all(isinstance(k,str) for k in value): raise KonductorError(ErrorCode.INVALID_CONTRACT,"keys must be strings")
        # JCS orders string properties by UTF-16 code units.
        try: keys=sorted(value,key=lambda k:k.encode("utf-16-be"))
        except UnicodeError as exc: raise KonductorError(ErrorCode.INVALID_CONTRACT,"invalid key") from exc
        return '{'+','.join(_encode(k)+':'+_encode(value[k]) for k in keys)+'}'
    raise KonductorError(ErrorCode.INVALID_CONTRACT,"only integer-valued JSON permitted by native ABI")

def canonical_bytes(value)->bytes: return _encode(value).encode("utf-8")
def digest(value)->str: return hashlib.sha256(canonical_bytes(value)).hexdigest()
def blob_digest(value:bytes)->str: return hashlib.sha256(value).hexdigest()
def dumps(value)->str: return canonical_bytes(value).decode()
def loads(value):
    """Reject duplicate keys, NaN, fractions, exponent numbers and invalid Unicode at ingress."""
    def pairs(items):
        d={}
        for key,value in items:
            if key in d:raise KonductorError(ErrorCode.INVALID_CONTRACT,"duplicate JSON property")
            d[key]=value
        return d
    def reject(_):raise KonductorError(ErrorCode.INVALID_CONTRACT,"number outside integral ABI")
    try:
        obj=json.loads(value,object_pairs_hook=pairs,parse_float=reject,parse_constant=reject)
        canonical_bytes(obj)
        return obj
    except (ValueError,TypeError,UnicodeError,RecursionError) as exc:
        raise KonductorError(ErrorCode.INVALID_CONTRACT,"invalid canonical JSON") from exc
