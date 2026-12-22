"""Content-addressed ABI records. Only scoped owners may resolve a reference."""
from konductor.contracts.abi import validate
from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.ids import ref
from konductor.contracts.errors import require,ErrorCode

def put(tx,p,kind,id,record,*,version="2.0",run_id=None,schema=None):
    if schema:validate(schema,record)
    h=digest(record)
    old=tx.one("SELECT digest,owner FROM runtime_records WHERE tenant=? AND kind=? AND id=? AND version=?",(p.tenant_id,kind,id,version))
    if old:
        require(old["digest"]==h and old["owner"]==p.principal_id,ErrorCode.CONFLICT,"immutable record")
    else:
        tx.execute("INSERT INTO runtime_records VALUES(?,?,?,?,?,?,?,?)",(p.tenant_id,kind,id,version,h,p.principal_id,run_id,dumps(record)))
    return ref(kind,id,version,h)
def resolve(tx,p,reference):
    row=tx.must("SELECT * FROM runtime_records WHERE tenant=? AND kind=? AND id=? AND version=?",(p.tenant_id,reference["kind"],reference["id"],reference["version"]))
    require(p.can_read(row["owner"],row["run_id"] or row["id"]),ErrorCode.NOT_FOUND,"record unavailable")
    if row["run_id"]:
        from konductor.memory.retention import assert_history_available
        run=tx.must("SELECT * FROM runs WHERE tenant=? AND run_id=?",(p.tenant_id,row["run_id"]))
        assert_history_available(tx,p.tenant_id,run)
    value=loads(row["record"])
    require(digest(value)==row["digest"] and reference.get("digest",row["digest"])==row["digest"],ErrorCode.INTEGRITY_VIOLATION,"record digest")
    return value
def scope(p,refs=(),actions=None,destinations=None):
    a=set(p.actions if actions is None else actions);d=set(p.destinations if destinations is None else destinations)
    require(a<=p.actions and d<=p.destinations,ErrorCode.UNAUTHORIZED,"scope expansion")
    return validate("Scope",{"tenant_id":p.tenant_id,"resource_refs":list(refs),"actions":sorted(a),"destinations":sorted(d)})
def command_envelope(p,command,issued_at,refs=()):
    validate("ClientCommand",command)
    return validate("CommandEnvelope",{**command,"accepted_at":issued_at,"principal_ref":p.as_ref(),"tenant_scope":scope(p,refs)})
