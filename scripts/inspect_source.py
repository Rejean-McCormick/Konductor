"""Static source inventory and intended gate coverage (no imports of the runtime)."""
import argparse,ast,json
from pathlib import Path

def inspect(root):
    root=Path(root)
    files=sorted(root.glob("src/**/*.py"))
    tests=sorted(root.glob("tests/**/*.py"))
    invalid=[]
    count=0
    for path in files+tests:
        try:
            tree=ast.parse(path.read_text(encoding="utf-8"),filename=str(path))
            if path in tests:count+=sum(isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name.startswith("test_") for x in ast.walk(tree))
        except (SyntaxError,UnicodeError) as exc:invalid.append({"path":path.relative_to(root).as_posix(),"line":getattr(exc,"lineno",None)})
    scenarios={f"Q{i:02}":len(list(root.glob(f"tests/qualification/test_q{i:02}_*.py"))) for i in range(1,41)}
    return {"python_source_files":len(files),"python_test_files":len(tests),"test_functions":count,
            "syntax_errors":invalid,"scenario_files":scenarios,"functional_tests_run":False,"qualification":"NOT_RUN"}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",default=".");a=p.parse_args()
    result=inspect(a.root);print(json.dumps(result,indent=2));raise SystemExit(bool(result["syntax_errors"]))
