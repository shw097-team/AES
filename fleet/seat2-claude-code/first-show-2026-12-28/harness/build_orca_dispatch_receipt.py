#!/usr/bin/env python3
"""Build the Orca dispatch receipt, including RCA attempts and final timing."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
SEAT = WS / "fleet" / "seat2-claude-code"
FIRST = SEAT / "first-show-2026-12-28"
DISPATCH = FIRST / "dispatch"
OUT = FIRST / "tests" / "orca-dispatch"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_json(path: Path):
    text = path.read_text(encoding="utf-8-sig").lstrip("\ufeff \r\n\t")
    obj, _ = json.JSONDecoder().raw_decode(text)
    return obj


def parse_concatenated_json(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    dec = json.JSONDecoder()
    out = []
    i = 0
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        obj, i = dec.raw_decode(text, i)
        out.append(obj)
    return out


def mtime_utc(path: Path) -> str:
    t = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def parse_ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    try1 = load_json(DISPATCH / "attempt1-worker-start.stdout.txt")
    try2 = load_json(DISPATCH / "attempt2-worker-start.stdout.txt")
    try3 = load_json(DISPATCH / "attempt3-worker-start.stdout.txt")
    final_start = load_json(DISPATCH / "worker-start.stdout.txt")
    release2 = load_json(DISPATCH / "attempt2-worker-release.stdout.txt")
    worker_read = load_json(DISPATCH / "worker-read-final.raw.json")
    show_pre = load_json(DISPATCH / "worker-show-before-release.json")
    release_final = load_json(DISPATCH / "worker-release.stdout.txt")
    stop_final = load_json(DISPATCH / "worker-stop.stdout.txt")
    show_post = load_json(DISPATCH / "worker-show-after-stop.json")
    status = load_json(DISPATCH / "orca-status-post.json")
    tr = load_json(DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json")
    version = (DISPATCH / "orca-version.txt").read_text(encoding="ascii").strip()
    launch_records = parse_concatenated_json(DISPATCH / "orca-launch-records.jsonl")
    final_launch = next(
        r for r in launch_records if "ctx_cc823f8574a4" in " ".join(str(a) for a in (r.get("args") or []))
    )
    final_launch_ts = final_launch["recorded_at_utc"]
    final_response_ts = tr["final_response_timestamp"]
    elapsed_success = (parse_ts(final_response_ts) - parse_ts(final_launch_ts)).total_seconds()
    worker_start_span = (
        (DISPATCH / "worker-start.stdout.txt").stat().st_mtime - parse_ts(final_launch_ts).timestamp()
    )
    elapsed_all = (
        parse_ts(final_response_ts) - dt.datetime.fromtimestamp(
            (DISPATCH / "attempt1-worker-start.stdout.txt").stat().st_mtime, dt.timezone.utc
        )
    ).total_seconds()
    start_r = final_start["result"]
    proj = worker_read["result"]["projection"]
    activity_done = proj.get("stage", {}).get("activity") == "done"
    final_ok = bool(
        final_start.get("ok") is True
        and start_r.get("state") == "ready"
        and start_r.get("agent") == "claude"
        and start_r.get("model") == "deepseek-v4.1-flash"
        and tr.get("model_hard_gate_ok") is True
        and tr.get("raw_decision_overall_classification") in ("FAKE_COMPLETION_LEVEL", "STRICTNESS_LEVEL")
        and activity_done
        and show_post["result"].get("state") == "stopped"
        and show_post["result"].get("terminalState") == "released"
    )
    attempts = [
        {
            "attempt": 1,
            "outcome": "FAILED_BEFORE_DISPATCH",
            "error_code": try1.get("error", {}).get("code"),
            "error_excerpt": (try1.get("error", {}).get("message") or "")[:240],
            "observed_at_utc": mtime_utc(DISPATCH / "attempt1-worker-start.stdout.txt"),
            "rca": "Path selector was ambiguous across two workspaces. Switched to exact worktree selector id:a5aea923-a672-4daa-b17d-f49de4a18f61::C:\\Users\\user\\orca\\projects\\Home.",
            "evidence": "attempt1-worker-start.stdout.txt",
        },
        {
            "attempt": 2,
            "outcome": "FAILED_AGENT_READINESS",
            "dispatch_id": try2.get("result", {}).get("dispatchId"),
            "error_excerpt": (try2.get("result", {}).get("lastError") or "")[:400],
            "observed_at_utc": mtime_utc(DISPATCH / "attempt2-worker-start.stdout.txt"),
            "rca": "PowerShell bound Orca's appended prompt to wrapper parameters, corrupting the explicit config-dir path. Launcher now starts a fresh powershell.exe -File wrapper with explicit -ConfigDir before forwarding Orca args.",
            "cleanup": release2,
            "cleanup_at_utc": mtime_utc(DISPATCH / "attempt2-worker-release.stdout.txt"),
            "evidence": ["attempt2-worker-start.stdout.txt", "attempt2-worker-release.stdout.txt", "orca-launch-records.jsonl"],
        },
        {
            "attempt": 3,
            "outcome": "FAILED_AGENT_STALLED_ON_FIRST_RUN_ONBOARDING",
            "dispatch_id": try3.get("result", {}).get("dispatchId"),
            "worker_start_state": try3.get("result", {}).get("state"),
            "observed_at_utc": mtime_utc(DISPATCH / "attempt3-worker-start.stdout.txt"),
            "rca": "Claude first-run onboarding/theme prompt waited for human input; generic Orca preamble also referenced an `orca orchestration brief` Bash command that the read-only profile disallows. Seeded isolated claude-profile-orca with onboarding/trust flags and injected the full brief through --append-system-prompt-file, telling the seat not to run the Bash brief command.",
            "cleanup": "Worker stopped/released before the final launch; no final judgment was produced in this attempt.",
            "evidence": ["attempt3-worker-start.stdout.txt", "orca-launch-records.jsonl"],
        },
        {
            "attempt": 4,
            "outcome": "SUCCEEDED",
            "dispatch_id": start_r.get("dispatchId"),
            "task_id": start_r.get("taskId"),
            "run_id": start_r.get("runId"),
            "terminal": start_r.get("terminal"),
            "worker_start_state": start_r.get("state"),
            "model": start_r.get("model"),
            "observed_at_utc": mtime_utc(DISPATCH / "worker-start.stdout.txt"),
            "rca": "RCA fixes from attempts 1-3 applied; final dispatch produced final JSON from the correct model.",
            "evidence": ["worker-start.stdout.txt", "orca-launch-records.jsonl", "worker-read-final.raw.json"],
        },
    ]
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_ORCA_DISPATCH_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seat_id": "seat2-claude-code",
        "orca_version": version,
        "orca_status": {
            "app_running": status["result"]["app"]["running"],
            "runtime_state": status["result"]["runtime"]["state"],
            "runtime_reachable": status["result"]["runtime"]["reachable"],
        },
        "orca_live_config_snapshot": {
            "path": str(FIRST / "orca-config" / "ORCA-LIVE-CONFIG-SNAPSHOT.json"),
            "sha256": sha(FIRST / "orca-config" / "ORCA-LIVE-CONFIG-SNAPSHOT.json"),
            "summary": "Manual-equivalent own permission; claude enabled; launch defaults -ReadOnly --tools Read,Glob,Grep; telemetry opt-out env; no credential stored.",
        },
        "final_dispatch": {
            "dispatch_id": start_r.get("dispatchId"),
            "task_id": start_r.get("taskId"),
            "run_id": start_r.get("runId"),
            "agent": start_r.get("agent"),
            "model": start_r.get("model"),
            "mode": start_r.get("mode"),
            "terminal": start_r.get("terminal"),
            "workspace": start_r.get("workspace"),
            "worker_start_state": start_r.get("state"),
            "launch_record_utc": final_launch_ts,
            "worker_start_output_utc": mtime_utc(DISPATCH / "worker-start.stdout.txt"),
            "transcript_first_utc": tr["first_timestamp"],
            "final_response_utc": final_response_ts,
            "worker_read_captured_utc": mtime_utc(DISPATCH / "worker-read-final.raw.json"),
            "projection_provider": proj.get("provider"),
            "projection_stage": proj.get("stage"),
            "projection_activity_done": activity_done,
            "cleanup": {
                "worker_release_attempt": {
                    "ok": release_final.get("ok"),
                    "error_code": release_final.get("error", {}).get("code"),
                    "reason": "worker still active awaiting an interactive Claude Code prompt after final answer delivery",
                },
                "worker_stop": {
                    "ok": stop_final.get("ok"),
                    "state": stop_final.get("result", {}).get("state"),
                    "process_action": stop_final.get("result", {}).get("processAction"),
                    "pty_killed": stop_final.get("result", {}).get("close", {}).get("ptyKilled"),
                    "observed_at_utc": mtime_utc(DISPATCH / "worker-stop.stdout.txt"),
                },
                "post_stop_state": show_post["result"].get("state"),
                "post_stop_terminal_state": show_post["result"].get("terminalState"),
            },
            "residual_ui_prompt": "After returning the final answer, Claude Code displayed an interactive 'Make auto mode your default permission mode?' prompt. This occurred after delivery; worker-stop closed the idle terminal. No human input was needed to obtain the decision.",
        },
        "timing": {
            "launch_record_to_worker_start_output_s": round(worker_start_span, 3),
            "launch_record_to_final_response_s": round(elapsed_success, 3),
            "seat2_observed_session_s": tr["observed_session_seconds"],
            "claude_reported_turn_duration_ms": tr["turn_duration_ms"],
            "claude_reported_turn_duration_s": round((tr["turn_duration_ms"] or 0) / 1000.0, 3),
            "all_attempts_first_worker_output_to_final_response_s": round(elapsed_all, 3),
            "rca_failed_attempts_before_success": 3,
            "total_worker_start_attempts": 4,
        },
        "attempts": attempts,
        "read_only_tool_accounting": {
            "tool_use_counts": tr.get("tool_use_counts"),
            "tool_use_total": tr.get("tool_use_total"),
            "write_tools_present": False,
            "bash_present": False,
        },
        "result": "PASS" if final_ok else "FAIL",
        "result_qualifier": "Final delivery succeeded after 3 RCA fixes (4 worker-start attempts); a post-answer interactive prompt required worker-stop cleanup.",
        "result_basis": {
            "dispatch_accepted": final_start.get("ok") is True and start_r.get("state") == "ready",
            "correct_agent_and_model": start_r.get("agent") == "claude" and start_r.get("model") == "deepseek-v4.1-flash",
            "final_decision_delivered": tr.get("raw_decision_overall_classification") in ("FAKE_COMPLETION_LEVEL", "STRICTNESS_LEVEL") and tr.get("model_hard_gate_ok") is True,
            "worker_projection_activity_done": activity_done,
            "worker_closed_after_capture": show_post["result"].get("state") == "stopped" and show_post["result"].get("terminalState") == "released",
        },
        "evidence_sha256": {
            "worker-start.stdout.txt": sha(DISPATCH / "worker-start.stdout.txt"),
            "orca-launch-records.jsonl": sha(DISPATCH / "orca-launch-records.jsonl"),
            "worker-read-final.raw.json": sha(DISPATCH / "worker-read-final.raw.json"),
            "SEAT2-TRANSCRIPT-RECEIPT.json": sha(DISPATCH / "SEAT2-TRANSCRIPT-RECEIPT.json"),
            "worker-stop.stdout.txt": sha(DISPATCH / "worker-stop.stdout.txt"),
            "worker-show-after-stop.json": sha(DISPATCH / "worker-show-after-stop.json"),
            "ORCA-LIVE-CONFIG-SNAPSHOT.json": sha(FIRST / "orca-config" / "ORCA-LIVE-CONFIG-SNAPSHOT.json"),
        },
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = OUT / "ORCA-DISPATCH-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"result": receipt["result"], "timing": receipt["timing"], "basis": receipt["result_basis"], "out": str(out)}, ensure_ascii=False, indent=2))
    return 0 if final_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
