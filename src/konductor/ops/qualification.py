"""Deferred, explicitly invoked local qualification campaign.

A successful test is evidence of that check, never automatic certification of
a normative scenario or release promotion. Missing and external gates stay open.
"""
from __future__ import annotations
import json
import os
import sys
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from konductor.contracts.canonical import blob_digest
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.ids import utc_now

EXTERNAL={"Q26","Q30","Q31","Q32","Q33","Q36","Q37","Q39","Q40"}
EXCLUDES="not live and not postgres and not load and not sandbox_real"

def source_identity(root):
    # Do not include mutable environments, results, or checkout secrets.
    import hashlib
    h=hashlib.sha256()
    paths=[]
    for container in ("src","tests","migrations","contracts","workflows","configs","deployment"):
        paths.extend(x for x in (root/container).rglob("*") if x.is_file() and "__pycache__" not in x.parts and x.suffix not in {".pyc",".pyo"})
    for name in ("pyproject.toml","docs/implementation/tracking/QUALIFICATION_MAP.json"):
        if (root/name).is_file():paths.append(root/name)
    for path in sorted(paths):
        require(path.resolve().is_relative_to(root) and not path.is_symlink(),ErrorCode.UNAUTHORIZED,"source path escapes checkout")
        h.update(path.relative_to(root).as_posix().encode()+b"\0"+bytes.fromhex(blob_digest(path.read_bytes())))
    return h.hexdigest()

def plan(root):
    root=Path(root).resolve()
    spec=json.loads((root/"docs/implementation/tracking/QUALIFICATION_MAP.json").read_text())
    rows=[]
    for item in spec["scenarios"]:
        q=item["id"]
        tests=sorted(str(p.relative_to(root)) for p in root.glob(item["test_target"]))
        rows.append({"id":q,"tests":tests,"status":"NOT_RUN","external_gate":q in EXTERNAL,
                     "supporting_tasks":item["supporting_tasks"]})
    return {"profile":"local-sim","source_digest":source_identity(root),"qualification":False,"scenarios":rows}

def run(root,destination,*,selected=None,timeout=900):
    root=Path(root).resolve();destination=Path(destination).resolve()
    require((root/"pyproject.toml").is_file() and (root/"tests").is_dir(),ErrorCode.INVALID_CONTRACT,"checkout required")
    require(not destination.exists() and 1<=timeout<=7200,ErrorCode.CONFLICT,"new report destination and bounded timeout required")
    report=plan(root)
    chosen=set(selected or [x["id"] for x in report["scenarios"]])
    require(chosen<={x["id"] for x in report["scenarios"]},ErrorCode.INVALID_CONTRACT,"unknown scenario")
    destination.mkdir(parents=True)
    report["started_at"]=utc_now()
    env={key:value for key,value in os.environ.items() if key in {"PATH","SYSTEMROOT","LANG","LC_ALL","TMPDIR","TEMP","TMP","HOME"}}
    env.update(KONDUCTOR_PROFILE="local-sim",PYTHONPATH=str(root/"src"),PYTHONDONTWRITEBYTECODE="1",PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    for row in report["scenarios"]:
        if row["id"] not in chosen:continue
        if not row["tests"]:
            row["status"]="BLOCKED_EXTERNAL" if row["external_gate"] else "MISSING_TEST"
            continue
        junit=destination/(row["id"]+".xml")
        argv=[sys.executable,"-m","pytest","-q","-m",EXCLUDES,"-o","cache_dir="+str(destination/"cache"),"--junitxml="+str(junit),*row["tests"]]
        before=time.monotonic()
        try:
            proc=subprocess.run(argv,cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout,check=False)
            row["exit_code"]=proc.returncode
            counts={"passed":0,"failed":0,"skipped":0}
            if junit.is_file():
                for case in ET.parse(junit).iter("testcase"):
                    outcome="failed" if case.find("failure") is not None or case.find("error") is not None else "skipped" if case.find("skipped") is not None else "passed"
                    counts[outcome]+=1
                row["report_sha256"]=blob_digest(junit.read_bytes())
            row["counts"]=counts
            row["status"]="CHECKS_PASSED_REVIEW_REQUIRED" if proc.returncode==0 and counts["passed"] and not counts["failed"] and not counts["skipped"] else "CHECKS_FAILED_OR_INCOMPLETE"
        except subprocess.TimeoutExpired:
            row["status"]="TIMEOUT"
        except (OSError,ET.ParseError):
            row["status"]="RUNNER_FAILURE"
        row["elapsed_ms"]=int((time.monotonic()-before)*1000)
        # Persist each completed case; an interrupted campaign remains visibly incomplete.
        (destination/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    report["ended_at"]=utc_now()
    report["source_unchanged"]=report["source_digest"]==source_identity(root)
    report["qualification"]=False
    (destination/"report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
