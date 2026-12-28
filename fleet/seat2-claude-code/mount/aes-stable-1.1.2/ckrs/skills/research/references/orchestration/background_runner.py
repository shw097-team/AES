#!/usr/bin/env python3
"""Durable bounded background runner with real per-task worker artifacts.

The runner is a local Python orchestration backend, NOT a claim of Native
Codex background execution. A task is COMPLETED only after a read-only worker
actually runs, exits 0, and its stdout/stderr raw files are digest-verified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
WORKER = HERE / "worker_runner.py"


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    last = None
    for _ in range(80):
        try:
            os.replace(tmp, path)
            return
        except PermissionError as exc:
            last = exc
            time.sleep(0.01)
    raise last


def append_event(path: Path, obj):
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha_bytes(data: bytes):
    return hashlib.sha256(data).hexdigest()


def materialize_payload(task: dict, plan_root: Path) -> dict:
    payload = dict(task.get("payload") or {})
    if not payload.get("query"):
        raise ValueError("TASK_QUERY_MISSING")
    source = payload.get("source")
    if source:
        rel = Path(str(source))
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("SOURCE_PATH_ESCAPE")
        path = (plan_root / rel).resolve()
        path.relative_to(plan_root)
        if not path.is_file():
            raise FileNotFoundError(f"SOURCE_MISSING:{rel.as_posix()}")
        if path.is_symlink():
            raise ValueError("SOURCE_REPARSE_REJECTED")
        data = path.read_bytes()[:2 * 1024 * 1024]
        text = data.decode("utf-8-sig", errors="replace")
        items = []
        for idx, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                items.append({
                    "id": f"{rel.as_posix()}:{idx}",
                    "text": line[:2000],
                    "locator": f"{rel.as_posix()}:{idx}",
                })
                if len(items) >= 1000:
                    break
        payload["items"] = items
        payload["source_mode"] = "authorized_file_read"
        payload["source_sha256"] = sha_bytes(data)
        payload["source_bytes_read"] = len(data)
    else:
        items = payload.get("items")
        if not isinstance(items, list):
            raise ValueError("TASK_INPUT_MISSING")
        payload["items"] = [x for x in items[:1000] if isinstance(x, dict)]
        payload["source_mode"] = "explicit_items"
    payload.pop("test_pacing_ms", None)
    return payload


def run_worker(task: dict, state: dict, artifact_dir: Path) -> dict:
    payload = materialize_payload(task, Path(state["plan_root"]))
    sub = {
        "lane_id": task["task_id"],
        "shape": "BACKGROUND_LOCAL_RESEARCH",
        "scope_id": task["task_id"],
        "payload": payload,
    }
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    proc = subprocess.run(
        [sys.executable, str(WORKER)],
        input=json.dumps(sub, ensure_ascii=False), text=True,
        encoding="utf-8", errors="replace", capture_output=True,
        cwd=str(artifact_dir), env=env, timeout=30, check=False)
    stdout_rel = f"raw/{task['task_id']}.stdout.txt"
    stderr_rel = f"raw/{task['task_id']}.stderr.txt"
    stdout_path = artifact_dir.parent / stdout_rel
    stderr_path = artifact_dir.parent / stderr_rel
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    stdout_path.write_text(proc.stdout or "", encoding="utf-8")
    stderr_path.write_text(proc.stderr or "", encoding="utf-8")
    try:
        body = json.loads((proc.stdout or "").strip())
    except Exception:  # noqa: BLE001
        body = {"ok": False, "error": "WORKER_INVALID_JSON"}
    verified = bool(
        proc.returncode == 0
        and body.get("ok") is True
        and body.get("progress") is True
        and not body.get("rejected_self_accept")
    )
    return {
        "worker_exit": proc.returncode,
        "worker_result": body,
        "raw_stdout_rel": stdout_rel,
        "raw_stderr_rel": stderr_rel,
        "stdout_sha256": sha(stdout_path),
        "stderr_sha256": sha(stderr_path),
        "business_result_verified": verified,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state-dir", type=Path, required=True)
    args = ap.parse_args()
    sd = args.state_dir
    state_path = sd / "state.json"
    events_path = sd / "events.jsonl"
    artifacts = sd / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["pid"] = os.getpid()
    state["status"] = "RUNNING"
    state["runner_started_at"] = now()
    state["heartbeat_at"] = now()
    atomic_json(state_path, state)
    append_event(events_path, {
        "event": "runner_started", "pid": os.getpid(), "at": now(),
        "restart_count": state.get("restart_count", 0),
    })
    try:
        while True:
            if (sd / "CANCEL").is_file():
                state["status"] = "CANCELLED"
                state["cancelled_at"] = now()
                state["heartbeat_at"] = now()
                atomic_json(state_path, state)
                append_event(events_path, {"event": "cancelled", "at": now()})
                return 0
            tasks = state.get("tasks") or []
            next_index = None
            for i, task in enumerate(tasks):
                if task.get("status") != "COMPLETED":
                    next_index = i
                    break
            if next_index is None:
                if not tasks or any(
                        t.get("business_result_verified") is not True
                        for t in tasks):
                    raise RuntimeError("COMPLETION_WITHOUT_VERIFIED_TASK_EVIDENCE")
                state["status"] = "COMPLETED"
                state["completed_at"] = now()
                state["heartbeat_at"] = now()
                state["inflight"] = None
                state["business_completion_verified"] = True
                atomic_json(state_path, state)
                append_event(events_path, {
                    "event": "run_completed", "at": now(),
                    "completed": len(tasks),
                    "business_completion_verified": True,
                })
                return 0
            task = tasks[next_index]
            task_id = task["task_id"]
            effect_key = hashlib.sha256(
                f"{state['run_id']}|{task_id}|{task.get('input_digest', '')}".encode()
            ).hexdigest()
            artifact_rel = f"artifacts/{task_id}.json"
            inflight = {
                "task_index": next_index, "task_id": task_id,
                "effect_key": effect_key, "status": "IN_FLIGHT",
                "started_at": now(), "artifact_rel": artifact_rel,
            }
            task["status"] = "IN_FLIGHT"
            task["attempt"] = int(task.get("attempt", 0)) + 1
            state["inflight"] = inflight
            state["heartbeat_at"] = now()
            atomic_json(state_path, state)
            append_event(events_path, {
                "event": "intent", "task_id": task_id,
                "effect_key": effect_key, "attempt": task["attempt"], "at": now(),
            })
            pacing = float((task.get("payload") or {}).get("test_pacing_ms") or 0) / 1000.0
            if pacing > 0:
                deadline = time.time() + pacing
                while time.time() < deadline:
                    if (sd / "CANCEL").is_file():
                        break
                    time.sleep(0.01)
            if (sd / "CANCEL").is_file():
                task["status"] = "CANCELLED"
                state["status"] = "CANCELLED"
                state["inflight"] = None
                state["heartbeat_at"] = now()
                atomic_json(state_path, state)
                append_event(events_path, {
                    "event": "cancelled_at_boundary",
                    "task_id": task_id, "at": now(),
                })
                return 0
            outcome = run_worker(task, state, artifacts)
            if (sd / "CANCEL").is_file():
                task["status"] = "CANCELLED"
                state["status"] = "CANCELLED"
                state["inflight"] = None
                state["heartbeat_at"] = now()
                atomic_json(state_path, state)
                append_event(events_path, {
                    "event": "cancelled_after_worker",
                    "task_id": task_id, "at": now(),
                })
                return 0
            if outcome["business_result_verified"] is not True:
                raise RuntimeError(
                    f"WORKER_TASK_FAILED:{task_id}:{outcome.get('worker_result')}")
            artifact_path = sd / artifact_rel
            payload = {
                "schema_version": 1,
                "kind": "BackgroundTaskResult",
                "task_id": task_id,
                "effect_key": effect_key,
                "attempt": task["attempt"],
                "completed_at": now(),
                "input_digest": task.get("input_digest"),
                **outcome,
            }
            atomic_json(artifact_path, payload)
            digest = sha(artifact_path)
            task["status"] = "COMPLETED"
            task["artifact_rel"] = artifact_rel
            task["artifact_sha256"] = digest
            task["business_result_verified"] = True
            task["completed_at"] = now()
            state["inflight"] = None
            state["progress_seq"] = int(state.get("progress_seq", 0)) + 1
            state["heartbeat_at"] = now()
            atomic_json(state_path, state)
            append_event(events_path, {
                "event": "task_completed", "task_id": task_id,
                "attempt": task["attempt"], "artifact_sha256": digest,
                "worker_exit": outcome["worker_exit"],
                "candidate_count": len(
                    (outcome.get("worker_result") or {}).get("findings") or []),
                "at": now(),
            })
    except Exception as exc:  # noqa: BLE001
        state["status"] = "FAILED"
        state["error"] = f"{type(exc).__name__}: {exc}"
        state["heartbeat_at"] = now()
        atomic_json(state_path, state)
        append_event(events_path, {
            "event": "failed", "error": state["error"], "at": now(),
        })
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
