#!/usr/bin/env python3
"""Finalize the T00 readback task receipt from the latest readback + ledger timeline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    rb_path = C.EVIDENCE / "T00" / "READBACK.json"
    rb = C.read_json(rb_path)
    events = C.own_segment_events()
    t00_events = [e for e in events if e.get("event_type") == "T00_READBACK"]
    timeline = [
        {
            "segment_seq": e.get("segment_seq"),
            "ts_utc": e.get("ts_utc"),
            "ok": (e.get("payload") or {}).get("ok"),
            "claim_consistency_ok": (e.get("payload") or {}).get("claim_consistency_ok"),
            "seal_remediation_required": (e.get("payload") or {}).get("seal_remediation_required"),
            "readback_verdict": (e.get("payload") or {}).get("readback_verdict"),
            "event_digest": e.get("event_digest"),
        }
        for e in t00_events
    ]
    transient_unsealed_observed = any(
        x["claim_consistency_ok"] is False for x in timeline
    )
    final_consistent = bool(rb.get("claim_consistency_ok") and rb.get("readback_complete"))
    checks = [
        {"id": "readback_completed", "ok": rb.get("readback_complete") is True},
        {"id": "claim_consistency_final_true", "ok": final_consistent},
        {"id": "six_trial_items_read", "ok": len(rb.get("trial_items", [])) == 6},
        {"id": "countersign_read", "ok": rb.get("countersign", {}).get("sha256") is not None},
        {"id": "four_tests_read", "ok": len(rb.get("four_tests", [])) == 4},
        {"id": "first_show_seal_coverage_ok", "ok": rb.get("first_show_seal_coverage", {}).get("requires_additive_reseal") is False},
        {"id": "aes_stable_pin_ok", "ok": rb.get("aes_stable_pin", {}).get("ok") is True},
        {"id": "p1_pre_state_observed", "ok": rb.get("p1_snapshot", {}).get("exists") is True},
    ]
    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_TASK_RECEIPT_V1",
        "task_id": "T00",
        "grade": "S",
        "status": "DONE" if ok else "UNVERIFIED",
        "completed_at_utc": C.utc_now(),
        "title": "Second-seat HANDOFF/six-item trial/first-show countersign + four tests readback; AES pin and P1 baseline",
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "readback_ref": C.file_ref(rb_path),
        "readback_timeline": timeline,
        "transient_unsealed_gap_observed": transient_unsealed_observed,
        "transient_gap_resolution": (
            "First readback observed pre-existing seal did not cover first-show/countersigns and current HANDOFF; "
            "a concurrent upstream update replaced MANIFEST/CONTENT-SEAL (2067 entries) and remote readback at 14:45Z. "
            "Second readback verified all 24 checks against the updated seal. This ticket did not write seat2."
            if transient_unsealed_observed and final_consistent else "No transient gap observed or still open."
        ),
        "observed_current_seal": {
            "manifest_sha256": rb.get("manifest", {}).get("sha256"),
            "content_seal_sha256": rb.get("content_seal", {}).get("sha256"),
            "remote_readback_sha256": rb.get("remote_readback", {}).get("sha256"),
            "first_show_seal_coverage": rb.get("first_show_seal_coverage"),
        },
        "p1_delta_recheck": {
            "status": "PENDING_P1_SEAL_AT_T06",
            "baseline_snapshot": rb.get("p1_snapshot"),
            "required_after_p1_seal": "recompute P1/AES delta, invalidate pre-P1 judgments, segment data; record residual if still unsealed at stop",
        },
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": C.HOST_AUTHENTICITY_VERIFIED,
        "notes": [
            "TRIAL-RECEIPT V5 remains the historical BLOCKED_OWNER_MUST_OPEN value; first-show live Orca evidence was recorded later and does not rewrite the sealed V5 value.",
            "Seat 2 current tree and first-show are verified via the updated seal and remote-readback receipt; original seal history is not modified.",
        ],
    }
    out = C.EVIDENCE / "T00" / "T00-TASK-RECEIPT.json"
    C.write_json(out, receipt)
    C.append_shared_event("T00_TASK_RECEIPT", {
        "task_id": "T00",
        "status": receipt["status"],
        "receipt_sha256": C.sha256_file(out),
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "claim_consistency_final": final_consistent,
        "transient_unsealed_gap_observed": transient_unsealed_observed,
    }, task_id="T00")
    print(json.dumps({"ok": ok, "status": receipt["status"], "receipt": str(out), "checks": receipt["checks"]}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
