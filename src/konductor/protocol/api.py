from __future__ import annotations
import hmac,json,asyncio
from importlib.resources import files
from konductor.adapters.auth.local import local_principal
from konductor.contracts.errors import KonductorError,ErrorCode,require
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def create_app(runtime,token=None,verifier=None):
    from fastapi import FastAPI,Request,Depends,HTTPException
    from fastapi.responses import JSONResponse,HTMLResponse,Response,StreamingResponse
    # FastAPI resolves postponed annotation names from module globals.
    globals()["Request"]=Request
    shared=runtime.config.profile in {"team-preview","cell-preview"}
    if shared:
        from konductor.adapters.auth.team import build_verifier
        verifier=verifier or build_verifier(runtime.config)
    else:require(isinstance(token,str) and len(token)>=24,ErrorCode.INVALID_CONTRACT,"local console token length")
    app=FastAPI(title="Konductor",version="0.4.0-dev",docs_url=None,redoc_url=None,openapi_url=None)
    from konductor.protocol.http_guard import RequestBodyLimit,local_origin_allowed
    app.add_middleware(RequestBodyLimit)
    k=runtime.kernel
    async def auth(request:Request):
        value=request.headers.get("authorization","")
        if shared:
            if not value.startswith("Bearer "):raise HTTPException(status_code=401,detail="Authentication required")
            p=verifier.verify(value[7:])
        else:
            if not hmac.compare_digest(value,"Bearer "+token):raise HTTPException(status_code=401,detail="Authentication required")
            from konductor.protocol.auth import local_for_runtime
            p=local_for_runtime(runtime)
        from konductor.adapters.store.scope import tenant_scope
        with tenant_scope(p.tenant_id):yield p
    @app.exception_handler(KonductorError)
    async def on_error(request,exc):
        status={ErrorCode.INVALID_CONTRACT:422,ErrorCode.UNAUTHORIZED:403,ErrorCode.NOT_FOUND:404,ErrorCode.CONFLICT:409,
                ErrorCode.ILLEGAL_TRANSITION:409,ErrorCode.STALE_FENCE:409,ErrorCode.BUDGET_EXHAUSTED:429,
                ErrorCode.RATE_LIMITED:429,ErrorCode.CURSOR_EXPIRED:409,ErrorCode.REPLAY_UNAVAILABLE:409,ErrorCode.APPROVAL_EXPIRED:409,
                ErrorCode.POLICY_UNAVAILABLE:503,ErrorCode.RETRYABLE_DEPENDENCY:503}.get(exc.code,400)
        return JSONResponse(exc.envelope(),status_code=status)
    @app.middleware("http")
    async def limits(request,call_next):
        if host:=request.headers.get("host"):
            if host.split(":")[0] not in set(runtime.config.manifest.get("allowed_hosts",["127.0.0.1","localhost","testserver"])):
                return JSONResponse({"code":"UNAUTHORIZED"},403)
        if request.method not in {"GET","HEAD"}:
            length=request.headers.get("content-length")
            if length is not None:
                if not length.isdigit():return JSONResponse({"code":"INVALID_CONTRACT"},400)
                if int(length)>2_000_000:return JSONResponse({"code":"INVALID_CONTRACT"},413)
            origin=request.headers.get("origin")
            if origin and (origin not in runtime.config.manifest.get("allowed_origins",[]) if shared else not local_origin_allowed(origin)):return JSONResponse({"code":"UNAUTHORIZED"},403)
        res=await call_next(request);runtime.telemetry.record("HTTP_REQUEST",str(res.status_code),runtime.config.profile);res.headers["Cache-Control"]="no-store";res.headers["X-Content-Type-Options"]="nosniff";res.headers["Referrer-Policy"]="no-referrer";res.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        return res
    @app.get("/",response_class=HTMLResponse)
    def console():return files("konductor.web").joinpath("index.html").read_text()
    @app.get("/app.js")
    def js():return Response(files("konductor.web").joinpath("app.js").read_text(),media_type="application/javascript")
    @app.get("/style.css")
    def css():return Response(files("konductor.web").joinpath("style.css").read_text(),media_type="text/css")
    @app.get("/health")
    def health():return {"status":"alive","profile":runtime.config.profile}
    @app.get("/ready")
    def ready():
        from konductor.ops.health import readiness
        report=readiness(runtime);return JSONResponse(report,status_code=200 if report["ready"] else 503)
    @app.get("/v2/openapi.json")
    def openapi(p=Depends(auth)):return app.openapi()
    @app.post("/v2/artifacts",status_code=201)
    def artifact(body:dict,p=Depends(auth)):
        require(set(body)<={"content","media_type","name","data_class"} and isinstance(body.get("content"),str),ErrorCode.INVALID_CONTRACT,"artifact body")
        classification=body.get("data_class","local")
        require(classification=="local" or classification=="export-approved" and p.has("MODEL_EGRESS"),ErrorCode.UNAUTHORIZED,"explicit egress classification required")
        return runtime.artifacts.put(p,body["content"].encode(),media_type=body.get("media_type","text/plain"),metadata={"name":str(body.get("name","document"))[:128],"data_class":classification})
    @app.get("/v2/artifacts")
    def list_artifacts(p=Depends(auth)):return runtime.artifacts.list(p)
    @app.get("/v2/artifacts/{artifact_id}/versions/{version}")
    def get_artifact(artifact_id:str,version:str,p=Depends(auth)):
        # Serve data as attachment rather than active HTML.
        raw=runtime.artifacts.get(p,ref("artifact",artifact_id,version))
        return Response(raw,media_type="application/octet-stream",headers={"Content-Disposition":'attachment; filename="artifact.bin"'})
    @app.post("/v2/runs",status_code=202)
    def submit(body:dict,p=Depends(auth)):return k.submit(p,body)
    @app.get("/v2/runs")
    def list_runs(p=Depends(auth)):return k.list_runs(p)
    @app.get("/v2/runs/{run_id}")
    def inspect(run_id:str,p=Depends(auth)):return k.inspect(p,run_id)
    @app.post("/v2/runs/{run_id}/commands")
    def command(run_id:str,body:dict,p=Depends(auth)):
        require(body.get("target_ref",{}).get("id")==run_id,ErrorCode.INVALID_CONTRACT,"target route mismatch")
        return k.command(p,body)
    @app.post("/v2/runs/{run_id}/tick")
    def tick(run_id:str,p=Depends(auth)):return k.tick(p,run_id)
    @app.post("/v2/runs/{run_id}/execute")
    def execute(run_id:str,p=Depends(auth)):return k.run_until_blocked(p,run_id)
    @app.get("/v2/runs/{run_id}/events")
    def events(run_id:str,after:int=0,limit:int=200,p=Depends(auth)):return k.events(p,run_id,after,limit)
    @app.get("/v2/runs/{run_id}/events/abi")
    def abi_events(run_id:str,after:int=0,limit:int=200,p=Depends(auth)):
        from konductor.protocol.serializers import event_envelope
        return [event_envelope(run_id,x) for x in k.events(p,run_id,after,limit)]
    @app.get("/v2/runs/{run_id}/events/{event_id}/payload")
    def event_payload(run_id:str,event_id:str,p=Depends(auth)):
        k.inspect(p,run_id)
        from konductor.contracts.canonical import loads
        with runtime.store.read() as tx:
            row=tx.must("SELECT payload FROM journal WHERE tenant=? AND run_id=? AND event_id=?",(p.tenant_id,run_id,event_id))
            return loads(row["payload"])
    @app.get("/v2/schemas/{name}")
    def abi_schema(name:str,p=Depends(auth)):
        from konductor.contracts.abi import schema
        doc=schema();require(name in doc["$defs"],ErrorCode.NOT_FOUND,"schema unavailable")
        return {"$schema":doc["$schema"],"$defs":doc["$defs"],"$ref":"#/$defs/"+name}
    @app.get("/v2/runs/{run_id}/stream")
    async def stream(run_id:str,after:int=0,p=Depends(auth)):
        # Validate cursor before response headers are sent.
        k.events(p,run_id,after,1)
        async def generate():
            from konductor.adapters.store.scope import tenant_scope
            cursor=after
            for _ in range(120):
                with tenant_scope(p.tenant_id):
                    rows=await asyncio.to_thread(k.events,p,run_id,cursor,200)
                    state=await asyncio.to_thread(k.inspect,p,run_id)
                for row in rows:
                    cursor=row["seq"]
                    yield f"id: {cursor}\nevent: {row['event_type']}\ndata: {json.dumps(row,ensure_ascii=False)}\n\n"
                if state["status"] in {"SUCCEEDED","PARTIAL","FAILED","CANCELLED"} and cursor>=state["sequence"]:
                    break
                if len(rows)<200:
                    yield ": heartbeat\n\n"
                    await asyncio.sleep(1)
        return StreamingResponse(generate(),media_type="text/event-stream",headers={"X-Accel-Buffering":"no"})
    @app.get("/v2/runs/{run_id}/checkpoints")
    def checkpoints(run_id:str,p=Depends(auth)):return k.checkpoints(p,run_id)
    @app.get("/v2/runs/{run_id}/replay")
    def replay(run_id:str,through:int|None=None,p=Depends(auth)):return k.replay(p,run_id,through)
    @app.post("/v2/runs/{run_id}/forks",status_code=202)
    def fork(run_id:str,body:dict,p=Depends(auth)):
        require(body.get("target_ref",{}).get("id")==run_id and body.get("type") in {"FORK_SIMULATION","FORK_LIVE"},ErrorCode.INVALID_CONTRACT,"fork command mismatch")
        return k.command(p,body)
    @app.get("/v2/runs/{run_id}/approvals")
    def approvals(run_id:str,p=Depends(auth)):return k.approvals(p,run_id)
    @app.post("/v2/approvals/{approval_id}/decisions")
    def approval(approval_id:str,body:dict,p=Depends(auth)):
        require(body.get("type")=="RESOLVE_APPROVAL" and body.get("payload",{}).get("approval_ref",{}).get("id")==approval_id,ErrorCode.INVALID_CONTRACT,"approval mismatch")
        return k.command(p,body)
    @app.get("/v2/runs/{run_id}/effects")
    def effects(run_id:str,p=Depends(auth)):return k.effects(p,run_id)
    @app.post("/v2/effects/{operation_id}/reconcile")
    def reconcile(operation_id:str,body:dict,p=Depends(auth)):
        require(body.get("type")=="RECONCILE_EFFECT" and body.get("payload",{}).get("operation_id")==operation_id,ErrorCode.INVALID_CONTRACT,"reconcile mismatch")
        return k.command(p,body)
    @app.get("/v2/runs/{run_id}/matrix")
    def matrix(run_id:str,p=Depends(auth)):return runtime.matrix.refresh(p,run_id)
    @app.get("/v2/workflows")
    def workflows(p=Depends(auth)):return runtime.registry.list()
    @app.post("/v2/workflows",status_code=201)
    def register_workflow(body:dict,p=Depends(auth)):
        p.check("CATALOG_ADMIN" if shared else "CONTROL")
        from konductor.workflow.loader import parse_bundle
        return runtime.registry.register(parse_bundle(body))
    @app.get("/v2/runs/{run_id}/interrupts")
    def interrupts(run_id:str,p=Depends(auth)):return k.interrupts(p,run_id)
    @app.get("/v2/runs/{run_id}/children")
    def children(run_id:str,p=Depends(auth)):return k.children(p,run_id)
    @app.get("/v2/runs/{run_id}/plans")
    def plans(run_id:str,p=Depends(auth)):return k.plans(p,run_id)
    @app.post("/v2/runs/{run_id}/plan")
    def plan(run_id:str,body:dict,p=Depends(auth)):
        from konductor.workflow.loader import parse_node
        require({"expected_sequence","nodes"}<=set(body)<={"expected_sequence","nodes","replacements"} and type(body["expected_sequence"]) is int and isinstance(body["nodes"],list) and len(body["nodes"])<=16,ErrorCode.INVALID_CONTRACT,"plan request")
        replacements=body.get("replacements",{})
        require(isinstance(replacements,dict) and all(isinstance(x,str) and isinstance(y,str) for x,y in replacements.items()),ErrorCode.INVALID_CONTRACT,"replacement mapping")
        return k.extend_plan(p,run_id,[parse_node(n) for n in body["nodes"]],body["expected_sequence"],replacements=replacements)
    @app.post("/v2/memory/candidates",status_code=201)
    def memory_candidate(body:dict,p=Depends(auth)):
        require(set(body)<={"claim","evidence_refs","ttl_seconds"} and isinstance(body.get("claim"),str) and len(body["claim"])<=16000 and isinstance(body.get("evidence_refs"),list),ErrorCode.INVALID_CONTRACT,"memory candidate")
        return {"candidate_id":runtime.memory.propose(p,body["claim"],body["evidence_refs"],body.get("ttl_seconds",3600))}
    @app.post("/v2/memory/{candidate_id}/review")
    def memory_review(candidate_id:str,body:dict,p=Depends(auth)):
        require(set(body)=={"accept"} and type(body["accept"]) is bool,ErrorCode.INVALID_CONTRACT,"review body")
        return {"status":runtime.memory.review(p,candidate_id,body["accept"])}
    @app.get("/v2/memory")
    def memory_search(q:str="",limit:int=10,p=Depends(auth)):return runtime.memory.search(p,q,limit)
    @app.post("/v2/memory/{candidate_id}/revoke")
    def memory_revoke(candidate_id:str,p=Depends(auth)):
        runtime.memory.revoke(p,candidate_id);return {"status":"REVOKED"}
    @app.get("/v2/capabilities")
    def capabilities(p=Depends(auth)):return {"tools":runtime.hands.registry.list(),"providers":[x.provider_id for x in runtime.kernel.executor.gateway.profiles.all()],"external_effects":any(not x["simulated"] for x in runtime.hands.registry.list())}
    @app.post("/v2/demo",status_code=202)
    def demo(body:dict,p=Depends(auth)):
        from konductor.protocol.demo import seed
        require(set(body)<={"export","parallel"} and all(type(v) is bool for v in body.values()),ErrorCode.INVALID_CONTRACT,"demo flags")
        return seed(runtime,p,export=body.get("export",False),parallel=body.get("parallel",False))
    @app.post("/v2/runs/{run_id}/repair",status_code=202)
    def repair(run_id:str,body:dict,p=Depends(auth)):
        from konductor.kernel.repair_service import create
        require(set(body)=={"expected_sequence","reason"},ErrorCode.INVALID_CONTRACT,"repair request")
        return create(k,p,run_id,body["expected_sequence"],body["reason"])
    @app.post("/v2/runs/{run_id}/compensation",status_code=202)
    def compensate(run_id:str,body:dict,p=Depends(auth)):
        from konductor.hands.compensation import create
        require(set(body)=={"expected_sequence","operation_id"},ErrorCode.INVALID_CONTRACT,"compensation request")
        return create(k,p,run_id,body["operation_id"],body["expected_sequence"])
    @app.get("/v2/runs/{run_id}/proposals")
    def proposals(run_id:str,p=Depends(auth)):
        from konductor.contracts.canonical import loads
        k.inspect(p,run_id)
        with runtime.store.read() as tx:
            return [{**r,"record":loads(r["record"]),"decision":loads(r["decision"])} for r in tx.all("SELECT * FROM proposal_ledger WHERE tenant=? AND run_id=?",(p.tenant_id,run_id))]
    @app.get("/v2/records/{kind}/{id}/{version}")
    def record(kind:str,id:str,version:str,p=Depends(auth)):
        from konductor.contracts.records import resolve
        p.check("READ")
        with runtime.store.read() as tx:
            return resolve(tx,p,ref(kind,id,version))
    @app.post("/v2/experience",status_code=201)
    def propose_experience(body:dict,p=Depends(auth)):
        require({"title","steps","evidence_refs"}<=set(body)<={"title","steps","evidence_refs","ttl","previous"},ErrorCode.INVALID_CONTRACT,"experience request")
        return runtime.experience.propose(p,**body)
    @app.post("/v2/experience/{id}/{version}/review")
    def review_experience(id:str,version:str,body:dict,p=Depends(auth)):
        require(set(body)=={"expected_digest","accept"},ErrorCode.INVALID_CONTRACT,"review request")
        return runtime.experience.review(p,id,version,**body)
    @app.get("/v2/experience")
    def search_experience(q:str,limit:int=10,p=Depends(auth)):
        return runtime.experience.search(p,q,limit)
    @app.post("/v2/experience/{id}/{version}/revoke")
    def revoke_experience(id:str,version:str,p=Depends(auth)):
        return runtime.experience.revoke(p,id,version)
    @app.post("/v2/artifacts/{id}/{version}/revoke")
    def revoke_artifact(id:str,version:str,p=Depends(auth)):
        return runtime.retention.revoke_artifact(p,id,version)
    @app.get("/v2/ops/metrics")
    def metrics(p=Depends(auth)):
        p.check("OPS_ADMIN" if shared else "CONTROL")
        return runtime.telemetry.metrics()
    @app.post("/v2/ops/relay")
    def relay(p=Depends(auth)):
        p.check("OPS_ADMIN" if shared else "CONTROL")
        return {"delivered":runtime.relay.tick(p.tenant_id)}
    return app
