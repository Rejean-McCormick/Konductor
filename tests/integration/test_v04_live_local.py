"""Observed local regressions. No external credentials or live effects."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
import pytest
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.contracts.ids import FakeClock
from konductor.protocol.commands import mission_command,run_command
from konductor.protocol.demo import seed
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.domain.models import StepResult
from konductor.kernel.reservations import reserve

@pytest.fixture
def local(tmp_path):
    rt=build_runtime(Config(tmp_path),clock=FakeClock())
    p=local_principal()
    return rt,p

def test_concurrent_command_single_winner(local):
    rt,p=local; k=rt.kernel; rid=seed(rt,p)["run_id"]
    commands=[run_command(k,p,rid,"REQUEST_PAUSE",{"reason":name}) for name in ("first","second")]
    rendezvous=Barrier(2)
    def submit(cmd):
        rendezvous.wait(timeout=5)
        try:
            return k.command(p,cmd)["status"]
        except KonductorError as e:
            return e.code.value
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(submit,commands))==["CONFLICT","WAITING"]
    assert len(k.interrupts(p,rid))==1

def test_concurrent_budget_reservation_single_winner(local):
    rt,p=local; rid=seed(rt,p)["run_id"]
    with rt.store.read() as tx:
        limit=tx.must("SELECT limit_value FROM budgets WHERE tenant=? AND run_id=? AND unit='model_calls'",(p.tenant_id,rid))["limit_value"]
    rendezvous=Barrier(2)
    def claim(_):
        rendezvous.wait(timeout=5)
        try:
            with rt.store.transaction() as tx:
                reserve(tx,p.tenant_id,rid,{"model_calls":limit})
            return "OK"
        except KonductorError as e:return e.code.value
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(claim,range(2)))==["BUDGET_EXHAUSTED","OK"]

def test_pending_attempt_cannot_impersonate_sibling(local):
    rt,p=local; k=rt.kernel; rid=seed(rt,p,parallel=True)["run_id"]
    k.tick(p,rid) # inventory
    a=k.scheduler.claim(p,rid,"worker-a")
    b=k.scheduler.claim(p,rid,"worker-b")
    assert a.task_id!=b.task_id and a.fence==b.fence
    forged=replace(a,task_id=b.task_id,node_id=b.node_id)
    with pytest.raises(KonductorError):
        k.committer.pending(p,forged,StepResult(output={"forged":True},used={"task_count":1}))

def test_deadline_settles_inflight_reservations(local):
    rt,p=local;k=rt.kernel;rid=seed(rt,p)["run_id"]
    lease=k.scheduler.claim(p,rid)
    rt.clock.advance(1801)
    result=k.tick(p,rid)
    assert result["status"]=="FAILED"
    assert all(b["reserved"]==0 for b in result["state"]["budgets"])
    assert all(t["status"] not in {"RUNNING","READY","PLANNED"} for t in result["state"]["tasks"])
    with pytest.raises(KonductorError):k.committer.pending(p,lease,StepResult())

def test_http_body_guards_and_end_to_end(local):
    from fastapi.testclient import TestClient
    from konductor.protocol.api import create_app
    rt,p=local; token="synthetic-local-test-token-no-secrets"
    with TestClient(create_app(rt,token)) as client:
        headers={"Authorization":"Bearer "+token}
        assert client.get("/ready").json()["ready"]
        assert client.post("/v2/artifacts",headers={**headers,"Content-Type":"application/json"},content='{"content":"a","content":"b"}').status_code==422
        assert client.post("/v2/artifacts",headers={**headers,"Origin":"https://example.invalid"},json={"content":"a"}).status_code==403
        assert client.post("/v2/artifacts",headers={**headers,"Content-Type":"application/json"},content=b"x"*2_000_001).status_code==413
        response=client.post("/v2/artifacts",headers=headers,json={"content":"Synthetic fixture"})
        assert response.status_code==201
        command=mission_command(rt,[response.json()],"API synthetic")
        response=client.post("/v2/runs",headers=headers,json=command)
        assert response.status_code==202
        rid=response.json()["run_id"]
        state=client.post(f"/v2/runs/{rid}/execute",headers=headers).json()
        assert state["status"]=="SUCCEEDED"
        replay=client.get(f"/v2/runs/{rid}/replay",headers=headers).json()
        assert replay["reducer_verified"] and replay["external_calls"]==0
        events=client.get(f"/v2/runs/{rid}/events",headers=headers).json()
        assert len(events)==state["sequence"]
        with client.stream("GET",f"/v2/runs/{rid}/stream",headers=headers) as stream:
            ids=[int(line[4:]) for line in stream.iter_lines() if line.startswith("id: ")]
        assert ids==list(range(1,state["sequence"]+1))

def test_budget_limited_wave_serializes_feasible_work(local):
    from konductor.workflow.registry import audit_workflow
    from konductor.contracts.budgets import default_budget
    rt,p=local;k=rt.kernel
    wf=replace(audit_workflow(parallel=True,export=False),id="bounded-parallel")
    rt.registry.register(wf)
    refs=[rt.artifacts.put(p,b"Synthetic simple input") for _ in range(2)]
    budget=default_budget()
    budget["model_input_tokens"]=5100
    ack=k.submit(p,mission_command(rt,refs,"Bounded test",workflow=wf.id,budget=budget))
    result=k.run_until_blocked(p,ack["run_id"])
    assert result["status"]=="SUCCEEDED"
    analyses=[t for t in result["state"]["tasks"] if t["kind"]=="ANALYZE"]
    assert len(analyses)==2 and analyses[0]["wave"]!=analyses[1]["wave"]
    assert all(b["used"]+b["reserved"]+b["uncertain"]<=b["limit_value"] for b in result["state"]["budgets"])
