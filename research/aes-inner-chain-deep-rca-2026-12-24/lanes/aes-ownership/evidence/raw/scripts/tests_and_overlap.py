#!/usr/bin/env python3
"""Test-function counts and cross-repo function-name overlap scan (read-only)."""
import ast
import json
import os
import sys


def parse_dir(root):
    out = {}
    if not os.path.isdir(root):
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            if not fn.endswith(".py"):
                continue
            p = os.path.join(dirpath, fn)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
                tree = ast.parse(text)
            except Exception:
                continue
            tests = []
            funcs = []
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    funcs.append(node.name)
                    if node.name.startswith("test_"):
                        tests.append(node.name)
            rel = os.path.relpath(p, root).replace("\\", "/")
            out[rel] = {
                "tests": tests,
                "funcs": funcs,
                "loc": sum(
                    1 for l in text.splitlines()
                    if l.strip() and not l.strip().startswith("#")
                ),
                "lines": len(text.splitlines()),
            }
    return out


def main():
    base = sys.argv[1]  # lane evidence/raw
    snap = os.path.join(base, "s0"), os.path.join(base, "s1")
    res = {"snapshots": {}, "children": {}}
    for label, root in zip(("s0", "s1"), snap):
        for area in ("v1/tests", "tests"):
            d = parse_dir(os.path.join(root, area))
            res["snapshots"].setdefault(label, {})[area] = {
                "files": len(d),
                "test_functions": sum(len(v["tests"]) for v in d.values()),
                "test_files_with_tests": sum(1 for v in d.values() if v["tests"]),
                "loc": sum(v["loc"] for v in d.values()),
                "lines": sum(v["lines"] for v in d.values()),
                "per_file": {k: len(v["tests"]) for k, v in d.items() if v["tests"]},
            }
    # children
    ck = os.path.join(base, "children", "ckrs-0.7.0")
    pa = os.path.join(base, "children", "pa-ases-0.5.0-0.4.0")
    res["children"]["ckrs-0.7.0"] = {}
    for area in ("plugin-dist/ckrs/tests", "tests"):
        d = parse_dir(os.path.join(ck, area))
        res["children"]["ckrs-0.7.0"][area] = {
            "files": len(d),
            "test_functions": sum(len(v["tests"]) for v in d.values()),
            "loc": sum(v["loc"] for v in d.values()),
            "per_file": {k: len(v["tests"]) for k, v in d.items() if v["tests"]},
        }
    res["children"]["pa-ases-0.5.0-0.4.0"] = {}
    for area in ("tests",):
        d = parse_dir(os.path.join(pa, area))
        res["children"]["pa-ases-0.5.0-0.4.0"][area] = {
            "files": len(d),
            "test_functions": sum(len(v["tests"]) for v in d.values()),
            "loc": sum(v["loc"] for v in d.values()),
            "per_file": {k: len(v["tests"]) for k, v in d.items() if v["tests"]},
        }
    # module function name overlap: AES S1 non-facade modules vs child runtime modules
    def module_funcs(root):
        out = {}
        for dirpath, _, filenames in os.walk(root):
            for fn in sorted(filenames):
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    tree = ast.parse(open(p, encoding="utf-8", errors="replace").read())
                except Exception:
                    continue
                names = {
                    n.name for n in ast.walk(tree)
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not n.name.startswith("_")
                }
                if names:
                    out[os.path.relpath(p, root).replace("\\", "/")] = names
        return out

    aes_mods = module_funcs(os.path.join(base, "s1", "src", "aes"))
    child_mods = {}
    for name, root in (
        ("ckrs", os.path.join(ck, "plugin-dist/ckrs/scripts/ckrs_runtime")),
        ("pa", os.path.join(pa, "src/pa_ases")),
    ):
        for rel, names in module_funcs(root).items():
            child_mods[f"{name}:{rel}"] = names
    overlap = {}
    for amod, anames in aes_mods.items():
        hits = {}
        for cmod, cnames in child_mods.items():
            common = sorted(anames & cnames)
            if len(common) >= 2:
                hits[cmod] = common
        if hits:
            overlap[amod] = {
                "aes_public_funcs": len(anames),
                "hits": {k: v for k, v in sorted(hits.items(), key=lambda kv: -len(kv[1]))},
            }
    res["function_name_overlap_aes_s1_vs_child_runtime"] = overlap
    json.dump(res, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
