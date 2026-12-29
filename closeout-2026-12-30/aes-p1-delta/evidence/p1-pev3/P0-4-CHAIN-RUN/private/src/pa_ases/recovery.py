"""Explicit reconciliation of an UNKNOWN task effect.

``execute`` fails closed: a task interrupted after its durable intent is marked
UNKNOWN and blocks until an operator reconciles it with the authoritative
receiver.  Without a supported way to record that reconciliation the only
option was hand-editing state.  This module records the observation and the
evidence, and never retries an unknown effect by itself.
"""

from __future__ import annotations

import re
from pathlib import Path

from .util import PaAsesError, canonical_json, now_iso, read_json, write_json

OUTCOMES = ("APPLIED", "NOT_APPLIED")


def _checkpoint(state_dir: Path, task_id: str) -> Path:
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}",
                                                        task_id):
        raise PaAsesError("INVALID_TASK_ID",
                          f"task id 不合法（只允許英數與 _.:-）：{task_id!r}")
    return state_dir / f"task-{task_id}.json"


def reconcile(state_dir: Path, task_id: str, outcome: str, evidence: str,
              note: str = "") -> dict:
    state_dir = Path(state_dir)
    if (state_dir / "strict.json").is_file():
        raise PaAsesError("STRICT_RECONCILE_FORBIDDEN",
                          "strict execute 的 UNKNOWN/reconcile 只能由 AES 權威處理")
    if outcome not in OUTCOMES:
        raise PaAsesError("BAD_OUTCOME", f"outcome 必須是 {OUTCOMES}")
    if not isinstance(evidence, str) or not evidence.strip():
        raise PaAsesError("EVIDENCE_REQUIRED",
                          "對帳必須附可讀的 receiver/observation 依據")
    path = _checkpoint(state_dir, task_id)
    if not path.is_file():
        raise PaAsesError("NOT_FOUND", f"沒有 checkpoint {path.name}")
    checkpoint = read_json(path)
    if checkpoint.get("task") not in (None, task_id):
        raise PaAsesError("CHECKPOINT_MISMATCH",
                          f"{path.name} 記錄的 task 是 {checkpoint.get('task')!r}")
    if checkpoint.get("status") != "UNKNOWN":
        raise PaAsesError("NOT_RECONCILABLE",
                          f"{task_id} 目前是 {checkpoint.get('status')}，不是 UNKNOWN")
    at = now_iso()
    checkpoint["status"] = outcome
    checkpoint["detail"] = {
        "reconciled": True, "outcome": outcome,
        "evidence": evidence.strip(), "note": note.strip(), "at": at,
    }
    checkpoint["reconciled_at"] = at
    checkpoint["at"] = at
    write_json(path, checkpoint)
    unknown = state_dir / "unknown.json"
    removed = False
    marker_problem = None
    if unknown.is_file():
        try:
            marker = read_json(unknown)
        except Exception:
            marker = None
            marker_problem = "UNKNOWN_MARKER_UNREADABLE"
        if marker is not None:
            if not isinstance(marker, dict) or not marker.get("task") \
                    or marker.get("task") == task_id:
                unknown.unlink()
                removed = True
    event = {"event": "Reconciled", "task": task_id, "outcome": outcome,
             "evidence": evidence.strip(), "at": at}
    with open(state_dir / "events.jsonl", "a", encoding="utf-8") as fh:
        fh.write(canonical_json(event) + "\n")
    return {"schema_version": 1, "kind": "TASK_RECONCILED", "task": task_id,
            "status": outcome, "unknown_marker_removed": removed,
            "marker_problem": marker_problem, "at": at,
            "evidence": evidence.strip()}
