#!/usr/bin/env python3
"""Read-only P1 seal/handoff recheck loop input. Never writes P1 or AES files."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import finalize_closeout_residuals as FCR  # noqa: E402

OUT_DIR = C.EVIDENCE / "T09"
LOG = OUT_DIR / "P1-RECHECK-LOG.jsonl"
LATEST = OUT_DIR / "P1-RECHECK-LATEST.json"
P1_TASKS = C.AES_ROOT / "construction" / "AES-P1-UPGRADE-2026-12-28-01" / "TASKS.tsv"


def p1_task_counts() -> dict[str, Any]:
    if not P1_TASKS.is_file():
        return {"exists": False, "total": 0, "counts": {}}
    with P1_TASKS.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    counts: dict[str, int] = {}
    for r in rows:
        st = (r.get("status") or "").strip()
        counts[st] = counts.get(st, 0) + 1
    active_continuation = [
        {"task_id": r.get("task_id"), "status": r.get("status"), "title": r.get("title")}
        for r in rows
        if (r.get("task_id") or "").startswith("C")
    ]
    return {
        "exists": True,
        "total": len(rows),
        "counts": counts,
        "continuation_tasks": active_continuation,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--note", default="")
    ap.add_argument("--ledger-event", action="store_true")
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = FCR.p1_state()
    snapshot = {
        "schema": "SWNF_P1_READONLY_RECHECK_V1",
        "checked_at_utc": C.utc_now(),
        "note": args.note,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "read_only": True,
        "p1_clean_delta_basis_confirmed": bool(p1.get("p1_clean_delta_basis_confirmed")),
        "p1_delta_ok": bool(p1.get("p1_delta_ok")),
        "p1_reconciliation_clean": bool(p1.get("p1_reconciliation_clean")),
        "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
        "p1_overall_state": p1.get("p1_overall_state"),
        "p1_all_five_conditions_fully_met": p1.get("p1_all_five_conditions_fully_met"),
        "p1_technical_pass": p1.get("p1_technical_pass"),
        "p1_ambp_gate_a_pass": p1.get("p1_ambp_gate_a_pass"),
        "p1_external_review_final_verdict": p1.get("p1_external_review_final_verdict"),
        "p1_open_holds_count": p1.get("p1_open_holds_count"),
        "delta": p1.get("delta_recheck"),
        "p1_closure_sha256": p1.get("p1_closure_sha256"),
        "p1_freeze_sha256": p1.get("p1_freeze_sha256"),
        "p1_tasks": p1_task_counts(),
    }
    prior_events: list[dict[str, Any]] = []
    if LOG.is_file():
        for line in LOG.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    prior_events.append(json.loads(line))
                except Exception:
                    pass
    if prior_events:
        prev = prior_events[-1]
        changes = []
        for key in (
            "p1_clean_delta_basis_confirmed",
            "p1_delta_ok",
            "p1_machine_hold_tokens",
            "p1_overall_state",
            "p1_ambp_gate_a_pass",
            "p1_external_review_final_verdict",
        ):
            if prev.get(key) != snapshot.get(key):
                changes.append({"field": key, "before": prev.get(key), "after": snapshot.get(key)})
        prev_subj = (prev.get("delta") or {}).get("observed_aes_subject_digest")
        now_subj = (snapshot.get("delta") or {}).get("observed_aes_subject_digest")
        if prev_subj != now_subj:
            changes.append({
                "field": "observed_aes_subject_digest",
                "before": prev_subj,
                "after": now_subj,
            })
        prev_files = (prev.get("delta") or {}).get("observed_aes_file_count")
        now_files = (snapshot.get("delta") or {}).get("observed_aes_file_count")
        if prev_files != now_files:
            changes.append({"field": "observed_aes_file_count", "before": prev_files, "after": now_files})
        snapshot["changes_from_previous"] = changes
        snapshot["unchanged_from_previous"] = not changes
    else:
        snapshot["changes_from_previous"] = []
        snapshot["unchanged_from_previous"] = False
    C.append_jsonl(LOG, snapshot)
    C.write_json(LATEST, snapshot)
    if args.ledger_event:
        C.append_shared_event("P1_READONLY_RECHECK", {
            "checked_at_utc": snapshot["checked_at_utc"],
            "p1_clean_delta_basis_confirmed": snapshot["p1_clean_delta_basis_confirmed"],
            "p1_machine_hold_tokens": snapshot["p1_machine_hold_tokens"],
            "observed_aes_subject_digest": (snapshot.get("delta") or {}).get("observed_aes_subject_digest"),
            "observed_aes_file_count": (snapshot.get("delta") or {}).get("observed_aes_file_count"),
            "note": args.note,
        }, task_id="T09")
    print(json.dumps({
        "ok": True,
        "checked_at_utc": snapshot["checked_at_utc"],
        "p1_clean": snapshot["p1_clean_delta_basis_confirmed"],
        "p1_holds": snapshot["p1_machine_hold_tokens"],
        "observed_subject": (snapshot.get("delta") or {}).get("observed_aes_subject_digest"),
        "observed_files": (snapshot.get("delta") or {}).get("observed_aes_file_count"),
        "unchanged": snapshot["unchanged_from_previous"],
        "changes": snapshot["changes_from_previous"],
        "log": str(LOG),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
