"""Workflow-level human decision; does not grant permission to any effect."""
from konductor.contracts.canonical import loads,dumps,digest
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import new_id,parse_utc
from konductor.domain.models import StepResult
from konductor.kernel.journal import owner_run

def execute_approval(store,p,lease):
    with store.read() as tx:
        owner_run(tx,p,lease.run_id)
        row=tx.one("SELECT * FROM interrupts WHERE tenant=? AND run_id=? AND target_id=? AND kind='CLARIFICATION' ORDER BY interrupt_id LIMIT 1",
                   (p.tenant_id,lease.run_id,lease.task_id))
    if row and row["status"]=="RESOLVED":
        outcome=loads(row["response"])
        return StepResult(output=outcome, failure=None if outcome["decision"]=="APPROVE" else "WORKFLOW_APPROVAL_REJECTED",
                          used={"task_count":1})
    return StepResult(output={"question":lease.config["question"],"approval_type":"WORKFLOW_DECISION"},interrupt="CLARIFICATION",used={"task_count":1})

def persist(tx,tenant,run,task,result):
    if result.get("interrupt")!="CLARIFICATION":return None
    old=tx.one("SELECT interrupt_id FROM interrupts WHERE tenant=? AND run_id=? AND target_id=? AND kind='CLARIFICATION' AND status='OPEN'",
              (tenant,run["run_id"],task["task_id"]))
    if old:return old["interrupt_id"]
    iid=new_id("interrupt")
    tx.execute("INSERT INTO interrupts VALUES(?,?,?,?,?,?,?,NULL)",(tenant,run["run_id"],iid,"CLARIFICATION",task["task_id"],run["deadline"],"OPEN"))
    return iid

def resolve(tx,p,run,intr,response_ref,artifacts,clock):
    require(intr["status"]=="OPEN" and parse_utc(intr["expiry"])>parse_utc(clock.now()),ErrorCode.APPROVAL_EXPIRED,"interrupt expired")
    if intr["kind"]=="PAUSE":
        response={"decision":"RESUME"}
    elif intr["kind"]=="CLARIFICATION":
        p.check("APPROVE")
        require(response_ref["kind"]=="artifact",ErrorCode.INVALID_CONTRACT,"decision artifact required")
        raw=artifacts.get(p,response_ref)
        require(len(raw)<=4096,ErrorCode.INVALID_CONTRACT,"decision payload bound")
        value=loads(raw)
        task=tx.must("SELECT kind FROM tasks WHERE tenant=? AND run_id=? AND task_id=?",(p.tenant_id,run["run_id"],intr["target_id"]))
        require(isinstance(value,dict) and value.get("interrupt_id")==intr["interrupt_id"],ErrorCode.INVALID_CONTRACT,"response binding")
        if task["kind"]=="AGENT":
            require(set(value)=={"answer","interrupt_id"} and isinstance(value["answer"],str) and 1<=len(value["answer"])<=3000,ErrorCode.INVALID_CONTRACT,"clarification answer")
            response={"answer":value["answer"],"response_ref":response_ref,"approver":p.principal_id,"interrupt_id":intr["interrupt_id"]}
        else:
            require(set(value)=={"decision","interrupt_id"} and value["decision"] in {"APPROVE","REJECT"},ErrorCode.INVALID_CONTRACT,"decision binding")
            response={"decision":value["decision"],"response_ref":response_ref,"approver":p.principal_id,"interrupt_id":intr["interrupt_id"]}
        from konductor.kernel.transitions import change
        change(tx,p.tenant_id,run["run_id"],"task",intr["target_id"],"READY",now=clock.now())
    else:
        require(False,ErrorCode.UNAUTHORIZED,"interrupt has dedicated resolver")
    tx.execute("UPDATE interrupts SET status='RESOLVED',response=? WHERE tenant=? AND interrupt_id=?",(dumps(response),p.tenant_id,intr["interrupt_id"]))
    return response
