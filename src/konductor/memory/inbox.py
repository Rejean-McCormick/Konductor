"""Durable local projection consumer. Duplicate messages are acknowledged only after commit."""
from konductor.contracts.canonical import loads,dumps,digest
from konductor.contracts.errors import require,ErrorCode
class MatrixInbox:
    def __init__(self,store,clock):self.store=store;self.clock=clock
    def accept(self,tenant,event,key):
        require(event["event_id"]==key,ErrorCode.INTEGRITY_VIOLATION,"outbox key mismatch")
        h=digest(event);rid=event["run_id"];seq=event["sequence"]
        with self.store.transaction() as tx:
            seen=tx.one("SELECT payload_digest FROM event_inbox WHERE tenant=? AND consumer='matrix' AND event_id=?",(tenant,key))
            if seen:
                require(seen["payload_digest"]==h,ErrorCode.INTEGRITY_VIOLATION,"duplicate message differs");return
            source=tx.must("SELECT * FROM journal WHERE tenant=? AND run_id=? AND seq=?",(tenant,rid,seq))
            require(source["event_id"]==key and source["state_hash"]==event["state_hash"] and digest(loads(source["state"]))==event["state_hash"],ErrorCode.INTEGRITY_VIOLATION,"projection source invalid")
            current=tx.one("SELECT watermark FROM projections WHERE tenant=? AND run_id=?",(tenant,rid))
            watermark=current["watermark"] if current else 0
            require(seq<=watermark+1,ErrorCode.RETRYABLE_DEPENDENCY,"projection gap")
            if seq>watermark:
                tx.execute("INSERT INTO projections VALUES(?,?,?,?,?) ON CONFLICT(tenant,run_id) DO UPDATE SET watermark=excluded.watermark,state=excluded.state,updated_at=excluded.updated_at WHERE projections.watermark<excluded.watermark",(tenant,rid,seq,source["state"],self.clock.now()))
            tx.execute("INSERT INTO event_inbox VALUES(?,?,?,?,?,?,?)",(tenant,"matrix",key,rid,seq,h,self.clock.now()))
