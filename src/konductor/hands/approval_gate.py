from konductor.kernel.journal import owner_run
def list_approvals(store,p,run_id):
    p.check("READ")
    with store.read() as tx:
        owner_run(tx,p,run_id)
        return tx.all("SELECT a.approval_id,a.operation_id,a.digest,a.status,a.expiry,a.approver,e.binding,e.args FROM approvals a JOIN effect_intents e ON e.tenant=a.tenant AND e.operation_id=a.operation_id WHERE a.tenant=? AND a.run_id=? ORDER BY a.expiry",(p.tenant_id,run_id))
