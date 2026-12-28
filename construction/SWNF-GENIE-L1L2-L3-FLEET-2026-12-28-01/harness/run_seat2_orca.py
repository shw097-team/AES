#!/usr/bin/env python3
"""Run Seat 2 through an Orca-managed terminal and persist a validated envelope.

Orca is used only as presentation/dispatch desk. The actual process is still
the Seat 2 read-only CLI wrapper. The script may start a transient headless
Orca runtime (`orca serve`) and stops it before returning if it started it.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import checker_common as CC  # noqa: E402

ORCA_EXE = Path(r"C:\Users\user\AppData\Local\Programs\orca\resources\bin\orca.exe")
PS_EXE = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
EXEC_SCRIPT = Path(__file__).resolve().parent / "seat2_orca_exec.ps1"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tree_files(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): C.sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def find_key(obj: Any, key: str) -> Any:
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            x = find_key(v, key)
            if x is not None:
                return x
    elif isinstance(obj, list):
        for v in obj:
            x = find_key(v, key)
            if x is not None:
                return x
    return None


def orca_json(args: list[str], timeout: float = 60.0) -> tuple[int, Any, str, str]:
    p = subprocess.run(
        [str(ORCA_EXE)] + args,
        cwd=str(C.AES_ROOT),
        capture_output=True,
        timeout=timeout,
    )
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")
    doc = None
    try:
        doc = json.loads(out)
    except Exception:
        for line in reversed([ln for ln in out.splitlines() if ln.strip()]):
            try:
                doc = json.loads(line)
                break
            except Exception:
                pass
    return p.returncode, doc, out, err


def runtime_reachable(status_doc: Any) -> bool:
    if not isinstance(status_doc, dict):
        return False
    if status_doc.get("ok") is not True:
        return False
    root = status_doc.get("result") if isinstance(status_doc.get("result"), dict) else status_doc
    runtime = root.get("runtime") if isinstance(root, dict) else None
    return isinstance(runtime, dict) and runtime.get("reachable") is True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticket-id", required=True)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--timeout", type=float, default=600.0)
    args = ap.parse_args()
    run_dir = Path(args.run_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    brief = run_dir / "brief.md"
    if not brief.is_file():
        raise SystemExit(f"brief missing: {brief}")
    if not ORCA_EXE.is_file():
        raise SystemExit(f"Orca CLI missing: {ORCA_EXE}")

    # Fresh isolated Claude config for this Orca route.
    # Use a fresh isolated config dir per attempt; avoids Windows long-path rmtree
    # failures on Claude's encoded project cache from an earlier attempt.
    cfg_dir = out_dir / ("claude-config-" + datetime.now(timezone.utc).strftime("%H%M%S%f"))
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
        "settings_sha256": C.sha256_file(cfg_dir / "settings.json"),
    }
    ro_ok = all(ro_checks[k] for k in ("default_mode_plan", "allow_read_only", "deny_write_shell_net_agents"))

    # Seed onboarding/trust flags in this isolated profile (real terminal path).
    onboarding_template = C.SEAT2_DIR / "first-show-2026-12-28" / "claude-profile-orca" / ".claude.json"
    seed: dict[str, Any] = {}
    if onboarding_template.is_file():
        seed = C.read_json(onboarding_template)
    seed["hasCompletedOnboarding"] = True
    seed["hasTrustDialogAccepted"] = True
    seed["bypassPermissionsModeAccepted"] = False
    projects = seed.get("projects") if isinstance(seed.get("projects"), dict) else {}
    for path_key in (str(run_dir), str(run_dir).replace("\\", "/")):
        projects[path_key] = {
            "allowedTools": [],
            "hasTrustDialogAccepted": True,
            "hasClaudeMdExternalIncludesApproved": False,
            "hasClaudeMdExternalIncludesWarningShown": True,
            "mcpServers": {},
            "enabledMcpjsonServers": [],
            "disabledMcpjsonServers": [],
            "contextUris": [],
        }
    seed["projects"] = projects
    C.write_json(cfg_dir / ".claude.json", seed)

    before = tree_files(run_dir)
    server_proc = None
    server_started = False
    terminal_handle = None
    errors: list[str] = []
    orca_artifacts: dict[str, Any] = {}
    rc_status, status_doc, status_out, status_err = orca_json(["status", "--json"])
    reachable = runtime_reachable(status_doc)
    orca_artifacts["status_before"] = status_doc or {"stdout": status_out[-2000:], "stderr": status_err[-2000:], "rc": rc_status}
    if not reachable:
        serve_log = out_dir / "orca-serve.stdout.log"
        serve_err = out_dir / "orca-serve.stderr.log"
        sfo = serve_log.open("wb")
        sfe = serve_err.open("wb")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        server_proc = subprocess.Popen(
            [str(ORCA_EXE), "serve", "--bind", "127.0.0.1", "--refuse-public", "--no-pairing", "--json"],
            cwd=str(C.AES_ROOT),
            stdout=sfo,
            stderr=sfe,
            creationflags=creationflags,
        )
        server_started = True
        deadline = time.time() + 30
        while time.time() < deadline:
            time.sleep(1.0)
            rc2, doc2, _, _ = orca_json(["status", "--json"], timeout=15)
            if runtime_reachable(doc2):
                reachable = True
                orca_artifacts["status_after_start"] = doc2
                break
        if not reachable:
            errors.append("orca_runtime_not_reachable_after_serve_start")

    try:
        if reachable:
            # Use an existing Orca workspace (do not modify the Owner's Orca settings or add workspaces).
            ws_path = r"C:\Users\user\orca\projects\Home"
            ws_selector = f"path:{ws_path}"
            rc_wt, doc_wt, out_wt, err_wt = orca_json(["worktree", "ps", "--json"], timeout=30)
            wts = ((doc_wt or {}).get("result") or {}).get("worktrees") if isinstance(doc_wt, dict) else None
            if isinstance(wts, list) and wts and isinstance(wts[0], dict) and wts[0].get("path"):
                ws_path = str(wts[0]["path"])
                if wts[0].get("worktreeId"):
                    ws_selector = "id:" + str(wts[0]["worktreeId"])
            orca_artifacts["workspace_selector"] = ws_selector
            orca_artifacts["workspace_path"] = ws_path
            cmd = (
                f"Set-Location -LiteralPath '{run_dir}'; "
                f"& '{PS_EXE}' -NoProfile -ExecutionPolicy Bypass -File '{EXEC_SCRIPT}' "
                f"-RunDir '{run_dir}' -OutDir '{out_dir}' -ConfigDir '{cfg_dir}'; exit $LASTEXITCODE"
            )
            rc_c, doc_c, out_c, err_c = orca_json([
                "terminal", "create",
                "--worktree", ws_selector,
                "--title", "seat2-orca-checker",
                "--shell", "powershell.exe",
                "--command", cmd,
                "--json",
            ], timeout=60)
            (out_dir / "orca-terminal-create.json").write_text(out_c, encoding="utf-8")
            (out_dir / "orca-terminal-create.stderr.txt").write_text(err_c, encoding="utf-8")
            orca_artifacts["terminal_create"] = doc_c
            terminal_handle = find_key(doc_c, "handle")
            if rc_c != 0 or not terminal_handle:
                errors.append(f"orca_terminal_create_failed:rc={rc_c}")
            else:
                orca_artifacts["terminal_handle"] = terminal_handle
                rc_w, doc_w, out_w, err_w = orca_json([
                    "terminal", "wait", "--terminal", str(terminal_handle),
                    "--for", "exit", "--timeout-ms", str(int(args.timeout * 1000)), "--json",
                ], timeout=args.timeout + 60)
                (out_dir / "orca-terminal-wait.json").write_text(out_w, encoding="utf-8")
                (out_dir / "orca-terminal-wait.stderr.txt").write_text(err_w, encoding="utf-8")
                orca_artifacts["terminal_wait"] = doc_w
                if rc_w != 0:
                    errors.append(f"orca_terminal_wait_failed:rc={rc_w}")
                # Try to capture presentation readback; ignore if terminal auto-closed.
                rc_r, doc_r, out_r, err_r = orca_json([
                    "terminal", "read", "--terminal", str(terminal_handle), "--limit", "200", "--json",
                ], timeout=30)
                if rc_r == 0 and doc_r is not None:
                    (out_dir / "orca-terminal-read.json").write_text(out_r, encoding="utf-8")
                    orca_artifacts["terminal_read_ok"] = True
                else:
                    (out_dir / "orca-terminal-read.stderr.txt").write_text(err_r, encoding="utf-8")
                    orca_artifacts["terminal_read_ok"] = False
                rc_cl, doc_cl, out_cl, err_cl = orca_json([
                    "terminal", "close", "--terminal", str(terminal_handle), "--json",
                ], timeout=30)
                orca_artifacts["terminal_close"] = {"rc": rc_cl, "doc": doc_cl}
    finally:
        if server_proc is not None:
            try:
                server_proc.terminate()
                try:
                    server_proc.wait(timeout=10)
                except Exception:
                    server_proc.kill()
            except Exception:
                pass
            time.sleep(1.0)
            rc_s, doc_s, out_s, err_s = orca_json(["status", "--json"], timeout=15)
            orca_artifacts["status_after_stop"] = doc_s or {"stdout": out_s[-1000:], "stderr": err_s[-1000:]}
    C.write_json(out_dir / "orca-session.json", {
        "schema": "SWNF_ORCA_SESSION_RECEIPT_V1",
        "server_started_by_ticket": server_started,
        "runtime_reachable_before": runtime_reachable(status_doc),
        "runtime_reachable_after_start": reachable,
        "terminal_handle": terminal_handle,
        "orca_exe": str(ORCA_EXE),
        "orca_artifacts": orca_artifacts,
        "errors": errors,
        "claim_ceiling": C.CLAIM_CEILING,
    })

    stdout_path = out_dir / "stdout.txt"
    stderr_path = out_dir / "stderr.txt"
    exit_path = out_dir / "exit-code.txt"
    exit_code = None
    if exit_path.is_file():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except Exception:
            exit_code = None
    stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.is_file() else ""
    parsed = CC.parse_claude_cli_output(stdout_text) if stdout_text else {
        "outer_ok": False, "outer": None, "parse_errors": ["stdout_missing"],
        "result_text": None, "decision": None, "decision_error": "stdout_missing",
        "model_usage_keys": None,
    }
    outer = parsed.get("outer") or {}
    model_gate, _ = CC.claude_model_gate(parsed)
    parse_ok, parse_errs = CC.parse_ok(parsed) if stdout_text else (False, ["stdout_missing"])
    if exit_code not in (0, None):
        errors.append(f"wrapper_exit_{exit_code}")
    if exit_code is None:
        errors.append("exit_code_missing")
    errors.extend(parse_errs)
    if not ro_ok:
        errors.append("read_only_profile_invariant_failed")
    after = tree_files(run_dir)
    run_dir_unchanged = before == after
    if not run_dir_unchanged:
        errors.append("run_dir_changed_during_checker")

    raw_refs = {
        "stdout_path": str(stdout_path) if stdout_path.is_file() else None,
        "stdout_sha256": C.sha256_file(stdout_path) if stdout_path.is_file() else None,
        "stderr_path": str(stderr_path) if stderr_path.is_file() else None,
        "stderr_sha256": C.sha256_file(stderr_path) if stderr_path.is_file() else None,
        "exit_code": exit_code,
        "cwd": str(run_dir),
        "route_via": "orca-managed terminal (presentation/dispatch desk) executing the Seat 2 read-only CLI wrapper",
        "orca_terminal_handle": terminal_handle,
        "claude_outer_is_error": outer.get("is_error"),
        "claude_subtype": outer.get("subtype"),
        "claude_num_turns": outer.get("num_turns"),
        "claude_duration_ms": outer.get("duration_ms"),
        "claude_total_cost_usd": outer.get("total_cost_usd"),
        "claude_usage": outer.get("usage"),
        "claude_model_usage_keys": parsed.get("model_usage_keys"),
    }
    read_only_evidence = {
        "mode": "Orca terminal dispatched command uses claude-seat2.ps1 -ReadOnly --tools Read,Glob,Grep + profile defaultMode=plan",
        "profile_checks": ro_checks,
        "run_dir_tree_unchanged": run_dir_unchanged,
        "run_dir_file_count_before": len(before),
        "run_dir_file_count_after": len(after),
        "not_prompt_only": True,
        "orca_role": "presentation_and_dispatch_only",
    }
    env = CC.build_envelope(
        ticket_id=args.ticket_id,
        seat_id="seat2-claude-code",
        route="orca_terminal",
        decision=parsed.get("decision"),
        parse_result=parsed,
        brief_sha256=C.sha256_file(brief),
        model_usage_keys=parsed.get("model_usage_keys"),
        model_gate_pass=model_gate,
        read_only_evidence=read_only_evidence,
        raw_refs=raw_refs,
        extra_errors=errors,
    )
    env_path = out_dir / "decision-envelope.json"
    C.write_json(env_path, env)
    if isinstance(parsed.get("decision"), dict):
        C.write_json(out_dir / "decision.json", parsed["decision"])
    C.append_shared_event("L3_CHECKER_DECISION", {
        "ticket_id": args.ticket_id,
        "seat_id": "seat2-claude-code",
        "route": "orca_terminal",
        "status": env["status"],
        "decision_digest": env["decision_digest"],
        "envelope_sha256": C.sha256_file(env_path),
        "model_gate_pass": model_gate,
        "subject_sha256": env["binding"]["subject_sha256"],
        "standard_sha256": env["binding"]["standard_sha256"],
        "orca_terminal_handle": terminal_handle,
    }, task_id="T02")
    print(json.dumps({
        "status": env["status"],
        "errors": env["errors"],
        "decision_digest": env["decision_digest"],
        "envelope": str(env_path),
        "model_gate_pass": model_gate,
        "overall_verdict": (parsed.get("decision") or {}).get("overall_verdict") if isinstance(parsed.get("decision"), dict) else None,
        "orca_terminal_handle": terminal_handle,
    }, ensure_ascii=False, indent=2))
    return 0 if env["status"] == "VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main())
