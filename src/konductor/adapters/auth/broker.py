"""In-process scoped credential broker. No credentials ever enter serialized task context."""
from dataclasses import dataclass
from threading import Lock
from secrets import token_urlsafe
from konductor.contracts.ids import add_seconds,parse_utc
from konductor.contracts.errors import require,ErrorCode
@dataclass(frozen=True)
class Grant:
    tenant:str; principal:str; operation:str; audience:str; secret_name:str; expiry:str
class CredentialBroker:
    def __init__(self,clock,resolver,authority,*,enabled=False):
        self.clock=clock;self.resolver=resolver;self.authority=authority;self.enabled=enabled
        self._grants={};self._lock=Lock()
    def issue(self,p,operation,audience,secret_name,ttl=30):
        require(self.enabled and audience in p.destinations and type(ttl) is int and 0<ttl<=60,ErrorCode.UNAUTHORIZED,"credential broker disabled/unscoped")
        require(self.authority(p,operation,audience,secret_name),ErrorCode.UNAUTHORIZED,"fresh authority required")
        handle=token_urlsafe(32)
        with self._lock:self._grants[handle]=Grant(p.tenant_id,p.principal_id,operation,audience,secret_name,add_seconds(self.clock.now(),ttl))
        return handle
    def consume(self,p,handle,operation,audience):
        # Atomically one-shot; a denied use cannot preserve a potentially compromised grant.
        with self._lock:grant=self._grants.pop(handle,None)
        require(grant is not None and (grant.tenant,grant.principal,grant.operation,grant.audience)==(p.tenant_id,p.principal_id,operation,audience) and parse_utc(grant.expiry)>parse_utc(self.clock.now()),ErrorCode.UNAUTHORIZED,"credential grant invalid")
        require(self.authority(p,operation,audience,grant.secret_name),ErrorCode.UNAUTHORIZED,"authority no longer valid")
        secret=self.resolver(grant.secret_name)
        require(isinstance(secret,str) and bool(secret),ErrorCode.POLICY_UNAVAILABLE,"credential unavailable")
        return secret
    def revoke_operation(self,tenant,operation):
        with self._lock:
            self._grants={h:g for h,g in self._grants.items() if (g.tenant,g.operation)!=(tenant,operation)}
