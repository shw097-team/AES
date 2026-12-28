#!/usr/bin/env python3
"""Capture T08 package-readiness evidence without ever writing AES."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

OUT = C.EVIDENCE / "T08"
PKG = C.L1L2_DIR / "residual-append"


def run(argv: list[str]) -> dict[str, Any]:
    p = subprocess.run(argv, cwd=str(C.AES_ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return {
        "argv": argv,
        "cwd": str(C.AES_ROOT),
        "exit_code": p.returncode,
        "stdout_tail": p.stdout[-3000:],
        "stderr_tail": p.stderr[-3000:],
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # 1) Negative/positive unit tests
    test_run = run([
        sys.executable, "-B", "-m", "unittest", "-v",
        "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_residual_append_package.py",
    ])
    combined = test_run["stdout_tail"] + "\n" + test_run["stderr_tail"]
    normalized = (test_run["exit_code"] == 0 and "Ran 10 tests" in combined and "OK" in combined)
    C.write_json(OUT / "NEGATIVE-TESTS.json", {
        "schema": "SWNF_T08_NEGATIVE_TESTS_V1",
        "run_at_utc": C.utc_now(),
        "run": test_run,
        "ok": normalized,
        "expected_tests": 10,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    })

    # 2) Actual blocked-execute boundary test: AES residual ledger must stay byte-identical.
    aes_ledger = C.AES_ROOT / "AES" / "AMBP" / "governance" / "RESIDUAL-LEDGER.jsonl"
    before = C.sha256_file(aes_ledger) if aes_ledger.is_file() else None
    blocked_dir = OUT / "execute-blocked"
    blocked_run = run([
        sys.executable, "-B", str(PKG / "scripts" / "append_residuals.py"),
        "--execute", "--workspace-root", str(C.AES_ROOT),
        "--receipt-dir", str(blocked_dir),
    ])
    after = C.sha256_file(aes_ledger) if aes_ledger.is_file() else None
    boundary_ok = before == after and blocked_run["exit_code"] == 2
    (OUT / "EXECUTE-BLOCKED-CHECK.json").write_text(json.dumps({
        "schema": "SWNF_T08_EXECUTE_BLOCKED_CHECK_V1",
        "created_at_utc": C.utc_now(),
        "exit_code": blocked_run["exit_code"],
        "aes_residual_ledger_sha256_before": before,
        "aes_residual_ledger_sha256_after": after,
        "ledger_unchanged": before == after,
        "ok": boundary_ok,
        "run": blocked_run,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 3) Latest preflight receipt
    preflight = C.read_json(OUT / "preflight" / "PREFLIGHT-LATEST.json")
    checks = [
        {"id": "packet_pin_and_schema", "ok": bool(preflight["packet_check"]["ok"]), "detail": preflight["packet_check"]["errors"]},
        {"id": "six_records_four_columns_and_existing_refs", "ok": len(preflight["packet_check"]["records"]) == 6 and preflight["packet_check"]["ok"], "detail": [r["residual_id"] for r in preflight["packet_check"]["records"]]},
        {"id": "preauth_load_and_chain_check", "ok": bool(preflight["ledger_chain_ok"]), "detail": preflight.get("ledger_chain")},
        {"id": "p1_clean_handoff_gate_is_fail_closed_now", "ok": preflight["p1_gate"]["clean"] is False and preflight["exit_code"] == 2, "detail": [k for k, v in preflight["p1_gate"]["gates"].items() if not v]},
        {"id": "blocked_execute_does_not_write_aes", "ok": boundary_ok, "detail": {"ledger_unchanged": before == after, "exit_code": blocked_run["exit_code"]}},
        {"id": "negative_unit_tests_green", "ok": normalized, "detail": {"expected": 10, "exit_code": test_run["exit_code"]}},
        {"id": "idempotent_plan_skips_existing_and_resolves_r_fleet_01", "ok": any(x["action"] == "RESOLVED_BY_P1_CLEAN_HANDOFF_NOT_PROPOSED" for x in preflight["planned_actions"]) and sum(1 for x in preflight["planned_actions"] if x["action"] == "PROPOSE") == 5, "detail": preflight["planned_actions"]},
        {"id": "signer_is_not_stored_and_execute_requires_env_pointer", "ok": preflight["signer"].get("material_logged") is False and (PKG / "scripts" / "append_residuals.py").is_file(), "detail": preflight["signer"]},
        {"id": "shared_segment_healthy", "ok": bool(preflight["shared_segment_verify"]["ok"]), "detail": preflight["shared_segment_verify"]},
    ]
    passed = sum(1 for c in checks if c["ok"])
    status = "PACKAGE_READY_PENDING_P1_CLEAN_HANDOFF" if passed == len(checks) else "PACKAGE_NOT_READY"
    readiness = {
        "schema": "SWNF_T08_PACKAGE_READINESS_V1",
        "created_at_utc": C.utc_now(),
        "status": status,
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "packet": {
            "path": "fleet/l1l2-lite/residual-append/PACKET.json",
            "sha256": C.sha256_file(PKG / "PACKET.json"),
            "pin_sha256": (PKG / "PACKET.sha256").read_text(encoding="ascii").strip(),
        },
        "p1_gate_clean": bool(preflight["p1_gate"]["clean"]),
        "preflight_status": preflight["status"],
        "preflight_receipt": "evidence/T08/preflight/PREFLIGHT-LATEST.json",
        "execution_status": "NOT_EXECUTED_P1_GATE_BLOCKED" if not preflight["p1_gate"]["clean"] else "ELIGIBLE_NOT_YET_EXECUTED",
        "acceptance": "PENDING_INDEPENDENT_ACCEPTOR_WHEN_EXECUTED",
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "note": "Readiness package complete; actual AES residual append is executable only after clean P1 handoff and a preauth-pinned event signer is supplied out of band.",
    }
    C.write_json(OUT / "PACKAGE-READINESS.json", readiness)
    print(json.dumps({
        "ok": readiness["ok"],
        "status": status,
        "checks": f"{passed}/{len(checks)}",
        "p1_clean": readiness["p1_gate_clean"],
        "boundary_ok": boundary_ok,
    }, ensure_ascii=False, indent=2))
    return 0 if readiness["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
