#!/usr/bin/env python3
"""Static metrics for AES src/aes modules at S0 (328e0e7) and S1 (a02ddca).

Reads the snapshots extracted from git archive (read-only); writes JSON to stdout
or to a file given as argv[2]. Does not touch product repos.
"""
import ast
import hashlib
import json
import os
import sys

STDLIB = set(sys.stdlib_module_names)
CHILD_ROOTS = {"pa_ases", "ckrs", "ckrs_runtime"}


def classify_import(mod: str):
    root = (mod or "").split(".")[0]
    if not root:
        return "relative"
    if root in STDLIB:
        return "stdlib"
    if root == "aes":
        return "aes_internal"
    if root in CHILD_ROOTS or root.startswith("ckrs"):
        return "child_runtime"
    return "other"


def analyze_file(path: str):
    raw = open(path, "rb").read()
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    total = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    comment = sum(1 for l in lines if l.strip().startswith("#"))
    loc = total - blank - comment
    crlf = raw.count(b"\r\n")
    out = {
        "path": path.replace("\\", "/"),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "total_lines": total,
        "blank_lines": blank,
        "comment_lines": comment,
        "loc": loc,
        "crlf_lines": crlf,
        "parse_ok": False,
        "functions_total": 0,
        "functions_module_level": 0,
        "functions_nested": 0,
        "classes": 0,
        "function_names": [],
        "module_function_names": [],
        "class_names": [],
        "imports": [],
        "imports_categorized": {
            "stdlib": [],
            "aes_internal": [],
            "child_runtime": [],
            "other": [],
            "relative": [],
        },
        "child_import_statements": 0,
        "aes_import_statements": 0,
        "dynamic_import_markers": {},
    }
    for marker in (
        "importlib",
        "__import__",
        "child_runtime",
        "load_child",
        "AES_CKRS_ROOT",
        "AES_PA_ASES_ROOT",
        "pa_ases",
        "ckrs_runtime",
    ):
        c = text.count(marker)
        if c:
            out["dynamic_import_markers"][marker] = c
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:  # pragma: no cover
        out["syntax_error"] = str(exc)
        return out
    out["parse_ok"] = True
    all_funcs = []
    module_funcs = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            all_funcs.append(node)
        elif isinstance(node, ast.ClassDef):
            out["classes"] += 1
            out["class_names"].append(node.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                out["imports"].append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level:
                mod = "." * node.level + mod
            out["imports"].append(mod)
            for alias in node.names:
                out["imports"].append(f"{mod}.{alias.name}" if mod else alias.name)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module_funcs.append(node.name)
    out["functions_total"] = len(all_funcs)
    out["functions_module_level"] = len(module_funcs)
    out["functions_nested"] = len(all_funcs) - len(module_funcs)
    out["function_names"] = [f.name for f in all_funcs]
    out["module_function_names"] = module_funcs
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                cat = classify_import(alias.name)
                out["imports_categorized"][cat].append(alias.name)
                if cat == "child_runtime":
                    out["child_import_statements"] += 1
                if cat == "aes_internal":
                    out["aes_import_statements"] += 1
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level and not mod:
                # bare relative "from . import x, y": record each imported module name
                for alias in node.names:
                    out["imports_categorized"]["aes_internal"].append(alias.name)
                    out["aes_import_statements"] += 1
                continue
            cat = "aes_internal" if node.level else classify_import(mod)
            out["imports_categorized"][cat].append(("." * node.level + mod) if node.level else (mod or "."))
            if cat == "child_runtime":
                out["child_import_statements"] += 1
            if cat == "aes_internal":
                out["aes_import_statements"] += 1
    for k in out["imports_categorized"]:
        out["imports_categorized"][k] = sorted(set(out["imports_categorized"][k]))
    out["imports"] = sorted(set(out["imports"]))
    return out


def analyze_tree(root: str, prefix: str):
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.endswith(".py"):
                continue
            full = os.path.join(dirpath, fn)
            rec = analyze_file(full)
            rel = os.path.relpath(full, root).replace("\\", "/")
            rec["rel_path"] = rel
            files.append(rec)
    return files


def summarize(files):
    agg = {
        "files": len(files),
        "total_lines": sum(f["total_lines"] for f in files),
        "loc": sum(f["loc"] for f in files),
        "functions_total": sum(f["functions_total"] for f in files),
        "functions_module_level": sum(f["functions_module_level"] for f in files),
        "classes": sum(f["classes"] for f in files),
        "child_import_statements": sum(f["child_import_statements"] for f in files),
        "files_with_child_import": sum(1 for f in files if f["child_import_statements"] > 0),
        "files_with_child_runtime_marker": sum(
            1 for f in files if "child_runtime" in f["dynamic_import_markers"]
        ),
    }
    return agg


def main():
    base = sys.argv[1]
    out = {}
    for snap in ("s0", "s1"):
        root = os.path.join(base, snap, "src", "aes")
        files = analyze_tree(root, snap)
        # The *root* path recorded above is absolute; rewrite to snapshot-relative.
        for f in files:
            f["path"] = f"{snap}/src/aes/{f['rel_path']}".replace("\\", "/")
        out[snap] = {"summary": summarize(files), "files": files}
    # v1 tests and tests trees for later counts
    for snap in ("s0", "s1"):
        for area in ("v1/tests", "tests"):
            root = os.path.join(base, snap, area)
            files = analyze_tree(root, snap)
            for f in files:
                f["path"] = f"{snap}/{area}/{f['rel_path']}".replace("\\", "/")
            out[snap][area] = {"summary": summarize(files), "files": files}
    text = json.dumps(out, indent=2)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"wrote {sys.argv[2]} ({len(text)} bytes)")
    else:
        print(text)


if __name__ == "__main__":
    main()
