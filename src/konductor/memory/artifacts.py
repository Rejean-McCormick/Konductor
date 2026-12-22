from konductor.contracts.canonical import dumps,loads
from konductor.contracts.ids import new_id,Clock,ref
from konductor.contracts.states import transition
from konductor.contracts.errors import require,ErrorCode
class Artifacts:
    def __init__(self,store,blobs,clock=None,max_bytes=10_000_000,quotas=None):
        self.store=store;self.blobs=blobs;self.clock=clock or Clock();self.max_bytes=max_bytes;self.quotas=quotas
    def put(self,principal,data:bytes,*,media_type="text/plain",metadata=None,artifact_id=None,version="1.0"):
        principal.check("SUBMIT");require(len(data)<=self.max_bytes,ErrorCode.BUDGET_EXHAUSTED,"artifact limit")
        aid=artifact_id or new_id("artifact");h=self.blobs.put(principal.tenant_id,data)
        with self.store.transaction() as tx:
            old=tx.one("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(principal.tenant_id,aid,version))
            if old:
                require(principal.can_read(old["owner"],aid) and old["content_hash"]==h,ErrorCode.CONFLICT,"immutable artifact")
                return self._ref(old)
            prior=tx.one("SELECT owner FROM artifact_versions WHERE tenant=? AND artifact_id=?",(principal.tenant_id,aid))
            require(not prior or prior["owner"]==principal.principal_id,ErrorCode.UNAUTHORIZED,"version owner")
            if self.quotas:self.quotas.storage(tx,principal.tenant_id,len(data))
            tx.execute("INSERT INTO artifact_versions VALUES(?,?,?,?,?,?,?,?,?,?)",(principal.tenant_id,principal.principal_id,aid,version,h,media_type,len(data),"DRAFT",dumps(metadata or {}),self.clock.now()))
            return self._ref(tx.must("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(principal.tenant_id,aid,version)))
    @staticmethod
    def _ref(row):return ref("artifact",row["artifact_id"],row["version"],row["content_hash"])
    def metadata(self,principal,reference):
        principal.check("READ")
        with self.store.read() as tx:
            row=tx.one("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(principal.tenant_id,reference["id"],reference["version"]))
            require(bool(row) and principal.can_read(row["owner"],reference["id"]) and row["lifecycle"]!="REVOKED",ErrorCode.NOT_FOUND,"resource unavailable")
            require(not reference.get("digest") or reference["digest"]==row["content_hash"],ErrorCode.INTEGRITY_VIOLATION,"ref differs")
            return row
    def get(self,principal,reference):
        row=self.metadata(principal,reference);return self.blobs.get(principal.tenant_id,row["content_hash"])
    def list(self,principal):
        principal.check("READ")
        with self.store.read() as tx:
            rows=tx.all("SELECT * FROM artifact_versions WHERE tenant=? ORDER BY created_at DESC",(principal.tenant_id,))
            return [{"ref":self._ref(x),"media_type":x["media_type"],"lifecycle":x["lifecycle"],"size_bytes":x["size_bytes"]} for x in rows if principal.can_read(x["owner"],x["artifact_id"]) and x["lifecycle"]!="REVOKED"]
    def promote_tx(self,tx,principal,reference,expected,target,evidence_refs):
        principal.check("MEMORY_REVIEW")
        row=tx.must("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(principal.tenant_id,reference["id"],reference["version"]))
        require(row["owner"]==principal.principal_id and row["lifecycle"]==expected,ErrorCode.CONFLICT,"artifact version/lifecycle conflict")
        require(not reference.get("digest") or reference["digest"]==row["content_hash"],ErrorCode.INTEGRITY_VIOLATION,"artifact digest mismatch")
        require(target not in {"APPROVED","LOCKED"} or bool(evidence_refs),ErrorCode.INSUFFICIENT_EVIDENCE,"review evidence required")
        for e in evidence_refs:
            ev=tx.must("SELECT * FROM evidence WHERE tenant=? AND evidence_id=?",(principal.tenant_id,e["id"]))
            require(e["kind"]=="evidence" and e["version"]=="1.0" and principal.can_read(ev["owner"],e["id"]),ErrorCode.NOT_FOUND,"review evidence unavailable")
            source=loads(ev["record"])["source_ref"]
            a=tx.must("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(principal.tenant_id,source["id"],source["version"]))
            require(a["lifecycle"]!="REVOKED" and principal.can_read(a["owner"],source["id"]) and a["content_hash"]==source.get("digest"),ErrorCode.INSUFFICIENT_EVIDENCE,"review source unavailable")
            self.blobs.get(principal.tenant_id,a["content_hash"])
        transition("artifact",expected,target,True)
        review_id=new_id("review")
        tx.execute("INSERT INTO artifact_reviews VALUES(?,?,?,?,?,?,?,?,?)",(principal.tenant_id,row["artifact_id"],row["version"],review_id,principal.principal_id,expected,target,dumps(evidence_refs),self.clock.now()))
        tx.execute("UPDATE artifact_versions SET lifecycle=? WHERE tenant=? AND artifact_id=? AND version=?",(target,principal.tenant_id,reference["id"],reference["version"]))
        return {"ref":self._ref(row),"lifecycle":target,"review_id":review_id}
    def promote(self,principal,reference,expected,target,evidence_refs):
        with self.store.transaction() as tx:
            return self.promote_tx(tx,principal,reference,expected,target,evidence_refs)
