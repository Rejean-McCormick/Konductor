"""Pure, bounded control nodes. No expressions, eval, network, or state mutation."""
from konductor.contracts.canonical import digest
from konductor.contracts.errors import require, ErrorCode
from konductor.domain.models import StepResult

def decision(lease, context):
    cfg=lease.config
    channels=context["data"].get("channels",{})
    name=cfg["channel"]
    present=name in channels
    value=channels.get(name)
    op=cfg.get("operator","equals")
    if op=="exists":
        matches=present
    elif op=="equals":
        matches=present and digest(value)==digest(cfg["equals"])
    elif op=="nonempty":
        matches=present and bool(value)
    else:
        require(False,ErrorCode.INVALID_CONTRACT,"unsupported decision operator")
    route=cfg["then"] if matches else cfg["otherwise"]
    result={"route":route,"condition_matched":matches,"source_channel":name}
    return StepResult(output=result,writes=[{"channel":"result.decision."+lease.node_id,"producer":lease.node_id,"value":result}])

def fanout(lease,context):
    """Partition only admitted refs; the graph declares bounded consumers."""
    refs=context["mission"]["input_refs"]
    count=lease.config["shards"]
    parts=[{"shard":i,"refs":refs[i::count]} for i in range(count)]
    result={"partitions":parts,"source_count":len(refs)}
    return StepResult(output=result,writes=[{"channel":"result.fanout."+lease.node_id,"producer":lease.node_id,"value":result}])

def fanin(lease,context):
    cfg=lease.config;results=context["data"].get("results",{})
    members=cfg["members"]
    completed=[{"node_id":n,"output":results[n]["output"]} for n in members if results.get(n,{}).get("status")=="COMPLETED"]
    missing=[n for n in members if n not in {x["node_id"] for x in completed}]
    strategy=cfg.get("strategy","ALL_REQUIRED")
    minimum=len(members) if strategy=="ALL_REQUIRED" else cfg.get("quorum",1)
    payload={"members":completed,"missing":missing,"strategy":strategy}
    if len(completed)<minimum:
        return StepResult(output=payload,failure="FANIN_QUORUM_NOT_MET")
    return StepResult(output=payload,writes=[{"channel":"result."+lease.node_id,"producer":lease.node_id,"value":payload}])
