"""Architectural import rules for pure contracts and domain code."""
import ast
from pathlib import Path

def test_pure_layers_do_not_import_adapters():
    root=Path(__file__).resolve().parents[2]/"src"/"konductor"
    for layer in ("contracts","domain"):
        for source in (root/layer).glob("*.py"):
            tree=ast.parse(source.read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    imports=[x.name for x in node.names]
                elif isinstance(node,ast.ImportFrom):
                    imports=[node.module or ""]
                else:continue
                assert not any(x.startswith("konductor.adapters") for x in imports),source
