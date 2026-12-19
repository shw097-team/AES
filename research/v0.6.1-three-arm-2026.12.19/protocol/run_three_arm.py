#!/usr/bin/env python3
"""Run isolated CKRS v0.6.1 / v0.5.0 / Native pilot cells.

Credentials are copied from --auth-source into each temporary isolated
CODEX_HOME, never printed or persisted in artifacts, and removed in finally.
The runner never edits product or protocol files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path


ARM_ORDER = ("ckrs061", "ckrs050", "native")
INFRA_MARKERS = (
    "Failed to create unified exec process",
    "provisioning service is unavailable",
    "registered Core process has no package identity",
)
CLI_RE = re.compile(
    r"ckrs\.py[^\r\n]{0,500}?\b("
    r"host-activation-probe|host-receipt-verify|research-bootstrap|"
    r"research-closeout|search-batch|engineering-research|search|"
    r"jit-init|jit-advance-batch|jit-advance|jit-status|brief|"
    r"report-audit|manifest-build|manifest-verify|ledger-summary|"
    r"evidence-verify|evidence-challenge|capabilities|plugins|version"
    r")\b",
    re.IGNORECASE,
)
RETRIEVAL_SUBCOMMANDS = {
    "search", "search-batch", "engineering-research",
    "qmd-search", "kb-search",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def resolve_codex_command(value: str) -> str:
    if value == "codex":
        if os.name == "nt":
            return shutil.which("codex.cmd") or shutil.which("codex") or value
        return shutil.which("codex") or value
    return value


def command_argv(codex_cmd: str, args: list[str]) -> list[str]:
    if codex_cmd.lower().endswith(".py"):
        return [sys.executable, "-B", codex_cmd, *args]
    if os.name == "nt" and codex_cmd.lower().endswith((".cmd", ".bat")):
        cmdline = subprocess.list2cmdline([codex_cmd, *args])
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", cmdline]
    return [codex_cmd, *args]


def run_codex(codex_cmd: str, args: list[str], *, env: dict, cwd: Path,
              stdin_text: str | None = None, timeout: int = 3600) -> dict:
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command_argv(codex_cmd, args),
            cwd=str(cwd), env=env, input=stdin_text, text=True,
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=timeout, check=False,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout or "",
            "stderr": proc.stderr or "",
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": None,
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "timed_out": True,
        }


def minimal_config(*, model: str, provider: str, reasoning: str,
                   catalog: str) -> str:
    cat = catalog.replace("\\", "\\\\")
    return (
        f'model = "{model}"\n'
        f'model_provider = "{provider}"\n'
        f'model_reasoning_effort = "{reasoning}"\n'
        'service_tier = "default"\n'
        f'model_catalog_json = "{cat}"\n\n'
        f'[model_providers.{provider}]\n'
        'name = "Desktop Model Router"\n'
        'base_url = "http://127.0.0.1:10103/v1"\n'
        'wire_api = "responses"\n'
        'requires_openai_auth = true\n'
        'supports_websockets = false\n\n'
        '[features]\n'
        'apps = false\n'
        'js_repl = false\n'
        'prefer_mxc = true\n'
        'windows_sandbox_service = true\n\n'
        '[windows]\n'
        'sandbox = "elevated"\n'
    )


def installed_ckrs_version(home: Path, expected_version: str) -> dict | None:
    cache = home / "plugins" / "cache" / "ckrs-local" / "ckrs"
    if not cache.is_dir():
        return None
    cli = cache / expected_version / "scripts" / "ckrs.py"
    if not cli.is_file():
        return None
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "CODEX_HOME": str(home),
    }
    proc = subprocess.run(
        [sys.executable, "-B", str(cli), "version"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=False, env=env,
    )
    if proc.returncode != 0:
        return {"error": proc.stderr[-500:]}
    try:
        return json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"version JSON invalid: {exc}"}


def install_plugin(home: Path, product: Path, codex_cmd: str,
                   logs_dir: Path, label: str) -> None:
    env = {
        **os.environ,
        "CODEX_HOME": str(home),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    commands = [
        ("marketplace_add", ["plugin", "marketplace", "add", str(product), "--json"]),
        ("plugin_add", ["plugin", "add", "ckrs@ckrs-local", "--json"]),
    ]
    for name, args in commands:
        result = run_codex(
            codex_cmd, args, env=env, cwd=product, timeout=240)
        write_json(logs_dir / f"install_{label}_{name}.json", {
            "label": label,
            "command": name,
            "returncode": result["returncode"],
            "timed_out": result["timed_out"],
            "stdout_sha256": hashlib.sha256(
                result["stdout"].encode("utf-8", "replace")).hexdigest(),
            "stderr_tail": result["stderr"][-1000:],
        })
        if result["returncode"] != 0:
            raise RuntimeError(
                f"official plugin install failed for {label} ({name}): "
                f"rc={result['returncode']} stderr={result['stderr'][-500:]}"
            )


def validate_home(home: Path, arm: str, cfg: dict, codex_cmd: str,
                  logs_dir: Path, label: str,
                  *, model: str, provider: str, reasoning: str,
                  catalog: str, auth_source: Path) -> dict:
    home.mkdir(parents=True, exist_ok=False)
    (home / "config.toml").write_text(
        minimal_config(model=model, provider=provider, reasoning=reasoning,
                       catalog=catalog),
        encoding="utf-8", newline="\n",
    )
    shutil.copyfile(auth_source, home / "auth.json")
    if cfg["kind"] == "ckrs":
        product = Path(cfg["resolved_product"])
        install_plugin(home, product, codex_cmd, logs_dir, label)
        ver = installed_ckrs_version(home, cfg["version"])
        if not ver or ver.get("version") != cfg["version"]:
            raise RuntimeError(
                f"{label}: installed CKRS {cfg['version']} is not present")
        if ver.get("plugin_tree_sha256") != cfg["tree_sha256"]:
            raise RuntimeError(
                f"{label}: installed tree {ver.get('plugin_tree_sha256')} "
                f"!= expected {cfg['tree_sha256']}"
            )
        return {
            "arm": arm,
            "home_ref": home.name,
            "auth_json_present": (home / "auth.json").is_file(),
            "ckrs_absent": False,
            "installed_version": ver.get("version"),
            "installed_tree_sha256": ver.get("plugin_tree_sha256"),
        }
    if (home / "plugins" / "cache" / "ckrs-local").exists():
        raise RuntimeError(f"{label}: Native home contains CKRS cache")
    text = (home / "config.toml").read_text(encoding="utf-8", errors="replace")
    for needle in ("ckrs-local", "ckrs@ckrs-local", "marketplaces.ckrs-local"):
        if needle in text:
            raise RuntimeError(f"{label}: Native config contains {needle!r}")
    return {
        "arm": arm,
        "home_ref": home.name,
        "auth_json_present": True,
        "ckrs_absent": True,
    }


def _extract_command_text(payload: dict) -> str:
    raw = payload.get("arguments")
    if raw is None:
        raw = payload.get("input")
    if raw is None:
        raw = payload.get("params")
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = None
        if isinstance(parsed, dict):
            value = (
                parsed.get("cmd")
                or parsed.get("command")
                or parsed.get("script")
                or parsed.get("input")
            )
            if isinstance(value, list):
                return " ".join(str(v) for v in value)
            if value is not None:
                return str(value)
        return raw
    if isinstance(raw, dict):
        value = (
            raw.get("cmd")
            or raw.get("command")
            or raw.get("script")
            or raw.get("input")
        )
        if isinstance(value, list):
            return " ".join(str(v) for v in value)
        if value is not None:
            return str(value)
    return ""


def _tool_role(name: str) -> str | None:
    low = name.casefold()
    if "goal" in low and any(k in low for k in ("create", "update", "set")):
        return "goal"
    if "plan" in low and ("update" in low or "plan" in low) and "exec" not in low:
        return "plan"
    if "spawn" in low and "agent" in low:
        return "spawn"
    if "wait" in low and "agent" in low:
        return "wait"
    if "close" in low and "agent" in low:
        return "close"
    if "send" in low and "agent" in low:
        return "send"
    return None


def _phase_from_command(command: str) -> str | None:
    low = command.casefold()
    if "host-receipt-verify" not in low:
        return None
    m = re.search(r"--phase(?:\s+|=)(activation|completion)\b", command, re.I)
    return m.group(1).lower() if m else None


def _cli_events(seq_start: int, command: str) -> list[dict]:
    events = []
    for idx, m in enumerate(CLI_RE.finditer(command)):
        sub = m.group(1).lower()
        events.append({
            "seq": seq_start + (idx / 1000.0),
            "type": "cli",
            "subcommand": sub,
            "phase": _phase_from_command(command),
            "command": command[:2000],
        })
    return events


def parse_rollout(path: Path) -> dict:
    first_ts = last_ts = None
    last_total = None
    last_usage = None
    duration_ms = None
    task_complete = False
    session_id = None
    cwd = None
    event_count = 0
    message_count = 0
    tool_call_events = 0
    tool_call_names: dict[str, int] = {}
    ckrs_cli_invocation_count = 0
    ckrs_skill_read_count = 0
    orchestration_tool_call_count = 0
    non_research_atomic_count = 0
    tool_events: list[dict] = []
    outputs: dict[str, str] = {}
    seq = 0
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                obj = json.loads(line)
            except Exception:
                continue
            event_count += 1
            ts = obj.get("timestamp")
            if ts:
                first_ts = first_ts or ts
                last_ts = ts
            typ = obj.get("type")
            payload = obj.get("payload") or {}
            if typ == "session_meta":
                session_id = payload.get("id") or payload.get("session_id")
                cwd = payload.get("cwd")
                continue
            if typ == "event_msg":
                ptype = payload.get("type")
                if ptype == "token_count":
                    info = payload.get("info") or {}
                    usage = info.get("total_token_usage") or {}
                    if isinstance(usage, dict) and "total_tokens" in usage:
                        last_total = int(usage["total_tokens"])
                        last_usage = usage
                elif ptype == "task_complete":
                    task_complete = True
                    value = payload.get("duration_ms")
                    if isinstance(value, (int, float)):
                        duration_ms = float(value)
                continue
            if typ != "response_item":
                continue
            ptype = payload.get("type")
            if ptype in ("message",):
                message_count += 1
                non_research_atomic_count += str(
                    payload.get("content") or "").count("NON_RESEARCH_ATOMIC")
                continue
            if ptype in (
                "function_call_output", "custom_tool_call_output",
                "mcp_tool_call_output",
            ):
                call_id = payload.get("call_id")
                if isinstance(call_id, str):
                    out_text = str(payload.get("output") or "")
                    outputs[call_id] = out_text
                    non_research_atomic_count += out_text.count(
                        "NON_RESEARCH_ATOMIC")
                continue
            if ptype not in ("function_call", "custom_tool_call", "mcp_tool_call"):
                continue
            seq += 1
            tool_call_events += 1
            name = str(payload.get("name") or ptype)
            tool_call_names[name] = tool_call_names.get(name, 0) + 1
            role = _tool_role(name)
            if role:
                orchestration_tool_call_count += 1
            call_id = (
                payload.get("call_id")
                or payload.get("id")
                or payload.get("tool_call_id")
            )
            command = _extract_command_text(payload)
            low_cmd = command.casefold()
            if "skill.md" in low_cmd and "ckrs" in low_cmd:
                ckrs_skill_read_count += 1
            ev = {
                "seq": seq,
                "type": "tool",
                "name": name,
                "role": role,
                "call_id": call_id,
                "command": command[:2000] if command else "",
            }
            # Parse agent id from explicit args when available.
            if role in ("wait", "close", "send"):
                raw_args = (
                    payload.get("arguments")
                    or payload.get("input")
                    or payload.get("params")
                )
                aid = None
                if isinstance(raw_args, str):
                    try:
                        raw_args = json.loads(raw_args)
                    except Exception:
                        pass
                if isinstance(raw_args, dict):
                    aid = (
                        raw_args.get("agent_id")
                        or raw_args.get("id")
                        or raw_args.get("target")
                    )
                    target_list = (
                        raw_args.get("targets")
                        or raw_args.get("agent_ids")
                        or raw_args.get("ids")
                    )
                    if isinstance(target_list, list):
                        ids = [str(v).strip() for v in target_list if str(v).strip()]
                        if ids:
                            ev["agent_ids"] = ids
                    if not aid:
                        values = [
                            v for v in raw_args.values() if isinstance(v, str)
                        ]
                        for value in values:
                            if re.fullmatch(r"[0-9a-f-]{8,}", value, re.I):
                                aid = value
                                break
                if isinstance(aid, str) and aid.strip():
                    ev["agent_id"] = aid.strip()
            tool_events.append(ev)
            cli_events = _cli_events(seq, command) if "ckrs.py" in low_cmd else []
            if cli_events:
                ckrs_cli_invocation_count += len(cli_events)
                tool_events.extend(cli_events)

    # Attach agent ids from spawn outputs to spawn events.
    for ev in tool_events:
        if ev.get("type") != "tool" or ev.get("role") != "spawn":
            continue
        out = outputs.get(str(ev.get("call_id") or ""), "")
        m = re.search(r'"(?:agent_id|id)"\s*:\s*"([^"]+)"', out)
        if m:
            ev["agent_id"] = m.group(1)

    span = None
    if first_ts and last_ts:
        try:
            from datetime import datetime as _dt
            a = _dt.fromisoformat(first_ts.replace("Z", "+00:00"))
            b = _dt.fromisoformat(last_ts.replace("Z", "+00:00"))
            span = round((b - a).total_seconds(), 3)
        except Exception:
            span = None
    activity = round(duration_ms / 1000.0, 3) if duration_ms is not None else span
    return {
        "rollout_ref": path.name,
        "sha256": sha256_file(path),
        "session_id": session_id,
        "cwd": cwd,
        "task_complete": task_complete,
        "event_count": event_count,
        "message_count": message_count,
        "activity_seconds": activity,
        "duration_ms": duration_ms,
        "timestamp_span_seconds": span,
        "total_tokens": last_total,
        "total_token_usage": last_usage,
        "tool_call_events": tool_call_events,
        "tool_call_names": tool_call_names,
        "ckrs_cli_invocation_count": ckrs_cli_invocation_count,
        "ckrs_skill_read_count": ckrs_skill_read_count,
        "non_research_atomic_count": non_research_atomic_count,
        "orchestration_tool_call_count": orchestration_tool_call_count,
        "orchestration_events": sorted(
            tool_events, key=lambda e: (e.get("seq", 0), e.get("type", ""))
        ),
    }


def list_rollouts(home: Path) -> set[Path]:
    root = home / "sessions"
    if not root.is_dir():
        return set()
    return set(root.rglob("rollout-*.jsonl"))


def stdout_thread_id(path: Path) -> str | None:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for _ in range(8):
                line = fh.readline()
                if not line:
                    break
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if obj.get("type") == "thread.started" and obj.get("thread_id"):
                    return str(obj["thread_id"])
    except OSError:
        pass
    return None


def copy_delivery(work: Path, dest: Path,
                  seed_manifest: dict[str, str] | None = None
                  ) -> tuple[list[str], list[str]]:
    copied: list[str] = []
    seed_mutated: list[str] = []
    if not work.is_dir():
        return copied, seed_mutated
    for path in sorted(work.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(work)
        if "__pycache__" in rel.parts:
            continue
        rel_posix = rel.as_posix()
        if seed_manifest and rel_posix in seed_manifest:
            if sha256_file(path) == seed_manifest[rel_posix]:
                continue
            seed_mutated.append(rel_posix)
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied.append(rel_posix)
    return copied, seed_mutated


def run_cell(spec: dict, *, prompt: str, codex_cmd: str, timeout: int,
             expected: dict) -> dict:
    cell_dir = Path(spec["cell_dir"])
    work = cell_dir / "work"
    tmp = cell_dir / "tmp"
    raw = cell_dir / "raw"
    work.mkdir(parents=True, exist_ok=True)
    tmp.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    seed_dir = Path(spec["seed_dir"])
    shutil.copytree(seed_dir, work, dirs_exist_ok=True)
    seed_manifest = {
        p.relative_to(seed_dir).as_posix(): sha256_file(p)
        for p in sorted(seed_dir.rglob("*")) if p.is_file()
    }
    home = Path(spec["home"])
    before = list_rollouts(home)
    env = {
        **os.environ,
        "CODEX_HOME": str(home),
        "TEMP": str(tmp),
        "TMP": str(tmp),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    last_message = cell_dir / "last-message.txt"
    args = [
        "exec", "-C", str(work), "--skip-git-repo-check",
        "--json", "--color", "never", "--approve-for-me",
        "-o", str(last_message), "-",
    ]
    result = run_codex(
        codex_cmd, args, env=env, cwd=work,
        stdin_text=prompt, timeout=timeout,
    )
    (raw / "stdout.jsonl").write_text(result["stdout"], encoding="utf-8")
    (raw / "stderr.txt").write_text(result["stderr"], encoding="utf-8")
    stdout_text = result["stdout"]
    infra_counts = {m: stdout_text.count(m) for m in INFRA_MARKERS}
    after = list_rollouts(home)
    new_rollouts = sorted(after - before)
    rollout_metrics = [parse_rollout(p) for p in new_rollouts]
    main_rollout = None
    thread_id = stdout_thread_id(raw / "stdout.jsonl")
    if rollout_metrics:
        if thread_id:
            exact = [r for r in rollout_metrics if r.get("session_id") == thread_id]
            if exact:
                main_rollout = exact[0]
        if main_rollout is None:
            work_ref = os.path.normcase(str(work.resolve()))
            matching = [
                r for r in rollout_metrics
                if r.get("cwd") and os.path.normcase(
                    str(Path(r["cwd"]).resolve())) == work_ref
            ]
            pool = matching or rollout_metrics
            main_rollout = max(
                pool, key=lambda r: r.get("total_tokens") or 0)
    delivery = cell_dir / "delivery"
    delivery.mkdir(parents=True, exist_ok=True)
    copied, seed_mutated = copy_delivery(work, delivery, seed_manifest)
    complete = bool(
        main_rollout and main_rollout.get("task_complete")
        and main_rollout.get("total_tokens") is not None
    )
    cell = {
        "cell_id": spec["cell_id"],
        "task_id": spec["task_id"],
        "arm": spec["arm"],
        "repeat": spec["repeat"],
        "home_ref": home.name,
        "expected": expected,
        "exit_code": result["returncode"],
        "timed_out": result["timed_out"],
        "elapsed_seconds": result["elapsed_seconds"],
        "last_message_present": last_message.is_file(),
        "delivery_files": copied,
        "seed_files": len(seed_manifest),
        "seed_mutated": seed_mutated,
        "stdout_sha256": sha256_file(raw / "stdout.jsonl"),
        "stderr_sha256": sha256_file(raw / "stderr.txt"),
        "infrastructure_error_counts": infra_counts,
        "infrastructure_errors": sum(infra_counts.values()),
        "new_rollouts": rollout_metrics,
        "main_rollout": main_rollout,
        "stdout_thread_id": thread_id,
        "aggregate_total_tokens": sum(
            int(r.get("total_tokens") or 0) for r in rollout_metrics),
        "aggregate_rollout_count": len(rollout_metrics),
        "tool_call_events": sum(
            int(r.get("tool_call_events") or 0) for r in rollout_metrics),
        "tool_call_names": {
            name: sum(
                int((r.get("tool_call_names") or {}).get(name, 0))
                for r in rollout_metrics
            )
            for name in sorted({
                n for r in rollout_metrics
                for n in (r.get("tool_call_names") or {})
            })
        },
        "ckrs_cli_invocation_count": sum(
            int(r.get("ckrs_cli_invocation_count") or 0)
            for r in rollout_metrics),
        "ckrs_skill_read_count": sum(
            int(r.get("ckrs_skill_read_count") or 0)
            for r in rollout_metrics),
        "non_research_atomic_count": sum(
            int(r.get("non_research_atomic_count") or 0)
            for r in rollout_metrics),
        "orchestration_tool_call_count": sum(
            int(r.get("orchestration_tool_call_count") or 0)
            for r in rollout_metrics),
        "main_orchestration_events": (
            main_rollout.get("orchestration_events") or []
            if main_rollout else []
        ),
        "valid": bool(
            result["returncode"] == 0 and not result["timed_out"]
            and complete and sum(infra_counts.values()) == 0
            and not seed_mutated
        ),
    }
    write_json(cell_dir / "cell.json", cell)
    return cell


def mean(values):
    return sum(values) / len(values) if values else None


def summarize(cells: list[dict], arms: list[str]) -> dict:
    by_arm: dict[str, list[dict]] = {arm: [] for arm in arms}
    for c in cells:
        m = c.get("main_rollout") or {}
        by_arm.setdefault(c["arm"], []).append({
            "cell_id": c["cell_id"],
            "task_id": c.get("task_id"),
            "repeat": c["repeat"],
            "valid": c["valid"],
            "activity_seconds": m.get("activity_seconds"),
            "total_tokens": m.get("total_tokens"),
            "aggregate_total_tokens": c.get("aggregate_total_tokens"),
            "elapsed_seconds": c.get("elapsed_seconds"),
            "tool_call_events": c.get("tool_call_events"),
            "ckrs_cli_invocation_count": c.get("ckrs_cli_invocation_count"),
            "orchestration_tool_call_count": c.get("orchestration_tool_call_count"),
        })
    summary = {"arms": by_arm, "telemetry_means": {}, "ratios": {}}
    for arm, rows in by_arm.items():
        summary["telemetry_means"][arm] = {
            "activity_seconds": round(mean([
                r["activity_seconds"] for r in rows
                if isinstance(r.get("activity_seconds"), (int, float))
            ]) or 0, 3),
            "total_tokens": round(mean([
                r["total_tokens"] for r in rows
                if isinstance(r.get("total_tokens"), (int, float))
            ]) or 0, 3),
            "aggregate_total_tokens": round(mean([
                r["aggregate_total_tokens"] for r in rows
                if isinstance(r.get("aggregate_total_tokens"), (int, float))
            ]) or 0, 3),
            "elapsed_seconds": round(mean([
                r["elapsed_seconds"] for r in rows
                if isinstance(r.get("elapsed_seconds"), (int, float))
            ]) or 0, 3),
            "valid_cells": sum(1 for r in rows if r["valid"]),
            "cell_count": len(rows),
        }
    native = summary["telemetry_means"].get("native", {})
    for arm in arms:
        if arm == "native":
            continue
        cur = summary["telemetry_means"].get(arm, {})
        summary["ratios"][f"{arm}_over_native"] = {
            key: round(cur.get(key, 0) / native[key], 4)
            if native.get(key) else None
            for key in (
                "activity_seconds", "total_tokens",
                "aggregate_total_tokens", "elapsed_seconds",
            )
        }
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-root", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    parser.add_argument("--arms-config", type=Path, required=True)
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--auth-source", type=Path, required=True)
    parser.add_argument("--task-ids", required=True,
                        help="comma-separated task ids")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--codex-cmd", default="codex")
    parser.add_argument("--timeout", type=int, default=2400)
    parser.add_argument("--max-parallel", type=int, default=3)
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--model-provider", required=True)
    parser.add_argument("--reasoning", required=True)
    parser.add_argument("--phase", choices=["preflight", "measurement"],
                        required=True)
    parser.add_argument("--run-seed", default=None)
    args = parser.parse_args(argv)

    args.out_root = args.out_root.resolve()
    args.protocol = args.protocol.resolve()
    args.arms_config = args.arms_config.resolve()
    args.workspace_root = args.workspace_root.resolve()
    args.corpus = args.corpus.resolve()
    args.auth_source = args.auth_source.resolve()
    args.catalog = str(Path(args.catalog).resolve())
    if args.out_root.exists():
        raise SystemExit(f"out-root already exists: {args.out_root}")
    args.out_root.mkdir(parents=True)
    logs = args.out_root / "logs"
    logs.mkdir()
    control = args.out_root / "control"
    control.mkdir()

    tasks_doc = read_json(args.protocol / "tasks.json")
    prompts_doc = read_json(args.protocol / "prompts.json")
    arms_doc = read_json(args.arms_config)
    tasks_by_id = {t["task_id"]: t for t in tasks_doc["tasks"]}
    requested = [x.strip() for x in args.task_ids.split(",") if x.strip()]
    if not requested or any(t not in tasks_by_id for t in requested):
        raise SystemExit(f"invalid task ids: {requested}")
    if prompts_doc.get("repeats_per_arm") != args.repeats:
        raise SystemExit("repeats mismatch with prompts.json")

    arms = [a for a in ARM_ORDER if a in arms_doc["arms"]]
    if set(arms) != set(arms_doc["arms"]):
        raise SystemExit("arms config must contain ckrs061, ckrs050, native")

    codex_cmd = resolve_codex_command(args.codex_cmd)
    resolved_cfgs = {}
    for arm in arms:
        cfg = dict(arms_doc["arms"][arm])
        if cfg["kind"] == "ckrs":
            product = (args.workspace_root / cfg["product_ref"]).resolve()
            if not product.is_dir():
                raise SystemExit(f"product source missing for {arm}: {product}")
            cfg["resolved_product"] = str(product)
        resolved_cfgs[arm] = cfg

    validations = []
    homes: list[Path] = []
    specs = []
    for task_id in requested:
        task_specs = []
        for arm in arms:
            label = f"{task_id}_{arm}"
            home = args.out_root / "tasks" / task_id / "homes" / f"{arm}-01"
            homes.append(home)
            validation = validate_home(
                home, arm, resolved_cfgs[arm], codex_cmd, logs,
                label, model=args.model, provider=args.model_provider,
                reasoning=args.reasoning, catalog=args.catalog,
                auth_source=args.auth_source,
            )
            validations.append(validation)
            spec = {
                "task_id": task_id,
                "arm": arm,
                "repeat": 1,
                "home": str(home),
                "cell_dir": "",
                "seed_dir": str(args.corpus),
            }
            task_specs.append(spec)
        specs.extend(task_specs)

    rng = random.Random(int(args.run_seed, 16) if args.run_seed else secrets.randbits(64))
    rng.shuffle(specs)
    cells_dir = args.out_root / "cells"
    cells_dir.mkdir()
    mapping = {}
    for idx, spec in enumerate(specs, start=1):
        cid = f"cell-{idx:02d}"
        spec["cell_id"] = cid
        spec["cell_dir"] = str(cells_dir / cid)
        mapping[cid] = {
            "task_id": spec["task_id"],
            "arm": spec["arm"],
            "repeat": spec["repeat"],
        }
    write_json(control / "mapping.json", mapping)
    write_json(control / "preflight.json", {
        "schema_version": 1,
        "kind": "ThreeArmPreflight",
        "at": datetime.now(timezone.utc).isoformat(),
        "phase": args.phase,
        "task_ids": requested,
        "arms": {
            arm: {
                "kind": resolved_cfgs[arm]["kind"],
                "version": resolved_cfgs[arm].get("version"),
                "tree_sha256": resolved_cfgs[arm].get("tree_sha256"),
                "product_ref": resolved_cfgs[arm].get("product_ref"),
            }
            for arm in arms
        },
        "validations": validations,
        "credential_handling": (
            "auth source copied into isolated homes for execution; never "
            "printed or copied into artifacts; removed in finally"
        ),
    })

    cells: list[dict] = []
    try:
        for task_id in requested:
            batch = [s for s in specs if s["task_id"] == task_id]
            expected = {
                arm: {
                    "kind": resolved_cfgs[arm]["kind"],
                    "version": resolved_cfgs[arm].get("version"),
                    "tree_sha256": resolved_cfgs[arm].get("tree_sha256"),
                }
                for arm in arms
            }
            with ThreadPoolExecutor(max_workers=max(1, min(args.max_parallel, len(batch)))) as pool:
                futures = {
                    pool.submit(
                        run_cell, spec,
                        prompt=prompts_doc["tasks"][task_id][spec["arm"]],
                        codex_cmd=codex_cmd, timeout=args.timeout,
                        expected=expected[spec["arm"]],
                    ): spec
                    for spec in batch
                }
                for fut, spec in futures.items():
                    try:
                        cells.append(fut.result())
                    except Exception as exc:  # noqa: BLE001
                        cell = {
                            "cell_id": spec["cell_id"],
                            "task_id": spec["task_id"],
                            "arm": spec["arm"],
                            "repeat": spec["repeat"],
                            "valid": False,
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                        write_json(cells_dir / spec["cell_id"] / "cell.json", cell)
                        cells.append(cell)
    finally:
        for home in homes:
            try:
                (home / "auth.json").unlink()
            except OSError:
                pass
    auth_removed = all(not (h / "auth.json").exists() for h in homes)
    cells.sort(key=lambda c: c["cell_id"])
    summary = summarize(cells, arms)
    summary.update({
        "schema_version": 1,
        "kind": "ThreeArmSummary",
        "phase": args.phase,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "task_ids": requested,
        "repeats": args.repeats,
        "expected_cells": len(requested) * len(arms) * args.repeats,
        "actual_cells": len(cells),
        "all_valid": all(c.get("valid") for c in cells),
        "credentials_removed": auth_removed,
        "infrastructure_errors": sum(
            int(c.get("infrastructure_errors") or 0) for c in cells
        ),
        "model": args.model,
        "model_provider": args.model_provider,
        "reasoning_effort": args.reasoning,
        "limitations": [
            "Logical cwd/CODEX_HOME isolation is not an OS security boundary",
            "Quality and treatment gates are evaluated after blind judging",
        ],
    })
    write_json(args.out_root / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_valid"] and auth_removed else 1


if __name__ == "__main__":
    raise SystemExit(main())
