#!/usr/bin/env python3
"""Quantify coexistence of moved v1 modules and pre-existing child modules."""
import ast
import json
import os
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent
PA = RAW / "children" / "pa-ases-0.5.0-0.4.0" / "src" / "pa_ases"
CK = RAW / "children" / "ckrs-0.7.0" / "plugin-dist" / "ckrs" / "scripts" / "ckrs_runtime"


def metrics(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    loc = sum(1 for l in text.splitlines() if l.strip() and not l.strip().startswith("#"))
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {"loc": loc, "lines": len(text.splitlines()), "funcs": [], "n_funcs": 0}
    funcs = [n.name for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_")]
    return {"loc": loc, "lines": len(text.splitlines()), "funcs": sorted(set(funcs)),
            "n_funcs": sum(1 for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))}


out = {"pa_old_modules": {}, "pa_v1_modules": {}, "ckrs_old_modules": {}, "ckrs_v1": {},
       "name_overlap_v1_vs_old_in_child": {}}

for p in sorted(PA.glob("*.py")):
    m = metrics(p)
    if p.stem in ("oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1", "assure_v1", "v1_common"):
        out["pa_v1_modules"][p.name] = m
    elif p.stem in ("oirp", "sbb", "compiler", "rca", "gate", "assure", "deliver", "semantic",
                    "research", "admission", "chain", "cli", "execution", "recovery", "util"):
        out["pa_old_modules"][p.name] = m

for p in sorted(CK.glob("*.py")):
    m = metrics(p)
    if p.stem == "knowledge_v1":
        out["ckrs_v1"][p.name] = m
    elif p.stem in ("aikd", "r5_contracts", "jit", "store", "core", "audit", "builtin", "artifacts", "brief", "cli"):
        out["ckrs_old_modules"][p.name] = m

for v1name, oldname in (("oirp_v1.py", "oirp.py"), ("compiler_v1.py", "compiler.py"),
                        ("sbb_v1.py", "sbb.py"), ("fde_v1.py", "rca.py"),
                        ("fde_v1.py", "gate.py"), ("delivery_v1.py", "deliver.py"),
                        ("assure_v1.py", "assure.py")):
    a = set(out["pa_v1_modules"].get(v1name, {}).get("funcs", []))
    b = set(out["pa_old_modules"].get(oldname, {}).get("funcs", []))
    out["name_overlap_v1_vs_old_in_child"][f"{v1name} vs {oldname}"] = {
        "v1_public_funcs": len(a), "old_public_funcs": len(b),
        "common_public_names": sorted(a & b),
    }
a = set(out["ckrs_v1"].get("knowledge_v1.py", {}).get("funcs", []))
for oldname in ("aikd.py", "r5_contracts.py"):
    b = set(out["ckrs_old_modules"].get(oldname, {}).get("funcs", []))
    out["name_overlap_v1_vs_old_in_child"][f"knowledge_v1.py vs {oldname}"] = {
        "v1_public_funcs": len(a), "old_public_funcs": len(b),
        "common_public_names": sorted(a & b),
    }
print(json.dumps(out, ensure_ascii=False, indent=2))
