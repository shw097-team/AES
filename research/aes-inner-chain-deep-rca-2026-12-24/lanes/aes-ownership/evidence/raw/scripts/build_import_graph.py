#!/usr/bin/env python3
"""Derive AES-internal import graph and marker table from module_metrics JSON."""
import json
import sys

path = sys.argv[1]
d = json.load(open(path, encoding="utf-8"))
out = {}
for snap in ("s0", "s1"):
    files = {f["rel_path"][:-3]: f for f in d[snap]["files"] if f["rel_path"].endswith(".py")}
    graph = {}
    markers = {}
    for name, f in sorted(files.items()):
        targets = set()
        for item in f["imports_categorized"]["relative"] + f["imports_categorized"]["aes_internal"]:
            mod = item.lstrip(".")
            base = mod.split(".")[0]
            if base in files and base != name:
                targets.add(base)
            # from . import (a, b) is captured as "." entries only; skip
        graph[name] = sorted(targets)
        if f["dynamic_import_markers"]:
            markers[name] = f["dynamic_import_markers"]
    out[snap] = {
        "graph_edges": {k: v for k, v in graph.items() if v},
        "module_markers": markers,
        "child_import_statements_total": sum(f["child_import_statements"] for f in files.values()),
        "files_with_child_import": [n for n, f in files.items() if f["child_import_statements"] > 0],
    }
print(json.dumps(out, ensure_ascii=False, indent=2))
