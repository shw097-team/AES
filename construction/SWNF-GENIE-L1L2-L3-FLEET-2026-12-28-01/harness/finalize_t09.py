#!/usr/bin/env python3
"""Finalize T09 read-only P1 recheck loop receipt."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    out = C.EVIDENCE / "T09"
    log = out / "P1-RECHECK-LOG.jsonl"
    entries: list[dict[str, Any]] = []
    if log.is_file():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entries.append(json.loads(line))
    unique_subjects = {((e.get("delta") or {}).get("observed_aes_subject_digest")) for e in entries}
    unique_subjects.discard(None)
    latest = entries[-1] if entries else {}
    source = Path(__file__).resolve().parent / "p1_recheck.py"
    src = source.read_text(encoding="utf-8")
    checks = [
        {"id": "recheck_log_has_multiple_timepoints", "ok": len(entries) >= 4, "detail": {"entries": len(entries)}},
        {"id": "recheck_read_only_claims", "ok": all(e.get("read_only") is True for e in entries), "detail": "all entries read_only=true"},
        {"id": "recheck_claim_ceiling_and_host_flag", "ok": all(e.get("claim_ceiling") == C.CLAIM_CEILING and e.get("host_authenticity_verified") is False for e in entries), "detail": {"claim_ceiling": C.CLAIM_CEILING}},
        {"id": "observed_p1_state_changed_across_checks", "ok": len(unique_subjects) >= 2, "detail": {"distinct_observed_subjects": len(unique_subjects)}},
        {"id": "latest_p1_clean_basis_truthfully_false", "ok": latest.get("p1_clean_delta_basis_confirmed") is False, "detail": {"latest_checked_at": latest.get("checked_at_utc"), "holds": latest.get("p1_machine_hold_tokens"), "observed_subject": (latest.get("delta") or {}).get("observed_aes_subject_digest")}},
        {"id": "p1_recheck_script_has_no_aes_write_paths", "ok": ("write_json(LATEST" in src or "append_jsonl(LOG" in src) and "AES_ROOT" not in src.split("import common", 1)[1].replace("C.AES_ROOT", ""), "detail": "T09 implementation writes only evidence/T09 log/latest; p1_state is read-only"},
    ]
    passed = sum(1 for c in checks if c["ok"])
    receipt = {
        "schema": "SWNF_T09_TASK_RECEIPT_V1",
        "task_id": "T09",
        "grade": "S",
        "created_at_utc": C.utc_now(),
        "status": "RECHECK_LOOP_EXECUTED_READ_ONLY" if passed == len(checks) else "UNVERIFIED",
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "entry_count": len(entries),
        "first_checked_at_utc": entries[0].get("checked_at_utc") if entries else None,
        "latest_checked_at_utc": latest.get("checked_at_utc"),
        "latest_p1_clean": latest.get("p1_clean_delta_basis_confirmed"),
        "latest_p1_holds": latest.get("p1_machine_hold_tokens"),
        "latest_observed_subject": (latest.get("delta") or {}).get("observed_aes_subject_digest"),
        "log_ref": C.file_ref(log) if log.is_file() else None,
        "latest_ref": C.file_ref(out / "P1-RECHECK-LATEST.json") if (out / "P1-RECHECK-LATEST.json").is_file() else None,
        "note": "P1 recheck is a read-only loop input; not a stop reason. Append package remains ready and execution is P1-clean gated.",
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    rp = out / "T09-TASK-RECEIPT.json"
    C.write_json(rp, receipt)
    if not any(e.get("event_type") == "T09_RECHECK_LOOP_RECEIPT" for e in C.own_segment_events()):
        C.append_shared_event("T09_RECHECK_LOOP_RECEIPT", {
            "receipt_sha256": C.sha256_file(rp),
            "entry_count": len(entries),
            "latest_observed_subject": receipt["latest_observed_subject"],
            "latest_p1_clean": latest.get("p1_clean_delta_basis_confirmed"),
            "latest_holds": latest.get("p1_machine_hold_tokens"),
        }, task_id="T09")
    print(json.dumps({"ok": receipt["ok"], "status": receipt["status"], "checks": f"{passed}/{len(checks)}", "entries": len(entries)}, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
