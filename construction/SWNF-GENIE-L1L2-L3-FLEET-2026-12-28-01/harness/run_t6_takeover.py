#!/usr/bin/env python3
"""T01/T6: third-seat OpenCode real takeover trial under a recorded controlled fault.

Seat 2 direct wrapper is first made to fail closed with a missing isolated
profile (controlled fault injection, not an organic outage). A takeover trigger
is validated, then Seat 3 runs the same subject in the common checker schema and
its decision is validated and persisted with subject + standard fingerprints.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import checker_common as CC  # noqa: E402
import render_brief  # noqa: E402

SEAT3_WRAPPER = C.SEAT3_DIR / "seat3-opencode.ps1"
SEAT2_WRAPPER = C.SEAT2_DIR / "claude" / "claude-seat2.ps1"
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"


def tree_files(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): C.sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket-id", default="WO-AES-L3-CHECK-001")
    ap.add_argument("--evidence-dir", default=str(C.EVIDENCE / "T01" / "t6-takeover"))
    ap.add_argument("--timeout", type=float, default=600.0)
    args = ap.parse_args()
    ev_root = Path(args.evidence_dir).resolve()
    ev_root.mkdir(parents=True, exist_ok=True)
    run_dir = ev_root / "run"
    out_dir = ev_root / "out"
    if out_dir.exists():
        import shutil
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []

    def chk(cid: str, ok: bool, detail: Any) -> bool:
        checks.append({"id": cid, "ok": bool(ok), "detail": detail})
        return bool(ok)

    expected = CC.expected_binding(args.ticket_id, "seat3-opencode")
    ticket_id = args.ticket_id
    brief_rec = render_brief.render(ticket_id, "seat3-opencode", "opencode_takeover", run_dir)
    brief = run_dir / "brief.md"
    chk("brief_rendered", C.sha256_file(brief) == brief_rec["brief_sha256"], brief_rec["brief_sha256"])

    # Controlled fault injection: run Seat 2 with a genuinely missing isolated profile.
    (ev_root / "fault-injection").mkdir(parents=True, exist_ok=True)
    empty_cfg = ev_root / "fault-injection" / "empty-claude-config"
    if empty_cfg.exists():
        import shutil
        shutil.rmtree(empty_cfg)
    empty_cfg.mkdir(parents=True, exist_ok=True)
    fault = C.run_process(
        [PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SEAT2_WRAPPER),
         "-ReadOnly", "-ConfigDir", str(empty_cfg), "--version"],
        cwd=ev_root / "fault-injection",
        evidence_dir=ev_root / "fault-injection",
        stdout_name="fault.stdout.txt",
        stderr_name="fault.stderr.txt",
        timeout=60,
    )
    fault_receipt = {
        "schema": "SWNF_SEAT3_TAKEOVER_FAULT_INJECTION_RECEIPT_V1",
        "controlled_fault_injection": True,
        "not_an_organic_outage": True,
        "primary_seat": "seat2-claude-code",
        "injection": "seat2 wrapper invoked with an empty isolated ConfigDir (missing settings.json) and --version",
        "exit_code": fault["exit_code"],
        "timed_out": fault["timed_out"],
        "stdout_sha256": fault["stdout_sha256"],
        "stderr_sha256": fault["stderr_sha256"],
        "stderr_excerpt": fault["_stderr"].decode("utf-8", "replace")[-500:],
        "claim_ceiling": C.CLAIM_CEILING,
    }
    fault_path = ev_root / "fault-injection" / "FAULT-INJECTION-RECEIPT.json"
    C.write_json(fault_path, fault_receipt)
    chk("primary_fail_closed_observed", fault["exit_code"] != 0 and not fault["timed_out"],
        {"exit_code": fault["exit_code"], "stderr_excerpt": fault_receipt["stderr_excerpt"]})

    trigger = {
        "schema": "SWNF_SEAT3_TAKEOVER_TRIGGER_V1",
        "ticket_id": ticket_id,
        "subject_sha256": expected["subject_sha256"],
        "primary_seat": "seat2-claude-code",
        "reason_code": "PRIMARY_WRAPPER_EXIT_NONZERO",
        "failure_receipt_ref": str(fault_path),
        "failure_receipt_sha256": C.sha256_file(fault_path),
        "controlled_fault_injection": True,
        "routine_dispatch": False,
        "work_order_ref": str(C.L1L2_DIR / "dogfood" / "WO-AES-L3-CHECK-001.json"),
        "created_at_utc": C.utc_now(),
    }
    trigger_path = ev_root / "T6-TAKEOVER-TRIGGER.json"
    C.write_json(trigger_path, trigger)
    gate_ok = (
        trigger["routine_dispatch"] is False
        and trigger["primary_seat"] in {"seat2-claude-code", "codex-main"}
        and fault["exit_code"] != 0
        and trigger["subject_sha256"] == expected["subject_sha256"]
    )
    chk("standby_gate_allows_only_failure_takeover", gate_ok, {"reason": trigger["reason_code"]})

    # Run the real pinned Seat 3 wrapper.
    before = tree_files(run_dir)
    launch = C.run_process(
        [PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SEAT3_WRAPPER),
         "-RunDir", str(run_dir), "-OutDir", str(out_dir)],
        cwd=C.AES_ROOT,
        evidence_dir=out_dir,
        stdout_name="launcher.stdout.txt",
        stderr_name="launcher.stderr.txt",
        timeout=args.timeout,
    )
    after = tree_files(run_dir)
    run_dir_unchanged = before == after

    stdout_path = out_dir / "opencode.stdout.txt"
    stderr_path = out_dir / "opencode.stderr.txt"
    receipt_path = out_dir / "wrapper-receipt.json"
    stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.is_file() else ""
    stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.is_file() else ""
    wrapper_receipt = C.read_json(receipt_path) if receipt_path.is_file() else {}
    parsed = CC.parse_opencode_json_output(stdout_text) if stdout_text else {
        "events_ok": False, "event_count": 0, "decision": None,
        "decision_error": "stdout_missing", "tokens": {}, "cost": 0.0,
        "error_events": [], "session_ids": [], "event_types": [],
    }
    model_log = CC.parse_model_from_opencode_logs(stderr_text)
    wrapper_gate_ok = (
        wrapper_receipt.get("model_pinned") == C.MODEL_ID
        and wrapper_receipt.get("model_ref") == "opencode-go/deepseek-v4.1-flash"
        and wrapper_receipt.get("agent") == "seat3-readonly"
        and wrapper_receipt.get("exit_code") == 0
    )
    model_gate_pass = bool(model_log.get("ok") and wrapper_gate_ok)
    extra_errors: list[str] = []
    if launch["exit_code"] != 0:
        extra_errors.append(f"launcher_exit_{launch['exit_code']}")
    if launch["timed_out"]:
        extra_errors.append("launcher_timeout")
    if not parsed.get("events_ok"):
        extra_errors.append("opencode_events_not_ok")
    if parsed.get("error_events"):
        extra_errors.append("opencode_error_events_present")
    if parsed.get("decision_error"):
        extra_errors.append("decision_json_missing:" + str(parsed.get("decision_error")))
    if not wrapper_gate_ok:
        extra_errors.append("wrapper_model_agent_gate_failed")
    if not model_log.get("ok"):
        extra_errors.append("opencode_model_log_gate_failed")
    if not run_dir_unchanged:
        extra_errors.append("run_dir_changed_during_seat3_takeover")

    raw_refs = {
        "wrapper_receipt_path": str(receipt_path) if receipt_path.is_file() else None,
        "wrapper_receipt_sha256": C.sha256_file(receipt_path) if receipt_path.is_file() else None,
        "stdout_path": str(stdout_path) if stdout_path.is_file() else None,
        "stdout_sha256": C.sha256_file(stdout_path) if stdout_path.is_file() else None,
        "stderr_path": str(stderr_path) if stderr_path.is_file() else None,
        "stderr_sha256": C.sha256_file(stderr_path) if stderr_path.is_file() else None,
        "launcher_exit_code": launch["exit_code"],
        "launcher_timed_out": launch["timed_out"],
        "opencode_event_count": parsed.get("event_count"),
        "opencode_event_types": parsed.get("event_types"),
        "opencode_session_ids": parsed.get("session_ids"),
        "opencode_tokens": parsed.get("tokens"),
        "opencode_cost": parsed.get("cost"),
        "opencode_error_events_count": len(parsed.get("error_events") or []),
        "model_log": model_log,
        "wrapper_model_pinned": wrapper_receipt.get("model_pinned"),
        "wrapper_model_ref": wrapper_receipt.get("model_ref"),
        "wrapper_agent": wrapper_receipt.get("agent"),
    }
    read_only_evidence = {
        "mode": "seat3-opencode wrapper + OpenCode effective agent seat3-readonly (tools read/glob/grep only; edit/write/bash/apply_patch/task/webfetch/websearch/skill/todowrite denied)",
        "run_dir_tree_unchanged": run_dir_unchanged,
        "run_dir_file_count_before": len(before),
        "run_dir_file_count_after": len(after),
        "validator_receipt": str(C.EVIDENCE / "T01" / "SEAT3-CONFIG-VALIDATION.json"),
        "validator_receipt_exists": (C.EVIDENCE / "T01" / "SEAT3-CONFIG-VALIDATION.json").is_file(),
        "not_prompt_only": True,
        "wrapper_showconfig_or_static_validation": True,
    }
    env = CC.build_envelope(
        ticket_id=ticket_id,
        seat_id="seat3-opencode",
        route="opencode_takeover",
        decision=parsed.get("decision"),
        parse_result={},
        brief_sha256=C.sha256_file(brief),
        model_usage_keys=model_log.get("models") or None,
        model_gate_pass=model_gate_pass,
        read_only_evidence=read_only_evidence,
        raw_refs=raw_refs,
        extra_errors=extra_errors,
    )
    env_path = ev_root / "decision-envelope.json"
    C.write_json(env_path, env)
    if isinstance(parsed.get("decision"), dict):
        C.write_json(ev_root / "decision.json", parsed["decision"])
    C.append_shared_event("L3_CHECKER_DECISION", {
        "ticket_id": ticket_id,
        "seat_id": "seat3-opencode",
        "route": "opencode_takeover",
        "status": env["status"],
        "decision_digest": env["decision_digest"],
        "envelope_sha256": C.sha256_file(env_path),
        "model_gate_pass": model_gate_pass,
        "subject_sha256": env["binding"]["subject_sha256"],
        "standard_sha256": env["binding"]["standard_sha256"],
        "controlled_fault_injection": True,
    }, task_id="T01")

    checks.extend([
        {"id": "seat3_envelope_valid", "ok": env["status"] == "VALID", "detail": env["errors"]},
        {"id": "model_hard_gate_pass", "ok": model_gate_pass, "detail": {"log": model_log, "wrapper": wrapper_gate_ok}},
        {"id": "read_only_run_dir_unchanged", "ok": run_dir_unchanged, "detail": {"before": len(before), "after": len(after)}},
        {"id": "decision_bound_subject_and_standard",
         "ok": env.get("binding", {}).get("subject_sha256") == expected["subject_sha256"]
         and env.get("binding", {}).get("standard_sha256") == expected["standard_sha256"],
         "detail": env.get("binding")},
    ])
    ok = env["status"] == "VALID" and all(c["ok"] for c in checks)
    t6_receipt = {
        "schema": "SWNF_SEAT3_T6_TAKEOVER_TRIAL_RECEIPT_V1",
        "task_id": "T01",
        "ticket_id": ticket_id,
        "created_at_utc": C.utc_now(),
        "status": "PASS_BOUNDED_T6_TAKEOVER" if ok else "FAIL_OR_UNVERIFIED",
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_total": len(checks),
        "checks": checks,
        "duration_s": launch["duration_s"],
        "launch_exit_code": launch["exit_code"],
        "seat_id": "seat3-opencode",
        "model": C.MODEL_ID,
        "model_gate_pass": model_gate_pass,
        "subject_sha256": expected["subject_sha256"],
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "brief_sha256": C.sha256_file(brief),
        "decision_digest": env["decision_digest"],
        "decision_envelope_sha256": C.sha256_file(env_path),
        "trigger_sha256": C.sha256_file(trigger_path),
        "fault_injection_receipt_sha256": C.sha256_file(fault_path),
        "controlled_fault_injection": True,
        "organic_outage": False,
        "standby_rule": "third seat normally idle; only a recorded primary failure triggers a takeover",
        "same_model_bounded": True,
        "trial_pass_does_not_enable_formal_seat3_dispatch": True,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt_path = ev_root / "T6-TAKEOVER-RECEIPT.json"
    C.write_json(receipt_path, t6_receipt)
    seat_receipt = C.SEAT3_DIR / "receipts" / "T6-TAKEOVER-RECEIPT.json"
    C.write_json(seat_receipt, t6_receipt)
    print(json.dumps({
        "status": t6_receipt["status"],
        "ok": ok,
        "checks_passed": t6_receipt["checks_passed"],
        "checks_total": t6_receipt["checks_total"],
        "failed": [c for c in checks if not c["ok"]],
        "envelope": str(env_path),
        "receipt": str(receipt_path),
        "duration_s": launch["duration_s"],
    }, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
