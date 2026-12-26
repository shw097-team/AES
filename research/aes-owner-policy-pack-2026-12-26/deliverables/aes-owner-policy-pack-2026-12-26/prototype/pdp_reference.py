"""AES Owner Policy Pack v0.2 — reference PDP (RESEARCH PROTOTYPE, NOT RUNTIME).

Pure-stdlib deterministic table evaluator used only as design evidence for the
research deliverable `policy_pack.v0.2.draft.json`.

It is NOT imported by AES, NOT an admitted runtime component, NOT an AMBP
revision, and creates no second engine/registry/scheduler. Its only purpose is
to make the proposed policy contracts falsifiable (closed schema, fail-closed
facts, deny-overrides, tri-state verdict, obligations, budget caps, hash-chain
receipts and deterministic replay).

External vocabulary it borrows (see terminology_map in the policy pack):
XACML / NIST SP 800-162 PDP-PEP-PAP-PIP, deny-overrides, obligations,
default-deny, OPA-style decision-log fields.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

VERDICTS = ("AUTO", "ESCALATE", "FORBID")
EXCEPTION_CLASSES = (
    "INTENT_CONFLICT",
    "IRREVERSIBLE_ACTION",
    "BUDGET_OVERRUN",
    "POLICY_NOT_COVERED",
)
ROUTINGS = ("RUN_AUTO", "STOP_FORBIDDEN", "ESCALATE_OWNER", "INTERNAL_REMEDIATION")
GENESIS_HASH = "0" * 64
DETERMINISTIC_EPOCH = "1970-01-01T00:00:00Z"
EXPECTED_STATUS = "AI_ADOPTED_DEFAULT_DRAFT_NOT_ADMITTED"
_POLICY_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+-draft$")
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
)

_POLICY_KEYS = {
    "schema_version",
    "kind",
    "policy_id",
    "policy_version",
    "status",
    "effective",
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
_FORBID_REQUIRED = {"rule_id", "title_zh", "when"}


class PolicyError(ValueError):
    """Raised when the policy pack violates its own closed schema."""


# ---------------------------------------------------------------------------
# canonicalisation / digests
# ---------------------------------------------------------------------------
def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_obj(obj: Any) -> str:
    return sha256_hex(canonical_json(obj))


# ---------------------------------------------------------------------------
# policy loading / closed-schema validation
# ---------------------------------------------------------------------------
def load_policy(path: str | Path) -> tuple[dict, str]:
    """Return (policy, policy_digest). policy_digest = SHA-256 of raw file bytes."""
    raw = Path(path).read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise PolicyError(f"POLICY_NOT_JSON:{exc}") from exc
    validate_policy(doc)
    return doc, sha256_hex(raw)


def _is_str(x: Any) -> bool:
    return isinstance(x, str) and bool(x.strip())


def validate_policy(policy: dict) -> None:
    """Runtime-side closed validation of machine-evaluated policy fields.

    Rejects unknown top-level / decision-class / forbid-rule fields and enforces
    the draft-status and amendment invariants. The full recursive closed schema
    (additionalProperties:false at every object level) is enforced by
    `policy_pack.schema.json` (JSON Schema Draft 2020-12) and by the test suite.
    """
    if not isinstance(policy, dict):
        raise PolicyError("POLICY_NOT_OBJECT")
    unknown = set(policy) - _POLICY_KEYS
    if unknown:
        raise PolicyError("POLICY_UNKNOWN_FIELDS:" + ",".join(sorted(unknown)))
    missing = _POLICY_KEYS - set(policy)
    if missing:
        raise PolicyError("POLICY_MISSING_FIELDS:" + ",".join(sorted(missing)))
    if policy.get("kind") != "AES_OWNER_POLICY_PACK":
        raise PolicyError("POLICY_KIND_INVALID")
    if policy.get("schema_version") != "1.0":
        raise PolicyError("POLICY_SCHEMA_VERSION_UNSUPPORTED")
    if policy.get("status") != EXPECTED_STATUS:
        raise PolicyError("POLICY_STATUS_INVALID")
    if not isinstance(policy.get("policy_version"), str) or not _POLICY_VERSION_RE.match(policy["policy_version"]):
        raise PolicyError("POLICY_VERSION_INVALID")
    if policy.get("effective") is not False:
        raise PolicyError("DRAFT_MUST_NOT_BE_EFFECTIVE")
    classes = policy.get("decision_classes")
    if not isinstance(classes, list) or not classes:
        raise PolicyError("DECISION_CLASSES_EMPTY")
    seen_ids: set[str] = set()
    for cls in classes:
        if not isinstance(cls, dict):
            raise PolicyError("DECISION_CLASS_NOT_OBJECT")
        extra = set(cls) - (_CLASS_REQUIRED | _CLASS_OPTIONAL)
        if extra:
            raise PolicyError("DECISION_CLASS_UNKNOWN_FIELDS:" + ",".join(sorted(extra)))
        if _CLASS_REQUIRED - set(cls):
            raise PolicyError("DECISION_CLASS_MISSING_FIELDS:" + ",".join(sorted(_CLASS_REQUIRED - set(cls))))
        cid = cls["class_id"]
        if not _is_str(cid) or not _CLASS_ID_RE.match(cid) or cid in seen_ids:
            raise PolicyError("DECISION_CLASS_ID_DUPLICATE_OR_INVALID")
        seen_ids.add(cid)
        if not _is_str(cls["rule_id"]) or not _CLASS_RULE_RE.match(cls["rule_id"]):
            raise PolicyError("DECISION_CLASS_RULE_ID_INVALID:" + cid)
        if cls["default_verdict"] not in VERDICTS:
            raise PolicyError("VERDICT_INVALID:" + cid)
        if cls["default_verdict"] == "ESCALATE" and cls.get("escalation_exception_class") not in EXCEPTION_CLASSES:
            raise PolicyError("ESCALATE_CLASS_NEEDS_EXCEPTION_CLASS:" + cid)
        if not isinstance(cls["obligations"], list) or not all(_is_str(o) for o in cls["obligations"]):
            raise PolicyError("OBLIGATIONS_INVALID:" + cid)
        for key in cls.get("required_evidence", []):
            if key not in EVIDENCE_KEYS:
                raise PolicyError("REQUIRED_EVIDENCE_UNKNOWN:" + cid + ":" + str(key))
        if not isinstance(cls["match"], dict):
            raise PolicyError("MATCH_INVALID:" + cid)
    forbid = policy.get("forbid_list")
    if not isinstance(forbid, list) or not forbid:
        raise PolicyError("FORBID_LIST_EMPTY")
    for fb in forbid:
        if not isinstance(fb, dict) or set(fb) != _FORBID_REQUIRED:
            raise PolicyError("FORBID_RULE_INVALID")
        if not _is_str(fb["rule_id"]) or not isinstance(fb["when"], dict):
            raise PolicyError("FORBID_RULE_INVALID")
        if not _FORBID_RULE_RE.match(fb["rule_id"]):
            raise PolicyError("FORBID_RULE_ID_INVALID")
    caps = ((policy.get("budget_model") or {}).get("hard_caps") or {})
    for unit, cap in caps.items():
        if not isinstance(cap, dict) or set(cap) != {"single_max", "cumulative_max"}:
            raise PolicyError("BUDGET_CAP_SHAPE_INVALID:" + str(unit))
        for k, v in cap.items():
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
                raise PolicyError("BUDGET_CAP_VALUE_INVALID:" + str(unit) + ":" + k)
    if policy["amendment"].get("self_approval_by_implementer") != "FORBIDDEN":
        raise PolicyError("AMENDMENT_SELF_APPROVAL_NOT_FORBIDDEN")
    amendment = policy["amendment"]
    if amendment.get("silence_is_consent") is not False:
        raise PolicyError("AMENDMENT_SILENCE_MUST_NOT_BE_CONSENT")
    if amendment.get("limited_pre_delegation", {}).get("enabled") is not True:
        raise PolicyError("AMENDMENT_PRE_DELEGATION_MISSING")
    if not str(amendment.get("versioning_convention", "")).startswith("authority-monotonic-policy-semver:"):
        raise PolicyError("AMENDMENT_VERSIONING_CONVENTION_INVALID")
    classes = amendment.get("classes") or {}
    relax = classes.get("RELAX") or {}
    if relax.get("silence_is_consent") is not False:
        raise PolicyError("RELAX_SILENCE_MUST_NOT_BE_CONSENT")
    if relax.get("requires_owner_visible_plain_language_approval") != "HIGH_IMPACT_ONLY":
        raise PolicyError("RELAX_APPROVAL_CLASS_INVALID")
    if (relax.get("pre_delegated_subset") or {}).get("enabled") is not True:
        raise PolicyError("RELAX_PRE_DELEGATED_SUBSET_MISSING")
    if "RAISE_HARD_CAP" not in (relax.get("high_impact_requires_explicit_owner_confirmation") or []):
        raise PolicyError("RELAX_HIGH_IMPACT_LIST_INVALID")
    for name in ("TIGHTEN", "CLARIFY"):
        if name not in classes:
            raise PolicyError("AMENDMENT_CLASS_MISSING:" + name)
    if policy["budget_model"].get("hard_cap_overridable_by_approval") is not False:
        raise PolicyError("HARD_CAP_MUST_NOT_BE_OVERRIDABLE")
    if policy["owner_model"].get("owner_exception_classes_only") != list(EXCEPTION_CLASSES):
        raise PolicyError("OWNER_EXCEPTION_CLASSES_MISMATCH")


# ---------------------------------------------------------------------------
# facts validation (facts come from the wrapper / PIP, never self-reported)
# ---------------------------------------------------------------------------
def facts_problems(facts: Any) -> list[str]:
    if not isinstance(facts, dict) or not facts:
        return ["FACTS_NOT_OBJECT"]
    problems: list[str] = []
    for key in FACTS_REQUIRED:
        if key not in facts:
            problems.append("MISSING:" + key)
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
    if "target_paths" in facts:
        tp = facts.get("target_paths")
        if not isinstance(tp, list) or not all(isinstance(p, str) for p in tp):
            problems.append("BAD:target_paths")
    if "sole_copy" in facts and not isinstance(facts.get("sole_copy"), bool):
        problems.append("BAD:sole_copy")
    if "evidence" in facts:
        ev = facts.get("evidence")
        if not isinstance(ev, dict) or not all(isinstance(k, str) and isinstance(v, bool) for k, v in ev.items()):
            problems.append("BAD:evidence")
    if "budget" in facts:
        budget = facts.get("budget")
        if not isinstance(budget, dict):
            problems.append("BAD:budget")
        else:
            for unit, usage in budget.items():
                if not isinstance(unit, str) or not isinstance(usage, dict) or not set(usage) <= {"single_used", "cumulative_used"}:
                    problems.append("BAD:budget:" + str(unit))
                    continue
                for key, value in usage.items():
                    if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0):
                        problems.append("BAD:budget:" + unit + "." + key)
    if "intent_conflict" in facts and not isinstance(facts.get("intent_conflict"), bool):
        problems.append("BAD:intent_conflict")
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
        raise PolicyError("PREDICATE_OP_UNKNOWN:" + str(op))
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
    raise PolicyError("PREDICATE_OP_UNKNOWN:" + str(op))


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
                raise PolicyError("BUDGET_FACTS_INVALID:" + unit + "." + key)
        sm, cm = cap.get("single_max"), cap.get("cumulative_max")
        su, cu = u.get("single_used"), u.get("cumulative_used")
        if isinstance(sm, (int, float)) and isinstance(su, (int, float)) and not isinstance(su, bool) and su > sm:
            hits.append(unit + ":single")
        if isinstance(cm, (int, float)) and isinstance(cu, (int, float)) and not isinstance(cu, bool) and cu > cm:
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
        "kind": "AES_POLICY_DECISION_V1",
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
) -> dict:
    """Evaluate one step and return an AES_POLICY_DECISION_V1 receipt.

    Deterministic: same policy bytes + same facts + same (mission_id, seq,
    prev_receipt_hash, decided_at) => identical receipt digest.
    """
    validate_policy(policy)
    if not _is_str(mission_id):
        raise PolicyError("MISSION_ID_REQUIRED")
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
        raise PolicyError("SEQ_INVALID")
    if not isinstance(prev_receipt_hash, str) or len(prev_receipt_hash) != 64:
        raise PolicyError("PREV_RECEIPT_HASH_INVALID")
    input_digest = digest_obj(facts) if isinstance(facts, (dict, list)) else digest_obj(str(facts))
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

    # 1) facts incomplete / malformed -> internal fail-closed hold (not an Owner question)
    problems = facts_problems(facts)
    if problems:
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-FACTS-INCOMPLETE", decision_class=None,
            exception_class=None, owner_facing=False, routing="INTERNAL_REMEDIATION",
            obligations=["SUPPLY_COMPLETE_FACTS"] + ["FACT_PROBLEM:" + p for p in problems] + ["THEN_REEVALUATE"],
            reason_zh="事實不完整或格式不符，先阻擋（fail-closed）；由執行器補齊事實後重評，不呈報 Owner。",
        )

    # 2) explicit deny always wins (deny-overrides)
    for fb in policy["forbid_list"]:
        if predicate_matches(fb["when"], facts):
            return _receipt(
                policy, policy_digest, **common,
                verdict="FORBID", rule_id=fb["rule_id"], decision_class=None,
                exception_class=None, owner_facing=False, routing="STOP_FORBIDDEN",
                obligations=["STOP", "RECORD_FORBID_RECEIPT"],
                reason_zh=f"動作命中永久禁止清單（{fb['title_zh']}），已自動阻止；批准不能解除，只能走修憲程序。",
            )

    # 3) intent conflict -> Owner exception (propose a clause)
    if facts.get("intent_conflict") is True:
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-INTENT-CONFLICT", decision_class=None,
            exception_class="INTENT_CONFLICT", owner_facing=True, routing="ESCALATE_OWNER",
            obligations=["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
            reason_zh="意圖之間有矛盾：已先安全停住，呈報一條白話政策條文（補上這個衝突怎麼解），同類以後自動。",
        )

    # 4) budget overrun -> Owner exception (hard cap cannot be overridden by approval)
    overruns = budget_overruns(policy, facts)
    if overruns:
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-BUDGET-OVERRUN", decision_class=None,
            exception_class="BUDGET_OVERRUN", owner_facing=True, routing="ESCALATE_OWNER",
            obligations=["STOP_AND_HOLD_FAIL_CLOSED", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "BUDGET_RECEIPT"],
            reason_zh="預算超過硬上限（" + ",".join(overruns) + "）：已停住並呈報是否調高上限（屬修憲放寬），批准不能直接解鎖。",
        )

    # 5) decision-class lookup (first matching class in table order)
    matched = None
    for cls in policy["decision_classes"]:
        if predicate_matches(cls["match"], facts):
            matched = cls
            break
    if matched is None:
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-POLICY-NOT-COVERED", decision_class=None,
            exception_class="POLICY_NOT_COVERED", owner_facing=True, routing="ESCALATE_OWNER",
            obligations=["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
            reason_zh="政策沒有涵蓋這個情況：已先安全停住，呈報一條白話政策條文補進去，同類以後自動。",
        )

    cid = matched["class_id"]
    rule_id = matched["rule_id"]
    verdict = matched["default_verdict"]
    obligations = list(matched["obligations"])

    if verdict == "FORBID":
        return _receipt(
            policy, policy_digest, **common,
            verdict="FORBID", rule_id=rule_id, decision_class=cid,
            exception_class=None, owner_facing=False, routing="STOP_FORBIDDEN",
            obligations=obligations + ["STOP"],
            reason_zh=f"動作屬於禁止類（{matched['title_zh']}），已自動阻止。",
        )
    if verdict == "ESCALATE":
        exc = matched.get("escalation_exception_class")
        if exc not in EXCEPTION_CLASSES:
            raise PolicyError("ESCALATE_CLASS_NEEDS_EXCEPTION_CLASS:" + cid)
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id=rule_id, decision_class=cid,
            exception_class=exc, owner_facing=True, routing="ESCALATE_OWNER",
            obligations=obligations + ["SAFE_DEFAULT_HOLD", "PROPOSED_POLICY_CLAUSE_PLAIN_LANGUAGE", "DIGEST_BOUND_APPROVAL"],
            reason_zh=f"動作屬例外類（{exc}）：{matched['title_zh']}。已先安全停住，呈報白話政策條文與建議，批准只綁這次 digest 且短時過期。",
        )

    # verdict == AUTO: reversibility must be proven, evidence threshold must be met
    if facts.get("reversibility") != "ROLLBACK_TESTED":
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id="R-ESC-IRREVERSIBLE-UNTESTED", decision_class=cid,
            exception_class="IRREVERSIBLE_ACTION", owner_facing=True, routing="ESCALATE_OWNER",
            obligations=obligations + ["ROLLBACK_DRILL_RECEIPT", "SAFE_DEFAULT_HOLD", "DIGEST_BOUND_APPROVAL"],
            reason_zh="這個動作的自動批准要求「回滾已實測」；目前不可逆性或未實測，先停住並呈報。",
        )
    evidence = facts.get("evidence") or {}
    missing = [k for k in matched.get("required_evidence", []) if evidence.get(k) is not True]
    if missing:
        return _receipt(
            policy, policy_digest, **common,
            verdict="ESCALATE", rule_id=rule_id, decision_class=cid,
            exception_class=None, owner_facing=False, routing="INTERNAL_REMEDIATION",
            obligations=obligations + ["SATISFY_EVIDENCE_THEN_REEVALUATE"] + ["MISSING:" + k for k in missing],
            reason_zh="自動批准的前提證據尚未齊備（" + ",".join(missing) + "）：先不走，補齊後重評；不呈報 Owner。",
        )
    return _receipt(
        policy, policy_digest, **common,
        verdict="AUTO", rule_id=rule_id, decision_class=cid,
        exception_class=None, owner_facing=False, routing="RUN_AUTO",
        obligations=obligations,
        reason_zh=f"符合政策「{matched['title_zh']}」：自動批准並留存收據。",
    )


# ---------------------------------------------------------------------------
# receipt-chain verification & deterministic replay
# ---------------------------------------------------------------------------
def verify_chain(receipts: list[dict], policy_digest: str | None = None) -> dict:
    """Verify seq, hash chain, receipt digests and decision_id derivation."""
    errors: list[str] = []
    if not isinstance(receipts, list) or not receipts:
        return {"ok": False, "errors": ["EMPTY_CHAIN"], "count": 0, "head": None}
    prev = GENESIS_HASH
    mission = None
    for i, r in enumerate(receipts):
        if not isinstance(r, dict):
            errors.append(f"RECEIPT_NOT_OBJECT:{i}")
            continue
        if r.get("kind") != "AES_POLICY_DECISION_V1":
            errors.append(f"KIND_INVALID:{i}")
        if r.get("seq") != i:
            errors.append(f"SEQ_MISMATCH:{i}")
        if r.get("prev_receipt_hash") != prev:
            errors.append(f"CHAIN_BROKEN:{i}")
        if policy_digest is not None and r.get("policy_digest") != policy_digest:
            errors.append(f"POLICY_DIGEST_MISMATCH:{i}")
        if i == 0:
            mission = r.get("mission_id")
        elif r.get("mission_id") != mission:
            errors.append(f"MISSION_MISMATCH:{i}")
        body = {k: v for k, v in r.items() if k != "receipt_digest"}
        if digest_obj(body) != r.get("receipt_digest"):
            errors.append(f"RECEIPT_DIGEST_MISMATCH:{i}")
        expected_id = "dec-" + sha256_hex(
            canonical_json(
                {
                    "mission_id": r.get("mission_id"),
                    "seq": r.get("seq"),
                    "input_digest": r.get("input_digest"),
                    "policy_digest": r.get("policy_digest"),
                }
            )
        )[:24]
        if r.get("decision_id") != expected_id:
            errors.append(f"DECISION_ID_MISMATCH:{i}")
        if r.get("verdict") not in VERDICTS:
            errors.append(f"VERDICT_INVALID:{i}")
        if r.get("exception_class") not in (None,) + EXCEPTION_CLASSES:
            errors.append(f"EXCEPTION_CLASS_INVALID:{i}")
        if r.get("routing") not in ROUTINGS:
            errors.append(f"ROUTING_INVALID:{i}")
        if r.get("verdict") == "AUTO" and (r.get("owner_facing") is not False or r.get("routing") != "RUN_AUTO"):
            errors.append(f"AUTO_ROUTING_INVALID:{i}")
        if r.get("verdict") == "FORBID" and r.get("routing") != "STOP_FORBIDDEN":
            errors.append(f"FORBID_ROUTING_INVALID:{i}")
        if r.get("verdict") == "ESCALATE" and r.get("owner_facing") is True and r.get("exception_class") not in EXCEPTION_CLASSES:
            errors.append(f"OWNER_FACING_WITHOUT_EXCEPTION_CLASS:{i}")
        prev = r.get("receipt_digest", "")
    head = receipts[-1].get("receipt_digest") if isinstance(receipts[-1], dict) else None
    return {"ok": not errors, "errors": errors, "count": len(receipts), "head": head}


def replay(receipt: dict, policy: dict, facts: dict) -> dict:
    """Re-evaluate the same policy + facts and compare to the stored receipt."""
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
    return {"match": fresh.get("receipt_digest") == receipt.get("receipt_digest"), "fresh_digest": fresh.get("receipt_digest"), "stored_digest": receipt.get("receipt_digest")}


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
    }
    facts.update(overrides)
    return copy.deepcopy(facts)
