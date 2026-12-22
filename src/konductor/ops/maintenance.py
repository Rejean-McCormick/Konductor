from konductor.kernel.recovery import recover
def recover_owned(runtime,p):
    return {r["run_id"]:recover(runtime.store,p,r["run_id"],runtime.clock) for r in runtime.kernel.list_runs(p) if r["status"] in {"RUNNING","CANCEL_REQUESTED","WAITING"}}
