"""Bounded retry queue; never retries an ambiguous effect or model use."""
from konductor.contracts.ids import add_seconds
from konductor.contracts.canonical import loads
from konductor.kernel.journal import event

SAFE={"RETRYABLE_DEPENDENCY","RATE_LIMITED"}
COGNITIVE={"ANALYZE","MODEL","AGENT"}
def enqueue(tx,tenant,run_id,t,result,now):
    if t["kind"] not in COGNITIVE or result["failure"] not in SAFE or any(result.get("uncertain",{}).values()) or t["tries"]>=t["max_attempts"]:return False
    delay=min(60,2**max(0,t["tries"]-1));due=add_seconds(now,delay)
    tx.execute("INSERT INTO retry_queue VALUES(?,?,?,?,?)",(tenant,run_id,t["task_id"],due,result["failure"]))
    return True

def release_due(tx,tenant,run_id,now):
    rows=tx.all("SELECT task_id FROM retry_queue WHERE tenant=? AND run_id=? AND due<=? ORDER BY due,task_id",(tenant,run_id,now))
    for row in rows:
        from konductor.kernel.transitions import change
        change(tx,tenant,run_id,"task",row["task_id"],"READY",now=now)
        tx.execute("DELETE FROM retry_queue WHERE tenant=? AND run_id=? AND task_id=?",(tenant,run_id,row["task_id"]))
    if rows:event(tx,tenant,run_id,"RetryDue",{"task_ids":[r["task_id"] for r in rows]},now)
    return len(rows)
