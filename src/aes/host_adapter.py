"""Codex Native Goal/Plan adapter and raw-binding receipt contracts (R2-P2).

This module parses a caller-supplied raw export file.  It can only claim
`HOST_RAW_VERIFIED_LOCAL` for bytes actually read from a file and structurally
validated by this parser; it never claims cryptographic host authenticity.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .control_ledger import canonical_digest, is_hex64, require_hex64, require_str, utcnow
from .orchestration import AESError, canonical_digest as orchestration_digest

ALLOWED_RAW_KINDS = {
    "CODEX_NATIVE_GOAL_PLAN_RAW_EXPORT",
    "CODEX_NATIVE_PLAN_RAW_EXPORT",
    "CODEX_NATIVE_EVENT_RAW_EXPORT",
}
ALLOWED_SOURCE_INTERFACES = {
    "codex.native.goal_plan.export.v1",
    "codex.native.plan.export.v1",
    "codex.native.event.export.v1",
}
ALLOWED_EVENT_SOURCE_INTERFACES = {"codex.native.event.export.v1"}
CLAIM_CEILING = "TEST_ENV_ONLY_NOT_ATTESTATION"
TRUSTED_RAW_ENV = "AES_HOST_RAW_ROOT"


def trusted_raw_root() -> Path | None:
    """Return the operator-pinned local host-raw root, if configured."""
    raw = os.environ.get(TRUSTED_RAW_ENV, "").strip()
    if not raw:
        return None
    p = Path(raw)
    if p.is_symlink() or not p.is_dir():
        return None
    return p.resolve()


def is_trusted_raw_path(path: str | Path) -> bool:
    """Fail closed unless the raw file is a real file under the pinned root."""
    root = trusted_raw_root()
    if root is None:
        return False
    p = Path(path)
    try:
        if p.is_symlink():
            return False
        real = p.resolve(strict=True)
        real.relative_to(root)
    except (OSError, ValueError):
        return False
    return real.is_file() and not real.is_symlink()


def _parse_ts(value, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AESError("RAW_EXPORT_INVALID", f"{name} 必須是 ISO 時間字串")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AESError("RAW_EXPORT_INVALID", f"{name} 無法解析：{value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_raw_export(raw_path: str | Path, raw_override: dict | None = None) -> tuple[dict, str, str]:
    """Read and structurally validate a raw export file.

    Returns (object, sha256, source_interface).  Malformed files fail closed.
    """
    p = Path(raw_path)
    if not p.is_file():
        raise AESError("NATIVE_BINDING_UNAVAILABLE", f"raw export 不存在：{p}")
    data = p.read_bytes()
    try:
        obj = json.loads(data.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("RAW_EXPORT_INVALID", f"raw export JSON 無效：{exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("RAW_EXPORT_INVALID", "raw export 必須是 JSON object")
    if raw_override is not None and obj != raw_override:
        raise AESError("HOST_RAW_DIGEST_MISMATCH", "raw override 與檔案內容不一致")
    if obj.get("kind") not in ALLOWED_RAW_KINDS:
        raise AESError("RAW_EXPORT_INVALID", "raw export kind 不支援")
    if obj.get("schema_version") != 1:
        raise AESError("RAW_EXPORT_INVALID", "raw export schema_version 必須是 1")
    interface = require_str(obj.get("source_interface"), "RAW_EXPORT_INVALID", "source_interface")
    if interface not in ALLOWED_SOURCE_INTERFACES:
        raise AESError("RAW_EXPORT_INVALID", f"未 pin 的 source_interface：{interface}")
    if obj.get("host_family") != "codex":
        raise AESError("RAW_EXPORT_INVALID", "host_family 必須是 codex")
    require_str(obj.get("host_version"), "RAW_EXPORT_INVALID", "host_version")
    _parse_ts(obj.get("observed_at"), "observed_at")
    _parse_ts(obj.get("exported_at"), "exported_at")
    if not isinstance(obj.get("raw_payload"), dict) or not obj["raw_payload"]:
        raise AESError("RAW_EXPORT_INVALID", "raw_payload 必須是非空物件")
    return obj, _sha256_bytes(data), interface


def build_native_binding(raw: dict, raw_path: str | Path | None = None, *,
                         goal_card: dict | None = None, plan: dict | None = None,
                         now: datetime | None = None, max_age_seconds: float = 3600,
                         require_raw: bool = True) -> dict:
    if not isinstance(raw, dict):
        raise AESError("RAW_EXPORT_INVALID", "raw export 必須是物件")
    raw_file_obj = raw
    raw_source_ref = None
    source_digest = None
    evidence_class = "COOPERATIVE_OBSERVATION"
    raw_path_obj = Path(raw_path) if raw_path is not None else None
    if raw_path_obj is not None:
        if raw_path_obj.is_symlink() or not raw_path_obj.is_file():
            raise AESError("NATIVE_BINDING_UNAVAILABLE",
                           "raw source 必須是實際存在的非 symlink 檔案")
        if require_raw and not is_trusted_raw_path(raw_path_obj):
            raise AESError(
                "NATIVE_BINDING_UNAVAILABLE",
                f"raw source 不在 pinned {TRUSTED_RAW_ENV} 信任根下；caller 自填檔只可 cooperative",
            )
        raw_file_obj, source_digest, _ = parse_raw_export(raw_path, raw_override=raw)
        raw_source_ref = str(raw_path_obj)
        evidence_class = (
            "HOST_RAW_VERIFIED_LOCAL" if require_raw and is_trusted_raw_path(raw_path_obj)
            else "COOPERATIVE_OBSERVATION"
        )
    elif require_raw:
        raise AESError("NATIVE_BINDING_UNAVAILABLE",
                       "strict NativeBindingReceipt 需要可讀 raw export 檔；caller JSON 只可作 cooperative observation")
    else:
        for key in ("kind", "schema_version", "source_interface", "host_family", "host_version",
                    "observed_at", "raw_payload"):
            if key not in raw_file_obj:
                raise AESError("RAW_EXPORT_INVALID", f"cooperative raw 缺少 {key}")
        source_digest = canonical_digest(raw_file_obj)

    if raw_file_obj.get("kind") not in ALLOWED_RAW_KINDS:
        raise AESError("RAW_EXPORT_INVALID", "raw export kind 不支援")
    source_interface = require_str(raw_file_obj.get("source_interface"), "RAW_EXPORT_INVALID",
                                   "source_interface")
    if source_interface not in ALLOWED_SOURCE_INTERFACES:
        raise AESError("RAW_EXPORT_INVALID", f"未 pin 的 source_interface：{source_interface}")
    host_family = require_str(raw_file_obj.get("host_family"), "RAW_EXPORT_INVALID", "host_family")
    if host_family != "codex":
        raise AESError("RAW_EXPORT_INVALID", "host_family 必須是 codex")
    host_version = require_str(raw_file_obj.get("host_version"), "RAW_EXPORT_INVALID", "host_version")
    observed_at = _parse_ts(raw_file_obj.get("observed_at"), "observed_at")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    age = (current - observed_at).total_seconds()
    if age > max_age_seconds or age < -300:
        raise AESError("HOST_RAW_STALE", f"raw export 已過期或被宣告在未來（age={age:.1f}s）")

    payload = raw_file_obj.get("raw_payload")
    if not isinstance(payload, dict):
        raise AESError("RAW_EXPORT_INVALID", "raw_payload 必須是物件")
    goal_ref = payload.get("goal")
    plan_ref = payload.get("plan")
    goal_digest = None
    plan_digest = None
    native_goal_ref = None
    native_plan_ref = None
    if isinstance(goal_ref, dict):
        native_goal_ref = goal_ref.get("ref") or goal_ref.get("goal_id")
        goal_digest = goal_ref.get("goal_digest")
        if goal_digest is not None:
            require_hex64(goal_digest, "RAW_EXPORT_INVALID", "goal_digest")
    if isinstance(plan_ref, dict):
        native_plan_ref = plan_ref.get("ref") or plan_ref.get("plan_id")
        plan_digest = plan_ref.get("plan_digest")
        if plan_digest is not None:
            require_hex64(plan_digest, "RAW_EXPORT_INVALID", "plan_digest")
    if goal_card is not None:
        want_goal = goal_card.get("canonical_digest") or orchestration_digest(goal_card)
        if goal_digest != want_goal:
            raise AESError("NATIVE_GOAL_DIGEST_MISMATCH", "raw export goal_digest 與 GoalCard 不符")
    if plan is not None:
        want_plan = plan.get("digest") if isinstance(plan.get("digest"), str) and is_hex64(plan.get("digest")) else orchestration_digest(plan)
        # Accept a plan/PlanRevision binding by canonical digest of plan content
        # when the raw export references the content digest.
        if plan_digest != want_plan and plan_digest != orchestration_digest(plan):
            raise AESError("NATIVE_PLAN_DIGEST_MISMATCH", "raw export plan_digest 與 Plan 不符")
    receipt = {
        "schema_version": 1,
        "kind": "NATIVE_BINDING_RECEIPT",
        "adapter_kind": "native_plan" if isinstance(plan_ref, dict) else "native_goal",
        "host_family": host_family,
        "host_version": host_version,
        "observed_at": raw_file_obj["observed_at"],
        "source_interface": source_interface,
        "raw_source_ref": raw_source_ref,
        "source_digest": source_digest,
        "goal_ref": native_goal_ref,
        "plan_ref": native_plan_ref,
        "goal_digest": goal_digest,
        "plan_digest": plan_digest,
        "freshness_seconds": round(max(0.0, age), 3),
        "evidence_class": evidence_class,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "created_at": utcnow(),
    }
    receipt["digest"] = canonical_digest(receipt)
    return receipt


def verify_native_binding(receipt: dict, *, expected_goal_digest: str | None = None,
                          expected_plan_digest: str | None = None) -> dict:
    if not isinstance(receipt, dict):
        raise AESError("NATIVE_BINDING_INVALID", "NativeBindingReceipt 必須是物件")
    if receipt.get("kind") != "NATIVE_BINDING_RECEIPT" or receipt.get("schema_version") != 1:
        raise AESError("NATIVE_BINDING_INVALID", "NativeBindingReceipt kind/schema_version 不符")
    body = {k: v for k, v in receipt.items() if k != "digest"}
    if receipt.get("digest") != canonical_digest(body):
        raise AESError("NATIVE_BINDING_INVALID", "NativeBindingReceipt digest 不符")
    if receipt.get("claim_ceiling") != CLAIM_CEILING or receipt.get("host_authenticity_verified") is not False:
        raise AESError("NATIVE_BINDING_INVALID", "NativeBindingReceipt 不得宣稱 host authenticity")
    if receipt.get("evidence_class") not in ("HOST_RAW_VERIFIED_LOCAL", "COOPERATIVE_OBSERVATION"):
        raise AESError("NATIVE_BINDING_INVALID", "evidence_class 不合法")
    if receipt.get("evidence_class") == "HOST_RAW_VERIFIED_LOCAL":
        if not receipt.get("raw_source_ref") or not receipt.get("source_digest"):
            raise AESError("NATIVE_BINDING_INVALID", "HOST_RAW_VERIFIED_LOCAL 缺少 raw source")
        p = Path(receipt["raw_source_ref"])
        if not is_trusted_raw_path(p):
            raise AESError("NATIVE_BINDING_INVALID",
                           "raw_source_ref 不在 pinned host raw 信任根下或不是實檔")
        parsed, digest, interface = parse_raw_export(p)
        if digest != receipt.get("source_digest"):
            raise AESError("NATIVE_BINDING_INVALID", "raw source digest 不符（tamper 或 stale）")
        if interface != receipt.get("source_interface"):
            raise AESError("NATIVE_BINDING_INVALID", "raw source_interface 與 receipt 不符")
        if (parsed.get("observed_at") != receipt.get("observed_at")
                or parsed.get("host_version") != receipt.get("host_version")
                or parsed.get("host_family") != receipt.get("host_family")):
            raise AESError("NATIVE_BINDING_INVALID", "raw metadata 與 receipt 不符")
        payload = parsed.get("raw_payload") or {}
        goal_ref = payload.get("goal") if isinstance(payload.get("goal"), dict) else {}
        plan_ref = payload.get("plan") if isinstance(payload.get("plan"), dict) else {}
        if (receipt.get("goal_digest") != goal_ref.get("goal_digest")
                or receipt.get("plan_digest") != plan_ref.get("plan_digest")
                or receipt.get("goal_ref") != (goal_ref.get("ref") or goal_ref.get("goal_id"))
                or receipt.get("plan_ref") != (plan_ref.get("ref") or plan_ref.get("plan_id"))):
            raise AESError("NATIVE_BINDING_INVALID", "raw payload bindings 與 receipt 不符")
    if expected_goal_digest is not None and receipt.get("goal_digest") != expected_goal_digest:
        raise AESError("NATIVE_BINDING_INVALID", "goal_digest 不符")
    if expected_plan_digest is not None and receipt.get("plan_digest") != expected_plan_digest:
        raise AESError("NATIVE_BINDING_INVALID", "plan_digest 不符")
    return receipt


def is_strict_native(receipt: dict) -> bool:
    return (isinstance(receipt, dict)
            and receipt.get("evidence_class") == "HOST_RAW_VERIFIED_LOCAL"
            and receipt.get("host_authenticity_verified") is False)


def build_raw_export(goal_ref: str, goal_digest: str, plan_ref: str, plan_digest: str,
                     *, host_version: str = "local-codex-export-1",
                     source_interface: str = "codex.native.goal_plan.export.v1") -> dict:
    """Build a caller-supplied raw export JSON for the local trusted raw root.

    This helper only packages a local export; it is not host attestation. When the
    written file lives under AES_HOST_RAW_ROOT, build_native_binding yields
    HOST_RAW_VERIFIED_LOCAL (LOCAL_TEST_ENV_ONLY, host_authenticity_verified=false).
    """
    require_str(goal_ref, "RAW_EXPORT_INVALID", "goal_ref")
    require_hex64(goal_digest, "RAW_EXPORT_INVALID", "goal_digest")
    require_str(plan_ref, "RAW_EXPORT_INVALID", "plan_ref")
    require_hex64(plan_digest, "RAW_EXPORT_INVALID", "plan_digest")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema_version": 1,
        "kind": "CODEX_NATIVE_GOAL_PLAN_RAW_EXPORT",
        "source_interface": source_interface,
        "host_family": "codex",
        "host_version": host_version,
        "observed_at": now,
        "exported_at": now,
        "raw_payload": {
            "goal": {"ref": goal_ref, "goal_digest": goal_digest},
            "plan": {"ref": plan_ref, "plan_digest": plan_digest},
        },
    }
