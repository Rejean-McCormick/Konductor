from pathlib import Path
from uuid import uuid4
import os,hashlib
from konductor.contracts.canonical import blob_digest
from konductor.contracts.errors import require,ErrorCode
class LocalBlobStore:
    def __init__(self,root):self.root=Path(root).resolve();self.root.mkdir(parents=True,exist_ok=True)
    def path(self,tenant,h):
        require(len(h)==64 and all(c in "0123456789abcdef" for c in h),ErrorCode.INVALID_CONTRACT,"invalid blob digest")
        return self.root/hashlib.sha256(tenant.encode()).hexdigest()/h[:2]/h
    def put(self,tenant,data):
        h=blob_digest(data);p=self.path(tenant,h);p.parent.mkdir(parents=True,exist_ok=True)
        if not p.exists():
            tmp=p.with_name(p.name+"."+uuid4().hex+".tmp")
            try:
                with tmp.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
                os.replace(tmp,p)
            finally:tmp.unlink(missing_ok=True)
        require(blob_digest(p.read_bytes())==h,ErrorCode.INTEGRITY_VIOLATION,"blob mismatch")
        return h
    def get(self,tenant,h):
        p=self.path(tenant,h)
        require(p.is_file() and not p.is_symlink(),ErrorCode.NOT_FOUND,"resource unavailable")
        data=p.read_bytes();require(blob_digest(data)==h,ErrorCode.INTEGRITY_VIOLATION,"blob mismatch")
        return data
    def remove(self,tenant,h):self.path(tenant,h).unlink(missing_ok=True)
