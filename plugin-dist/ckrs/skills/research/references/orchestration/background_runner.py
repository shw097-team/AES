#!/usr/bin/env python3
"""Durable background research runner with checkpoint and recoverable effects."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    # Windows readers (research-status polling) can transiently block replace;
    # retry the atomic rename without giving up the durable state machine.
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
    append_event(events_path, {"event": "runner_started", "pid": os.getpid(),
                               "at": now(), "restart_count": state.get(
                                   "restart_count", 0)})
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
                state["status"] = "COMPLETED"
                state["completed_at"] = now()
                state["heartbeat_at"] = now()
                state["inflight"] = None
                atomic_json(state_path, state)
                append_event(events_path, {"event": "run_completed",
                                           "at": now(),
                                           "completed": len(tasks)})
                return 0
            task = tasks[next_index]
            task_id = task["task_id"]
            effect_key = hashlib.sha256(
                f"{state['run_id']}|{task_id}|{task.get('input_digest','')}".encode()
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
            append_event(events_path, {"event": "intent", "task_id": task_id,
                                       "effect_key": effect_key,
                                       "attempt": task["attempt"], "at": now()})
            time.sleep(float(state.get("step_delay", 0.05)))
            if (sd / "CANCEL").is_file():
                task["status"] = "CANCELLED"
                state["status"] = "CANCELLED"
                state["inflight"] = None
                state["heartbeat_at"] = now()
                atomic_json(state_path, state)
                append_event(events_path, {"event": "cancelled_at_boundary",
                                           "task_id": task_id, "at": now()})
                return 0
            artifact_path = sd / artifact_rel
            payload = {
                "task_id": task_id, "effect_key": effect_key,
                "attempt": task["attempt"], "completed_at": now(),
                "value": f"{state['run_id']}:{task_id}:completed",
                "input_digest": task.get("input_digest"),
            }
            atomic_json(artifact_path, payload)
            digest = sha(artifact_path)
            task["status"] = "COMPLETED"
            task["artifact_rel"] = artifact_rel
            task["artifact_sha256"] = digest
            task["completed_at"] = now()
            state["inflight"] = None
            state["progress_seq"] = int(state.get("progress_seq", 0)) + 1
            state["heartbeat_at"] = now()
            atomic_json(state_path, state)
            append_event(events_path, {
                "event": "task_completed", "task_id": task_id,
                "attempt": task["attempt"], "artifact_sha256": digest,
                "at": now(),
            })
    except Exception as exc:  # noqa: BLE001
        state["status"] = "FAILED"
        state["error"] = f"{type(exc).__name__}: {exc}"
        state["heartbeat_at"] = now()
        atomic_json(state_path, state)
        append_event(events_path, {"event": "failed",
                                   "error": state["error"], "at": now()})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
