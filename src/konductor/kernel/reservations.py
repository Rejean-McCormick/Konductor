from konductor.contracts.canonical import dumps,loads
from konductor.contracts.budgets import UNITS,quantities
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.contracts.ids import new_id

def initialize(tx,tenant,run,budget):
    for unit,n in quantities(budget).items():
        tx.execute("INSERT INTO budgets(tenant,run_id,unit,limit_value) VALUES(?,?,?,?)",(tenant,run,unit,n))

def reserve(tx,tenant,run,requested):
    req=quantities(requested)
    require(all(n>=0 for n in req.values()),ErrorCode.INVALID_CONTRACT,"negative reservation")
    rows=tx.all("SELECT * FROM budgets WHERE tenant=? AND run_id=?",(tenant,run));by={x["unit"]:x for x in rows}
    for u,n in req.items():
        r=by[u];require(r["used"]+r["reserved"]+r["uncertain"]+n<=r["limit_value"],ErrorCode.BUDGET_EXHAUSTED,u)
    rid=new_id("reservation")
    for u,n in req.items():tx.execute("UPDATE budgets SET reserved=reserved+? WHERE tenant=? AND run_id=? AND unit=?",(n,tenant,run,u))
    tx.execute("INSERT INTO reservations VALUES(?,?,?,?,?,NULL)",(tenant,rid,run,dumps(req),"RESERVED"))
    return rid

def settle(tx,tenant,rid,used=None,uncertain=None):
    used=quantities(used or {});uncertain=quantities(uncertain or {})
    row=tx.must("SELECT * FROM reservations WHERE tenant=? AND reservation_id=?",(tenant,rid))
    settlement={"used":used,"uncertain":uncertain}
    if row["status"]!="RESERVED":
        require(loads(row["settlement"] or "{}")==settlement,ErrorCode.CONFLICT,"reservation already settled")
        return
    req=loads(row["quantities"])
    # Never make an overrun invisible. Settlement records actual consumption; future admissions stop.
    for u,n in req.items():
        require(used[u]>=0 and uncertain[u]>=0,ErrorCode.INVALID_CONTRACT,"invalid settlement")
        tx.execute("UPDATE budgets SET reserved=reserved-?,used=used+?,uncertain=uncertain+? WHERE tenant=? AND run_id=? AND unit=?",
                   (n,used[u],uncertain[u],tenant,row["run_id"],u))
    tx.execute("UPDATE reservations SET status=?,settlement=? WHERE tenant=? AND reservation_id=?",("UNCERTAIN" if any(uncertain.values()) else "SETTLED",dumps(settlement),tenant,rid))
def release(tx,tenant,rid,unknown=False):
    row=tx.must("SELECT * FROM reservations WHERE tenant=? AND reservation_id=?",(tenant,rid))
    if row["status"]=="RESERVED":settle(tx,tenant,rid,uncertain=loads(row["quantities"]) if unknown else {})
