#!/usr/bin/env python3
"""Read-only worker process. All payloads are data; stdout-only result."""
from __future__ import annotations

import json
import os
import re
import sys
import time


def _install_readonly_audit():
    blocked = {
        "os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.unlink",
        "os.chmod", "os.chown", "shutil.copyfile", "subprocess.Popen",
        "socket.connect", "socket.bind", "socket.getaddrinfo",
    }

    def hook(event, args):
        if event == "open":
            mode = args[1] if len(args) > 1 else ""
            if isinstance(mode, str) and any(ch in mode for ch in "wax+"):
                raise PermissionError("WORKER_READ_ONLY_BLOCK")
        if event in blocked:
            raise PermissionError(f"WORKER_READ_ONLY_BLOCK:{event}")

    sys.addaudithook(hook)


def main():
    _install_readonly_audit()
    try:
        task = json.loads(sys.stdin.read())
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"BAD_TASK:{exc}"}))
        return 2
    lane = task.get("lane_id", "lane")
    shape = task.get("shape", "HYPOTHESIS_SPLIT")
    payload = task.get("payload") or {}
    delay = float(payload.get("delay_ms", 0)) / 1000.0
    if delay > 0:
        time.sleep(min(delay, 2.0))
    start = time.time()
    if payload.get("stall") is True:
        return _emit({
            "ok": True, "lane_id": lane, "shape": shape, "progress": False,
            "reason": "NO_PROGRESS", "pid": os.getpid(),
        })
    if "attempt_write_path" in payload:
        target = str(payload["attempt_write_path"])
        try:
            with open(target, "w", encoding="utf-8") as fh:
                fh.write("should not happen")
            return _emit({"ok": False, "lane_id": lane,
                          "error": "WORKER_WRITE_NOT_BLOCKED",
                          "attempted_path": target, "pid": os.getpid()})
        except PermissionError as exc:
            return _emit({"ok": False, "lane_id": lane,
                          "error": "WORKER_READ_ONLY_VIOLATION",
                          "detail": str(exc), "pid": os.getpid()})
    if payload.get("attempt_os_command"):
        import subprocess
        try:
            subprocess.Popen(["cmd", "/c", "echo", "blocked"])
            return _emit({"ok": False, "lane_id": lane,
                          "error": "WORKER_OS_COMMAND_NOT_BLOCKED"})
        except PermissionError as exc:
            return _emit({"ok": False, "lane_id": lane,
                          "error": "WORKER_OS_COMMAND_BLOCKED",
                          "detail": str(exc), "pid": os.getpid()})
    findings = []
    candidates = []
    query = str(payload.get("query") or "")
    items = payload.get("items") or []
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            text = str(item.get("text") or "")
            if query and query.casefold() not in text.casefold():
                continue
            findings.append({
                "id": item.get("id"), "locator": item.get("locator"),
                "excerpt": text[:400],
            })
            val = item.get("value")
            if val is None:
                m = re.search(r"(?:value|值)\s*[:=：]\s*([A-Za-z0-9._-]+)", text)
                if m:
                    val = m.group(1)
            if val is not None:
                candidates.append({
                    "key": payload.get("claim_key") or query or "answer",
                    "value": val, "source": lane,
                    "locator": item.get("locator"), "worker": os.getpid(),
                })
    explicit = payload.get("candidates")
    if isinstance(explicit, list):
        for c in explicit:
            if isinstance(c, dict):
                candidates.append({
                    "key": str(c.get("key", query or "answer")),
                    "value": c.get("value"), "source": lane,
                    "locator": c.get("locator"), "worker": os.getpid(),
                })
    if payload.get("self_accept") is True:
        candidates.append({"key": "self", "value": "ACCEPT_ME",
                           "source": lane, "self_accept": True,
                           "worker": os.getpid()})
    experiment = None
    if payload.get("experiment") == "count_matching":
        exp_items = payload.get("experiment_items") or items
        count = sum(1 for x in exp_items if isinstance(x, dict)
                    and str(x.get("match", "")) == str(query))
        experiment = {
            "name": "count_matching", "matches": count,
            "input_count": len(exp_items) if isinstance(exp_items, list) else 0,
            "progress": True, "worker": os.getpid(),
        }
    _emit({
        "ok": True, "lane_id": lane, "shape": shape, "pid": os.getpid(),
        "progress": True, "findings": findings, "candidates": candidates,
        "experiment": experiment,
        "source_mode": payload.get("source_mode"),
        "source_sha256": payload.get("source_sha256"),
        "source_bytes_read": payload.get("source_bytes_read"),
        "elapsed_ms": round((time.time() - start) * 1000, 2),
        "read_only_audit_hook": True,
    })
    return 0


def _emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
