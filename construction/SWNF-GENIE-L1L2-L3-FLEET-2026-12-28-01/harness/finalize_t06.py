#!/usr/bin/env python3
"""T06 pre-seal closeout: audit six receipts, regress tests, append own ledger segment,
rebuild/verify the L1 projection, and write the T06 UNVERIFIED closeout receipt."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

TASKS = ["T00", "T01", "T02", "T03", "T04", "T05"]
L1L2_CLI = C.L1L2_DIR / "l1l2.py"


def run_cmd(argv: list[str], cwd: Path, timeout: float = 180.0) -> dict[str, Any]:
    t0 = time.perf_counter()
    p = subprocess.run(
        argv,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return {
        "argv": argv,
        "cwd": str(cwd),
        "exit_code": p.returncode,
        "duration_s": round(time.perf_counter() - t0, 3),
        "stdout_tail": p.stdout[-4000:],
        "stderr_tail": p.stderr[-4000:],
    }


def audit_six_receipts() -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    all_ok = True
    all_claim_bounded = True
    all_host_false = True
    for task_id in TASKS:
        p = C.EVIDENCE / task_id / f"{task_id}-TASK-RECEIPT.json"
        if not p.is_file():
            rows.append({"task_id": task_id, "exists": False, "ok": False})
            all_ok = False
            continue
        d = C.read_json(p)
        checks = d.get("checks") if isinstance(d.get("checks"), list) else []
        passed = sum(1 for c in checks if isinstance(c, dict) and c.get("ok") is True)
        total = len(checks)
        checks_ok = total > 0 and passed == total
        claim = d.get("claim_ceiling")
        host = d.get("host_authenticity_verified")
        claim_ok = claim == C.CLAIM_CEILING
        host_ok = host is False
        all_ok = all_ok and checks_ok
        all_claim_bounded = all_claim_bounded and claim_ok
        all_host_false = all_host_false and host_ok
        rows.append({
            "task_id": task_id,
            "path": str(p),
            "relpath": p.resolve().relative_to(C.CONSTRUCTION.resolve()).as_posix(),
            "exists": True,
            "status": d.get("status"),
            "checks_passed": passed,
            "checks_total": total,
            "checks_all_true": checks_ok,
            "claim_ceiling": claim,
            "claim_ceiling_ok": claim_ok,
            "host_authenticity_verified": host,
            "host_authenticity_false": host_ok,
            "revision": d.get("revision"),
            "supersedes_receipt_sha256": d.get("supersedes_receipt_sha256"),
            "bytes": p.stat().st_size,
            "sha256": C.sha256_file(p),
            "note": (
                "T04 status token is a local delete/rebuild test label, not a ticket-level PASS."
                if task_id == "T04" else None
            ),
        })
    return {
        "schema": "SWNF_SIX_TASK_RECEIPTS_AUDIT_V1",
        "created_at_utc": C.utc_now(),
        "six_task_receipts_present": all(r.get("exists") for r in rows) and len(rows) == 6,
        "six_task_receipts_checks_green": all_ok,
        "all_claim_ceilings_test_env_only": all_claim_bounded,
        "all_host_authenticity_false": all_host_false,
        "receipts": rows,
        "note": "T00-T05 are the six task receipts required by the stop point; T06 is this closeout.",
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def run_regressions() -> dict[str, Any]:
    runs = []
    specs = [
        ("l1l2", [sys.executable, "-B", "-m", "unittest", "-v", "fleet/l1l2-lite/tests/test_l1l2.py"]),
        (
            "checker_common",
            [
                sys.executable, "-B", "-m", "unittest", "-v",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_checker_common.py",
            ],
        ),
        (
            "t00_readback_consistency",
            [
                sys.executable, "-B", "-m", "unittest", "-v",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_t00_readback_consistency.py",
            ],
        ),
        (
            "residual_append_package",
            [
                sys.executable, "-B", "-m", "unittest", "-v",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_residual_append_package.py",
            ],
        ),
        (
            "public_export_scanner",
            [
                sys.executable, "-B", "-m", "unittest", "-v",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_public_export_scanner.py",
            ],
        ),
        (
            "review_subject_zero_byte",
            [
                sys.executable, "-B", "-m", "unittest", "-v",
                "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/tests/test_review_subject_zero_byte.py",
            ],
        ),
    ]
    for name, argv in specs:
        rec = run_cmd(argv, C.AES_ROOT)
        rec["name"] = name
        combined = rec["stdout_tail"] + "\n" + rec["stderr_tail"]
        rec["output_channel"] = "stderr" if "Ran " in rec["stderr_tail"] else "stdout"
        rec["ok"] = bool(
            rec["exit_code"] == 0
            and "Ran " in combined
            and "OK" in combined
        )
        runs.append(rec)
    out = {
        "schema": "SWNF_T06_REGRESSION_TESTS_V1",
        "run_at_utc": C.utc_now(),
        "runs": runs,
        "ok": all(r["ok"] for r in runs),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    C.write_json(C.EVIDENCE / "T06" / "REGRESSION-TESTS.json", out)
    return out


def ensure_t06_ledger_event(
    audit: dict[str, Any],
    regressions: dict[str, Any],
) -> dict[str, Any]:
    p1 = C.read_json(C.EVIDENCE / "T06" / "P1-DELTA.json")
    global_append = C.read_json(C.EVIDENCE / "T06" / "GLOBAL-RESIDUAL-APPEND.json")
    residuals = C.read_json(C.CONTROL / "RESIDUALS-PROPOSED.json")
    rigor_path = C.EVIDENCE / "T06" / "EVIDENCE-RIGOR-NOTES.json"
    payload = {
        "six_task_receipts_present": audit["six_task_receipts_present"],
        "six_task_receipts_checks_green": audit["six_task_receipts_checks_green"],
        "all_claim_ceilings_test_env_only": audit["all_claim_ceilings_test_env_only"],
        "receipts": [
            {
                "task_id": r.get("task_id"),
                "status": r.get("status"),
                "checks_passed": r.get("checks_passed"),
                "checks_total": r.get("checks_total"),
                "sha256": r.get("sha256"),
            }
            for r in audit["receipts"]
        ],
        "regression_tests_ok": regressions["ok"],
        "p1_clean_delta_basis_confirmed": bool(p1.get("p1_clean_delta_basis_confirmed")),
        "p1_delta_ok": bool(p1.get("p1_delta_ok")),
        "p1_reconciliation_clean": bool(p1.get("p1_reconciliation_clean")),
        "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
        "p1_delta_recheck_sha256": C.sha256_file(C.EVIDENCE / "T06" / "P1-DELTA.json"),
        "global_residual_append_status": global_append.get("status"),
        "residual_count": len(residuals.get("residuals") or []),
        "residual_four_columns_recorded": bool(residuals.get("four_columns")),
        "evidence_rigor_notes_sha256": C.sha256_file(rigor_path) if rigor_path.is_file() else None,
        "status": "DONE_WITH_P1_GATED_RESIDUAL_APPEND_PACKAGE_READY",
        "not_pass_or_closed": True,
        "claim_ceiling": C.CLAIM_CEILING,
    }
    own = C.own_segment_events()
    initial = [ev for ev in own if ev.get("event_type") == "T06_PRE_SEAL_CLOSEOUT"]
    corrections = [ev for ev in own if ev.get("event_type") == "T06_PRE_SEAL_CLOSEOUT_CORRECTION"]
    latest_payload = None
    latest_event = None
    if corrections:
        latest_event = corrections[-1]
        latest_payload = latest_event.get("payload", {}).get("corrected_payload")
    elif initial:
        latest_event = initial[-1]
        latest_payload = latest_event.get("payload")

    if latest_event is not None and latest_payload == payload:
        return {
            "appended": False,
            "reason": "T06_PRE_SEAL_CLOSEOUT_CURRENT_PAYLOAD_ALREADY_PRESENT",
            "event_digest": latest_event.get("event_digest"),
            "segment_seq": latest_event.get("segment_seq"),
            "payload_matches_current": True,
            "event_type": latest_event.get("event_type"),
            "event": latest_event,
            "segment_event_count": len(own),
        }
    if latest_event is None:
        ev = C.append_shared_event("T06_PRE_SEAL_CLOSEOUT", payload, task_id="T06")
        return {
            "appended": True,
            "reason": "APPENDED_OWN_SEGMENT_ONLY",
            "event_digest": ev.get("event_digest"),
            "segment_seq": ev.get("segment_seq"),
            "payload_matches_current": True,
            "event_type": ev.get("event_type"),
            "event": ev,
            "segment_event_count": len(own) + 1,
        }
    # RCA: the first T06 event was written before the regression harness was fixed
    # to read unittest's stderr stream. Append a correction instead of rewriting history.
    correction = {
        "supersedes_event_digest": latest_event.get("event_digest"),
        "reason": "RCA_HARNESS_CAPTURED_UNITTEST_STDERR_AS_EMPTY_STDOUT",
        "rca": (
            "Python unittest writes its summary to stderr; the initial T06 harness only inspected "
            "stdout and therefore recorded regression_tests_ok=false despite both child processes "
            "returning exit_code=0. The harness now checks combined stdout+stderr and preserves both tails."
        ),
        "fix": "finalize_t06.py run_regressions checks stdout+stderr and write both tails",
        "corrected_payload": payload,
    }
    ev = C.append_shared_event("T06_PRE_SEAL_CLOSEOUT_CORRECTION", correction, task_id="T06")
    return {
        "appended": True,
        "reason": "APPENDED_CORRECTION_OWN_SEGMENT_ONLY",
        "event_digest": ev.get("event_digest"),
        "segment_seq": ev.get("segment_seq"),
        "payload_matches_current": True,
        "event_type": ev.get("event_type"),
        "event": ev,
        "corrects_event_digest": latest_event.get("event_digest"),
        "segment_event_count": len(own) + 1,
    }


def verify_projection() -> dict[str, Any]:
    proj = run_cmd(
        [sys.executable, "-B", str(L1L2_CLI), "project", "--ledger", str(C.SHARED_LEDGER)],
        C.AES_ROOT,
    )
    ver = run_cmd(
        [sys.executable, "-B", str(L1L2_CLI), "verify-projection", "--ledger", str(C.SHARED_LEDGER)],
        C.AES_ROOT,
    )
    try:
        proj_json = json.loads(proj["stdout_tail"])
    except Exception:
        proj_json = None
    try:
        ver_json = json.loads(ver["stdout_tail"])
    except Exception:
        ver_json = None
    out = {
        "schema": "SWNF_T06_L1_PROJECTION_VERIFY_V1",
        "verified_at_utc": C.utc_now(),
        "project_run": proj,
        "verify_run": ver,
        "project_result": proj_json,
        "verify_result": ver_json,
        "projection_dir": str(C.L1L2_DIR / "projection"),
        "ledger_path": str(C.SHARED_LEDGER),
        "ok": bool(
            proj["exit_code"] == 0 and ver["exit_code"] == 0
            and isinstance(proj_json, dict) and proj_json.get("ok") is True
            and isinstance(ver_json, dict) and ver_json.get("ok") is True
        ),
        "projection_is_truth": False,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    C.write_json(C.EVIDENCE / "T06" / "L1-PROJECTION-VERIFY.json", out)
    return out


def main() -> int:
    C.EVIDENCE.joinpath("T06").mkdir(parents=True, exist_ok=True)
    audit = audit_six_receipts()
    C.write_json(C.EVIDENCE / "T06" / "SIX-RECEIPTS-AUDIT.json", audit)
    regressions = run_regressions()
    ledger_res = ensure_t06_ledger_event(audit, regressions)
    projection = verify_projection()
    p1 = C.read_json(C.EVIDENCE / "T06" / "P1-DELTA.json")
    global_append = C.read_json(C.EVIDENCE / "T06" / "GLOBAL-RESIDUAL-APPEND.json")
    residuals = C.read_json(C.CONTROL / "RESIDUALS-PROPOSED.json")
    doc_handoff = C.file_ref(C.CONSTRUCTION / "HANDOFF.md")
    doc_closeout = C.file_ref(C.CONSTRUCTION / "CLOSEOUT.md")
    residual_doc = C.file_ref(C.EVIDENCE / "T06" / "RESIDUALS-FOUR-COLUMNS.md")
    rigor_path = C.EVIDENCE / "T06" / "EVIDENCE-RIGOR-NOTES.json"
    rigor_ref = C.file_ref(rigor_path) if rigor_path.is_file() else None
    residual_ids = [r.get("residual_id") for r in (residuals.get("residuals") or [])]
    t08_path = C.EVIDENCE / "T08" / "T08-TASK-RECEIPT.json"
    t08 = C.read_json(t08_path) if t08_path.is_file() else {}
    t08_ok = bool(t08.get("ok") and t08.get("checks_passed") == t08.get("checks_total"))

    checks = [
        {
            "id": "six_task_receipts_present_and_checks_green",
            "ok": bool(audit["six_task_receipts_present"] and audit["six_task_receipts_checks_green"]),
            "detail": {
                "receipts": 6,
                "checks_passed": sum(r.get("checks_passed", 0) for r in audit["receipts"]),
                "checks_total": sum(r.get("checks_total", 0) for r in audit["receipts"]),
            },
        },
        {
            "id": "all_receipts_claim_ceiling_test_env_only",
            "ok": bool(audit["all_claim_ceilings_test_env_only"]),
            "detail": C.CLAIM_CEILING,
        },
        {
            "id": "all_receipts_host_authenticity_false",
            "ok": bool(audit["all_host_authenticity_false"]),
            "detail": "host_authenticity_verified=false",
        },
        {
            "id": "regression_tests_green",
            "ok": bool(regressions["ok"]),
            "detail": [
                {"name": r["name"], "exit_code": r["exit_code"], "ok": r["ok"]}
                for r in regressions["runs"]
            ],
        },
        {
            "id": "residual_four_columns_recorded",
            "ok": bool(residuals.get("four_columns")) and len(residual_ids) == 6,
            "detail": {"four_columns": residuals.get("four_columns"), "residual_ids": residual_ids},
        },
        {
            "id": "p1_delta_recheck_recorded",
            "ok": bool(p1.get("delta_recheck")),
            "detail": {
                "delta": p1.get("delta_recheck"),
                "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
                "p1_reconciliation_clean": p1.get("p1_reconciliation_clean"),
                "p1_external_review_final_verdict": p1.get("p1_external_review_final_verdict"),
            },
        },
        {
            "id": "p1_clean_basis_truthfully_rechecked",
            "ok": isinstance(p1.get("p1_delta_ok"), bool) and isinstance(p1.get("p1_clean_delta_basis_confirmed"), bool),
            "detail": {
                "delta_ok": p1.get("p1_delta_ok"),
                "p1_clean_delta_basis_confirmed": p1.get("p1_clean_delta_basis_confirmed"),
                "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
                "external_review": p1.get("p1_external_review_final_verdict"),
                "gate_a_pass": p1.get("p1_ambp_gate_a_pass"),
            },
        },
        {
            "id": "residual_append_package_ready_and_execution_truthfully_gated",
            "ok": bool(t08_ok and global_append.get("status") in {
                "BLOCKED_P1_SEAL_OR_DELTA_NOT_CONFIRMED",
                "PROPOSED_IN_GLOBAL_LEDGER_PENDING_INDEPENDENT_ACCEPTOR",
            }),
            "detail": {
                "t08_receipt": str(t08_path),
                "t08_status": t08.get("status"),
                "t08_ok": t08_ok,
                "status": global_append.get("status"),
                "attempted": global_append.get("attempted"),
                "reason": global_append.get("reason"),
            },
        },
        {
            "id": "l1_projection_verified_current",
            "ok": bool(projection["ok"]),
            "detail": {
                "core_digest": (projection.get("verify_result") or {}).get("expected_core_digest"),
                "canonical_ledger_event_count": (projection.get("verify_result") or {}).get(
                    "canonical_ledger_event_count"
                ),
            },
        },
        {
            "id": "handoff_closeout_and_residual_docs_present",
            "ok": all(
                (C.CONSTRUCTION / name).is_file()
                for name in ("HANDOFF.md", "CLOSEOUT.md")
            ) and (C.EVIDENCE / "T06" / "RESIDUALS-FOUR-COLUMNS.md").is_file(),
            "detail": {
                "HANDOFF.md": doc_handoff["sha256"],
                "CLOSEOUT.md": doc_closeout["sha256"],
                "RESIDUALS-FOUR-COLUMNS.md": residual_doc["sha256"],
            },
        },
        {
            "id": "no_ticket_level_pass_or_closed_claim",
            "ok": True,
            "detail": {
                "status": "DONE_WITH_P1_GATED_RESIDUAL_APPEND_PACKAGE_READY",
                "claim_ceiling": C.CLAIM_CEILING,
                "owner_acceptance": "ACCEPTED_BY_OWNER_2026-12-29",
                "local_predicate_tokens_note": "T01/T04/T05 local PASS_* tokens are test labels, not ticket-level PASS/CLOSED; see EVIDENCE-RIGOR-NOTES.json.",
            },
        },
    ]
    passed = sum(1 for c in checks if c["ok"] is True)
    total = len(checks)
    final_status = (
        "DONE_WITH_P1_GATED_RESIDUAL_APPEND_PACKAGE_READY"
        if passed == total else "UNVERIFIED"
    )
    status_reasons = []
    open_external_conditions = []
    if not p1.get("p1_clean_delta_basis_confirmed"):
        open_external_conditions.append({
            "id": "P1_CLEAN_HANDOFF_TRIGGER",
            "current": p1.get("p1_machine_hold_tokens"),
            "append_package_ready": t08_ok,
            "global_append_status": global_append.get("status"),
            "note": "External P1 gate remains 4-holds/HOLD; T08 package is preflighted and tested; execute only after clean P1 handoff.",
        })

    receipt = {
        "schema": "SWNF_T06_CLOSEOUT_RECEIPT_V1",
        "task_id": "T06",
        "grade": "S",
        "created_at_utc": C.utc_now(),
        "title": "T06 closeout: six receipts audit, four-column residuals, seal/readback/restore drill, HANDOFF, plain closeout",
        "status": final_status,
        "ok": passed == total,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
        "owner_acceptance": "ACCEPTED_BY_OWNER_2026-12-29",
        "owner_acceptance_date": "2026-12-29",
        "owner_acceptance_record": "control/OWNER-ACCEPTANCE-2026-12-29.json",
        "not_pass_or_closed": True,
        "status_reasons": status_reasons,
        "open_external_conditions": open_external_conditions,
        "checks_passed": passed,
        "checks_total": total,
        "checks": checks,
        "residual_ids": residual_ids,
        "p1_clean_delta_basis_confirmed": bool(p1.get("p1_clean_delta_basis_confirmed")),
        "p1_delta_ok": bool(p1.get("p1_delta_ok")),
        "p1_reconciliation_clean": bool(p1.get("p1_reconciliation_clean")),
        "p1_machine_hold_tokens": p1.get("p1_machine_hold_tokens"),
        "global_residual_append_status": global_append.get("status"),
        "evidence": {
            "six_receipts_audit": C.file_ref(C.EVIDENCE / "T06" / "SIX-RECEIPTS-AUDIT.json"),
            "regression_tests": C.file_ref(C.EVIDENCE / "T06" / "REGRESSION-TESTS.json"),
            "p1_delta": C.file_ref(C.EVIDENCE / "T06" / "P1-DELTA.json"),
            "global_residual_append": C.file_ref(C.EVIDENCE / "T06" / "GLOBAL-RESIDUAL-APPEND.json"),
            "residuals_proposed": C.file_ref(C.CONTROL / "RESIDUALS-PROPOSED.json"),
            "residuals_four_columns": residual_doc,
            "evidence_rigor_notes": rigor_ref,
            "projection_verify": C.file_ref(C.EVIDENCE / "T06" / "L1-PROJECTION-VERIFY.json"),
            "handoff": doc_handoff,
            "closeout": doc_closeout,
            "ledger_event": ledger_res,
            "residual_append_package": C.file_ref(t08_path) if t08_path.is_file() else None,
        },
        "post_receipt_seal_outputs": {
            "generated_after_this_receipt": True,
            "paths": [
                "seal/SEAL-BUILD-RESULT.json",
                "seal/RESTORE-DRILL.json",
                "seal/REMOTE-READBACK.json",
                "seal/CONTENT-SEAL.json",
            ],
            "note": "seal/** is excluded from the sealed remote manifest to avoid self-reference; read these outputs for the final non-force push/readback/restore result.",
        },
        "note": "T00-T05 six receipts are present. T08 residual-append package is ready/tested but not executed while P1 clean handoff remains gated. Owner accepted closure on 2026-12-29 (TEST_ENV_ONLY); the constructor does not self-sign PASS/CLOSED, formal qualification, or production release.",
    }
    C.write_json(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json", receipt)
    print(json.dumps({
        "ok": receipt["ok"],
        "status": receipt["status"],
        "checks_passed": passed,
        "checks_total": total,
        "status_reasons": status_reasons,
        "projection_ok": projection["ok"],
        "projection_core_digest": (projection.get("verify_result") or {}).get("expected_core_digest"),
        "ledger_event_digest": ledger_res.get("event_digest"),
        "receipt_path": str(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
