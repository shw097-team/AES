#!/usr/bin/env python3
"""Evaluate real tick + injected expiry/subject-change/heartbeat-fail-closed cases."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402
from standing_watch import (  # noqa: E402
    AUTH_SUBJECT, EXPIRES_AT, HEARTBEATS, WATCHER_ID,
    evaluate_authorization, heartbeat_summary, report_invalidation,
)
from aes import full_scope  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"


def main() -> int:
    actual_subject, count = full_scope._subject_from_root(WS / "AES")
    summary = heartbeat_summary()
    if summary["count"] < 1:
        raise SystemExit("NO_REAL_HEARTBEAT")
    last_obs = summary["last"]["payload"]["observed_at"]
    # 1) Real post-patch evaluation (subject changed => automatic invalidation)
    real_eval = evaluate_authorization(
        now=utcnow(), current_subject_digest=actual_subject)
    real_report = report_invalidation(
        real_eval, report_id="SUBJECT-CHANGE-INVALIDATION-REAL")
    # 2) Injected expiry
    exp_eval = evaluate_authorization(
        now="2027-01-05T00:00:01Z", current_subject_digest=AUTH_SUBJECT)
    exp_report = report_invalidation(
        exp_eval, report_id="EXPIRY-INJECTION-2027-01-05")
    # 3) Heartbeat interruption: OS task was disabled; evaluate two intervals later
    #    against baseline subject so the heartbeat failure is isolated.
    hb_eval = evaluate_authorization(
        now="2026-12-29T10:57:00Z", current_subject_digest=AUTH_SUBJECT)
    hb_report = report_invalidation(
        hb_eval, report_id="HEARTBEAT-INTERRUPTION-FAIL-CLOSED")
    disabled_rb = CARD / "watcher/DISABLED-READBACK.json"
    write_json(CARD / "watcher/HEARTBEAT-INTERRUPTION-EVIDENCE.json", {
        "schema_version": 1,
        "kind": "CARD21_WATCHER_HEARTBEAT_INTERRUPTION_EVIDENCE",
        "watcher_id": WATCHER_ID,
        "disabled_readback_ref": disabled_rb.relative_to(WS).as_posix(),
        "disabled_readback": json.loads(disabled_rb.read_text(encoding="utf-8-sig")),
        "evaluation": hb_eval,
        "report_ref": "CARD21-B-LEDGER-2026-12-29/watcher/reports/HEARTBEAT-INTERRUPTION-FAIL-CLOSED.json",
        "fail_closed": (
            hb_eval["allowed"] is False
            and "HEARTBEAT_STALE_OR_MISSING_FAIL_CLOSED" in hb_eval["reasons"]
            and hb_eval["push_executed"] is False
            and hb_eval["uac_attempted"] is False
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    ev = {
        "schema_version": 1,
        "kind": "CARD21_WATCHER_EVIDENCE_SUMMARY",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "watcher_id": WATCHER_ID,
        "task_setup_ref": "CARD21-B-LEDGER-2026-12-29/watcher/TASK-SETUP.json",
        "post_tick_readback_ref": "CARD21-B-LEDGER-2026-12-29/watcher/POST-TICK-READBACK.json",
        "heartbeat": summary,
        "actual_subject_digest": actual_subject,
        "actual_subject_file_count": count,
        "authorization_subject_digest": AUTH_SUBJECT,
        "subject_change_invalidates_authorization": actual_subject != AUTH_SUBJECT,
        "real_post_patch_evaluation": real_eval,
        "real_post_patch_report": real_report,
        "expiry_injection_evaluation": exp_eval,
        "expiry_injection_report": exp_report,
        "heartbeat_interruption_report": hb_report,
        "expiry_checked": (
            exp_eval["allowed"] is False
            and "AUTHORIZATION_EXPIRED" in exp_eval["reasons"]
            and exp_eval["auto_invalidate"] is True
        ),
        "subject_change_checked": (
            real_eval["allowed"] is False
            and "SUBJECT_CHANGED_AUTHORIZATION_INVALID" in real_eval["reasons"]
        ),
        "no_public_release": all(
            x["public_release"] is False and x["push_executed"] is False
            and x["uac_attempted"] is False
            for x in (real_eval, exp_eval, hb_eval)
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    ev["receipt_digest"] = canonical_digest(ev)
    write_json(CARD / "watcher/WATCHER-EVIDENCE.json", ev)
    print(json.dumps({
        "ok": ev["expiry_checked"] and ev["subject_change_checked"],
        "real_status": real_eval["status"],
        "expiry_status": exp_eval["status"],
        "heartbeat_status": hb_eval["status"],
        "heartbeat_chain_ok": summary["chain"]["ok"],
    }, ensure_ascii=False, indent=2))
    return 0 if ev["expiry_checked"] and ev["subject_change_checked"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
