from pathlib import Path
import shutil,json
from konductor.contracts.canonical import blob_digest
from konductor.contracts.errors import require,ErrorCode
def backup_local(runtime,dest):
    """Offline local backup only; caller stops writers. Publish only a complete snapshot."""
    from konductor.contracts.canonical import digest
    import tempfile
    require(runtime.config.profile=="local-sim",ErrorCode.UNAUTHORIZED,"local backup only")
    path=Path(dest).resolve();require(not path.exists() and not path.is_relative_to((runtime.config.home/"blobs").resolve()),ErrorCode.CONFLICT,"backup destination exists or is within blobs")
    path.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".konductor-backup-",dir=path.parent))
    try:
        with runtime.store.read() as tx:
            active=tx.one("SELECT run_id FROM runs WHERE status IN ('RUNNING','CANCEL_REQUESTED') LIMIT 1")
            require(not active,ErrorCode.CONFLICT,"drain workers before backup")
        runtime.store.backup(staging/"state.sqlite3")
        shutil.copytree(runtime.config.home/"blobs",staging/"blobs")
        hashes={str(x.relative_to(staging)):blob_digest(x.read_bytes()) for x in sorted(staging.rglob("*")) if x.is_file()}
        manifest={"files":hashes,"dispatch_enabled":False,"requires_reconciliation":True,"profile":"local-sim"}
        manifest["manifest_digest"]=digest(manifest)
        (staging/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        verify_backup(staging);staging.rename(path)
        return {"path":str(path),"files":len(hashes),"manifest_digest":manifest["manifest_digest"],"requires_reconciliation":True}
    except BaseException:
        shutil.rmtree(staging,ignore_errors=True);raise
def verify_backup(path):
    from konductor.contracts.canonical import digest
    root=Path(path).resolve();manifest=json.loads((root/"manifest.json").read_text())
    require(isinstance(manifest,dict) and "manifest_digest" in manifest,ErrorCode.INVALID_CONTRACT,"backup manifest digest required")
    if "manifest_digest" in manifest:
        require(manifest["manifest_digest"]==digest({k:v for k,v in manifest.items() if k!="manifest_digest"}),ErrorCode.INTEGRITY_VIOLATION,"backup manifest digest")
    require("state.sqlite3" in manifest["files"] and manifest.get("dispatch_enabled") is False,ErrorCode.INVALID_CONTRACT,"backup manifest")
    for rel,h in manifest["files"].items():
        p=(root/rel).resolve();require(p.is_relative_to(root) and p.is_file() and blob_digest(p.read_bytes())==h,ErrorCode.INTEGRITY_VIOLATION,"backup mismatch")
    return {"valid":True,"dispatch_enabled":False}

def restore_quarantined(source,destination):
    """Create a verified offline copy. Does not activate it or reconcile external effects."""
    root=Path(source).resolve();dest=Path(destination).resolve()
    require(not dest.exists() and not dest.is_relative_to(root),ErrorCode.CONFLICT,"destination must be new and outside source")
    verify_backup(root)
    manifest=json.loads((root/"manifest.json").read_text())
    dest.mkdir(parents=True)
    try:
        for rel,h in manifest["files"].items():
            target=(dest/rel).resolve();require(target.is_relative_to(dest),ErrorCode.INTEGRITY_VIOLATION,"invalid backup relative path")
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(root/rel,target)
            require(blob_digest(target.read_bytes())==h,ErrorCode.INTEGRITY_VIOLATION,"restored digest")
        import sqlite3
        with sqlite3.connect(dest/"state.sqlite3") as db:
            require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok",ErrorCode.INTEGRITY_VIOLATION,"database integrity")
        (dest/"RESTORE_QUARANTINE").write_text("Do not activate: review journal, blobs, and reconcile ambiguous receipts.\n")
        return {"destination":str(dest),"dispatch_enabled":False,"requires_reconciliation":True}
    except BaseException:
        # Preserve failed restore for forensic diagnostics, do not silently activate.
        (dest/"RESTORE_QUARANTINE").write_text("Restore failed; do not activate.\n")
        raise

def review_restore(destination):
    """Read-only validation of a quarantined local restore, including journal and blobs."""
    from konductor.adapters.store.sqlite import Tx
    from konductor.adapters.blobs.local import LocalBlobStore
    from konductor.kernel.journal import replay
    from konductor.contracts.canonical import digest
    import sqlite3
    root=Path(destination).resolve();require((root/"RESTORE_QUARANTINE").is_file(),ErrorCode.CONFLICT,"quarantine required")
    with sqlite3.connect((root/"state.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
        db.row_factory=sqlite3.Row;tx=Tx(db)
        require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok",ErrorCode.INTEGRITY_VIOLATION,"restored database invalid")
        verified=[]
        for r in tx.all("SELECT tenant,run_id,sequence FROM runs ORDER BY tenant,run_id"):
            report=replay(tx,r["tenant"],r["run_id"]);verified.append({"run_id":r["run_id"],"sequence":r["sequence"],"chain_hash":report["chain_hash"]})
        blobs=LocalBlobStore(root/"blobs")
        for row in tx.all("SELECT tenant,content_hash FROM artifact_versions WHERE lifecycle!='REVOKED'"):
            blobs.get(row["tenant"],row["content_hash"])
        unresolved=tx.all("SELECT operation_id,status FROM effect_intents WHERE status IN ('UNKNOWN','DISPATCHED','AUTHORIZED','RECORDED')")
        active=tx.all("SELECT run_id,status FROM runs WHERE status NOT IN ('SUCCEEDED','PARTIAL','FAILED','CANCELLED')")
        foreign=tx.one("SELECT tenant FROM runs WHERE tenant!='local-sim' LIMIT 1")
        result={"verified":verified,"unresolved":unresolved,"active":active,"local_only":not bool(foreign),"database_sha256":blob_digest((root/"state.sqlite3").read_bytes())}
        return {**result,"review_digest":digest(result),"activation_allowed":not (unresolved or active or foreign)}
def activate_local_restore(destination,expected_review_digest,*,writers_stopped=False):
    require(writers_stopped,ErrorCode.UNAUTHORIZED,"explicit offline review and stopped writers required")
    root=Path(destination).resolve();review=review_restore(root)
    require(review["activation_allowed"] and review["review_digest"]==expected_review_digest,ErrorCode.CONFLICT,"restore cannot activate: reconcile or archive pending runs")
    (root/"RESTORE_REVIEW.json").write_text(json.dumps(review,indent=2),encoding="utf-8")
    (root/"RESTORE_QUARANTINE").unlink()
    return {"activated":True,"profile":"local-sim","live_effects":False,"review_digest":expected_review_digest}
