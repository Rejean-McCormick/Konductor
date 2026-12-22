from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.ids import new_id,Clock,ref
from konductor.contracts.errors import require,ErrorCode
class EvidenceService:
    def __init__(self,store,artifacts,clock=None):self.store=store;self.artifacts=artifacts;self.clock=clock or Clock()
    def record(self,principal,source,observation,method="content_digest",sensitivity="local"):
        source=self.artifacts._ref(self.artifacts.metadata(principal,source))
        self.artifacts.get(principal,source)
        eid=new_id("evidence");rec={"evidence_id":eid,"type":"source_observation","source_ref":source,"revision":source["version"],"observation":observation,"verification_method":method,"sensitivity":sensitivity,"verified_at":self.clock.now()}
        with self.store.transaction() as tx:tx.execute("INSERT INTO evidence VALUES(?,?,?,?)",(principal.tenant_id,eid,principal.principal_id,dumps(rec)))
        return ref("evidence",eid,"1.0",digest(rec))
    def verify(self,principal,reference):
        principal.check("READ")
        require(reference.get("kind")=="evidence" and reference.get("version")=="1.0",ErrorCode.INVALID_CONTRACT,"evidence reference")
        with self.store.read() as tx:
            row=tx.one("SELECT * FROM evidence WHERE tenant=? AND evidence_id=?",(principal.tenant_id,reference["id"]))
            require(bool(row) and principal.can_read(row["owner"],reference["id"]),ErrorCode.NOT_FOUND,"evidence unavailable")
            record=loads(row["record"])
            require(not reference.get("digest") or reference["digest"]==digest(record),ErrorCode.INTEGRITY_VIOLATION,"evidence digest mismatch")
        self.artifacts.get(principal,record["source_ref"]);return record
