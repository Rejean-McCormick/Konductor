from dataclasses import dataclass,asdict
from konductor.contracts.canonical import digest,dumps,loads
from konductor.contracts.errors import require,ErrorCode
@dataclass(frozen=True)
class AgentSpec:
    id:str;version:str;capability:str
    modes:tuple[str,...]
    max_iterations:int
    model_profiles:tuple[str,...]=("fake-local",)
    tool_capabilities:tuple[str,...]=()
class AgentRegistry:
    def __init__(self,store=None):self._entries={};self.store=store
    def add(self,spec):
        require(0<spec.max_iterations<=64 and set(spec.modes)<={"D0","D1","D2","D3","D4"},ErrorCode.INVALID_CONTRACT,"agent bounds")
        key=(spec.id,spec.version);h=digest(asdict(spec))
        old=self._entries.get(key)
        require(old is None or old[1]==h,ErrorCode.CONFLICT,"agent version immutable")
        self._entries[key]=(spec,h)
        if self.store:
            with self.store.transaction() as tx:
                old=tx.one("SELECT digest FROM catalog_versions WHERE kind='agent' AND id=? AND version=?",key)
                if old:require(old["digest"]==h,ErrorCode.CONFLICT,"durable agent version immutable")
                else:tx.execute("INSERT INTO catalog_versions VALUES(?,?,?,?,?,?)",("agent",spec.id,spec.version,h,dumps(asdict(spec)),1))
    def eligible(self,capability,mode,allowed_profiles,allowed_tools):
        return [spec for spec,_ in self._entries.values() if spec.capability==capability and mode in spec.modes and set(spec.model_profiles)<=set(allowed_profiles) and set(spec.tool_capabilities)<=set(allowed_tools)]
    def resolve(self,id,version):
        require((id,version) in self._entries,ErrorCode.NOT_FOUND,"agent unavailable");return self._entries[(id,version)][0]

    def pins(self):
        from konductor.contracts.ids import ref
        return [ref("agent",spec.id,spec.version,h) for spec,h in sorted(self._entries.values(),key=lambda x:(x[0].id,x[0].version))]
