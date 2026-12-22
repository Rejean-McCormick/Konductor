"""Deterministic source manifest plus environment SBOM; does not sign or promote."""
import argparse,hashlib,json
from importlib.metadata import distributions
from pathlib import Path
def write(root,out):
    root=Path(root).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    entries=[]
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.is_symlink() or out in p.parents or any(x in {".git",".venv","__pycache__",".pytest_cache",".konductor"} for x in p.relative_to(root).parts):continue
        entries.append({"path":p.relative_to(root).as_posix(),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"bytes":p.stat().st_size})
    raw=json.dumps({"version":1,"files":entries},sort_keys=True,separators=(",",":")).encode()
    (out/"source-manifest.json").write_bytes(raw)
    components=[{"type":"library","name":d.metadata["Name"],"version":d.version} for d in distributions() if d.metadata["Name"]]
    (out/"environment-sbom.cdx.json").write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.5","version":1,"components":sorted(components,key=lambda c:(c["name"].lower(),c["version"]))},indent=2,sort_keys=True))
    return hashlib.sha256(raw).hexdigest()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");p.add_argument("--output",required=True);a=p.parse_args();print(write(a.root,a.output))
