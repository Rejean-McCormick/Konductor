"""Explicit bounded workflow repair; old runs and evidence are never rewritten."""
from konductor.kernel.journal import owner_run
from konductor.contracts.canonical import loads,dumps,digest
from konductor.contracts.ids import new_id,ref,add_seconds
from konductor.contracts.errors import require,ErrorCode
def create(kernel,p,run_id,expected_sequence,reason):
    p.check("CONTROL");p.check("SUBMIT")
    require(isinstance(reason,str) and 1<=len(reason)<=2000,ErrorCode.INVALID_CONTRACT,"repair reason")
    with kernel.store.transaction() as tx:
        run=owner_run(tx,p,run_id)
        require(run["owner"]==p.principal_id and run["sequence"]==expected_sequence and run["status"] in {"FAILED","PARTIAL"},ErrorCode.CONFLICT,"repair requires terminal failed or partial original")
        require(not tx.one("SELECT repair_run FROM repair_links WHERE tenant=? AND repair_run=?",(p.tenant_id,run_id)),ErrorCode.BUDGET_EXHAUSTED,"one workflow repair per lineage")
        old=tx.one("SELECT repair_run FROM repair_links WHERE tenant=? AND source_run=?",(p.tenant_id,run_id))
        if old:return {"run_id":old["repair_run"],"duplicate":True}
        require(not tx.one("SELECT operation_id FROM effect_intents WHERE tenant=? AND run_id=? AND status IN ('UNKNOWN','DISPATCHED','RECORDED','AUTHORIZED')",(p.tenant_id,run_id)),ErrorCode.CONFLICT,"reconcile uncertain effects before repair")
        data=loads(run["data"]);defects={"limitations":data.get("limitations",[]),"results":{k:v for k,v in data.get("results",{}).items() if v.get("failure") or v.get("status")!="COMPLETED"},"verdict":data.get("channels",{}).get("fact.verdict")}
        mission={**loads(run["mission"]),"mission_id":new_id("mission"),"deadline":add_seconds(kernel.clock.now(),1800),"workflow_ref":ref("workflow","audit-agent"),"requested_capabilities":[ref("capability","audit-docs")]}
        w,c=kernel._admission(p,mission)
        ack=kernel._create_tx(tx,p,mission,w,c,parent=run,mode="NORMAL")
        tx.execute("INSERT INTO repair_links VALUES(?,?,?,?,?,?)",(p.tenant_id,run_id,ack["run_id"],p.principal_id,digest(defects),dumps({"reason":reason,"defects":defects,"fresh_evaluation_required":True,"effects":False})))
        return ack
