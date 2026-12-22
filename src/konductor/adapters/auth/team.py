"""Verified OIDC plus pinned subject-to-tenant mapping; claims alone never grant application scope."""
from pathlib import Path
from konductor.adapters.auth.oidc import OIDCVerifier
from konductor.contracts.canonical import blob_digest
from konductor.contracts.errors import require,ErrorCode
def build_verifier(config):
    spec=config.manifest["oidc"]
    require(set(spec)=={"issuer","audience","keys","subjects"},ErrorCode.INVALID_CONTRACT,"OIDC manifest fields")
    keys={}
    for kid,item in spec["keys"].items():
        raw=Path(item["path"]).read_bytes()
        require(blob_digest(raw)==item["sha256"],ErrorCode.INTEGRITY_VIOLATION,"OIDC public key pin")
        keys[kid]=raw
    def mapping(subject,claims):
        row=spec["subjects"].get(subject)
        if not row:return None
        allowed={"READ","SUBMIT","CONTROL","APPROVE","FAKE_EXPORT","MEMORY_REVIEW","MODEL_EGRESS","SANDBOX_EXEC","CATALOG_ADMIN","OPS_ADMIN"}
        require(set(row["actions"])<=allowed,ErrorCode.UNAUTHORIZED,"unknown authority scope")
        return row
    return OIDCVerifier(issuer=spec["issuer"],audience=spec["audience"],key_resolver=keys.get,scope_resolver=mapping)
