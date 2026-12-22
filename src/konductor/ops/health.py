"""Readiness reports observations, not qualification."""
from importlib.resources import files
from konductor.contracts.canonical import blob_digest

def readiness(runtime):
    try:
        expected={p.name.split("_")[0]:blob_digest(p.read_bytes()) for p in files("konductor.resources").iterdir() if p.name.endswith(".sql")}
        with runtime.store.read() as tx:
            versions=tx.all("SELECT migration_id,digest FROM schema_versions ORDER BY migration_id")
        migrations={v["migration_id"]:v["digest"] for v in versions}
        schema_ok=expected==migrations
        providers=runtime.kernel.executor.gateway.providers
        provider_status={key:bool(provider.health()) for key,provider in providers.items()}
        tools=runtime.hands.registry.list()
        checks={"schema":schema_ok,"policy":bool(runtime.policy.available),"model":any(provider_status.values())}
        return {"ready":all(checks.values()),"checks":checks,"schema_versions":versions,"profile":runtime.config.profile,
                "providers":provider_status,"external_effects_configured":any(not x["simulated"] for x in tools),
                "qualified":False}
    except Exception:
        return {"ready":False,"reason":"DEPENDENCY_UNAVAILABLE","qualified":False}

def liveness():return {"alive":True}
