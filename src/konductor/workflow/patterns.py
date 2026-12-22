from konductor.domain.models import Node,Workflow
from konductor.contracts.errors import require,ErrorCode
from .registry import compile_workflow
def parallel_map_reduce(workflow_id,shards,kind="ANALYZE"):
    require(type(shards) is int and 1<=shards<=16,ErrorCode.INVALID_CONTRACT,"shard bound")
    nodes=[Node("inventory","INVENTORY")]
    nodes.extend(Node(f"worker-{i}",kind,("inventory",),config={"shard":i,"shards":shards}) for i in range(shards))
    nodes.append(Node("evaluate","EVALUATE",tuple(f"worker-{i}" for i in range(shards))))
    nodes.append(Node("finalize","FINALIZE",("evaluate",)))
    w=Workflow(workflow_id,"2.0",tuple(nodes));compile_workflow(w);return w
def sequence(workflow_id,operations):
    nodes=[];previous=None
    for i,op in enumerate(operations):
        nid=f"step-{i}";nodes.append(Node(nid,op["kind"],(previous,) if previous else (),config=op.get("config",{})));previous=nid
    w=Workflow(workflow_id,"2.0",tuple(nodes));compile_workflow(w);return w
