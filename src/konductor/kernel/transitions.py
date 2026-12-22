"""One checked CAS transition path for durable state changes."""
from konductor.contracts.states import transition,guard_for
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import new_id,utc_now
from konductor.contracts.canonical import dumps

# Fixed identifiers, never interpolated from a request.
_TABLE={
    "run":("runs","run_id"),
    "task":("tasks","task_id"),
    "attempt":("attempts","attempt_id"),
    "effect":("effect_intents","operation_id"),
}
def change(tx,tenant,run_id,kind,resource_id,target,*,condition=True,extra=None,now=None):
    require(kind in _TABLE,ErrorCode.INVALID_CONTRACT,"unknown state kind")
    table,key=_TABLE[kind];extra=extra or {}
    allowed={"run":{"updated_at","generation"},"task":{"output","tries","fence","wave","depends","config"},"attempt":{"lease_until"},"effect":{"dispatch_count"}}[kind]
    require(set(extra)<=allowed,ErrorCode.INVALID_CONTRACT,"invalid transition fields")
    row=tx.must(f"SELECT * FROM {table} WHERE tenant=? AND run_id=? AND {key}=?",(tenant,run_id,resource_id))
    if row["status"]==target:return row
    old=row["status"];transition(kind,old,target,condition)
    fields={"status":target,**extra}
    cur=tx.execute(f"UPDATE {table} SET "+",".join(k+"=?" for k in fields)+f" WHERE tenant=? AND run_id=? AND {key}=? AND status=?",(*fields.values(),tenant,run_id,resource_id,old))
    require(cur.rowcount==1,ErrorCode.CONFLICT,"transition CAS lost")
    tx.execute("INSERT INTO transition_audit VALUES(?,?,?,?,?,?,?,?,?)",(tenant,run_id,new_id("change"),kind,resource_id,old,target,guard_for(kind,old,target),now or utc_now()))
    return row
def bulk(tx,tenant,run_id,kind,statuses,target,*,now=None,condition=True):
    table,key=_TABLE[kind];statuses=tuple(statuses)
    rows=tx.all(f"SELECT {key} FROM {table} WHERE tenant=? AND run_id=? AND status IN ("+",".join("?" for _ in statuses)+")",(tenant,run_id,*statuses))
    for r in rows:change(tx,tenant,run_id,kind,r[key],target,condition=condition,now=now)
    return len(rows)
