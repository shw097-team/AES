#!/usr/bin/env python3
"""Render compact S0/S1 module metric table from module_metrics_s0_s1.json."""
import json
import sys

path = sys.argv[1]
d = json.load(open(path, encoding="utf-8"))
for snap in ("s0", "s1"):
    print("=====", snap, "summary:", json.dumps(d[snap]["summary"], sort_keys=True))
    print(
        f"{'module':32} {'loc':>5} {'lines':>5} {'fn_tot':>6} {'fn_top':>6} "
        f"{'cls':>3} {'child_imp':>9} {'aes_imp':>7}"
    )
    for f in d[snap]["files"]:
        name = f["rel_path"]
        print(
            f"{name:32} {f['loc']:5d} {f['total_lines']:5d} {f['functions_total']:6d} "
            f"{f['functions_module_level']:6d} {f['classes']:3d} "
            f"{f['child_import_statements']:9d} {f['aes_import_statements']:7d}"
        )
    for area in ("v1/tests", "tests"):
        print(area, d[snap][area]["summary"])
