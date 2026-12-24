#!/usr/bin/env python3
"""Aggregate S0/S1 src/aes metrics by ownership category."""
import json
import sys

d = json.load(open(sys.argv[1], encoding="utf-8"))

CATS = {
    "domain_moved_6": ["knowledge_v1", "oirp_v1", "compiler_v1", "sbb_v1", "fde_v1", "delivery_v1"],
    "shared_harness_2": ["jit_v1", "prefab_v1"],
    "aes_control_plane_10": ["binding_v1", "stages_v1", "host_v1", "security_v1", "evidence_v1",
                             "scope_v1", "governance_v1", "tools_v1", "cee_v1", "v1_audit"],
    "trust_anchors": ["trust_anchors"],
    "child_runtime_s1": ["child_runtime"],
}


def agg(files):
    return {
        "files": len(files),
        "loc": sum(f["loc"] for f in files),
        "total_lines": sum(f["total_lines"] for f in files),
        "functions_module_level": sum(f["functions_module_level"] for f in files),
        "functions_total": sum(f["functions_total"] for f in files),
        "classes": sum(f["classes"] for f in files),
        "child_import_statements": sum(f["child_import_statements"] for f in files),
        "aes_import_statements": sum(f["aes_import_statements"] for f in files),
    }


out = {}
for snap in ("s0", "s1"):
    by_name = {f["rel_path"][:-3]: f for f in d[snap]["files"] if f["rel_path"].endswith(".py")}
    out[snap] = {}
    assigned = set()
    for cat, names in CATS.items():
        fs = [by_name[n] for n in names if n in by_name]
        assigned.update(f["rel_path"][:-3] for f in fs)
        out[snap][cat] = {
            "summary": agg(fs),
            "modules": {
                n: {
                    "loc": by_name[n]["loc"],
                    "lines": by_name[n]["total_lines"],
                    "fn_top": by_name[n]["functions_module_level"],
                    "fn_all": by_name[n]["functions_total"],
                    "classes": by_name[n]["classes"],
                }
                for n in names if n in by_name
            },
        }
    rest = [f for f in d[snap]["files"] if f["rel_path"][:-3] not in assigned]
    out[snap]["other_src"] = {"summary": agg(rest)}
    out[snap]["all_src"] = {"summary": agg(d[snap]["files"])}
    out[snap]["all_src"]["test_dirs"] = {
        "v1/tests": {k: d[snap]["v1/tests"]["summary"][k]
                     for k in ("files", "loc", "total_lines", "functions_module_level", "functions_total")},
        "tests": {k: d[snap]["tests"]["summary"][k]
                  for k in ("files", "loc", "total_lines", "functions_module_level", "functions_total")},
    }
print(json.dumps(out, ensure_ascii=False, indent=2))
