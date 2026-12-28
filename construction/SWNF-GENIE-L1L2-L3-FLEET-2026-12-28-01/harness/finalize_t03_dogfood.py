#!/usr/bin/env python3
"""T03: finalize the real-AES-work-order L2 dogfood and manual-touch cost evidence."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

L1L2 = C.L1L2_DIR
PY = sys.executable


def timed(argv: list[str], cwd: Path) -> dict[str, Any]:
    t0 = time.perf_counter()
    p = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True, timeout=120)
    dur = round(time.perf_counter() - t0, 3)
    try:
        parsed = json.loads(p.stdout)
    except Exception:
        parsed = None
    return {
        "argv": argv,
        "exit_code": p.returncode,
        "duration_s": dur,
        "stdout_sha256": C.sha256_text(p.stdout),
        "stderr_sha256": C.sha256_text(p.stderr),
        "parsed": parsed,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.parse_args()
    ticket_id = "WO-AES-L3-CHECK-001"
    wo_path = L1L2 / "dogfood" / f"{ticket_id}.json"
    label_path = L1L2 / "dogfood" / f"{ticket_id}.label.json"
    dispatch_path = L1L2 / "dispatches" / f"{ticket_id}.json"
    direct_env_path = C.EVIDENCE / "T02" / "seat2-cli" / "decision-envelope.json"
    orca_env_path = C.EVIDENCE / "T02" / "seat2-orca" / "decision-envelope.json"
    t6_env_path = C.EVIDENCE / "T01" / "t6-takeover" / "decision-envelope.json"

    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    wo = C.read_json(wo_path)
    label = C.read_json(label_path)
    dispatch = C.read_json(dispatch_path)
    chk("real_aes_work_order", wo.get("ticket_kind") == "AES" and wo.get("schema") == "SWNF_WORK_ORDER_V1",
        {"work_order_id": wo.get("work_order_id"), "ticket_kind": wo.get("ticket_kind")})
    chk("dispatch_record_present_and_l2_dispatch_only",
        dispatch.get("routing_decision") == "L2_GM_DISPATCH"
        and dispatch.get("l2_authority") == "DISPATCH_ONLY"
        and dispatch.get("l2_judges_completion") is False,
        {"dispatch_id": dispatch.get("dispatch_id"), "routing_decision": dispatch.get("routing_decision")})
    chk("decision_return_is_aes_ledger_plus_seat2",
        (label.get("decision_return") or {}).get("authority") == "AES_LEDGER_PLUS_SEAT2",
        label.get("decision_return"))

    # Timed measurement of the two L2 CLI touches (dispatch is idempotent if already recorded).
    val_run = timed([PY, "-B", str(L1L2 / "l1l2.py"), "validate-label", "--label", str(label_path)], C.AES_ROOT)
    disp_run = timed([
        PY, "-B", str(L1L2 / "l1l2.py"), "dispatch", "--label", str(label_path),
        "--work-order", str(wo_path), "--out-root", str(L1L2), "--ledger", str(C.SHARED_LEDGER),
    ], C.AES_ROOT)
    chk("validate_label_ok", val_run["exit_code"] == 0 and val_run["parsed"] and val_run["parsed"].get("ok") is True,
        val_run["parsed"])
    chk("dispatch_idempotent_or_new_ok", disp_run["exit_code"] == 0 and disp_run["parsed"] and disp_run["parsed"].get("ok") is True,
        disp_run["parsed"])

    # Run the L2 unit/behavior tests again as evidence.
    test_path = L1L2 / "tests" / "test_l1l2.py"
    tests_out = C.EVIDENCE / "T03" / "l2-tests.out.txt"
    tests_err = C.EVIDENCE / "T03" / "l2-tests.err.txt"
    t0 = time.perf_counter()
    tp = subprocess.run([PY, "-B", "-m", "unittest", "-v", str(test_path)], cwd=str(C.AES_ROOT),
                        capture_output=True, text=True, timeout=120)
    tests_dur = round(time.perf_counter() - t0, 3)
    tests_out.write_text(tp.stdout, encoding="utf-8")
    tests_err.write_text(tp.stderr, encoding="utf-8")
    chk("l2_unit_tests_green", tp.returncode == 0, {"exit_code": tp.returncode, "duration_s": tests_dur})

    # Ingest checker decision envelopes.
    envs: dict[str, Any] = {}
    for name, p in (("seat2_direct_official", direct_env_path), ("seat2_orca_comparison", orca_env_path), ("seat3_t6_takeover", t6_env_path)):
        if p.is_file():
            d = C.read_json(p)
            envs[name] = {"path": str(p), "sha256": C.sha256_file(p), "status": d.get("status"),
                          "decision_digest": d.get("decision_digest"),
                          "ticket_id": d.get("ticket_id"), "seat_id": d.get("seat_id"),
                          "route": d.get("route")}
    direct_envelope = C.read_json(direct_env_path) if direct_env_path.is_file() else {}
    chk("official_direct_cli_decision_valid",
        direct_envelope.get("status") == "VALID"
        and direct_envelope.get("ticket_id") == ticket_id
        and direct_envelope.get("seat_id") == "seat2-claude-code"
        and direct_envelope.get("route") == "direct_cli",
        envs.get("seat2_direct_official"))
    chk("orca_comparison_decision_valid",
        (C.read_json(orca_env_path).get("status") == "VALID") if orca_env_path.is_file() else False,
        envs.get("seat2_orca_comparison"))
    chk("t6_takeover_decision_valid",
        (C.read_json(t6_env_path).get("status") == "VALID") if t6_env_path.is_file() else False,
        envs.get("seat3_t6_takeover"))

    # Find our L2_DISPATCH ledger event for this ticket.
    seg_events = C.own_segment_events()
    dispatch_ev = next(
        (e for e in seg_events if e.get("event_type") == "L2_DISPATCH"
         and (e.get("payload") or {}).get("dispatch_id") == dispatch.get("dispatch_id")),
        None,
    )
    chk("l2_dispatch_event_in_shared_ledger", dispatch_ev is not None,
        (dispatch_ev or {}).get("event_digest"))

    touch_log = {
        "schema": "SWNF_L2_DOGFOOD_TOUCH_LOG_V1",
        "ticket_id": ticket_id,
        "work_order_path": str(wo_path),
        "work_order_sha256": C.sha256_file(wo_path),
        "label_path": str(label_path),
        "label_sha256": C.sha256_file(label_path),
        "manual_control_touches": [
            {"n": 1, "action": "author real AES work order + dispatch label JSON", "actor": "codex-main", "nature": "manual"},
            {"n": 2, "action": "run l1l2.py validate-label", "actor": "codex-main", "nature": "l2_cli", "measured_duration_s": val_run["duration_s"]},
            {"n": 3, "action": "run l1l2.py dispatch", "actor": "codex-main", "nature": "l2_cli", "measured_duration_s": disp_run["duration_s"]},
            {"n": 4, "action": "attach official checker decision to AES ledger event return", "actor": "codex-main", "nature": "ledger_return"},
            {"n": 5, "action": "write dogfood receipt + task receipt", "actor": "codex-main", "nature": "receipt"},
        ],
        "manual_touch_count": 5,
        "l2_cli_call_count": 2,
        "measured_l2_cli_seconds": round(val_run["duration_s"] + disp_run["duration_s"], 3),
        "measurement_note": "Timed validation/dispatch rerun is idempotent after the original dispatch; manual touch count is the observed control-action count, not an owner burden estimate.",
        "created_at_utc": C.utc_now(),
        "claim_ceiling": C.CLAIM_CEILING,
    }
    touch_path = L1L2 / "dogfood" / "TOUCH-LOG.json"
    C.write_json(touch_path, touch_log)
    C.write_json(C.EVIDENCE / "T03" / "L2-TOUCH-LOG.json", touch_log)

    # Record decision return to the shared ledger own segment (AES-oriented event) + Seat 2 checker attribution.
    C.append_shared_event("L3_DECISION_RETURN_TO_AES_SEAT2", {
        "ticket_id": ticket_id,
        "decision_return_authority": "AES_LEDGER_PLUS_SEAT2",
        "checker_seat": "seat2-claude-code",
        "official_route": "direct_cli",
        "official_decision_digest": direct_envelope.get("decision_digest"),
        "official_envelope_sha256": envs.get("seat2_direct_official", {}).get("sha256"),
        "orca_comparison_decision_digest": envs.get("seat2_orca_comparison", {}).get("decision_digest"),
        "t6_takeover_decision_digest": envs.get("seat3_t6_takeover", {}).get("decision_digest"),
        "l2_judged_completion": False,
        "note": "Decision returned to this ticket's AES-oriented shared ledger segment and Seat 2; production PAVE ledger ingestion is not claimed.",
    }, task_id="T03")

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_L2_DOGFOOD_RECEIPT_V1",
        "ticket_id": ticket_id,
        "created_at_utc": C.utc_now(),
        "status": "DOGFOOD_FLOW_COMPLETED" if ok else "UNVERIFIED_OR_FAILED",
        "ok": ok,
        "work_order_ref": C.file_ref(wo_path),
        "label_ref": C.file_ref(label_path),
        "dispatch_record_ref": C.file_ref(dispatch_path),
        "dispatch_id": dispatch.get("dispatch_id"),
        "routing_decision": dispatch.get("routing_decision"),
        "l2_authority": "DISPATCH_ONLY",
        "l2_judges_completion": False,
        "decision_return": label.get("decision_return"),
        "checker_decisions": envs,
        "touch_log_ref": C.file_ref(touch_path),
        "manual_touch_count": touch_log["manual_touch_count"],
        "l2_cli_call_count": touch_log["l2_cli_call_count"],
        "measured_l2_cli_seconds": touch_log["measured_l2_cli_seconds"],
        "l2_tests": {"exit_code": tp.returncode, "duration_s": tests_dur,
                     "stdout_path": str(tests_out), "stdout_sha256": C.sha256_file(tests_out)},
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "notes": [
            "L2 only dispatched; completion judgement remains with AES ledger + Seat 2 checker.",
            "The work order is a real AES fleet work order whose checker result is in the official direct-CLI envelope.",
            "No new Owner acceptance gate/UAC was created."
        ],
    }
    d_out = L1L2 / "dogfood" / "L2-DOGFOOD-RECEIPT.json"
    C.write_json(d_out, receipt)
    C.write_json(C.EVIDENCE / "T03" / "T03-TASK-RECEIPT.json", receipt)
    C.append_shared_event("T03_DOGFOOD_RESULT", {
        "status": receipt["status"],
        "ok": ok,
        "receipt_sha256": C.sha256_file(d_out),
        "dispatch_id": receipt["dispatch_id"],
        "manual_touch_count": receipt["manual_touch_count"],
        "measured_l2_cli_seconds": receipt["measured_l2_cli_seconds"],
    }, task_id="T03")
    print(json.dumps({
        "ok": ok,
        "status": receipt["status"],
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "failed": [c for c in checks if not c["ok"]],
        "receipt": str(d_out),
        "manual_touch_count": receipt["manual_touch_count"],
        "measured_l2_cli_seconds": receipt["measured_l2_cli_seconds"],
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
