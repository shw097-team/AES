"""Owner-decision / freeze provenance separation and governance HOLD gates.

Implements the additive REQ-AES-156 contract.  It distinguishes verified
Owner explicit text, explicit Owner decision/authority, AI proposals,
reviewer inference and historical records; lossy/freeze/release changes
without a verifiable Owner reference fail closed.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from .orchestration import AESError, canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
GOVERNANCE_FIELDS = (
    "owner_explicit",
    "owner_decision",
    "ai_proposal",
    "reviewer_inference",
    "historical",
)
SENSITIVE_CHANGES = (
    "LOSSY_PROJECTION", "LOSSY", "FREEZE", "CANDIDATE_FREEZE", "RELEASE",
    "VERSION_FREEZE", "CURRENT_TRUTH", "OWNER_AUTHORITY",
)
KNOWN_OWNER_REPOS = ("AES", "AES-PA-ASES", "AES-CKRS", "Main", "Owner")


def _hex64(v) -> bool:
    return (isinstance(v, str) and len(v) == 64
            and all(c in "0123456789abcdef" for c in v.lower()))


def _text(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _anchor_map(anchors: dict | list | None) -> dict[str, dict]:
    if isinstance(anchors, dict):
        rows = anchors.get("owner_intent_anchors") or anchors.get("anchors") or []
    else:
        rows = anchors or []
    out = {}
    for row in rows:
        if isinstance(row, dict):
            aid = row.get("anchor_id") or row.get("id")
            if _text(aid):
                out[aid] = row
    return out


def classify_fields(record: dict) -> dict:
    """Classify the five authority fields without merging their provenance."""
    if not isinstance(record, dict):
        return {k: [] for k in GOVERNANCE_FIELDS}
    out = {k: [] for k in GOVERNANCE_FIELDS}
    for key in GOVERNANCE_FIELDS:
        val = record.get(key)
        if isinstance(val, list):
            out[key] = [x for x in val if x not in (None, "")]
        elif val not in (None, "", False):
            out[key] = [val]
    return out


def _owner_anchor_problem(anchor_id, anchors: dict[str, dict]) -> str | None:
    if not _text(anchor_id):
        return "OWNER_DECISION_ANCHOR_MISSING"
    row = anchors.get(anchor_id)
    if row is None:
        return f"OWNER_DECISION_ANCHOR_UNKNOWN:{anchor_id}"
    if row.get("verified_owner_explicit") is not True:
        return f"OWNER_DECISION_ANCHOR_UNVERIFIED:{anchor_id}"
    if row.get("role") not in ("explicit", "OWNER_EXPLICIT") \
            or row.get("authority") != "OWNER_EXPLICIT" \
            or row.get("source_kind") != "VERIFIED_OWNER_TURN":
        return f"OWNER_DECISION_ANCHOR_NOT_EXPLICIT:{anchor_id}"
    if row.get("authority") in ("AI_PROPOSAL", "REVIEW_INFERENCE", "INFERRED"):
        return f"OWNER_DECISION_AUTHORITY_LAUNDERED:{anchor_id}"
    text = row.get("verbatim_text") or row.get("quote") or row.get("text")
    if not isinstance(text, str) or not text.strip():
        return f"OWNER_DECISION_QUOTE_MISSING:{anchor_id}"
    declared = row.get("verbatim_sha256") or row.get("quote_sha256") or row.get("sha256")
    if declared is not None and declared != hashlib.sha256(text.encode("utf-8")).hexdigest():
        return f"OWNER_DECISION_QUOTE_SHA_MISMATCH:{anchor_id}"
    return None


def validate_decision_record(record: dict, anchors: dict | list | None = None,
                             *, now: str | None = None) -> dict:
    """Validate one Owner/governance decision record."""
    if not isinstance(record, dict):
        return {"ok": False, "status": "HOLD", "errors": ["DECISION_NOT_OBJECT"]}
    anchors_map = _anchor_map(anchors)
    errors: list[str] = []
    rid = record.get("decision_id") or record.get("record_id") or "?"
    if not _text(rid):
        errors.append("DECISION_ID_MISSING")
    change_kind = str(record.get("change_kind") or record.get("subject_kind") or "").upper()
    authority = str(record.get("authority") or "").upper()
    if authority not in ("OWNER", "OWNER_DELEGATED", "AI_PROPOSAL", "REVIEW_INFERENCE",
                         "HISTORICAL", "LEGACY"):
        errors.append(f"DECISION_AUTHORITY_INVALID:{rid}")
    if authority == "AI_PROPOSAL":
        # AI proposals cannot occupy Owner fields or claim approval.
        if record.get("approved_by") or record.get("owner_decision_ref") \
                or record.get("state") in ("OWNER_APPROVED", "APPROVED", "ACCEPTED"):
            errors.append(f"INTENT_AUTHORITY_LAUNDERED:{rid}")
    owner_ref = record.get("owner_decision_ref") or record.get("owner_authority_ref")
    if change_kind in SENSITIVE_CHANGES or authority in ("OWNER", "OWNER_DELEGATED"):
        if not _text(owner_ref):
            errors.append(f"INTENT_DECISION_UNAUTHORIZED:{rid}")
        anchor_id = record.get("owner_anchor_id") or record.get("source_anchor_id")
        if change_kind in SENSITIVE_CHANGES and not _text(anchor_id):
            errors.append(f"INTENT_DECISION_ANCHOR_MISSING:{rid}")
        if _text(anchor_id):
            if not anchors_map:
                errors.append(f"OWNER_DECISION_ANCHOR_UNVERIFIED:{rid}")
            else:
                prob = _owner_anchor_problem(anchor_id, anchors_map)
                if prob:
                    errors.append(f"{prob}:{rid}")
        else:
            errors.append(f"OWNER_DECISION_ANCHOR_UNVERIFIED:{rid}")
    owner_repo = record.get("owner_repo") or record.get("owner")
    if owner_repo is not None and owner_repo not in KNOWN_OWNER_REPOS:
        errors.append(f"UNKNOWN_OWNER_REPO:{owner_repo}")
    # Reviewer inference / AI proposal must be separated from Owner decision.
    sec = classify_fields(record)
    if sec["owner_explicit"] and authority not in ("OWNER", "OWNER_DELEGATED"):
        errors.append(f"INTENT_AUTHORITY_LAUNDERED:{rid}")
    if sec["ai_proposal"] and sec["owner_decision"] and authority != "OWNER":
        errors.append(f"INTENT_AUTHORITY_LAUNDERED:{rid}")
    # Owner correction supersedes previous assumptions and must trigger
    # downstream invalidation metadata.
    if record.get("correction") is True or change_kind in ("OWNER_CORRECTION", "SUPERSEDE"):
        sup = record.get("supersedes") or record.get("supersedes_refs")
        if not sup or not record.get("downstream_invalidation"):
            errors.append(f"OWNER_CORRECTION_INVALIDATION_MISSING:{rid}")
    body = {
        "schema_version": 1,
        "kind": "AES_INTENT_GOVERNANCE_RECEIPT",
        "ok": not errors,
        "status": "PASS" if not errors else "HOLD",
        "decision_id": rid,
        "authority": authority,
        "change_kind": change_kind,
        "fields": sec,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["receipt_digest"] = canonical_digest(body)
    return body


def validate_decision_registry(records: list[dict], anchors: dict | list | None = None) -> dict:
    """Validate a batch, duplicate/conflicting authority, and HOLD state."""
    if not isinstance(records, list):
        raise AESError("DECISION_REGISTRY_INVALID", "records 必須是陣列")
    receipts = []
    errors: list[str] = []
    by_subject: dict[str, list[dict]] = {}
    seen_ids: set[str] = set()
    for record in records:
        rec = validate_decision_record(record, anchors)
        receipts.append(rec)
        errors.extend(rec["errors"])
        if isinstance(record, dict):
            rid = record.get("decision_id") or record.get("record_id")
            if rid in seen_ids:
                errors.append(f"DUPLICATE_AUTHORITY_ID:{rid}")
            seen_ids.add(rid)
            subject = record.get("subject_id") or record.get("change_ref") \
                or record.get("question") or record.get("subject")
            if subject:
                by_subject.setdefault(str(subject), []).append(record)
    for subject, rows in by_subject.items():
        owner_rows = [r for r in rows
                      if str(r.get("authority") or "").upper() in ("OWNER", "OWNER_DELEGATED")]
        if len(owner_rows) > 1:
            refs = {str(r.get("owner_decision_ref") or r.get("chosen") or "") for r in owner_rows}
            states = {str(r.get("state") or r.get("status") or "") for r in owner_rows}
            if len(refs) > 1 and "SUPERSEDED" not in states:
                errors.append(f"INTENT_GOVERNANCE_CONFLICT:{subject}")
    status = "PASS" if not errors else "HOLD"
    out = {
        "schema_version": 1,
        "kind": "AES_INTENT_GOVERNANCE_REGISTRY",
        "ok": not errors,
        "status": status,
        "record_count": len(records),
        "records": receipts,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = canonical_digest(out)
    return out


def validate_owner_decision_against_anchor(record: dict, anchors: dict | list) -> dict:
    """Convenience fail-closed wrapper used by final audit/tests."""
    return validate_decision_record(record, anchors)


def read_json(path: str | Path):
    import json
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8-sig"))
