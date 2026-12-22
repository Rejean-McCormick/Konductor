"""Pinned model profiles and deterministic eligibility, never provider auto-activation."""
from dataclasses import dataclass,asdict
from konductor.contracts.canonical import digest
from konductor.contracts.errors import require,ErrorCode
@dataclass(frozen=True)
class Profile:
    id:str; version:str; provider_id:str; capabilities:tuple[str,...]
    context_limit:int; output_limit:int; allowed_data_classes:tuple[str,...]
    destination:str; cost_micros_per_1000:int=0; local_only:bool=True
class Profiles:
    def __init__(self):self._entries={}
    def add(self,profile):
        require(profile.context_limit>0 and profile.output_limit>0 and profile.cost_micros_per_1000>=0,ErrorCode.INVALID_CONTRACT,"profile limits")
        key=(profile.id,profile.version);h=digest(asdict(profile))
        require(key not in self._entries or self._entries[key][1]==h,ErrorCode.CONFLICT,"profile immutable")
        self._entries[key]=(profile,h)
    def pins(self):
        from konductor.contracts.ids import ref
        return [ref("model-profile",p.id,p.version,h) for p,h in self._entries.values()]
    def all(self):return [x[0] for x in self._entries.values()]
    def eligible(self,capability,*,input_tokens,output_tokens,data_classes,destinations,maximum_cost,local_only=True):
        result=[]
        for profile,h in self._entries.values():
            cost=(profile.cost_micros_per_1000*(input_tokens+output_tokens)+999)//1000
            if capability in profile.capabilities and input_tokens<=profile.context_limit and output_tokens<=profile.output_limit and set(data_classes)<=set(profile.allowed_data_classes) and (profile.local_only or (not local_only and profile.destination in destinations)) and cost<=maximum_cost:
                result.append((cost,profile.id,profile.version,profile))
        return [x[-1] for x in sorted(result,key=lambda x:x[:3])]
def local_profiles():
    profiles=Profiles();profiles.add(Profile("local-audit","2.0","fake-local",("audit-docs",),100000,40000,("local","export-approved"),"local"))
    return profiles
