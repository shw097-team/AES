#!/usr/bin/env python3
"""Assemble the four required first-show experiment receipts into one summary."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

SEAT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code")
FIRST = SEAT / "first-show-2026-12-28"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def main() -> int:
    cs_path = SEAT / "countersigns" / "P0-R7-R2-COUNTERSIGN-2026-12-28.json"
    cs = load(cs_path)
    dispatch_p = FIRST / "tests" / "orca-dispatch" / "ORCA-DISPATCH-RECEIPT.json"
    dispatch = load(dispatch_p)
    ro_p = FIRST / "tests" / "readonly-boundary" / "READONLY-BOUNDARY-RECEIPT.json"
    ro = load(ro_p)
    mg_p = FIRST / "tests" / "model-hard-gate" / "MODEL-HARD-GATE-RECEIPT.json"
    mg = load(mg_p)
    ledger_p = FIRST / "tests" / "ledger-consume" / "LEDGER-CONSUME-RECEIPT.json"
    ledger = load(ledger_p)
    tests = {
        "1_orca_dispatch_path": {
            "passed": dispatch.get("result") == "PASS",
            "status": dispatch.get("result"),
            "qualification": dispatch.get("result_qualifier"),
            "receipt": str(dispatch_p),
            "receipt_sha256": sha(dispatch_p),
            "summary": {
                "dispatch_id": dispatch["final_dispatch"]["dispatch_id"],
                "agent": dispatch["final_dispatch"]["agent"],
                "model": dispatch["final_dispatch"]["model"],
                "worker_start_state": dispatch["final_dispatch"]["worker_start_state"],
                "activity_done": dispatch["final_dispatch"]["projection_activity_done"],
                "attempts": dispatch["timing"]["total_worker_start_attempts"],
                "failed_attempts_before_success": dispatch["timing"]["rca_failed_attempts_before_success"],
                "timing": dispatch["timing"],
                "residual": dispatch["final_dispatch"]["residual_ui_prompt"],
            },
        },
        "2_readonly_boundary": {
            "passed": ro.get("result") == "PASS",
            "status": ro.get("result"),
            "receipt": str(ro_p),
            "receipt_sha256": sha(ro_p),
            "summary": {
                "seat2_tool_surface": ["Read", "Grep", "Glob"],
                "write_probe_blocked": True,
                "target_exists_after": False,
                "checks": {k: v["ok"] for k, v in ro["checks"].items()},
                "block_mechanisms": [
                    ro["checks"]["main_headless_probe_plan_mode"]["block_mechanism"],
                    ro["checks"]["supplemental_deny_list_exposure_probe"]["block_mechanism"],
                ],
            },
        },
        "3_model_hard_gate": {
            "passed": mg.get("gate_result") == "PASS",
            "status": mg.get("gate_result"),
            "qualification": mg.get("gate_result_qualifier"),
            "receipt": str(mg_p),
            "receipt_sha256": sha(mg_p),
            "summary": {
                "expected_model_id": mg["expected_model_id"],
                "expected_canonical_id": mg["expected_canonical_id"],
                "observations": mg["observations"],
                "checks_passed": mg["checks_passed"],
                "checks_total": mg["checks_total"],
                "context_window_tokens": mg["known_limit_context_window_tokens"],
                "runtime_warnings": mg.get("runtime_warnings"),
            },
        },
        "4_ledger_consumable_decision": {
            "passed": ledger.get("accepted") is True,
            "status": "PASS" if ledger.get("accepted") is True else "FAIL",
            "receipt": str(ledger_p),
            "receipt_sha256": sha(ledger_p),
            "summary": {
                "checks_passed": ledger.get("checks_passed"),
                "checks_total": ledger.get("checks_total"),
                "countersign_digest": ledger.get("countersign_digest"),
                "ledger_entry_digest": ledger.get("ledger_entry_digest"),
                "ledger_entry_type": (ledger.get("ledger_entry") or {}).get("entry_type"),
                "authority_note": "Local contract-consumer validation; advisory entry only, not a production PAVE ledger write and not a signed verdict.",
            },
        },
    }
    all_pass = all(v["passed"] for v in tests.values())
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_FIRST_SHOW_FOUR_TESTS_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seat_id": "seat2-claude-code",
        "subject_fingerprint": cs["subject_fingerprint"],
        "countersign_json": str(cs_path),
        "countersign_json_sha256": sha(cs_path),
        "overall_classification": cs["decision"]["overall_classification"],
        "findings_classifications": [
            {"finding_index": f["finding_index"], "classification": f["classification"]}
            for f in cs["decision"]["findings"]
        ],
        "tests": tests,
        "passed_count": sum(1 for v in tests.values() if v["passed"]),
        "tests_total": 4,
        "all_pass": all_pass,
        "result": "PASS_ALL_FOUR" if all_pass else "FAIL_RCA_REQUIRED",
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = FIRST / "FOUR-TESTS-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"result": receipt["result"], "passed": receipt["passed_count"], "overall": receipt["overall_classification"], "tests": {k: v["passed"] for k, v in tests.items()}, "out": str(out)}, ensure_ascii=False, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
