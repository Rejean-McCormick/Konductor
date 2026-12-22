from konductor.contracts.ids import new_id,Clock,add_seconds,parse_utc
from konductor.contracts.canonical import dumps,loads
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.states import transition
class Memory:
    def __init__(self,store,evidence,clock=None):self.store=store;self.evidence=evidence;self.clock=clock or Clock()
    def propose(self,p,claim,evidence_refs,ttl_seconds=3600):
        p.check("SUBMIT");require(bool(evidence_refs) and 0<ttl_seconds<=86400*365,ErrorCode.INVALID_CONTRACT,"evidence and bounded TTL required")
        for e in evidence_refs:self.evidence.verify(p,e)
        mid=new_id("memory");rec={"claim":claim,"evidence_refs":evidence_refs}
        with self.store.transaction() as tx:tx.execute("INSERT INTO memory_candidates VALUES(?,?,?,?,?,?)",(p.tenant_id,p.principal_id,mid,"CANDIDATE",add_seconds(self.clock.now(),ttl_seconds),dumps(rec)))
        return mid
    def review(self,p,id,accept):
        p.check("MEMORY_REVIEW")
        with self.store.read() as tx:row=tx.must("SELECT * FROM memory_candidates WHERE tenant=? AND candidate_id=?",(p.tenant_id,id))
        require(row["owner"]==p.principal_id and row["status"]=="CANDIDATE" and parse_utc(row["expiry"])>parse_utc(self.clock.now()),ErrorCode.UNAUTHORIZED,"candidate unavailable")
        if accept:
            for e in loads(row["record"])["evidence_refs"]:self.evidence.verify(p,e)
        with self.store.transaction() as tx:
            cur=tx.must("SELECT status FROM memory_candidates WHERE tenant=? AND candidate_id=?",(p.tenant_id,id))
            require(cur["status"]=="CANDIDATE",ErrorCode.CONFLICT,"review conflict")
            new="VERIFIED" if accept else "REJECTED";transition("memory",cur["status"],new,True)
            tx.execute("UPDATE memory_candidates SET status=? WHERE tenant=? AND candidate_id=?",(new,p.tenant_id,id))
            if accept:
                from konductor.memory.experience import index
                index(tx,p,"memory",id,"1",str(loads(row["record"])["claim"]))
                transition("memory","VERIFIED","ADMITTED",True);tx.execute("UPDATE memory_candidates SET status='ADMITTED' WHERE tenant=? AND candidate_id=?",(p.tenant_id,id))
        return "ADMITTED" if accept else "REJECTED"
    def search(self,p,query,limit=10):
        p.check("READ")
        with self.store.read() as tx:
            rows=tx.all("SELECT * FROM memory_candidates WHERE tenant=? AND owner=? AND status='ADMITTED' AND expiry>? ORDER BY candidate_id",(p.tenant_id,p.principal_id,self.clock.now()))
        from konductor.memory.experience import terms
        results=[];needles=set(terms(query))
        for row in rows:
            rec=loads(row["record"])
            try:
                for e in rec["evidence_refs"]:self.evidence.verify(p,e)
            except Exception:continue
            score=len(needles & set(terms(str(rec["claim"]))))
            if score:results.append((score,{"candidate_id":row["candidate_id"],**rec}))
        return [x[1] for x in sorted(results,key=lambda x:(-x[0],x[1]["candidate_id"]))[:max(0,min(limit,100))]]
    def revoke(self,p,id):
        p.check("MEMORY_REVIEW")
        with self.store.transaction() as tx:
            row=tx.must("SELECT * FROM memory_candidates WHERE tenant=? AND candidate_id=?",(p.tenant_id,id))
            require(row["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"owner required")
            transition("memory",row["status"],"REVOKED",True)
            tx.execute("UPDATE memory_candidates SET status='REVOKED' WHERE tenant=? AND candidate_id=?",(p.tenant_id,id))
            tx.execute("DELETE FROM retrieval_terms WHERE tenant=? AND kind='memory' AND item_id=?",(p.tenant_id,id))
