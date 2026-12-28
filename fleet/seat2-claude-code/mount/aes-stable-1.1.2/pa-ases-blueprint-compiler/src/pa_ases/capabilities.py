"""Required-capability support matrix (SRC05:G0).

Each required capability must be backed by two independent supports of
different kinds (an implementation file and an independent test file).  A
declared gap blocks release, a failed surface probe blocks release, and an
unadmitted tool blocks release.  Any missing entry yields MISSING.
"""

from __future__ import annotations

from pathlib import Path

REQUIRED = {
    "doc-store": [("impl", "src/pa_ases/poc0/store.py"), ("test", "tests/test_poc0.py")],
    "blueprint-bundle": [("impl", "src/pa_ases/bundle.py"), ("test", "tests/test_core.py")],
    "quant": [("impl", "src/pa_ases/quant.py"), ("test", "tests/test_qs.py")],
    "semantic": [("impl", "src/pa_ases/semantic.py"), ("test", "tests/test_qs.py")],
    "research": [("impl", "src/pa_ases/research.py"), ("test", "tests/test_research.py")],
    "assurance": [("impl", "src/pa_ases/assure.py"), ("test", "tests/test_core.py")],
    "delivery": [("impl", "src/pa_ases/deliver.py"), ("test", "tests/test_core.py")],
}

GAPS: dict = {}


def verify_matrix(root, *, surface_probe_passed: bool, matrix: dict | None = None,
                  gaps: dict | None = None, unadmitted_tools=()) -> dict:
    root = Path(root)
    matrix = REQUIRED if matrix is None else matrix
    gaps = GAPS if gaps is None else gaps
    missing = []
    for capability, supports in matrix.items():
        kinds = {}
        for kind, rel in supports:
            target = root / rel
            if target.is_file() and target.stat().st_size > 0:
                kinds.setdefault(kind, []).append(rel)
        if len(supports) < 2 or len(kinds) < 2:
            missing.append({"capability": capability,
                            "reason": "LESS_THAN_TWO_INDEPENDENT_SUPPORTS",
                            "kinds": sorted(kinds)})
    for capability, reason in gaps.items():
        missing.append({"capability": capability, "reason": "DECLARED_GAP:" + str(reason)})
    if not surface_probe_passed:
        missing.append({"capability": "surface-probe", "reason": "PROBE_NOT_PASSED"})
    if unadmitted_tools:
        missing.append({"capability": "tools",
                        "reason": "UNADMITTED:" + ",".join(sorted(unadmitted_tools))})
    return {"ok": not missing, "verdict": "READY" if not missing else "MISSING",
            "missing": missing, "capabilities": len(matrix),
            "note": "缺一即 MISSING；缺口明列不得釋出"}
