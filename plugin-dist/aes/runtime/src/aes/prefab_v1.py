"""Verified prefab lifecycle for AES v1.0.0 JIT Evolution (REQ-AES-119).

A prefab is a *qualified, bounded, versioned reuse artifact*.  It is not an
unbounded self-modification channel and a single success does not generalise.
Qualification is recomputed from the prefab body and its replay/consumer
receipts; caller-supplied ``qualified``/``status`` flags are never trusted.

Pure standard library.  Deterministic receipts: no wall-clock value is embedded
unless the caller supplies ``now``/``consumed_at``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

PREFAB_SCHEMA_VERSION = 1
PREFAB_KIND = "AES_VERIFIED_PREFAB"
QUALIFICATION_KIND = "AES_PREFAB_QUALIFICATION_RECEIPT"
CONSUMPTION_KIND = "AES_PREFAB_CONSUMPTION_RECEIPT"
ROLLBACK_KIND = "AES_PREFAB_ROLLBACK_RECEIPT"
LIFECYCLE_KIND = "AES_PREFAB_LIFECYCLE_RECEIPT"

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

MIN_POSITIVE_REPLAY = 2
MIN_NEGATIVE_REPLAY = 2
MAX_EVOLUTION_ROUNDS = 5
DEFAULT_FALLBACK = "NATIVE_DIRECT"
CLAIM_CEILING = "TEST_ENV_ONLY"
WORKLOAD_KINDS = ("TEXT_REWRITE_V1",)

_DIGEST_EXCLUDED_KEYS = frozenset(
    {"consumer_receipt", "qualification", "rollback_receipt", "lifecycle", "digest"}
)
_SELF_CONSUMERS = frozenset({"prefab_maker", "aes_evolution"})
VERIFIED_CONSUMERS = frozenset({"fde_assure", "fde_execute", "fde_deliver"})
CONSUMER_PROTOCOL = "AES_PREFAB_CONSUMER_INVOCATION_V1"


class PrefabError(ValueError):
    """Raised on structurally invalid prefab API input."""


def canonical_bytes(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_canonical(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse_time(value, *, field: str):
    """Parse an ISO-8601 timestamp or datetime into aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(text)
        except ValueError as exc:
            raise PrefabError(f"{field} is not a valid ISO-8601 timestamp") from exc
    else:
        raise PrefabError(f"{field} must be an ISO-8601 timestamp or datetime")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _utc_now(now=None):
    if now is None:
        return datetime.now(timezone.utc)
    return _parse_time(now, field="now")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def prefab_digest(prefab: dict) -> str:
    """Deterministic identity digest of the prefab body (excluding receipts)."""
    if not isinstance(prefab, dict):
        raise PrefabError("prefab must be a dict")
    body = {k: v for k, v in prefab.items() if k not in _DIGEST_EXCLUDED_KEYS}
    return sha256_canonical(body)


def _validate_workload(prefab: dict, errors: list[str]) -> None:
    workload = prefab.get("workload")
    if not isinstance(workload, dict):
        errors.append("PREFAB_WORKLOAD_MISSING")
        return
    if workload.get("kind") not in WORKLOAD_KINDS:
        errors.append("PREFAB_WORKLOAD_KIND_INVALID")
        return
    if not _nonempty_str(workload.get("pattern")) or not isinstance(workload.get("replacement"), str):
        errors.append("PREFAB_WORKLOAD_PATTERN_INVALID")
        return
    if not _nonempty_str(workload.get("required_pattern")):
        errors.append("PREFAB_WORKLOAD_REQUIRED_PATTERN_MISSING")
        return
    max_length = workload.get("max_length")
    if isinstance(max_length, bool) or not isinstance(max_length, int) or max_length <= 0:
        errors.append("PREFAB_WORKLOAD_MAX_LENGTH_INVALID")
    for key in ("pattern", "required_pattern"):
        try:
            re.compile(workload[key])
        except re.error:
            errors.append(f"PREFAB_WORKLOAD_REGEX_INVALID:{key}")


def execute_workload(prefab: dict, input_text: str) -> str:
    """Execute the prefab's pure deterministic workload on real input bytes.

    This is a real local execution surface, not a caller-declared pass flag.
    The workload is deliberately restricted to a safe regex rewrite contract.
    """
    if not isinstance(prefab, dict):
        raise PrefabError("prefab must be a dict")
    workload = prefab.get("workload")
    if not isinstance(workload, dict) or workload.get("kind") != "TEXT_REWRITE_V1":
        raise PrefabError("workload kind is not TEXT_REWRITE_V1")
    if not isinstance(input_text, str):
        raise PrefabError("input_text must be a string")
    max_length = workload.get("max_length")
    if isinstance(max_length, bool) or not isinstance(max_length, int) or max_length <= 0:
        raise PrefabError("workload max_length invalid")
    if len(input_text) > max_length:
        raise PrefabError("input exceeds max_length")
    required = workload.get("required_pattern")
    if not isinstance(required, str) or re.fullmatch(required, input_text) is None:
        raise PrefabError("input does not satisfy required_pattern")
    pattern = workload.get("pattern")
    replacement = workload.get("replacement")
    if not isinstance(pattern, str) or not isinstance(replacement, str):
        raise PrefabError("workload pattern/replacement invalid")
    try:
        return re.sub(pattern, replacement, input_text)
    except re.error as exc:
        raise PrefabError(f"workload regex error: {exc}") from exc


def make_consumption_receipt(
    prefab: dict, *, consumer: str, effect: str, task_id: str,
    input_text: str, consumed_at: str | None = None
) -> dict:
    """Execute the prefab for a real consumer task and bind the output bytes."""
    if not isinstance(prefab, dict):
        raise PrefabError("prefab must be a dict")
    if not _nonempty_str(consumer):
        raise PrefabError("consumer must be a non-empty string")
    if not _nonempty_str(effect):
        raise PrefabError("effect must be a non-empty string")
    if not _nonempty_str(task_id):
        raise PrefabError("task_id must be a non-empty string")
    output_text = execute_workload(prefab, input_text)
    receipt = {
        "kind": CONSUMPTION_KIND,
        "schema_version": PREFAB_SCHEMA_VERSION,
        "consumer_protocol": CONSUMER_PROTOCOL,
        "prefab_id": prefab.get("prefab_id"),
        "version": prefab.get("version"),
        "prefab_digest": prefab_digest(prefab),
        "consumer": consumer.strip(),
        "effect": effect.strip(),
        "task_id": task_id.strip(),
        "invocation": {
            "executed": True,
            "consumer": consumer.strip(),
            "task_id": task_id.strip(),
            "input_text": input_text,
            "input_digest": sha256_text(input_text),
            "output_text": output_text,
            "output_digest": sha256_text(output_text),
        },
    }
    if consumed_at is not None:
        receipt["consumed_at"] = _iso(_parse_time(consumed_at, field="consumed_at"))
    receipt["receipt_digest"] = sha256_canonical(receipt)
    return receipt


def _validate_replays(prefab: dict, errors: list[str]) -> list[dict]:
    positive = prefab.get("positive_replay")
    executed: list[dict] = []
    if not isinstance(positive, list) or not positive:
        errors.append("POSITIVE_REPLAY_MISSING")
    else:
        if len(positive) < MIN_POSITIVE_REPLAY:
            errors.append("ONE_SUCCESS_GENERALIZATION")
        seen_pos: set[str] = set()
        for index, case in enumerate(positive):
            label = f"positive[{index}]"
            if not isinstance(case, dict):
                errors.append(f"POSITIVE_REPLAY_INVALID:{label}")
                continue
            cid = case.get("case_id")
            if not _nonempty_str(cid):
                errors.append(f"POSITIVE_REPLAY_INVALID:{label}:case_id")
            elif cid in seen_pos:
                errors.append(f"REPLAY_CASE_DUPLICATE:{cid}")
            else:
                seen_pos.add(cid)
            if case.get("passed") is not True:
                pass
            input_text = case.get("input_text")
            expected_output = case.get("expected_output")
            if not isinstance(input_text, str):
                errors.append(f"POSITIVE_REPLAY_INVALID:{cid or label}:input_text")
                continue
            if not isinstance(expected_output, str):
                errors.append(f"POSITIVE_REPLAY_INVALID:{cid or label}:expected_output")
                continue
            try:
                actual = execute_workload(prefab, input_text)
            except PrefabError as exc:
                errors.append(f"POSITIVE_REPLAY_FAILED:{cid or label}:{exc}")
                continue
            if actual != expected_output:
                errors.append(f"POSITIVE_REPLAY_FAILED:{cid or label}")
                continue
            actual_in, actual_out = sha256_text(input_text), sha256_text(actual)
            if "input_digest" in case and case.get("input_digest") != actual_in:
                errors.append(f"POSITIVE_REPLAY_DIGEST_MISMATCH:{cid or label}:input_digest")
                continue
            if "output_digest" in case and case.get("output_digest") != actual_out:
                errors.append(f"POSITIVE_REPLAY_DIGEST_MISMATCH:{cid or label}:output_digest")
                continue
            executed.append({
                "case_id": cid, "kind": "positive", "executed": True,
                "input_digest": actual_in, "output_digest": actual_out,
                "passed": True,
            })

    negative = prefab.get("negative_replay")
    if not isinstance(negative, list) or not negative:
        errors.append("NEGATIVE_REPLAY_MISSING")
    else:
        if len(negative) < MIN_NEGATIVE_REPLAY:
            errors.append("NEGATIVE_REPLAY_INSUFFICIENT")
        seen_neg: set[str] = set()
        for index, case in enumerate(negative):
            label = f"negative[{index}]"
            if not isinstance(case, dict):
                errors.append(f"NEGATIVE_REPLAY_INVALID:{label}")
                continue
            cid = case.get("case_id")
            if not _nonempty_str(cid):
                errors.append(f"NEGATIVE_REPLAY_INVALID:{label}:case_id")
            elif cid in seen_neg:
                errors.append(f"REPLAY_CASE_DUPLICATE:{cid}")
            else:
                seen_neg.add(cid)
            observed = case.get("observed")
            expected = case.get("expected")
            input_text = case.get("input_text")
            if not isinstance(input_text, str):
                errors.append(f"NEGATIVE_REPLAY_INVALID:{cid or label}:input_text")
                continue
            if expected not in (None, "REJECT") or observed not in (None, "REJECT"):
                errors.append(f"NEGATIVE_REPLAY_FAILED:{cid or label}")
                continue
            actual_in = sha256_text(input_text)
            if "input_digest" in case and case.get("input_digest") != actual_in:
                errors.append(f"NEGATIVE_REPLAY_DIGEST_MISMATCH:{cid or label}:input_digest")
                continue
            try:
                execute_workload(prefab, input_text)
            except PrefabError:
                executed.append({
                    "case_id": cid, "kind": "negative", "executed": True,
                    "input_digest": actual_in, "observed": "REJECT", "passed": True,
                })
            else:
                errors.append(f"NEGATIVE_REPLAY_NOT_REJECTED:{cid or label}")
    return executed


def _validate_bounds(prefab: dict, errors: list[str]) -> None:
    bounds = prefab.get("bounds")
    if not isinstance(bounds, dict):
        errors.append("EVOLUTION_UNBOUNDED")
    else:
        if bounds.get("bounded") is not True:
            errors.append("EVOLUTION_UNBOUNDED")
        max_rounds = bounds.get("max_rounds")
        if (
            isinstance(max_rounds, bool)
            or not isinstance(max_rounds, int)
            or max_rounds < 1
            or max_rounds > MAX_EVOLUTION_ROUNDS
        ):
            errors.append("EVOLUTION_UNBOUNDED")
        if bounds.get("unbounded_self_rewrite") is True:
            errors.append("EVOLUTION_UNBOUNDED")
        if bounds.get("one_success_generalization") is True:
            errors.append("ONE_SUCCESS_GENERALIZATION")
    if prefab.get("unbounded_self_rewrite") is True:
        errors.append("EVOLUTION_UNBOUNDED")
    if prefab.get("self_rewrite") == "UNBOUNDED":
        errors.append("EVOLUTION_UNBOUNDED")


def _validate_consumer(prefab: dict, digest: str, receipt, errors: list[str]) -> None:
    if receipt is None:
        errors.append("PREFAB_CONSUMER_MISSING")
        return
    if not isinstance(receipt, dict):
        errors.append("PREFAB_CONSUMER_RECEIPT_INVALID")
        return
    if receipt.get("kind") != CONSUMPTION_KIND:
        errors.append("PREFAB_CONSUMER_MISMATCH:kind")
    if receipt.get("prefab_id") != prefab.get("prefab_id"):
        errors.append("PREFAB_CONSUMER_MISMATCH:prefab_id")
    if receipt.get("version") != prefab.get("version"):
        errors.append("PREFAB_CONSUMER_MISMATCH:version")
    if receipt.get("prefab_digest") != digest:
        errors.append("PREFAB_CONSUMER_MISMATCH:prefab_digest")
    consumer = receipt.get("consumer")
    if not _nonempty_str(consumer):
        errors.append("PREFAB_CONSUMER_MISSING")
    else:
        maker = prefab.get("maker")
        if consumer == maker or consumer in _SELF_CONSUMERS:
            errors.append("PREFAB_SELF_CONSUMPTION")
        elif consumer not in VERIFIED_CONSUMERS:
            errors.append("PREFAB_UNKNOWN_CONSUMER")
    if not _nonempty_str(receipt.get("effect")):
        errors.append("PREFAB_CONSUMER_MISMATCH:effect")
    if receipt.get("consumer_protocol") != CONSUMER_PROTOCOL:
        errors.append("PREFAB_CONSUMER_PROTOCOL_MISMATCH")
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    if receipt.get("receipt_digest") != sha256_canonical(body):
        errors.append("PREFAB_CONSUMER_DIGEST_INVALID")
    if not _nonempty_str(receipt.get("task_id")):
        errors.append("PREFAB_CONSUMER_MISMATCH:task_id")
    invocation = receipt.get("invocation")
    if not isinstance(invocation, dict):
        errors.append("PREFAB_CONSUMER_INVOCATION_MISSING")
        return
    if invocation.get("executed") is not True:
        errors.append("PREFAB_CONSUMER_NOT_EXECUTED")
    if invocation.get("consumer") != receipt.get("consumer"):
        errors.append("PREFAB_CONSUMER_INVOCATION_CONSUMER_MISMATCH")
    if invocation.get("task_id") != receipt.get("task_id"):
        errors.append("PREFAB_CONSUMER_INVOCATION_TASK_MISMATCH")
    input_text = invocation.get("input_text")
    output_text = invocation.get("output_text")
    if not isinstance(input_text, str) or not isinstance(output_text, str):
        errors.append("PREFAB_CONSUMER_INVOCATION_INVALID")
        return
    try:
        actual = execute_workload(prefab, input_text)
    except PrefabError as exc:
        errors.append(f"PREFAB_CONSUMER_EXECUTION_FAILED:{exc}")
        return
    if actual != output_text:
        errors.append("PREFAB_CONSUMER_OUTPUT_MISMATCH")
    actual_in, actual_out = sha256_text(input_text), sha256_text(actual)
    if invocation.get("input_digest") not in (None, actual_in):
        errors.append("PREFAB_CONSUMER_INPUT_DIGEST_MISMATCH")
    if invocation.get("output_digest") not in (None, actual_out):
        errors.append("PREFAB_CONSUMER_OUTPUT_DIGEST_MISMATCH")
    if invocation.get("input_digest") is None or invocation.get("output_digest") is None:
        errors.append("PREFAB_CONSUMER_DIGEST_MISSING")


def _validate_environment(prefab: dict, expected_environment, errors: list[str]) -> None:
    if expected_environment is None:
        return
    if not isinstance(expected_environment, dict) or not expected_environment:
        errors.append("PREFAB_ENVIRONMENT_INVALID")
        return
    env = prefab.get("environment")
    if not isinstance(env, dict):
        errors.append("PREFAB_ENVIRONMENT_MISSING")
        return
    for key, expected in expected_environment.items():
        if env.get(key) != expected:
            errors.append(f"PREFAB_ENVIRONMENT_MISMATCH:{key}")


def _validate_rollback_fallback(prefab: dict, errors: list[str]) -> None:
    rollback = prefab.get("rollback")
    if isinstance(rollback, dict):
        if not rollback:
            errors.append("PREFAB_ROLLBACK_MISSING")
    elif not _nonempty_str(rollback):
        errors.append("PREFAB_ROLLBACK_MISSING")
    fallback = prefab.get("fallback")
    if isinstance(fallback, dict):
        if not fallback or not _nonempty_str(fallback.get("mode", "")):
            errors.append("PREFAB_FALLBACK_MISSING")
    elif not _nonempty_str(fallback):
        errors.append("PREFAB_FALLBACK_MISSING")


def qualify_prefab(
    prefab: dict,
    *,
    now=None,
    expected_environment: dict | None = None,
    consumer_receipt: dict | None = None,
) -> dict:
    """Validate and qualify a prefab, returning a deterministic receipt.

    The prefab is ``QUALIFIED`` only when it has a valid semver version, at
    least two passing positive replays, at least two passing negative replays,
    bounded evolution metadata, rollback/fallback, a future expiry, matching
    environment (when required) and an actual consumer receipt bound to the
    prefab digest.
    """
    errors: list[str] = []
    if not isinstance(prefab, dict):
        return {
            "kind": QUALIFICATION_KIND,
            "schema_version": PREFAB_SCHEMA_VERSION,
            "ok": False,
            "status": "REJECTED",
            "lifecycle_state": "REJECTED",
            "errors": ["PREFAB_NOT_OBJECT"],
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "digest": sha256_canonical(["PREFAB_NOT_OBJECT"]),
        }
    if prefab.get("kind") not in (None, PREFAB_KIND):
        errors.append("PREFAB_KIND_INVALID")
    if not _nonempty_str(prefab.get("prefab_id")):
        errors.append("PREFAB_ID_MISSING")
    version = prefab.get("version")
    if version is None or (isinstance(version, str) and not version.strip()):
        errors.append("PREFAB_VERSION_MISSING")
    elif not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
        errors.append("PREFAB_VERSION_INVALID")

    now_dt = _utc_now(now)
    expired = False
    expires_at = prefab.get("expires_at")
    expires_norm = None
    if expires_at is None or (isinstance(expires_at, str) and not expires_at.strip()):
        errors.append("PREFAB_EXPIRY_MISSING")
    else:
        try:
            expires_dt = _parse_time(expires_at, field="expires_at")
            expires_norm = _iso(expires_dt)
            if now_dt >= expires_dt:
                expired = True
                errors.append("PREFAB_EXPIRED")
        except PrefabError:
            errors.append("PREFAB_EXPIRY_INVALID")

    replay_results = []
    if isinstance(prefab, dict):
        _validate_workload(prefab, errors)
        replay_results = _validate_replays(prefab, errors)
    _validate_bounds(prefab, errors)
    _validate_rollback_fallback(prefab, errors)
    _validate_environment(prefab, expected_environment, errors)

    digest = prefab_digest(prefab) if isinstance(prefab, dict) else ""
    receipt = consumer_receipt if consumer_receipt is not None else prefab.get("consumer_receipt")
    _validate_consumer(prefab, digest, receipt, errors)

    result_errors = sorted(set(errors))
    ok = not result_errors
    state = "EXPIRED" if expired else ("QUALIFIED" if ok else "REJECTED")
    out = {
        "kind": QUALIFICATION_KIND,
        "schema_version": PREFAB_SCHEMA_VERSION,
        "prefab_id": prefab.get("prefab_id"),
        "version": prefab.get("version"),
        "prefab_digest": digest,
        "ok": ok,
        "status": "QUALIFIED" if ok else "REJECTED",
        "lifecycle_state": state,
        "errors": result_errors,
        "now": _iso(now_dt),
        "expires_at": expires_norm,
        "positive_cases": len(prefab.get("positive_replay") or [])
        if isinstance(prefab.get("positive_replay"), list)
        else 0,
        "negative_cases": len(prefab.get("negative_replay") or [])
        if isinstance(prefab.get("negative_replay"), list)
        else 0,
        "replay_execution": replay_results,
        "consumer": receipt.get("consumer") if isinstance(receipt, dict) else None,
        "fallback": copy.deepcopy(prefab.get("fallback")),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out


def is_expired(prefab: dict, *, now=None) -> bool:
    if not isinstance(prefab, dict) or not prefab.get("expires_at"):
        raise PrefabError("prefab expiry is missing")
    return _utc_now(now) >= _parse_time(prefab["expires_at"], field="expires_at")


def rollback_prefab(
    prefab: dict,
    *,
    reason: str,
    now=None,
    actor: str = "main",
) -> dict:
    """Produce a deterministic rollback receipt returning to the fallback path."""
    errors: list[str] = []
    if not isinstance(prefab, dict):
        return {
            "kind": ROLLBACK_KIND,
            "schema_version": PREFAB_SCHEMA_VERSION,
            "ok": False,
            "status": "REJECTED",
            "lifecycle_state": "REJECTED",
            "errors": ["PREFAB_NOT_OBJECT"],
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "digest": sha256_canonical(["PREFAB_NOT_OBJECT"]),
        }
    if not _nonempty_str(reason):
        errors.append("ROLLBACK_REASON_REQUIRED")
    if not _nonempty_str(actor):
        errors.append("ROLLBACK_ACTOR_REQUIRED")
    _validate_rollback_fallback(prefab, errors)
    now_dt = _utc_now(now)
    fallback = prefab.get("fallback")
    fallback_mode = fallback.get("mode") if isinstance(fallback, dict) else fallback
    ok = not errors
    out = {
        "kind": ROLLBACK_KIND,
        "schema_version": PREFAB_SCHEMA_VERSION,
        "prefab_id": prefab.get("prefab_id"),
        "version": prefab.get("version"),
        "prefab_digest": prefab_digest(prefab),
        "ok": ok,
        "status": "ROLLED_BACK" if ok else "REJECTED",
        "lifecycle_state": "ROLLED_BACK" if ok else "REJECTED",
        "reason": reason if isinstance(reason, str) else str(reason),
        "actor": actor,
        "rollback": copy.deepcopy(prefab.get("rollback")),
        "fallback": copy.deepcopy(fallback),
        "fallback_mode": fallback_mode,
        "now": _iso(now_dt),
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out


def lifecycle_status(
    prefab: dict,
    *,
    now=None,
    expected_environment: dict | None = None,
    consumer_receipt: dict | None = None,
) -> dict:
    """Qualification + lifecycle state view (no wall-clock unless now is omitted)."""
    qual = qualify_prefab(
        prefab,
        now=now,
        expected_environment=expected_environment,
        consumer_receipt=consumer_receipt,
    )
    out = {
        "kind": LIFECYCLE_KIND,
        "schema_version": PREFAB_SCHEMA_VERSION,
        "prefab_id": prefab.get("prefab_id") if isinstance(prefab, dict) else None,
        "version": prefab.get("version") if isinstance(prefab, dict) else None,
        "prefab_digest": qual.get("prefab_digest"),
        "lifecycle_state": qual.get("lifecycle_state"),
        "qualified": qual.get("ok") is True,
        "expires_at": qual.get("expires_at"),
        "fallback": qual.get("fallback"),
        "qualification": qual,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out
