from konductor.contracts.canonical import dumps,loads
from konductor.kernel.journal import owner_run
from konductor.memory.retention import assert_history_available
class Matrix:
    def __init__(self,store,clock):self.store=store;self.clock=clock
    def refresh(self,p,run_id):
        with self.store.transaction() as tx:
            run=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,run)
            journal=tx.must("SELECT state,state_hash FROM journal WHERE tenant=? AND run_id=? AND seq=?",(p.tenant_id,run_id,run["sequence"]))
            tx.execute("INSERT INTO projections VALUES(?,?,?,?,?) ON CONFLICT(tenant,run_id) DO UPDATE SET watermark=excluded.watermark,state=excluded.state,updated_at=excluded.updated_at WHERE projections.watermark<=excluded.watermark",(p.tenant_id,run_id,run["sequence"],journal["state"],self.clock.now()))
        return self.get(p,run_id)
    def get(self,p,run_id):
        p.check("READ")
        with self.store.read() as tx:
            run=owner_run(tx,p,run_id);assert_history_available(tx,p.tenant_id,run);row=tx.one("SELECT * FROM projections WHERE tenant=? AND run_id=?",(p.tenant_id,run_id))
            if not row:return {"watermark":0,"lag":run["sequence"],"state":None}
            return {"watermark":row["watermark"],"lag":run["sequence"]-row["watermark"],"state":loads(row["state"])}
