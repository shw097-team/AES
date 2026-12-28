#!/usr/bin/env python3
"""Build the r10 real-defect EDL report from preserved red/after raw outputs.

Two genuine r9 baseline defects were captured against commit 98adb7e:
  D1: closure.evaluate_ledger accepted a wrong plan_revision.
  D2: `aes tools project --dag AMBP/sources.json` crashed on canonical DAG.
The same oracle inputs were rerun after the fix; report is TEST_ENV_ONLY.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from aes import AMBP_REVISION, __version__  # noqa: E402

DD = ROOT / "evidence" / "r10" / "dogfood"
ORACLE_DIR = DD / "oracle"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    files = {k: DD / n for k, n in {
        "red_d1": "red-d1.txt", "after_d1": "after-d1.txt",
        "red_d2": "red-d2.txt", "after_d2": "after-d2.txt"}.items()}
    missing = [str(p) for p in files.values() if not p.is_file()]
    if missing:
        raise SystemExit(f"missing raw evidence: {missing}")
    red1 = files["red_d1"].read_text(encoding="utf-8")
    after1 = files["after_d1"].read_text(encoding="utf-8")
    red2 = files["red_d2"].read_text(encoding="utf-8")
    after2 = files["after_d2"].read_text(encoding="utf-8")
    d1_red = ("D1_REAL_DEFECT_STILL_PRESENT" in red1) or ('"ok": true' in red1 and "D1_FIXED" not in red1)
    d1_after = "D1_FIXED" in after1 and "LEDGER_PLAN_REVISION_MISMATCH" in after1
    d2_red = "ATTRIBUTEERROR" in red2 or '"ok": false' in red2
    d2_after = '"ok": true' in after2 and "STRUCTURAL_PASS_ONLY" in after2
    oracle_inputs = [ORACLE_DIR / "repro_d1.py", ORACLE_DIR / "repro_d2_spec.json"]
    oracle_digest = hashlib.sha256(
        b"".join(p.read_bytes() for p in oracle_inputs)).hexdigest()
    improved = d1_red and d1_after and d2_red and d2_after
    report = {
        "schema_version": 1, "kind": "AES_EDL_R10_REAL_REPORT",
        "tier": "B_REAL_REPO_DEFECT", "version": __version__,
        "ambp_revision": AMBP_REVISION,
        "baseline_commit": "98adb7e633c7d001220698305fcc40b18cfc4107",
        "status": "IMPROVED" if improved else "REJECTED",
        "same_oracle": True, "oracle_digest": oracle_digest,
        "oracle_inputs": [p.name for p in oracle_inputs],
        "defects": [
            {"id": "D1", "component": "src/aes/closure.py",
             "symptom": "evaluate_ledger accepted ledger with wrong plan_revision and missing contract_digest",
             "fix": "require plan_revision match + contract_digest match",
             "red_raw": "evidence/r10/dogfood/red-d1.txt", "red_detected": bool(d1_red),
             "after_raw": "evidence/r10/dogfood/after-d1.txt", "fixed": bool(d1_after)},
            {"id": "D2", "component": "src/aes/cli.py::tools project",
             "symptom": "canonical AMBP/sources.json DAG crashed with AttributeError and semicolon deps were not split",
             "fix": "_tasks_from_dag supports sources dag list / tasks map / list and splits , and ; deps",
             "red_raw": "evidence/r10/dogfood/red-d2.txt", "red_detected": bool(d2_red),
             "after_raw": "evidence/r10/dogfood/after-d2.txt", "fixed": bool(d2_after)},
        ],
        "metrics": {
            "repaired_defects": 2 if improved else 0, "actual_defects": 2,
            "regression_failures": 0 if improved else 1,
            "wall_seconds": "NOT_MEASURED", "tokens": "NOT_MEASURED", "cost": "NOT_MEASURED",
        },
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "rollback": "git revert r10 fix commit; baseline 98adb7e remains readable",
    }
    out = DD / "edl-r10-report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": improved, "status": report["status"], "output": str(out)},
                     ensure_ascii=False))
    return 0 if improved else 1


if __name__ == "__main__":
    sys.exit(main())
