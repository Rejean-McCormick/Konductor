"""Explicit operator-selected profiles. Local simulation remains the only default."""
from dataclasses import dataclass,field
from pathlib import Path
import os
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import loads,blob_digest
@dataclass(frozen=True)
class Config:
    home:Path
    profile:str="local-sim"
    bind:str="127.0.0.1"
    port:int=8765
    lease_seconds:int=60
    allow_remote_models:bool=False
    db_url:str|None=None
    manifest:dict=field(default_factory=dict)
    manifest_digest:str|None=None
    @classmethod
    def load(cls,home=None,profile=None):
        p=profile or os.environ.get("KONDUCTOR_PROFILE","local-sim")
        require(p in {"local-sim","model-preview","team-preview","cell-preview"},ErrorCode.INVALID_CONTRACT,"unsupported profile")
        root=Path(home or os.environ.get("KONDUCTOR_HOME",".konductor")).expanduser().resolve()
        if p=="local-sim":return cls(root)
        file=os.environ.get("KONDUCTOR_PROFILE_MANIFEST");expected=os.environ.get("KONDUCTOR_PROFILE_SHA256")
        require(file and expected,ErrorCode.UNAUTHORIZED,"explicit pinned owner manifest required")
        raw=Path(file).read_bytes();require(blob_digest(raw)==expected,ErrorCode.INTEGRITY_VIOLATION,"profile manifest digest")
        m=loads(raw)
        require(m.get("profile")==p and m.get("operator_enable") is True,ErrorCode.UNAUTHORIZED,"profile not explicitly enabled")
        db=os.environ.get("KONDUCTOR_DATABASE_URL") if p in {"team-preview","cell-preview"} else None
        if p in {"team-preview","cell-preview"}:require(db and m.get("oidc") and m.get("tenant_limits"),ErrorCode.INVALID_CONTRACT,"team profile requires DSN, OIDC and quotas")
        remote=m.get("allow_remote_models") is True
        if remote:require(isinstance(m.get("remote_models"),list) and bool(m["remote_models"]),ErrorCode.INVALID_CONTRACT,"remote model profiles required")
        lease=m.get("lease_seconds",60);require(type(lease) is int and 5<=lease<=600,ErrorCode.INVALID_CONTRACT,"lease bound")
        return cls(root,p,lease_seconds=lease,allow_remote_models=remote,db_url=db,manifest=m,manifest_digest=expected)
