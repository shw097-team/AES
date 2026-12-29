"""WP-PEV3-05: technical_pass / owner_acceptance separation + 8-field card.

The script never invents Owner acceptance.  ``_finish`` produces
``owner_acceptance=PENDING`` and ``private_deliverable_accepted=false`` even
when technical checks pass; only an explicit, separate Owner ACCEPT decision
(with a valid consequence card bound to the same subject) may flip the derived
private acceptance field.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

from . import CLAIM_CEILING
from .signing import sign_object, verify_object_signature

SCHEMA_VERSION = 1
CARD_FIELDS = (
    "request_and_options",
    "worst_credible_outcome_and_impact_ceiling",
    "reversibility_and_containment",
    "accept_consequence",
    "reject_consequence",
    "evidence_digest_and_appendix",
    "expiry_reopen_owner",
    "recommended_default_and_unknowns",
)
OWNER_DECISIONS = ("PENDING", "ACCEPTED", "REJECTED")
VAGUE_PHRASES = ("風險很低", "應該沒事", "已處理", "差不多", "大致可用")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate_consequence_card(card: Any) -> list[str]:
    """Validate the fixed eight-field consequence card (V3-07)."""
    errors: list[str] = []
    if not isinstance(card, dict):
        return ["CARD_NOT_OBJECT"]
    for field in CARD_FIELDS:
        if field not in card:
            errors.append("CARD_FIELD_MISSING:" + field)
            continue
        val = card.get(field)
        if isinstance(val, str):
            if not val.strip():
                errors.append("CARD_FIELD_EMPTY:" + field)
        elif isinstance(val, (dict, list)):
            if not val:
                errors.append("CARD_FIELD_EMPTY:" + field)
        else:
            errors.append("CARD_FIELD_TYPE_INVALID:" + field)
    worst = str(card.get("worst_credible_outcome_and_impact_ceiling") or "")
    if worst and not re.search(r"\d", worst):
        errors.append("CARD_WORST_OUTCOME_NOT_QUANTIFIED")
    for phrase in VAGUE_PHRASES:
        if phrase in worst:
            errors.append("CARD_VAGUE_PHRASE_FORBIDDEN:" + phrase)
    reject = str(card.get("reject_consequence") or "").strip()
    if reject and (len(reject) < 12 or reject in ("停", "拒絕", "無路可走")):
        errors.append("CARD_REJECT_CONSEQUENCE_MUST_INCLUDE_ALTERNATIVE")
    accept = str(card.get("accept_consequence") or "").strip()
    if accept and len(accept) < 8:
        errors.append("CARD_ACCEPT_CONSEQUENCE_TOO_VAGUE")
    ev = card.get("evidence_digest_and_appendix")
    if isinstance(ev, dict) and not ev.get("digest") and not ev.get("appendix"):
        errors.append("CARD_EVIDENCE_DIGEST_MISSING")
    expiry = str(card.get("expiry_reopen_owner") or "")
    if expiry and not (re.search(r"\d{4}-\d{2}-\d{2}", expiry) or "event" in expiry.casefold()
                       or "觸發" in expiry):
        errors.append("CARD_EXPIRY_OR_REOPEN_TRIGGER_MISSING")
    if "decision_requested" in card:
        if card["decision_requested"] not in ("ACCEPT", "REJECT"):
            errors.append("CARD_DECISION_REQUESTED_INVALID")
    return sorted(set(errors))


def make_consequence_card(*, request_and_options: str,
                          worst_credible_outcome_and_impact_ceiling: str,
                          reversibility_and_containment: str,
                          accept_consequence: str,
                          reject_consequence: str,
                          evidence_digest_and_appendix: dict[str, Any] | str,
                          expiry_reopen_owner: str,
                          recommended_default_and_unknowns: str,
                          decision_requested: str = "ACCEPT") -> dict[str, Any]:
    if decision_requested not in ("ACCEPT", "REJECT"):
        decision_requested = "ACCEPT"
    card = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_CONSEQUENCE_CARD",
        "request_and_options": request_and_options,
        "worst_credible_outcome_and_impact_ceiling": worst_credible_outcome_and_impact_ceiling,
        "reversibility_and_containment": reversibility_and_containment,
        "accept_consequence": accept_consequence,
        "reject_consequence": reject_consequence,
        "evidence_digest_and_appendix": evidence_digest_and_appendix,
        "expiry_reopen_owner": expiry_reopen_owner,
        "recommended_default_and_unknowns": recommended_default_and_unknowns,
        "decision_requested": decision_requested,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    errs = validate_consequence_card(card)
    if errs:
        raise ValueError("CONSEQUENCE_CARD_INVALID:" + ",".join(errs))
    card["card_digest"] = canonical_digest(card)
    return card


def verify_consequence_card(card: Any) -> dict[str, Any]:
    errors = validate_consequence_card(card)
    if isinstance(card, dict) and "card_digest" in card:
        body = {k: v for k, v in card.items() if k != "card_digest"}
        if card.get("card_digest") != canonical_digest(body):
            errors.append("CARD_DIGEST_MISMATCH")
    else:
        errors.append("CARD_DIGEST_MISSING")
    return {"ok": not errors, "errors": sorted(set(errors))}


def derive_acceptance_state(receipt: dict[str, Any], *,
                            residual_valid: bool = True,
                            owner_public_key_pem: str | None = None) -> dict[str, Any]:
    """Single derived state; no ``accepted = not errors`` shortcut.

    ACCEPTED/REJECTED is trusted only when a signed Owner decision receipt is
    embedded and verifies against a pinned Owner public key; otherwise the
    state is treated as PENDING.
    """
    technical_pass = receipt.get("technical_pass") is True
    owner = str(receipt.get("owner_acceptance") or "PENDING").upper()
    if owner not in OWNER_DECISIONS:
        owner = "PENDING"
    owner_verified = False
    if owner in ("ACCEPTED", "REJECTED"):
        odr = receipt.get("owner_decision_receipt")
        subject_ok = bool(isinstance(odr, dict)
                          and odr.get("kind") == "AES_OWNER_DECISION_RECEIPT"
                          and odr.get("scope") == "PRIVATE_DELIVERABLE"
                          and not odr.get("residual_id")
                          and receipt.get("subject_digest")
                          and odr.get("subject_digest") == receipt.get("subject_digest"))
        if (isinstance(odr, dict) and owner_public_key_pem
                and verify_object_signature(odr, public_key_pem=owner_public_key_pem)
                and odr.get("decision") == ("ACCEPT" if owner == "ACCEPTED" else "REJECT")
                and odr.get("consequence_card_digest") == receipt.get("consequence_card_digest")
                and receipt.get("consequence_card_digest")
                and subject_ok):
            owner_verified = True
        else:
            owner = "PENDING"
    card_digest = receipt.get("consequence_card_digest")
    ready = bool(technical_pass and residual_valid)
    accepted = bool(ready and owner == "ACCEPTED" and owner_verified and card_digest)
    if not technical_pass:
        status = "HOLD"
        exit_code = 3
    elif owner == "REJECTED":
        status = "OWNER_REJECTED"
        exit_code = 3
    elif accepted:
        status = "PRIVATE_DELIVERABLE_ACCEPTED"
        exit_code = 0
    elif not residual_valid:
        status = "HOLD_RESIDUAL_INVALID"
        exit_code = 3
    else:
        status = "AWAITING_OWNER_ACCEPTANCE"
        exit_code = 2
    return {
        "technical_pass": technical_pass,
        "ready_for_owner_acceptance": ready,
        "owner_acceptance": owner,
        "private_deliverable_accepted": accepted,
        "public_release": False,
        "public_release_allowed": False,
        "residual_valid": bool(residual_valid),
        "status": status,
        "exit_code": exit_code,
        "consequence_card_digest": card_digest,
        "owner_acceptance_verified": owner_verified if owner != "PENDING" else False,
        "claim_scope": "PRIVATE_LOCAL_ONLY",
        "claim_ceiling": CLAIM_CEILING,
    }


def make_owner_decision_receipt(*, decision: str, owner_ref: str,
                                consequence_card: dict[str, Any],
                                subject_digest: str,
                                private_key_pem: str,
                                key_id: str = "owner-decision-key-1",
                                decided_at: str | None = None,
                                scope: str = "PRIVATE_DELIVERABLE",
                                residual_id: str | None = None) -> dict[str, Any]:
    """Owner-side signing helper.  Scripts must never call this automatically."""
    decision = str(decision or "").upper()
    if decision not in ("ACCEPT", "REJECT"):
        raise ValueError("OWNER_DECISION_MUST_BE_ACCEPT_OR_REJECT")
    if not isinstance(owner_ref, str) or not owner_ref.startswith("owner:"):
        raise ValueError("OWNER_REF_MISSING_OR_INVALID")
    if not isinstance(subject_digest, str) or not subject_digest.strip():
        raise ValueError("OWNER_DECISION_SUBJECT_REQUIRED")
    cc = verify_consequence_card(consequence_card)
    if not cc["ok"]:
        raise ValueError("CONSEQUENCE_CARD_INVALID:" + ",".join(cc["errors"]))
    body = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_OWNER_DECISION_RECEIPT",
        "decision": decision,
        "owner_ref": owner_ref,
        "consequence_card_digest": consequence_card.get("card_digest"),
        "subject_digest": subject_digest,
        "scope": scope,
        "decided_at": decided_at or utcnow(),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    if residual_id is not None:
        body["residual_id"] = residual_id
    return sign_object(body, private_key_pem=private_key_pem, key_id=key_id)


def verify_owner_decision_receipt(receipt: Any, *, owner_public_key_pem: str | None,
                                  expected_subject_digest: str | None = None,
                                  expected_consequence_card_digest: str | None = None,
                                  expected_decision: str | None = None,
                                  expected_scope: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_OWNER_DECISION_RECEIPT":
        return {"ok": False, "errors": ["OWNER_DECISION_RECEIPT_MISSING_OR_KIND_INVALID"]}
    if receipt.get("decision") not in ("ACCEPT", "REJECT"):
        errors.append("OWNER_DECISION_INVALID")
    if not str(receipt.get("owner_ref") or "").startswith("owner:"):
        errors.append("OWNER_REF_INVALID")
    if not receipt.get("subject_digest"):
        errors.append("OWNER_DECISION_SUBJECT_REQUIRED")
    scope = receipt.get("scope")
    if scope not in ("PRIVATE_DELIVERABLE", "RESIDUAL_S_ACCEPTANCE"):
        errors.append("OWNER_DECISION_SCOPE_INVALID_OR_MISSING")
    if expected_scope is not None and scope != expected_scope:
        errors.append("OWNER_DECISION_SCOPE_MISMATCH")
    if scope == "PRIVATE_DELIVERABLE" and receipt.get("residual_id"):
        errors.append("PRIVATE_DELIVERABLE_DECISION_MUST_NOT_CARRY_RESIDUAL_ID")
    if expected_subject_digest is not None and receipt.get("subject_digest") != expected_subject_digest:
        errors.append("OWNER_DECISION_SUBJECT_MISMATCH")
    if (expected_consequence_card_digest is not None
            and receipt.get("consequence_card_digest") != expected_consequence_card_digest):
        errors.append("OWNER_DECISION_CARD_MISMATCH")
    if expected_decision is not None and receipt.get("decision") != expected_decision:
        errors.append("OWNER_DECISION_MISMATCH")
    if not owner_public_key_pem:
        errors.append("OWNER_DECISION_NO_PINNED_TRUST_KEY_FAIL_CLOSED")
    elif not verify_object_signature(receipt, public_key_pem=owner_public_key_pem):
        errors.append("OWNER_DECISION_SIGNATURE_INVALID")
    return {"ok": not errors, "errors": sorted(set(errors))}


def apply_owner_decision(receipt: dict[str, Any], *, decision: str,
                         owner_ref: str, consequence_card: dict[str, Any],
                         subject_digest: str | None = None,
                         decided_at: str | None = None,
                         owner_decision_receipt: dict[str, Any] | None = None,
                         owner_public_key_pem: str | None = None,
                         residual_valid: bool | None = None) -> dict[str, Any]:
    """Apply an explicit signed Owner ACCEPT/REJECT; never auto-signs ACCEPT."""
    errors: list[str] = []
    decision = str(decision or "").upper()
    if decision not in ("ACCEPT", "REJECT"):
        raise ValueError("OWNER_DECISION_MUST_BE_ACCEPT_OR_REJECT")
    if not isinstance(owner_ref, str) or not owner_ref.startswith("owner:"):
        errors.append("OWNER_REF_MISSING_OR_INVALID")
    if not isinstance(subject_digest, str) or not subject_digest.strip():
        errors.append("OWNER_DECISION_SUBJECT_REQUIRED")
    card_check = verify_consequence_card(consequence_card)
    if not card_check["ok"]:
        errors.extend("CARD:" + e for e in card_check["errors"])
    if subject_digest and receipt.get("subject_digest") and receipt["subject_digest"] != subject_digest:
        errors.append("CARD_SUBJECT_DIGEST_MISMATCH")
    odr_check = verify_owner_decision_receipt(
        owner_decision_receipt, owner_public_key_pem=owner_public_key_pem,
        expected_subject_digest=subject_digest,
        expected_consequence_card_digest=consequence_card.get("card_digest"),
        expected_decision=("ACCEPT" if decision == "ACCEPT" else "REJECT"),
        expected_scope="PRIVATE_DELIVERABLE")
    if not odr_check["ok"]:
        errors.extend(odr_check["errors"])
    # F-09: no fail-open default.  Positive proof of valid residual state is
    # required: either an explicit caller value (typically from residual
    # preflight) or a residual_valid=True already bound into the receipt.
    # F-09: explicit positive proof required; a receipt cannot self-assert
    # valid residual state and a missing value is fail-closed.
    residual_valid = bool(residual_valid) if residual_valid is not None else False
    if receipt.get("residual_valid") is False and residual_valid:
        errors.append("OWNER_ACCEPT_BLOCKED_RESIDUAL_INVALID")
    if decision == "ACCEPT" and not residual_valid:
        errors.append("OWNER_ACCEPT_BLOCKED_RESIDUAL_INVALID")
    if errors:
        return {"ok": False, "errors": sorted(set(errors)), "owner_acceptance": "PENDING"}
    out = dict(receipt)
    out["owner_acceptance"] = "ACCEPTED" if decision == "ACCEPT" else "REJECTED"
    out["owner_ref"] = owner_ref
    out["owner_decided_at"] = decided_at or utcnow()
    out["consequence_card_digest"] = consequence_card.get("card_digest")
    out["owner_decision_receipt"] = owner_decision_receipt
    out["subject_digest"] = subject_digest
    out["residual_valid"] = residual_valid
    # Owner acceptance can only gate when technical checks passed.
    if receipt.get("technical_pass") is not True:
        out["private_deliverable_accepted"] = False
    else:
        out["private_deliverable_accepted"] = decision == "ACCEPT"
    out["public_release"] = False
    out.update(derive_acceptance_state(out, residual_valid=residual_valid,
                                       owner_public_key_pem=owner_public_key_pem))
    return {"ok": True, "errors": [], "receipt": out}


def write_acceptance_receipt(path: str, decision: str, owner_ref: str,
                             consequence_card: dict[str, Any],
                             subject_digest: str | None = None,
                             owner_decision_receipt: dict[str, Any] | None = None,
                             owner_public_key_pem: str | None = None) -> dict[str, Any]:
    """Append-only sidecar receipt for an explicit signed Owner decision."""
    decision = str(decision or "").upper()
    if decision not in ("ACCEPT", "REJECT"):
        raise ValueError("OWNER_DECISION_MUST_BE_ACCEPT_OR_REJECT")
    if not owner_ref.startswith("owner:"):
        raise ValueError("OWNER_REF_MISSING_OR_INVALID")
    card_check = verify_consequence_card(consequence_card)
    if not card_check["ok"]:
        raise ValueError("CONSEQUENCE_CARD_INVALID:" + ",".join(card_check["errors"]))
    odr_check = verify_owner_decision_receipt(
        owner_decision_receipt, owner_public_key_pem=owner_public_key_pem,
        expected_subject_digest=subject_digest,
        expected_consequence_card_digest=consequence_card.get("card_digest"),
        expected_decision=("ACCEPT" if decision == "ACCEPT" else "REJECT"),
        expected_scope="PRIVATE_DELIVERABLE")
    if not odr_check["ok"]:
        raise ValueError("OWNER_DECISION_RECEIPT_INVALID:" + ",".join(odr_check["errors"]))
    doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_OWNER_DECISION_RECEIPT",
        "decision": "ACCEPT" if decision == "ACCEPT" else "REJECT",
        "owner_acceptance": "ACCEPTED" if decision == "ACCEPT" else "REJECTED",
        "owner_ref": owner_ref,
        "consequence_card_digest": consequence_card.get("card_digest"),
        "subject_digest": subject_digest,
        "decided_at": utcnow(),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "owner_decision_receipt": owner_decision_receipt,
        "note": "Explicit Owner decision supplied out-of-band; script never creates this file by itself.",
    }
    doc["receipt_digest"] = canonical_digest(doc)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(canonical_json(doc) + "\n")
    return doc


__all__ = [
    "CARD_FIELDS", "OWNER_DECISIONS", "apply_owner_decision", "canonical_digest",
    "derive_acceptance_state", "make_consequence_card",
    "make_owner_decision_receipt", "validate_consequence_card",
    "verify_consequence_card", "verify_owner_decision_receipt",
    "write_acceptance_receipt",
]
