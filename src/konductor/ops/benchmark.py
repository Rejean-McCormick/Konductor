"""Deferred synthetic benchmark. Run only on explicit command; never sends live requests."""
import json,tempfile,time,statistics
from pathlib import Path
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.protocol.demo import DOCUMENTS
from konductor.protocol.commands import mission_command
from konductor.contracts.errors import require,ErrorCode
MODES={"D0":"audit-inventory","D1":"audit-docs-readonly","D2":"audit-conditional","D3":"audit-agent","D4":"audit-delegated"}
def benchmark(repetitions=5):
    require(type(repetitions) is int and 1<=repetitions<=100,ErrorCode.INVALID_CONTRACT,"benchmark repetitions")
    results=[]
    for mode,workflow in MODES.items():
        samples=[];statuses={};calls=[]
        for i in range(repetitions):
            with tempfile.TemporaryDirectory(prefix="konductor-benchmark-") as home:
                runtime=build_runtime(Config(Path(home)));p=local_principal()
                refs=[runtime.artifacts.put(p,value.encode(),metadata={"name":name,"synthetic":True}) for name,value in DOCUMENTS.items()]
                start=time.perf_counter_ns()
                ack=runtime.kernel.submit(p,mission_command(runtime,refs,"Benchmark synthétique",workflow=workflow))
                result=runtime.kernel.run_until_blocked(p,ack["run_id"])
                samples.append((time.perf_counter_ns()-start)//1_000_000)
                statuses[result["status"]]=statuses.get(result["status"],0)+1
                calls.append(next(b["used"] for b in runtime.kernel.inspect(p,ack["run_id"])["state"]["budgets"] if b["unit"]=="model_calls"))
        ordered=sorted(samples);results.append({"mode":mode,"workflow":workflow,"p50_ms":int(statistics.median(samples)),"p95_ms":ordered[(95*len(ordered)+99)//100-1],"statuses":statuses,"model_calls":calls})
    return {"profile":"local-sim","synthetic":True,"qualification":False,"repetitions":repetitions,"results":results}
