#!/usr/bin/env python3
"""Verify the "stdlib only" provenance claim (R22).

PB-G05 / SRC06:T-PIN / SRC06:G-PROVIDER ask for version, licence and dependency
provenance.  The product claims zero third-party runtime dependencies; this
checker derives that from the tree instead of trusting NOTICE:

  * pyproject ``dependencies`` must be empty (dev extras are reported, not counted);
  * every import in ``src/pa_ases`` must be stdlib (``sys.stdlib_module_names``)
    or the project's own package;
  * LICENSE and NOTICE must exist (hashes recorded).

  python provenance_check.py --product . [--out PROVENANCE.json]

Host/provider parity is reported separately and never inferred here.
"""
import argparse
import ast
import hashlib
import json
import sys
import tomllib
from pathlib import Path

LOCAL = {"pa_ases"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def imports_of(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8-sig"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                names.add(node.module.split(".")[0])
    return names


def evaluate(product):
    product = Path(product)
    stdlib = set(sys.stdlib_module_names)
    checks, detail = {}, {}
    pyproject = product / "pyproject.toml"
    deps, extras = [], {}
    if pyproject.is_file():
        doc = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        project = doc.get("project") or {}
        deps = list(project.get("dependencies") or [])
        extras = dict(project.get("optional-dependencies") or {})
    checks["pyproject_present"] = pyproject.is_file()
    checks["runtime_dependencies_empty"] = deps == []

    found = {}
    files = 0
    for path in sorted((product / "src").rglob("*.py")):
        files += 1
        try:
            names = imports_of(path)
        except SyntaxError as exc:
            detail.setdefault("syntax_errors", []).append(f"{path.name}: {exc}")
            continue
        for name in names:
            found.setdefault(name, set()).add(path.name)
    third = sorted(n for n in found if n not in stdlib and n not in LOCAL)
    detail["third_party_imports"] = {n: sorted(found[n]) for n in third}
    detail["stdlib_imports"] = sorted(n for n in found if n in stdlib)
    detail["files_scanned"] = files
    checks["no_syntax_errors"] = "syntax_errors" not in detail
    checks["no_third_party_imports"] = not third

    for name in ("LICENSE", "NOTICE"):
        p = product / name
        checks[f"{name.lower()}_present"] = p.is_file()
        detail[name.lower()] = {"path": str(p), "sha256": sha(p) if p.is_file() else None}
    notice = (product / "NOTICE").read_text(encoding="utf-8") if (product / "NOTICE").is_file() else ""
    checks["notice_states_stdlib_only"] = "standard library only" in notice.lower()

    detail["dependencies"] = deps
    detail["optional_dependencies"] = extras
    detail["host_parity"] = "NOT_ASSESSED (Codex install evidence is separate; Chat/Work unexercised)"
    ok = bool(checks) and all(checks.values())
    return {"schema_version": 1, "kind": "PROVENANCE_CHECK",
            "checks": checks, "detail": detail,
            "verdict": "PASS" if ok else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", required=True)
    ap.add_argument("--out", default="PROVENANCE.json")
    args = ap.parse_args()
    out = evaluate(args.product)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    third = ",".join(out["detail"]["third_party_imports"]) or "none"
    print(out["verdict"], sum(1 for v in out["checks"].values() if v),
          "/", len(out["checks"]), "third_party=" + third)
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
