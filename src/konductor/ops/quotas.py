"""Persisted tenant limits and immutable cell attachment. Explicit operator config only."""
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import digest,loads
from konductor import __version__
class Quotas:
    def __init__(self,config):
        self.config=config;self.limits=config.manifest.get("tenant_limits",{});self.router=None
        if config.profile=="cell-preview":
            from konductor.ops.cells import CellRouter
            self.router=CellRouter(config.manifest["routing"],config.manifest["routing_digest"])
    def limits_for(self,tenant):
        if self.config.profile in {"local-sim","model-preview"}:return self.limits.get(tenant,{"active_runs":64,"active_attempts":16,"max_storage_bytes":500_000_000,"cell_id":"local","region":"local"})
        require(tenant in self.limits,ErrorCode.UNAUTHORIZED,"tenant not configured")
        return self.limits[tenant]
    def admit(self,tx,p,run_id):
        row=self.limits_for(p.tenant_id);cell=row["cell_id"]
        if self.router:
            chosen=self.router.select(p.tenant_id,risk="R2",region=row["region"])
            require(chosen.id==cell,ErrorCode.UNAUTHORIZED,"cell assignment mismatch")
        if self.router:
            current=tx.must("SELECT COUNT(*) AS n FROM deployment_bindings b JOIN runs r ON r.tenant=b.tenant AND r.run_id=b.run_id WHERE b.tenant=? AND b.cell_id=? AND r.status NOT IN ('SUCCEEDED','PARTIAL','FAILED','CANCELLED')",(p.tenant_id,cell))["n"]
            require(current<chosen.capacity,ErrorCode.RATE_LIMITED,"assigned cell capacity")
        n=tx.must("SELECT COUNT(*) AS n FROM runs WHERE tenant=? AND status NOT IN ('SUCCEEDED','PARTIAL','FAILED','CANCELLED')",(p.tenant_id,))["n"]
        require(n<=row["active_runs"],ErrorCode.RATE_LIMITED,"tenant active-run quota")
        prior=tx.one("SELECT cell_id FROM tenant_limits WHERE tenant=?",(p.tenant_id,))
        if prior:require(prior["cell_id"]==cell,ErrorCode.CONFLICT,"explicit cell migration required")
        else:tx.execute("INSERT INTO tenant_limits VALUES(?,?,?,?,?,?)",(p.tenant_id,row["active_runs"],row["active_attempts"],row["max_storage_bytes"],cell,row["region"]))
        tx.execute("INSERT INTO deployment_bindings VALUES(?,?,?,?,?)",(p.tenant_id,run_id,cell,__version__,self.config.manifest_digest or digest({"profile":self.config.profile})))
    def allow_attempt(self,tx,tenant,run_id):
        row=self.limits_for(tenant)
        n=tx.must("SELECT COUNT(*) AS n FROM attempts WHERE tenant=? AND status IN ('STARTED','RESULT_RECORDED','CLAIMED')",(tenant,))["n"]
        if n>=row["active_attempts"]:return False
        if self.router:
            pin=tx.must("SELECT cell_id FROM deployment_bindings WHERE tenant=? AND run_id=?",(tenant,run_id))
            self.router.assert_run_cell(tenant,pin["cell_id"],risk="R2",region=row["region"])
        return True
    def storage(self,tx,tenant,size):
        row=self.limits_for(tenant)
        n=tx.must("SELECT COALESCE(SUM(size_bytes),0) AS n FROM artifact_versions WHERE tenant=?",(tenant,))["n"]
        require(n+size<=row["max_storage_bytes"],ErrorCode.BUDGET_EXHAUSTED,"tenant artifact storage quota")
