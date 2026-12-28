#!/usr/bin/env python3
"""Idempotent append-only writer for this ticket's own shared-ledger segment."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SEGMENT_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28"
TICKET_ID = "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01"
TRACK_ID = "fleet-l1l2-l3"
ACTOR = "codex-main"
CLAIM_CEILING = "TEST_ENV_ONLY"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest_obj(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def _read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception as exc:
            rows.append({"_parse_error": str(exc)})
    return rows


def own_events(path: Path) -> list[dict[str, Any]]:
    return [ev for ev in _read_rows(path) if ev.get("segment_id") == SEGMENT_ID]


def append_event(
    ledger_path: Path,
    event_type: str,
    payload: dict[str, Any],
    *,
    task_id: str | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    prior = own_events(ledger_path)
    if idempotency_key:
        for ev in prior:
            if (ev.get("payload") or {}).get("idempotency_key") == idempotency_key:
                return {"appended": False, "reason": "IDEMPOTENT_EXISTING_EVENT", "event": ev}
    seq = len(prior) + 1
    prev = prior[-1].get("event_digest") if prior else "sha256:" + "0" * 64
    body = {
        "schema": "SWNF_SHARED_RECEIPT_EVENT_V1",
        "ts_utc": utc_now(),
        "ts_local": local_now(),
        "track_id": TRACK_ID,
        "segment_id": SEGMENT_ID,
        "ticket_id": TICKET_ID,
        "task_id": task_id,
        "actor": ACTOR,
        "event_type": event_type,
        "segment_seq": seq,
        "segment_prev_digest": prev,
        "payload": payload,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    event = dict(body)
    event["event_digest"] = digest_obj(body)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(ledger_path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o666)
    try:
        os.write(fd, (canonical_json(event) + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return {"appended": True, "reason": "APPENDED", "event": event}


def verify_segment(ledger_path: Path) -> dict[str, Any]:
    events = own_events(ledger_path)
    errors: list[str] = []
    prev = "sha256:" + "0" * 64
    for i, ev in enumerate(events, 1):
        if ev.get("segment_seq") != i:
            errors.append(f"seq_mismatch:{i}")
        if ev.get("segment_prev_digest") != prev:
            errors.append(f"prev_mismatch:{i}")
        body = {k: v for k, v in ev.items() if k != "event_digest"}
        if digest_obj(body) != ev.get("event_digest"):
            errors.append(f"event_digest_mismatch:{i}")
        prev = str(ev.get("event_digest") or "")
    return {
        "schema": "SWNF_SHARED_SEGMENT_VERIFY_V1",
        "ok": not errors,
        "event_count": len(events),
        "head_digest": prev if events else None,
        "errors": errors,
    }
