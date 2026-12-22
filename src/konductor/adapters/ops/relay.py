from konductor.contracts.canonical import loads
from konductor.contracts.ids import add_seconds
from konductor.contracts.errors import require,ErrorCode
class OutboxRelay:
    def __init__(self,store,clock,publish,max_attempts=5):
        self.store=store;self.clock=clock;self.publish=publish;self.max_attempts=max_attempts
    def tick(self,tenant):
        now=self.clock.now()
        with self.store.transaction() as tx:
            tx.execute("UPDATE outbox SET status='DEAD' WHERE tenant=? AND status='CLAIMED' AND lease_until<=? AND attempts>=?",(tenant,now,self.max_attempts))
            row=tx.one("SELECT * FROM outbox WHERE tenant=? AND (status='READY' OR (status='CLAIMED' AND lease_until<=?)) AND attempts<? ORDER BY run_id,seq LIMIT 1",(tenant,now,self.max_attempts))
            if not row:return None
            tx.execute("UPDATE outbox SET status='CLAIMED',attempts=attempts+1,lease_until=? WHERE tenant=? AND event_id=? AND destination=?",(add_seconds(now,30),tenant,row["event_id"],row["destination"]))
        try:self.publish(tenant,loads(row["payload"]),row["event_id"]);status="DELIVERED"
        except Exception:status="DEAD" if row["attempts"]+1>=self.max_attempts else "READY"
        with self.store.transaction() as tx:
            tx.execute("UPDATE outbox SET status=?,lease_until=NULL WHERE tenant=? AND event_id=? AND destination=? AND attempts=? AND status='CLAIMED'",(status,tenant,row["event_id"],row["destination"],row["attempts"]+1))
        return {"event_id":row["event_id"],"status":status}
