from dataclasses import asdict
from konductor.domain.models import Workflow,Node
from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.errors import require,ErrorCode
KINDS={"INVENTORY","ANALYZE","EVALUATE","EXPORT","FINALIZE","DETERMINISTIC","MODEL","AGENT","TOOL","DECISION","APPROVAL","FANOUT","FANIN","SUBWORKFLOW","EVALUATOR","FINALIZER"}
def compile_workflow(w):
    nodes={n.id:n for n in w.nodes}
    require(len(nodes)==len(w.nodes) and bool(nodes),ErrorCode.INVALID_CONTRACT,"duplicate/missing nodes")
    visiting=set();done=set()
    def visit(key):
        require(key in nodes,ErrorCode.INVALID_CONTRACT,"unknown dependency")
        require(key not in visiting,ErrorCode.INVALID_CONTRACT,"cycle")
        if key in done:return
        visiting.add(key);n=nodes[key]
        require(n.kind in KINDS and 1<=n.max_attempts<=10,ErrorCode.INVALID_CONTRACT,"unsupported node/attempt bounds")
        for d in n.depends:visit(d)
        visiting.remove(key);done.add(key)
    for key in nodes:visit(key)
    from .validation import validate_nodes
    validate_nodes(w,nodes)
    from konductor.domain.channels import Channels
    Channels(w)
    raw=asdict(w);return {"workflow":raw,"digest":digest(raw)}
def from_record(r):return Workflow(r["id"],r["version"],tuple(Node(n["id"],n["kind"],tuple(n.get("depends",[])),n.get("required",True),n.get("config",{}),n.get("max_attempts",1)) for n in r["nodes"]),tuple(r.get("required_criteria",["contract","evidence"])),r.get("allow_partial",False))
class WorkflowRegistry:
    def __init__(self,store):self.store=store
    def register(self,workflow):
        data=compile_workflow(workflow)
        with self.store.transaction() as tx:
            old=tx.one("SELECT digest FROM catalog_versions WHERE kind='workflow' AND id=? AND version=?",(workflow.id,workflow.version))
            if old:require(old["digest"]==data["digest"],ErrorCode.CONFLICT,"version immutable")
            else:tx.execute("INSERT INTO catalog_versions VALUES(?,?,?,?,?,?)",("workflow",workflow.id,workflow.version,data["digest"],dumps(data["workflow"]),1))
        return data
    def get(self,id,version):
        with self.store.read() as tx:r=tx.one("SELECT * FROM catalog_versions WHERE kind='workflow' AND id=? AND version=? AND enabled=1",(id,version))
        require(bool(r),ErrorCode.NOT_FOUND,"workflow unavailable")
        w=from_record(loads(r["record"]));require(compile_workflow(w)["digest"]==r["digest"],ErrorCode.INTEGRITY_VIOLATION,"workflow altered")
        return w
    def list(self):
        with self.store.read() as tx:return tx.all("SELECT id,version,digest FROM catalog_versions WHERE kind='workflow' AND enabled=1 ORDER BY id,version")
def audit_workflow(*,parallel=False,export=True):
    nodes=[Node("inventory","INVENTORY")]
    if parallel:nodes += [Node("analyze-a","ANALYZE",("inventory",),config={"shard":0,"shards":2}),Node("analyze-b","ANALYZE",("inventory",),config={"shard":1,"shards":2})];deps=("analyze-a","analyze-b")
    else:nodes.append(Node("analyze","ANALYZE",("inventory",)));deps=("analyze",)
    nodes.append(Node("evaluate","EVALUATE",deps))
    if export:nodes.append(Node("export","EXPORT",("evaluate",),required=False,config={"tool":"fake-export"}))
    nodes.append(Node("finalize","FINALIZE",("export",) if export else ("evaluate",)))
    return Workflow("audit-docs-parallel" if parallel else ("audit-docs" if export else "audit-docs-readonly"),"2.0",tuple(nodes),allow_partial=export)
