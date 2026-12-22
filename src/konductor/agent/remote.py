"""Explicit remote model composition; no credential lookup or network call at import/startup."""
from dataclasses import dataclass
from pathlib import Path
import os
from konductor.contracts.canonical import loads,digest
from konductor.contracts.errors import require,ErrorCode
from konductor.agent.profiles import Profile
from konductor.adapters.models.openai_compatible import OpenAICompatible

@dataclass(frozen=True)
class RemoteConfig:
    id:str; version:str; endpoint:str; model:str; host:str; secret_env:str
    context_limit:int; output_limit:int; price_micros_per_1000:int; timeout:int
    @classmethod
    def parse(cls,obj):
        require(set(obj)=={"id","version","endpoint","model","host","secret_env","context_limit","output_limit","price_micros_per_1000","timeout"},ErrorCode.INVALID_CONTRACT,"remote profile fields")
        result=cls(**obj)
        require(result.price_micros_per_1000>0 and 1<=result.context_limit<=1000000 and 1<=result.output_limit<=40000 and 1<=result.timeout<=120,ErrorCode.INVALID_CONTRACT,"remote profile limits")
        require(result.secret_env.startswith("KONDUCTOR_MODEL_") and result.id!="fake-local",ErrorCode.UNAUTHORIZED,"credential namespace")
        return result
    def attach(self,providers,profiles):
        adapter=OpenAICompatible(self.id,self.endpoint,self.model,lambda:None,[self.host],timeout=self.timeout)
        adapter.secret_name=self.secret_env;adapter.destination=self.host
        providers[self.id]=adapter
        profiles.add(Profile(self.id,self.version,self.id,("audit-docs",),self.context_limit,self.output_limit,("export-approved",),self.host,self.price_micros_per_1000,False))
        return adapter
