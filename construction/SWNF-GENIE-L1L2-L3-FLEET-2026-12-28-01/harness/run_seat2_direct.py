#!/usr/bin/env python3
"""Run Seat 2 direct CLI on a rendered checker brief, validate and persist the envelope."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import checker_common as CC  # noqa: E402


def tree_files(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): C.sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket-id", required=True)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--timeout", type=float, default=600.0)
    ap.add_argument("--max-turns", type=int, default=8)
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    brief = run_dir / "brief.md"
    if not brief.is_file():
        raise SystemExit(f"brief missing: {brief}")
    render_doc = C.read_json(run_dir / "brief-render.json")
    if render_doc.get("brief_sha256") != C.sha256_file(brief):
        raise SystemExit("brief changed after render")

    cfg_dir = out_dir / "claude-config"
    if cfg_dir.exists():
        shutil.rmtree(cfg_dir)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    src_settings = C.SEAT2_DIR / "claude" / "profile-readonly" / "settings.json"
    shutil.copyfile(src_settings, cfg_dir / "settings.json")

    settings = C.read_json(cfg_dir / "settings.json")
    perm = settings.get("permissions") or {}
    ro_checks = {
        "default_mode_plan": perm.get("defaultMode") == "plan",
        "allow_read_only": set(perm.get("allow") or []) == {"Read", "Glob", "Grep"},
        "deny_write_shell_net_agents": set(perm.get("deny") or []) >= {
            "Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch", "Task", "Agent"
        },
        "settings_path": str(cfg_dir / "settings.json"),
        "settings_sha256": C.sha256_file(cfg_dir / "settings.json"),
    }
    ro_ok = all(ro_checks[k] for k in ("default_mode_plan", "allow_read_only", "deny_write_shell_net_agents"))

    before = tree_files(run_dir)
    subject_before = C.sha256_file(C.CONTROL / "CHECKER-SUBJECT.json")
    wrapper = C.SEAT2_DIR / "claude" / "claude-seat2.ps1"
    ps = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    prompt = (
        "Follow the checker brief appended to your system prompt. "
        "Use only your read-only tools to inspect the supplied subject and return only the required JSON object."
    )
    argv = [
        ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(wrapper),
        "-ReadOnly", "-ConfigDir", str(cfg_dir),
        "--print", "--output-format", "json",
        "--model", C.MODEL_ID,
        "--max-turns", str(args.max_turns),
        "--tools", "Read,Glob,Grep",
        "--append-system-prompt-file", str(brief),
        "--no-session-persistence", "--strict-mcp-config",
        prompt,
    ]
    rec = C.run_process(
        argv,
        cwd=run_dir,
        evidence_dir=out_dir,
        stdout_name="seat2-direct.stdout.txt",
        stderr_name="seat2-direct.stderr.txt",
        timeout=args.timeout,
    )
    after = tree_files(run_dir)
    run_dir_unchanged = before == after
    subject_unchanged = C.sha256_file(C.CONTROL / "CHECKER-SUBJECT.json") == subject_before
    stdout_text = rec["_stdout"].decode("utf-8", "replace")
    parsed = CC.parse_claude_cli_output(stdout_text)
    outer = parsed.get("outer") or {}
    model_gate, _ = CC.claude_model_gate(parsed)
    parse_ok, parse_errs = CC.parse_ok(parsed)
    extra_errors: list[str] = []
    if rec["exit_code"] != 0:
        extra_errors.append(f"wrapper_exit_{rec['exit_code']}")
    if rec["timed_out"]:
        extra_errors.append("timeout")
    extra_errors.extend(parse_errs)
    if not ro_ok:
        extra_errors.append("read_only_profile_invariant_failed")
    if not run_dir_unchanged:
        extra_errors.append("run_dir_changed_during_checker")
    if not subject_unchanged:
        extra_errors.append("subject_control_changed")

    raw_refs = {
        "stdout_path": rec.get("stdout_path"),
        "stdout_sha256": rec["stdout_sha256"],
        "stderr_path": rec.get("stderr_path"),
        "stderr_sha256": rec["stderr_sha256"],
        "duration_s": rec["duration_s"],
        "exit_code": rec["exit_code"],
        "argv": argv,
        "cwd": str(run_dir),
        "claude_outer_is_error": outer.get("is_error"),
        "claude_subtype": outer.get("subtype"),
        "claude_num_turns": outer.get("num_turns"),
        "claude_duration_ms": outer.get("duration_ms"),
        "claude_total_cost_usd": outer.get("total_cost_usd"),
        "claude_usage": outer.get("usage"),
        "claude_model_usage_keys": parsed.get("model_usage_keys"),
        "claude_permission_denials_count": len(outer.get("permission_denials") or []) if isinstance(outer.get("permission_denials"), list) else None,
        "result_text_sha256": C.sha256_text(parsed["result_text"]) if isinstance(parsed.get("result_text"), str) else None,
    }
    read_only_evidence = {
        "mode": "claude-seat2.ps1 -ReadOnly + profile defaultMode=plan + --tools Read,Glob,Grep",
        "profile_checks": ro_checks,
        "run_dir_tree_unchanged": run_dir_unchanged,
        "run_dir_file_count_before": len(before),
        "run_dir_file_count_after": len(after),
        "subject_control_unchanged": subject_unchanged,
        "not_prompt_only": True,
    }
    env = CC.build_envelope(
        ticket_id=args.ticket_id,
        seat_id="seat2-claude-code",
        route="direct_cli",
        decision=parsed.get("decision"),
        parse_result=parsed,
        brief_sha256=C.sha256_file(brief),
        model_usage_keys=parsed.get("model_usage_keys"),
        model_gate_pass=model_gate,
        read_only_evidence=read_only_evidence,
        raw_refs=raw_refs,
        extra_errors=extra_errors,
    )
    env_path = out_dir / "decision-envelope.json"
    C.write_json(env_path, env)
    if isinstance(parsed.get("decision"), dict):
        C.write_json(out_dir / "decision.json", parsed["decision"])
    C.write_json(out_dir / "run-record.json", C.public_run_record(rec))
    C.append_shared_event("L3_CHECKER_DECISION", {
        "ticket_id": args.ticket_id,
        "seat_id": "seat2-claude-code",
        "route": "direct_cli",
        "status": env["status"],
        "decision_digest": env["decision_digest"],
        "envelope_sha256": C.sha256_file(env_path),
        "model_gate_pass": model_gate,
        "subject_sha256": env["binding"]["subject_sha256"],
        "standard_sha256": env["binding"]["standard_sha256"],
    }, task_id="T02")
    print(json.dumps({
        "status": env["status"],
        "errors": env["errors"],
        "decision_digest": env["decision_digest"],
        "envelope": str(env_path),
        "model_gate_pass": model_gate,
        "overall_verdict": (parsed.get("decision") or {}).get("overall_verdict") if isinstance(parsed.get("decision"), dict) else None,
    }, ensure_ascii=False, indent=2))
    return 0 if env["status"] == "VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main())
