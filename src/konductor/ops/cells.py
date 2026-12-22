"""Owner-supplied routing manifest. No discovery, migration or cross-cell fallback."""
from dataclasses import dataclass
from konductor.contracts.canonical import digest
from konductor.contracts.errors import require,ErrorCode

@dataclass(frozen=True)
class Cell:
    id:str
    region:str
    risk_classes:tuple[str,...]
    capacity:int
class CellRouter:
    def __init__(self,manifest,expected_digest):
        require(digest(manifest)==expected_digest,ErrorCode.INTEGRITY_VIOLATION,"routing manifest digest")
        require(set(manifest)=={"revision","cells","tenants"},ErrorCode.INVALID_CONTRACT,"cell manifest")
        cells=[Cell(x["id"],x["region"],tuple(x["risk_classes"]),x["capacity"]) for x in manifest["cells"]]
        require(len({x.id for x in cells})==len(cells) and all(type(x.capacity) is int and x.capacity>0 for x in cells),ErrorCode.INVALID_CONTRACT,"cell capacity/identity")
        self._cells={x.id:x for x in cells};self._routes=dict(manifest["tenants"]);self.revision=manifest["revision"]
    def select(self,tenant,*,risk,region=None):
        cell=self._cells.get(self._routes.get(tenant))
        require(cell is not None and risk in cell.risk_classes and (region is None or cell.region==region),ErrorCode.UNAUTHORIZED,"assigned cell ineligible")
        return cell
    def assert_run_cell(self,tenant,recorded_cell,*,risk,region=None):
        chosen=self.select(tenant,risk=risk,region=region)
        require(chosen.id==recorded_cell,ErrorCode.CONFLICT,"run pinned to different cell; explicit migration required")
        return chosen
def fair_turns(items,tenant_order,limit):
    """Bounded round-robin selection for a previously authorized local queue."""
    queues={tenant:[] for tenant in tenant_order}
    for item in items:
        if item["tenant"] in queues:queues[item["tenant"]].append(item)
    out=[]
    while len(out)<limit:
        progress=False
        for t in tenant_order:
            if queues[t] and len(out)<limit:
                out.append(queues[t].pop(0));progress=True
        if not progress:break
    return out
