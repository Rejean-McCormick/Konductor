from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.ids import Clock
from konductor.contracts.errors import require,ErrorCode
class FakeExport:
    """Simulated idempotent remote system, separate durable table for ambiguity tests."""
    def __init__(self,store,clock=None):self.store=store;self.clock=clock or Clock();self.timeout_once=False
    def execute(self,request):
        tenant=request["tenant"];key=request["idempotency_key"];args=request["args"];h=digest(args)
        with self.store.transaction() as tx:
            old=tx.one("SELECT * FROM fake_effects WHERE tenant=? AND idempotency_key=?",(tenant,key))
            if old:
                require(old["args_hash"]==h,ErrorCode.CONFLICT,"fake key conflict")
                result=loads(old["result"])
            else:
                result={"status":"CONFIRMED","remote_ref":"fake-receipt-"+key,"simulation":True,"args_hash":h}
                tx.execute("INSERT INTO fake_effects VALUES(?,?,?,?,?)",(tenant,key,h,dumps(result),self.clock.now()))
        if self.timeout_once:
            self.timeout_once=False;raise TimeoutError("simulated lost receipt")
        return result
    def reconcile(self,request):
        with self.store.read() as tx:row=tx.one("SELECT result FROM fake_effects WHERE tenant=? AND idempotency_key=?",(request["tenant"],request["idempotency_key"]))
        return loads(row["result"]) if row else {"status":"FAILED_NO_EFFECT","simulation":True,"proof":"no fake row"}

class FakeCompensation:
    """A new idempotent simulated reversal receipt; the original ledger is never erased."""
    def __init__(self,store,clock):self.store=store;self.clock=clock
    def execute(self,request):
        tenant=request["tenant"];args=request["args"];key=request["idempotency_key"];h=digest(args)
        with self.store.transaction() as tx:
            old=tx.one("SELECT * FROM fake_effects WHERE tenant=? AND idempotency_key=?",(tenant,key))
            if old:
                require(old["args_hash"]==h,ErrorCode.CONFLICT,"compensation key conflict")
                return loads(old["result"])
            original=tx.must("SELECT * FROM effect_intents WHERE tenant=? AND operation_id=?",(tenant,args["original_operation"]))
            require(original["status"]=="CONFIRMED" and original["digest"]==args["original_digest"],ErrorCode.UNAUTHORIZED,"original effect not confirmed")
            result={"status":"CONFIRMED","simulation":True,"remote_ref":"fake-compensation-"+key,"compensates":args["original_operation"],"args_hash":h}
            tx.execute("INSERT INTO fake_effects VALUES(?,?,?,?,?)",(tenant,key,h,dumps(result),self.clock.now()))
            return result
    def reconcile(self,request):
        with self.store.read() as tx:
            old=tx.one("SELECT result FROM fake_effects WHERE tenant=? AND idempotency_key=?",(request["tenant"],request["idempotency_key"]))
            return loads(old["result"]) if old else {"status":"FAILED_NO_EFFECT","simulation":True,"proof":"no simulated reversal row"}
