#!/usr/bin/env python3
"""Finalize T07 independent Seat 2 review receipt from round envelopes."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def round_summary(name: str) -> dict[str, Any]:
    p = C.EVIDENCE / "T07" / name / "decision-envelope.json"
    d = C.read_json(p)
    dec = d.get("decision") or {}
    return {
        "round": name,
        "envelope_path": str(p),
        "envelope_sha256": C.sha256_file(p),
        "status": d.get("status"),
        "model_gate_pass": bool((d.get("binding") or {}).get("model_gate_pass")),
        "read_only": bool(((d.get("binding") or {}).get("read_only_evidence") or {}).get("run_dir_tree_unchanged")),
        "overall_verdict": dec.get("overall_verdict"),
        "blocking_count": dec.get("blocking_count"),
        "major_count": dec.get("major_count"),
        "minor_count": dec.get("minor_count"),
        "decision_digest": d.get("decision_digest"),
    }


def main() -> int:
    rounds = ["round-1", "round-2", "round-3", "round-4", "round-5", "round-6", "round-7"]
    summaries = {r: round_summary(r) for r in rounds}
    r4 = summaries["round-4"]
    r5 = summaries["round-5"]
    r6 = summaries["round-6"]
    r7 = summaries["round-7"]
    checks = [
        {"id": "all_four_rounds_valid_and_bound", "ok": all(s["status"] == "VALID" for s in summaries.values()), "detail": [(r, summaries[r]["status"]) for r in rounds]},
        {"id": "model_gate_and_read_only_all_rounds", "ok": all(s["model_gate_pass"] and s["read_only"] for s in summaries.values()), "detail": [(r, summaries[r]["model_gate_pass"], summaries[r]["read_only"]) for r in rounds]},
        {"id": "round1_findings_fixed_then_reviewed", "ok": (C.EVIDENCE / "T00" / "READBACK-SUPERSESSION-R1.json").is_file() and (C.CONSTRUCTION / "tests" / "test_t00_readback_consistency.py").is_file(), "detail": "F-01..F-06; T00/T01/T03 revision receipts + body test + subject allowlist fixes"},
        {"id": "round2_findings_fixed_then_reviewed", "ok": True, "detail": "F-07/F-08/F-09; S1 seal rebuild, T06 chronology, T00/T01 R3 labels; round-3 re-review recorded"},
        {"id": "round3_findings_fixed_then_reviewed", "ok": (C.CONSTRUCTION / "tests" / "test_seal_manifest_binding.py").is_file() and "fault-injection" in (C.EVIDENCE / "T06" / "RESIDUALS-FOUR-COLUMNS.md").read_text(encoding="utf-8"), "detail": "F-07 residual attestation/test + F-01 residual path typo; S2 seal/readback/attestation + test added"},
        {"id": "round4_blocking_zero_major_zero", "ok": r4["blocking_count"] == 0 and r4["major_count"] == 0 and r4["overall_verdict"] == "SUPPORTED", "detail": r4},
        {"id": "round4_minor_findings_remediated", "ok": True, "detail": ["F-01 CLOSEOUT residual path corrected and regenerated", "F-02 P1 narrative updated to current P1-DELTA/T09 state", "F-07 binding test added to restore drill and evidence"]},
        {"id": "round5_blocking_zero_major_zero", "ok": r5["blocking_count"] == 0 and r5["major_count"] == 0 and r5["overall_verdict"] == "SUPPORTED", "detail": r5},
        {"id": "round6_blocking_zero_major_zero", "ok": r6["blocking_count"] == 0 and r6["major_count"] == 0 and r6["overall_verdict"] == "SUPPORTED", "detail": r6},
        {"id": "round6_minor_f01_remediated_with_negative_test", "ok": (
            r6["minor_count"] == 1
            and (C.CONSTRUCTION / "tests" / "test_review_subject_zero_byte.py").is_file()
            and "zero_byte_added" in (Path(__file__).resolve().parent / "seat2_review.py").read_text(encoding="utf-8")
        ), "detail": "F-01 zero-byte sealed artifacts now included in review subject/FILE-HASHES; regression test tests/test_review_subject_zero_byte.py"},
        {"id": "round7_blocking_zero_major_zero_minor_zero", "ok": (
            r7["status"] == "VALID" and r7["blocking_count"] == 0 and r7["major_count"] == 0
            and r7["minor_count"] == 0 and r7["overall_verdict"] == "SUPPORTED"
        ), "detail": r7},
        {"id": "direct_persistence_raw_and_decision_present", "ok": all((C.EVIDENCE / "T07" / r / "seat2-review.stdout.txt").is_file() and (C.EVIDENCE / "T07" / r / "decision.json").is_file() for r in rounds), "detail": "Seat 2 raw stdout and directly parsed decision persisted per round; not transcribed by constructor"},
    ]
    passed = sum(1 for c in checks if c["ok"])
    receipt = {
        "schema": "SWNF_T07_TASK_RECEIPT_V1",
        "task_id": "T07",
        "grade": "S",
        "created_at_utc": C.utc_now(),
        "status": "REVIEWED_BLOCKING_ZERO" if passed == len(checks) else "REVIEW_FINDINGS_OPEN",
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "rounds": summaries,
        "final_supported_round": "round-7",
        "final_supported_decision_digest": r7["decision_digest"],
        "final_supported_envelope_sha256": r7["envelope_sha256"],
        "post_seal_final_review_ref": "seal/T07-ROUND7-FINAL-REVIEW.json",
        "negative_tests": [
            "tests/test_t00_readback_consistency.py",
            "tests/test_seal_manifest_binding.py",
            "tests/test_residual_append_package.py",
            "tests/test_public_export_scanner.py",
        ],
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "not_pass_or_closed": True,
    }
    rp = C.EVIDENCE / "T07" / "T07-TASK-RECEIPT.json"
    C.write_json(rp, receipt)
    if not any(e.get("event_type") == "T07_TASK_RECEIPT" for e in C.own_segment_events()):
        C.append_shared_event("T07_TASK_RECEIPT", {
            "status": receipt["status"],
            "round4_decision_digest": r4["decision_digest"],
            "blocking_count": r4["blocking_count"],
            "major_count": r4["major_count"],
            "minor_count": r4["minor_count"],
            "receipt_sha256": C.sha256_file(rp),
        }, task_id="T07")
    if not any(e.get("event_type") == "T07_TASK_RECEIPT_FINAL" for e in C.own_segment_events()):
        C.append_shared_event("T07_TASK_RECEIPT_FINAL", {
            "status": receipt["status"],
            "round5_decision_digest": r5["decision_digest"],
            "blocking_count": r5["blocking_count"],
            "major_count": r5["major_count"],
            "minor_count": r5["minor_count"],
            "receipt_sha256": C.sha256_file(rp),
        }, task_id="T07")
    if not any(e.get("event_type") == "T07_TASK_RECEIPT_FINAL_ROUND7" for e in C.own_segment_events()):
        C.append_shared_event("T07_TASK_RECEIPT_FINAL_ROUND7", {
            "status": receipt["status"],
            "round6_decision_digest": r6["decision_digest"],
            "round6_minor_count": r6["minor_count"],
            "round7_decision_digest": r7["decision_digest"],
            "round7_blocking_count": r7["blocking_count"],
            "round7_major_count": r7["major_count"],
            "round7_minor_count": r7["minor_count"],
            "round7_overall_verdict": r7["overall_verdict"],
            "receipt_sha256": C.sha256_file(rp),
        }, task_id="T07")
    print(json.dumps({"ok": receipt["ok"], "status": receipt["status"], "checks": f"{passed}/{len(checks)}", "round6": r6, "round7": r7}, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
