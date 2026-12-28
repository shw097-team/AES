#!/usr/bin/env python3
"""Finalize T01 (Seat 3), T02 (checker definitive) or T05 (OMP trial) task receipts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(C.AES_ROOT.resolve()).as_posix()
    except Exception:
        return str(p)


def finalize_t01() -> tuple[bool, Path, dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    cfg_path = C.EVIDENCE / "T01" / "SEAT3-CONFIG-VALIDATION.json"
    cfg = C.read_json(cfg_path) if cfg_path.is_file() else {}
    chk("seat3_effective_config_validation", cfg.get("ok") is True and cfg.get("checks_passed") == cfg.get("checks_total"),
        {"passed": cfg.get("checks_passed"), "total": cfg.get("checks_total")})
    t6_path = C.EVIDENCE / "T01" / "t6-takeover" / "T6-TAKEOVER-RECEIPT.json"
    t6 = C.read_json(t6_path) if t6_path.is_file() else {}
    t6_env_path = C.EVIDENCE / "T01" / "t6-takeover" / "decision-envelope.json"
    t6_env = C.read_json(t6_env_path) if t6_env_path.is_file() else {}
    chk("t6_takeover_receipt_pass", t6.get("status") == "PASS_BOUNDED_T6_TAKEOVER" and t6.get("model_gate_pass") is True,
        {"status": t6.get("status"), "checks": [t6.get("checks_passed"), t6.get("checks_total")]})
    chk("t6_decision_valid_and_bound",
        t6_env.get("status") == "VALID"
        and (t6_env.get("binding") or {}).get("subject_sha256") == t6.get("subject_sha256")
        and (t6_env.get("binding") or {}).get("standard_sha256") == C.STANDARD_SHA256,
        {"status": t6_env.get("status"), "subject_sha256": t6.get("subject_sha256")})
    chk("t6_controlled_fault_injection_disclosed",
        t6.get("controlled_fault_injection") is True and t6.get("organic_outage") is False,
        {"controlled_fault_injection": t6.get("controlled_fault_injection")})
    standby_path = C.SEAT3_DIR / "standby-policy.json"
    standby = C.read_json(standby_path) if standby_path.is_file() else {}
    chk("standby_rules_present",
        (C.SEAT3_DIR / "STANDBY-RULES.md").is_file()
        and standby.get("routine_dispatch_allowed") is False
        and standby.get("daemon_or_polling") is False
        and standby.get("requires_failure_receipt") is True,
        standby)
    wrapper = C.SEAT3_DIR / "seat3-opencode.ps1"
    wtext = wrapper.read_text(encoding="utf-8") if wrapper.is_file() else ""
    chk("wrapper_one_shot_no_background_daemon",
        wrapper.is_file()
        and "Register-ScheduledTask" not in wtext
        and "Start-Job" not in wtext
        and "while ($true)" not in wtext,
        {"wrapper": str(wrapper)})
    chk("seat3_vendor_pinned",
        (C.SEAT3_DIR / "vendor" / "opencode" / "package.json").is_file()
        and (C.SEAT3_DIR / "vendor" / "opencode" / "package-lock.json").is_file()
        and cfg.get("binary_version") == "1.19.6",
        {"opencode_version": cfg.get("binary_version")})
    # T6 brief is allowed to differ from Seat 2 dual-run brief; same-format and subject binding are required.
    chk("t6_same_format_decision_schema", (t6_env.get("decision") or {}).get("schema") == "L3_CHECKER_DECISION_V1",
        (t6_env.get("decision") or {}).get("schema"))

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_TASK_RECEIPT_V1",
        "task_id": "T01",
        "grade": "S",
        "status": "DONE" if ok else "UNVERIFIED",
        "completed_at_utc": C.utc_now(),
        "title": "Third seat seat3-opencode formation: OpenCode pinned build, read-only model gate, standby rules, T6 real takeover trial",
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "evidence": {
            "config_validation": C.file_ref(cfg_path) if cfg_path.is_file() else None,
            "t6_receipt": C.file_ref(t6_path) if t6_path.is_file() else None,
            "t6_envelope": C.file_ref(t6_env_path) if t6_env_path.is_file() else None,
            "standby_policy": C.file_ref(standby_path) if standby_path.is_file() else None,
            "wrapper": C.file_ref(wrapper) if wrapper.is_file() else None,
        },
        "t6_decision_digest": t6_env.get("decision_digest"),
        "t6_subject_sha256": t6.get("subject_sha256"),
        "standby_default": "STANDBY_NO_DISPATCH",
        "trial_pass_does_not_enable_formal_dispatch": True,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out = C.EVIDENCE / "T01" / "T01-TASK-RECEIPT.json"
    C.write_json(out, receipt)
    C.append_shared_event("T01_TASK_RECEIPT", {
        "status": receipt["status"], "ok": ok, "receipt_sha256": C.sha256_file(out),
        "t6_decision_digest": receipt["t6_decision_digest"],
    }, task_id="T01")
    return ok, out, receipt


def finalize_t02() -> tuple[bool, Path, dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    direct_path = C.EVIDENCE / "T02" / "seat2-cli" / "decision-envelope.json"
    orca_path = C.EVIDENCE / "T02" / "seat2-orca" / "decision-envelope.json"
    diff_path = C.EVIDENCE / "T02" / "DUAL-RUN-DIFF.json"
    de = C.read_json(direct_path) if direct_path.is_file() else {}
    oe = C.read_json(orca_path) if orca_path.is_file() else {}
    diff = C.read_json(diff_path) if diff_path.is_file() else {}
    chk("direct_cli_envelope_valid", de.get("status") == "VALID" and de.get("route") == "direct_cli",
        {"status": de.get("status"), "errors": de.get("errors")})
    chk("orca_terminal_envelope_valid", oe.get("status") == "VALID" and oe.get("route") == "orca_terminal",
        {"status": oe.get("status"), "errors": oe.get("errors")})
    bd, bo = de.get("binding") or {}, oe.get("binding") or {}
    chk("same_brief_for_both_routes", bd.get("brief_sha256") is not None and bd.get("brief_sha256") == bo.get("brief_sha256"),
        {"direct": bd.get("brief_sha256"), "orca": bo.get("brief_sha256")})
    chk("same_subject_for_both_routes", bd.get("subject_sha256") is not None and bd.get("subject_sha256") == bo.get("subject_sha256"),
        bd.get("subject_sha256"))
    chk("standard_dual_fingerprint_bound", bd.get("standard_version") == C.STANDARD_VERSION
        and bd.get("standard_sha256") == C.STANDARD_SHA256
        and bo.get("standard_sha256") == C.STANDARD_SHA256,
        {"version": bd.get("standard_version"), "sha256": bd.get("standard_sha256")})
    chk("model_hard_gate_both_routes", bd.get("model_gate_pass") is True and bo.get("model_gate_pass") is True,
        {"direct_keys": bd.get("model_usage_keys"), "orca_keys": bo.get("model_usage_keys")})
    chk("read_only_enforced_by_tools_not_prompt",
        (bd.get("read_only_evidence") or {}).get("not_prompt_only") is True
        and (bo.get("read_only_evidence") or {}).get("not_prompt_only") is True
        and (bd.get("read_only_evidence") or {}).get("run_dir_tree_unchanged") is True
        and (bo.get("read_only_evidence") or {}).get("run_dir_tree_unchanged") is True,
        {"direct": bd.get("read_only_evidence"), "orca": bo.get("read_only_evidence")})
    chk("dual_run_diff_recorded",
        diff_path.is_file() and diff.get("schema") == "SWNF_L3_CHECKER_DUAL_RUN_DIFF_V1"
        and diff.get("bindings", {}).get("same_brief_sha256") is True
        and diff.get("bindings", {}).get("same_subject_sha256") is True
        and diff.get("bindings", {}).get("same_standard_sha256") is True,
        {"diff_sha256": C.sha256_file(diff_path) if diff_path.is_file() else None,
         "claim_verdicts_equal": diff.get("claim_verdicts_equal")})
    tmpl = C.L1L2_DIR / "templates" / "CHECKER-BRIEF.template.md"
    ttext = tmpl.read_text(encoding="utf-8") if tmpl.is_file() else ""
    chk("brief_template_has_standard_and_subject_fields",
        "{{STANDARD_VERSION}}" in ttext and "{{STANDARD_SHA256}}" in ttext and "{{SUBJECT_SHA256}}" in ttext,
        {"template": str(tmpl), "sha256": C.sha256_file(tmpl) if tmpl.is_file() else None})
    chk("brief_template_blind_prior_classification_notice",
        "already a prior classification" in ttext and "content is intentionally" in ttext,
        "prior class present / content withheld")
    contract = C.L1L2_DIR / "L3-CHECKER-CONTRACT.md"
    ctext = contract.read_text(encoding="utf-8") if contract.is_file() else ""
    chk("contract_direct_cli_official_orca_presentation",
        "正式路" in ctext and "Orca" in ctext and "呈現／派工台" in ctext and "換版" in ctext,
        {"contract_sha256": C.sha256_file(contract) if contract.is_file() else None})
    # Ledger evidence: decisions and diff events must be present in own segment.
    evs = C.own_segment_events()
    types = [e.get("event_type") for e in evs]
    chk("decisions_and_diff_in_shared_ledger",
        types.count("L3_CHECKER_DECISION") >= 2 and "CHECKER_DUAL_RUN_DIFF" in types,
        {"decision_events": types.count("L3_CHECKER_DECISION"), "diff_event": "CHECKER_DUAL_RUN_DIFF" in types})
    # Ground truth at evaluation time: C1/C3 are supported by the subject excerpt,
    # C2 depends on the live Seat 2 manifest (it was additively resealed upstream
    # during T00 before this checker run).
    manifest_text = (C.SEAT2_DIR / "MANIFEST.sha256").read_text(encoding="utf-8", errors="ignore") \
        if (C.SEAT2_DIR / "MANIFEST.sha256").is_file() else ""
    c2_expected_supported = (
        "first-show-2026-12-28/FOUR-TESTS-RECEIPT.json" in manifest_text
        and "countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json" in manifest_text
    )
    expected_overall = "SUPPORTED" if c2_expected_supported else "FINDINGS_PRESENT"
    chk("verdict_sanity_ground_truth",
        (diff.get("overall", {}) or {}).get("direct") == expected_overall
        and (diff.get("overall", {}) or {}).get("orca") == expected_overall,
        {"expected_overall": expected_overall, "observed": diff.get("overall"),
         "c2_expected_supported": c2_expected_supported})

    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_TASK_RECEIPT_V1",
        "task_id": "T02",
        "grade": "S",
        "status": "DONE" if ok else "UNVERIFIED",
        "completed_at_utc": C.utc_now(),
        "title": "Checker definitive: Seat 2 direct CLI (official) vs Orca terminal (presentation/dispatch desk); same brief/subject dual run; dual-fingerprint brief; read-only and model gates",
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "evidence": {
            "direct_envelope": C.file_ref(direct_path) if direct_path.is_file() else None,
            "orca_envelope": C.file_ref(orca_path) if orca_path.is_file() else None,
            "diff": C.file_ref(diff_path) if diff_path.is_file() else None,
            "brief_template": C.file_ref(tmpl) if tmpl.is_file() else None,
            "checker_contract": C.file_ref(contract) if contract.is_file() else None,
        },
        "official_route": "direct_cli",
        "orca_role": "presentation_and_dispatch_only",
        "brief_sha256": bd.get("brief_sha256"),
        "subject_sha256": bd.get("subject_sha256"),
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "direct_decision_digest": de.get("decision_digest"),
        "orca_decision_digest": oe.get("decision_digest"),
        "claim_verdicts_equal": diff.get("claim_verdicts_equal"),
        "same_model_bounded": True,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out = C.EVIDENCE / "T02" / "T02-TASK-RECEIPT.json"
    C.write_json(out, receipt)
    C.append_shared_event("T02_TASK_RECEIPT", {
        "status": receipt["status"], "ok": ok, "receipt_sha256": C.sha256_file(out),
        "direct_decision_digest": receipt["direct_decision_digest"],
        "orca_decision_digest": receipt["orca_decision_digest"],
    }, task_id="T02")
    return ok, out, receipt


def finalize_t05() -> tuple[bool, Path, dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> None:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})

    omp_path = C.EVIDENCE / "T05" / "OMP-ISOLATED-TRIAL-RECEIPT.json"
    omp = C.read_json(omp_path) if omp_path.is_file() else {}
    chk("omp_isolated_trial_pass_wiring_only", omp.get("status") == "PASS_WIRING_ONLY",
        {"status": omp.get("status"), "failure_reason": omp.get("failure_reason")})
    chk("omp_trial_checks", omp.get("checks_passed") == omp.get("checks_total") and omp.get("checks_total", 0) >= 12,
        {"passed": omp.get("checks_passed"), "total": omp.get("checks_total")})
    chk("omp_pinned_versions", omp.get("omp_version") == "19.8.15" and omp.get("bun_version") == "1.5.0",
        {"omp": omp.get("omp_version"), "bun": omp.get("bun_version")})
    chk("omp_no_go_or_checker_queue", omp.get("go_quota_used") is False and omp.get("checker_queue_used") is False
        and omp.get("external_model_api_called") is False,
        {"go": omp.get("go_quota_used"), "checker": omp.get("checker_queue_used"), "external_model": omp.get("external_model_api_called")})
    chk("omp_handoff_typed_written", bool(omp.get("handoff_sha256")) and (omp.get("mock_tool_steps") or []).count("write") >= 1,
        {"handoff_sha256": omp.get("handoff_sha256"), "steps": omp.get("mock_tool_steps")})
    chk("omp_trial_not_enabled", omp.get("trial_pass_does_not_enable_omp") is True
        and omp.get("formal_l2_use_enabled") is False
        and omp.get("awaiting_owner_authorization_for_l2_scheduler") is True,
        {"enabled": omp.get("formal_l2_use_enabled")})
    chk("omp_scope_limited",
        omp.get("tools_allowlist") == ["read", "write"]
        and omp.get("approval_mode") == "write"
        and omp.get("task_max_concurrency") == 1
        and omp.get("daemon_left_running") is False,
        {"tools": omp.get("tools_allowlist"), "approval": omp.get("approval_mode"), "concurrency": omp.get("task_max_concurrency")})
    ok = all(c["ok"] for c in checks)
    receipt = {
        "schema": "SWNF_TASK_RECEIPT_V1",
        "task_id": "T05",
        "grade": "M",
        "status": "DONE" if ok else "UNVERIFIED",
        "completed_at_utc": C.utc_now(),
        "title": "OMP (Oh My Pi) isolated headless wiring trial: pinned install, fake contract + thin projection, typed HANDOFF, clean process exit, no enablement",
        "checks": checks,
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "evidence": {"omp_trial_receipt": C.file_ref(omp_path) if omp_path.is_file() else None},
        "omp_version": omp.get("omp_version"),
        "bun_version": omp.get("bun_version"),
        "duration_s": omp.get("duration_s"),
        "handoff_sha256": omp.get("handoff_sha256"),
        "trial_pass_does_not_enable_omp": True,
        "formal_l2_use_enabled": False,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
        "residual_if_failed": None if ok else omp.get("failure_reason"),
    }
    out = C.EVIDENCE / "T05" / "T05-TASK-RECEIPT.json"
    C.write_json(out, receipt)
    C.append_shared_event("T05_TASK_RECEIPT", {
        "status": receipt["status"], "ok": ok, "receipt_sha256": C.sha256_file(out),
        "duration_s": receipt["duration_s"],
    }, task_id="T05")
    return ok, out, receipt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True, choices=["T01", "T02", "T05"])
    args = ap.parse_args()
    fn = {"T01": finalize_t01, "T02": finalize_t02, "T05": finalize_t05}[args.task]
    ok, out, receipt = fn()
    print(json.dumps({
        "task": args.task,
        "ok": ok,
        "status": receipt["status"],
        "checks_passed": receipt["checks_passed"],
        "checks_total": receipt["checks_total"],
        "receipt": str(out),
        "failed": [c for c in receipt["checks"] if not c["ok"]],
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
