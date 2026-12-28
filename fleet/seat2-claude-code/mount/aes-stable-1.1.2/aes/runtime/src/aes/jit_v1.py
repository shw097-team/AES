"""AES v1.0.0 JIT seven-duty routing (AMBP r14, REQ-AES-119).

The seven shared duties are always *considered* per task, never always-on and
never silently omitted.  Routing is an exact set: every task must carry exactly
one decision for each of the seven duties.  An ``INVOKED`` duty is only counted
when a real invocation receipt and a real downstream consumer receipt exist and
their digests chain to the produced artifact bytes.

This module is pure standard library.  It does not schedule and it never
replaces the Native Codex scheduler: Harness and Trajectory decisions must bind
to ``NATIVE_CODEX``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

from . import prefab_v1

JIT_SCHEMA_VERSION = 1
CLAIM_CEILING = "TEST_ENV_ONLY"
ROUTING_RECEIPT_KIND = "AES_JIT_SEVEN_DUTY_ROUTING_RECEIPT"
INVOCATION_KIND = "AES_JIT_DUTY_INVOCATION_RECEIPT"
CONSUMPTION_KIND = "AES_JIT_DUTY_CONSUMPTION_RECEIPT"

DUTIES = (
    "Context",
    "Skill",
    "Harness",
    "Trajectory",
    "ToolRealization",
    "Verification",
    "Evolution",
)
STATUSES = ("INVOKED", "NOT_TRIGGERED", "BLOCKED", "SKIPPED_BY_POLICY")
NATIVE_SCHEDULER_OWNER = "NATIVE_CODEX"
SKILL_DISCLOSURE_LEVELS = ("metadata", "instructions", "reference")
MAX_EVOLUTION_ROUNDS = 5
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")

# Structured task features -> duties.  Triggers are derived from these features
# only; caller-supplied booleans or unrelated trigger labels are rejected.
DUTY_TRIGGERS: dict[str, set[str]] = {
    "Context": {"context_projection", "acl_scoped_context", "budget_constrained"},
    "Skill": {"skill_needed", "procedural_disclosure"},
    "Harness": {"harness_needed", "sandboxed_execution"},
    "Trajectory": {"trajectory_needed", "resume_required", "replay_required"},
    "ToolRealization": {"tool_realization_needed", "external_dependency", "tool_replacement"},
    "Verification": {"verification_required", "behavior_change", "substantive_claim"},
    "Evolution": {"prefab_reuse", "evolution_candidate", "repeated_success"},
}
KNOWN_FEATURES = frozenset().union(*DUTY_TRIGGERS.values())

CONTEXT_PROJECTION_FIELDS = ("source", "version", "acl", "requirements", "acceptance", "budget")
VERIFICATION_RESULTS = ("PASS", "FAIL")


class JitError(ValueError):
    """Raised on invalid JIT routing API input or unsafe receipt paths."""


def canonical_bytes(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_canonical(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def derive_trigger_basis(task_features) -> dict[str, list[str]]:
    """Derive duty triggers deterministically from structured task features."""
    out: dict[str, set[str]] = {}
    if not isinstance(task_features, (list, tuple, set)):
        return {}
    for feature in task_features:
        if not isinstance(feature, str):
            continue
        for duty, triggers in DUTY_TRIGGERS.items():
            if feature in triggers:
                out.setdefault(duty, set()).add(feature)
    return {duty: sorted(vals) for duty, vals in sorted(out.items())}


def decision_digest(decision: dict) -> str:
    """Canonical digest of a non-invoked decision body (excludes ``digest``)."""
    body = {k: v for k, v in decision.items() if k != "digest"}
    return sha256_canonical(body)


def seal_decision(decision: dict) -> dict:
    out = copy.deepcopy(decision)
    out["digest"] = decision_digest(out)
    return out


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def _safe_child(base_dir: Path, ref: str) -> Path | None:
    if not _nonempty_str(ref):
        return None
    candidate = Path(ref)
    if candidate.is_absolute() or ".." in candidate.parts:
        return None
    root = base_dir.resolve()
    target = (root / candidate).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target


def _load_json_ref(base_dir: Path | None, ref, *, label: str):
    """Return (data, error_token)."""
    if not _nonempty_str(ref):
        return None, f"EVIDENCE_REF_MISSING:{label}"
    if base_dir is None:
        return None, f"BASE_DIR_REQUIRED_FOR_RECEIPT_REFS:{label}"
    target = _safe_child(base_dir, ref)
    if target is None:
        return None, f"EVIDENCE_REF_UNSAFE:{label}"
    if not target.is_file():
        return None, f"EVIDENCE_REF_MISSING:{label}"
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001 - malformed receipt fails closed
        return None, f"EVIDENCE_REF_INVALID_JSON:{label}"
    if not isinstance(data, dict):
        return None, f"EVIDENCE_KIND_MISMATCH:{label}:not_object"
    return data, None


def issue_invocation(
    duty: str,
    task_id: str,
    *,
    producer: str,
    consumer: str,
    artifact_bytes,
    effect: str,
    base_dir: str | Path,
) -> dict:
    """Write a real artifact + invocation receipt + consumer receipt bundle.

    The artifact digest is the decision ``digest``; the raw receipt carries the
    output digest and artifact ref; the consumer receipt carries the same digest
    as ``input_digest`` plus the consumer effect.  All paths are relative to
    ``base_dir`` and deterministic.
    """
    if duty not in DUTIES:
        raise JitError(f"unknown duty: {duty}")
    for name, value in (("task_id", task_id), ("producer", producer), ("consumer", consumer)):
        if not _nonempty_str(value) or not SAFE_ID_RE.fullmatch(value):
            raise JitError(f"{name} must be a safe non-empty identifier")
    if not _nonempty_str(effect):
        raise JitError("effect must be a non-empty description")
    if isinstance(artifact_bytes, str):
        payload = artifact_bytes.encode("utf-8")
    elif isinstance(artifact_bytes, (bytes, bytearray)):
        payload = bytes(artifact_bytes)
    else:
        raise JitError("artifact_bytes must be str or bytes")

    root = Path(base_dir)
    root.mkdir(parents=True, exist_ok=True)
    artifact_rel = f"artifacts/{task_id}/{duty}.artifact"
    raw_rel = f"receipts/{task_id}/{duty}.invocation.json"
    cons_rel = f"receipts/{task_id}/{duty}.consumption.json"
    artifact_path = root / artifact_rel
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()

    raw_receipt = {
        "kind": INVOCATION_KIND,
        "schema_version": JIT_SCHEMA_VERSION,
        "duty": duty,
        "task_id": task_id,
        "producer": producer,
        "output_digest": digest,
        "output_artifact_ref": artifact_rel,
    }
    consumption_receipt = {
        "kind": CONSUMPTION_KIND,
        "schema_version": JIT_SCHEMA_VERSION,
        "duty": duty,
        "task_id": task_id,
        "consumer": consumer,
        "producer": producer,
        "input_digest": digest,
        "effect": effect,
    }
    _write_json(root / raw_rel, raw_receipt)
    _write_json(root / cons_rel, consumption_receipt)
    return {
        "duty": duty,
        "task_id": task_id,
        "raw_ref": raw_rel,
        "consumption_ref": cons_rel,
        "digest": digest,
        "producer": producer,
        "consumer": consumer,
        "artifact_ref": artifact_rel,
    }


def make_invoked_decision(
    duty: str,
    task_id: str,
    *,
    task_features,
    producer: str,
    consumer: str,
    artifact_bytes,
    effect: str,
    base_dir: str | Path,
    reason: str = "triggered and authorized",
    extra: dict | None = None,
) -> dict:
    """Build a sealed INVOKED decision backed by real receipt files."""
    bundle = issue_invocation(
        duty,
        task_id,
        producer=producer,
        consumer=consumer,
        artifact_bytes=artifact_bytes,
        effect=effect,
        base_dir=base_dir,
    )
    decision = {
        "duty": duty,
        "task_id": task_id,
        "status": "INVOKED",
        "trigger_basis": derive_trigger_basis(task_features).get(duty, []),
        "reason": reason,
        "authorized": True,
        "producer": producer,
        "consumer": consumer,
        "raw_ref": bundle["raw_ref"],
        "consumption_ref": bundle["consumption_ref"],
        "digest": bundle["digest"],
    }
    if extra:
        for key, value in extra.items():
            if key in decision:
                raise JitError(f"extra must not override core field: {key}")
            decision[key] = value
    return decision


def make_noninvoked_decision(
    duty: str,
    task_id: str,
    *,
    task_features,
    status: str,
    reason: str,
    authorized: bool = False,
    consumer=None,
    consumption_ref=None,
    policy_ref: str | None = None,
    extra: dict | None = None,
) -> dict:
    """Build a sealed non-INVOKED decision (NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY)."""
    if duty not in DUTIES:
        raise JitError(f"unknown duty: {duty}")
    if status not in ("NOT_TRIGGERED", "BLOCKED", "SKIPPED_BY_POLICY"):
        raise JitError("status must be one of NOT_TRIGGERED, BLOCKED, SKIPPED_BY_POLICY")
    decision = {
        "duty": duty,
        "task_id": task_id,
        "status": status,
        "trigger_basis": derive_trigger_basis(task_features).get(duty, []),
        "reason": reason,
        "authorized": bool(authorized),
        "consumer": consumer,
        "consumption_ref": consumption_ref,
    }
    if policy_ref is not None:
        decision["policy_ref"] = policy_ref
    if extra:
        for key, value in extra.items():
            if key in decision:
                raise JitError(f"extra must not override core field: {key}")
            decision[key] = value
    return seal_decision(decision)


def validate_context_projection(projection) -> list[str]:
    """Context must project source/version/ACL/requirements/acceptance/budget."""
    errors: list[str] = []
    if not isinstance(projection, dict):
        return ["CONTEXT_PROJECTION_REQUIRED"]
    for field in CONTEXT_PROJECTION_FIELDS:
        if field not in projection or projection[field] is None:
            errors.append(f"CONTEXT_PROJECTION_FIELD_MISSING:{field}")
    if "source" in projection and projection["source"] is not None:
        source = projection["source"]
        if isinstance(source, str):
            if not source.strip():
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:source")
        elif isinstance(source, list):
            if not source or any(not _nonempty_str(item) for item in source):
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:source")
        else:
            errors.append("CONTEXT_PROJECTION_FIELD_INVALID:source")
    if "version" in projection and projection["version"] is not None:
        if not _nonempty_str(projection["version"]):
            errors.append("CONTEXT_PROJECTION_FIELD_INVALID:version")
    if "acl" in projection and projection["acl"] is not None:
        acl = projection["acl"]
        if isinstance(acl, dict):
            if not acl:
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:acl")
            if acl.get("allowed") is False or acl.get("effect") == "DENY":
                errors.append("CONTEXT_PROJECTION_ACL_DENIED")
        elif isinstance(acl, list):
            if not acl or any(not _nonempty_str(item) for item in acl):
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:acl")
        elif not _nonempty_str(acl):
            errors.append("CONTEXT_PROJECTION_FIELD_INVALID:acl")
    for list_field in ("requirements", "acceptance"):
        if list_field in projection and projection[list_field] is not None:
            val = projection[list_field]
            if not isinstance(val, list) or not val or any(not _nonempty_str(x) for x in val):
                errors.append(f"CONTEXT_PROJECTION_FIELD_INVALID:{list_field}")
    if "budget" in projection and projection["budget"] is not None:
        budget = projection["budget"]
        if isinstance(budget, bool):
            errors.append("CONTEXT_PROJECTION_FIELD_INVALID:budget")
        elif isinstance(budget, (int, float)):
            if budget <= 0:
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:budget")
        elif isinstance(budget, dict):
            numeric = [
                budget.get(k)
                for k in ("max_tokens", "max_wall_seconds", "max_cost", "tokens", "wall_seconds")
                if k in budget
            ]
            if not numeric or any(
                isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0 for v in numeric
            ):
                errors.append("CONTEXT_PROJECTION_FIELD_INVALID:budget")
        else:
            errors.append("CONTEXT_PROJECTION_FIELD_INVALID:budget")
    return sorted(set(errors))


def validate_skill_disclosure(disclosure) -> list[str]:
    """Progressive disclosure: metadata -> instructions -> reference, no skips."""
    if not isinstance(disclosure, dict):
        return ["SKILL_DISCLOSURE_REQUIRED"]
    errors: list[str] = []
    stages = disclosure.get("stages")
    if not isinstance(stages, list) or not stages:
        return ["SKILL_DISCLOSURE_REQUIRED"]
    if disclosure.get("eager") is True or disclosure.get("load_all") is True:
        errors.append("SKILL_EAGER_LOAD")
    if stages[0] != "metadata":
        errors.append("SKILL_DISCLOSURE_ORDER")
    seen: set[str] = set()
    last_index = -1
    for stage in stages:
        if stage not in SKILL_DISCLOSURE_LEVELS:
            errors.append(f"SKILL_DISCLOSURE_LEVEL_UNKNOWN:{stage}")
            continue
        if stage in seen:
            errors.append(f"SKILL_DISCLOSURE_DUPLICATE:{stage}")
            continue
        seen.add(stage)
        index = SKILL_DISCLOSURE_LEVELS.index(stage)
        if last_index >= 0 and index > last_index + 1:
            errors.append(f"SKILL_DISCLOSURE_SKIP:{stage}")
        last_index = index
    return sorted(set(errors))


def validate_tool_realization(realization, *, decision_consumer: str | None) -> list[str]:
    errors: list[str] = []
    if not isinstance(realization, dict):
        return ["TOOL_REALIZATION_REQUIRED"]
    for field in ("tool_id", "version", "selection", "state"):
        if field not in realization or realization.get(field) is None:
            errors.append(f"TOOL_REALIZATION_FIELD_MISSING:{field}")
    if "tool_id" in realization and not _nonempty_str(realization.get("tool_id")):
        errors.append("TOOL_REALIZATION_FIELD_INVALID:tool_id")
    if "version" in realization:
        version = realization.get("version")
        if not isinstance(version, str) or not SEMVER_RE.fullmatch(version):
            errors.append("TOOL_REALIZATION_FIELD_INVALID:version")
    if "selection" in realization and realization.get("selection") not in (
        "Selected",
        "SELECTED",
        "NATIVE",
    ):
        errors.append("TOOL_REALIZATION_FIELD_INVALID:selection")
    if "state" in realization and realization.get("state") not in (
        "QUALIFIED",
        "ACTIVE",
        "CONSUMED",
    ):
        errors.append("TOOL_REALIZATION_FIELD_INVALID:state")
    declared_consumer = realization.get("consumer")
    if declared_consumer is not None and declared_consumer != decision_consumer:
        errors.append("TOOL_REALIZATION_CONSUMER_MISMATCH")
    return sorted(set(errors))


def validate_verification(verification) -> list[str]:
    errors: list[str] = []
    if not isinstance(verification, dict):
        return ["VERIFICATION_REQUIRED"]
    oracle = verification.get("oracle_digest")
    if not isinstance(oracle, str) or not HEX64_RE.fullmatch(oracle):
        errors.append("VERIFICATION_ORACLE_DIGEST_INVALID")
    if verification.get("result") not in VERIFICATION_RESULTS:
        errors.append("VERIFICATION_RESULT_INVALID")
    if verification.get("fresh") is False:
        errors.append("VERIFICATION_STALE")
    return sorted(set(errors))


def validate_evolution_bounds(bounds, decision: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(bounds, dict):
        return ["EVOLUTION_UNBOUNDED"]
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
    if decision.get("unbounded_self_rewrite") is True:
        errors.append("EVOLUTION_UNBOUNDED")
    if bounds.get("self_rewrite") == "UNBOUNDED":
        errors.append("EVOLUTION_UNBOUNDED")
    return sorted(set(errors))


def _validate_invocation_receipt(
    raw: dict,
    decision: dict,
    duty: str,
    task_id: str,
    base_dir: Path | None,
    errors: list[str],
) -> None:
    if not isinstance(raw, dict):
        errors.append(f"EVIDENCE_KIND_MISMATCH:{duty}:invocation_receipt")
        return
    checks = (
        ("kind", INVOCATION_KIND),
        ("duty", duty),
        ("task_id", task_id),
        ("producer", decision.get("producer")),
        ("output_digest", decision.get("digest")),
    )
    for key, expected in checks:
        if raw.get(key) != expected:
            errors.append(f"INVOCATION_RECEIPT_MISMATCH:{duty}:{key}")
    artifact_ref = raw.get("output_artifact_ref")
    if not _nonempty_str(artifact_ref):
        errors.append(f"INVOCATION_ARTIFACT_MISSING:{duty}")
        return
    if base_dir is not None:
        artifact_path = _safe_child(base_dir, artifact_ref)
        if artifact_path is None:
            errors.append(f"INVOCATION_ARTIFACT_UNSAFE:{duty}")
        elif not artifact_path.is_file():
            errors.append(f"INVOCATION_ARTIFACT_MISSING:{duty}")
        else:
            actual = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            if actual != raw.get("output_digest"):
                errors.append(f"ARTIFACT_DIGEST_MISMATCH:{duty}")


def _validate_consumption_receipt(
    cons: dict,
    decision: dict,
    duty: str,
    task_id: str,
    errors: list[str],
) -> None:
    if not isinstance(cons, dict):
        errors.append(f"EVIDENCE_KIND_MISMATCH:{duty}:consumption_receipt")
        return
    checks = (
        ("kind", CONSUMPTION_KIND),
        ("duty", duty),
        ("task_id", task_id),
        ("consumer", decision.get("consumer")),
        ("input_digest", decision.get("digest")),
    )
    for key, expected in checks:
        if cons.get(key) != expected:
            errors.append(f"CONSUMPTION_MISMATCH:{duty}:{key}")
    if not _nonempty_str(cons.get("effect")):
        errors.append(f"CONSUMPTION_MISMATCH:{duty}:effect")
    if cons.get("consumer") == decision.get("producer"):
        errors.append(f"SELF_CONSUMPTION:{duty}")


def evaluate_routing(
    decisions,
    *,
    task_id: str,
    task_features,
    base_dir: str | Path | None = None,
    now=None,
    expected_environment: dict | None = None,
    require_all: bool = True,
) -> dict:
    """Validate one task's exact-set routing across the seven JIT duties."""
    errors: list[str] = []
    if not isinstance(decisions, list):
        return {
            "ok": False,
            "status": "FAIL_CLOSED",
            "task_id": task_id,
            "errors": ["DECISIONS_NOT_LIST"],
            "counts": {s: 0 for s in STATUSES},
            "considered": 0,
            "invoked": 0,
            "exact_set": bool(require_all),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    if not _nonempty_str(task_id):
        errors.append("TASK_ID_INVALID")
    if not isinstance(task_features, (list, tuple, set)):
        errors.append("TASK_FEATURES_INVALID")
        features: list[str] = []
    else:
        features = []
        for feature in task_features:
            if not isinstance(feature, str) or feature not in KNOWN_FEATURES:
                errors.append(f"UNKNOWN_TASK_FEATURE:{feature}")
            else:
                features.append(feature)
    derived = derive_trigger_basis(features)
    root = Path(base_dir) if base_dir is not None else None

    seen: set[str] = set()
    counts = {s: 0 for s in STATUSES}
    for decision in decisions:
        if not isinstance(decision, dict):
            errors.append("DECISION_NOT_OBJECT")
            continue
        duty = decision.get("duty")
        if duty not in DUTIES:
            errors.append(f"UNKNOWN_DUTY:{duty}")
            continue
        if duty in seen:
            errors.append(f"DUPLICATE_DUTY:{duty}")
            continue
        seen.add(duty)

        for field in ("trigger_basis", "status", "consumer", "consumption_ref", "digest"):
            if field not in decision:
                errors.append(f"DECISION_FIELD_MISSING:{duty}:{field}")

        status = decision.get("status")
        if status not in STATUSES:
            errors.append(f"STATUS_INVALID:{duty}:{status}")
            continue
        counts[status] += 1

        # Always-on/resident duties are rejected even when triggered.
        if (
            decision.get("always_on") is True
            or decision.get("activation") == "ALWAYS_ON"
            or decision.get("activation_mode") == "ALWAYS_ON"
            or decision.get("resident") is True
        ):
            errors.append(f"ALWAYS_ON_NOT_ALLOWED:{duty}")

        trigger_basis = decision.get("trigger_basis")
        declared: list[str] | None
        if "trigger_basis" in decision:
            if not isinstance(trigger_basis, list) or any(
                not _nonempty_str(item) for item in trigger_basis
            ):
                errors.append(f"TRIGGER_BASIS_INVALID:{duty}")
                declared = None
            else:
                declared = sorted(set(trigger_basis))
                if len(declared) != len(trigger_basis):
                    errors.append(f"TRIGGER_BASIS_DUPLICATE:{duty}")
        else:
            declared = None
        required = derived.get(duty, [])
        if declared is not None and declared != required:
            errors.append(f"TRIGGER_BASIS_MISMATCH:{duty}")
            if any(feature not in features for feature in declared):
                errors.append(f"INJECTED_UNRELATED_TRIGGER:{duty}")
        triggered = bool(required)
        authorized = decision.get("authorized") is True

        # Native scheduler preservation (never replaced by Harness/Trajectory/JIT).
        if decision.get("replaces_native_scheduler") is True or decision.get("owns_scheduling") is True:
            errors.append(f"SCHEDULER_REPLACEMENT_FORBIDDEN:{duty}")
        if decision.get("native_scheduler_preserved") is False:
            errors.append(f"SCHEDULER_REPLACEMENT_FORBIDDEN:{duty}")
        if "scheduler_owner" in decision and decision.get("scheduler_owner") not in (
            None,
            NATIVE_SCHEDULER_OWNER,
        ):
            errors.append(f"NATIVE_SCHEDULER_REQUIRED:{duty}")

        if status == "INVOKED":
            if not triggered:
                errors.append(f"INVOKED_WITHOUT_TRIGGER:{duty}")
            if declared == []:
                errors.append(f"INVOKED_WITHOUT_TRIGGER:{duty}")
            digest = decision.get("digest")
            if not _nonempty_str(digest):
                errors.append(f"DIGEST_MISSING:{duty}")
            elif not HEX64_RE.fullmatch(digest):
                errors.append(f"DIGEST_INVALID:{duty}")
            consumer = decision.get("consumer")
            if not _nonempty_str(consumer):
                errors.append(f"ORPHAN_OUTPUT:{duty}:missing_consumer")
            if not _nonempty_str(decision.get("consumption_ref")):
                errors.append(f"ORPHAN_OUTPUT:{duty}:missing_consumption_ref")
            producer = decision.get("producer")
            if not _nonempty_str(producer):
                errors.append(f"INVOCATION_EVIDENCE_MISSING:{duty}:producer")
            if not _nonempty_str(decision.get("raw_ref")):
                errors.append(f"INVOCATION_EVIDENCE_MISSING:{duty}:raw_ref")
            if _nonempty_str(producer) and _nonempty_str(consumer) and producer == consumer:
                errors.append(f"SELF_CONSUMPTION:{duty}")

            raw = decision.get("invocation_receipt")
            if not isinstance(raw, dict):
                raw, raw_err = _load_json_ref(
                    root, decision.get("raw_ref"), label=f"{duty}:raw_ref"
                )
                if raw_err:
                    errors.append(raw_err)
            cons = decision.get("consumption_receipt")
            if not isinstance(cons, dict):
                cons, cons_err = _load_json_ref(
                    root, decision.get("consumption_ref"), label=f"{duty}:consumption_ref"
                )
                if cons_err:
                    errors.append(cons_err)
            if isinstance(raw, dict):
                _validate_invocation_receipt(raw, decision, duty, task_id, root, errors)
            if isinstance(cons, dict):
                _validate_consumption_receipt(cons, decision, duty, task_id, errors)

            if duty in ("Harness", "Trajectory"):
                if (
                    decision.get("native_scheduler_preserved") is not True
                    or decision.get("scheduler_owner") != NATIVE_SCHEDULER_OWNER
                ):
                    errors.append(f"NATIVE_SCHEDULER_REQUIRED:{duty}")

            if duty == "Context":
                errors.extend(validate_context_projection(decision.get("context_projection")))
            elif duty == "Skill":
                if not _nonempty_str(decision.get("skill_id")):
                    errors.append("SKILL_ID_REQUIRED")
                errors.extend(validate_skill_disclosure(decision.get("progressive_disclosure")))
            elif duty == "ToolRealization":
                errors.extend(
                    validate_tool_realization(
                        decision.get("tool_realization"), decision_consumer=consumer
                    )
                )
            elif duty == "Verification":
                errors.extend(validate_verification(decision.get("verification")))
            elif duty == "Evolution":
                errors.extend(validate_evolution_bounds(decision.get("evolution_bounds"), decision))
                prefab = decision.get("prefab")
                if not isinstance(prefab, dict):
                    if _nonempty_str(decision.get("prefab_ref")) and root is not None:
                        prefab, prefab_err = _load_json_ref(
                            root, decision.get("prefab_ref"), label=f"{duty}:prefab_ref"
                        )
                        if prefab_err:
                            errors.append(prefab_err)
                    else:
                        errors.append("EVOLUTION_PREFAB_REQUIRED")
                if isinstance(prefab, dict):
                    prefab_receipt = decision.get("prefab_consumer_receipt")
                    if prefab_receipt is None:
                        prefab_receipt = prefab.get("consumer_receipt")
                    env = decision.get("environment")
                    if env is None:
                        env = expected_environment
                    qual = prefab_v1.qualify_prefab(
                        prefab,
                        now=now,
                        expected_environment=env,
                        consumer_receipt=prefab_receipt,
                    )
                    if not qual.get("ok"):
                        for prefab_error in qual.get("errors", []):
                            errors.append(f"EVOLUTION_PREFAB:{prefab_error}")
                    declared_version = decision.get("prefab_version")
                    if declared_version is not None and declared_version != prefab.get("version"):
                        errors.append("EVOLUTION_PREFAB_VERSION_MISMATCH")
                    prefab_consumer = qual.get("consumer")
                    if _nonempty_str(prefab_consumer) and _nonempty_str(consumer):
                        if prefab_consumer != consumer:
                            errors.append("EVOLUTION_CONSUMER_MISMATCH")
        else:
            reason = str(decision.get("reason") or "").strip()
            if not reason:
                errors.append(f"REASON_REQUIRED:{duty}:{status}")
            if status == "NOT_TRIGGERED":
                if triggered:
                    errors.append(f"ROUTING_VIOLATION:{duty}:{status}")
            elif status == "BLOCKED":
                if not triggered:
                    errors.append(f"STATUS_WITHOUT_TRIGGER:{duty}:BLOCKED")
                if authorized:
                    errors.append(f"ROUTING_VIOLATION:{duty}:BLOCKED_AUTHORIZED")
            elif status == "SKIPPED_BY_POLICY":
                if not triggered:
                    errors.append(f"SKIPPED_NOT_TRIGGERED:{duty}")
                if authorized:
                    errors.append(f"ROUTING_VIOLATION:{duty}:SKIPPED_AUTHORIZED")
                if not _nonempty_str(decision.get("policy_ref")):
                    errors.append(f"POLICY_REF_REQUIRED:{duty}")
            if triggered and authorized and status != "INVOKED":
                errors.append(f"ROUTING_VIOLATION:{duty}:{status}")
            digest = decision.get("digest")
            if isinstance(digest, str) and HEX64_RE.fullmatch(digest):
                if digest != decision_digest(decision):
                    errors.append(f"DECISION_DIGEST_MISMATCH:{duty}")

    if require_all:
        for duty in DUTIES:
            if duty not in seen:
                errors.append(f"MISSING_DUTY:{duty}")

    result_errors = sorted(set(errors))
    ok = not result_errors
    return {
        "ok": ok,
        "status": "PASS_TESTED" if ok else "FAIL_CLOSED",
        "task_id": task_id,
        "errors": result_errors,
        "counts": counts,
        "considered": len(seen),
        "invoked": counts["INVOKED"],
        "exact_set": bool(require_all),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def evaluate_task_routing(
    task_decisions: dict,
    *,
    task_features_by_task: dict,
    base_dir: str | Path | None = None,
    now=None,
    expected_environment: dict | None = None,
) -> dict:
    """Per-task exact-set evaluation across all tasks; fail-closed receipt."""
    errors: list[str] = []
    results: dict[str, dict] = {}
    if not isinstance(task_decisions, dict) or not task_decisions:
        return {
            "kind": ROUTING_RECEIPT_KIND,
            "schema_version": JIT_SCHEMA_VERSION,
            "ok": False,
            "status": "FAIL_CLOSED",
            "errors": ["TASK_DECISIONS_EMPTY"],
            "results": {},
            "tasks": 0,
            "exact_set": True,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "digest": sha256_canonical(["TASK_DECISIONS_EMPTY"]),
        }
    if not isinstance(task_features_by_task, dict):
        task_features_by_task = {}
        errors.append("TASK_FEATURES_MAP_INVALID")
    for task_id in sorted(task_decisions):
        decs = task_decisions[task_id]
        if task_id not in task_features_by_task:
            errors.append(f"{task_id}:TASK_FEATURES_MISSING")
            features = []
        else:
            features = task_features_by_task[task_id]
        r = evaluate_routing(
            decs,
            task_id=task_id,
            task_features=features,
            base_dir=base_dir,
            now=now,
            expected_environment=expected_environment,
            require_all=True,
        )
        results[task_id] = r
        errors.extend(f"{task_id}:{e}" for e in r.get("errors", []))
    for task_id in sorted(task_features_by_task):
        if task_id not in task_decisions:
            errors.append(f"{task_id}:TASK_ROUTING_MISSING")
    result_errors = sorted(set(errors))
    ok = not result_errors
    out = {
        "kind": ROUTING_RECEIPT_KIND,
        "schema_version": JIT_SCHEMA_VERSION,
        "ok": ok,
        "status": "PASS_TESTED" if ok else "FAIL_CLOSED",
        "errors": result_errors,
        "results": results,
        "tasks": len(results),
        "exact_set": True,
        "duties": list(DUTIES),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out
