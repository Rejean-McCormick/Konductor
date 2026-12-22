from konductor.contracts.ids import parse_utc
from konductor.contracts.canonical import loads
from konductor.kernel.journal import owner_run,event,set_status
from konductor.kernel import reservations
from konductor.contracts.states import terminal
from konductor.kernel.retries import release_due
from konductor.kernel.transitions import change,bulk
def recover(store,p,run_id,clock):
    now=clock.now();tenant=p.tenant_id;changed=[]
    with store.transaction() as tx:
        run=owner_run(tx,p,run_id)
        if not terminal("run",run["status"]) and run["status"]!="CANCEL_REQUESTED" and parse_utc(run["deadline"])<=parse_utc(now):
            # Fence and account for every in-flight attempt (including durable pending results).
            for a in tx.all("SELECT * FROM attempts WHERE tenant=? AND run_id=? AND status IN ('CLAIMED','STARTED','RESULT_RECORDED')",(tenant,run_id)):
                pending=tx.one("SELECT result,digest FROM pending_writes WHERE tenant=? AND attempt_id=?",(tenant,a["attempt_id"]))
                if pending:
                    from konductor.contracts.canonical import digest
                    result=loads(pending["result"])
                    if digest(result)==pending["digest"]:
                        reservations.settle(tx,tenant,a["reservation_id"],result.get("used",{}),result.get("uncertain",{}))
                    else:
                        reservations.release(tx,tenant,a["reservation_id"],unknown=True)
                else:
                    reservations.release(tx,tenant,a["reservation_id"],unknown=True)
                change(tx,tenant,run_id,"attempt",a["attempt_id"],"EXPIRED",now=now)
            bulk(tx,tenant,run_id,"task",("READY","PLANNED","WAITING","RETRY_WAIT","RUNNING"),"FAILED",now=now)
            tx.execute("DELETE FROM retry_queue WHERE tenant=? AND run_id=?",(tenant,run_id))
            from konductor.kernel.cancellation import request_cancel_tree,close_tree
            for c in tx.all("SELECT child_run_id FROM subruns WHERE tenant=? AND parent_run_id=?",(tenant,run_id)):
                request_cancel_tree(tx,tenant,c["child_run_id"],now,"parent-deadline")
                close_tree(tx,tenant,c["child_run_id"],now)
            tx.execute("UPDATE interrupts SET status='EXPIRED' WHERE tenant=? AND run_id=? AND status='OPEN'",(tenant,run_id))
            tx.execute("UPDATE approvals SET status='EXPIRED' WHERE tenant=? AND run_id=? AND status='PENDING'",(tenant,run_id))
            bulk(tx,tenant,run_id,"effect",("RECORDED","AUTHORIZED"),"EXPIRED",now=now)
            bulk(tx,tenant,run_id,"effect",("DISPATCHED",),"UNKNOWN",now=now)
            tx.execute("UPDATE runs SET generation=generation+1 WHERE tenant=? AND run_id=?",(tenant,run_id))
            set_status(tx,tenant,run_id,"FAILED",now=now);event(tx,tenant,run_id,"DeadlineExceeded",{},now)
            run=owner_run(tx,p,run_id)
        if not terminal("run",run["status"]) and run["status"] in {"READY","RUNNING"}:
            release_due(tx,tenant,run_id,now)
        attempts=tx.all("SELECT * FROM attempts WHERE tenant=? AND run_id=? AND status='STARTED' AND lease_until<=?",(tenant,run_id,now))
        for a in attempts:
            t=tx.must("SELECT * FROM tasks WHERE tenant=? AND run_id=? AND task_id=?",(tenant,run_id,a["task_id"]))
            eff=tx.one("SELECT * FROM effect_intents WHERE tenant=? AND run_id=? AND task_id=?",(tenant,run_id,t["task_id"]))
            change(tx,tenant,run_id,"attempt",a["attempt_id"],"EXPIRED",now=now)
            unknown=t["kind"] in {"ANALYZE","MODEL","AGENT","EXPORT","TOOL","SUBWORKFLOW"}
            reservations.release(tx,tenant,a["reservation_id"],unknown=unknown)
            if terminal("run",run["status"]) or run["status"]=="CANCEL_REQUESTED":target="CANCELLED"
            elif eff and eff["status"] in {"DISPATCHED","UNKNOWN"}:
                target="WAITING";change(tx,tenant,run_id,"effect",eff["operation_id"],"UNKNOWN",now=now)
            elif not unknown and t["tries"]<t["max_attempts"]:target="READY"
            else:target="FAILED"
            if target=="READY":change(tx,tenant,run_id,"task",t["task_id"],"RETRY_WAIT",now=now)
            change(tx,tenant,run_id,"task",t["task_id"],target,extra={"fence":t["fence"]+1},now=now)
            changed.append({"task_id":t["task_id"],"status":target})
        if run["status"]=="CANCEL_REQUESTED":
            from konductor.kernel.cancellation import close_tree
            close_tree(tx,tenant,run_id,now)
        elif changed and not terminal("run",run["status"]):
            if any(x["status"]=="WAITING" for x in changed):
                set_status(tx,tenant,run_id,"WAITING",now=now)
            elif any(x["status"]=="FAILED" for x in changed):
                set_status(tx,tenant,run_id,"FAILED",now=now)
            event(tx,tenant,run_id,"RunRecovered",{"attempts":changed},now)
    return changed
