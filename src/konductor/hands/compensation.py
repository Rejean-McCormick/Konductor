"""Separate compensation mission, immutable linkage, independent authority and receipt."""
from konductor.contracts.canonical import loads
from konductor.contracts.ids import new_id,ref,add_seconds
from konductor.contracts.errors import require,ErrorCode
from konductor.kernel.journal import owner_run

def create(kernel,p,run_id,operation_id,expected_sequence):
    p.check("CONTROL");p.check("SUBMIT");p.check("FAKE_EXPORT")
    with kernel.store.transaction() as tx:
        run=owner_run(tx,p,run_id);require(run["owner"]==p.principal_id and expected_sequence==run["sequence"],ErrorCode.CONFLICT,"stale or unauthorized compensation")
        original=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND run_id=? AND operation_id=?",(p.tenant_id,run_id,operation_id))
        require(original["status"]=="CONFIRMED" and loads(original["binding"])["tool_ref"]["id"]=="fake-export",ErrorCode.ILLEGAL_TRANSITION,"compensation needs confirmed original export")
        old=tx.one("SELECT compensation_run FROM compensation_links WHERE tenant=? AND original_operation=?",(p.tenant_id,operation_id))
        if old:return {"run_id":old["compensation_run"],"duplicate":True}
        mission=loads(run["mission"]);mission={**mission,"mission_id":new_id("mission"),"goal":"Compensation simulée explicitement demandée","deadline":add_seconds(kernel.clock.now(),1800),
            "workflow_ref":ref("workflow","audit-compensation"),"requested_capabilities":[ref("capability","audit-docs"),ref("capability","fake-export")]}
        workflow,compiled=kernel._admission(p,mission)
        ack=kernel._create_tx(tx,p,mission,workflow,compiled,parent=run,mode="NORMAL")
        tx.execute("INSERT INTO compensation_links VALUES(?,?,?,?,?)",(p.tenant_id,operation_id,ack["run_id"],p.principal_id,kernel.clock.now()))
        return ack
def arguments(store,p,run_id):
    with store.read() as tx:
        link=tx.must("SELECT * FROM compensation_links WHERE tenant=? AND compensation_run=?",(p.tenant_id,run_id))
        require(link["owner"]==p.principal_id,ErrorCode.UNAUTHORIZED,"compensation owner")
        original=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(p.tenant_id,link["original_operation"]))
        require(original["status"]=="CONFIRMED",ErrorCode.ILLEGAL_TRANSITION,"original not confirmed")
        return {"original_operation":original["operation_id"],"original_digest":original["digest"],"simulate_timeout":False}
