from .errors import require,ErrorCode
UNITS=("model_input_tokens","model_output_tokens","model_calls","tool_calls","task_count","wall_ms","storage_bytes","max_fanout","max_depth","cost_micros")
def vector(currency="CAD",**kwargs):
    require(set(kwargs)<=set(UNITS),ErrorCode.INVALID_CONTRACT,"unknown budget unit")
    r={k:kwargs.get(k,0) for k in UNITS};r["currency"]=currency
    require(all(isinstance(r[k],int) and not isinstance(r[k],bool) and r[k]>=0 for k in UNITS),ErrorCode.INVALID_CONTRACT,"invalid quantity")
    return r
def default_budget(): return vector(model_input_tokens=24000,model_output_tokens=4000,model_calls=20,tool_calls=20,task_count=100,wall_ms=1800000,storage_bytes=10000000,max_fanout=16,max_depth=8)
def quantities(v):
    require(isinstance(v,dict) and set(v)<=(set(UNITS)|{"currency"}),ErrorCode.INVALID_CONTRACT,"budget vector fields")
    result={k:v.get(k,0) for k in UNITS}
    require(all(type(x) is int and 0<=x<=2**53-1 for x in result.values()),ErrorCode.INVALID_CONTRACT,"budget quantities")
    return result
def can_reserve(limit,used,reserved,uncertain,requested):
    return all(used.get(k,0)+reserved.get(k,0)+uncertain.get(k,0)+requested.get(k,0)<=limit.get(k,0) for k in UNITS)
