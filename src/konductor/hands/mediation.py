from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import parse_utc
RESERVED={"tenant_id","tenant","principal","principal_ref","auth_context","secret","secret_handle","policy_ref","scope"}
def check_model_args(args):
    require(isinstance(args,dict),ErrorCode.INVALID_CONTRACT,"tool args must be object")
    def walk(v):
        if isinstance(v,dict):
            require(not (set(v)&RESERVED),ErrorCode.UNAUTHORIZED,"reserved argument")
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(args)
    return args
def authorize(policy,p,tool,binding,now):
    require(tool.simulation or tool.execution_profile=="container-offline" and tool.action=="SANDBOX_EXEC" and p.has(tool.action) and tool.target in p.destinations,ErrorCode.UNAUTHORIZED,"external tool profile disabled")
    decision=policy.decide(p,tool.action,tool.target,binding)
    require(decision["decision"]=="ALLOW",ErrorCode.POLICY_UNAVAILABLE if decision["decision"]=="INDETERMINATE" else ErrorCode.UNAUTHORIZED,"tool policy denied")
    require(parse_utc(decision["expiry"])>parse_utc(now),ErrorCode.UNAUTHORIZED,"policy expired")
    return decision
