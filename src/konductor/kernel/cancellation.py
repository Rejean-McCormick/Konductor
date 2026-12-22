"""Cancel descendants before parent closure; fence all reservations and ambiguous work."""
from konductor.contracts.states import terminal
from konductor.kernel.journal import set_status,event,get_run
from konductor.kernel.transitions import change,bulk
from konductor.kernel import reservations

def request_cancel_tree(tx,tenant,run_id,now,reason,visited=None):
    visited=set() if visited is None else visited
    if run_id in visited:return
    visited.add(run_id)
    run=get_run(tx,tenant,run_id)
    if terminal("run",run["status"]):return
    if run["status"]!="CANCEL_REQUESTED":
        set_status(tx,tenant,run_id,"CANCEL_REQUESTED",now=now)
        tx.execute("UPDATE runs SET generation=generation+1 WHERE tenant=? AND run_id=?",(tenant,run_id))
        bulk(tx,tenant,run_id,"task",("PLANNED","READY","WAITING","RETRY_WAIT"),"CANCELLED",now=now)
        bulk(tx,tenant,run_id,"effect",("RECORDED","AUTHORIZED"),"CANCELLED",now=now)
        tx.execute("UPDATE interrupts SET status='CANCELLED' WHERE tenant=? AND run_id=? AND status='OPEN'",(tenant,run_id))
        tx.execute("UPDATE approvals SET status='CANCELLED' WHERE tenant=? AND run_id=? AND status='PENDING'",(tenant,run_id))
        for a in tx.all("SELECT * FROM attempts WHERE tenant=? AND run_id=? AND status='RESULT_RECORDED'",(tenant,run_id)):
            reservations.release(tx,tenant,a["reservation_id"],unknown=True)
            change(tx,tenant,run_id,"attempt",a["attempt_id"],"CANCELLED",now=now)
        event(tx,tenant,run_id,"CancelRequested",{"reason":reason},now)
    for child in tx.all("SELECT child_run_id FROM subruns WHERE tenant=? AND parent_run_id=?",(tenant,run_id)):
        request_cancel_tree(tx,tenant,child["child_run_id"],now,"parent-cancelled",visited)
def close_tree(tx,tenant,run_id,now):
    run=get_run(tx,tenant,run_id)
    if terminal("run",run["status"]):return True
    if run["status"]!="CANCEL_REQUESTED":return False
    for c in tx.all("SELECT child_run_id FROM subruns WHERE tenant=? AND parent_run_id=?",(tenant,run_id)):
        if not close_tree(tx,tenant,c["child_run_id"],now):return False
    # Outstanding local worker leases fence claim and are conservatively accounted as unknown.
    for a in tx.all("SELECT * FROM attempts WHERE tenant=? AND run_id=? AND status IN ('STARTED','CLAIMED') AND lease_until<=?",(tenant,run_id,now)):
        reservations.release(tx,tenant,a["reservation_id"],unknown=True)
        change(tx,tenant,run_id,"attempt",a["attempt_id"],"EXPIRED",now=now)
    active=tx.one("SELECT attempt_id FROM attempts WHERE tenant=? AND run_id=? AND status IN ('STARTED','CLAIMED','RESULT_RECORDED')",(tenant,run_id))
    if active:return False
    bulk(tx,tenant,run_id,"task",("PLANNED","READY","WAITING","RUNNING","RETRY_WAIT"),"CANCELLED",now=now)
    bulk(tx,tenant,run_id,"effect",("DISPATCHED",),"UNKNOWN",now=now)
    set_status(tx,tenant,run_id,"CANCELLED",now=now)
    event(tx,tenant,run_id,"RunCancelled",{"reconciliation_retained":True},now)
    return True
