"""Bounded fair worker pool over already verified, scoped authorities."""
from concurrent.futures import ThreadPoolExecutor
from konductor.adapters.store.scope import tenant_scope
from konductor.contracts.errors import require,ErrorCode
from konductor.ops.cells import fair_turns
from konductor.kernel.worker import Worker
class WorkerPool:
    def __init__(self,runtime,principals,workers=4):
        require(type(workers) is int and 1<=workers<=32 and 0<len(principals)<=256,ErrorCode.INVALID_CONTRACT,"pool bounds")
        self.runtime=runtime;self.principals={p.tenant_id:p for p in principals};self.workers=workers
        require(len(self.principals)==len(principals) and all(p.has("CONTROL") and p.has("READ") for p in principals),ErrorCode.UNAUTHORIZED,"verified worker principals required")
    def turn(self,limit=32):
        require(type(limit) is int and 1<=limit<=256,ErrorCode.INVALID_CONTRACT,"pool limit")
        jobs=[]
        for t,p in self.principals.items():
            with tenant_scope(t):
                worker=Worker(self.runtime,p)
                jobs.extend({"tenant":t,"run_id":r["run_id"]} for r in self.runtime.kernel.list_runs(p) if r["status"] in {"READY","RUNNING","CANCEL_REQUESTED"} and not worker._child(r))
        def tick(job):
            p=self.principals[job["tenant"]]
            with tenant_scope(p.tenant_id):
                try:
                    result=self.runtime.kernel.tick(p,job["run_id"])
                    self.runtime.relay.tick(p.tenant_id)
                    return {"tenant":p.tenant_id,"run_id":job["run_id"],"status":result["status"]}
                except Exception:return {"tenant":p.tenant_id,"run_id":job["run_id"],"status":"SAFE_FAILURE"}
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            return list(pool.map(tick,fair_turns(jobs,list(self.principals),limit)))
