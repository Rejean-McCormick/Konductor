from __future__ import annotations
import argparse,json,os,secrets,sys
from pathlib import Path
from konductor import __version__
from konductor.bootstrap import build_runtime
from konductor.ops.config import Config
from konductor.adapters.auth.local import local_principal
from konductor.contracts.ids import ref
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.protocol.commands import mission_command,run_command
from konductor.protocol.demo import seed
def parser():
    p=argparse.ArgumentParser(prog="konductor",description="Konductor local-sim — initial code, not production-qualified")
    p.add_argument("--home",default=None);p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="group",required=True)
    d=sub.add_parser("demo");d.add_argument("--export",action="store_true");d.add_argument("--parallel",action="store_true");d.add_argument("--approve-fake",action="store_true")
    s=sub.add_parser("serve");s.add_argument("--port",type=int,default=8765);s.add_argument("--token-env",default="KONDUCTOR_LOCAL_TOKEN")
    sub.add_parser("doctor")
    qualify=sub.add_parser("qualify");qualify.add_argument("--repo",default=".");qualify.add_argument("--output");qualify.add_argument("--scenario",action="append");qualify.add_argument("--timeout",type=int,default=900)
    integrations=sub.add_parser("integrations");integrations.add_argument("directory")
    ops=sub.add_parser("ops");osub=ops.add_subparsers(dest="action",required=True)
    backup=osub.add_parser("backup");backup.add_argument("destination");backup.add_argument("--writers-stopped",action="store_true")
    verify=osub.add_parser("verify-backup");verify.add_argument("source")
    restore=osub.add_parser("restore-quarantined");restore.add_argument("source");restore.add_argument("destination")
    bench=osub.add_parser("benchmark");bench.add_argument("--repetitions",type=int,default=5)
    review=osub.add_parser("review-restore");review.add_argument("destination")
    activate=osub.add_parser("activate-restore");activate.add_argument("destination");activate.add_argument("review_digest");activate.add_argument("--writers-stopped",action="store_true")
    ret=osub.add_parser("purge-local");ret.add_argument("job_id");ret.add_argument("manifest_digest");ret.add_argument("--writers-stopped",action="store_true")
    worker=osub.add_parser("worker");worker.add_argument("--max-ticks",type=int,default=1000)

    w=sub.add_parser("workflow");ws=w.add_subparsers(dest="action",required=True);ws.add_parser("list");val=ws.add_parser("validate");val.add_argument("id");val.add_argument("--version",default="2.0");load=ws.add_parser("load");load.add_argument("file")
    r=sub.add_parser("run");rs=r.add_subparsers(dest="action",required=True)
    rs.add_parser("list")
    submit=rs.add_parser("submit");submit.add_argument("files",nargs="+");submit.add_argument("--goal",default="Auditer les documents sélectionnés");submit.add_argument("--workflow",default="audit-docs-readonly");submit.add_argument("--locale",default="fr-CA")
    for name in ["inspect","execute","tick","events","checkpoints","replay","pause","resume","cancel","fork","effects","interrupts","children","plans","extend-plan","repair","compensate"]:
        x=rs.add_parser(name);x.add_argument("run_id")
        if name=="events":x.add_argument("--after",type=int,default=0);x.add_argument("--limit",type=int,default=200)
        if name=="extend-plan":x.add_argument("file");x.add_argument("--expected-sequence",required=True,type=int)
        if name=="repair":x.add_argument("--reason",required=True);x.add_argument("--expected-sequence",required=True,type=int)
        if name=="compensate":x.add_argument("operation_id");x.add_argument("--expected-sequence",required=True,type=int)
        if name=="replay":x.add_argument("--through",type=int)
        if name=="resume":
            x.add_argument("--interrupt",required=True);x.add_argument("--response-file")
        if name=="fork":x.add_argument("--checkpoint",required=True)
        if name in {"pause","cancel"}:x.add_argument("--reason",default="Requested by local operator")
    a=sub.add_parser("approval");aps=a.add_subparsers(dest="action",required=True);l=aps.add_parser("list");l.add_argument("run_id")
    decide=aps.add_parser("decide");decide.add_argument("run_id");decide.add_argument("approval_id");decide.add_argument("digest");decide.add_argument("operation_id");decide.add_argument("decision",choices=["APPROVE","REJECT"])
    e=sub.add_parser("effect");es=e.add_subparsers(dest="action",required=True);rec=es.add_parser("reconcile");rec.add_argument("run_id");rec.add_argument("operation_id")
    art=sub.add_parser("artifact");ats=art.add_subparsers(dest="action",required=True);ats.add_parser("list")
    get=ats.add_parser("get");get.add_argument("artifact_id");get.add_argument("version");get.add_argument("--output")
    put=ats.add_parser("put");put.add_argument("file")
    return p
def execute(runtime,p,a):
    k=runtime.kernel;g=a.group
    if g=="doctor":
        from konductor.ops.health import readiness
        return {"version":__version__,"profile":runtime.config.profile,"store":type(runtime.store).__name__,"workflows":runtime.registry.list(),"qualification":"NOT_RUN","readiness":readiness(runtime)}
    if g=="ops":
        from konductor.ops.backup import backup_local,verify_backup,restore_quarantined
        if a.action=="backup":
            from konductor.contracts.errors import require
            require(a.writers_stopped,ErrorCode.UNAUTHORIZED,"stop writers before backup")
            return backup_local(runtime,a.destination)
        if a.action=="verify-backup":return verify_backup(a.source)
        if a.action=="restore-quarantined":return restore_quarantined(a.source,a.destination)
        if a.action=="benchmark":
            from konductor.ops.benchmark import benchmark
            return benchmark(a.repetitions)
        if a.action in {"review-restore","activate-restore"}:
            from konductor.ops.backup import review_restore,activate_local_restore
            return review_restore(a.destination) if a.action=="review-restore" else activate_local_restore(a.destination,a.review_digest,writers_stopped=a.writers_stopped)
        if a.action=="purge-local":return runtime.retention.purge_offline(p,a.job_id,a.manifest_digest,writers_stopped=a.writers_stopped)
        from konductor.kernel.worker import Worker
        return {"ticks":Worker(runtime,p,max_ticks=a.max_ticks).run()}
    if g=="demo":
        ack=seed(runtime,p,a.export,a.parallel);result=k.run_until_blocked(p,ack["run_id"])
        if a.approve_fake:
            for ap in k.approvals(p,ack["run_id"]):
                if ap["status"]=="PENDING":
                    op={"approval_ref":ref("approval",ap["approval_id"]),"operation_id":ap["operation_id"],"digest":ap["digest"],"decision":"APPROVE","reason":"Explicit CLI simulation approval"}
                    k.command(p,run_command(k,p,ack["run_id"],"RESOLVE_APPROVAL",op))
            result=k.run_until_blocked(p,ack["run_id"])
        return result
    if g=="workflow":
        if a.action=="list":return runtime.registry.list()
        if a.action=="load":
            from konductor.workflow.loader import load_bundle
            p.check("CONTROL");return runtime.registry.register(load_bundle(a.file))
        from konductor.workflow.registry import compile_workflow
        return compile_workflow(runtime.registry.get(a.id,a.version))
    if g=="artifact":
        if a.action=="list":return runtime.artifacts.list(p)
        if a.action=="put":
            f=Path(a.file);return runtime.artifacts.put(p,f.read_bytes(),metadata={"name":f.name})
        raw=runtime.artifacts.get(p,ref("artifact",a.artifact_id,a.version))
        if a.output:
            with Path(a.output).open("xb") as f:f.write(raw)
            return {"written":a.output,"bytes":len(raw)}
        sys.stdout.buffer.write(raw+b"\n");return None
    if g=="approval":
        if a.action=="list":return k.approvals(p,a.run_id)
        payload={"approval_ref":ref("approval",a.approval_id),"operation_id":a.operation_id,"digest":a.digest,"decision":a.decision,"reason":"Local operator decision"}
        return k.command(p,run_command(k,p,a.run_id,"RESOLVE_APPROVAL",payload))
    if g=="effect":
        return k.command(p,run_command(k,p,a.run_id,"RECONCILE_EFFECT",{"operation_id":a.operation_id,"reason":"Operator reconciliation"}))
    if g=="run":
        if a.action=="list":return k.list_runs(p)
        if a.action=="submit":
            refs=[]
            for n in a.files:
                f=Path(n);refs.append(runtime.artifacts.put(p,f.read_bytes(),metadata={"name":f.name}))
            return k.submit(p,mission_command(runtime,refs,a.goal,workflow=a.workflow,locale=a.locale))
        rid=a.run_id
        if a.action=="inspect":return k.inspect(p,rid)
        if a.action=="execute":return k.run_until_blocked(p,rid)
        if a.action=="tick":return k.tick(p,rid)
        if a.action=="events":return k.events(p,rid,a.after,a.limit)
        if a.action=="checkpoints":return k.checkpoints(p,rid)
        if a.action=="replay":return k.replay(p,rid,a.through)
        if a.action=="effects":return k.effects(p,rid)
        if a.action=="interrupts":return k.interrupts(p,rid)
        if a.action=="children":return k.children(p,rid)
        if a.action=="plans":return k.plans(p,rid)
        if a.action=="extend-plan":
            from konductor.workflow.loader import parse_node
            from konductor.contracts.canonical import loads
            body=loads(Path(a.file).read_bytes())
            return k.extend_plan(p,rid,[parse_node(n) for n in body["nodes"]],a.expected_sequence,replacements=body.get("replacements"))
        if a.action=="repair":
            from konductor.kernel.repair_service import create
            return create(k,p,rid,a.expected_sequence,a.reason)
        if a.action=="compensate":
            from konductor.hands.compensation import create
            return create(k,p,rid,a.operation_id,a.expected_sequence)
        if a.action=="pause":kind,payload="REQUEST_PAUSE",{"reason":a.reason}
        elif a.action=="resume":
            response=runtime.artifacts.put(p,Path(a.response_file).read_bytes(),media_type="application/json") if a.response_file else ref("response","resume")
            kind,payload="RESUME_RUN",{"interrupt_ref":ref("interrupt",a.interrupt),"response_ref":response}
        elif a.action=="cancel":kind,payload="CANCEL_RUN",{"reason":a.reason}
        elif a.action=="fork":kind,payload="FORK_SIMULATION",{"checkpoint_ref":ref("checkpoint",a.checkpoint),"simulation_profile_ref":ref("profile","local-sim")}
        else:raise KonductorError(ErrorCode.INVALID_CONTRACT,"unknown command")
        return k.command(p,run_command(k,p,rid,kind,payload))
def main(argv=None):
    a=parser().parse_args(argv)
    try:
        if a.group=="qualify":
            from konductor.ops.qualification import plan,run
            report=run(a.repo,a.output,selected=a.scenario,timeout=a.timeout) if a.output else plan(a.repo)
            print(json.dumps(report,ensure_ascii=False,indent=2));return 0
        if a.group=="integrations":
            from konductor.adapters.integrations.catalog import inspect_profiles
            print(json.dumps(inspect_profiles(a.directory),indent=2));return 0
        runtime=build_runtime(Config.load(a.home))
        if a.group=="serve":
            try:import uvicorn
            except ImportError:raise KonductorError(ErrorCode.INVALID_CONTRACT,"install HTTP extra")
            from konductor.protocol.api import create_app
            shared=runtime.config.profile in {"team-preview","cell-preview"}
            token=None if shared else os.environ.get(a.token_env) or secrets.token_urlsafe(32)
            if not shared:print(f"Console locale : http://127.0.0.1:{a.port}\nJeton local (à saisir dans la console) : {token}",file=sys.stderr)
            uvicorn.run(create_app(runtime,token),host="127.0.0.1",port=a.port,access_log=False)
        else:
            from konductor.protocol.auth import local_for_runtime
            p=local_for_runtime(runtime)
            result=execute(runtime,p,a)
            if result is not None:print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except KonductorError as e:
        print(json.dumps(e.envelope(),ensure_ascii=False),file=sys.stderr);return 1
    except (OSError,ValueError) as e:
        print(json.dumps({"code":"LOCAL_FAILURE","message":"Local operation failed; inspect the authorized local environment."},ensure_ascii=False),file=sys.stderr);return 1
