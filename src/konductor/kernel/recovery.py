from konductor.contracts.ids import parse_utc
from konductor.contracts.canonical import digest, loads
from konductor.kernel.journal import owner_run,event,set_status
from konductor.kernel import reservations
from konductor.contracts.states import terminal
from konductor.kernel.retries import release_due
from konductor.kernel.transitions import change,bulk
from konductor.contracts.budgets import quantities
from konductor.contracts.errors import KonductorError


def _recorded_usage(tx, tenant, run_id, attempt):
    """A durable result may settle cost, never publish writes from a failed wave."""
    if attempt["status"] != "RESULT_RECORDED":
        return None
    pending = tx.one(
        "SELECT result,digest FROM pending_writes "
        "WHERE tenant=? AND run_id=? AND task_id=? AND attempt_id=?",
        (tenant, run_id, attempt["task_id"], attempt["attempt_id"]),
    )
    if not pending:
        return None
    try:
        result = loads(pending["result"])
        if isinstance(result, dict) and digest(result) == pending["digest"]:
            return quantities(result.get("used")), quantities(result.get("uncertain"))
    except KonductorError:
        # A malformed record cannot establish known consumption.
        pass
    return None


def _fail_recovery(tx, tenant, run_id, now, *, deadline):
    """Fence all siblings and balance reservations before the terminal snapshot."""
    from konductor.kernel.cancellation import request_cancel_tree, close_tree

    scope = (tenant, run_id)
    tx.execute("UPDATE runs SET generation=generation+1 WHERE tenant=? AND run_id=?", scope)
    active = tx.all(
        "SELECT * FROM attempts WHERE tenant=? AND run_id=? "
        "AND status IN ('CLAIMED','STARTED','RESULT_RECORDED')",
        scope,
    )
    for attempt in active:
        usage = _recorded_usage(tx, tenant, run_id, attempt)
        if usage is None:
            reservations.release(tx, tenant, attempt["reservation_id"], unknown=True)
        else:
            reservations.settle(tx, tenant, attempt["reservation_id"], *usage)
        state = "EXPIRED" if parse_utc(attempt["lease_until"]) <= parse_utc(now) else "STALE"
        change(tx, tenant, run_id, "attempt", attempt["attempt_id"], state, now=now)
    bulk(tx, tenant, run_id, "task", ("READY", "PLANNED", "WAITING", "RETRY_WAIT", "RUNNING"),
         "FAILED", now=now)
    tx.execute("DELETE FROM retry_queue WHERE tenant=? AND run_id=?", scope)
    for child in tx.all("SELECT child_run_id FROM subruns WHERE tenant=? AND parent_run_id=?", scope):
        reason = "parent-deadline" if deadline else "parent-recovery-failed"
        request_cancel_tree(tx, tenant, child["child_run_id"], now, reason)
        close_tree(tx, tenant, child["child_run_id"], now)
    disposition = "EXPIRED" if deadline else "CANCELLED"
    tx.execute("UPDATE interrupts SET status=? WHERE tenant=? AND run_id=? AND status='OPEN'",
               (disposition, *scope))
    tx.execute("UPDATE approvals SET status=? WHERE tenant=? AND run_id=? AND status='PENDING'",
               (disposition, *scope))
    bulk(tx, tenant, run_id, "effect", ("RECORDED", "AUTHORIZED"), disposition, now=now)
    bulk(tx, tenant, run_id, "effect", ("DISPATCHED",), "UNKNOWN", now=now)
    set_status(tx, tenant, run_id, "FAILED", now=now)


def recover(store,p,run_id,clock):
    now=clock.now();tenant=p.tenant_id;changed=[]
    with store.transaction() as tx:
        run=owner_run(tx,p,run_id)
        if not terminal("run",run["status"]) and run["status"]!="CANCEL_REQUESTED" and parse_utc(run["deadline"])<=parse_utc(now):
            _fail_recovery(tx, tenant, run_id, now, deadline=True)
            event(tx, tenant, run_id, "DeadlineExceeded", {}, now)
            return changed
        if not terminal("run",run["status"]) and run["status"] in {"READY","RUNNING"}:
            release_due(tx,tenant,run_id,now)
        attempts=tx.all("SELECT * FROM attempts WHERE tenant=? AND run_id=? AND status='STARTED' AND lease_until<=?",(tenant,run_id,now))
        required_failure = False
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
            else:
                target="FAILED"
                required_failure = required_failure or bool(t["required"])
            if target=="READY":change(tx,tenant,run_id,"task",t["task_id"],"RETRY_WAIT",now=now)
            change(tx,tenant,run_id,"task",t["task_id"],target,extra={"fence":t["fence"]+1},now=now)
            changed.append({"task_id":t["task_id"],"status":target})
        if run["status"]=="CANCEL_REQUESTED":
            from konductor.kernel.cancellation import close_tree
            close_tree(tx,tenant,run_id,now)
        elif changed and not terminal("run",run["status"]):
            # Fatal loss wins over a concurrent wait. An UNKNOWN effect stays
            # reconcilable in the ledger even after the run has failed.
            waiting = any(x["status"] == "WAITING" for x in changed)
            if required_failure or (not waiting and any(x["status"] == "FAILED" for x in changed)):
                _fail_recovery(tx, tenant, run_id, now, deadline=False)
            elif waiting:
                set_status(tx,tenant,run_id,"WAITING",now=now)
            event(tx,tenant,run_id,"RunRecovered",{"attempts":changed},now)
    return changed
