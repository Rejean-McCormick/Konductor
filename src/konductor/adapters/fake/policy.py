from konductor.contracts.ids import Clock,add_seconds,ref
from konductor.contracts.canonical import digest
class LocalPolicy:
    """Local simulator only. No external authority or remote destinations."""
    revision="2.0"
    def __init__(self,clock=None): self.clock=clock or Clock();self.revoked=set();self.available=True
    def decide(self,principal,action,target,context):
        now=self.clock.now()
        allowed=self.available and principal.has(action) and (principal.tenant_id,action) not in self.revoked
        if action.startswith("FAKE_") or action in {"MODEL_EGRESS","SANDBOX_EXEC"}: allowed=allowed and target in principal.destinations
        return {"decision":"ALLOW" if allowed else ("DENY" if self.available else "INDETERMINATE"),
                "policy_ref":ref("policy","local-sim",self.revision),"principal_ref":principal.as_ref(),
                "expiry":add_seconds(now,30),"issued_at":now,
                "action_digest":digest({"action":action,"target":target,"context":context})}
    def revoke(self,tenant,action):self.revoked.add((tenant,action))
