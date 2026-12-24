#!/usr/bin/env python3
"""Metrics for child-owned v1 modules moved in S1 release commits."""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from analyze_modules import analyze_file  # noqa: E402

base = sys.argv[1]
targets = {
    "ckrs_knowledge_v1": os.path.join(
        base, "children/ckrs-0.7.0/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"
    ),
    "ckrs_test_knowledge_v1": os.path.join(
        base, "children/ckrs-0.7.0/plugin-dist/ckrs/tests/test_knowledge_v1.py"
    ),
    "pa_oirp_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/oirp_v1.py"),
    "pa_compiler_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/compiler_v1.py"),
    "pa_sbb_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/sbb_v1.py"),
    "pa_fde_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/fde_v1.py"),
    "pa_delivery_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/delivery_v1.py"),
    "pa_assure_v1": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/assure_v1.py"),
    "pa_v1_common": os.path.join(base, "children/pa-ases-0.5.0-0.4.0/src/pa_ases/v1_common.py"),
    "pa_test_v1_ownership_modules": os.path.join(
        base, "children/pa-ases-0.5.0-0.4.0/tests/test_v1_ownership_modules.py"
    ),
}
out = {}
for key, path in targets.items():
    rec = analyze_file(path)
    rec["rel_path"] = key
    out[key] = rec
print(json.dumps(out, ensure_ascii=False, indent=2))
