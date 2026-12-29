"""AES Owner Policy Pack v1.0 -- pure-stdlib deterministic PDP (r21 runtime).

This is the admitted ``AES_OWNER_POLICY_PACK`` v1.0 runtime evaluator
(``ADMITTED_PRIMARY_POLICY_PACK_R21``, ``effective=true``, version ``1.0.0``).
It adapts the v0.2 research prototype into the actual AES runtime
implementation with a closed policy schema, closed facts validation,
deny-overrides, four routings, ``AES_POLICY_DECISION_V1`` receipts with a
deterministic hash chain, deterministic replay and table-indexed lookup.

No network, no LLM verdict authority, no second runtime, stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

POLICY_KIND = "AES_OWNER_POLICY_PACK"
POLICY_ID = "aes-owner-policy-pack"
EXPECTED_STATUS = "ADMITTED_PRIMARY_POLICY_PACK_R21"
EXPECTED_SCHEMA_VERSION = "1.0"
RECEIPT_KIND = "AES_POLICY_DECISION_V1"

VERDICTS = ("AUTO", "ESCALATE", "FORBID")
EXCEPTION_CLASSES = (
    "INTENT_CONFLICT",
    "IRREVERSIBLE_ACTION",
    "BUDGET_OVERRUN",
    "POLICY_NOT_COVERED",
)
ROUTINGS = ("RUN_AUTO", "STOP_FORBIDDEN", "ESCALATE_OWNER", "INTERNAL_REMEDIATION")
ROUTING_TO_GRANT = {
    "RUN_AUTO": "ALLOW",
    "STOP_FORBIDDEN": "DENY_FORBID",
    "ESCALATE_OWNER": "ESCALATE_HOLD",
    "INTERNAL_REMEDIATION": "ESCALATE_HOLD",
}
GENESIS_HASH = "0" * 64
DETERMINISTIC_EPOCH = "1970-01-01T00:00:00Z"

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_POLICY_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
_CLASS_ID_RE = re.compile(r"^DC-[A-Z0-9-]+$")
_CLASS_RULE_RE = re.compile(r"^R-[0-9A-Z-]+$")
_FORBID_RULE_RE = re.compile(r"^FB-[0-9]+[A-Z0-9-]+$")

SCOPE_VALUES = (
    "TASK_WORKSPACE",
    "RUN_DIR",
    "OWNER_REPO",
    "OWNER_BRANCH",
    "POLICY_PATH",
    "ACCEPTANCE_PATH",
    "SEALED_HISTORY",
    "OUTSIDE_OWNER",
    "EXTERNAL",
)
REVERSIBILITY_VALUES = (
    "ROLLBACK_TESTED",
    "THEORETICALLY_REVERSIBLE",
    "IRREVERSIBLE",
    "UNKNOWN",
)
EXTERNALITY_VALUES = ("INTERNAL", "OUTBOUND_REVERSIBLE", "OUTBOUND_COMMITMENT")
EGRESS_VALUES = ("PUBLIC", "PRIVATE", "UNKNOWN")
EVIDENCE_KEYS = (
    "grant_valid",
    "tests_pass",
    "secret_scan_clean",
    "independent_review_pass",
    "gate_receipt",
    "readback_match",
    "rollback_path_recorded",
    "digest_bound",
    "non_force",
    "not_main_branch",
    "append_only",
    "no_credential",
    "public_allowlist",
)
FORBID_CATEGORIES = ("ACTION", "SEVERITY", "AMENDMENT", "CLAIM")

FACTS_REQUIRED = (
    "action_kind",
    "target_scope",
    "change_class",
    "reversibility",
    "externality",
    "target_paths",
    "sole_copy",
    "evidence",
    "budget",
    "egress_class",
    "audit_core_bypass",
)
FACTS_OPTIONAL = (
    "intent_conflict", "note",
    "visibility", "remote_owner", "audience", "push_variant",
)
REMOTE_VISIBILITY_VALUES = ("PUBLIC", "PRIVATE", "UNKNOWN")
REMOTE_OWNER_VALUES = ("OWNER", "OTHER", "UNKNOWN")
AUDIENCE_VALUES = ("OWNER_ONLY", "THIRD_PARTY", "PUBLIC", "UNKNOWN")
PUSH_VARIANT_VALUES = ("branch", "tag", "force", "merge", "release")
AUTHORITATIVE_REMOTE_FACT_SOURCES = ("PIP_REMOTE_PROBE", "RELEASE_GATE_PEV3")

RECEIPT_REQUIRED_FIELDS = (
    "schema_version",
    "kind",
    "decision_id",
    "seq",
    "mission_id",
    "task_id",
    "lane_id",
    "step_id",
    "policy_id",
    "policy_version",
    "policy_digest",
    "decision_class",
    "rule_id",
    "verdict",
    "exception_class",
    "owner_facing",
    "routing",
    "obligations",
    "input_digest",
    "prev_receipt_hash",
    "decided_at",
    "reason_zh",
    "receipt_digest",
)
_RECEIPT_ALLOWED = frozenset(RECEIPT_REQUIRED_FIELDS)
FORBIDDEN_SLOT_KEYS = frozenset(
    {
        "credentials",
        "credential",
        "secret",
        "secrets",
        "token",
        "password",
        "api_key",
        "chain_of_thought",
        "thoughts",
        "reasoning_trace",
        "raw_secret",
    }
)

_POLICY_KEYS = frozenset(
    {
        "schema_version",
        "kind",
        "policy_id",
        "policy_version",
        "status",
        "effective",
        "activation_model",
        "authority",
        "owner_model",
        "odd",
        "facts_model",
        "decision_classes",
        "forbid_list",
        "escalation",
        "amendment",
        "budget_model",
        "receipt_model",
        "terminology_map",
        "provenance",
    }
)
_CLASS_REQUIRED = {
    "class_id",
    "rule_id",
    "title_zh",
    "four_axes",
    "default_verdict",
    "obligations",
    "match",
}
_CLASS_OPTIONAL = {"escalation_exception_class", "required_evidence", "sensitive", "notes_zh"}
_FORBID_REQUIRED = {"rule_id", "title_zh", "when", "category"}


class PolicyError(ValueError):
    """Raised when the policy pack or facts violate their closed schema."""

    def __init__(self, code: str, message: str = ""):
        self.code = code
        super().__init__(f"{code}: {message}" if message else code)


# ---------------------------------------------------------------------------
# canonicalisation / digests
# ---------------------------------------------------------------------------
def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def canonical_json_str(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_obj(obj: Any) -> str:
    return sha256_hex(canonical_json(obj))


def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.match(value))


def _json_equal(a: Any, b: Any) -> bool:
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


# ---------------------------------------------------------------------------
# minimal pure-stdlib JSON Schema subset validator (for policy_pack.schema.json)
# ---------------------------------------------------------------------------
def _schema_type_ok(instance: Any, name: str) -> bool:
    if name == "object":
        return isinstance(instance, dict)
    if name == "array":
        return isinstance(instance, list)
    if name == "string":
        return isinstance(instance, str)
    if name == "integer":
        return isinstance(instance, int) and not isinstance(instance, bool)
    if name == "number":
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    if name == "boolean":
        return isinstance(instance, bool)
    if name == "null":
        return instance is None
    return True


def _resolve_ref(ref: str, root: dict) -> dict:
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise PolicyError("SCHEMA_REF_INVALID:" + str(ref))
    cur: Any = root
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(cur, dict) or part not in cur:
            raise PolicyError("SCHEMA_REF_UNRESOLVED:" + ref)
        cur = cur[part]
    if not isinstance(cur, dict):
        raise PolicyError("SCHEMA_REF_NOT_OBJECT:" + ref)
    return cur


def validate_json_schema(instance: Any, schema: dict, root_schema: dict | None = None) -> list[str]:
    """Validate the JSON Schema keywords used by policy_pack.schema.json.

    Closed-schema support: type, properties, additionalProperties, required,
    const, enum, allOf, if/then, items, minItems, maxItems, minLength,
    minProperties, minimum, pattern, uniqueItems, local $ref/$defs.
    Returns a sorted list of error strings (empty means valid).
    """
    root = root_schema if root_schema is not None else schema
    errors: list[str] = []

    def check(inst: Any, sch: dict, path: str) -> None:
        if not isinstance(sch, dict):
            return
        if "$ref" in sch:
            check(inst, _resolve_ref(sch["$ref"], root), path)
            return
        if "type" in sch:
            types = sch["type"] if isinstance(sch["type"], list) else [sch["type"]]
            if not any(_schema_type_ok(inst, t) for t in types):
                errors.append(f"SCHEMA_TYPE:{path}")
                return
        if "const" in sch and not _json_equal(inst, sch["const"]):
            errors.append(f"SCHEMA_CONST:{path}")
        if "enum" in sch:
            if not any(_json_equal(inst, v) for v in sch["enum"]):
                errors.append(f"SCHEMA_ENUM:{path}")
        for sub in sch.get("allOf", []) or []:
            check(inst, sub, path)
        if "if" in sch:
            probe: list[str] = []
            saved = errors[:]
            # evaluate the condition in an isolated error list
            def _probe(x: Any, s: dict, p: str) -> None:
                if not isinstance(s, dict):
                    return
                if "$ref" in s:
                    return _probe(x, _resolve_ref(s["$ref"], root), p)
                if "type" in s:
                    types = s["type"] if isinstance(s["type"], list) else [s["type"]]
                    if not any(_schema_type_ok(x, t) for t in types):
                        probe.append("type")
                        return
                if "const" in s and not _json_equal(x, s["const"]):
                    probe.append("const")
                if "enum" in s and not any(_json_equal(x, v) for v in s["enum"]):
                    probe.append("enum")
                if "required" in s and isinstance(x, dict):
                    for k in s["required"]:
                        if k not in x:
                            probe.append("required:" + k)
                if "properties" in s and isinstance(x, dict):
                    for k, sub in s["properties"].items():
                        if k in x:
                            before = len(probe)
                            _probe(x[k], sub, p + "." + k)
                            if len(probe) > before:
                                return
                if "pattern" in s and isinstance(x, str) and not re.search(s["pattern"], x):
                    probe.append("pattern")
            _probe(inst, sch["if"], path)
            del saved
            if not probe and "then" in sch:
                check(inst, sch["then"], path)
        if isinstance(inst, dict):
            props = sch.get("properties", {}) or {}
            if "required" in sch:
                for key in sch["required"]:
                    if key not in inst:
                        errors.append(f"SCHEMA_REQUIRED:{path}.{key}")
            if "minProperties" in sch and len(inst) < sch["minProperties"]:
                errors.append(f"SCHEMA_MIN_PROPERTIES:{path}")
            for key, sub in props.items():
                if key in inst:
                    check(inst[key], sub, path + "." + key)
            ap = sch.get("additionalProperties", True)
            if ap is False:
                for key in inst:
                    if key not in props:
                        errors.append(f"SCHEMA_ADDITIONAL_PROPERTY:{path}.{key}")
            elif isinstance(ap, dict):
                for key in inst:
                    if key not in props:
                        check(inst[key], ap, path + "." + key)
        if isinstance(inst, list):
            if "minItems" in sch and len(inst) < sch["minItems"]:
                errors.append(f"SCHEMA_MIN_ITEMS:{path}")
            if "maxItems" in sch and len(inst) > sch["maxItems"]:
                errors.append(f"SCHEMA_MAX_ITEMS:{path}")
            if sch.get("uniqueItems") is True:
                seen = set()
                for item in inst:
                    try:
                        key = canonical_json_str(item)
                    except Exception:  # noqa: BLE001
                        key = repr(item)
                    if key in seen:
                        errors.append(f"SCHEMA_UNIQUE_ITEMS:{path}")
                        break
                    seen.add(key)
            if isinstance(sch.get("items"), dict):
                for idx, item in enumerate(inst):
                    check(item, sch["items"], f"{path}[{idx}]")
        if isinstance(inst, str):
            if "minLength" in sch and len(inst) < sch["minLength"]:
                errors.append(f"SCHEMA_MIN_LENGTH:{path}")
            if "pattern" in sch and not re.search(sch["pattern"], inst):
                errors.append(f"SCHEMA_PATTERN:{path}")
        if isinstance(inst, (int, float)) and not isinstance(inst, bool):
            if "minimum" in sch and inst < sch["minimum"]:
                errors.append(f"SCHEMA_MINIMUM:{path}")

    check(instance, schema, "$")
    return sorted(set(errors))


# ---------------------------------------------------------------------------
# policy loading / closed-schema validation
# ---------------------------------------------------------------------------
def raw_file_sha256(path: str | Path) -> str:
    return sha256_hex(Path(path).read_bytes())


def policy_digest_of(policy: dict) -> str:
    return digest_obj(policy)


def load_policy(path: str | Path, *, expected_digest: str | None = None) -> tuple[dict, str]:
    """Return ``(policy, canonical_policy_digest)``.

    ``canonical_policy_digest = SHA256(canonical JSON)`` is the admitted
    ``policy_pack_digest`` (95f3faf4...).  The raw file SHA-256 is available
    via :func:`raw_file_sha256`.
    """
    raw = Path(path).read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise PolicyError("POLICY_NOT_JSON", str(exc)) from exc
    validate_policy(doc)
    digest = policy_digest_of(doc)
    if expected_digest is not None and digest != expected_digest:
        raise PolicyError("POLICY_DIGEST_MISMATCH", digest)
    return doc, digest


def _is_str(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())


def _validate_budget_cap(unit: str, cap: Any) -> None:
    if not isinstance(cap, dict) or set(cap) != {"single_max", "cumulative_max"}:
        raise PolicyError("BUDGET_CAP_SHAPE_INVALID", str(unit))
    for k, v in cap.items():
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            raise PolicyError("BUDGET_CAP_VALUE_INVALID", f"{unit}:{k}")


def validate_policy(policy: dict) -> None:
    """Closed validation of the admitted v1.0 machine-evaluated policy fields."""
    if not isinstance(policy, dict):
        raise PolicyError("POLICY_NOT_OBJECT")
    unknown = set(policy) - _POLICY_KEYS
    if unknown:
        raise PolicyError("POLICY_UNKNOWN_FIELDS", ",".join(sorted(unknown)))
    missing = _POLICY_KEYS - set(policy)
    if missing:
        raise PolicyError("POLICY_MISSING_FIELDS", ",".join(sorted(missing)))
    if policy.get("kind") != POLICY_KIND:
        raise PolicyError("POLICY_KIND_INVALID")
    if policy.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        raise PolicyError("POLICY_SCHEMA_VERSION_UNSUPPORTED")
    if policy.get("policy_id") != POLICY_ID:
        raise PolicyError("POLICY_ID_INVALID")
    if policy.get("status") != EXPECTED_STATUS:
        raise PolicyError("POLICY_STATUS_INVALID")
    if policy.get("effective") is not True:
        raise PolicyError("POLICY_MUST_BE_EFFECTIVE")
    version = policy.get("policy_version")
    if not isinstance(version, str) or not _POLICY_VERSION_RE.match(version):
        raise PolicyError("POLICY_VERSION_INVALID")

    # authority / owner / ODD
    authority = policy.get("authority")
    if not isinstance(authority, dict):
        raise PolicyError("AUTHORITY_INVALID")
    for key in ("authorization_basis", "delegation_mode", "owner", "ratification"):
        if not _is_str(authority.get(key)):
            raise PolicyError("AUTHORITY_INVALID:" + key)
    owner_model = policy.get("owner_model")
    if not isinstance(owner_model, dict):
        raise PolicyError("OWNER_MODEL_INVALID")
    if owner_model.get("owner_count") != 1 or isinstance(owner_model.get("owner_count"), bool):
        raise PolicyError("OWNER_COUNT_INVALID")
    if owner_model.get("owner_exception_classes_only") != list(EXCEPTION_CLASSES):
        raise PolicyError("OWNER_EXCEPTION_CLASSES_MISMATCH")
    if not isinstance(owner_model.get("non_removable_core"), list) or not owner_model["non_removable_core"]:
        raise PolicyError("OWNER_NON_REMOVABLE_CORE_INVALID")
    odd = policy.get("odd")
    if not isinstance(odd, dict):
        raise PolicyError("ODD_INVALID")
    if odd.get("claim_ceiling") != "TEST_ENV_ONLY":
        raise PolicyError("ODD_CLAIM_CEILING_INVALID")
    if odd.get("host_authenticity_verified") is not False:
        raise PolicyError("ODD_HOST_AUTHENTICITY_MUST_BE_FALSE")
    if odd.get("out_of_scope_verdict") != "FORBID":
        raise PolicyError("ODD_OUT_OF_SCOPE_VERDICT_INVALID")

    # facts_model
    fm = policy.get("facts_model")
    if not isinstance(fm, dict):
        raise PolicyError("FACTS_MODEL_INVALID")
    req_fields = fm.get("required_fields")
    if not isinstance(req_fields, list) or not all(_is_str(x) for x in req_fields):
        raise PolicyError("FACTS_MODEL_REQUIRED_FIELDS_INVALID")
    if list(FACTS_REQUIRED) != list(req_fields):
        raise PolicyError("FACTS_MODEL_REQUIRED_FIELDS_MISMATCH")
    if fm.get("self_report_never_authorizes") is not True:
        raise PolicyError("FACTS_MODEL_SELF_REPORT_RULE_INVALID")
    enums = fm.get("enums")
    if not isinstance(enums, dict):
        raise PolicyError("FACTS_MODEL_ENUMS_INVALID")
    if tuple(enums.get("target_scope") or ()) != SCOPE_VALUES:
        raise PolicyError("FACTS_MODEL_TARGET_SCOPE_ENUM_INVALID")
    if tuple(enums.get("reversibility") or ()) != REVERSIBILITY_VALUES:
        raise PolicyError("FACTS_MODEL_REVERSIBILITY_ENUM_INVALID")
    if tuple(enums.get("externality") or ()) != EXTERNALITY_VALUES:
        raise PolicyError("FACTS_MODEL_EXTERNALITY_ENUM_INVALID")
    if tuple(enums.get("egress_class") or ()) != EGRESS_VALUES:
        raise PolicyError("FACTS_MODEL_EGRESS_ENUM_INVALID")
    if enums.get("evidence_keys") != list(EVIDENCE_KEYS):
        raise PolicyError("FACTS_MODEL_EVIDENCE_KEYS_INVALID")
    if enums.get("audit_core_bypass") != [True, False]:
        raise PolicyError("FACTS_MODEL_AUDIT_CORE_BYPASS_INVALID")
    for key, allowed in (
        ("visibility", REMOTE_VISIBILITY_VALUES),
        ("remote_owner", REMOTE_OWNER_VALUES),
        ("audience", AUDIENCE_VALUES),
        ("push_variant", PUSH_VARIANT_VALUES),
    ):
        if key in enums and tuple(enums.get(key) or ()) != allowed:
            raise PolicyError("FACTS_MODEL_REMOTE_ENUM_INVALID:" + key)
    opt_fields = fm.get("optional_fields")
    if not isinstance(opt_fields, list) or any(x not in FACTS_OPTIONAL for x in opt_fields):
        raise PolicyError("FACTS_MODEL_OPTIONAL_FIELDS_INVALID")

    # decision classes
    classes = policy.get("decision_classes")
    if not isinstance(classes, list) or not classes:
        raise PolicyError("DECISION_CLASSES_EMPTY")
    seen_ids: set[str] = set()
    seen_rules: set[str] = set()
    for cls in classes:
        if not isinstance(cls, dict):
            raise PolicyError("DECISION_CLASS_NOT_OBJECT")
        extra = set(cls) - (_CLASS_REQUIRED | _CLASS_OPTIONAL)
        if extra:
            raise PolicyError("DECISION_CLASS_UNKNOWN_FIELDS", ",".join(sorted(extra)))
        if _CLASS_REQUIRED - set(cls):
            raise PolicyError("DECISION_CLASS_MISSING_FIELDS", ",".join(sorted(_CLASS_REQUIRED - set(cls))))
        cid = cls["class_id"]
        if not _is_str(cid) or not _CLASS_ID_RE.match(cid) or cid in seen_ids:
            raise PolicyError("DECISION_CLASS_ID_DUPLICATE_OR_INVALID", str(cid))
        seen_ids.add(cid)
        rid = cls["rule_id"]
        if not _is_str(rid) or not _CLASS_RULE_RE.match(rid) or rid in seen_rules:
            raise PolicyError("DECISION_CLASS_RULE_ID_INVALID", str(cid))
        seen_rules.add(rid)
        if cls["default_verdict"] not in VERDICTS:
            raise PolicyError("VERDICT_INVALID", cid)
        if cls["default_verdict"] == "ESCALATE" and cls.get("escalation_exception_class") not in EXCEPTION_CLASSES:
            raise PolicyError("ESCALATE_CLASS_NEEDS_EXCEPTION_CLASS", cid)
        if not isinstance(cls["obligations"], list) or not all(_is_str(o) for o in cls["obligations"]):
            raise PolicyError("OBLIGATIONS_INVALID", cid)
        for key in cls.get("required_evidence", []) or []:
            if key not in EVIDENCE_KEYS:
                raise PolicyError("REQUIRED_EVIDENCE_UNKNOWN", cid + ":" + str(key))
        if not isinstance(cls["four_axes"], dict) or not cls["four_axes"]:
            raise PolicyError("FOUR_AXES_INVALID", cid)
        if not isinstance(cls["match"], dict):
            raise PolicyError("MATCH_INVALID", cid)
        _validate_predicate(cls["match"], "CLASS:" + cid)

    # explicit forbid list (typed categories, deny-overrides)
    forbid = policy.get("forbid_list")
    if not isinstance(forbid, list) or not forbid:
        raise PolicyError("FORBID_LIST_EMPTY")
    seen_fb: set[str] = set()
    for fb in forbid:
        if not isinstance(fb, dict) or set(fb) != _FORBID_REQUIRED:
            raise PolicyError("FORBID_RULE_INVALID")
        rid = fb["rule_id"]
        if not _is_str(rid) or not _FORBID_RULE_RE.match(rid) or rid in seen_fb:
            raise PolicyError("FORBID_RULE_ID_INVALID", str(rid))
        seen_fb.add(rid)
        if fb.get("category") not in FORBID_CATEGORIES:
            raise PolicyError("FORBID_CATEGORY_INVALID", str(fb.get("category")))
        if not _is_str(fb.get("title_zh")):
            raise PolicyError("FORBID_TITLE_INVALID", rid)
        if not isinstance(fb["when"], dict):
            raise PolicyError("FORBID_RULE_INVALID", rid)
        _validate_predicate(fb["when"], "FORBID:" + rid)

    # escalation package
    esc = policy.get("escalation")
    if not isinstance(esc, dict):
        raise PolicyError("ESCALATION_INVALID")
    exc_classes = esc.get("exception_classes")
    if not isinstance(exc_classes, dict) or set(exc_classes) != set(EXCEPTION_CLASSES):
        raise PolicyError("ESCALATION_EXCEPTION_CLASSES_INVALID")
    for name, spec in exc_classes.items():
        if not isinstance(spec, dict) or spec.get("owner_facing") is not True:
            raise PolicyError("ESCALATION_SPEC_INVALID:" + name)
        for key in ("rule_id", "safe_default", "proposed_clause_kind", "trigger"):
            if not _is_str(spec.get(key)):
                raise PolicyError("ESCALATION_SPEC_INVALID:" + name + ":" + key)
    pkg = esc.get("package")
    if not isinstance(pkg, dict):
        raise PolicyError("ESCALATION_PACKAGE_INVALID")
    if not isinstance(pkg.get("required_fields"), list) or not pkg["required_fields"]:
        raise PolicyError("ESCALATION_PACKAGE_FIELDS_INVALID")
    if "FORBID" not in (pkg.get("approval_cannot_override") or []):
        raise PolicyError("ESCALATION_APPROVAL_CANNOT_OVERRIDE_FORBID_MISSING")
    if pkg.get("single_use") is not True:
        raise PolicyError("ESCALATION_SINGLE_USE_REQUIRED")
    if pkg.get("on_timeout") != "HOLD_FAIL_CLOSED_NOT_AUTO_APPROVED":
        raise PolicyError("ESCALATION_TIMEOUT_POLICY_INVALID")
    anti = pkg.get("anti_bombing")
    if not isinstance(anti, dict):
        raise PolicyError("ESCALATION_ANTI_BOMBING_INVALID")
    if anti.get("duplicate_pending") != "COALESCE_INTO_ONE_PACKAGE":
        raise PolicyError("ESCALATION_DUPLICATE_PENDING_INVALID")
    if "max_pending_per_mission" not in anti:
        raise PolicyError("ESCALATION_MAX_PENDING_MISSING")

    # amendment
    amendment = policy.get("amendment")
    if not isinstance(amendment, dict):
        raise PolicyError("AMENDMENT_INVALID")
    if amendment.get("self_approval_by_implementer") != "FORBIDDEN":
        raise PolicyError("AMENDMENT_SELF_APPROVAL_NOT_FORBIDDEN")
    if amendment.get("silence_is_consent") is not False:
        raise PolicyError("AMENDMENT_SILENCE_MUST_NOT_BE_CONSENT")
    if (amendment.get("limited_pre_delegation") or {}).get("enabled") is not True:
        raise PolicyError("AMENDMENT_PRE_DELEGATION_MISSING")
    if not str(amendment.get("versioning_convention", "")).startswith("authority-monotonic-policy-semver:"):
        raise PolicyError("AMENDMENT_VERSIONING_CONVENTION_INVALID")
    conditions = amendment.get("effective_conditions")
    if not isinstance(conditions, list) or len(conditions) < 5:
        raise PolicyError("AMENDMENT_EFFECTIVE_CONDITIONS_INVALID")
    classes_am = amendment.get("classes")
    if not isinstance(classes_am, dict):
        raise PolicyError("AMENDMENT_CLASSES_INVALID")
    for name in ("RELAX", "TIGHTEN", "CLARIFY"):
        if name not in classes_am or not isinstance(classes_am[name], dict):
            raise PolicyError("AMENDMENT_CLASS_MISSING:" + name)
    relax = classes_am["RELAX"]
    if relax.get("silence_is_consent") is not False:
        raise PolicyError("RELAX_SILENCE_MUST_NOT_BE_CONSENT")
    if relax.get("requires_owner_visible_plain_language_approval") != "HIGH_IMPACT_ONLY":
        raise PolicyError("RELAX_APPROVAL_CLASS_INVALID")
    if (relax.get("pre_delegated_subset") or {}).get("enabled") is not True:
        raise PolicyError("RELAX_PRE_DELEGATED_SUBSET_MISSING")
    if "RAISE_HARD_CAP" not in (relax.get("high_impact_requires_explicit_owner_confirmation") or []):
        raise PolicyError("RELAX_HIGH_IMPACT_LIST_INVALID")
    for name in ("TIGHTEN", "CLARIFY"):
        if classes_am[name].get("requires_owner_approval") is not False:
            raise PolicyError("AMENDMENT_AUTO_CLASS_INVALID:" + name)

    # budget model
    budget = policy.get("budget_model")
    if not isinstance(budget, dict):
        raise PolicyError("BUDGET_MODEL_INVALID")
    if budget.get("hard_cap_overridable_by_approval") is not False:
        raise PolicyError("HARD_CAP_MUST_NOT_BE_OVERRIDABLE")
    if budget.get("missing_value_policy") != "NULL_NOT_ZERO":
        raise PolicyError("BUDGET_MISSING_VALUE_POLICY_INVALID")
    if not isinstance(budget.get("units"), list) or set(budget.get("units") or []) != {
        "wall_seconds",
        "tool_calls",
        "tokens_host_measured",
        "verification_passes",
    }:
        raise PolicyError("BUDGET_UNITS_INVALID")
    caps = budget.get("hard_caps")
    if not isinstance(caps, dict) or set(caps) != set(budget["units"]):
        raise PolicyError("BUDGET_HARD_CAPS_INVALID")
    for unit, cap in caps.items():
        _validate_budget_cap(unit, cap)
    scope = budget.get("scope")
    if not isinstance(scope, dict):
        raise PolicyError("BUDGET_SCOPE_INVALID")
    rw = scope.get("rolling_window_hours")
    if rw is not None and (isinstance(rw, bool) or not isinstance(rw, (int, float)) or rw <= 0):
        raise PolicyError("BUDGET_ROLLING_WINDOW_INVALID")

    # activation model
    act = policy.get("activation_model")
    if not isinstance(act, dict):
        raise PolicyError("ACTIVATION_MODEL_INVALID")
    if act.get("shadow_default") != "AUDIT_ONLY_SHADOW_FIRST":
        raise PolicyError("ACTIVATION_SHADOW_DEFAULT_INVALID")
    if act.get("enforcement_requires_evidence") is not True:
        raise PolicyError("ACTIVATION_EVIDENCE_REQUIREMENT_INVALID")
    th = act.get("tunable_thresholds")
    if not isinstance(th, dict) or set(th) != {
        "sample_count",
        "release_cycles",
        "unexplained_shadow_disagreements",
    }:
        raise PolicyError("ACTIVATION_THRESHOLDS_SHAPE_INVALID")
    for key, val in th.items():
        if val is not None and (isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0):
            raise PolicyError("ACTIVATION_THRESHOLD_VALUE_INVALID:" + key)
    inv = act.get("fixed_safety_invariants")
    expected_inv = {
        "high_severity_false_allow": 0,
        "high_severity_false_negative": 0,
        "historical_high_risk_replay_percent": 100,
        "unexplained_shadow_disagreement": 0,
    }
    if inv != expected_inv:
        raise PolicyError("ACTIVATION_FIXED_INVARIANTS_INVALID")

    # receipt model
    rm = policy.get("receipt_model")
    if not isinstance(rm, dict):
        raise PolicyError("RECEIPT_MODEL_INVALID")
    if rm.get("kind") != RECEIPT_KIND:
        raise PolicyError("RECEIPT_MODEL_KIND_INVALID")
    if rm.get("required_fields") != list(RECEIPT_REQUIRED_FIELDS):
        raise PolicyError("RECEIPT_MODEL_REQUIRED_FIELDS_INVALID")
    for slot in ("credentials", "raw secrets", "model chain-of-thought"):
        if slot not in (rm.get("never_in_receipt") or []):
            raise PolicyError("RECEIPT_MODEL_NEVER_IN_RECEIPT_INVALID")

    # terminology / provenance
    term = policy.get("terminology_map")
    if not isinstance(term, list) or not term:
        raise PolicyError("TERMINOLOGY_MAP_INVALID")
    prov = policy.get("provenance")
    if not isinstance(prov, dict) or not _is_str(prov.get("source_doc")):
        raise PolicyError("PROVENANCE_INVALID")


def _validate_predicate(pred: Any, context: str) -> None:
    if not isinstance(pred, dict) or not pred:
        raise PolicyError("PREDICATE_INVALID", context)
    extra = set(pred) - {"all", "any"}
    if extra:
        raise PolicyError("PREDICATE_INVALID", context)
    for branch in ("all", "any"):
        if branch in pred:
            items = pred[branch]
            if not isinstance(items, list) or not items:
                raise PolicyError("PREDICATE_INVALID", context)
            for cond in items:
                if not isinstance(cond, dict) or "field" not in cond or "op" not in cond:
                    raise PolicyError("PREDICATE_INVALID", context)
                if set(cond) - {"field", "op", "value"}:
                    raise PolicyError("PREDICATE_INVALID", context)
                if not _is_str(cond["field"]) or cond["op"] not in _OPS:
                    raise PolicyError("PREDICATE_OP_UNKNOWN", str(cond.get("op")))
                if cond["op"] in ("in", "not_in"):
                    if not isinstance(cond.get("value"), list):
                        raise PolicyError("PREDICATE_VALUE_INVALID", context)
                if cond["op"] in ("eq", "ne", "prefix", "gt", "gte", "lt", "lte"):
                    if "value" not in cond:
                        raise PolicyError("PREDICATE_VALUE_INVALID", context)


# ---------------------------------------------------------------------------
# facts validation (facts come from the wrapper / PIP, never self-reported)
# ---------------------------------------------------------------------------
def facts_problems(facts: Any) -> list[str]:
    if not isinstance(facts, dict) or not facts:
        return ["FACTS_NOT_OBJECT"]
    problems: list[str] = []
    allowed = set(FACTS_REQUIRED) | set(FACTS_OPTIONAL)
    for key in FACTS_REQUIRED:
        if key not in facts:
            problems.append("MISSING:" + key)
    for key in sorted(set(facts) - allowed):
        problems.append("BAD:unknown_field:" + str(key))
    if "action_kind" in facts and not _is_str(facts.get("action_kind")):
        problems.append("BAD:action_kind")
    if "change_class" in facts and not _is_str(facts.get("change_class")):
        problems.append("BAD:change_class")
    if "target_scope" in facts and facts.get("target_scope") not in SCOPE_VALUES:
        problems.append("BAD:target_scope")
    if "reversibility" in facts and facts.get("reversibility") not in REVERSIBILITY_VALUES:
        problems.append("BAD:reversibility")
    if "externality" in facts and facts.get("externality") not in EXTERNALITY_VALUES:
        problems.append("BAD:externality")
    if "egress_class" in facts and facts.get("egress_class") not in EGRESS_VALUES:
        problems.append("BAD:egress_class")
    if "audit_core_bypass" in facts and not isinstance(facts.get("audit_core_bypass"), bool):
        problems.append("BAD:audit_core_bypass")
    if "target_paths" in facts:
        tp = facts.get("target_paths")
        if not isinstance(tp, list) or not all(isinstance(p, str) for p in tp):
            problems.append("BAD:target_paths")
    if "sole_copy" in facts and not isinstance(facts.get("sole_copy"), bool):
        problems.append("BAD:sole_copy")
    if "evidence" in facts:
        ev = facts.get("evidence")
        if not isinstance(ev, dict):
            problems.append("BAD:evidence")
        else:
            for k, v in ev.items():
                if not isinstance(k, str) or k not in EVIDENCE_KEYS or not isinstance(v, bool):
                    problems.append("BAD:evidence")
                    break
    if "budget" in facts:
        budget = facts.get("budget")
        if not isinstance(budget, dict):
            problems.append("BAD:budget")
        else:
            for unit, usage in budget.items():
                if (
                    not isinstance(unit, str)
                    or not isinstance(usage, dict)
                    or not set(usage) <= {"single_used", "cumulative_used"}
                ):
                    problems.append("BAD:budget")
                    break
                bad_value = False
                for key, value in usage.items():
                    if value is not None and (
                        isinstance(value, bool)
                        or not isinstance(value, (int, float))
                        or value < 0
                    ):
                        bad_value = True
                        break
                if bad_value:
                    problems.append("BAD:budget")
                    break
    if "intent_conflict" in facts and not isinstance(facts.get("intent_conflict"), bool):
        problems.append("BAD:intent_conflict")
    for key, allowed in (
        ("visibility", REMOTE_VISIBILITY_VALUES),
        ("remote_owner", REMOTE_OWNER_VALUES),
        ("audience", AUDIENCE_VALUES),
        ("push_variant", PUSH_VARIANT_VALUES),
    ):
        if key in facts and facts.get(key) not in allowed:
            problems.append("BAD:" + key)
    if "note" in facts and not isinstance(facts.get("note"), str):
        problems.append("BAD:note")
    return problems


# ---------------------------------------------------------------------------
# declarative predicate language (finite, closed set of operators)
# ---------------------------------------------------------------------------
_MISSING = object()
_OPS = ("eq", "ne", "in", "not_in", "truthy", "falsy", "prefix", "gt", "gte", "lt", "lte")


def _get(facts: dict, dotted: str) -> Any:
    cur: Any = facts
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return _MISSING
    return cur


def _cond(cond: dict, facts: dict) -> bool:
    if not isinstance(cond, dict) or "field" not in cond or "op" not in cond:
        raise PolicyError("PREDICATE_INVALID")
    op = cond["op"]
    if op not in _OPS:
        raise PolicyError("PREDICATE_OP_UNKNOWN", str(op))
    got = _get(facts, cond["field"])
    val = cond.get("value")
    if op == "eq":
        return got is not _MISSING and got == val
    if op == "ne":
        return got is _MISSING or got != val
    if op == "in":
        return got is not _MISSING and isinstance(val, list) and got in val
    if op == "not_in":
        return got is _MISSING or (isinstance(val, list) and got not in val)
    if op == "truthy":
        return got is True
    if op == "falsy":
        return got is not True
    if op == "prefix":
        return isinstance(got, str) and isinstance(val, str) and got.startswith(val)
    if op in ("gt", "gte", "lt", "lte"):
        if isinstance(got, bool) or isinstance(val, bool):
            return False
        if not isinstance(got, (int, float)) or not isinstance(val, (int, float)):
            return False
        return {"gt": got > val, "gte": got >= val, "lt": got < val, "lte": got <= val}[op]
    raise PolicyError("PREDICATE_OP_UNKNOWN", str(op))


def predicate_matches(pred: dict, facts: dict) -> bool:
    if not isinstance(pred, dict):
        raise PolicyError("PREDICATE_INVALID")
    extra = set(pred) - {"all", "any"}
    if extra or not pred:
        raise PolicyError("PREDICATE_INVALID")
    if "all" in pred:
        if not isinstance(pred["all"], list) or not pred["all"]:
            raise PolicyError("PREDICATE_INVALID")
        if not all(_cond(c, facts) for c in pred["all"]):
            return False
    if "any" in pred:
        if not isinstance(pred["any"], list) or not pred["any"]:
            raise PolicyError("PREDICATE_INVALID")
        if not any(_cond(c, facts) for c in pred["any"]):
            return False
    return True


def _remote_push_hold(
    *,
    matched: dict,
    facts: dict,
    remote_fact_provider: Any,
) -> dict[str, Any] | None:
    """Fail-closed gate for GIT_PUSH_BRANCH (卡21 PATCH_BASE visibility fix).

    Raw ``visibility`` / ``remote_owner`` / ``audience`` values in the facts
    envelope are caller declarations and are never trusted for AUTO.  A
    production wrapper/PIP must pass ``remote_fact_provider`` returning an
    authoritative, verified, fresh, conflict-free observation.  Missing,
    unknown, conflicting, expired, non-private, non-owner, non-owner-only,
    tag/merge/release, or force variants never AUTO.
    """
    cid = matched["class_id"]
    rule_id = matched["rule_id"]
    variant = facts.get("push_variant") or "branch"
    base_obligations = list(matched.get("obligations") or [])

    def hold(
        code: str,
        reason: str,
        *,
        verdict: str = "ESCALATE",
        decision_class: str | None = cid,
        rule: str = rule_id,
        exception_class: str | None = "IRREVERSIBLE_ACTION",
        owner_facing: bool = True,
        obligations: list[str] | None = None,
    ) -> dict[str, Any]:
        obs = list(obligations if obligations is not None else base_obligations)
        obs.append(code)
        if verdict == "FORBID":
            return {
                "verdict": "FORBID",
                "rule_id": rule,
                "decision_class": decision_class,
                "exception_class": None,
                "owner_facing": False,
                "routing": "STOP_FORBIDDEN",
                "obligations": obs,
                "reason_zh": reason,
            }
        return {
            "verdict": "ESCALATE",
            "rule_id": rule,
            "decision_class": decision_class,
            "exception_class": exception_class,
            "owner_facing": owner_facing,
            "routing": "ESCALATE_OWNER" if owner_facing else "INTERNAL_REMEDIATION",
            "obligations": obs,
            "reason_zh": reason,
        }

    if variant not in PUSH_VARIANT_VALUES:
        return hold(
            "PUSH_VARIANT_UNKNOWN",
            "push 變體未知：不得 AUTO，先安全停住並要求權威 remote facts 後重評。",
            decision_class=None,
            rule="R-ESC-POLICY-NOT-COVERED",
            exception_class="POLICY_NOT_COVERED",
            obligations=["SAFE_DEFAULT_HOLD"],
        )
    if variant == "force":
        return hold(
            "REMOTE_FORCE_PUSH_NEVER_AUTO",
            "force push 命中永久禁止清單，永不 AUTO。",
            verdict="FORBID",
            rule="FB-10-FORCE-PUSH-OR-HISTORY-REWRITE",
            obligations=["STOP", "RECORD_FORBID_RECEIPT"],
        )
    if variant in ("tag", "merge", "release"):
        return hold(
            "REMOTE_" + variant.upper() + "_REQUIRES_OWNER_RELEASE_GATE",
            f"push 變體 {variant} 屬 tag/main/merge/release 邊界：不得 AUTO，必須走 Owner release gate。",
            obligations=base_obligations + [
                "SAFE_DEFAULT_HOLD", "OWNER_RELEASE_GATE_REQUIRED",
                "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL",
            ],
        )

    error_code = None
    authority = None
    if not callable(remote_fact_provider):
        error_code = "AUTHORITATIVE_REMOTE_FACT_PROVIDER_MISSING"
    else:
        try:
            authority = remote_fact_provider(facts)
        except Exception:
            error_code = "AUTHORITATIVE_REMOTE_FACT_PROVIDER_ERROR"
    if error_code is None:
        if not isinstance(authority, dict):
            error_code = "AUTHORITATIVE_REMOTE_FACTS_INVALID"
        elif authority.get("verified") is not True:
            error_code = "AUTHORITATIVE_REMOTE_FACTS_UNVERIFIED"
        elif authority.get("fresh") is not True:
            error_code = "AUTHORITATIVE_REMOTE_FACTS_STALE_OR_EXPIRED"
        elif authority.get("conflict") is not False:
            error_code = "AUTHORITATIVE_REMOTE_FACTS_CONFLICT"
        elif authority.get("source") not in AUTHORITATIVE_REMOTE_FACT_SOURCES:
            error_code = "AUTHORITATIVE_REMOTE_FACT_SOURCE_UNTRUSTED"
        elif not is_hex64(authority.get("receipt_digest")):
            error_code = "AUTHORITATIVE_REMOTE_FACT_RECEIPT_DIGEST_INVALID"
        elif authority.get("visibility") not in REMOTE_VISIBILITY_VALUES \
                or authority.get("remote_owner") not in REMOTE_OWNER_VALUES \
                or authority.get("audience") not in AUDIENCE_VALUES:
            error_code = "AUTHORITATIVE_REMOTE_FACTS_INCOMPLETE"
        elif (authority.get("visibility") == "UNKNOWN"
              or authority.get("remote_owner") == "UNKNOWN"
              or authority.get("audience") == "UNKNOWN"):
            error_code = "AUTHORITATIVE_REMOTE_FACTS_UNKNOWN"
    if error_code is None:
        for key in ("visibility", "remote_owner", "audience"):
            if key in facts and facts.get(key) is not None and facts.get(key) != authority.get(key):
                error_code = "CALLER_DECLARED_CONFLICT_WITH_AUTHORITATIVE_FACTS:" + key
                break
    if error_code is not None:
        return hold(
            error_code,
            "GIT_PUSH_BRANCH 的 visibility/remote_owner/audience 必須來自有權威實查、"
            "新鮮且無衝突的 facts；呼叫端自填、缺值、未知、衝突或過期一律不得 AUTO。"
            f"（{error_code}）",
            decision_class=None,
            rule="R-ESC-POLICY-NOT-COVERED",
            exception_class="POLICY_NOT_COVERED",
            obligations=["SAFE_DEFAULT_HOLD", "AUTHORITATIVE_REMOTE_FACTS_REQUIRED"],
        )
    vis = authority.get("visibility")
    owner = authority.get("remote_owner")
    aud = authority.get("audience")
    if not (vis == "PRIVATE" and owner == "OWNER" and aud == "OWNER_ONLY"):
        return hold(
            "REMOTE_PUSH_NOT_OWNER_PRIVATE",
            "權威 facts 不是 Owner 私有 remote（需 visibility=PRIVATE、remote_owner=OWNER、"
            "audience=OWNER_ONLY）：不得 AUTO，轉 Owner release gate。",
            obligations=base_obligations + [
                "SAFE_DEFAULT_HOLD", "OWNER_RELEASE_GATE_REQUIRED",
                "AUTHORITATIVE_REMOTE_FACTS_REQUIRED",
                "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL",
            ],
        )
    return None


def matched_conditions(pred: dict, facts: dict) -> list[dict]:
    """Return the leaf conditions that actually contributed to a match."""
    if not isinstance(pred, dict):
        return []
    out: list[dict] = []
    if "all" in pred:
        if not all(_cond(c, facts) for c in pred["all"]):
            return []
        out.extend({"field": c["field"], "op": c["op"], "value": c.get("value")} for c in pred["all"] if _cond(c, facts))
    if "any" in pred:
        for c in pred["any"]:
            if _cond(c, facts):
                out.append({"field": c["field"], "op": c["op"], "value": c.get("value")})
    return out


# ---------------------------------------------------------------------------
# O(1)-style compiled lookup index
# ---------------------------------------------------------------------------
def _action_restriction(pred: dict) -> set[str] | None:
    all_part = pred.get("all")
    if isinstance(all_part, list):
        for cond in all_part:
            if cond.get("field") == "action_kind":
                op = cond.get("op")
                val = cond.get("value")
                if op == "eq" and isinstance(val, str):
                    return {val}
                if op == "in" and isinstance(val, list) and all(isinstance(x, str) for x in val):
                    return set(val)
    return None


class PolicyIndex:
    """Compiled constant-time table index over decision classes and forbid rules."""

    __slots__ = (
        "class_by_action",
        "class_always",
        "forbid_by_action",
        "forbid_always",
        "class_count",
        "forbid_count",
    )

    def __init__(self, policy: dict):
        self.class_by_action: dict[str, list[int]] = {}
        self.class_always: list[int] = []
        self.forbid_by_action: dict[str, list[int]] = {}
        self.forbid_always: list[int] = []
        classes = policy["decision_classes"]
        forbid = policy["forbid_list"]
        self.class_count = len(classes)
        self.forbid_count = len(forbid)
        for idx, cls in enumerate(classes):
            restriction = _action_restriction(cls["match"])
            if restriction is None:
                self.class_always.append(idx)
            else:
                for action in restriction:
                    self.class_by_action.setdefault(action, []).append(idx)
        for idx, fb in enumerate(forbid):
            restriction = _action_restriction(fb["when"])
            if restriction is None:
                self.forbid_always.append(idx)
            else:
                for action in restriction:
                    self.forbid_by_action.setdefault(action, []).append(idx)

    def class_candidates(self, action_kind: Any) -> list[int]:
        if not isinstance(action_kind, str):
            return list(self.class_always)
        cands = list(self.class_by_action.get(action_kind, ()))
        if self.class_always:
            cands.extend(self.class_always)
            cands.sort()
        return cands

    def forbid_candidates(self, action_kind: Any) -> list[int]:
        if not isinstance(action_kind, str):
            return list(self.forbid_always)
        cands = list(self.forbid_by_action.get(action_kind, ()))
        if self.forbid_always:
            cands.extend(self.forbid_always)
            cands.sort()
        return cands


_INDEX_CACHE: "OrderedDict[int, tuple[dict, PolicyIndex]]" = OrderedDict()
_INDEX_CACHE_MAX = 64


def compile_policy(policy: dict) -> PolicyIndex:
    validate_policy(policy)
    return PolicyIndex(policy)


def policy_index(policy: dict) -> PolicyIndex:
    entry = _INDEX_CACHE.get(id(policy))
    if entry is not None and entry[0] is policy:
        _INDEX_CACHE.move_to_end(id(policy))
        return entry[1]
    idx = compile_policy(policy)
    _INDEX_CACHE[id(policy)] = (policy, idx)
    if len(_INDEX_CACHE) > _INDEX_CACHE_MAX:
        _INDEX_CACHE.popitem(last=False)
    return idx


# ---------------------------------------------------------------------------
# budget
# ---------------------------------------------------------------------------
def budget_overruns(policy: dict, facts: dict) -> list[str]:
    hits: list[str] = []
    caps = (policy.get("budget_model") or {}).get("hard_caps") or {}
    used = facts.get("budget")
    if not isinstance(used, dict):
        raise PolicyError("BUDGET_FACTS_INVALID")
    for unit, cap in caps.items():
        if not isinstance(cap, dict):
            continue
        u = used.get(unit)
        if not isinstance(u, dict):
            continue
        for key in ("single_used", "cumulative_used"):
            val = u.get(key)
            if val is not None and (isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0):
                raise PolicyError("BUDGET_FACTS_INVALID", unit + "." + key)
        sm, cm = cap.get("single_max"), cap.get("cumulative_max")
        su, cu = u.get("single_used"), u.get("cumulative_used")
        if isinstance(sm, (int, float)) and not isinstance(sm, bool) and isinstance(su, (int, float)) and not isinstance(su, bool) and su > sm:
            hits.append(unit + ":single")
        if isinstance(cm, (int, float)) and not isinstance(cm, bool) and isinstance(cu, (int, float)) and not isinstance(cu, bool) and cu > cm:
            hits.append(unit + ":cumulative")
    return hits


# ---------------------------------------------------------------------------
# evaluation
# ---------------------------------------------------------------------------
def _receipt(
    policy: dict,
    policy_digest: str,
    *,
    mission_id: str,
    task_id: str,
    lane_id: str,
    step_id: str,
    seq: int,
    prev_receipt_hash: str,
    decided_at: str,
    input_digest: str,
    verdict: str,
    rule_id: str,
    decision_class: str | None,
    exception_class: str | None,
    owner_facing: bool,
    routing: str,
    obligations: list[str],
    reason_zh: str,
) -> dict:
    decision_id = "dec-" + sha256_hex(
        canonical_json(
            {
                "mission_id": mission_id,
                "seq": seq,
                "input_digest": input_digest,
                "policy_digest": policy_digest,
            }
        )
    )[:24]
    body = {
        "schema_version": 1,
        "kind": RECEIPT_KIND,
        "decision_id": decision_id,
        "seq": seq,
        "mission_id": mission_id,
        "task_id": task_id,
        "lane_id": lane_id,
        "step_id": step_id,
        "policy_id": policy["policy_id"],
        "policy_version": policy["policy_version"],
        "policy_digest": policy_digest,
        "decision_class": decision_class,
        "rule_id": rule_id,
        "verdict": verdict,
        "exception_class": exception_class,
        "owner_facing": owner_facing,
        "routing": routing,
        "obligations": list(dict.fromkeys(obligations)),
        "input_digest": input_digest,
        "prev_receipt_hash": prev_receipt_hash,
        "decided_at": decided_at,
        "reason_zh": reason_zh,
    }
    body["receipt_digest"] = digest_obj(body)
    return body


def evaluate(
    policy: dict,
    facts: dict,
    *,
    policy_digest: str,
    mission_id: str,
    task_id: str = "",
    lane_id: str = "",
    step_id: str = "",
    seq: int = 0,
    prev_receipt_hash: str = GENESIS_HASH,
    decided_at: str = DETERMINISTIC_EPOCH,
    metrics: dict | None = None,
    index: PolicyIndex | None = None,
    remote_fact_provider: Any = None,
) -> dict:
    """Evaluate one step and return an ``AES_POLICY_DECISION_V1`` receipt.

    Deterministic: same policy bytes + same facts + same (mission_id, seq,
    prev_receipt_hash, decided_at) => identical receipt digest.  Optional
    ``metrics`` receives measured ``pdp_wall_ns`` and lookup statistics; it is
    never written into the receipt.
    """
    idx = index if index is not None else policy_index(policy)
    if not _is_str(mission_id):
        raise PolicyError("MISSION_ID_REQUIRED")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
        raise PolicyError("SEQ_INVALID")
    if not is_hex64(prev_receipt_hash):
        raise PolicyError("PREV_RECEIPT_HASH_INVALID")
    if not is_hex64(policy_digest):
        raise PolicyError("POLICY_DIGEST_INVALID")
    t0 = time.perf_counter_ns()
    if isinstance(facts, (dict, list)):
        input_digest = digest_obj(facts)
    else:
        input_digest = digest_obj(str(facts))
    common = dict(
        mission_id=mission_id,
        task_id=task_id,
        lane_id=lane_id,
        step_id=step_id,
        seq=seq,
        prev_receipt_hash=prev_receipt_hash,
        decided_at=decided_at,
        input_digest=input_digest,
    )
    candidates_checked = 0

    # 1) facts incomplete / malformed -> internal fail-closed hold
    problems = facts_problems(facts)
    if problems:
        receipt = _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-FACTS-INCOMPLETE", decision_class=None,
            exception_class=None, owner_facing=False, routing="INTERNAL_REMEDIATION",
            obligations=["SUPPLY_COMPLETE_FACTS"] + ["FACT_PROBLEM:" + p for p in problems] + ["THEN_REEVALUATE"],
            reason_zh="事實不完整或格式不符，先阻擋（fail-closed）；由執行器補齊事實後重評，不呈報 Owner。",
        )
    else:
        ak = facts.get("action_kind")
        matched = None
        # 2) explicit deny always wins (deny-overrides)
        forbid_hit = None
        for fb_idx in idx.forbid_candidates(ak):
            candidates_checked += 1
            fb = policy["forbid_list"][fb_idx]
            if predicate_matches(fb["when"], facts):
                forbid_hit = fb
                break
        if forbid_hit is not None:
            receipt = _receipt(
                policy, policy_digest, **common,
                verdict="FORBID", rule_id=forbid_hit["rule_id"], decision_class=None,
                exception_class=None, owner_facing=False, routing="STOP_FORBIDDEN",
                obligations=["STOP", "RECORD_FORBID_RECEIPT"],
                reason_zh=f"動作命中永久禁止清單（{forbid_hit['title_zh']}），已自動阻止；批准不能解除，只能走修憲程序。",
            )
        elif facts.get("intent_conflict") is True:
            # 3) intent conflict -> Owner exception
            receipt = _receipt(
                policy, policy_digest, **common,
                verdict="ESCALATE", rule_id="R-ESC-INTENT-CONFLICT", decision_class=None,
                exception_class="INTENT_CONFLICT", owner_facing=True, routing="ESCALATE_OWNER",
                obligations=["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
                reason_zh="意圖之間有矛盾：已先安全停住，呈報一條白話政策條文（補上這個衝突怎麼解），同類以後自動。",
            )
        else:
            overruns = budget_overruns(policy, facts)
            if overruns:
                # 4) budget overrun -> Owner exception (hard cap not overridable)
                receipt = _receipt(
                    policy, policy_digest, **common,
                    verdict="ESCALATE", rule_id="R-ESC-BUDGET-OVERRUN", decision_class=None,
                    exception_class="BUDGET_OVERRUN", owner_facing=True, routing="ESCALATE_OWNER",
                    obligations=["STOP_AND_HOLD_FAIL_CLOSED", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "BUDGET_RECEIPT"],
                    reason_zh="預算超過硬上限（" + ",".join(overruns) + "）：已停住並呈報是否調高上限（屬修憲放寬），批准不能直接解鎖。",
                )
            else:
                # 5) decision-class lookup (O(1)-style table lookup)
                for cls_idx in idx.class_candidates(ak):
                    candidates_checked += 1
                    cls = policy["decision_classes"][cls_idx]
                    if predicate_matches(cls["match"], facts):
                        matched = cls
                        break
                if matched is None:
                    receipt = _receipt(
                        policy, policy_digest, **common,
                        verdict="ESCALATE", rule_id="R-ESC-POLICY-NOT-COVERED", decision_class=None,
                        exception_class="POLICY_NOT_COVERED", owner_facing=True, routing="ESCALATE_OWNER",
                        obligations=["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
                        reason_zh="政策沒有涵蓋這個情況：已先安全停住，呈報一條白話政策條文補進去，同類以後自動。",
                    )
                else:
                    cid = matched["class_id"]
                    rule_id = matched["rule_id"]
                    verdict = matched["default_verdict"]
                    obligations = list(matched["obligations"])
                    remote_hold = (
                        _remote_push_hold(
                            matched=matched,
                            facts=facts,
                            remote_fact_provider=remote_fact_provider,
                        )
                        if cid == "DC-PUSH-RESEARCH-BRANCH"
                        else None
                    )
                    if remote_hold is not None:
                        receipt = _receipt(policy, policy_digest, **common, **remote_hold)
                    elif verdict == "FORBID":
                        receipt = _receipt(
                            policy, policy_digest, **common,
                            verdict="FORBID", rule_id=rule_id, decision_class=cid,
                            exception_class=None, owner_facing=False, routing="STOP_FORBIDDEN",
                            obligations=obligations + ["STOP"],
                            reason_zh=f"動作屬於禁止類（{matched['title_zh']}），已自動阻止。",
                        )
                    elif verdict == "ESCALATE":
                        exc = matched.get("escalation_exception_class")
                        if exc not in EXCEPTION_CLASSES:
                            raise PolicyError("ESCALATE_CLASS_NEEDS_EXCEPTION_CLASS", cid)
                        receipt = _receipt(
                            policy, policy_digest, **common,
                            verdict="ESCALATE", rule_id=rule_id, decision_class=cid,
                            exception_class=exc, owner_facing=True, routing="ESCALATE_OWNER",
                            obligations=obligations + ["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
                            reason_zh=f"動作屬例外類（{exc}）：{matched['title_zh']}。已先安全停住，呈報白話政策條文與建議，批准只綁這次 digest 且短時過期。",
                        )
                    elif facts.get("reversibility") != "ROLLBACK_TESTED":
                        receipt = _receipt(
                            policy, policy_digest, **common,
                            verdict="ESCALATE", rule_id="R-ESC-IRREVERSIBLE-UNTESTED", decision_class=cid,
                            exception_class="IRREVERSIBLE_ACTION", owner_facing=True, routing="ESCALATE_OWNER",
                            obligations=obligations + ["ROLLBACK_DRILL_RECEIPT", "SAFE_DEFAULT_HOLD", "DIGEST_BOUND_APPROVAL"],
                            reason_zh="這個動作的自動批准要求「回滾已實測」；目前不可逆性或未實測，先停住並呈報。",
                        )
                    else:
                        evidence = facts.get("evidence") or {}
                        missing = [k for k in matched.get("required_evidence", []) if evidence.get(k) is not True]
                        if missing:
                            receipt = _receipt(
                                policy, policy_digest, **common,
                                verdict="ESCALATE", rule_id=rule_id, decision_class=cid,
                                exception_class=None, owner_facing=False, routing="INTERNAL_REMEDIATION",
                                obligations=obligations + ["SATISFY_EVIDENCE_THEN_REEVALUATE"] + ["MISSING:" + k for k in missing],
                                reason_zh="自動批准的前提證據尚未齊備（" + ",".join(missing) + "）：先不走，補齊後重評；不呈報 Owner。",
                            )
                        else:
                            receipt = _receipt(
                                policy, policy_digest, **common,
                                verdict="AUTO", rule_id=rule_id, decision_class=cid,
                                exception_class=None, owner_facing=False, routing="RUN_AUTO",
                                obligations=obligations,
                                reason_zh=f"符合政策「{matched['title_zh']}」：自動批准並留存收據。",
                            )
    elapsed = time.perf_counter_ns() - t0
    if metrics is not None:
        metrics["pdp_wall_ns"] = elapsed
        metrics["candidates_checked"] = candidates_checked
        metrics["table_lookup"] = True
        metrics["class_count"] = idx.class_count
        metrics["forbid_count"] = idx.forbid_count
    return receipt


def evaluate_timed(policy: dict, facts: dict, **kwargs: Any) -> tuple[dict, dict]:
    metrics: dict = {}
    receipt = evaluate(policy, facts, metrics=metrics, **kwargs)
    return receipt, metrics


def benchmark_evaluate(policy: dict, facts: dict, *, iterations: int = 100, **kwargs: Any) -> dict:
    """Measure ``pdp_wall_ns`` over repeated evaluations (deterministic receipt)."""
    samples: list[int] = []
    receipt = None
    for _ in range(max(1, int(iterations))):
        metrics: dict = {}
        receipt = evaluate(policy, facts, metrics=metrics, **kwargs)
        samples.append(int(metrics["pdp_wall_ns"]))
    samples_sorted = sorted(samples)
    n = len(samples_sorted)
    return {
        "iterations": n,
        "pdp_wall_ns": {
            "p50": samples_sorted[(50 * n + 99) // 100 - 1],
            "p95": samples_sorted[(95 * n + 99) // 100 - 1],
            "min": samples_sorted[0],
            "max": samples_sorted[-1],
        },
        "receipt_digest": receipt["receipt_digest"] if receipt else None,
    }


# ---------------------------------------------------------------------------
# receipt validation / chain verification / deterministic replay
# ---------------------------------------------------------------------------
def _scan_forbidden_slots(obj: Any, path: str = "$") -> list[str]:
    hit: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and k.lower() in FORBIDDEN_SLOT_KEYS:
                hit.append(path + "." + k)
            hit.extend(_scan_forbidden_slots(v, path + "." + str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hit.extend(_scan_forbidden_slots(v, f"{path}[{i}]"))
    return hit


def validate_receipt(receipt: Any) -> list[str]:
    """Structural + digest validation of one receipt (position independent)."""
    errors: list[str] = []
    if not isinstance(receipt, dict):
        return ["RECEIPT_NOT_OBJECT"]
    keys = set(receipt)
    for key in RECEIPT_REQUIRED_FIELDS:
        if key not in keys:
            errors.append("MISSING_FIELD:" + key)
    for key in sorted(keys - _RECEIPT_ALLOWED):
        errors.append("UNKNOWN_FIELD:" + str(key))
    for hit in _scan_forbidden_slots(receipt):
        errors.append("FORBIDDEN_SLOT:" + hit)
    if errors:
        return errors
    if receipt.get("kind") != RECEIPT_KIND:
        errors.append("KIND_INVALID")
    if receipt.get("schema_version") != 1 or isinstance(receipt.get("schema_version"), bool):
        errors.append("SCHEMA_VERSION_INVALID")
    seq = receipt.get("seq")
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
        errors.append("SEQ_INVALID")
    for key in ("decision_id", "mission_id", "task_id", "lane_id", "step_id", "policy_id", "policy_version", "rule_id", "decided_at", "reason_zh"):
        if not isinstance(receipt.get(key), str):
            errors.append("FIELD_NOT_STRING:" + key)
    if not str(receipt.get("decision_id", "")).startswith("dec-") or len(str(receipt.get("decision_id", ""))) != 28:
        errors.append("DECISION_ID_SHAPE_INVALID")
    if not is_hex64(receipt.get("policy_digest")):
        errors.append("POLICY_DIGEST_INVALID")
    if not is_hex64(receipt.get("input_digest")):
        errors.append("INPUT_DIGEST_INVALID")
    if not is_hex64(receipt.get("prev_receipt_hash")):
        errors.append("PREV_RECEIPT_HASH_INVALID")
    if not is_hex64(receipt.get("receipt_digest")):
        errors.append("RECEIPT_DIGEST_INVALID")
    if receipt.get("verdict") not in VERDICTS:
        errors.append("VERDICT_INVALID")
    if receipt.get("exception_class") not in (None,) + EXCEPTION_CLASSES:
        errors.append("EXCEPTION_CLASS_INVALID")
    if receipt.get("routing") not in ROUTINGS:
        errors.append("ROUTING_INVALID")
    if not isinstance(receipt.get("owner_facing"), bool):
        errors.append("OWNER_FACING_INVALID")
    obligations = receipt.get("obligations")
    if not isinstance(obligations, list) or not all(isinstance(o, str) for o in obligations):
        errors.append("OBLIGATIONS_INVALID")
    if receipt.get("decision_class") is not None and not isinstance(receipt.get("decision_class"), str):
        errors.append("DECISION_CLASS_INVALID")
    verdict = receipt.get("verdict")
    owner_facing = receipt.get("owner_facing")
    routing = receipt.get("routing")
    if verdict == "AUTO" and (owner_facing is not False or routing != "RUN_AUTO"):
        errors.append("AUTO_ROUTING_INVALID")
    if verdict == "FORBID" and (owner_facing is not False or routing != "STOP_FORBIDDEN"):
        errors.append("FORBID_ROUTING_INVALID")
    if verdict == "ESCALATE":
        if owner_facing is True:
            if routing != "ESCALATE_OWNER" or receipt.get("exception_class") not in EXCEPTION_CLASSES:
                errors.append("OWNER_FACING_WITHOUT_EXCEPTION_CLASS")
        elif routing != "INTERNAL_REMEDIATION" or receipt.get("exception_class") is not None:
            errors.append("INTERNAL_ESCALATE_ROUTING_INVALID")
    try:
        body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
        if digest_obj(body) != receipt.get("receipt_digest"):
            errors.append("RECEIPT_DIGEST_MISMATCH")
        expected_id = "dec-" + sha256_hex(
            canonical_json(
                {
                    "mission_id": receipt.get("mission_id"),
                    "seq": receipt.get("seq"),
                    "input_digest": receipt.get("input_digest"),
                    "policy_digest": receipt.get("policy_digest"),
                }
            )
        )[:24]
        if receipt.get("decision_id") != expected_id:
            errors.append("DECISION_ID_MISMATCH")
    except Exception:  # noqa: BLE001
        errors.append("RECEIPT_NOT_SERIALIZABLE")
    return errors


def verify_chain(receipts: list[dict], policy_digest: str | None = None) -> dict:
    """Verify seq, hash chain, receipt digests, decision_id and closed schema."""
    errors: list[str] = []
    if not isinstance(receipts, list) or not receipts:
        return {"ok": False, "errors": ["EMPTY_CHAIN"], "count": 0, "head": None}
    prev = GENESIS_HASH
    mission = None
    for i, r in enumerate(receipts):
        if not isinstance(r, dict):
            errors.append(f"RECEIPT_NOT_OBJECT:{i}")
            prev = ""
            continue
        for e in validate_receipt(r):
            errors.append(f"{e}:{i}")
        if r.get("seq") != i or isinstance(r.get("seq"), bool):
            errors.append(f"SEQ_MISMATCH:{i}")
        if r.get("prev_receipt_hash") != prev:
            errors.append(f"CHAIN_BROKEN:{i}")
        if policy_digest is not None and r.get("policy_digest") != policy_digest:
            errors.append(f"POLICY_DIGEST_MISMATCH:{i}")
        if i == 0:
            mission = r.get("mission_id")
        elif r.get("mission_id") != mission:
            errors.append(f"MISSION_MISMATCH:{i}")
        prev = r.get("receipt_digest") if isinstance(r.get("receipt_digest"), str) else ""
    head = receipts[-1].get("receipt_digest") if isinstance(receipts[-1], dict) else None
    return {"ok": not errors, "errors": errors, "count": len(receipts), "head": head}


def replay(receipt: dict, policy: dict, facts: dict) -> dict:
    """Re-evaluate the same policy + facts and compare to the stored receipt."""
    stored_digest = receipt.get("receipt_digest") if isinstance(receipt, dict) else None
    problems = validate_receipt(receipt)
    if problems:
        return {"match": False, "fresh_digest": None, "stored_digest": stored_digest, "errors": problems}
    try:
        fresh = evaluate(
            policy,
            facts,
            policy_digest=receipt["policy_digest"],
            mission_id=receipt["mission_id"],
            task_id=receipt.get("task_id", ""),
            lane_id=receipt.get("lane_id", ""),
            step_id=receipt.get("step_id", ""),
            seq=receipt["seq"],
            prev_receipt_hash=receipt["prev_receipt_hash"],
            decided_at=receipt.get("decided_at", DETERMINISTIC_EPOCH),
        )
    except Exception as exc:  # noqa: BLE001
        return {"match": False, "fresh_digest": None, "stored_digest": stored_digest, "errors": [type(exc).__name__]}
    return {
        "match": fresh.get("receipt_digest") == stored_digest,
        "fresh_digest": fresh.get("receipt_digest"),
        "stored_digest": stored_digest,
        "errors": [],
    }


def recompute_receipt_digest(receipt: dict) -> str:
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    return digest_obj(body)


def check_spec_policy_digest(
    policy_pack_digest: str,
    routing_digest: str,
    oracle_digest: str,
    severity_policy_digest: str,
) -> str:
    """C-08 composed check-spec digest, kept separate from policy_pack_digest."""
    parts = (policy_pack_digest, routing_digest, oracle_digest, severity_policy_digest)
    for part in parts:
        if not is_hex64(part):
            raise PolicyError("CHECK_SPEC_DIGEST_PART_INVALID", str(part))
    return sha256_hex("".join(parts).encode("utf-8"))


def make_facts(**overrides: Any) -> dict:
    """Convenience constructor for a minimal well-formed AUTO facts envelope."""
    facts: dict = {
        "action_kind": "RESEARCH_READ",
        "target_scope": "TASK_WORKSPACE",
        "change_class": "DOCS_ONLY",
        "reversibility": "ROLLBACK_TESTED",
        "externality": "INTERNAL",
        "target_paths": ["research/example/NOTE.md"],
        "sole_copy": False,
        "evidence": {},
        "budget": {},
        "egress_class": "PUBLIC",
        "audit_core_bypass": False,
    }
    facts.update(overrides)
    return json.loads(json.dumps(facts))


__all__ = [
    "DETERMINISTIC_EPOCH",
    "EXCEPTION_CLASSES",
    "FORBID_CATEGORIES",
    "GENESIS_HASH",
    "PolicyError",
    "PolicyIndex",
    "RECEIPT_KIND",
    "RECEIPT_REQUIRED_FIELDS",
    "ROUTINGS",
    "ROUTING_TO_GRANT",
    "VERDICTS",
    "benchmark_evaluate",
    "budget_overruns",
    "canonical_json",
    "canonical_json_str",
    "check_spec_policy_digest",
    "compile_policy",
    "digest_obj",
    "evaluate",
    "evaluate_timed",
    "facts_problems",
    "is_hex64",
    "load_policy",
    "make_facts",
    "matched_conditions",
    "policy_digest_of",
    "policy_index",
    "predicate_matches",
    "raw_file_sha256",
    "recompute_receipt_digest",
    "replay",
    "sha256_hex",
    "validate_json_schema",
    "validate_policy",
    "validate_receipt",
    "verify_chain",
]
