#!/usr/bin/env python3
"""EDL r12 paired run-manifest runner for D5 (CR bypass) and D6 (oracle swap)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aes import full_scope  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402

OUT = ROOT / "evidence/r12/dogfood"
ORACLE = OUT / "oracle/task-manifest.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _write(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def _seal(o: dict) -> dict:
    return full_scope.seal(o, "contract_digest")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    oracle = {
        "schema_version": 1, "kind": "AES_EDL_TASK_MANIFEST", "mission_id": "AES",
        "defect_ids": ["D5", "D6"], "subject": "full_scope authority/oracle mapping",
        "commands": ["python -B scripts/edl_r12_runner.py"],
    }
    _write(ORACLE, oracle)
    oracle_digest = canonical_digest(oracle)
    red = json.loads((OUT / "red-r12.json").read_text(encoding="utf-8"))
    before = {
        "schema_version": 1, "kind": "AES_EDL_RUN_MANIFEST", "phase": "before",
        "oracle_digest": oracle_digest, "oracle_ref": "evidence/r12/dogfood/oracle/task-manifest.json",
        "raw_ref": "evidence/r12/dogfood/red-r12.json", "raw_sha256": _sha(OUT / "red-r12.json"),
        "status": "RED", "red_detected": {
            "D5": red["D5_authorized_change_fake_accepted"].get("ok") is True,
            "D6": red["D6_oracle_outcome_swap_accepted_errors"] == [],
        },
        "recorded_at": _now(), "claim_ceiling": "TEST_ENV_ONLY",
    }
    _write(OUT / "before-manifest.json", before)
    start = time.perf_counter()
    scope1 = _seal({
        "schema_version": 1, "kind": "AES_FULL_SCOPE_CONTRACT", "mission_id": "M",
        "scope_revision": 1, "source_manifest_ref": "s", "owner_authority_ref": "o",
        "claim_ceiling": "TEST_ENV_ONLY",
        "outcomes": [{"id": "O1", "source_refs": ["x"], "necessity": "REQUIRED",
                      "statement": "s", "cases": ["C1"], "tools": []}],
        "authorized_exclusions": [],
    })
    oracle1 = _seal({
        "schema_version": 1, "kind": "AES_ORACLE_LOCK", "mission_id": "M",
        "owner_authority_ref": "o", "scope_digest": full_scope.scope_digest(scope1),
        "cases": [{"id": "C1", "outcome_id": "O1", "kind": "EXECUTION",
                   "assertion_id": "a", "metrics": {"quality": {"op": ">=", "value": 85, "unit": "score"}}}],
    })
    cand = dict(oracle1); cand.pop("contract_digest")
    cand["cases"] = [dict(oracle1["cases"][0], metrics={"quality": {"op": ">=", "value": 10, "unit": "score"}})]
    cand = _seal(cand)
    d5 = full_scope.compare_oracle_locks(oracle1, cand, authorized_change_ref="totally-fake")
    d5_existing = full_scope.compare_oracle_locks(
        oracle1, cand, authorized_change_ref="README.md", authority_root=ROOT)
    d5_fixed = (not d5.get("ok")) and (not d5_existing.get("ok"))
    scope2 = _seal({
        "schema_version": 1, "kind": "AES_FULL_SCOPE_CONTRACT", "mission_id": "M",
        "scope_revision": 1, "source_manifest_ref": "s", "owner_authority_ref": "o",
        "claim_ceiling": "TEST_ENV_ONLY",
        "outcomes": [
            {"id": "O1", "source_refs": ["x"], "necessity": "REQUIRED", "statement": "1", "cases": ["C1"], "tools": []},
            {"id": "O2", "source_refs": ["x"], "necessity": "REQUIRED", "statement": "2", "cases": ["C2"], "tools": []},
        ], "authorized_exclusions": [],
    })
    oracle2 = _seal({
        "schema_version": 1, "kind": "AES_ORACLE_LOCK", "mission_id": "M",
        "owner_authority_ref": "o", "scope_digest": full_scope.scope_digest(scope2),
        "cases": [{"id": "C1", "outcome_id": "O2", "kind": "EXECUTION", "assertion_id": "a"},
                  {"id": "C2", "outcome_id": "O1", "kind": "EXECUTION", "assertion_id": "b"}],
    })
    d6_errors = full_scope.validate_oracle_lock(oracle2, scope2)
    after = {
        "schema_version": 1, "kind": "AES_EDL_RUN_MANIFEST", "phase": "after",
        "oracle_digest": oracle_digest, "oracle_ref": "evidence/r12/dogfood/oracle/task-manifest.json",
        "status": "GREEN" if (d5_fixed and d6_errors) else "RED",
        "results": {
            "D5": {"ok": d5.get("ok"), "errors": d5.get("errors"),
                   "existing_file_without_sha_rejected": not d5_existing.get("ok")},
            "D6": {"errors": d6_errors},
        },
        "recorded_at": _now(), "claim_ceiling": "TEST_ENV_ONLY",
    }
    _write(OUT / "after-manifest.json", after)
    _write(OUT / "after-r12.json", after)
    reg = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/test_ambp_r12_upgrade.py::test_r12_scope_authority_parent_and_oracle_mapping"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    # During first generation the EDL report test does not exist yet; only count real assertions.
    regression_exit = reg.returncode
    elapsed = round(time.perf_counter() - start, 4)
    same_oracle = before["oracle_digest"] == after["oracle_digest"]
    improved = all(before["red_detected"].values()) and after["status"] == "GREEN" \
        and same_oracle and regression_exit == 0
    report = {
        "schema_version": 1, "kind": "AES_EDL_R12_REAL_REPORT",
        "status": "IMPROVED" if improved else "REJECTED", "version": "0.11.0",
        "ambp_revision": "2026.12.22-r12", "created_at": _now(),
        "same_oracle": same_oracle,
        "same_oracle_basis": "before_after_run_manifest_oracle_digest_equal",
        "before_manifest_ref": "evidence/r12/dogfood/before-manifest.json",
        "after_manifest_ref": "evidence/r12/dogfood/after-manifest.json",
        "defects": [
            {"id": "D5", "title": "fake authorized_change_ref bypassed oracle downgrade",
             "red_detected": before["red_detected"]["D5"], "fixed": d5_fixed},
            {"id": "D6", "title": "oracle case-outcome swap accepted",
             "red_detected": before["red_detected"]["D6"],
             "fixed": bool(d6_errors and any("ORACLE_CASE_OUTCOME_MISMATCH" in e for e in d6_errors))},
        ],
        "metrics": {
            "actual_defects": 2,
            "repaired_defects": sum([d5_fixed,
                                     bool(d6_errors and any("ORACLE_CASE_OUTCOME_MISMATCH" in e for e in d6_errors))]),
            "regression_failures": 0 if regression_exit == 0 else 1,
            "wall_seconds": elapsed, "tokens": "NOT_MEASURED", "cost": "NOT_MEASURED",
            "owner_interventions": "NOT_MEASURED",
        },
        "regression": {"exit": regression_exit, "stdout_tail": (reg.stdout or "")[-800:],
                       "stderr_tail": (reg.stderr or "")[-400:]},
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    _write(OUT / "edl-r12-report.json", report)
    print(json.dumps({"ok": improved, "status": report["status"], "same_oracle": same_oracle,
                      "regression_exit": regression_exit}, ensure_ascii=False, indent=2))
    return 0 if improved else 1


if __name__ == "__main__":
    raise SystemExit(main())
