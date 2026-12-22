"""Hands adapter restricted to operator-pinned, offline inspection jobs."""
from konductor.adapters.ops.sandbox import ContainerSandbox
from konductor.contracts.canonical import digest
from konductor.contracts.errors import require,ErrorCode
class SandboxTool:
    def __init__(self,manifest):
        require(manifest.get("enabled") is True and isinstance(manifest.get("jobs"),dict) and manifest["jobs"],ErrorCode.UNAUTHORIZED,"sandbox manifest disabled")
        self.jobs=manifest["jobs"];self.pin=digest(self.jobs)
        self.sandbox=ContainerSandbox(manifest["workspace"],manifest["images"],engine=manifest.get("engine","docker"),enabled=True)
    def execute(self,request):
        args=request["args"];job=self.jobs.get(args["job_id"])
        require(job and args["manifest_digest"]==self.pin,ErrorCode.UNAUTHORIZED,"job not pinned")
        result=self.sandbox.run(job)
        # No replay on unknown timeout; output only, no host writes authorized.
        return {"status":"CONFIRMED" if result["status"]=="COMPLETED" else "UNKNOWN" if result["status"]=="TIMEOUT" else "FAILED_NO_EFFECT","inspection":result}
    def reconcile(self,request):
        return {"status":"UNKNOWN","reason":"offline inspection receipt unavailable; do not rerun automatically"}
ARGS={"type":"object","properties":{"job_id":{"type":"string","maxLength":96},"manifest_digest":{"type":"string","pattern":"^[a-f0-9]{64}$"}},"required":["job_id","manifest_digest"],"additionalProperties":False}
