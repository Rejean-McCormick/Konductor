"""Registry channel promotion must be backed by owner-supplied qualification evidence."""
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import digest,dumps,loads
class ReleaseRegistry:
    def __init__(self,store,verifier):
        self.store=store;self.verifier=verifier
    def promote(self,p,kind,id,version,channel,expected_revision,proof):
        p.check("CONTROL")
        require(channel in {"candidate","qualified-local","qualified-staging"} and isinstance(proof,dict),ErrorCode.INVALID_CONTRACT,"release channel")
        with self.store.transaction() as tx:
            entry=tx.must("SELECT * FROM catalog_versions WHERE kind=? AND id=? AND version=?",(kind,id,version))
            require(self.verifier(p,entry,channel,proof),ErrorCode.UNAUTHORIZED,"qualification/owner evidence absent")
            previous=tx.one("SELECT * FROM registry_promotions WHERE kind=? AND id=? AND channel=?",(kind,id,channel))
            require(expected_revision==(previous["revision"] if previous else 0),ErrorCode.CONFLICT,"channel revision changed")
            rev=expected_revision+1
            if previous:tx.execute("UPDATE registry_promotions SET version=?,digest=?,previous_version=?,revision=?,review_ref=? WHERE kind=? AND id=? AND channel=?",(version,entry["digest"],previous["version"],rev,digest(proof),kind,id,channel))
            else:tx.execute("INSERT INTO registry_promotions VALUES(?,?,?,?,?,?,?,?)",(kind,id,channel,version,entry["digest"],None,rev,digest(proof)))
            return {"version":version,"digest":entry["digest"],"revision":rev,"channel":channel,"activation":False}

class SignedProofVerifier:
    """Offline Ed25519 owner attestation. Public key is pinned by deployment, not supplied by proof."""
    def __init__(self,key_bytes,expected_sha256,evidence_root):
        from pathlib import Path
        from konductor.contracts.canonical import blob_digest
        require(blob_digest(key_bytes)==expected_sha256,ErrorCode.INTEGRITY_VIOLATION,"release key pin")
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        self.key=load_pem_public_key(key_bytes);require(isinstance(self.key,Ed25519PublicKey),ErrorCode.INVALID_CONTRACT,"Ed25519 public key required")
        self.root=Path(evidence_root).resolve()
    def __call__(self,p,entry,channel,proof):
        import base64
        from konductor.contracts.canonical import canonical_bytes,blob_digest
        try:
            body=proof["attestation"];self.key.verify(base64.b64decode(proof["signature"],validate=True),canonical_bytes(body))
            if body["channel"]!=channel or body["catalog_digest"]!=entry["digest"] or body["reviewer"]!=p.principal_id:return False
            items=body["proofs"];required={f"Q{i:02}" for i in range(1,41)} if channel!="candidate" else set()
            if not required<={x["id"] for x in items}:return False
            for x in items:
                path=(self.root/x["path"]).resolve()
                if not path.is_relative_to(self.root) or not path.is_file() or blob_digest(path.read_bytes())!=x["sha256"] or x.get("result")!="PASS":return False
            if channel=="qualified-staging" and body.get("profile") not in {"team-preview","cell-preview"}:return False
            return True
        except Exception:return False

def rollback(registry,p,kind,id,channel,expected_revision,proof):
    """Restore previous version only through the same signed qualification gate."""
    p.check("CONTROL")
    with registry.store.read() as tx:
        row=tx.must("SELECT previous_version,revision FROM registry_promotions WHERE kind=? AND id=? AND channel=?",(kind,id,channel))
        require(row["revision"]==expected_revision and row["previous_version"],ErrorCode.CONFLICT,"rollback target unavailable")
    return registry.promote(p,kind,id,row["previous_version"],channel,expected_revision,proof)
