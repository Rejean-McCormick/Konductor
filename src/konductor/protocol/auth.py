"""Scope construction for explicitly enabled local preview; shared profiles require OIDC."""
from konductor.adapters.auth.local import local_principal
from konductor.domain.models import Principal
from konductor.contracts.errors import require,ErrorCode
def local_for_runtime(runtime):
    require(runtime.config.profile in {"local-sim","model-preview"},ErrorCode.UNAUTHORIZED,"shared profile requires a verified OIDC principal")
    p=local_principal();actions=set(p.actions);destinations=set(p.destinations)
    if runtime.config.allow_remote_models:
        actions.add("MODEL_EGRESS");destinations.update(x["host"] for x in runtime.config.manifest["remote_models"])
    if runtime.config.manifest.get("sandbox",{}).get("enabled") is True:
        actions.add("SANDBOX_EXEC");destinations.add("sandbox-offline")
    return Principal(p.tenant_id,p.principal_id,frozenset(actions),frozenset(destinations),p.resources)
