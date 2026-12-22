import threading,time
class Worker:
    """Bounded worker loop. Local ownership and scope resolved before every tick."""
    def __init__(self,runtime,principal,*,idle_seconds=0.2,max_ticks=1000):
        self.runtime=runtime;self.principal=principal;self.idle_seconds=idle_seconds;self.max_ticks=max_ticks;self.stop_event=threading.Event()
    def stop(self):self.stop_event.set()
    def _child(self,row):
        if not row.get("parent_run"):return False
        from konductor.contracts.canonical import loads
        with self.runtime.store.read() as tx:
            run=tx.must("SELECT manifest FROM runs WHERE tenant=? AND run_id=?",(self.principal.tenant_id,row["run_id"]))
            return loads(run["manifest"]).get("mode")=="SUBRUN"
    def run(self):
        count=0;k=self.runtime.kernel
        while count<self.max_ticks and not self.stop_event.is_set():
            ready=[x for x in k.list_runs(self.principal) if x["status"] in {"READY","RUNNING","CANCEL_REQUESTED"} and not self._child(x)]
            if not ready:
                if self.runtime.relay and self.runtime.relay.tick(self.principal.tenant_id):count+=1;continue
                break
            for r in ready:
                if self.stop_event.is_set() or count>=self.max_ticks:break
                try:
                    status=k.tick(self.principal,r["run_id"])["status"]
                    if self.runtime.telemetry:self.runtime.telemetry.record("worker-tick",status,self.runtime.config.profile)
                except Exception:
                    if self.runtime.telemetry:self.runtime.telemetry.record("worker-error","SAFE_FAILURE",self.runtime.config.profile)
                count+=1
                if self.runtime.relay:self.runtime.relay.tick(self.principal.tenant_id)
            self.stop_event.wait(self.idle_seconds)
        return count
