"""WP-PEV3-06: four transition points guard (V3-08) and AIKD grading."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING

SCHEMA_VERSION = 1
TRANSITION_IDS = (
    "OPA_ENFORCE", "CEDAR_RUNTIME", "AIKD_DECISION", "HERMES_POLICY_WRITE",
)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def default_transition_manifest() -> dict[str, Any]:
    common = {
        "risk_if_enabled": "S",
        "enabled": False,
        "lineage": ["PRIVATE-ENOUGH-STANDARD-v3 V3-08", "P1-P2-CLASSIFICATION.tsv T-01..T-04"],
        "independent_review_refs": [],
        "owner_authority_ref": None,
        "negative_fixture_ids": [],
    }
    items = [
        {
            **common, "transition_id": "OPA_ENFORCE", "name": "OPA enforce",
            "current_status": "SHADOW_ONLY", "enabled": False,
            "facts_only_grade": "M",
            "allowed_now": ["ci_shadow", "decision_log_analysis"],
            "prohibited_now": ["runtime_enforce", "receipt_authority",
                               "replace_pinned_evaluator"],
            "activation_requires": ["new_cr", "version_and_digest_pin",
                                    "shadow_parity_vs_aes_policy_engine",
                                    "deny_bypass_negative", "rollback",
                                    "two_independent_reviews"],
            "policy_binding_id": "FOUR-TRANSITION-OPA",
        },
        {
            **common, "transition_id": "CEDAR_RUNTIME", "name": "Cedar runtime",
            "current_status": "NOT_INSTALLED_SHADOW_ANALYSIS_ONLY", "enabled": False,
            "facts_only_grade": "M",
            "allowed_now": ["offline_analysis", "shadow_proposal"],
            "prohibited_now": ["runtime_pdp_pep", "authorization_authority"],
            "activation_requires": ["new_cr", "equivalence_corpus",
                                    "unknown_error_fail_closed", "pin", "rollback",
                                    "two_independent_reviews"],
            "policy_binding_id": "FOUR-TRANSITION-CEDAR",
        },
        {
            **common, "transition_id": "AIKD_DECISION", "name": "AIKD decision authority",
            "current_status": "FACTS_ONLY_LOCAL_UNVERIFIED", "enabled": False,
            "facts_only_grade": "M", "decision_authority_grade": "S",
            "local_unverified_never_pass": True,
            "allowed_now": ["facts_only_structural_contract", "denominator_slots_report",
                            "non_gating_diagnostics"],
            "prohibited_now": ["decision_authority", "acceptance_qualification",
                               "local_unverified_as_pass", "self_signed_nrtv"],
            "activation_requires": ["external_evidence", "independent_verification",
                                    "input_digest", "three_denominators",
                                    "independent_semantic_check"],
            "policy_binding_id": "FOUR-TRANSITION-AIKD",
        },
        {
            **common, "transition_id": "HERMES_POLICY_WRITE",
            "name": "Hermes / external host policy write",
            "current_status": "PROPOSAL_ONLY", "enabled": False,
            "facts_only_grade": "M", "policy_write_grade": "S",
            "allowed_now": ["draft_proposal", "read_only_diff_review"],
            "prohibited_now": ["active_policy_write", "self_widening", "auto_promote",
                               "classification_gate_ledger_schema_write"],
            "activation_requires": ["existing_protected_amendment_path", "policy_gate",
                                    "two_independent_countersigns_or_owner_amendment",
                                    "principal_receipt", "negative_auto_promote"],
            "policy_binding_id": "FOUR-TRANSITION-HERMES",
        },
    ]
    doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_FOUR_TRANSITION_POINTS",
        "authority": "PRIVATE-ENOUGH-STANDARD-v3 V3-08",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "transition_points": items,
        "external_wheels_policy": "shape_only_no_new_runtime_no_quality_from_stars",
    }
    doc["manifest_digest"] = canonical_digest(doc)
    return doc


def verify_transition_manifest(doc: Any) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict) or doc.get("kind") != "AES_FOUR_TRANSITION_POINTS":
        return {"ok": False, "errors": ["TRANSITION_MANIFEST_KIND_INVALID"]}
    body = {k: v for k, v in doc.items() if k != "manifest_digest"}
    if doc.get("manifest_digest") != canonical_digest(body):
        errors.append("TRANSITION_MANIFEST_DIGEST_MISMATCH")
    pts = doc.get("transition_points")
    if not isinstance(pts, list):
        return {"ok": False, "errors": ["TRANSITION_POINTS_NOT_LIST"]}
    ids = [p.get("transition_id") for p in pts if isinstance(p, dict)]
    if sorted(ids) != sorted(TRANSITION_IDS):
        errors.append("TRANSITION_IDS_MISMATCH")
    for p in pts:
        if not isinstance(p, dict):
            errors.append("TRANSITION_ROW_INVALID")
            continue
        tid = p.get("transition_id")
        if p.get("risk_if_enabled") != "S":
            errors.append(f"TRANSITION_NOT_GRADED_S:{tid}")
        for field in ("allowed_now", "prohibited_now", "activation_requires",
                      "policy_binding_id", "lineage"):
            if not p.get(field):
                errors.append(f"TRANSITION_FIELD_MISSING:{tid}:{field}")
        if p.get("enabled") is True:
            # Activation requires full S evidence; until present fail.
            missing = [f for f in ("cr_ref", "owner_authority_ref",
                                   "independent_review_refs", "negative_fixture_ids")
                       if not p.get(f)]
            if missing:
                errors.append(f"TRANSITION_ENABLED_WITHOUT_S_EVIDENCE:{tid}:{','.join(missing)}")
        if p.get("cross_point_transfer") is True:
            if p.get("risk_if_enabled") != "S" or not p.get("lineage") \
                    or not p.get("independent_review_refs"):
                errors.append(f"TRANSITION_CROSS_POINT_REQUIRES_S_LINEAGE_REVIEW:{tid}")
        if tid == "AIKD_DECISION":
            if p.get("facts_only_grade") != "M":
                errors.append("AIKD_FACTS_ONLY_GRADE_M_INVALID")
            if p.get("decision_authority_grade") != "S":
                errors.append("AIKD_DECISION_AUTHORITY_MUST_BE_S")
            if p.get("local_unverified_never_pass") is not True:
                errors.append("AIKD_LOCAL_UNVERIFIED_PASS_GUARD_MISSING")
        if tid == "HERMES_POLICY_WRITE":
            if p.get("policy_write_grade") != "S":
                errors.append("HERMES_POLICY_WRITE_MUST_BE_S")
    return {"ok": not errors, "errors": sorted(set(errors))}


def load_transition_manifest(path: str | Path) -> dict[str, Any]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    check = verify_transition_manifest(doc)
    if not check["ok"]:
        raise ValueError("TRANSITION_MANIFEST_INVALID:" + ",".join(check["errors"]))
    return doc


def guard_opa_enforce(mode: str) -> dict[str, Any]:
    if str(mode).lower() in ("shadow", "ci_shadow"):
        return {"ok": True, "mode": "SHADOW_ONLY", "runtime_authority": False}
    return {"ok": False, "mode": "ENFORCE_BLOCKED", "runtime_authority": False,
            "errors": ["OPA_ENFORCE_REQUIRES_S_CR_AND_TWO_INDEPENDENT_REVIEWS"]}


def guard_cedar_runtime(*, runtime_install: bool = False,
                        runtime_authority: bool = False) -> dict[str, Any]:
    if runtime_install or runtime_authority:
        return {"ok": False, "errors": ["CEDAR_RUNTIME_PDP_PEP_NOT_ALLOWED_NOW"]}
    return {"ok": True, "mode": "OFFLINE_SHADOW_ONLY"}


def guard_aikd_use(use: str, result: dict[str, Any] | None = None) -> dict[str, Any]:
    use_l = str(use).lower()
    res = result or {}
    errors: list[str] = []
    if use_l in ("facts_only", "facts-only"):
        if res.get("semantic_pass") is True or res.get("local_unverified") is False:
            errors.append("AIKD_FACTS_ONLY_CANNOT_CLAIM_SEMANTIC_PASS_OR_VERIFIED")
        if res.get("status") == "PASS_REPLACEMENT" or res.get("replacement_claim_allowed") is True:
            errors.append("AIKD_FACTS_ONLY_CANNOT_PASS_REPLACEMENT")
        return {"ok": not errors, "grade": "M", "errors": errors}
    if use_l in ("decision", "acceptance", "qualification", "authority"):
        if res.get("local_unverified") is True:
            errors.append("AIKD_LOCAL_UNVERIFIED_CANNOT_AUTHORIZE_DECISION")
        if res.get("semantic_pass") is not True:
            errors.append("AIKD_SEMANTIC_PASS_REQUIRED")
        if not res.get("external_evidence_digest") or not res.get("independent_verification_ref"):
            errors.append("AIKD_DECISION_AUTHORITY_REQUIRES_EXTERNAL_EVIDENCE_AND_INDEPENDENT_VERIFICATION")
        return {"ok": not errors, "grade": "S", "errors": sorted(set(errors))}
    return {"ok": False, "grade": "S", "errors": ["AIKD_USE_UNCLASSIFIED_FAIL_CLOSED"]}


def guard_hermes_policy_write(writer: str, target: str, *,
                              protected_amendment_path: bool = False,
                              owner_or_two_countersigns: bool = False,
                              principal_receipt: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    if not protected_amendment_path:
        errors.append("HERMES_POLICY_WRITE_ONLY_VIA_EXISTING_PROTECTED_AMENDMENT_PATH")
    if not owner_or_two_countersigns:
        errors.append("HERMES_POLICY_WRITE_REQUIRES_OWNER_AMENDMENT_OR_TWO_COUNTERSIGNS")
    if not principal_receipt:
        errors.append("HERMES_POLICY_WRITE_PRINCIPAL_RECEIPT_MISSING")
    if str(writer).lower() in ("hermes", "ai", "agent", "memory") and not owner_or_two_countersigns:
        errors.append("AI_CANNOT_WIDEN_OWN_PERMISSIONS")
    return {"ok": not errors, "grade": "S", "errors": sorted(set(errors)),
            "target": target, "writer": writer}


__all__ = [
    "TRANSITION_IDS", "canonical_digest", "default_transition_manifest",
    "guard_aikd_use", "guard_cedar_runtime", "guard_hermes_policy_write",
    "guard_opa_enforce", "load_transition_manifest", "verify_transition_manifest",
]
