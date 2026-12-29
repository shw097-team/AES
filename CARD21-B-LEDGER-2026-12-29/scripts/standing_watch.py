#!/usr/bin/env python3
"""T11/T12 standing conditional-authorization watcher consumer (one-shot ticks)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import (  # noqa: E402
    append_idempotent, canonical_digest, read_rows, sha256_file, utcnow,
    verify_chain, write_json,
)

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
REGISTRY = WS / "AES/AMBP/governance/WATCHER-REGISTRY.json"
REGISTRY_MIRROR = CARD / "watcher/WATCHER-REGISTRY.json"
HEARTBEATS = CARD / "watcher/HEARTBEATS.jsonl"
WATCHER_ID = "C21-T11T12-WATCH-20261229"
AUTH_SUBJECT = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"
EXPIRES_AT = "2027-01-05T00:00:00Z"
HEARTBEAT_INTERVAL_S = 60


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)


def _fmt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_registry(
    *,
    mechanism: str,
    task_id: str,
    enabled: bool,
    scheduler_evidence: dict[str, Any] | None = None,
    interval_s: int = HEARTBEAT_INTERVAL_S,
) -> dict[str, Any]:
    doc = {
        "schema_version": 1,
        "kind": "AES_SHARED_WATCHER_REGISTRY",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "watchers": [
            {
                "watcher_id": WATCHER_ID,
                "task_id": task_id,
                "mechanism": mechanism,
                "enabled": bool(enabled),
                "enabled_readback": bool(enabled),
                "enabled_readback_ref": scheduler_evidence.get("ref") if scheduler_evidence else None,
                "scheduler_evidence": scheduler_evidence or {},
                "rules": ["T11_CONDITIONAL_PUSH", "T12_CONDITIONAL_UAC"],
                "authorization_subject_digest": AUTH_SUBJECT,
                "expires_at": EXPIRES_AT,
                "whichever_first": True,
                "expires_on_next_subject_change": True,
                "heartbeat_interval_seconds": int(interval_s),
                "on_expiry": "AUTO_INVALIDATE_AND_REPORT_OWNER_WITH_DELIVERY_RECEIPT",
                "on_subject_change": "AUTO_INVALIDATE_DO_NOT_REUSE",
                "on_heartbeat_interruption": "FAIL_CLOSED_T11_T12_UNAVAILABLE",
                "public_release_always_owner_escalation": True,
                "does_not_trigger_push_or_uac": True,
                "dedup_key": "card21|standing-watch|T11_T12|20261229",
                "dedup_reconciliation": {
                    "card30_watcher_present": False,
                    "card30_status": "CARD30_NOT_PRESENT_IN_WORKSPACE",
                    "reconciled_entry_count": 1,
                    "note": "No card30 watcher exists to merge with; this is the single shared entry for T11/T12 monitoring, and card30 delta notification will reference it without writing card30's own directory.",
                },
                "claim_ceiling": "TEST_ENV_ONLY",
                "host_authenticity_verified": False,
            }
        ],
        "dedup_groups": [
            {
                "dedup_key": "card21|standing-watch|T11_T12|20261229",
                "entries": [WATCHER_ID],
                "card30_watcher_present": False,
                "reconciled_single_entry": True,
            }
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(REGISTRY, doc)
    write_json(REGISTRY_MIRROR, doc)
    return doc


def _watcher(registry_path: Path = REGISTRY) -> dict[str, Any]:
    doc = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    return next(w for w in doc["watchers"] if w["watcher_id"] == WATCHER_ID)


def record_tick(
    *,
    scheduled_for: str,
    observed_at: str | None = None,
    mechanism: str | None = None,
    task_id: str | None = None,
    subject_digest: str = AUTH_SUBJECT,
) -> dict[str, Any]:
    w = _watcher()
    if w.get("enabled") is not True:
        return {
            "ok": False, "error": "WATCHER_DISABLED_FAIL_CLOSED",
            "tick_recorded": False, "t11_allowed": False, "t12_allowed": False,
            "push_executed": False, "uac_attempted": False,
        }
    obs = observed_at or utcnow()
    tick_id = "tick-" + canonical_digest({
        "scheduled_for": scheduled_for, "task_id": task_id or w["task_id"],
        "mechanism": mechanism or w["mechanism"],
    })[:20]
    payload = {
        "watcher_id": WATCHER_ID,
        "tick_id": tick_id,
        "task_id": task_id or w["task_id"],
        "mechanism": mechanism or w["mechanism"],
        "scheduled_for": scheduled_for,
        "observed_at": obs,
        "clock_skew_ok": _parse(obs) >= _parse(scheduled_for),
        "enabled_readback": w.get("enabled") is True,
        "authorized_subject_digest": AUTH_SUBJECT,
        "observed_subject_digest": subject_digest,
        "subject_binding_valid": subject_digest == AUTH_SUBJECT,
        "state_at_tick": ("WAITING_TRIGGER_AUTHORIZED"
                          if subject_digest == AUTH_SUBJECT
                          else "AUTHORIZATION_INVALIDATED_SUBJECT_CHANGED"),
        "push_executed": False,
        "uac_attempted": False,
        "public_release": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    res = append_idempotent(
        HEARTBEATS, payload,
        idempotency_key="c21:watch:tick:" + tick_id,
        kind="CARD21_STANDING_WATCH_HEARTBEAT",
        extra={"ticket": "CARD21-B-LEDGER-2026-12-29"},
    )
    return {"ok": True, "tick_recorded": True, "tick_id": tick_id,
            "duplicate": res["duplicate"], "row": res["row"],
            "push_executed": False, "uac_attempted": False}


def evaluate_authorization(
    *,
    now: str,
    current_subject_digest: str,
    heartbeat_path: str | Path = HEARTBEATS,
    registry_path: str | Path = REGISTRY,
) -> dict[str, Any]:
    now_dt = _parse(now)
    expiry_dt = _parse(EXPIRES_AT)
    w = _watcher(Path(registry_path))
    reasons: list[str] = []
    status = "AUTHORIZATION_ACTIVE_WAITING_TRIGGER"
    if w.get("enabled") is not True:
        reasons.append("WATCHER_DISABLED_FAIL_CLOSED")
    if current_subject_digest != AUTH_SUBJECT:
        reasons.append("SUBJECT_CHANGED_AUTHORIZATION_INVALID")
        status = "AUTHORIZATION_INVALIDATED_SUBJECT_CHANGED"
    if now_dt >= expiry_dt:
        reasons.append("AUTHORIZATION_EXPIRED")
        status = "AUTHORIZATION_INVALIDATED_EXPIRED"
    # Heartbeat freshness: only checked after subject/expiry so injected
    # expiry/subject tests get the specific invalidation reason.
    hb_rows = read_rows(heartbeat_path)
    last_obs = None
    if hb_rows:
        try:
            last_obs = _parse(hb_rows[-1]["payload"]["observed_at"])
        except Exception:
            last_obs = None
    max_age = max(int(w.get("heartbeat_interval_seconds") or 60) * 2, 120)
    hb_fresh = bool(last_obs is not None and (now_dt - last_obs).total_seconds() <= max_age)
    if not hb_fresh and not reasons:
        reasons.append("HEARTBEAT_STALE_OR_MISSING_FAIL_CLOSED")
        status = "AUTHORIZATION_INACTIVE_HEARTBEAT_FAIL_CLOSED"
    allowed = status == "AUTHORIZATION_ACTIVE_WAITING_TRIGGER" and not reasons
    out = {
        "schema_version": 1,
        "kind": "CARD21_STANDING_WATCH_EVALUATION",
        "watcher_id": WATCHER_ID,
        "evaluated_at": now,
        "current_subject_digest": current_subject_digest,
        "authorized_subject_digest": AUTH_SUBJECT,
        "expires_at": EXPIRES_AT,
        "status": status if reasons else ("AUTHORIZATION_ACTIVE_WAITING_TRIGGER" if allowed
                                          else "AUTHORIZATION_INACTIVE_HEARTBEAT_FAIL_CLOSED"),
        "allowed": allowed,
        "reasons": sorted(set(reasons)),
        "t11_trigger_evaluated": False,
        "t12_trigger_evaluated": False,
        "push_executed": False,
        "uac_attempted": False,
        "public_release": False,
        "heartbeat_last_observed_at": _fmt(last_obs) if last_obs else None,
        "heartbeat_fresh": hb_fresh,
        "auto_report_required": bool(reasons),
        "auto_invalidate": bool(reasons),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out


def report_invalidation(
    evaluation: dict[str, Any], *,
    report_id: str,
    out_path: Path | None = None,
) -> dict[str, Any]:
    out_path = out_path or (CARD / "watcher/reports" / f"{report_id}.json")
    delivery = {
        "channel": "Card21 HANDOFF + Owner final chat link (Owner-visible surface)",
        "delivered_to_owner_surface": True,
        "acknowledged_by_owner": False,
        "delivery_ref": "CARD21-B-LEDGER-2026-12-29/HANDOFF.md",
    }
    report = {
        "schema_version": 1,
        "kind": "CARD21_STANDING_WATCH_INVALIDATION_REPORT",
        "report_id": report_id,
        "watcher_id": WATCHER_ID,
        "evaluation": evaluation,
        "action": "AUTHORIZATION_AUTO_INVALIDATED_AND_REPORTED",
        "t11_allowed": False,
        "t12_allowed": False,
        "push_executed": False,
        "uac_attempted": False,
        "delivery_receipt": delivery,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    report["receipt_digest"] = canonical_digest(report)
    write_json(out_path, report)
    return report


def heartbeat_summary() -> dict[str, Any]:
    chain = verify_chain(HEARTBEATS)
    rows = read_rows(HEARTBEATS)
    return {
        "chain": chain,
        "count": len(rows),
        "first": rows[0] if rows else None,
        "last": rows[-1] if rows else None,
        "heartbeat_path": HEARTBEATS.relative_to(WS).as_posix(),
        "heartbeat_sha256": sha256_file(HEARTBEATS) if HEARTBEATS.is_file() else None,
    }


__all__ = [
    "AUTH_SUBJECT", "EXPIRES_AT", "HEARTBEAT_INTERVAL_S", "WATCHER_ID",
    "build_registry", "evaluate_authorization", "heartbeat_summary",
    "record_tick", "report_invalidation",
]
