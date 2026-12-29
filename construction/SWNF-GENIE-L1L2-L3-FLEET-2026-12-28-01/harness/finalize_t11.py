#!/usr/bin/env python3
"""Finalize T11 closure seal receipts.

pre : verify closure-condition receipts, append the T11 ledger event, refresh the
      L1 projection, and write evidence/T11/T11-TASK-RECEIPT.json (bound by the
      final seal manifest, so it must run BEFORE seal_remote.py).
post: after the non-force branch push + remote readback + restore drill, write
      seal/POST-PUSH-ATTESTATION.json and seal/T11-FINAL-ATTESTATION.json
      (post-seal artifacts excluded from the manifest).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

L1L2_CLI = C.L1L2_DIR / "l1l2.py"
SEAL = C.CONSTRUCTION / "seal"
OWNER_ACCEPTANCE = "ACCEPTED_BY_OWNER_2026-12-29"
OWNER_ACCEPTANCE_DATE = "2026-12-29"
OWNER_ACCEPTANCE_RECORD = "control/OWNER-ACCEPTANCE-2026-12-29.json"
SEAL_EVENT_TYPE = "T11_FINAL_SEAL_READY_S6_OWNER_ACCEPTED"


def read(p: Path) -> dict[str, Any]:
    return C.read_json(p) if p.is_file() else {}


def run_cmd(argv: list[str], cwd: Path, timeout: float = 180.0) -> dict[str, Any]:
    p = subprocess.run(argv, cwd=str(cwd), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return {"argv": argv, "exit_code": p.returncode,
            "stdout_tail": p.stdout[-3000:], "stderr_tail": p.stderr[-3000:]}


def projection() -> dict[str, Any]:
    proj = run_cmd([sys.executable, "-B", str(L1L2_CLI), "project", "--ledger", str(C.SHARED_LEDGER)], C.AES_ROOT)
    ver = run_cmd([sys.executable, "-B", str(L1L2_CLI), "verify-projection", "--ledger", str(C.SHARED_LEDGER)], C.AES_ROOT)
    try:
        pj, vj = json.loads(proj["stdout_tail"]), json.loads(ver["stdout_tail"])
    except Exception:
        pj, vj = None, None
    return {
        "project_exit": proj["exit_code"], "verify_exit": ver["exit_code"],
        "project_ok": bool(proj["exit_code"] == 0 and isinstance(pj, dict) and pj.get("ok") is True),
        "verify_ok": bool(ver["exit_code"] == 0 and isinstance(vj, dict) and vj.get("ok") is True),
        "expected_core_digest": (vj or {}).get("expected_core_digest"),
        "canonical_ledger_event_count": (vj or {}).get("canonical_ledger_event_count"),
    }


def pre() -> int:
    t07 = read(C.EVIDENCE / "T07" / "T07-TASK-RECEIPT.json")
    t08 = read(C.EVIDENCE / "T08" / "T08-TASK-RECEIPT.json")
    t09 = read(C.EVIDENCE / "T09" / "T09-TASK-RECEIPT.json")
    t10 = read(C.EVIDENCE / "T10" / "T10-TASK-RECEIPT.json")
    t06 = read(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json")
    budget = read(C.CONTROL / "GOAL-BUDGET-CLEARANCE-RECHECK.json")
    accept = read(C.CONTROL / "OWNER-ACCEPTANCE-2026-12-29.json")

    event_type = SEAL_EVENT_TYPE
    ledger_event = None
    if not any(e.get("event_type") == event_type for e in C.own_segment_events()):
        ledger_event = C.append_shared_event(event_type, {
            "t07_status": t07.get("status"),
            "t07_final_round": t07.get("final_supported_round"),
            "t07_final_decision_digest": t07.get("final_supported_decision_digest"),
            "t08_status": t08.get("status"),
            "t09_status": t09.get("status"),
            "t10_status": t10.get("status"),
            "t06_status": t06.get("status"),
            "owner_acceptance": OWNER_ACCEPTANCE,
            "owner_acceptance_date": OWNER_ACCEPTANCE_DATE,
            "note": "Owner 2026-12-29 accepted closure (TEST_ENV_ONLY); T11 pre-seal receipt for the supplemental seal (S6).",
        }, task_id="T11")
    proj = projection()
    seg = C.verify_shared_segment()
    docs = {n: C.file_ref(C.CONSTRUCTION / n) for n in
            ("GOAL.md", "PLAN.md", "TASKS.tsv", "TASK-LIST.md", "HANDOFF.md", "CLOSEOUT.md")}
    checks = [
        {"id": "t07_independent_review_blocking_zero", "ok": bool(
            t07.get("ok") and t07.get("status") == "REVIEWED_BLOCKING_ZERO"
            and t07.get("final_supported_round") == "round-7"
            and t07.get("post_seal_final_review_ref") == "seal/T07-ROUND7-FINAL-REVIEW.json"
        ), "detail": {
            "status": t07.get("status"), "checks": f"{t07.get('checks_passed')}/{t07.get('checks_total')}",
            "final_round": t07.get("final_supported_round"),
            "decision_digest": t07.get("final_supported_decision_digest"),
            "round7": (t07.get("rounds") or {}).get("round-7"),
        }},
        {"id": "t08_residual_append_package_ready_execution_gated", "ok": bool(
            t08.get("ok") and t08.get("status") == "PACKAGE_READY_EXECUTION_GATED_ON_P1_CLEAN_HANDOFF"
        ), "detail": {"status": t08.get("status"), "checks": f"{t08.get('checks_passed')}/{t08.get('checks_total')}"}},
        {"id": "t09_p1_readonly_recheck_loop_has_entries", "ok": bool(
            t09.get("ok") and t09.get("status") == "RECHECK_LOOP_EXECUTED_READ_ONLY"
            and (t09.get("entry_count") or 0) >= 4
        ), "detail": {"status": t09.get("status"), "entry_count": t09.get("entry_count"),
                      "latest_checked_at_utc": t09.get("latest_checked_at_utc"),
                      "latest_p1_clean": t09.get("latest_p1_clean")}},
        {"id": "t10_public_repo_pushed_and_readback_verified", "ok": bool(
            t10.get("ok") and t10.get("status") == "PUBLIC_REPO_PUSHED_AND_READBACK_VERIFIED"
        ), "detail": {"status": t10.get("status"), "checks": f"{t10.get('checks_passed')}/{t10.get('checks_total')}"}},
        {"id": "t06_closeout_receipt_ok", "ok": bool(t06.get("ok")),
         "detail": {"status": t06.get("status"), "checks": f"{t06.get('checks_passed')}/{t06.get('checks_total')}",
                    "sha256": C.sha256_file(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json") if (C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json").is_file() else None}},
        {"id": "closing_docs_present", "ok": all(v["sha256"] for v in docs.values()),
         "detail": {k: v["sha256"] for k, v in docs.items()}},
        {"id": "p1_gate_truthfully_open_not_a_stop_reason", "ok": bool(
            t09.get("latest_p1_clean") is False and t06.get("p1_clean_delta_basis_confirmed") is False
        ), "detail": {
            "latest_p1_holds": t09.get("latest_p1_holds"),
            "latest_observed_subject": t09.get("latest_observed_subject"),
            "t08_append_status": t06.get("global_residual_append_status"),
            "note": "P1 HOLD is loop input; T08 package ready; global residual append 0 emitted; not a stop reason.",
        }},
        {"id": "ledger_segment_chain_valid_and_projection_current", "ok": bool(seg.get("ok") and proj["project_ok"] and proj["verify_ok"]),
         "detail": {"segment_event_count": seg.get("segment_event_count"), "head_digest": seg.get("head_digest"),
                    "projection": proj}},
        {"id": "owner_budget_correction_recorded_no_budget_fields", "ok": bool(
            budget.get("schema") == "SWNF_GOAL_BUDGET_CLEARANCE_RECHECK_V1"
            and budget.get("codex_goal_observed", {}).get("tokenBudget_present") is False
        ), "detail": {"recheck_ref": "control/GOAL-BUDGET-CLEARANCE-RECHECK.json",
                      "tokenBudget_present": budget.get("codex_goal_observed", {}).get("tokenBudget_present"),
                      "remainingTokens": budget.get("codex_goal_observed", {}).get("remainingTokens")}},
        {"id": "claim_ceiling_test_env_only_owner_acceptance_recorded", "ok": bool(
            accept.get("schema") == "SWNF_OWNER_ACCEPTANCE_V1"
            and (accept.get("owner_acceptance") or {}).get("current") == OWNER_ACCEPTANCE
            and (accept.get("owner_acceptance") or {}).get("accepted_date") == OWNER_ACCEPTANCE_DATE
            and accept.get("claim_ceiling") == C.CLAIM_CEILING
        ), "detail": {"claim_ceiling": C.CLAIM_CEILING, "owner_acceptance": OWNER_ACCEPTANCE,
                      "owner_acceptance_date": OWNER_ACCEPTANCE_DATE,
                      "record": OWNER_ACCEPTANCE_RECORD}},
    ]
    passed = sum(1 for c in checks if c["ok"])
    receipt = {
        "schema": "SWNF_T11_TASK_RECEIPT_V1",
        "task_id": "T11",
        "grade": "S",
        "created_at_utc": C.utc_now(),
        "status": "FINAL_SEAL_READY_PRE_SEAL_CHECKS_GREEN" if passed == len(checks) else "UNVERIFIED",
        "ok": passed == len(checks),
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "ledger_event": {"event_type": event_type,
                         "event_digest": (ledger_event or {}).get("event_digest"),
                         "segment_seq": (ledger_event or {}).get("segment_seq")},
        "projection_verify": proj,
        "seal_alignment": {
            "pre_seal": True,
            "note": "Final non-force seal/push/readback/restore outputs are written after this receipt under seal/ (excluded from the sealed manifest). See seal/SEAL-BUILD-RESULT.json, seal/REMOTE-READBACK.json, seal/RESTORE-DRILL.json, seal/POST-PUSH-ATTESTATION.json and seal/T11-FINAL-ATTESTATION.json.",
        },
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
        "owner_acceptance": OWNER_ACCEPTANCE,
        "owner_acceptance_date": OWNER_ACCEPTANCE_DATE,
        "owner_acceptance_record": OWNER_ACCEPTANCE_RECORD,
        "not_pass_or_closed": True,
        "note": "Pre-supplemental-seal T11 receipt. Owner accepted closure on 2026-12-29 (TEST_ENV_ONLY); the seal outputs that follow prove the supplemental seal.",
    }
    rp = C.EVIDENCE / "T11" / "T11-TASK-RECEIPT.json"
    C.write_json(rp, receipt)
    print(json.dumps({"ok": receipt["ok"], "status": receipt["status"],
                      "checks": f"{passed}/{len(checks)}",
                      "failed": [c["id"] for c in checks if not c["ok"]],
                      "receipt": str(rp)}, ensure_ascii=False, indent=2))
    return 0 if receipt["ok"] else 1


def post() -> int:
    build = read(SEAL / "SEAL-BUILD-RESULT.json")
    rb = read(SEAL / "REMOTE-READBACK.json")
    rd = read(SEAL / "RESTORE-DRILL.json")
    cs = read(SEAL / "CONTENT-SEAL.json")
    scan = read(SEAL / "SECRET-SCAN.json")
    pub = read(SEAL / "PUBLIC-REPO-FINAL-READBACK.json")
    t06 = read(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json")
    t07 = read(C.EVIDENCE / "T07" / "T07-TASK-RECEIPT.json")
    t08 = read(C.EVIDENCE / "T08" / "T08-TASK-RECEIPT.json")
    t09 = read(C.EVIDENCE / "T09" / "T09-TASK-RECEIPT.json")
    t10 = read(C.EVIDENCE / "T10" / "T10-TASK-RECEIPT.json")
    t11 = read(C.EVIDENCE / "T11" / "T11-TASK-RECEIPT.json")
    accept = read(C.CONTROL / "OWNER-ACCEPTANCE-2026-12-29.json")

    chronology = bool(
        t06.get("created_at_utc") and cs.get("created_at_utc")
        and t06["created_at_utc"] <= cs["created_at_utc"]
        and t07.get("created_at_utc", "") <= cs["created_at_utc"]
        and t11.get("created_at_utc", "") <= cs["created_at_utc"]
    )
    manifest_sha = C.sha256_file(SEAL / "REMOTE-MANIFEST.sha256") if (SEAL / "REMOTE-MANIFEST.sha256").is_file() else None
    checks = [
        {"id": "seal_build_ok", "ok": bool(build.get("ok") and all(c.get("ok") for c in build.get("checks", []))),
         "detail": {"checks_passed": sum(1 for c in build.get("checks", []) if c.get("ok")),
                    "checks_total": len(build.get("checks", []))}},
        {"id": "remote_readback_ok_main_unchanged", "ok": bool(rb.get("remote_readback_ok") is True and rb.get("main_unchanged") is True),
         "detail": {"commit": rb.get("content_commit"), "branch": rb.get("branch"),
                    "manifest_entries": rb.get("manifest_entries")}},
        {"id": "restore_drill_ok", "ok": bool(rd.get("ok") is True and all(t.get("ok") for t in rd.get("tests", []))),
         "detail": [{"test": t.get("test"), "tests_ran": t.get("tests_ran"), "ok": t.get("ok")} for t in rd.get("tests", [])]},
        {"id": "manifest_matches_content_seal", "ok": bool(manifest_sha and manifest_sha == cs.get("manifest_sha256")),
         "detail": {"manifest_sha256": manifest_sha, "content_seal_manifest_sha256": cs.get("manifest_sha256")}},
        {"id": "secret_scan_clean", "ok": bool(scan.get("ok") is True and not scan.get("hits")),
         "detail": {"files_scanned": scan.get("files_scanned"), "hits": len(scan.get("hits") or [])}},
        {"id": "chronology_receipts_before_seal_outputs", "ok": chronology,
         "detail": {"t06_created_at_utc": t06.get("created_at_utc"), "t07_created_at_utc": t07.get("created_at_utc"),
                    "t11_created_at_utc": t11.get("created_at_utc"), "seal_created_at_utc": cs.get("created_at_utc")}},
        {"id": "public_final_readback_ok", "ok": bool(pub.get("ok") is True),
         "detail": {"public_commit": pub.get("public_commit"), "public_tree": pub.get("public_tree"),
                    "manifest_entries": (pub.get("manifest_check") or {}).get("manifest_entries")}},
    ]
    post_ok = all(c["ok"] for c in checks)
    post_doc = {
        "schema": "SWNF_T06_POST_PUSH_ATTESTATION_V1",
        "created_at_utc": C.utc_now(),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "not_pass_or_closed": True,
        "owner_acceptance": OWNER_ACCEPTANCE,
        "owner_acceptance_date": OWNER_ACCEPTANCE_DATE,
        "owner_acceptance_record": OWNER_ACCEPTANCE_RECORD,
        "seal_build_ok": build.get("ok"),
        "seal_checks_passed": sum(1 for c in build.get("checks", []) if c.get("ok")),
        "seal_checks_total": len(build.get("checks", [])),
        "remote_readback": {
            "branch": rb.get("branch"), "content_commit": rb.get("content_commit"),
            "content_tree": rb.get("content_tree"), "remote_branch_head": rb.get("remote_branch_head"),
            "base_main_head": rb.get("base_main_head"), "main_head_observed": rb.get("main_head_observed"),
            "main_unchanged": rb.get("main_unchanged"), "manifest_sha256": rb.get("manifest_sha256"),
            "manifest_entries": rb.get("manifest_entries"),
            "local_tree_canonical_sha256": rb.get("local_tree_canonical_sha256"),
            "remote_tree_canonical_sha256": rb.get("remote_tree_canonical_sha256"),
            "remote_readback_ok": rb.get("remote_readback_ok"), "verified_at_utc": rb.get("verified_at_utc"),
        },
        "content_seal": {
            "manifest_sha256": cs.get("manifest_sha256"), "manifest_entries": cs.get("manifest_entries"),
            "tree_canonical_sha256": cs.get("tree_canonical_sha256"), "created_at_utc": cs.get("created_at_utc"),
        },
        "restore_drill": {
            "ok": rd.get("ok"), "manifest_entries": rd.get("manifest_entries"),
            "archive_member_set_matches_manifest": rd.get("archive_member_set_matches_manifest"),
            "tests": [{"test": t.get("test"), "exit_code": t.get("exit_code"),
                       "tests_ran": t.get("tests_ran"), "expected_tests": t.get("expected_tests"),
                       "ok": t.get("ok")} for t in rd.get("tests", [])],
        },
        "t06_receipt": {
            "status": t06.get("status"), "created_at_utc": t06.get("created_at_utc"),
            "checks_passed": t06.get("checks_passed"), "checks_total": t06.get("checks_total"),
            "failed_checks": [c.get("id") for c in t06.get("checks", []) if not c.get("ok")],
            "sha256": C.sha256_file(C.EVIDENCE / "T06" / "T06-TASK-RECEIPT.json"),
        },
        "chronology_check": {"t06_created_before_seal_outputs": chronology},
        "post_seal_checks": checks,
        "post_seal_ok": post_ok,
        "note": "Generated after the final sealed commit and remote readback; stored under seal/ (excluded from remote manifest).",
    }
    C.write_json(SEAL / "POST-PUSH-ATTESTATION.json", post_doc)

    r7 = (t07.get("rounds") or {}).get("round-7") or {}
    attest = {
        "schema": "SWNF_T11_FINAL_ATTESTATION_V1",
        "created_at_utc": C.utc_now(),
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
        "owner_acceptance": OWNER_ACCEPTANCE,
        "owner_acceptance_date": OWNER_ACCEPTANCE_DATE,
        "owner_acceptance_record": OWNER_ACCEPTANCE_RECORD,
        "not_pass_or_closed": True,
        "final_seal": {
            "branch": rb.get("branch"), "commit": rb.get("content_commit"), "tree": rb.get("content_tree"),
            "manifest_sha256": cs.get("manifest_sha256"), "manifest_entries": cs.get("manifest_entries"),
            "tree_canonical_sha256": cs.get("tree_canonical_sha256"),
            "remote_readback_ok": rb.get("remote_readback_ok"), "main_unchanged": rb.get("main_unchanged"),
            "seal_checks_passed": post_doc["seal_checks_passed"], "seal_checks_total": post_doc["seal_checks_total"],
        },
        "restore_drill": post_doc["restore_drill"],
        "closure_conditions": {
            "1_seat2_independent_review": {
                "status": t07.get("status"),
                "final_round": "round-7",
                "round7": {k: r7.get(k) for k in ("round", "envelope_sha256", "status", "model_gate_pass",
                                                  "read_only", "overall_verdict", "blocking_count",
                                                  "major_count", "minor_count", "decision_digest")},
                "round7_summary": "seal/T07-ROUND7-FINAL-REVIEW.json",
                "receipt": "evidence/T07/T07-TASK-RECEIPT.json",
                "history": "round-1..3 blocking/major findings fixed with negative tests; round-4/5/6 SUPPORTED blocking=0 major=0; round-6 minor F-01 (zero-byte artifacts) fixed in seat2_review.py + tests/test_review_subject_zero_byte.py; round-7 SUPPORTED 0/0/0.",
            },
            "2_residual_append_package": {
                "status": t08.get("status"), "executed": False,
                "reason": "P1 clean handoff gate not met",
                "receipt": "evidence/T08/T08-TASK-RECEIPT.json",
                "package": "fleet/l1l2-lite/residual-append/",
            },
            "3_p1_readonly_recheck_loop": {
                "status": t09.get("status"), "entries": t09.get("entry_count"),
                "latest_checked_at_utc": t09.get("latest_checked_at_utc"),
                "latest_p1_clean": t09.get("latest_p1_clean"),
                "latest_observed_subject": t09.get("latest_observed_subject"),
                "log": "evidence/T09/P1-RECHECK-LOG.jsonl",
            },
            "4_public_repo": {
                "url": "https://github.com/shw097-team/SWNF-GENIE",
                "initial_commit": t10.get("checks") and next((c.get("detail", {}).get("commit") for c in t10.get("checks", []) if c.get("id") == "fresh_clone_commit_tree_match"), None),
                "final_public_commit": pub.get("public_commit"),
                "final_public_readback_ok": pub.get("ok"),
                "status": t10.get("status"),
                "receipt": "evidence/T10/T10-TASK-RECEIPT.json",
                "final_readback_receipt": "seal/PUBLIC-REPO-FINAL-READBACK.json",
            },
            "5_final_seal": {
                "status": "EXECUTED_AND_READBACK_VERIFIED" if (build.get("ok") and rb.get("remote_readback_ok")) else "UNVERIFIED",
                "branch": rb.get("branch"), "commit": rb.get("content_commit"),
                "receipt": "seal/SEAL-BUILD-RESULT.json",
            },
        },
        "task_receipts": {
            "T07": t07.get("status"), "T08": t08.get("status"), "T09": t09.get("status"),
            "T10": t10.get("status"), "T11": t11.get("status"),
        },
        "post_seal_checks": checks,
        "open_external_condition": {
            "id": "P1_CLEAN_HANDOFF",
            "current": "HOLD_PARTIAL_CONVERGENCE_DELIVERY; R5 REJECT; Gate A false; delta_ok=false at last recheck",
            "global_residual_append_executed": False,
            "append_package_ready": True,
        },
        "claim_limit": "TEST_ENV_ONLY; no formal qualification, production/public release, L1/L2 bodies, OMP enablement, or tri-track completion claimed. Owner 2026-12-29 accepted the TEST_ENV_ONLY closure; acceptance does not change residuals or claim ceiling.",
    }
    C.write_json(SEAL / "T11-FINAL-ATTESTATION.json", attest)
    addendum = {
        "schema": "SWNF_OWNER_ACCEPTANCE_ADDENDUM_V1",
        "created_at_utc": C.utc_now(),
        "ticket_id": C.COMMISSION_ID,
        "goal_id": C.GOAL_ID,
        "owner_decision_date": OWNER_ACCEPTANCE_DATE,
        "owner_acceptance": OWNER_ACCEPTANCE,
        "accepted_scope": "Owner 2026-12-29 accepted the SWNF GENIE L1~L3 lite closure at TEST_ENV_ONLY; T00–T11 complete, public repo pushed and read back, six residuals tracked per ledger due dates, claim ceiling TEST_ENV_ONLY unchanged.",
        "owner_acceptance_record": OWNER_ACCEPTANCE_RECORD,
        "supersedes_status_tokens": "owner_acceptance=PENDING_OWNER inside receipts/attestations issued before 2026-12-29 remains as sealed history; for current status this acceptance supersedes it (no historical receipt rewritten).",
        "acceptance_record_sha256": C.sha256_file(C.CONTROL / "OWNER-ACCEPTANCE-2026-12-29.json"),
        "seal_supplement": {
            "branch": rb.get("branch"), "commit": rb.get("content_commit"), "tree": rb.get("content_tree"),
            "manifest_sha256": cs.get("manifest_sha256"), "manifest_entries": cs.get("manifest_entries"),
            "tree_canonical_sha256": cs.get("tree_canonical_sha256"),
            "remote_readback_ok": rb.get("remote_readback_ok"), "main_unchanged": rb.get("main_unchanged"),
            "seal_checks_passed": post_doc["seal_checks_passed"], "seal_checks_total": post_doc["seal_checks_total"],
        },
        "public_repo": {
            "url": "https://github.com/shw097-team/SWNF-GENIE",
            "public_commit_last_readback": pub.get("public_commit"),
            "final_readback_ok": pub.get("ok"),
            "readback_receipt": "seal/PUBLIC-REPO-FINAL-READBACK.json",
        },
        "owner_acceptance_record_snapshot": accept,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "formal_qualification": False,
        "production_release": False,
        "note": "Additive Owner-acceptance addendum to the final seal; completion stops here. Owner acceptance is limited to the TEST_ENV_ONLY closure.",
    }
    C.write_json(SEAL / "OWNER-ACCEPTANCE-ADDENDUM.json", addendum)
    print(json.dumps({"post_seal_ok": post_ok, "failed": [c["id"] for c in checks if not c["ok"]],
                      "final_commit": rb.get("content_commit"), "branch": rb.get("branch"),
                      "manifest_sha256": cs.get("manifest_sha256"),
                      "public_final_commit": pub.get("public_commit")}, ensure_ascii=False, indent=2))
    return 0 if post_ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["pre", "post"])
    args = ap.parse_args()
    return pre() if args.phase == "pre" else post()


if __name__ == "__main__":
    raise SystemExit(main())
