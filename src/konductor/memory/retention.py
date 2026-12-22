"""Transitive logical revocation and explicit offline, digest-bound purge planning."""
from konductor.contracts.ids import Clock,new_id
from konductor.contracts.canonical import loads,dumps,digest
from konductor.contracts.errors import require,ErrorCode
class Retention:
    def __init__(self,store,blobs,clock=None):self.store=store;self.blobs=blobs;self.clock=clock or Clock()
    def expire_memory(self,p):
        p.check("MEMORY_REVIEW")
        with self.store.transaction() as tx:
            cur=tx.execute("UPDATE memory_candidates SET status='EXPIRED' WHERE tenant=? AND owner=? AND expiry<=? AND status IN ('CANDIDATE','VERIFIED','ADMITTED')",(p.tenant_id,p.principal_id,self.clock.now()))
            tx.execute("UPDATE experience_index SET status='EXPIRED' WHERE tenant=? AND owner=? AND expires_at<=? AND status IN ('CANDIDATE','ADMITTED')",(p.tenant_id,p.principal_id,self.clock.now()))
            return cur.rowcount
    def revoke_artifact(self,p,artifact_id,version):
        p.check("MEMORY_REVIEW");tenant=p.tenant_id
        with self.store.transaction() as tx:
            r=tx.must("SELECT * FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(tenant,artifact_id,version))
            require(r["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"owner required")
            affected=set();keys={(artifact_id,version)}
            runs=tx.all("SELECT * FROM runs WHERE tenant=?",(tenant,))
            artifacts=tx.all("SELECT * FROM artifact_versions WHERE tenant=?",(tenant,))
            changed=True
            while changed:
                previous=(len(affected),len(keys))
                for run in runs:
                    manifest=loads(run["manifest"])
                    if any((x["id"],x["version"]) in keys for x in loads(run["mission"])["input_refs"]) or manifest.get("parent_run_id") in affected or run.get("parent_run_id") in affected:affected.add(run["run_id"])
                for a in artifacts:
                    if loads(a["metadata"]).get("run_id") in affected:keys.add((a["artifact_id"],a["version"]))
                changed=previous!=(len(affected),len(keys))
            for aid,v in sorted(keys):tx.execute("UPDATE artifact_versions SET lifecycle='REVOKED' WHERE tenant=? AND artifact_id=? AND version=?",(tenant,aid,v))
            revoked_evidence=set()
            for e in tx.all("SELECT evidence_id,record FROM evidence WHERE tenant=?",(tenant,)):
                source=loads(e["record"])["source_ref"]
                if (source["id"],source["version"]) in keys:revoked_evidence.add(e["evidence_id"])
            for table,idcol,kind in [("memory_candidates","candidate_id","memory"),("experience_index","experience_id","experience")]:
                for candidate in tx.all(f"SELECT * FROM {table} WHERE tenant=?",(tenant,)):
                    if any(e["id"] in revoked_evidence for e in loads(candidate["record"]).get("evidence_refs",[])):
                        v=candidate.get("version","1")
                        clause=" AND version=?" if table=="experience_index" else ""
                        tx.execute(f"UPDATE {table} SET status='REVOKED' WHERE tenant=? AND {idcol}=?"+clause,(tenant,candidate[idcol],v) if clause else (tenant,candidate[idcol]))
                        tx.execute("DELETE FROM retrieval_terms WHERE tenant=? AND kind=? AND item_id=? AND version=?",(tenant,kind,candidate[idcol],v))
            job=new_id("retention");record={"owner":p.principal_id,"source":{"id":artifact_id,"version":version},"affected_runs":sorted(affected),"derived":[{"id":a,"version":v} for a,v in sorted(keys)],"blob_digests":sorted({a["content_hash"] for a in artifacts if (a["artifact_id"],a["version"]) in keys}),"content_retained":True}
            tx.execute("INSERT INTO retention_jobs VALUES(?,?,?,?,?)",(tenant,job,artifact_id,"LOGICALLY_REVOKED",dumps(record)))
            tx.execute("INSERT INTO retention_manifest VALUES(?,?,?,?)",(tenant,job,dumps(record),digest(record)))
            return {"status":"REVOKED","job_id":job,"manifest_digest":digest(record),"affected_runs":len(affected),"derived_count":len(keys),"content_retained":True}
    def purge_offline(self,p,job_id,expected_digest,*,writers_stopped=False):
        p.check("MEMORY_REVIEW");p.check("CONTROL")
        require(writers_stopped and p.tenant_id=="local-sim",ErrorCode.UNAUTHORIZED,"offline local-only purge; stop all writers first")
        with self.store.transaction() as tx:
            row=tx.must("SELECT * FROM retention_manifest WHERE tenant=? AND job_id=?",(p.tenant_id,job_id))
            record=loads(row["record"]);require(record["owner"]==p.principal_id and row["digest"]==expected_digest==digest(record),ErrorCode.CONFLICT,"purge manifest conflict")
            for h in record["blob_digests"]:
                require(not tx.one("SELECT artifact_id FROM artifact_versions WHERE tenant=? AND content_hash=? AND lifecycle!='REVOKED'",(p.tenant_id,h)),ErrorCode.CONFLICT,"blob has surviving references")
            for h in record["blob_digests"]:self.blobs.remove(p.tenant_id,h)
            tx.execute("UPDATE retention_jobs SET status='LOCAL_BLOBS_PURGED' WHERE tenant=? AND job_id=?",(p.tenant_id,job_id))
        return {"status":"LOCAL_BLOBS_PURGED","journal_retained":True,"external_backups_require_owner_action":True}
def assert_history_available(tx,tenant,run):
    for row in tx.all("SELECT record FROM retention_manifest WHERE tenant=?",(tenant,)):
        require(run["run_id"] not in loads(row["record"])["affected_runs"],ErrorCode.REPLAY_UNAVAILABLE,"historical lineage revoked")
    for r in loads(run["mission"])["input_refs"]:
        obj=tx.one("SELECT lifecycle FROM artifact_versions WHERE tenant=? AND artifact_id=? AND version=?",(tenant,r["id"],r["version"]))
        require(obj and obj["lifecycle"]!="REVOKED",ErrorCode.REPLAY_UNAVAILABLE,"historical source revoked or unavailable")
