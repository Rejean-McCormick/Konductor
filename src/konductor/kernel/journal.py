from konductor.contracts.canonical import dumps,loads,digest
from konductor.contracts.ids import new_id
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.states import transition
from konductor.kernel.transitions import change
from konductor.kernel import reductions

def get_run(tx,tenant,run_id):
    return tx.must("SELECT * FROM runs WHERE tenant=? AND run_id=?",(tenant,run_id))
def owner_run(tx,principal,run_id):
    run=get_run(tx,principal.tenant_id,run_id)
    require(principal.can_read(run["owner"],run_id),ErrorCode.NOT_FOUND,"resource unavailable")
    return run
def set_status(tx,tenant,run_id,new,guard=True,now=None):
    run=get_run(tx,tenant,run_id);old=run["status"]
    if old!=new:change(tx,tenant,run_id,"run",run_id,new,condition=guard,extra={"updated_at":now or run["updated_at"]},now=now)
def snapshot(tx,tenant,run_id):
    run=get_run(tx,tenant,run_id)
    tasks=tx.all("SELECT task_id,node_id,kind,status,depends,required,tries,fence,wave,output FROM tasks WHERE tenant=? AND run_id=? ORDER BY node_id",(tenant,run_id))
    for t in tasks:
        t["depends"]=loads(t["depends"]);t["output"]=loads(t["output"]) if t["output"] else None
    budgets=tx.all("SELECT unit,limit_value,reserved,used,uncertain FROM budgets WHERE tenant=? AND run_id=? ORDER BY unit",(tenant,run_id))
    plan=tx.one("SELECT revision,record FROM plans WHERE tenant=? AND run_id=? ORDER BY revision DESC LIMIT 1",(tenant,run_id))
    active_plan={"revision":plan["revision"],"workflow":loads(plan["record"]),"digest":digest(loads(plan["record"]))} if plan else None
    return {"active_plan":active_plan,"run_id":run_id,"thread_id":run["thread_id"],"parent_run":run["parent_run"],"status":run["status"],"generation":run["generation"],
            "wave":run["wave"],"manifest":loads(run["manifest"]),"data":loads(run["data"]),
            "tasks":tasks,"budgets":budgets}

def event(tx,tenant,run_id,event_type,payload,now,*,checkpoint=True):
    run=get_run(tx,tenant,run_id);seq=run["sequence"]+1
    prev=tx.one("SELECT chain_hash,state,state_hash FROM journal WHERE tenant=? AND run_id=? AND seq=?",(tenant,run_id,seq-1))
    state=snapshot(tx,tenant,run_id);state_hash=digest(state);event_id=new_id("event")
    ops=reductions.diff(loads(prev["state"]) if prev else None,state)
    payload={**payload,"reduction_version":reductions.VERSION,"reduction_digest":digest(ops)}
    envelope={"event_id":event_id,"run_id":run_id,"sequence":seq,"type":event_type,"timestamp":now,"payload":payload,"state_hash":state_hash}
    chain_hash=digest({"previous":prev["chain_hash"] if prev else None,"envelope":envelope})
    tx.execute("INSERT INTO journal VALUES(?,?,?,?,?,?,?,?,?,?)",(tenant,run_id,seq,event_id,event_type,now,dumps(payload),dumps(state),state_hash,chain_hash))
    tx.execute("INSERT INTO journal_reductions VALUES(?,?,?,?,?,?,?)",(tenant,run_id,seq,reductions.VERSION,prev["state_hash"] if prev else None,dumps(ops),state_hash))
    tx.execute("UPDATE runs SET sequence=?,updated_at=? WHERE tenant=? AND run_id=?",(seq,now,tenant,run_id))
    if checkpoint:tx.execute("INSERT INTO checkpoints VALUES(?,?,?,?,?,?)",(tenant,run_id,seq,new_id("checkpoint"),dumps(state),state_hash))
    tx.execute("INSERT INTO outbox(tenant,event_id,destination,run_id,seq,payload,status) VALUES(?,?,?,?,?,?,?)",(tenant,event_id,"local",run_id,seq,dumps(envelope),"READY"))
    return envelope
def replay(tx,tenant,run_id,through=None):
    run=get_run(tx,tenant,run_id);through=run["sequence"] if through is None else through
    require(0<through<=run["sequence"],ErrorCode.REPLAY_UNAVAILABLE,"invalid sequence")
    rows=tx.all("SELECT * FROM journal WHERE tenant=? AND run_id=? AND seq<=? ORDER BY seq",(tenant,run_id,through))
    require(len(rows)==through,ErrorCode.REPLAY_UNAVAILABLE,"journal missing")
    prev=None;state_reduced=None;last_state_hash=None;legacy=False
    for i,row in enumerate(rows,1):
        state=loads(row["state"]);payload=loads(row["payload"])
        require(row["seq"]==i and digest(state)==row["state_hash"],ErrorCode.INTEGRITY_VIOLATION,"snapshot hash mismatch")
        env={"event_id":row["event_id"],"run_id":run_id,"sequence":i,"type":row["event_type"],"timestamp":row["ts"],"payload":payload,"state_hash":row["state_hash"]}
        expected=digest({"previous":prev,"envelope":env})
        require(expected==row["chain_hash"],ErrorCode.INTEGRITY_VIOLATION,"journal chain mismatch")
        r=tx.one("SELECT * FROM journal_reductions WHERE tenant=? AND run_id=? AND seq=?",(tenant,run_id,i))
        if r:
            ops=loads(r["operations"])
            require(r["previous_hash"]==last_state_hash and digest(ops)==payload.get("reduction_digest"),ErrorCode.INTEGRITY_VIOLATION,"reduction chain")
            state_reduced=reductions.reduce(state_reduced,ops,r["reducer_version"])
            require(digest(state_reduced)==r["result_hash"]==row["state_hash"],ErrorCode.INTEGRITY_VIOLATION,"independent reduction mismatch")
        else:
            require("reduction_digest" not in payload,ErrorCode.REPLAY_UNAVAILABLE,"reduction absent")
            state_reduced=state;legacy=True
        last_state_hash=row["state_hash"];prev=expected
    return {"run_id":run_id,"sequence":through,"state":state_reduced,"reducer_verified":not legacy,"state_hash":rows[-1]["state_hash"],"chain_hash":prev,"mode":"REPLAY","external_calls":0}
