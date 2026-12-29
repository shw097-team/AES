"""Formal registration for the direct read-only Claude Code review harness."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..r21.common import CLAIM_CEILING, canonical_digest, seal

PINNED_HARNESS = {
    "harness": "Claude Code",
    "harness_version": "2.1.314",
    "provider": "OpenCode Go",
    "endpoint": "https://opencode.ai/inference/go/anthropic",
    "model": "deepseek-v4.1-flash",
    "canonical_model": "deepseek/deepseek-v4.1-flash-1214",
    "allowed_tools": ["Read", "Glob", "Grep"],
    "read_only": True,
    "signed": False,
    "label": "未簽章外審/異 harness 複核",
}


def build_direct_harness_registration(
    settings: dict[str, Any],
    *,
    wrapper_version: str,
    token_source: str,
    source_refs: list[dict[str, Any]],
) -> dict[str, Any]:
    errors: list[str] = []
    if settings.get("model") != PINNED_HARNESS["model"]:
        errors.append("HARNESS_MODEL_MISMATCH")
    env = settings.get("env") or {}
    if env.get("ANTHROPIC_BASE_URL") != PINNED_HARNESS["endpoint"]:
        errors.append("HARNESS_ENDPOINT_MISMATCH")
    pins = {k: env.get(k) for k in (
        "ANTHROPIC_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL",
        "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_HAIKU_MODEL",
        "CLAUDE_CODE_SUBAGENT_MODEL", "ANTHROPIC_SMALL_FAST_MODEL")}
    if any(v != PINNED_HARNESS["model"] for v in pins.values()):
        errors.append("HARNESS_MODEL_PIN_INCOMPLETE")
    perms = settings.get("permissions") or {}
    allow = sorted(perms.get("allow") or [])
    deny = set(perms.get("deny") or [])
    if allow != sorted(PINNED_HARNESS["allowed_tools"]):
        errors.append("HARNESS_READONLY_ALLOWLIST_MISMATCH")
    required_deny = {"Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch"}
    if not required_deny.issubset(deny):
        errors.append("HARNESS_DENY_LIST_INCOMPLETE")
    if perms.get("defaultMode") != "plan":
        errors.append("HARNESS_DEFAULT_MODE_NOT_PLAN")
    if token_source != "env:OPENCODE_API_KEY":
        errors.append("HARNESS_TOKEN_SOURCE_NOT_ENV_ONLY")
    if wrapper_version != PINNED_HARNESS["harness_version"]:
        errors.append("HARNESS_VERSION_MISMATCH")
    if not source_refs:
        errors.append("HARNESS_SOURCE_REFS_MISSING")
    for ref in source_refs:
        if not isinstance(ref, dict) or not ref.get("path") or not ref.get("sha256"):
            errors.append("HARNESS_SOURCE_REF_UNBOUND")
    doc = {
        "schema_version": 1,
        "kind": "AES_P2_DIRECT_REVIEW_HARNESS_REGISTRATION",
        "status": "REGISTERED_DIRECT_READONLY_HARNESS" if not errors else "INVALID",
        "harness": PINNED_HARNESS["harness"],
        "harness_version": wrapper_version,
        "provider": PINNED_HARNESS["provider"],
        "endpoint": PINNED_HARNESS["endpoint"],
        "model": PINNED_HARNESS["model"],
        "canonical_model": PINNED_HARNESS["canonical_model"],
        "all_model_slots_pinned": pins,
        "allowed_tools": allow,
        "denied_tools": sorted(deny),
        "default_mode": perms.get("defaultMode"),
        "token_source": token_source,
        "read_only": True,
        "signed": False,
        "label": PINNED_HARNESS["label"],
        "source_refs": source_refs,
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal(doc, digest_key="registration_digest")


def verify_direct_harness_registration(doc: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict) or doc.get("kind") != "AES_P2_DIRECT_REVIEW_HARNESS_REGISTRATION":
        return {"ok": False, "errors": ["HARNESS_REGISTRATION_KIND_INVALID"]}
    body = {k: v for k, v in doc.items() if k != "registration_digest"}
    if doc.get("registration_digest") != canonical_digest(body):
        errors.append("HARNESS_REGISTRATION_DIGEST_MISMATCH")
    if doc.get("ok") is not True or doc.get("errors"):
        errors.append("HARNESS_REGISTRATION_INVALID")
    for k in ("harness_version", "provider", "endpoint", "model", "canonical_model", "allowed_tools", "read_only"):
        expected = PINNED_HARNESS.get(k, None)
        if k == "allowed_tools":
            expected = sorted(expected)
        if expected is not None and doc.get(k) != expected:
            errors.append("HARNESS_PIN_MISMATCH:" + k)
    if doc.get("signed") is not False or doc.get("label") != PINNED_HARNESS["label"]:
        errors.append("HARNESS_UNSIGNED_LABEL_INVALID")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING}


__all__ = [
    "PINNED_HARNESS", "build_direct_harness_registration",
    "verify_direct_harness_registration",
]
