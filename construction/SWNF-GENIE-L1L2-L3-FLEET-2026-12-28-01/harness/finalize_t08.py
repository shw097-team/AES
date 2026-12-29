#!/usr/bin/env python3
"""Finalize T08 package-readiness receipt (does not claim AES execution while P1 is held)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def main() -> int:
    out = C.EVIDENCE / "T08"
    readiness = C.read_json(out / "PACKAGE-READINESS.json")
    negative = C.read_json(out / "NEGATIVE-TESTS.json")
    blocked = C.read_json(out / "EXECUTE-BLOCKED-CHECK.json")
    preflight = C.read_json(out / "preflight" / "PREFLIGHT-LATEST.json")
    pkg = C.L1L2_DIR / "residual-append"
    checks = [
        {"id": "packet_pinned_and_valid", "ok": bool(readiness["checks"][0]["ok"] and readiness["packet"]["sha256"] == readiness["packet"]["pin_sha256"]), "detail": readiness["packet"]},
        {"id": "six_residuals_four_columns", "ok": bool(readiness["checks"][1]["ok"] and len(preflight["packet_check"]["records"]) == 6), "detail": [r["residual_id"] for r in preflight["packet_check"]["records"]]},
        {"id": "preflight_fail_closed_on_current_p1", "ok": preflight["p1_gate"]["clean"] is False and preflight["status"] == "BLOCKED_P1_NOT_CLEAN", "detail": {"status": preflight["status"], "false_gates": [k for k, v in preflight["p1_gate"]["gates"].items() if not v]}},
        {"id": "execute_blocked_without_aes_write", "ok": bool(blocked["ok"] and blocked["exit_code"] == 2), "detail": {"ledger_unchanged": blocked["ledger_unchanged"]}},
        {"id": "negative_tests_green", "ok": bool(negative["ok"]), "detail": {"exit_code": negative["run"]["exit_code"], "expected": negative["expected_tests"]}},
        {"id": "idempotent_plan_ready", "ok": bool(readiness["checks"][6]["ok"]), "detail": preflight["planned_actions"]},
        {"id": "signer_policy_no_secret_material_logged", "ok": bool(readiness["checks"][7]["ok"]), "detail": preflight["signer"]},
        {"id": "shared_segment_healthy", "ok": bool(preflight["shared_segment_verify"]["ok"]), "detail": preflight["shared_segment_verify"]},
        {"id": "append_package_files_present", "ok": all((pkg / rel).is_file() for rel in ["PACKET.json", "PACKET.sha256", "README.md", "CONTRACT.md", "scripts/p1_gate.py", "scripts/preflight.py", "scripts/append_residuals.py", "scripts/shared_event.py"]), "detail": {"package": "fleet/l1l2-lite/residual-append"}},
        {
            "id": "trigger_policy_documented",
            "ok": bool(
                preflight["p1_gate"]["clean"] is False
                and any(
                    x["residual_id"] == "R-FLEET-01"
                    and x["action"] == "RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED"
                    for x in preflight["planned_actions"]
                )
                and sum(1 for x in preflight["planned_actions"] if x["action"] == "PROPOSE") == 5
            ),
            "detail": "R-FLEET-01 resolved by clean P1; five M proposals execute only when P1 clean and pinned signer supplied",
        },
    ]
    passed = sum(1 for c in checks if c["ok"])
    receipt = {
        "schema": "SWNF_T08_TASK_RECEIPT_V1",
        "task_id": "T08",
        "grade": "S",
        "created_at_utc": C.utc_now(),
        "status": "PACKAGE_READY_EXECUTION_GATED_ON_P1_CLEAN_HANDOFF",
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "packet_ref": C.file_ref(pkg / "PACKET.json"),
        "preflight_ref": C.file_ref(out / "preflight" / "PREFLIGHT-LATEST.json"),
        "readiness_ref": C.file_ref(out / "PACKAGE-READINESS.json"),
        "execution_state": {
            "executed": False,
            "reason": "P1 clean handoff gate is not met; AES residual ledger unchanged",
            "trigger": "P1 clean handoff + pinned event signer key supplied out-of-band",
            "acceptance": "PENDING_INDEPENDENT_ACCEPTOR",
        },
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    rp = out / "T08-TASK-RECEIPT.json"
    C.write_json(rp, receipt)
    ex = [e for e in C.own_segment_events() if e.get("event_type") == "T08_PACKAGE_READY_EXECUTION_GATED"]
    if not ex:
        C.append_shared_event("T08_PACKAGE_READY_EXECUTION_GATED", {
            "receipt_sha256": C.sha256_file(rp),
            "packet_sha256": receipt["packet_ref"]["sha256"],
            "checks_passed": passed,
            "checks_total": len(checks),
            "preflight_status": preflight["status"],
            "executed": False,
            "acceptance": "PENDING_INDEPENDENT_ACCEPTOR",
        }, task_id="T08")
    print(json.dumps({"ok": receipt["ok"], "status": receipt["status"], "checks": f"{passed}/{len(checks)}"}, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
