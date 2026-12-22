from konductor.contracts.canonical import dumps
from konductor.contracts.errors import require,ErrorCode
def reduce_writes(state,writes):
    state=dict(state);seen=set()
    for w in sorted(writes,key=lambda v:(v["channel"],v["producer"],v.get("index",0))):
        channel=w["channel"];op=w.get("operation","SET");value=w["value"]
        require(channel.startswith("result.") or channel.startswith("fact.") or channel=="findings",ErrorCode.UNAUTHORIZED,"channel not writable")
        if op=="SET":
            require(channel not in seen,ErrorCode.CONFLICT,"single writer conflict");state[channel]=value;seen.add(channel)
        elif op=="APPEND":
            old=state.get(channel,[]);require(isinstance(old,list) and isinstance(value,list),ErrorCode.INVALID_CONTRACT,"append values")
            state[channel]=old+value
        else:require(False,ErrorCode.INVALID_CONTRACT,"unknown reducer")
    return state
