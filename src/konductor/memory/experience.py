"""Evidence-bound, immutable experience recipes; lexical retrieval with scope-first filtering."""
import re,unicodedata
from collections import Counter
from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.ids import new_id,add_seconds
from konductor.contracts.errors import require,ErrorCode,KonductorError

def terms(value):
    return Counter(re.findall(r"[^\W_]{2,}",unicodedata.normalize("NFKC",value).casefold())[:2048])
def index(tx,p,kind,id,version,value):
    tx.execute("DELETE FROM retrieval_terms WHERE tenant=? AND owner=? AND kind=? AND item_id=? AND version=?",(p.tenant_id,p.principal_id,kind,id,version))
    for term,count in sorted(terms(value).items()):
        tx.execute("INSERT INTO retrieval_terms VALUES(?,?,?,?,?,?,?)",(p.tenant_id,p.principal_id,kind,id,version,term,min(count,32)))
def rank(tx,p,kind,query):
    needles=terms(query);scores={}
    for term in needles:
        for row in tx.all("SELECT item_id,version,weight FROM retrieval_terms WHERE tenant=? AND owner=? AND kind=? AND term=?",(p.tenant_id,p.principal_id,kind,term)):
            key=(row["item_id"],row["version"]);scores[key]=scores.get(key,0)+row["weight"]
    return sorted(scores,key=lambda key:(-scores[key],key))
class Experience:
    def __init__(self,store,evidence,clock):self.store=store;self.evidence=evidence;self.clock=clock
    def propose(self,p,title,steps,evidence_refs,ttl=86400,previous=None):
        p.check("SUBMIT")
        require(isinstance(title,str) and 1<=len(title)<=256 and isinstance(steps,list) and 1<=len(steps)<=32 and all(isinstance(s,str) and 1<=len(s)<=2048 for s in steps) and isinstance(evidence_refs,list) and 1<=len(evidence_refs)<=64 and type(ttl) is int and 1<=ttl<=365*86400,ErrorCode.INVALID_CONTRACT,"recipe bounds")
        verified=[self.evidence.verify(p,e) for e in evidence_refs]
        with self.store.transaction() as tx:
            id=new_id("experience");version="1"
            if previous:
                prior=tx.must("SELECT * FROM experience_index WHERE tenant=? AND owner=? AND experience_id=? AND version=?",(p.tenant_id,p.principal_id,previous["id"],previous["version"]))
                require(prior["digest"]==previous["digest"] and prior["status"]=="ADMITTED",ErrorCode.CONFLICT,"invalid recipe parent")
                id=prior["experience_id"];version=str(int(prior["version"])+1)
            rec={"title":title,"steps":steps,"evidence_refs":evidence_refs,"evidence_digests":[digest(e) for e in verified],"previous":previous}
            h=digest(rec);tx.execute("INSERT INTO experience_index VALUES(?,?,?,?,?,?,?,?)",(p.tenant_id,p.principal_id,id,version,dumps(rec),h,"CANDIDATE",add_seconds(self.clock.now(),ttl)))
        return {"id":id,"version":version,"digest":h}
    def review(self,p,id,version,expected_digest,accept):
        p.check("MEMORY_REVIEW");require(type(accept) is bool,ErrorCode.INVALID_CONTRACT,"review decision")
        with self.store.transaction() as tx:
            row=tx.must("SELECT * FROM experience_index WHERE tenant=? AND owner=? AND experience_id=? AND version=?",(p.tenant_id,p.principal_id,id,version))
            rec=loads(row["record"])
            require(row["digest"]==expected_digest==digest(rec) and row["status"]=="CANDIDATE" and row["expires_at"]>self.clock.now(),ErrorCode.CONFLICT,"recipe changed or expired")
            if accept:
                require([digest(self.evidence.verify(p,x)) for x in rec["evidence_refs"]]==rec["evidence_digests"],ErrorCode.INTEGRITY_VIOLATION,"recipe provenance changed")
                index(tx,p,"experience",id,version,rec["title"]+" "+" ".join(rec["steps"]))
            status="ADMITTED" if accept else "REJECTED"
            tx.execute("UPDATE experience_index SET status=? WHERE tenant=? AND experience_id=? AND version=?",(status,p.tenant_id,id,version))
        return {"status":status}
    def search(self,p,query,limit=10):
        p.check("READ");out=[]
        require(isinstance(query,str) and len(query)<=4096 and type(limit) is int and 1<=limit<=100,ErrorCode.INVALID_CONTRACT,"query bounds")
        with self.store.read() as tx:
            for id,version in rank(tx,p,"experience",query):
                row=tx.one("SELECT * FROM experience_index WHERE tenant=? AND owner=? AND experience_id=? AND version=? AND status='ADMITTED' AND expires_at>?",(p.tenant_id,p.principal_id,id,version,self.clock.now()))
                if not row:continue
                rec=loads(row["record"])
                try:
                    if [digest(self.evidence.verify(p,x)) for x in rec["evidence_refs"]]!=rec["evidence_digests"]:continue
                except KonductorError:continue
                out.append({"id":id,"version":version,"digest":row["digest"],**rec,"trusted_as_instruction":False})
                if len(out)>=limit:break
        return out
    def revoke(self,p,id,version):
        p.check("MEMORY_REVIEW")
        with self.store.transaction() as tx:
            row=tx.must("SELECT status FROM experience_index WHERE tenant=? AND owner=? AND experience_id=? AND version=?",(p.tenant_id,p.principal_id,id,version))
            tx.execute("UPDATE experience_index SET status='REVOKED' WHERE tenant=? AND experience_id=? AND version=?",(p.tenant_id,id,version))
            tx.execute("DELETE FROM retrieval_terms WHERE tenant=? AND owner=? AND kind='experience' AND item_id=? AND version=?",(p.tenant_id,p.principal_id,id,version))
        return {"status":"REVOKED"}
