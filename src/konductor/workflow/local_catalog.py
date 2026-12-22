"""Reference workflows exercising the advanced native primitives without live effects."""
from konductor.domain.models import Node,Workflow
from konductor.contracts.budgets import quantities,default_budget

def cognitive():
    return Workflow("audit-agent","2.0",(
        Node("inventory","INVENTORY"),
        Node("agent","AGENT",("inventory",),config={"iterations":2}),
        Node("evaluate","EVALUATE",("agent",)),
        Node("finalize","FINALIZE",("evaluate",)),
    ))

def conditional():
    return Workflow("audit-conditional","2.0",(
        Node("inventory","INVENTORY"),
        Node("route","DECISION",("inventory",),config={"channel":"fact.inventory","operator":"nonempty","then":"analyze","otherwise":"empty"}),
        Node("analyze","ANALYZE",("route",),config={"when":{"decision":"route","route":"analyze"}}),
        Node("empty","DETERMINISTIC",("route",),config={"when":{"decision":"route","route":"empty"},"value":{"empty":True}}),
        Node("evaluate","EVALUATE",("analyze","empty")),
        Node("finalize","FINALIZE",("evaluate",)),
    ))

def map_reduce():
    return Workflow("audit-map-reduce","2.0",(
        Node("inventory","INVENTORY"),
        Node("partition","FANOUT",("inventory",),config={"shards":2}),
        Node("worker-a","ANALYZE",("partition",),config={"shard":0,"shards":2,"fanout":"partition"}),
        Node("worker-b","ANALYZE",("partition",),config={"shard":1,"shards":2,"fanout":"partition"}),
        Node("merge","FANIN",("worker-a","worker-b"),config={"members":["worker-a","worker-b"],"strategy":"ALL_REQUIRED"}),
        Node("evaluate","EVALUATE",("merge",)),
        Node("finalize","FINALIZE",("evaluate",)),
    ))

def human_review():
    return Workflow("audit-human-review","2.0",(
        Node("inventory","INVENTORY"),
        Node("analysis","ANALYZE",("inventory",)),
        Node("evaluate","EVALUATE",("analysis",)),
        Node("review","APPROVAL",("evaluate",),config={"question":"Approve this simulated audit report?"}),
        Node("finalize","FINALIZE",("review",)),
    ))

def delegated():
    budget=quantities(default_budget())
    budget.update(model_calls=2,model_input_tokens=10000,model_output_tokens=1000,tool_calls=0,
                  task_count=10,wall_ms=60000,storage_bytes=2000000,max_depth=5,max_fanout=4)
    return Workflow("audit-delegated","2.0",(
        Node("inventory","INVENTORY"),
        Node("delegate","SUBWORKFLOW",("inventory",),config={"workflow_id":"audit-docs-readonly","workflow_version":"2.0","child_budget":budget}),
        Node("analyze","ANALYZE",("delegate",)),
        Node("evaluate","EVALUATE",("analyze",)),
        Node("finalize","FINALIZE",("evaluate",)),
    ))

def inventory():
    return Workflow("audit-inventory","2.0",(Node("inventory","INVENTORY"),Node("evaluate","EVALUATE",("inventory",)),Node("finalize","FINALIZE",("evaluate",))))
def compensate():
    return Workflow("audit-compensation","2.0",(Node("inventory","INVENTORY"),Node("analyze","ANALYZE",("inventory",)),Node("evaluate","EVALUATE",("analyze",)),Node("compensate","TOOL",("evaluate",),config={"tool":"fake-compensate"}),Node("finalize","FINALIZE",("compensate",))))
def catalog():return [cognitive(),conditional(),map_reduce(),human_review(),delegated(),inventory(),compensate()]
