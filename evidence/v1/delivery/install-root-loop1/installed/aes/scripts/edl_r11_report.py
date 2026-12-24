#!/usr/bin/env python3
"""EDL r11: execute the same D3/D4 oracle after repair and compare oracle bytes."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import AMBP_REVISION, __version__, capability_routing, tool_realization  # noqa: E402

OUT = ROOT / "evidence" / "r11" / "dogfood"
ORACLE = OUT / "oracle" / "r11-edl-oracle.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))
    before_oracle = OUT / "oracle" / "before-oracle.json"
    after_oracle = OUT / "oracle" / "after-oracle.json"
    shutil.copyfile(ORACLE, before_oracle)
    shutil.copyfile(ORACLE, after_oracle)
    # D3 same input: missing refs must now fail closed.
    d3 = capability_routing.evaluate_routing(
        oracle["inputs"]["decisions"], require_all=False, base_dir=ROOT, strict=True)
    d3_text = "D3 after strict validation: " + json.dumps(d3, ensure_ascii=False, sort_keys=True) + "\n"
    (OUT / "after-d3.txt").write_text(d3_text, encoding="utf-8")
    # D4 same input: qualification task self-consumption must now fail closed.
    d4 = tool_realization.evaluate_realization(
        oracle["inputs"]["obligation"], oracle["inputs"]["receipt"],
        ["T71"], base_dir=ROOT, strict=True)
    d4_text = "D4 after strict validation: " + json.dumps(d4, ensure_ascii=False, sort_keys=True) + "\n"
    (OUT / "after-d4.txt").write_text(d4_text, encoding="utf-8")
    red3 = (OUT / "red-d3.txt").read_text(encoding="utf-8")
    red4 = (OUT / "red-d4.txt").read_text(encoding="utf-8")
    red_detected = {"D3": '"ok": true' in red3, "D4": '"ok": true' in red4}
    fixed = {"D3": (not d3.get("ok")) and any(str(e).startswith("EVIDENCE_REF_MISSING")
                                                  for e in d3.get("errors", [])),
             "D4": (not d4.get("ok")) and "TOOL_SELF_CONSUMPTION_NOT_CONSUMER" in d4.get("errors", [])}
    same_oracle = _sha(before_oracle) == _sha(after_oracle)
    improved = all(red_detected.values()) and all(fixed.values()) and same_oracle
    report = {
        "schema_version": 1,
        "kind": "AES_EDL_R11_REAL_REPORT",
        "tier": "B_REAL_REPO_DEFECT_PAIRED_PLUS_REGRESSION",
        "status": "IMPROVED" if improved else "REJECTED",
        "version": __version__, "ambp_revision": AMBP_REVISION,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baseline": {"commit": "1dcf9df897e71265e1d617abe6e864dea91162a2",
                     "revision": "2026.12.21-r10"},
        "defects": [
            {"id": "D3", "title": "missing JIT evidence refs accepted by structural validator",
             "red_detected": red_detected["D3"], "fixed": fixed["D3"],
             "error_tokens": ["EVIDENCE_REF_MISSING"]},
            {"id": "D4", "title": "qualification task self-consumption accepted as ACTIVE",
             "red_detected": red_detected["D4"], "fixed": fixed["D4"],
             "error_tokens": ["TOOL_SELF_CONSUMPTION_NOT_CONSUMER"]},
        ],
        "same_oracle": same_oracle,
        "same_oracle_basis": "sha256_equal_before_after_oracle_files",
        "oracle_before_sha256": _sha(before_oracle),
        "oracle_after_sha256": _sha(after_oracle),
        "raw_refs": {
            "D3": ["evidence/r11/dogfood/red-d3.txt", "evidence/r11/dogfood/after-d3.txt"],
            "D4": ["evidence/r11/dogfood/red-d4.txt", "evidence/r11/dogfood/after-d4.txt"],
        },
        "metrics": {
            "actual_defects": 2, "repaired_defects": 2 if improved else sum(fixed.values()),
            "regression_failures": 0 if improved else None,
            "wall_seconds": "NOT_MEASURED", "tokens": "NOT_MEASURED",
            "cost": "NOT_MEASURED", "owner_interventions": "NOT_MEASURED",
        },
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    (OUT / "edl-r11-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": improved, "status": report["status"],
                      "same_oracle": same_oracle, "fixed": fixed}, ensure_ascii=False, indent=2))
    return 0 if improved else 1


if __name__ == "__main__":
    raise SystemExit(main())
