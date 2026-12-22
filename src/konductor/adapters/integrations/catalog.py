"""Offline profile inventory: verify owner packages and report blockers without activation."""
from pathlib import Path
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import loads,blob_digest
from .base import OwnerContract
OWNERS=("InteractionKernel","Orgo","Konfid","diK","Spek","MCP","A2A")

def inspect_profiles(directory):
    root=Path(directory).resolve()
    rows=[]
    for owner in OWNERS:
        metadata=root/(owner+".profile.json")
        row={"owner":owner,"activation":False,"status":"BLOCKED_MISSING_OWNER_CONTRACT"}
        if metadata.is_file():
            try:
                profile=loads(metadata.read_bytes())
                require(set(profile)=={"contract","sha256","owner"} and profile["owner"]==owner,ErrorCode.INVALID_CONTRACT,"owner profile fields")
                source=(root/profile["contract"]).resolve()
                require(source.is_relative_to(root),ErrorCode.UNAUTHORIZED,"contract outside owner directory")
                c=OwnerContract.from_file(source,profile["sha256"],owner)
                row.update(status="PIN_VERIFIED_NOT_QUALIFIED",revision=c.revision,contract_digest=c.digest)
            except Exception as exc:
                row["status"]="INVALID_OWNER_PROFILE"
                row["code"]=getattr(getattr(exc,"code",None),"value","INVALID_CONTRACT")
        rows.append(row)
    return {"profiles":rows,"live_enabled":False,"qualification":False}
