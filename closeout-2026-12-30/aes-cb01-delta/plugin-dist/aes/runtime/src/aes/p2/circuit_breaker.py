"""Persistent failure-family circuit breaker for AES P2 work orders.

This module replaces the ``r21`` in-memory breaker as the *current* P2
enforcement surface.  It is deliberately small and stdlib-only:

* state lives inside the work-order directory (never a process global and
  never a temporary-directory default);
* the counting key is the pair ``(blocking_id, family_fingerprint)``;
* free-text family names, titles, messages and example wording are ignored by
  the fingerprint so renaming or re-narrating a family cannot reset a count;
* admission is fail-closed: missing/corrupt state, lock timeout, evaluator
  timeout and empty evaluator output all deny repair rather than allow it;
* a trip emits a structured event for the General Manager and freezes only
  same-family instance repair.  AES does not contain an RCA template or a
  diagnostic engine.

All evidence remains ``TEST_ENV_ONLY``.
"""
from __future__ import annotations

import copy
import json
import os
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    canonical_json,
    sha256_file,
    utcnow,
)

SCHEMA_VERSION = 1
STATE_KIND = "AES_CIRCUIT_BREAKER_STATE"
ROUND_RECEIPT_KIND = "AES_CIRCUIT_BREAKER_ROUND_RECEIPT"
ADMISSION_KIND = "AES_CIRCUIT_BREAKER_ADMISSION_RECEIPT"
TRIP_KIND = "AES_CIRCUIT_BREAKER_TRIP_EVENT"
EVIDENCE_KIND = "AES_CIRCUIT_BREAKER_EVIDENCE_BUNDLE"
FAIL_CLOSED_KIND = "AES_CIRCUIT_BREAKER_FAIL_CLOSED_RECEIPT"

STATE_DIR_NAME = "circuit-breaker"
STATE_FILE_NAME = "state.json"
TRIP_DIR_NAME = "trip-events"
EVIDENCE_DIR_NAME = "evidence"
ADMISSION_DIR_NAME = "admissions"
FAIL_CLOSED_DIR_NAME = "fail-closed"

THRESHOLDS = {
    "same_blocking_rounds": 3,
    "repeat_after_named_mechanism": 1,
    "consecutive_instance_repairs_no_drop": 2,
}

STRATEGY_INSTANCE = "INSTANCE"
STRATEGY_MECHANISM = "MECHANISM"
STRATEGY_PROBE_BATCH = "PROBE_BATCH"
ALLOWED_STRATEGY_CLASSES = (
    STRATEGY_INSTANCE,
    STRATEGY_MECHANISM,
    STRATEGY_PROBE_BATCH,
)
ALLOWED_REPAIR_KINDS_BEFORE = (
    None,
    "INITIAL",
    STRATEGY_INSTANCE,
    STRATEGY_MECHANISM,
    STRATEGY_PROBE_BATCH,
)

REASON_SAME_BLOCKING_GE_3 = "SAME_BLOCKING_ID_GE_3_ROUNDS"
REASON_REPEAT_AFTER_NAMED = "SAME_FAMILY_REAPPEARED_AFTER_NAMED_MECHANISM"
REASON_TWO_INSTANCE_NO_DROP = "CONSECUTIVE_INSTANCE_REPAIRS_NO_BLOCKING_DROP"
REASON_HALF_OPEN_PROBE_FAILED = "HALF_OPEN_PROBE_BATCH_FAILED"
REASON_HALF_OPEN_TIMEOUT = "HALF_OPEN_TIMEOUT_BLOCK_AND_REPORT_GM"

FAMILY_IDENTITY_FIELDS = (
    "invariant_id",
    "rule_id",
    "control_point",
    "failure_mode",
)

DEFAULT_LOCK_TIMEOUT_S = 2.0
DEFAULT_HALF_OPEN_TIMEOUT_S = 3600.0


class BreakerError(Exception):
    """Internal fail-closed error with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _now_epoch() -> float:
    return time.time()


def _iso_from_epoch(value: float) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(value, timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def _require_text(value: Any, field: str, code: str = "BREAKER_INPUT_INVALID") -> str:
    if not isinstance(value, str) or not value.strip():
        raise BreakerError(code, f"{field} must be a non-empty string")
    return value.strip()


def _require_bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise BreakerError(
            "BREAKER_INPUT_INVALID", f"{field} must be a boolean"
        )
    return value


def normalize_blocking_id(value: Any) -> str:
    """Normalize a blocking identifier without losing its identity."""
    text = _require_text(value, "blocking_id")
    compact = text.replace(" ", "").replace("_", "-").upper()
    if compact.startswith("B") and compact[1:].isdigit():
        compact = f"B-{int(compact[1:]):02d}"
    if not compact:
        raise BreakerError("BREAKER_INPUT_INVALID", "blocking_id is empty")
    return compact


def compute_family_fingerprint(finding: dict[str, Any]) -> tuple[str, dict[str, str]]:
    """Derive a stable structural defect-family fingerprint.

    Only structured mechanism identity participates.  Human labels such as
    ``family_name``, ``title``, ``message`` or ``narrative`` are intentionally
    excluded: changing them does not create a new family.
    """
    if not isinstance(finding, dict):
        raise BreakerError(
            "FAMILY_IDENTITY_REQUIRED", "finding must be a JSON object"
        )
    body: dict[str, str] = {"schema": "AES_CB_FAMILY_V1"}
    for field in FAMILY_IDENTITY_FIELDS:
        val = finding.get(field)
        if not isinstance(val, str) or not val.strip():
            raise BreakerError(
                "FAMILY_IDENTITY_REQUIRED",
                f"structured family field {field!r} is required",
            )
        body[field] = val.strip()
    claimed = finding.get("family_fingerprint")
    if claimed is not None:
        if not isinstance(claimed, str) or claimed != canonical_digest(body):
            raise BreakerError(
                "FAMILY_FINGERPRINT_DERIVED_ONLY",
                "supplied family_fingerprint does not match structured identity",
            )
    return canonical_digest(body), body


def _normalize_family_name(finding: dict[str, Any]) -> str:
    raw = finding.get("family_name") or finding.get("title") or ""
    if not isinstance(raw, str):
        raw = str(raw)
    return raw.strip()[:240]


def _normalize_blocking_finding(finding: Any) -> dict[str, Any]:
    if not isinstance(finding, dict):
        raise BreakerError(
            "BREAKER_INPUT_INVALID", "each blocking finding must be an object"
        )
    blocking_id = normalize_blocking_id(finding.get("blocking_id"))
    fp, identity = compute_family_fingerprint(finding)
    named = finding.get("mechanism_root_cause_named", False)
    named = _require_bool(named, "mechanism_root_cause_named")
    mechanism_key = finding.get("mechanism_root_cause_key")
    if mechanism_key is not None and not isinstance(mechanism_key, str):
        raise BreakerError(
            "BREAKER_INPUT_INVALID", "mechanism_root_cause_key must be text"
        )
    message = finding.get("message")
    if message is not None and not isinstance(message, str):
        message = str(message)
    return {
        "blocking_id": blocking_id,
        "family_fingerprint": fp,
        "family_identity": identity,
        "family_name": _normalize_family_name(finding),
        "mechanism_root_cause_named": named,
        "mechanism_root_cause_key": (
            mechanism_key.strip() if isinstance(mechanism_key, str) else None
        ),
        "message_excerpt": (message or "")[:500],
    }


def resolve_state_path(work_order_dir: str | Path) -> Path:
    if work_order_dir is None or not str(work_order_dir).strip():
        raise BreakerError(
            "WORK_ORDER_DIR_REQUIRED",
            "a persistent work-order directory is required; temp default is forbidden",
        )
    root = Path(work_order_dir).resolve()
    return root / STATE_DIR_NAME / STATE_FILE_NAME


def _state_dir(work_order_dir: str | Path) -> Path:
    return Path(work_order_dir).resolve() / STATE_DIR_NAME


@contextmanager
def _state_lock(
    lock_dir: Path, timeout_s: float = DEFAULT_LOCK_TIMEOUT_S
) -> Iterator[None]:
    lock_dir.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + max(0.0, float(timeout_s))
    acquired = False
    while True:
        try:
            lock_dir.mkdir()
            acquired = True
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise BreakerError(
                    "BREAKER_STATE_LOCK_TIMEOUT",
                    f"could not acquire state lock within {timeout_s}s",
                )
            time.sleep(0.01)
    try:
        yield
    finally:
        if acquired:
            try:
                lock_dir.rmdir()
            except OSError:
                pass


def _seal_state(state: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(state)
    out.pop("state_digest", None)
    out["state_digest"] = canonical_digest(out)
    return out


def _write_json_atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


def _initial_state(work_order: str, ticket: str | None, now: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": STATE_KIND,
        "work_order": work_order,
        "ticket": ticket or "",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "created_at_utc": now,
        "updated_at_utc": now,
        "mode": "OPEN",
        "round_seq": 0,
        "trip_seq": 0,
        "admission_seq": 0,
        "rounds": [],
        "blocking_index": {},
        "family_index": {},
        "trips": [],
        "active_trip_by_family": {},
        "admissions": [],
        "deputy_rulings": [],
        "half_open": None,
        "clearances_by_family": {},
        "clearances_by_blocking": {},
        "trip_event_head": None,
        "last_strategy_class": None,
    }


def _validate_state(state: Any) -> dict[str, Any]:
    if not isinstance(state, dict):
        raise BreakerError("BREAKER_STATE_CORRUPT", "state is not a JSON object")
    if state.get("kind") != STATE_KIND or state.get("schema_version") != SCHEMA_VERSION:
        raise BreakerError("BREAKER_STATE_CORRUPT", "state kind/schema mismatch")
    claimed = state.get("state_digest")
    if not isinstance(claimed, str) or len(claimed) != 64:
        raise BreakerError("BREAKER_STATE_CORRUPT", "state digest missing")
    body = {k: v for k, v in state.items() if k != "state_digest"}
    if canonical_digest(body) != claimed:
        raise BreakerError("BREAKER_STATE_CORRUPT", "state digest mismatch")
    for key in ("work_order", "mode", "rounds", "blocking_index", "family_index"):
        if key not in state:
            raise BreakerError(
                "BREAKER_STATE_CORRUPT", f"state field {key!r} missing"
            )
    if not isinstance(state["rounds"], list):
        raise BreakerError("BREAKER_STATE_CORRUPT", "state.rounds must be a list")
    if state.get("mode") not in (
        "OPEN",
        "OPEN_CLEARED",
        "TRIPPED",
        "MECHANISM_CHANGE_IN_PROGRESS",
        "HALF_OPEN",
        "HALF_OPEN_PROBE_RUNNING",
    ):
        raise BreakerError("BREAKER_STATE_CORRUPT", "unknown breaker mode")
    return state


def _load_state_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise BreakerError("BREAKER_STATE_MISSING", f"state missing: {path}")
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except Exception as exc:  # noqa: BLE001
        raise BreakerError(
            "BREAKER_STATE_UNREADABLE", f"state unreadable: {exc}"
        ) from exc
    if not raw.strip():
        raise BreakerError("BREAKER_STATE_CORRUPT", "state file is empty")
    try:
        state = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise BreakerError(
            "BREAKER_STATE_CORRUPT", f"state JSON invalid: {exc}"
        ) from exc
    return _validate_state(state)


def _save_state(work_order_dir: Path, state: dict[str, Any], now: str) -> dict[str, Any]:
    state = copy.deepcopy(state)
    state["updated_at_utc"] = now
    sealed = _seal_state(state)
    _write_json_atomic(resolve_state_path(work_order_dir), sealed)
    return sealed


def _round_by_id(state: dict[str, Any], round_id: str) -> dict[str, Any] | None:
    for row in state.get("rounds", []):
        if row.get("round_id") == round_id:
            return row
    return None


def _round_seq_by_id(state: dict[str, Any], round_id: str) -> int:
    row = _round_by_id(state, round_id)
    return int(row.get("round_seq", 0)) if row else 0


def _clearance_seq_for_family(state: dict[str, Any], family_fp: str) -> int:
    row = (state.get("clearances_by_family") or {}).get(family_fp) or {}
    return int(row.get("after_round_seq", 0) or 0)


def _clearance_seq_for_blocking(state: dict[str, Any], blocking_id: str) -> int:
    row = (state.get("clearances_by_blocking") or {}).get(blocking_id) or {}
    return int(row.get("after_round_seq", 0) or 0)


def _blocking_rounds_since_clear(
    state: dict[str, Any], blocking_id: str
) -> list[str]:
    entries = (state.get("blocking_index") or {}).get(blocking_id) or {}
    after = _clearance_seq_for_blocking(state, blocking_id)
    out = [
        rid
        for rid in entries.get("round_ids") or []
        if _round_seq_by_id(state, rid) > after
    ]
    return sorted(set(out), key=lambda rid: _round_seq_by_id(state, rid))


def _family_rounds_since_clear(
    state: dict[str, Any], family_fp: str
) -> list[dict[str, Any]]:
    entries = (state.get("family_index") or {}).get(family_fp) or {}
    after = _clearance_seq_for_family(state, family_fp)
    rows: list[dict[str, Any]] = []
    for rid in sorted(
        set(entries.get("round_ids") or []),
        key=lambda x: _round_seq_by_id(state, x),
    ):
        seq = _round_seq_by_id(state, rid)
        if seq <= after:
            continue
        row = _round_by_id(state, rid)
        if row is None:
            continue
        for finding in row.get("findings") or []:
            if finding.get("family_fingerprint") == family_fp:
                rows.append(
                    {
                        "round_id": rid,
                        "round_seq": seq,
                        "repair_kind_before": row.get("repair_kind_before"),
                        "blocking_total": row.get("blocking_total"),
                        "mechanism_root_cause_named": bool(
                            finding.get("mechanism_root_cause_named")
                        ),
                        "mechanism_root_cause_key": finding.get(
                            "mechanism_root_cause_key"
                        ),
                    }
                )
                break
    return rows


def _consecutive_instance_no_drop(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the trailing consecutive instance-repair transitions without a drop."""
    rounds = sorted(
        state.get("rounds") or [], key=lambda r: int(r.get("round_seq", 0))
    )
    streak: list[dict[str, Any]] = []
    for idx in range(1, len(rounds)):
        prev = rounds[idx - 1]
        cur = rounds[idx]
        if cur.get("repair_kind_before") != STRATEGY_INSTANCE:
            streak = []
            continue
        prev_total = int(prev.get("blocking_total", 0))
        cur_total = int(cur.get("blocking_total", 0))
        if cur_total >= prev_total:
            streak.append(
                {
                    "previous_round_id": prev.get("round_id"),
                    "round_id": cur.get("round_id"),
                    "previous_blocking_total": prev_total,
                    "blocking_total": cur_total,
                }
            )
        else:
            streak = []
    return streak


def _trigger_snapshot(
    state: dict[str, Any], blocking_id: str, family_fp: str
) -> dict[str, Any]:
    bid_rounds = _blocking_rounds_since_clear(state, blocking_id)
    family_rows = _family_rounds_since_clear(state, family_fp)
    named_rows = [r for r in family_rows if r.get("mechanism_root_cause_named")]
    repeat_after_named = False
    named_ref = None
    if named_rows:
        first_named = named_rows[0]
        named_ref = {
            "round_id": first_named["round_id"],
            "round_seq": first_named["round_seq"],
            "mechanism_root_cause_key": first_named.get(
                "mechanism_root_cause_key"
            ),
        }
        repeat_after_named = any(
            r["round_seq"] > first_named["round_seq"] for r in family_rows
        )
    no_drop = _consecutive_instance_no_drop(state)
    reasons: list[str] = []
    if len(bid_rounds) >= THRESHOLDS["same_blocking_rounds"]:
        reasons.append(REASON_SAME_BLOCKING_GE_3)
    if repeat_after_named:
        reasons.append(REASON_REPEAT_AFTER_NAMED)
    if len(no_drop) >= THRESHOLDS["consecutive_instance_repairs_no_drop"]:
        reasons.append(REASON_TWO_INSTANCE_NO_DROP)

    trajectory: list[dict[str, Any]] = []
    for row in state.get("rounds") or []:
        rid = row.get("round_id")
        seq = int(row.get("round_seq", 0))
        if seq <= min(
            _clearance_seq_for_blocking(state, blocking_id),
            _clearance_seq_for_family(state, family_fp),
        ):
            continue
        trajectory.append(
            {
                "round_id": rid,
                "round_seq": seq,
                "blocking_total": row.get("blocking_total"),
                "blocking_id_rounds": len(
                    [
                        x
                        for x in _blocking_rounds_since_clear(state, blocking_id)
                        if _round_seq_by_id(state, x) <= seq
                    ]
                ),
                "family_rounds": len(
                    [
                        x
                        for x in family_rows
                        if int(x.get("round_seq", 0)) <= seq
                    ]
                ),
                "repair_kind_before": row.get("repair_kind_before"),
                "mechanism_root_cause_named": any(
                    f.get("mechanism_root_cause_named")
                    for f in (row.get("findings") or [])
                    if f.get("family_fingerprint") == family_fp
                ),
            }
        )
    return {
        "blocking_id": blocking_id,
        "family_fingerprint": family_fp,
        "reasons": reasons,
        "same_blocking_rounds": len(bid_rounds),
        "same_blocking_round_ids": bid_rounds,
        "family_rounds": len(family_rows),
        "family_round_ids": [r["round_id"] for r in family_rows],
        "mechanism_named": named_ref,
        "repeat_after_named_mechanism": repeat_after_named,
        "consecutive_instance_no_drop_rounds": len(no_drop),
        "no_drop_transitions": no_drop,
        "thresholds": dict(THRESHOLDS),
        "trajectory": trajectory,
    }


def _write_evidence_bundle(
    work_order_dir: Path,
    state: dict[str, Any],
    snap: dict[str, Any],
    *,
    strategy_class: str,
    state_digest_before: str,
    now: str,
) -> tuple[Path, str, str]:
    seq = int(state.get("trip_seq", 0)) + 1
    fp = snap["family_fingerprint"]
    bid = snap["blocking_id"]
    evidence_dir = _state_dir(work_order_dir) / EVIDENCE_DIR_NAME
    evidence_dir.mkdir(parents=True, exist_ok=True)
    path = evidence_dir / f"trip-evidence-{seq:04d}-{fp[:12]}.json"
    related_rounds = []
    relevant_ids = set(snap.get("family_round_ids") or []) | set(
        snap.get("same_blocking_round_ids") or []
    )
    for row in state.get("rounds") or []:
        if row.get("round_id") in relevant_ids:
            related_rounds.append(copy.deepcopy(row))
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "kind": EVIDENCE_KIND,
        "generated_at_utc": now,
        "work_order": state.get("work_order"),
        "ticket": state.get("ticket"),
        "blocking_id": bid,
        "family_fingerprint": fp,
        "family_name": (
            (state.get("family_index") or {}).get(fp, {}).get("family_name")
            or ""
        ),
        "attempted_strategy_class": strategy_class,
        "trigger_snapshot": copy.deepcopy(snap),
        "review_records": related_rounds,
        "state_digest_before_trip": state_digest_before,
        "thresholds": dict(THRESHOLDS),
        "contains_rca_template": False,
        "contains_diagnosis": False,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    _write_json_atomic(path, bundle)
    digest = sha256_file(path)
    rel = path.relative_to(work_order_dir.resolve()).as_posix()
    return path, rel, digest


def _emit_trip(
    work_order_dir: Path,
    state: dict[str, Any],
    *,
    blocking_id: str,
    family_fp: str,
    snap: dict[str, Any],
    attempted_strategy_class: str,
    now: str,
    extra_reasons: list[str] | None = None,
) -> dict[str, Any]:
    reasons = list(snap.get("reasons") or [])
    for reason in extra_reasons or []:
        if reason not in reasons:
            reasons.append(reason)
    if not reasons:
        raise BreakerError(
            "BREAKER_EVALUATOR_EMPTY", "trip requested without a reason code"
        )
    state_digest_before = state.get("state_digest") or canonical_digest(
        {k: v for k, v in state.items() if k != "state_digest"}
    )
    evidence_path, evidence_rel, evidence_digest = _write_evidence_bundle(
        work_order_dir,
        state,
        {**snap, "reasons": reasons},
        strategy_class=attempted_strategy_class,
        state_digest_before=state_digest_before,
        now=now,
    )
    seq = int(state.get("trip_seq", 0)) + 1
    state["trip_seq"] = seq
    event_id = f"TRIP-{seq:04d}-{family_fp[:12]}"
    event: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": TRIP_KIND,
        "event_id": event_id,
        "event_seq": seq,
        "emitted_at_utc": now,
        "previous_event_digest": state.get("trip_event_head"),
        "work_order": state.get("work_order"),
        "ticket": state.get("ticket"),
        "blocking_id": blocking_id,
        "family_fingerprint": family_fp,
        "family_name": (
            (state.get("family_index") or {}).get(family_fp, {}).get("family_name")
            or ""
        ),
        "reason_codes": reasons,
        "attempted_strategy_class": attempted_strategy_class,
        "instance_repair_frozen": True,
        "count_trajectory": copy.deepcopy(snap.get("trajectory") or []),
        "trigger_snapshot": copy.deepcopy(snap),
        "evidence_bundle_path": evidence_rel,
        "evidence_bundle_digest": evidence_digest,
        "dispatch": {
            "recipient": "GENERAL_MANAGER",
            "action": "FREEZE_SAME_FAMILY_INSTANCE_REPAIR_AND_DISPATCH_DEPUTY",
            "owner_escalation": False,
        },
        "freeze": {
            "scope": "SAME_FAMILY_INSTANCE_REPAIR",
            "blocking_id": blocking_id,
            "family_fingerprint": family_fp,
            "instance_patch_allowed": False,
        },
        "post_trip_execution": [
            "DEPUTY_DIAGNOSE_AND_RULE",
            "GENERAL_MANAGER_RELAY",
            "CONSTRUCTION_ROOM_MECHANISM_FIX",
            "SECOND_SEAT_REVIEW",
            "HALF_OPEN_MEASURED_PROBE_BATCH",
        ],
        "unlock_rule": {
            "requires": [
                "DEPUTY_RULING_RETURNED",
                "MECHANISM_CLASS_CHANGE",
                "ONE_REVIEW_PASS",
                "HALF_OPEN_MEASURED_PROBE_BATCH_PASS",
            ],
            "requires_owner_decision": False,
        },
        "contains_rca_template": False,
        "contains_diagnosis": False,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    event["event_digest"] = canonical_digest(event)
    trip_dir = _state_dir(work_order_dir) / TRIP_DIR_NAME
    trip_dir.mkdir(parents=True, exist_ok=True)
    event_path = trip_dir / f"{event_id}.json"
    _write_json_atomic(event_path, event)
    state["trip_event_head"] = event["event_digest"]
    state["trips"].append(
        {
            "event_id": event_id,
            "event_digest": event["event_digest"],
            "emitted_at_utc": now,
            "blocking_id": blocking_id,
            "family_fingerprint": family_fp,
            "reason_codes": reasons,
            "evidence_bundle_path": evidence_rel,
            "evidence_bundle_digest": evidence_digest,
            "event_path": event_path.relative_to(
                work_order_dir.resolve()
            ).as_posix(),
            "state": "OPEN_TRIPPED",
            "attempted_strategy_class": attempted_strategy_class,
        }
    )
    state["active_trip_by_family"][family_fp] = {
        "event_id": event_id,
        "event_digest": event["event_digest"],
        "event_path": event_path.relative_to(work_order_dir.resolve()).as_posix(),
        "blocking_id": blocking_id,
        "evidence_bundle_path": evidence_rel,
        "evidence_bundle_digest": evidence_digest,
        "reason_codes": reasons,
    }
    state["mode"] = "TRIPPED"
    state["last_strategy_class"] = attempted_strategy_class
    return event


def _receipt_file_path(
    work_order_dir: Path, category: str, receipt_id: str
) -> Path:
    base = _state_dir(work_order_dir) / category
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{receipt_id}.json"


def _write_receipt(
    work_order_dir: str | Path, category: str, receipt_id: str, payload: dict[str, Any]
) -> Path:
    root = Path(work_order_dir).resolve()
    path = _receipt_file_path(root, category, receipt_id)
    _write_json_atomic(path, payload)
    return path


def _fail_closed(
    work_order_dir: str | Path | None,
    *,
    code: str,
    reasons: list[str],
    detail: str,
    work_order: str | None = None,
    blocking_id: str | None = None,
    family_fp: str | None = None,
    strategy_class: str | None = None,
) -> dict[str, Any]:
    now = utcnow()
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": FAIL_CLOSED_KIND,
        "generated_at_utc": now,
        "work_order": work_order,
        "blocking_id": blocking_id,
        "family_fingerprint": family_fp,
        "strategy_class": strategy_class,
        "allowed": False,
        "instance_patch_allowed": False,
        "code": code,
        "reasons": sorted(set(reasons)),
        "detail": detail,
        "fail_closed": True,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    if work_order_dir is not None and str(work_order_dir).strip():
        try:
            rid = "FAIL-" + out["receipt_digest"][:16]
            out["receipt_path"] = str(
                _write_receipt(work_order_dir, FAIL_CLOSED_DIR_NAME, rid, out)
                .resolve()
            )
        except Exception:  # noqa: BLE001
            pass
    return out


def record_review_round(
    work_order_dir: str | Path,
    *,
    round_id: str,
    blocking_findings: list[dict[str, Any]],
    work_order_id: str | None = None,
    ticket_id: str | None = None,
    blocking_total: int | None = None,
    repair_kind_before: str | None = None,
    probe_batch_result: str | None = None,
    recorded_at_utc: str | None = None,
    lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
) -> dict[str, Any]:
    """Persist one review round into the work-order breaker state."""
    root = Path(work_order_dir).resolve()
    now = recorded_at_utc or utcnow()
    try:
        round_id = _require_text(round_id, "round_id")
        if repair_kind_before not in ALLOWED_REPAIR_KINDS_BEFORE:
            raise BreakerError(
                "BREAKER_INPUT_INVALID",
                f"repair_kind_before invalid: {repair_kind_before!r}",
            )
        if probe_batch_result not in (None, "PASS", "FAIL"):
            raise BreakerError(
                "BREAKER_INPUT_INVALID", "probe_batch_result must be PASS/FAIL"
            )
        if not isinstance(blocking_findings, list):
            raise BreakerError(
                "BREAKER_INPUT_INVALID", "blocking_findings must be a list"
            )
        findings = [_normalize_blocking_finding(f) for f in blocking_findings]
        if blocking_total is None:
            blocking_total = len(findings)
        if (
            isinstance(blocking_total, bool)
            or not isinstance(blocking_total, int)
            or blocking_total < 0
            or blocking_total < len(findings)
        ):
            raise BreakerError(
                "BREAKER_INPUT_INVALID",
                "blocking_total must be an integer >= len(blocking_findings)",
            )
        state_path = resolve_state_path(root)
        with _state_lock(_state_dir(root) / ".state.lock", lock_timeout_s):
            if state_path.is_file():
                state = _load_state_file(state_path)
            else:
                if not work_order_id or not str(work_order_id).strip():
                    raise BreakerError(
                        "WORK_ORDER_ID_REQUIRED",
                        "work_order_id is required when creating breaker state",
                    )
                state = _initial_state(
                    str(work_order_id).strip(), ticket_id, now
                )
            if state.get("work_order") != (work_order_id or state.get("work_order")):
                raise BreakerError(
                    "WORK_ORDER_MISMATCH",
                    "state work_order does not match requested work order",
                )
            content = {
                "round_id": round_id,
                "blocking_total": blocking_total,
                "repair_kind_before": repair_kind_before,
                "probe_batch_result": probe_batch_result,
                "findings": findings,
            }
            content_digest = canonical_digest(content)
            existing = _round_by_id(state, round_id)
            if existing is not None:
                if existing.get("content_digest") != content_digest:
                    raise BreakerError(
                        "ROUND_ID_CONFLICT",
                        "same round_id was already recorded with different content",
                    )
                return {
                    "schema_version": SCHEMA_VERSION,
                    "kind": ROUND_RECEIPT_KIND,
                    "ok": True,
                    "duplicate": True,
                    "round_id": round_id,
                    "round_seq": existing.get("round_seq"),
                    "mode": state.get("mode"),
                    "state_digest": state.get("state_digest"),
                    "state_path": str(state_path),
                    "claim_ceiling": CLAIM_CEILING,
                }
            state["round_seq"] = int(state.get("round_seq", 0)) + 1
            seq = state["round_seq"]
            row = {
                "round_id": round_id,
                "round_seq": seq,
                "recorded_at_utc": now,
                "blocking_total": blocking_total,
                "repair_kind_before": repair_kind_before,
                "probe_batch_result": probe_batch_result,
                "findings": findings,
                "content_digest": content_digest,
            }
            state["rounds"].append(row)
            for finding in findings:
                bid = finding["blocking_id"]
                fp = finding["family_fingerprint"]
                bidx = state["blocking_index"].setdefault(
                    bid, {"round_ids": [], "family_fingerprints": []}
                )
                if round_id not in bidx["round_ids"]:
                    bidx["round_ids"].append(round_id)
                if fp not in bidx["family_fingerprints"]:
                    bidx["family_fingerprints"].append(fp)
                fidx = state["family_index"].setdefault(
                    fp,
                    {
                        "round_ids": [],
                        "blocking_ids": [],
                        "family_name": finding.get("family_name") or "",
                        "mechanism_named_round_id": None,
                        "mechanism_named_round_seq": None,
                        "mechanism_root_cause_keys": [],
                    },
                )
                if round_id not in fidx["round_ids"]:
                    fidx["round_ids"].append(round_id)
                if bid not in fidx["blocking_ids"]:
                    fidx["blocking_ids"].append(bid)
                if finding.get("family_name") and not fidx.get("family_name"):
                    fidx["family_name"] = finding["family_name"]
                if finding.get("mechanism_root_cause_named"):
                    if fidx.get("mechanism_named_round_seq") is None:
                        fidx["mechanism_named_round_id"] = round_id
                        fidx["mechanism_named_round_seq"] = seq
                    key = finding.get("mechanism_root_cause_key")
                    if key and key not in fidx["mechanism_root_cause_keys"]:
                        fidx["mechanism_root_cause_keys"].append(key)
            if (
                state.get("mode") == "HALF_OPEN_PROBE_RUNNING"
                and repair_kind_before == STRATEGY_PROBE_BATCH
            ):
                ho = state.get("half_open") or {}
                target_bid = ho.get("blocking_id")
                target_fp = ho.get("family_fingerprint")
                family_blocked = any(
                    f["blocking_id"] == target_bid
                    and f["family_fingerprint"] == target_fp
                    for f in findings
                )
                if (
                    blocking_total == 0
                    and probe_batch_result == "PASS"
                    and not family_blocked
                ):
                    state["mode"] = "OPEN_CLEARED"
                    clearance = {
                        "after_round_id": round_id,
                        "after_round_seq": seq,
                        "blocking_id": target_bid,
                        "family_fingerprint": target_fp,
                        "cleared_at_utc": now,
                    }
                    state.setdefault("clearances_by_family", {})[target_fp] = clearance
                    state.setdefault("clearances_by_blocking", {})[target_bid] = clearance
                    state["half_open"] = {**ho, "probe_result": "PASS", "closed_at_utc": now}
                    state.get("active_trip_by_family", {}).pop(target_fp, None)
                    for trip_row in state.get("trips") or []:
                        if (
                            trip_row.get("family_fingerprint") == target_fp
                            and trip_row.get("state") == "OPEN_TRIPPED"
                        ):
                            trip_row["state"] = "CLEARED"
                else:
                    snap = _trigger_snapshot(state, target_bid, target_fp)
                    snap["reasons"] = [REASON_HALF_OPEN_PROBE_FAILED]
                    _emit_trip(
                        root,
                        state,
                        blocking_id=target_bid,
                        family_fp=target_fp,
                        snap=snap,
                        attempted_strategy_class=STRATEGY_PROBE_BATCH,
                        now=now,
                        extra_reasons=[REASON_HALF_OPEN_PROBE_FAILED],
                    )
            state = _save_state(root, state, now)
            return {
                "schema_version": SCHEMA_VERSION,
                "kind": ROUND_RECEIPT_KIND,
                "ok": True,
                "duplicate": False,
                "round_id": round_id,
                "round_seq": seq,
                "mode": state.get("mode"),
                "state_digest": state.get("state_digest"),
                "state_path": str(state_path),
                "blocking_rounds": {
                    bid: len(_blocking_rounds_since_clear(state, bid))
                    for bid in state.get("blocking_index", {})
                },
                "family_counts": {
                    fp: len(_family_rounds_since_clear(state, fp))
                    for fp in state.get("family_index", {})
                },
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            }
    except BreakerError as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": ROUND_RECEIPT_KIND,
            "ok": False,
            "code": exc.code,
            "detail": exc.message,
            "round_id": round_id if isinstance(round_id, str) else None,
            "claim_ceiling": CLAIM_CEILING,
        }


def _snapshot_for_state_only(
    state: dict[str, Any], blocking_id: str, family_fp: str
) -> dict[str, Any]:
    return _trigger_snapshot(state, blocking_id, family_fp)


def _evaluate_instance_triggers(
    state: dict[str, Any], blocking_id: str, family_fp: str
) -> dict[str, Any]:
    """Pure evaluator used by admission (tests inject timeout/empty faults)."""
    return _snapshot_for_state_only(state, blocking_id, family_fp)


def _deny_receipt(
    *,
    work_order: str | None,
    blocking_id: str | None,
    family_fp: str | None,
    strategy_class: str | None,
    code: str,
    reasons: list[str],
    snap: dict[str, Any] | None = None,
    trip: dict[str, Any] | None = None,
    state: dict[str, Any] | None = None,
    state_path: Path | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": ADMISSION_KIND,
        "ok": False,
        "admission_id": None,
        "work_order": work_order,
        "blocking_id": blocking_id,
        "family_fingerprint": family_fp,
        "strategy_class": strategy_class,
        "allowed": False,
        "instance_patch_allowed": False,
        "code": code,
        "reasons": sorted(set(reasons)),
        "fail_closed": False,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if snap is not None:
        out["counts"] = {
            "same_blocking_rounds": snap.get("same_blocking_rounds"),
            "family_rounds": snap.get("family_rounds"),
            "repeat_after_named_mechanism": snap.get(
                "repeat_after_named_mechanism"
            ),
            "consecutive_instance_no_drop_rounds": snap.get(
                "consecutive_instance_no_drop_rounds"
            ),
            "thresholds": snap.get("thresholds"),
        }
        out["count_trajectory"] = copy.deepcopy(snap.get("trajectory") or [])
    if trip is not None:
        out["trip_event_id"] = trip.get("event_id")
        out["trip_event_digest"] = trip.get("event_digest")
        out["trip_event_path"] = trip.get("event_path")
        out["evidence_bundle_path"] = trip.get("evidence_bundle_path")
        out["evidence_bundle_digest"] = trip.get("evidence_bundle_digest")
    if state is not None:
        out["state_digest"] = state.get("state_digest")
        out["state_mode"] = state.get("mode")
        out["instance_repair_frozen"] = state.get("mode") == "TRIPPED"
        if state.get("mode") == "TRIPPED":
            activ = (state.get("active_trip_by_family") or {}).get(
                family_fp or ""
            )
            if activ:
                out.setdefault("trip_event_id", activ.get("event_id"))
                out.setdefault("trip_event_digest", activ.get("event_digest"))
                out.setdefault("trip_event_path", activ.get("event_path"))
                out.setdefault(
                    "evidence_bundle_path", activ.get("evidence_bundle_path")
                )
                out.setdefault(
                    "evidence_bundle_digest", activ.get("evidence_bundle_digest")
                )
    if state_path is not None:
        out["state_path"] = str(state_path)
    if extra:
        out.update(extra)
    out["receipt_digest"] = canonical_digest(out)
    return out


def _validate_deputy_ruling(
    ruling: Any,
    *,
    work_order: str,
    blocking_id: str,
    family_fp: str,
) -> dict[str, Any]:
    if not isinstance(ruling, dict):
        raise BreakerError(
            "DEPUTY_RULING_REQUIRED", "deputy ruling object is required after trip"
        )
    if ruling.get("kind") != "DEPUTY_RULING":
        raise BreakerError(
            "DEPUTY_RULING_INVALID", "deputy ruling kind must be DEPUTY_RULING"
        )
    if ruling.get("work_order") != work_order:
        raise BreakerError(
            "DEPUTY_RULING_INVALID", "deputy ruling work_order mismatch"
        )
    if ruling.get("blocking_id") != blocking_id:
        raise BreakerError(
            "DEPUTY_RULING_INVALID", "deputy ruling blocking_id mismatch"
        )
    if ruling.get("family_fingerprint") != family_fp:
        raise BreakerError(
            "DEPUTY_RULING_INVALID", "deputy ruling family fingerprint mismatch"
        )
    ruling_id = _require_text(ruling.get("ruling_id"), "ruling_id")
    verdict = _require_text(ruling.get("verdict"), "verdict").upper()
    if verdict not in (
        "APPROVED",
        "MECHANISM_CHANGE_REQUIRED",
        "MECHANISM_FIX_REQUIRED",
        "RULING_ISSUED",
    ):
        raise BreakerError(
            "DEPUTY_RULING_INVALID",
            "deputy ruling verdict must be an explicit approved final ruling",
        )
    if ruling.get("mechanism_change_required") is not True:
        raise BreakerError(
            "DEPUTY_RULING_INVALID",
            "post-trip ruling must require a mechanism-class change",
        )
    # Presence of these fields is required so the this-ticket contract is
    # auditable, but AES never generates or interprets their free text.
    _require_text(ruling.get("diagnosis_summary"), "diagnosis_summary")
    _require_text(ruling.get("ruling"), "ruling")
    return {
        "ruling_id": ruling_id,
        "verdict": verdict,
        "ruling_digest": canonical_digest(ruling),
        "raw": copy.deepcopy(ruling),
        "recorded_at_utc": utcnow(),
    }


def _admit_repair_impl(
    work_order_dir: Path,
    *,
    blocking_id: str,
    finding: dict[str, Any],
    strategy_class: str,
    deputy_ruling: dict[str, Any] | None,
    action_id: str | None,
    lock_timeout_s: float,
) -> dict[str, Any]:
    now = utcnow()
    normalized_finding = _normalize_blocking_finding(finding)
    if normalized_finding["blocking_id"] != blocking_id:
        raise BreakerError(
            "BLOCKING_ID_MISMATCH",
            "admission blocking_id does not match finding.blocking_id",
        )
    family_fp = normalized_finding["family_fingerprint"]
    state_path = resolve_state_path(work_order_dir)
    with _state_lock(_state_dir(work_order_dir) / ".state.lock", lock_timeout_s):
        state = _load_state_file(state_path)
        work_order = str(state.get("work_order"))
        if state.get("mode") == "HALF_OPEN_PROBE_RUNNING":
            ho = state.get("half_open") or {}
            exp = ho.get("expires_at_epoch")
            if isinstance(exp, (int, float)) and _now_epoch() > float(exp):
                snap = _trigger_snapshot(state, blocking_id, family_fp)
                snap["reasons"] = [REASON_HALF_OPEN_TIMEOUT]
                trip = _emit_trip(
                    work_order_dir,
                    state,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    snap=snap,
                    attempted_strategy_class=strategy_class,
                    now=now,
                    extra_reasons=[REASON_HALF_OPEN_TIMEOUT],
                )
                state = _save_state(work_order_dir, state, now)
                trip_rel = (
                    _state_dir(work_order_dir)
                    / TRIP_DIR_NAME
                    / f"{trip.get('event_id')}.json"
                ).resolve().relative_to(work_order_dir.resolve()).as_posix()
                out = _deny_receipt(
                    work_order=str(state.get("work_order")),
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    strategy_class=strategy_class,
                    code="CIRCUIT_BREAKER_TRIPPED",
                    reasons=[REASON_HALF_OPEN_TIMEOUT],
                    snap=snap,
                    trip={
                        "event_id": trip.get("event_id"),
                        "event_digest": trip.get("event_digest"),
                        "event_path": trip_rel,
                        "evidence_bundle_path": trip.get(
                            "evidence_bundle_path"
                        ),
                        "evidence_bundle_digest": trip.get(
                            "evidence_bundle_digest"
                        ),
                    },
                    state=state,
                    state_path=state_path,
                    extra={
                        "forced_strategy_class_change": True,
                        "next_action": "GM_REPORT_AND_MAINTAIN_BLOCK",
                    },
                )
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
        if strategy_class == STRATEGY_INSTANCE:
            if state.get("mode") == "TRIPPED":
                activ = (state.get("active_trip_by_family") or {}).get(family_fp)
                if activ:
                    out = _deny_receipt(
                        work_order=work_order,
                        blocking_id=blocking_id,
                        family_fp=family_fp,
                        strategy_class=strategy_class,
                        code="CIRCUIT_BREAKER_TRIPPED",
                        reasons=activ.get("reason_codes") or ["CIRCUIT_BREAKER_TRIPPED"],
                        state=state,
                        state_path=state_path,
                    )
                    return _record_admission_from_receipt(
                        work_order_dir, state, out, action_id
                    )
                # A trip without an active family record is still not allowed.
                out = _deny_receipt(
                    work_order=work_order,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    strategy_class=strategy_class,
                    code="CIRCUIT_BREAKER_TRIPPED",
                    reasons=["CIRCUIT_BREAKER_TRIPPED"],
                    state=state,
                    state_path=state_path,
                )
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            if state.get("mode") not in ("OPEN", "OPEN_CLEARED"):
                raise BreakerError(
                    "BREAKER_STATE_MODE_BLOCK",
                    f"instance repair not allowed in mode {state.get('mode')}",
                )
            snap = _evaluate_instance_triggers(state, blocking_id, family_fp)
            if not isinstance(snap, dict) or not snap or "reasons" not in snap:
                raise BreakerError(
                    "BREAKER_EVALUATOR_EMPTY",
                    "trigger evaluator returned an empty or malformed result",
                )
            if snap.get("reasons"):
                trip = _emit_trip(
                    work_order_dir,
                    state,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    snap=snap,
                    attempted_strategy_class=strategy_class,
                    now=now,
                )
                state = _save_state(work_order_dir, state, now)
                out = _deny_receipt(
                    work_order=work_order,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    strategy_class=strategy_class,
                    code="CIRCUIT_BREAKER_TRIPPED",
                    reasons=snap.get("reasons") or [],
                    snap=snap,
                    trip={
                        "event_id": trip.get("event_id"),
                        "event_digest": trip.get("event_digest"),
                        "event_path": (
                            _state_dir(work_order_dir)
                            / TRIP_DIR_NAME
                            / f"{trip.get('event_id')}.json"
                        )
                        .resolve()
                        .relative_to(work_order_dir.resolve())
                        .as_posix(),
                        "evidence_bundle_path": trip.get("evidence_bundle_path"),
                        "evidence_bundle_digest": trip.get("evidence_bundle_digest"),
                    },
                    state=state,
                    state_path=state_path,
                    extra={
                        "forced_strategy_class_change": True,
                        "next_action": "GM_FREEZE_AND_DISPATCH_DEPUTY",
                    },
                )
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            # Allowed instance patch.
            out = {
                "schema_version": SCHEMA_VERSION,
                "kind": ADMISSION_KIND,
                "ok": True,
                "work_order": work_order,
                "blocking_id": blocking_id,
                "family_fingerprint": family_fp,
                "strategy_class": strategy_class,
                "allowed": True,
                "instance_patch_allowed": True,
                "code": "INSTANCE_REPAIR_ALLOWED",
                "reasons": [],
                "counts": {
                    "same_blocking_rounds": snap.get("same_blocking_rounds"),
                    "family_rounds": snap.get("family_rounds"),
                    "repeat_after_named_mechanism": snap.get(
                        "repeat_after_named_mechanism"
                    ),
                    "consecutive_instance_no_drop_rounds": snap.get(
                        "consecutive_instance_no_drop_rounds"
                    ),
                    "thresholds": snap.get("thresholds"),
                },
                "state_digest": state.get("state_digest"),
                "state_mode": state.get("mode"),
                "state_path": str(state_path),
                "instance_repair_frozen": False,
                "fail_closed": False,
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            }
            state["last_strategy_class"] = strategy_class
            return _record_admission_from_receipt(
                work_order_dir, state, out, action_id
            )

        if strategy_class == STRATEGY_MECHANISM:
            if state.get("mode") in ("TRIPPED", "MECHANISM_CHANGE_IN_PROGRESS"):
                if state.get("mode") == "MECHANISM_CHANGE_IN_PROGRESS":
                    out = _deny_receipt(
                        work_order=work_order,
                        blocking_id=blocking_id,
                        family_fp=family_fp,
                        strategy_class=strategy_class,
                        code="MECHANISM_CHANGE_ALREADY_ACTIVE",
                        reasons=["MECHANISM_CHANGE_ALREADY_ACTIVE"],
                        state=state,
                        state_path=state_path,
                    )
                    return _record_admission_from_receipt(
                        work_order_dir, state, out, action_id
                    )
                valid = _validate_deputy_ruling(
                    deputy_ruling,
                    work_order=work_order,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                )
                state["deputy_rulings"].append(valid)
                state["mode"] = "MECHANISM_CHANGE_IN_PROGRESS"
                state["half_open"] = {
                    "deputy_ruling_digest": valid["ruling_digest"],
                    "deputy_ruling_id": valid["ruling_id"],
                    "blocking_id": blocking_id,
                    "family_fingerprint": family_fp,
                    "failed_strategy_class": state.get("last_strategy_class")
                    or STRATEGY_INSTANCE,
                    "mechanism_admitted_after_round_seq": int(
                        state.get("round_seq", 0)
                    ),
                }
                out = {
                    "schema_version": SCHEMA_VERSION,
                    "kind": ADMISSION_KIND,
                    "ok": True,
                    "work_order": work_order,
                    "blocking_id": blocking_id,
                    "family_fingerprint": family_fp,
                    "strategy_class": strategy_class,
                    "allowed": True,
                    "instance_patch_allowed": False,
                    "code": "MECHANISM_REPAIR_ALLOWED_AFTER_TRIP",
                    "reasons": [],
                    "deputy_ruling_id": valid["ruling_id"],
                    "deputy_ruling_digest": valid["ruling_digest"],
                    "state_digest": state.get("state_digest"),
                    "state_mode": state.get("mode"),
                    "state_path": str(state_path),
                    "instance_repair_frozen": True,
                    "fail_closed": False,
                    "next_action": "CONSTRUCTION_ROOM_MECHANISM_FIX_THEN_SECOND_SEAT_REVIEW",
                    "claim_ceiling": CLAIM_CEILING,
                    "host_authenticity_verified": False,
                }
                state["last_strategy_class"] = strategy_class
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            if state.get("mode") in ("OPEN", "OPEN_CLEARED"):
                out = {
                    "schema_version": SCHEMA_VERSION,
                    "kind": ADMISSION_KIND,
                    "ok": True,
                    "work_order": work_order,
                    "blocking_id": blocking_id,
                    "family_fingerprint": family_fp,
                    "strategy_class": strategy_class,
                    "allowed": True,
                    "instance_patch_allowed": False,
                    "code": "MECHANISM_REPAIR_ALLOWED",
                    "reasons": [],
                    "state_digest": state.get("state_digest"),
                    "state_mode": state.get("mode"),
                    "state_path": str(state_path),
                    "instance_repair_frozen": False,
                    "fail_closed": False,
                    "claim_ceiling": CLAIM_CEILING,
                    "host_authenticity_verified": False,
                }
                state["last_strategy_class"] = strategy_class
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            raise BreakerError(
                "BREAKER_STATE_MODE_BLOCK",
                f"mechanism repair not allowed in mode {state.get('mode')}",
            )

        if strategy_class == STRATEGY_PROBE_BATCH:
            ho = state.get("half_open") or {}
            if state.get("mode") != "HALF_OPEN":
                out = _deny_receipt(
                    work_order=work_order,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    strategy_class=strategy_class,
                    code="HALF_OPEN_REQUIRED",
                    reasons=["HALF_OPEN_REQUIRED"],
                    state=state,
                    state_path=state_path,
                )
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            if (
                ho.get("blocking_id") != blocking_id
                or ho.get("family_fingerprint") != family_fp
            ):
                out = _deny_receipt(
                    work_order=work_order,
                    blocking_id=blocking_id,
                    family_fp=family_fp,
                    strategy_class=strategy_class,
                    code="HALF_OPEN_FAMILY_MISMATCH",
                    reasons=["HALF_OPEN_FAMILY_MISMATCH"],
                    state=state,
                    state_path=state_path,
                )
                return _record_admission_from_receipt(
                    work_order_dir, state, out, action_id
                )
            timeout_s = float(ho.get("timeout_seconds") or DEFAULT_HALF_OPEN_TIMEOUT_S)
            ho["expires_at_epoch"] = _now_epoch() + timeout_s
            ho["expires_at_utc"] = _iso_from_epoch(ho["expires_at_epoch"])
            state["mode"] = "HALF_OPEN_PROBE_RUNNING"
            out = {
                "schema_version": SCHEMA_VERSION,
                "kind": ADMISSION_KIND,
                "ok": True,
                "work_order": work_order,
                "blocking_id": blocking_id,
                "family_fingerprint": family_fp,
                "strategy_class": strategy_class,
                "allowed": True,
                "instance_patch_allowed": False,
                "code": "HALF_OPEN_PROBE_BATCH_ALLOWED",
                "reasons": [],
                "state_digest": state.get("state_digest"),
                "state_mode": state.get("mode"),
                "state_path": str(state_path),
                "instance_repair_frozen": True,
                "fail_closed": False,
                "half_open_expires_at_utc": ho["expires_at_utc"],
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            }
            state["last_strategy_class"] = strategy_class
            return _record_admission_from_receipt(
                work_order_dir, state, out, action_id
            )

        raise BreakerError(
            "BREAKER_INPUT_INVALID",
            f"unknown strategy_class: {strategy_class!r}",
        )


def _record_admission_from_receipt(
    work_order_dir: Path,
    state: dict[str, Any],
    receipt: dict[str, Any],
    action_id: str | None,
) -> dict[str, Any]:
    now = utcnow()
    state["admission_seq"] = int(state.get("admission_seq", 0)) + 1
    seq = state["admission_seq"]
    admission_id = f"ADM-{seq:04d}"
    out = copy.deepcopy(receipt)
    out["admission_id"] = admission_id
    if action_id:
        out["action_id"] = str(action_id)
    out["recorded_at_utc"] = now
    out["state_digest"] = state.get("state_digest")
    out["receipt_digest"] = canonical_digest(
        {k: v for k, v in out.items() if k != "receipt_digest"}
    )
    state["admissions"].append(
        {
            "admission_id": admission_id,
            "receipt_digest": out["receipt_digest"],
            "action_id": action_id,
            "allowed": out.get("allowed"),
            "code": out.get("code"),
            "blocking_id": out.get("blocking_id"),
            "family_fingerprint": out.get("family_fingerprint"),
            "strategy_class": out.get("strategy_class"),
            "recorded_at_utc": now,
        }
    )
    saved = _save_state(work_order_dir, state, now)
    out["state_digest"] = saved.get("state_digest")
    out["receipt_digest"] = canonical_digest(
        {k: v for k, v in out.items() if k != "receipt_digest"}
    )
    out["receipt_path"] = str(
        _write_receipt(
            work_order_dir, ADMISSION_DIR_NAME, admission_id, out
        ).resolve()
    )
    return out


def admit_repair(
    work_order_dir: str | Path,
    *,
    blocking_id: str,
    finding: dict[str, Any],
    strategy_class: str,
    deputy_ruling: dict[str, Any] | None = None,
    action_id: str | None = None,
    lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
) -> dict[str, Any]:
    """The sole repair-admission enforcement point.

    All failures, including evaluator timeout/empty output and state-file
    corruption, return a structured denial (``allowed=false``).
    """
    root = Path(work_order_dir).resolve() if work_order_dir else None
    bid = None
    fp = None
    try:
        if root is None:
            raise BreakerError(
                "WORK_ORDER_DIR_REQUIRED", "work_order_dir is required"
            )
        bid = normalize_blocking_id(blocking_id)
        if strategy_class not in ALLOWED_STRATEGY_CLASSES:
            raise BreakerError(
                "BREAKER_INPUT_INVALID",
                f"strategy_class invalid: {strategy_class!r}",
            )
        # Derive the family fingerprint early so denials can still carry it.
        fp, _identity = compute_family_fingerprint(finding)
        return _admit_repair_impl(
            root,
            blocking_id=bid,
            finding=finding,
            strategy_class=strategy_class,
            deputy_ruling=deputy_ruling,
            action_id=action_id,
            lock_timeout_s=lock_timeout_s,
        )
    except TimeoutError as exc:
        return _fail_closed(
            root,
            code="BREAKER_FAIL_CLOSED",
            reasons=["EVALUATOR_TIMEOUT"],
            detail=str(exc) or "evaluator timeout",
            blocking_id=bid,
            family_fp=fp,
            strategy_class=strategy_class,
        )
    except BreakerError as exc:
        code = exc.code
        if code in (
            "BREAKER_STATE_MISSING",
            "BREAKER_STATE_UNREADABLE",
            "BREAKER_STATE_CORRUPT",
            "BREAKER_EVALUATOR_EMPTY",
            "BREAKER_STATE_LOCK_TIMEOUT",
            "WORK_ORDER_DIR_REQUIRED",
        ):
            return _fail_closed(
                root,
                code="BREAKER_FAIL_CLOSED",
                reasons=[code],
                detail=exc.message,
                blocking_id=bid,
                family_fp=fp,
                strategy_class=strategy_class,
            )
        return _deny_receipt(
            work_order=None,
            blocking_id=bid,
            family_fp=fp,
            strategy_class=strategy_class,
            code=code,
            reasons=[code],
            state_path=resolve_state_path(root) if root else None,
            extra={"detail": exc.message, "fail_closed": True},
        )
    except Exception as exc:  # noqa: BLE001
        return _fail_closed(
            root,
            code="BREAKER_FAIL_CLOSED",
            reasons=["EVALUATOR_EXCEPTION:" + type(exc).__name__],
            detail=str(exc),
            blocking_id=bid,
            family_fp=fp,
            strategy_class=strategy_class,
        )


def inspect_state(work_order_dir: str | Path) -> dict[str, Any]:
    """Read-only, cross-session/cross-room view of persisted breaker state."""
    try:
        path = resolve_state_path(work_order_dir)
        state = _load_state_file(path)
        active_trips = copy.deepcopy(state.get("active_trip_by_family") or {})
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_CIRCUIT_BREAKER_STATE_VIEW",
            "ok": True,
            "state_path": str(path),
            "work_order": state.get("work_order"),
            "ticket": state.get("ticket"),
            "mode": state.get("mode"),
            "state_digest": state.get("state_digest"),
            "round_seq": state.get("round_seq"),
            "trip_count": len(state.get("trips") or []),
            "active_trips": active_trips,
            "blocking_rounds": {
                bid: len(_blocking_rounds_since_clear(state, bid))
                for bid in state.get("blocking_index", {})
            },
            "family_rounds": {
                fp: len(_family_rounds_since_clear(state, fp))
                for fp in state.get("family_index", {})
            },
            "thresholds": dict(THRESHOLDS),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    except BreakerError as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_CIRCUIT_BREAKER_STATE_VIEW",
            "ok": False,
            "code": "BREAKER_FAIL_CLOSED",
            "reasons": [exc.code],
            "detail": exc.message,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }


def half_open_unlock(
    work_order_dir: str | Path,
    *,
    deputy_ruling: dict[str, Any],
    mechanism_change: dict[str, Any],
    review_pass: dict[str, Any],
    probe_batch_plan: dict[str, Any],
    lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S,
) -> dict[str, Any]:
    """Validate deputy ruling + mechanism change + one passing review.

    A successful call only moves the state to ``HALF_OPEN``.  One measured
    probe batch still has to be admitted and pass before the family clears.
    """
    root = Path(work_order_dir).resolve()
    now = utcnow()
    try:
        path = resolve_state_path(root)
        with _state_lock(_state_dir(root) / ".state.lock", lock_timeout_s):
            state = _load_state_file(path)
            if state.get("mode") != "MECHANISM_CHANGE_IN_PROGRESS":
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    f"unlock requires MECHANISM_CHANGE_IN_PROGRESS, got {state.get('mode')}",
                )
            ho = state.get("half_open") or {}
            bid = normalize_blocking_id(ho.get("blocking_id"))
            fp = ho.get("family_fingerprint")
            if not isinstance(fp, str) or len(fp) != 64:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "active family fingerprint missing"
                )
            ruling = _validate_deputy_ruling(
                deputy_ruling,
                work_order=str(state.get("work_order")),
                blocking_id=bid,
                family_fp=fp,
            )
            if ruling["ruling_digest"] != ho.get("deputy_ruling_digest"):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "deputy ruling does not match the ruling used at mechanism admission",
                )
            if not isinstance(mechanism_change, dict):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "mechanism change receipt required"
                )
            if mechanism_change.get("kind") != "MECHANISM_CHANGE_RECEIPT":
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change receipt kind mismatch",
                )
            if mechanism_change.get("work_order") != state.get("work_order"):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change work_order mismatch",
                )
            if (
                mechanism_change.get("blocking_id") != bid
                or mechanism_change.get("family_fingerprint") != fp
            ):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change family mismatch",
                )
            if mechanism_change.get("implemented") is not True:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change must be implemented=true",
                )
            before = mechanism_change.get("from_strategy_class")
            after = mechanism_change.get("to_strategy_class")
            if (
                not isinstance(before, str)
                or not before.strip()
                or not isinstance(after, str)
                or not after.strip()
                or before.strip() == after.strip()
                or after.strip() == ho.get("failed_strategy_class")
                or after.strip() == STRATEGY_INSTANCE
            ):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change must switch to a new non-instance strategy class",
                )
            if not isinstance(review_pass, dict):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "review pass receipt required"
                )
            if review_pass.get("kind") != "SECOND_SEAT_REVIEW_RECEIPT":
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "review pass receipt kind mismatch",
                )
            if review_pass.get("verdict") != "PASS" or review_pass.get("blocking_count") != 0:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "mechanism change review must be PASS with blocking_count=0",
                )
            if review_pass.get("work_order") != state.get("work_order"):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "review pass work_order mismatch"
                )
            if review_pass.get("family_fingerprint") != fp:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "review pass family mismatch"
                )
            review_round_id = review_pass.get("review_round_id")
            if not isinstance(review_round_id, str) or not review_round_id.strip():
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "review pass must bind a recorded review_round_id",
                )
            after_seq = int(
                ho.get("mechanism_admitted_after_round_seq", 0) or 0
            )
            recorded_pass = None
            for row in state.get("rounds") or []:
                if (
                    row.get("round_id") == review_round_id
                    and int(row.get("round_seq", 0)) > after_seq
                    and row.get("repair_kind_before") == STRATEGY_MECHANISM
                    and int(row.get("blocking_total", -1)) == 0
                    and not any(
                        f.get("blocking_id") == bid
                        and f.get("family_fingerprint") == fp
                        for f in (row.get("findings") or [])
                    )
                ):
                    recorded_pass = row
                    break
            if recorded_pass is None:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "no recorded mechanism-change review PASS round matches the receipt",
                )
            mech_digest = canonical_digest(mechanism_change)
            if review_pass.get("mechanism_change_digest") != mech_digest:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "review pass is not bound to the mechanism change",
                )
            if not isinstance(probe_batch_plan, dict):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "measured probe-batch plan required",
                )
            if probe_batch_plan.get("kind") != "HALF_OPEN_PROBE_BATCH_PLAN":
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "probe batch plan kind mismatch",
                )
            if probe_batch_plan.get("work_order") != state.get("work_order"):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "probe batch work_order mismatch"
                )
            if (
                probe_batch_plan.get("blocking_id") != bid
                or probe_batch_plan.get("family_fingerprint") != fp
            ):
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED", "probe batch family mismatch"
                )
            probes = probe_batch_plan.get("probes")
            if isinstance(probes, bool) or not isinstance(probes, int) or probes < 1:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "probe batch must contain at least one measured probe",
                )
            if probe_batch_plan.get("measurement_required") is not True:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "probe batch must require measurement",
                )
            timeout_s = float(
                probe_batch_plan.get("timeout_seconds")
                or DEFAULT_HALF_OPEN_TIMEOUT_S
            )
            if timeout_s <= 0:
                raise BreakerError(
                    "HALF_OPEN_UNLOCK_REJECTED",
                    "probe batch timeout must be positive",
                )
            state["half_open"] = {
                **ho,
                "deputy_ruling_digest": ruling["ruling_digest"],
                "mechanism_change_digest": mech_digest,
                "mechanism_change_to_strategy_class": after.strip(),
                "review_pass_digest": canonical_digest(review_pass),
                "review_round_id": review_round_id,
                "probe_batch_plan_digest": canonical_digest(probe_batch_plan),
                "probe_batch_plan": copy.deepcopy(probe_batch_plan),
                "probe_batch_probes": probes,
                "timeout_seconds": timeout_s,
                "unlocked_at_utc": now,
            }
            state["mode"] = "HALF_OPEN"
            saved = _save_state(root, state, now)
            out = {
                "schema_version": SCHEMA_VERSION,
                "kind": "AES_CIRCUIT_BREAKER_HALF_OPEN_RECEIPT",
                "ok": True,
                "work_order": state.get("work_order"),
                "blocking_id": bid,
                "family_fingerprint": fp,
                "mode": state.get("mode"),
                "deputy_ruling_digest": ruling["ruling_digest"],
                "mechanism_change_digest": mech_digest,
                "review_pass_digest": canonical_digest(review_pass),
                "probe_batch_plan_digest": canonical_digest(probe_batch_plan),
                "state_digest": saved.get("state_digest"),
                "state_path": str(path),
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            }
            out["receipt_digest"] = canonical_digest(out)
            return out
    except BreakerError as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_CIRCUIT_BREAKER_HALF_OPEN_RECEIPT",
            "ok": False,
            "code": exc.code,
            "detail": exc.message,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_CIRCUIT_BREAKER_HALF_OPEN_RECEIPT",
            "ok": False,
            "code": "BREAKER_FAIL_CLOSED",
            "detail": f"{type(exc).__name__}:{exc}",
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }


__all__ = [
    "ADMISSION_KIND",
    "ALLOWED_STRATEGY_CLASSES",
    "CLAIM_CEILING",
    "EVIDENCE_KIND",
    "FAMILY_IDENTITY_FIELDS",
    "FAIL_CLOSED_KIND",
    "REASON_HALF_OPEN_PROBE_FAILED",
    "REASON_HALF_OPEN_TIMEOUT",
    "REASON_REPEAT_AFTER_NAMED",
    "REASON_SAME_BLOCKING_GE_3",
    "REASON_TWO_INSTANCE_NO_DROP",
    "ROUND_RECEIPT_KIND",
    "SCHEMA_VERSION",
    "STATE_KIND",
    "STRATEGY_INSTANCE",
    "STRATEGY_MECHANISM",
    "STRATEGY_PROBE_BATCH",
    "THRESHOLDS",
    "TRIP_KIND",
    "admit_repair",
    "compute_family_fingerprint",
    "half_open_unlock",
    "inspect_state",
    "normalize_blocking_id",
    "record_review_round",
    "resolve_state_path",
]
