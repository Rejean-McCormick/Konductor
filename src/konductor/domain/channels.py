"""Versioned channel contracts with immutable writer identity and bounded payload."""
from dataclasses import dataclass
from konductor.contracts.canonical import canonical_bytes
from konductor.contracts.errors import require,ErrorCode
@dataclass(frozen=True)
class Channel:
    id:str
    kind:str
    writers:frozenset[str]
    value_type:str="any"
    max_bytes:int=2_000_000
    visibility:str="RUNTIME_ONLY"
class Channels:
    def __init__(self,workflow):
        self.entries={}
        for n in workflow.nodes:
            names=[]
            if n.kind=="INVENTORY":names=[("fact.inventory","SET","list")]
            elif n.kind in {"ANALYZE","MODEL","AGENT"}:names=[("findings","APPEND","list")]
            elif n.kind in {"EVALUATE","EVALUATOR"}:names=[("fact.verdict","SET","dict")]
            elif n.kind in {"FINALIZE","FINALIZER"}:names=[("fact.report","SET","dict")]
            elif n.kind=="DECISION":names=[("result.decision."+n.id,"SET","dict")]
            elif n.kind=="FANOUT":names=[("result.fanout."+n.id,"SET","dict")]
            elif n.kind in {"FANIN","SUBWORKFLOW","DETERMINISTIC"}:names=[("result."+n.id,"SET","any")]
            for name,op,typ in names:
                old=self.entries.get(name);writers=(old.writers if old else frozenset())|{n.id}
                require(op=="APPEND" or len(writers)==1,ErrorCode.INVALID_CONTRACT,"single-writer channel "+name)
                self.entries[name]=Channel(name,op,frozenset(writers),typ)
    def check(self,write):
        c=self.entries.get(write["channel"]);op=write.get("operation","SET")
        require(c and write["producer"] in c.writers and c.kind==op,ErrorCode.UNAUTHORIZED,"undeclared channel writer/reducer")
        value=write["value"]
        require(c.value_type=="any" or c.value_type=="list" and isinstance(value,list) or c.value_type=="dict" and isinstance(value,dict),ErrorCode.INVALID_CONTRACT,"channel value type")
        require(len(canonical_bytes(value))<=c.max_bytes,ErrorCode.BUDGET_EXHAUSTED,"channel capacity")
        return c
    def checked_reduce(self,tx,tenant,run_id,state,writes):
        from konductor.kernel.reducer import reduce_writes
        for w in writes:
            c=self.check(w)
            if c.kind=="SET":
                old=tx.one("SELECT writer FROM channel_writers WHERE tenant=? AND run_id=? AND channel=?",(tenant,run_id,c.id))
                require(old is None or old["writer"]==w["producer"],ErrorCode.CONFLICT,"persistent single writer")
                if not old:tx.execute("INSERT INTO channel_writers VALUES(?,?,?,?)",(tenant,run_id,c.id,w["producer"]))
        return reduce_writes(state,writes)
