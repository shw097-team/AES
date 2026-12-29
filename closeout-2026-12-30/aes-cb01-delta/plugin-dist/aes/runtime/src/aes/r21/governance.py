"""r21 governance construction: change fence, claims, finding registers,
loop-step governance, three-site matrix, hygiene index, receipt families and
policy-amendment controls.

Everything is stdlib-only and fail-closed.  No module creates a scheduler,
daemon, network authority, or a second intent ledger.
"""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from .common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    canonical_json,
    is_hex64,
    measured_ms,
    read_json,
    require_hex64,
    require_text,
    resolve_under,
    safe_relative,
    seal,
    sha256_bytes,
    sha256_file,
    utcnow,
    verify_seal,
    write_json,
)

# --------------------------------------------------------------------------
# WP-03A chore lane and post-closeout scope fence
# --------------------------------------------------------------------------

PRODUCT_CHANGE = "PRODUCT_CHANGE"
EVIDENCE_REBUILD = "EVIDENCE_REBUILD"
NON_SHIPPED_CHORE = "NON_SHIPPED_CHORE"
FOLLOWUP_NEW_GOAL = "FOLLOWUP_NEW_GOAL"
OPERATIONAL_FOLLOWUP = "OPERATIONAL_FOLLOWUP"

CHANGE_CLASSES = (
    PRODUCT_CHANGE,
    EVIDENCE_REBUILD,
    NON_SHIPPED_CHORE,
    FOLLOWUP_NEW_GOAL,
    OPERATIONAL_FOLLOWUP,
)

POST_CLOSEOUT_OPERATIONS = frozenset({"readback", "install", "uninstall", "cleanup"})

_SHIPPED_PREFIXES = (
    "src/", "scripts/", "core/", "plugin-dist/", "release/", "v1/", "AMBP/",
    "docs/", ".github/",
)
_SHIPPED_FILES = frozenset({
    "README.md", "AGENTS.md", "HANDOFF.md", "CLOSEOUT.md", "DELIVERY-MANIFEST.json",
    "pyproject.toml", "VERSION", "RELEASE.md",
})
_EVIDENCE_PREFIXES = ("evidence/",)
_NEW_GOAL_OPS = frozenset({"new_goal", "followup_new_goal", "new-goal"})


def _norm_rel(path: str) -> str:
    return safe_relative(path, "change path")


def is_shipped_path(path: str) -> bool:
    rel = _norm_rel(path)
    base = rel.rsplit("/", 1)[-1]
    if base in _SHIPPED_FILES:
        return True
    if base.startswith("RELEASE-"):
        return True
    return any(rel.startswith(prefix) or rel == prefix.rstrip("/") for prefix in _SHIPPED_PREFIXES)


def is_evidence_path(path: str) -> bool:
    rel = _norm_rel(path)
    if any(rel.startswith(p) for p in _EVIDENCE_PREFIXES):
        return True
    if "/evidence/" in rel or rel.startswith("research/") and "/evidence/" in rel:
        return True
    if rel.endswith(".log") and "evidence" in rel:
        return True
    return False


def classify_change_paths(paths) -> str:
    """Classify a set of paths into one WP-03A change class."""
    if not isinstance(paths, (list, tuple)) or not paths:
        raise R21Error("CHANGE_INVALID", "paths must be a non-empty list")
    norm = [_norm_rel(p) for p in paths]
    if any(is_shipped_path(p) for p in norm):
        return PRODUCT_CHANGE
    if all(is_evidence_path(p) for p in norm):
        return EVIDENCE_REBUILD
    return NON_SHIPPED_CHORE


def _validate_owner_turn_receipt(receipt: dict, *, purpose: str) -> None:
    if not isinstance(receipt, dict):
        raise R21Error("AUTH_TURN_REQUIRED", f"{purpose} requires an owner/authorized turn receipt")
    if receipt.get("kind") != "AES_OWNER_AUTH_TURN_RECEIPT":
        raise R21Error("AUTH_TURN_INVALID", "receipt kind must be AES_OWNER_AUTH_TURN_RECEIPT")
    if receipt.get("authorized") is not True:
        raise R21Error("AUTH_TURN_INVALID", "owner turn receipt is not authorized")
    require_text(receipt.get("owner_turn_ref"), "owner_turn_ref", "AUTH_TURN_INVALID")
    verify_seal(receipt, code="AUTH_TURN_TAMPERED")


def issue_owner_turn_receipt(owner_turn_ref: str, *, authorized: bool = True) -> dict:
    return seal({
        "kind": "AES_OWNER_AUTH_TURN_RECEIPT",
        "schema_version": 1,
        "owner_turn_ref": require_text(owner_turn_ref, "owner_turn_ref"),
        "authorized": bool(authorized),
        "issued_at": utcnow(),
        "claim_ceiling": CLAIM_CEILING,
    })


def classify_change_request(change: dict) -> dict:
    """Run the chore-lane gate and emit a sealed receipt.

    ``change`` fields: ``paths``, ``operation``, optional ``after_closeout``,
    ``request_version_bump``, ``owner_turn_receipt`` (for a new goal or
    post-closeout scope change), ``goal_grant_receipt``.
    """
    started = time.perf_counter_ns()
    if not isinstance(change, dict):
        raise R21Error("CHANGE_INVALID", "change must be a JSON object")
    paths = change.get("paths")
    if not isinstance(paths, (list, tuple)) or not paths:
        raise R21Error("CHANGE_INVALID", "paths must be a non-empty list")
    operation = str(change.get("operation") or "edit").strip().lower()
    after_closeout = bool(change.get("after_closeout", False))
    request_bump = bool(change.get("request_version_bump", False))
    allowed = True
    error_code = None
    reason = "CLASSIFIED"
    classification = classify_change_paths(paths)
    if operation in _NEW_GOAL_OPS or change.get("new_goal") is True:
        classification = FOLLOWUP_NEW_GOAL
        try:
            _validate_owner_turn_receipt(change.get("owner_turn_receipt"), purpose="new goal")
            reason = "NEW_GOAL_AUTHORIZED_BY_OWNER_TURN_RECEIPT"
        except R21Error as exc:
            allowed = False
            error_code = exc.code
            reason = exc.message
    elif after_closeout and operation in POST_CLOSEOUT_OPERATIONS and classification != PRODUCT_CHANGE:
        classification = OPERATIONAL_FOLLOWUP
        reason = "POST_CLOSEOUT_OPERATIONAL_FOLLOWUP_RECORDED"
    elif request_bump and classification != PRODUCT_CHANGE:
        allowed = False
        error_code = "UNPLANNED_VERSION_BUMP"
        reason = "NO_VERSION_BUMP_FOR_NON_SHIPPED_OR_EVIDENCE_CHANGE"
    elif after_closeout:
        grant = change.get("goal_grant_receipt") or change.get("owner_turn_receipt")
        try:
            _validate_owner_turn_receipt(grant, purpose="post-closeout scope change")
            reason = "POST_CLOSEOUT_SCOPE_CHANGE_AUTHORIZED"
        except R21Error as exc:
            allowed = False
            error_code = exc.code
            reason = exc.message
    version_bump = False
    unplanned_bumps = 0
    if request_bump:
        if classification == PRODUCT_CHANGE and allowed:
            version_bump = True
            reason = "PRODUCT_CHANGE_VERSION_BUMP_PLANNED"
        else:
            unplanned_bumps = 1
            allowed = False
            error_code = error_code or "UNPLANNED_VERSION_BUMP"
            reason = "NO_VERSION_BUMP_FOR_NON_SHIPPED_OR_UNAUTHORIZED_CHANGE"
    if classification == NON_SHIPPED_CHORE and version_bump:
        unplanned_bumps += 1
        allowed = False
        error_code = "UNPLANNED_VERSION_BUMP"
    gate_time = measured_ms(started)
    receipt = seal({
        "ok": allowed,
        "allowed": allowed,
        "kind": "AES_R21_CHORE_GATE_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "after_closeout": after_closeout,
        "operation": operation,
        "classification": classification,
        "product_change": classification == PRODUCT_CHANGE,
        "version_bump": version_bump,
        "needs_owner_turn_receipt": classification == FOLLOWUP_NEW_GOAL or (
            after_closeout and classification != OPERATIONAL_FOLLOWUP
        ),
        "error_code": error_code,
        "reason": reason,
        "paths": [safe_relative(p) for p in paths],
        "metrics": {
            "post_closeout_calls": 1 if after_closeout else 0,
            "unplanned_version_bumps": unplanned_bumps,
            "chore_gate_time": gate_time,
        },
    })
    return receipt


_CHORE_REQUIRED_METRICS = ("post_closeout_calls", "unplanned_version_bumps", "chore_gate_time")


def validate_chore_receipt(receipt: dict) -> str:
    """Fail closed on missing metrics or tampered receipts; return digest."""
    verify_seal(receipt, code="CHORE_RECEIPT_TAMPERED")
    if receipt.get("kind") != "AES_R21_CHORE_GATE_RECEIPT":
        raise R21Error("CHORE_RECEIPT_INVALID", "wrong receipt kind")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("CHORE_RECEIPT_INVALID", "metrics missing")
    for key in _CHORE_REQUIRED_METRICS:
        if key not in metrics:
            raise R21Error("CHORE_RECEIPT_INVALID", f"metric missing: {key}")
    if receipt.get("classification") not in CHANGE_CLASSES:
        raise R21Error("CHORE_RECEIPT_INVALID", "unknown change classification")
    return receipt["digest"]


# --------------------------------------------------------------------------
# WP-03B CLAIM_RECEIPT_V1 and structured document claims
# --------------------------------------------------------------------------

CLAIM_KIND = "CLAIM_RECEIPT_V1"
ALLOWED_CEILINGS = frozenset({"TEST_ENV_ONLY"})
_CLAIM_MARKER_RE = re.compile(
    r"<!--\s*AES:CLAIM\s+id=([A-Za-z0-9._:-]+)\s+digest=([0-9a-f]{64})\s*-->"
)


def emit_claim_receipt(
    acceptance: dict,
    *,
    claim_id: str,
    subject_digest: str,
    scope_digest: str,
    oracle_digest: str,
    plan_digest: str,
    claim_ceiling: str | None = None,
    issued_at: str | None = None,
    expires_at: str | None = None,
) -> dict:
    """Emit CLAIM_RECEIPT_V1 only after the acceptance predicate passed."""
    if not isinstance(acceptance, dict):
        raise R21Error("ACCEPTANCE_REQUIRED", "acceptance predicate receipt is required")
    if acceptance.get("verdict") != "PASS":
        raise R21Error("ACCEPTANCE_NOT_PASSED", "claim generator runs only after acceptance PASS")
    for field in ("subject_digest", "receipt_digest", "acceptance_digest"):
        require_hex64(acceptance.get(field), f"acceptance.{field}", "ACCEPTANCE_REQUIRED")
    require_hex64(subject_digest, "subject_digest")
    if acceptance["subject_digest"] != subject_digest:
        raise R21Error("SUBJECT_MISMATCH", "acceptance subject differs from claim subject")
    require_hex64(scope_digest, "scope_digest")
    require_hex64(oracle_digest, "oracle_digest")
    require_hex64(plan_digest, "plan_digest")
    require_text(claim_id, "claim_id")
    source_ceiling = acceptance.get("claim_ceiling") or CLAIM_CEILING
    requested_ceiling = claim_ceiling or source_ceiling
    if requested_ceiling not in ALLOWED_CEILINGS:
        raise R21Error("CLAIM_CEILING_INVALID", f"unsupported claim ceiling: {requested_ceiling}")
    if source_ceiling != requested_ceiling:
        raise R21Error("CLAIM_CEILING_PROMOTION", "TEST_ENV_ONLY ceiling can never be promoted")
    body = {
        "kind": CLAIM_KIND,
        "schema_version": 1,
        "claim_id": claim_id,
        "verdict": "PASS",
        "status": "SEALED",
        "subject_digest": subject_digest,
        "acceptance_digest": acceptance["acceptance_digest"],
        "receipt_digest": acceptance["receipt_digest"],
        "gate_receipt_digest": acceptance["receipt_digest"],
        "scope_digest": scope_digest,
        "oracle_digest": oracle_digest,
        "plan_digest": plan_digest,
        "claim_ceiling": requested_ceiling,
        "sealed_revision": 1,
        "previous_receipt_digest": None,
        "issued_at": issued_at or utcnow(),
        "expires_at": expires_at or "9999-12-31T23:59:59Z",
    }
    return seal(body)


def verify_claim_receipt(
    receipt: dict,
    *,
    expected_subject_digest: str | None = None,
    expected_ceiling: str = CLAIM_CEILING,
) -> str:
    if not isinstance(receipt, dict):
        raise R21Error("CLAIM_TAMPERED", "claim receipt must be an object")
    verify_seal(receipt, code="CLAIM_TAMPERED")
    if receipt.get("kind") != CLAIM_KIND:
        raise R21Error("CLAIM_INVALID", "kind must be CLAIM_RECEIPT_V1")
    if receipt.get("verdict") != "PASS" or receipt.get("status") != "SEALED":
        raise R21Error("CLAIM_INVALID", "claim verdict/status must be PASS/SEALED")
    for field in ("subject_digest", "receipt_digest", "acceptance_digest",
                  "scope_digest", "oracle_digest", "plan_digest"):
        require_hex64(receipt.get(field), f"claim.{field}", "CLAIM_INVALID")
    ceiling = receipt.get("claim_ceiling")
    if ceiling not in ALLOWED_CEILINGS:
        raise R21Error("CLAIM_CEILING_PROMOTION", "claim ceiling is not an admitted sealed ceiling")
    if ceiling != expected_ceiling:
        raise R21Error("CLAIM_CEILING_MISMATCH", "claim ceiling must be carried verbatim")
    revision = receipt.get("sealed_revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise R21Error("CLAIM_INVALID", "sealed_revision must be a positive integer")
    if revision > 1:
        require_hex64(receipt.get("previous_receipt_digest"), "previous_receipt_digest", "CLAIM_INVALID")
    if expected_subject_digest is not None and receipt["subject_digest"] != expected_subject_digest:
        raise R21Error("CLAIM_SUBJECT_MISMATCH", "claim receipt subject does not match")
    return receipt["digest"]


def render_claim_marker(receipt: dict) -> str:
    verify_claim_receipt(receipt)
    return f"<!-- AES:CLAIM id={receipt['claim_id']} digest={receipt['digest']} -->"


def supersede_claim_receipt(
    old_receipt: dict,
    new_acceptance: dict,
    **kwargs,
) -> dict:
    """A receipt changed after seal requires a fresh revision."""
    old_digest = verify_claim_receipt(old_receipt)
    revision = old_receipt["sealed_revision"] + 1
    new_claim_id = kwargs.pop("claim_id", old_receipt["claim_id"])
    if new_claim_id != old_receipt["claim_id"]:
        raise R21Error("CLAIM_REVISION_INVALID", "a superseding revision keeps the claim id")
    new_receipt = emit_claim_receipt(
        new_acceptance,
        claim_id=new_claim_id,
        subject_digest=kwargs.pop("subject_digest", old_receipt["subject_digest"]),
        scope_digest=kwargs.pop("scope_digest", old_receipt["scope_digest"]),
        oracle_digest=kwargs.pop("oracle_digest", old_receipt["oracle_digest"]),
        plan_digest=kwargs.pop("plan_digest", old_receipt["plan_digest"]),
        claim_ceiling=kwargs.pop("claim_ceiling", old_receipt["claim_ceiling"]),
        **kwargs,
    )
    new_receipt["sealed_revision"] = revision
    new_receipt["previous_receipt_digest"] = old_digest
    return seal(new_receipt)


def verify_claim_chain(old_receipt: dict, new_receipt: dict) -> str:
    old_digest = verify_claim_receipt(old_receipt)
    verify_claim_receipt(new_receipt)
    if new_receipt["sealed_revision"] != old_receipt["sealed_revision"] + 1:
        raise R21Error("CLAIM_REVISION_REQUIRED", "post-seal change needs the next sealed revision")
    if new_receipt.get("previous_receipt_digest") != old_digest:
        raise R21Error("CLAIM_REVISION_REQUIRED", "new revision must link the previous receipt digest")
    if new_receipt["digest"] == old_digest and new_receipt != old_receipt:
        raise R21Error("CLAIM_REVISION_REQUIRED", "changed receipt must have a new digest")
    return new_receipt["digest"]


def verify_claim_document(
    text: str,
    receipts: dict[str, dict] | list[dict],
    *,
    subject_digest: str | None = None,
) -> dict:
    """Validate structured claim markers only; ordinary prose is never blocked."""
    started = time.perf_counter_ns()
    if not isinstance(text, str):
        raise R21Error("DOCUMENT_INVALID", "document text must be a string")
    if isinstance(receipts, list):
        receipt_map = {r.get("claim_id"): r for r in receipts if isinstance(r, dict)}
    elif isinstance(receipts, dict):
        receipt_map = receipts
    else:
        raise R21Error("RECEIPTS_INVALID", "receipts must be a map or list")
    markers = list(_CLAIM_MARKER_RE.finditer(text))
    unbacked = 0
    mismatched = 0
    subject_mismatch = 0
    tampered = 0
    checked = 0
    detail = []
    for match in markers:
        checked += 1
        claim_id, marker_digest = match.group(1), match.group(2)
        receipt = receipt_map.get(claim_id)
        if receipt is None:
            unbacked += 1
            detail.append({"claim_id": claim_id, "issue": "UNBACKED_CLAIM"})
            continue
        try:
            actual = verify_claim_receipt(receipt, expected_subject_digest=subject_digest)
        except R21Error as exc:
            if exc.code == "CLAIM_SUBJECT_MISMATCH":
                subject_mismatch += 1
            elif exc.code in ("CLAIM_TAMPERED", "CLAIM_INVALID"):
                tampered += 1
            else:
                mismatched += 1
            detail.append({"claim_id": claim_id, "issue": exc.code})
            continue
        if actual != marker_digest:
            mismatched += 1
            detail.append({"claim_id": claim_id, "issue": "DIGEST_MISMATCH"})
    validation_time = measured_ms(started)
    ok = not (unbacked or mismatched or subject_mismatch or tampered)
    reason_code = None
    if unbacked:
        reason_code = "CLAIM_UNBACKED"
    elif tampered:
        reason_code = "CLAIM_TAMPERED"
    elif mismatched:
        reason_code = "CLAIM_MISMATCH"
    elif subject_mismatch:
        reason_code = "CLAIM_SUBJECT_MISMATCH"
    return seal({
        "ok": ok,
        "kind": "AES_R21_CLAIM_DOCUMENT_VALIDATION",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "markers_found": len(markers),
        "unbacked_claim_count": unbacked,
        "mismatched_claim_count": mismatched,
        "subject_mismatch_count": subject_mismatch,
        "tampered_claim_count": tampered,
        "reason_code": reason_code,
        "details": detail,
        "metrics": {
            "unbacked_claim_count": unbacked,
            "claim_receipt_validation_time": validation_time,
        },
    })


def validate_claim_validation_receipt(receipt: dict) -> str:
    verify_seal(receipt, code="CLAIM_VALIDATION_TAMPERED")
    if receipt.get("kind") != "AES_R21_CLAIM_DOCUMENT_VALIDATION":
        raise R21Error("CLAIM_VALIDATION_INVALID", "wrong kind")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("CLAIM_VALIDATION_INVALID", "metrics missing")
    for key in ("unbacked_claim_count", "claim_receipt_validation_time"):
        if key not in metrics:
            raise R21Error("CLAIM_VALIDATION_INVALID", f"metric missing: {key}")
    return receipt["digest"]


# --------------------------------------------------------------------------
# WP-03C finding registry set reconciliation
# --------------------------------------------------------------------------

TERMINAL_DISPOSITIONS = frozenset({"FIXED", "DEFERRED_OWNER", "NOT_APPLICABLE", "DUPLICATE"})


def _lane_occurrences(lanes) -> list[dict]:
    occurrences: list[dict] = []
    if isinstance(lanes, dict):
        for lane in sorted(lanes):
            items = lanes[lane]
            if not isinstance(items, (list, tuple)):
                raise R21Error("LANES_INVALID", f"lane {lane} findings must be a list")
            for item in items:
                if isinstance(item, str):
                    occurrences.append({"lane": lane, "id": item})
                elif isinstance(item, dict):
                    fid = require_text(item.get("id"), "finding id", "LANES_INVALID")
                    occurrences.append({
                        "lane": lane,
                        "id": fid,
                        "digest": item.get("digest"),
                        "provenance": item.get("provenance"),
                    })
                else:
                    raise R21Error("LANES_INVALID", "finding entries must be strings or objects")
    elif isinstance(lanes, list):
        for item in lanes:
            if not isinstance(item, dict):
                raise R21Error("LANES_INVALID", "finding entries must be objects")
            fid = require_text(item.get("id"), "finding id", "LANES_INVALID")
            occurrences.append({
                "lane": item.get("lane") or "unknown",
                "id": fid,
                "digest": item.get("digest"),
                "provenance": item.get("provenance"),
            })
    else:
        raise R21Error("LANES_INVALID", "lanes must be a map or list")
    return occurrences


def reconcile_finding_sets(
    lanes,
    rows,
    *,
    register_version: int = 1,
) -> dict:
    """Recompute the union of lane finding IDs and reconcile by set."""
    occurrences = _lane_occurrences(lanes)
    if not isinstance(rows, list):
        raise R21Error("REGISTER_INVALID", "register rows must be a list")
    expected_ids = {o["id"] for o in occurrences}
    by_id: dict[str, list[dict]] = {}
    for occ in occurrences:
        by_id.setdefault(occ["id"], []).append(occ)

    issues: list[dict] = []
    # Duplicate IDs across lanes require explicit provenance unless truly repeated.
    duplicate_lane_ids = []
    for fid, occs in sorted(by_id.items()):
        if len(occs) > 1:
            lanes_set = {o["lane"] for o in occs}
            digests = {o.get("digest") for o in occs}
            truly_repeated = len(digests) == 1 and next(iter(digests)) is not None
            prov = {p for o in occs for p in (o.get("provenance") or [])}
            if not truly_repeated and not lanes_set.issubset(prov):
                duplicate_lane_ids.append(fid)
    if duplicate_lane_ids:
        issues.append({"code": "DUPLICATE_LANE_FINDINGS",
                       "detail": "duplicate IDs lack explicit provenance", "ids": duplicate_lane_ids})

    reg_rows = []
    seen_ids: dict[str, int] = {}
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            issues.append({"code": "REGISTER_ROW_INVALID", "index": idx})
            continue
        fid = row.get("id")
        if not isinstance(fid, str) or not fid.strip():
            issues.append({"code": "REGISTER_ROW_INVALID", "index": idx, "detail": "missing id"})
            continue
        seen_ids[fid] = seen_ids.get(fid, 0) + 1
        reg_rows.append(row)
    duplicate_register_ids = sorted(fid for fid, n in seen_ids.items() if n > 1)
    if duplicate_register_ids:
        issues.append({"code": "DUPLICATE_REGISTER_IDS", "ids": duplicate_register_ids})

    register_ids = {r["id"] for r in reg_rows}
    missing = sorted(expected_ids - register_ids)
    extra = sorted(register_ids - expected_ids)
    if missing:
        issues.append({"code": "MISSING_FINDINGS", "ids": missing})
    if extra:
        issues.append({"code": "EXTRA_FINDINGS", "ids": extra})

    unresolved = []
    proven = 0
    unknown_dispositions = []
    for row in reg_rows:
        fid = row["id"]
        disposition = row.get("disposition")
        if disposition not in TERMINAL_DISPOSITIONS:
            unknown_dispositions.append(fid)
            unresolved.append({"id": fid, "reason": "UNKNOWN_OR_NON_TERMINAL_DISPOSITION"})
            continue
        evidence_digest = row.get("evidence_digest")
        owner_decision = row.get("owner_decision")
        if disposition == "DEFERRED_OWNER":
            proof_ok = isinstance(owner_decision, str) and bool(owner_decision.strip())
        else:
            proof_ok = is_hex64(evidence_digest) or (
                isinstance(owner_decision, str) and bool(owner_decision.strip())
            )
        if not proof_ok:
            unresolved.append({"id": fid, "reason": "MISSING_DISPOSITION_PROOF"})
            continue
        if fid in expected_ids:
            proven += 1
    if unknown_dispositions:
        issues.append({"code": "UNKNOWN_DISPOSITION", "ids": sorted(set(unknown_dispositions))})
    unresolved_ids = sorted({u["id"] for u in unresolved})
    if unresolved_ids:
        issues.append({"code": "UNRESOLVED_FINDINGS", "ids": unresolved_ids})

    denominator = len(expected_ids | register_ids)
    coverage = round(proven / denominator, 4) if denominator else 1.0
    ok = not issues
    return seal({
        "ok": ok,
        "kind": "AES_R21_FINDING_RECONCILIATION",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "register_version": register_version,
        "expected_count": len(expected_ids),
        "register_count": len(register_ids),
        "counts_match": len(expected_ids) == len(register_ids),
        "set_mismatch": bool(missing or extra),
        "missing_findings": missing,
        "extra_findings": extra,
        "duplicate_lane_ids": duplicate_lane_ids,
        "duplicate_register_ids": duplicate_register_ids,
        "unknown_dispositions": sorted(set(unknown_dispositions)),
        "unresolved": unresolved,
        "issues": issues,
        "metrics": {
            "missing_findings": len(missing),
            "unresolved_findings": len(unresolved_ids),
            "disposition_proof_coverage": coverage,
        },
    })


def append_register_version(history: list[dict], new_rows: list[dict]) -> dict:
    """Append an immutable register version; prior version bytes/digests stay fixed."""
    if history is None:
        history = []
    verify_register_history(history)
    prev_digest = history[-1]["digest"] if history else None
    version = (history[-1]["version"] + 1) if history else 1
    record = seal({
        "kind": "AES_R21_FINDING_REGISTER_VERSION",
        "schema_version": 1,
        "version": version,
        "previous_version_digest": prev_digest,
        "rows": copy.deepcopy(new_rows),
    })
    return record


def verify_register_history(history: list[dict]) -> bool:
    if not isinstance(history, list):
        raise R21Error("REGISTER_HISTORY_INVALID", "history must be a list")
    prev_digest = None
    prev_version = 0
    for idx, record in enumerate(history):
        if not isinstance(record, dict) or record.get("kind") != "AES_R21_FINDING_REGISTER_VERSION":
            raise R21Error("REGISTER_HISTORY_INVALID", f"row {idx} has wrong kind")
        verify_seal(record, code="REGISTER_HISTORY_TAMPERED")
        if record.get("version") != prev_version + 1:
            raise R21Error("REGISTER_HISTORY_INVALID", "versions must be strictly append-only")
        if record.get("previous_version_digest") != prev_digest:
            raise R21Error("REGISTER_HISTORY_INVALID", "previous version digest chain broken")
        prev_digest = record["digest"]
        prev_version = record["version"]
    return True


def build_additive_proof_view(
    source_register_path: str | Path,
    proofs_by_id: dict[str, dict],
    out_path: str | Path,
) -> dict:
    """Create an additive view with per-row proof; original bytes stay immutable."""
    src = Path(source_register_path).resolve()
    out = Path(out_path).resolve()
    if src == out:
        raise R21Error("REGISTER_OVERWRITE_REFUSED", "additive view cannot overwrite source register")
    if not src.is_file():
        raise R21Error("FILE_MISSING", f"source register missing: {src}")
    original_bytes = src.read_bytes()
    source_digest = sha256_bytes(original_bytes)
    original = json.loads(original_bytes.decode("utf-8-sig"))
    rows = original.get("findings") if isinstance(original, dict) else original
    if not isinstance(rows, list):
        raise R21Error("REGISTER_INVALID", "source register findings must be a list")
    merged = []
    missing_proofs = []
    for row in rows:
        if not isinstance(row, dict):
            raise R21Error("REGISTER_INVALID", "register row must be an object")
        new_row = copy.deepcopy(row)
        proof = proofs_by_id.get(str(row.get("id")))
        if proof:
            if proof.get("disposition") is not None:
                new_row["disposition"] = require_text(proof["disposition"], "disposition")
            if proof.get("evidence_digest") is not None:
                new_row["evidence_digest"] = require_hex64(
                    proof["evidence_digest"], "evidence_digest")
            if proof.get("owner_decision") is not None:
                new_row["owner_decision"] = require_text(proof["owner_decision"], "owner_decision")
        disposition_ok = new_row.get("disposition") in TERMINAL_DISPOSITIONS
        proof_ok = is_hex64(new_row.get("evidence_digest")) or bool(new_row.get("owner_decision"))
        if not (disposition_ok and proof_ok):
            missing_proofs.append(row.get("id"))
        merged.append(new_row)
    if missing_proofs:
        raise R21Error("DISPOSITION_PROOF_REQUIRED",
                       f"missing additive proof for: {missing_proofs}")
    view = {
        "kind": "AMBP_GAP_REGISTER_ADDITIVE_PROOF_VIEW",
        "schema_version": 1,
        "source_register_path": src.name,
        "source_sha256": source_digest,
        "original_bytes_immutable": True,
        "findings": merged,
    }
    write_json(out, seal(view))
    # Verify the source bytes were not modified by this operation.
    if sha256_bytes(src.read_bytes()) != source_digest:
        raise R21Error("REGISTER_MUTATED", "source register bytes changed during additive view build")
    return {
        "ok": True,
        "view_path": str(out),
        "source_sha256": source_digest,
        "rows": len(merged),
    }


def verify_additive_proof_view(
    source_register_path: str | Path,
    view_path: str | Path,
) -> dict:
    src = Path(source_register_path).resolve()
    view_path = Path(view_path).resolve()
    if not src.is_file() or not view_path.is_file():
        raise R21Error("FILE_MISSING", "source or view register missing")
    source_bytes = src.read_bytes()
    actual_source_digest = sha256_bytes(source_bytes)
    view = read_json(view_path)
    verify_seal(view, code="REGISTER_VIEW_TAMPERED")
    if view.get("kind") != "AMBP_GAP_REGISTER_ADDITIVE_PROOF_VIEW":
        raise R21Error("REGISTER_VIEW_INVALID", "wrong additive view kind")
    if view.get("source_sha256") != actual_source_digest:
        raise R21Error("REGISTER_SOURCE_DRIFT", "source register bytes differ from sealed view")
    original = json.loads(source_bytes.decode("utf-8-sig"))
    original_rows = original.get("findings") if isinstance(original, dict) else original
    view_rows = view.get("findings")
    if not isinstance(original_rows, list) or not isinstance(view_rows, list):
        raise R21Error("REGISTER_VIEW_INVALID", "rows must be lists")
    if len(original_rows) != len(view_rows):
        raise R21Error("REGISTER_VIEW_INVALID", "row count differs from original")
    allowed_added = {"disposition", "evidence_digest", "owner_decision"}
    for old, new in zip(original_rows, view_rows):
        base = {k: v for k, v in new.items() if k not in allowed_added}
        if base != old:
            raise R21Error("REGISTER_VIEW_INVALID", "original row fields were altered")
    return {
        "ok": True,
        "source_sha256": actual_source_digest,
        "rows": len(view_rows),
        "original_bytes_unchanged": True,
    }


# --------------------------------------------------------------------------
# WP-04E governance execution receipts / loop step
# --------------------------------------------------------------------------

_LOOP_TERMINAL = "DONE"


def _loop_nodes(state: dict) -> list[dict]:
    if not isinstance(state, dict) or not isinstance(state.get("nodes"), list):
        raise R21Error("LOOP_STATE_INVALID", "state must contain nodes[]")
    nodes = state["nodes"]
    ids = set()
    for node in nodes:
        if not isinstance(node, dict):
            raise R21Error("LOOP_STATE_INVALID", "node must be an object")
        nid = require_text(node.get("id"), "node id", "LOOP_STATE_INVALID")
        if nid in ids:
            raise R21Error("LOOP_STATE_INVALID", f"duplicate node id {nid}")
        ids.add(nid)
    for node in nodes:
        for dep in node.get("depends_on") or []:
            if dep not in ids:
                raise R21Error("LOOP_STATE_INVALID", f"unknown dependency {dep}")
    return nodes


def loop_step_next(state: dict) -> dict:
    nodes = _loop_nodes(state)
    done = {n["id"] for n in nodes if n.get("status") == _LOOP_TERMINAL}
    ready = []
    for node in nodes:
        if node.get("status") == _LOOP_TERMINAL:
            continue
        deps = list(node.get("depends_on") or [])
        if all(d in done for d in deps):
            ready.append(node)
    ready.sort(key=lambda n: str(n["id"]))
    if not ready:
        return seal({
            "ok": False,
            "kind": "AES_R21_LOOP_STEP_NEXT",
            "error_code": "NODE_NOT_READY",
            "reason": "no READY node remains",
            "ready_ids": [],
            "digest_anchor": canonical_digest(state),
        })
    node = ready[0]
    return seal({
        "ok": True,
        "kind": "AES_R21_LOOP_STEP_NEXT",
        "node_id": node["id"],
        "command": node.get("command"),
        "required_artifact": node.get("required_artifact"),
        "ready_ids": [n["id"] for n in ready],
        "digest_anchor": canonical_digest(state),
    })


def _verify_verifier_receipt(verifier) -> str:
    if not isinstance(verifier, dict):
        raise R21Error("VERIFIER_FAILED", "verifier receipt must be an object; string DONE is rejected")
    if verifier.get("verdict") != "PASS":
        raise R21Error("VERIFIER_FAILED", "verifier verdict must be PASS")
    require_text(verifier.get("verifier"), "verifier", "VERIFIER_FAILED")
    claimed = verifier.get("receipt_digest")
    if not is_hex64(claimed):
        raise R21Error("VERIFIER_FAILED", "verifier receipt_digest missing")
    body = {k: v for k, v in verifier.items() if k != "receipt_digest"}
    if canonical_digest(body) != claimed:
        raise R21Error("VERIFIER_FAILED", "verifier receipt digest does not verify")
    return claimed


def make_verifier_receipt(verifier: str, *, verdict: str = "PASS", detail: dict | None = None) -> dict:
    body = {
        "kind": "AES_R21_VERIFIER_RECEIPT",
        "schema_version": 1,
        "verifier": verifier,
        "verdict": verdict,
        "detail": detail or {},
        "checked_at": utcnow(),
    }
    body["receipt_digest"] = canonical_digest(body)
    return body


def loop_step_advance(
    root: str | Path,
    state: dict,
    node_id: str,
    *,
    artifact_rel: str,
    verifier: dict,
    evidence_ref: str,
    tool_version: str = "aes-r21",
) -> dict:
    """Advance exactly one bounded node; rejects string-only DONE and tamper."""
    root = Path(root).resolve()
    nodes = _loop_nodes(state)
    node = next((n for n in nodes if n["id"] == node_id), None)
    if node is None:
        raise R21Error("NODE_NOT_READY", f"unknown node {node_id}")
    done = {n["id"] for n in nodes if n.get("status") == _LOOP_TERMINAL}
    if not all(d in done for d in (node.get("depends_on") or [])):
        return {"ok": False, "error_code": "NODE_NOT_READY", "node_id": node_id}
    try:
        artifact_path = resolve_under(root, artifact_rel, name="artifact")
    except R21Error as exc:
        return {"ok": False, "error_code": exc.code, "node_id": node_id, "detail": exc.message}
    if not artifact_path.is_file() or artifact_path.stat().st_size == 0:
        return {"ok": False, "error_code": "ARTIFACT_MISSING",
                "node_id": node_id, "detail": "artifact absent or empty"}
    actual_digest = sha256_file(artifact_path)
    expected_digest = node.get("artifact_expected_digest") or (
        (state.get("artifact_expected_digests") or {}).get(node_id)
    )
    prior_digest = node.get("artifact_digest")
    if expected_digest and actual_digest != expected_digest:
        return {"ok": False, "error_code": "ARTIFACT_TAMPERED",
                "node_id": node_id, "detail": "artifact digest differs from expected"}
    if prior_digest and actual_digest != prior_digest:
        return {"ok": False, "error_code": "ARTIFACT_TAMPERED",
                "node_id": node_id, "detail": "artifact changed since previous verification"}
    try:
        verifier_digest = _verify_verifier_receipt(verifier)
    except R21Error as exc:
        return {"ok": False, "error_code": exc.code, "node_id": node_id, "detail": exc.message}
    try:
        evidence_path = resolve_under(root, evidence_ref, name="evidence_ref")
    except R21Error as exc:
        return {"ok": False, "error_code": exc.code, "node_id": node_id, "detail": exc.message}
    if not evidence_path.is_file() or evidence_path.stat().st_size == 0:
        return {"ok": False, "error_code": "EVIDENCE_REQUIRED",
                "node_id": node_id, "detail": "evidence ref does not resolve to a real file"}
    evidence_digest = sha256_file(evidence_path)
    node["status"] = _LOOP_TERMINAL
    node["completed_by"] = tool_version
    node["tool_version"] = tool_version
    node["artifact_digest"] = actual_digest
    node["artifact_path"] = artifact_path.relative_to(root).as_posix()
    node["verifier_receipt_digest"] = verifier_digest
    node["evidence_ref"] = evidence_path.relative_to(root).as_posix()
    node["evidence_digest"] = evidence_digest
    node["completed_at"] = utcnow()
    state["manual_commands"] = int(state.get("manual_commands") or 0) + 1
    state.setdefault("history", []).append({
        "node_id": node_id,
        "artifact_digest": actual_digest,
        "verifier_receipt_digest": verifier_digest,
        "evidence_digest": evidence_digest,
        "tool_version": tool_version,
    })
    return seal({
        "ok": True,
        "kind": "AES_R21_LOOP_STEP_ADVANCE",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "node_id": node_id,
        "artifact_digest": actual_digest,
        "verifier_receipt_digest": verifier_digest,
        "evidence_digest": evidence_digest,
        "state_after_digest": canonical_digest(state),
    })


def loop_step_command(
    root: str | Path,
    state_path: str | Path,
    *,
    node_id: str | None = None,
    artifact_rel: str | None = None,
    verifier: dict | None = None,
    evidence_ref: str | None = None,
    tool_version: str = "aes-r21",
) -> dict:
    """The single command path: one invocation completes at most one bounded step."""
    root = Path(root).resolve()
    sp = resolve_under(root, str(Path(state_path).as_posix()) if not Path(state_path).is_absolute()
                       else str(Path(state_path).relative_to(root).as_posix()), name="state")
    state = read_json(sp)
    if node_id is None:
        return loop_step_next(state)
    result = loop_step_advance(
        root, state, node_id, artifact_rel=artifact_rel or "",
        verifier=verifier or {}, evidence_ref=evidence_ref or "", tool_version=tool_version,
    )
    if result.get("ok"):
        write_json(sp, state)
    return result


def verify_done_node(root: str | Path, state: dict, node_id: str) -> dict:
    """A DONE node must resolve to real artifact digest, verifier PASS and evidence."""
    root = Path(root).resolve()
    nodes = _loop_nodes(state)
    node = next((n for n in nodes if n["id"] == node_id), None)
    if node is None:
        raise R21Error("NODE_NOT_READY", f"unknown node {node_id}")
    if node.get("status") != _LOOP_TERMINAL:
        return {"ok": False, "reason": "NOT_DONE"}
    if not is_hex64(node.get("artifact_digest")):
        return {"ok": False, "reason": "STRING_ONLY_DONE_REJECTED"}
    if not is_hex64(node.get("verifier_receipt_digest")):
        return {"ok": False, "reason": "MISSING_VERIFIER_PASS"}
    if not node.get("evidence_ref"):
        return {"ok": False, "reason": "MISSING_EVIDENCE_NODE"}
    artifact = resolve_under(root, node.get("artifact_path") or "", name="artifact")
    if not artifact.is_file() or artifact.stat().st_size == 0:
        return {"ok": False, "reason": "ARTIFACT_MISSING"}
    if sha256_file(artifact) != node["artifact_digest"]:
        return {"ok": False, "reason": "ARTIFACT_TAMPERED"}
    evidence = resolve_under(root, node["evidence_ref"], name="evidence_ref")
    if not evidence.is_file() or sha256_file(evidence) != node.get("evidence_digest"):
        return {"ok": False, "reason": "EVIDENCE_UNRESOLVED"}
    return {"ok": True, "artifact_digest": node["artifact_digest"]}


def closeout_governance_report(
    state: dict,
    *,
    root: str | Path | None = None,
    required_node_ids: list[str] | None = None,
    declared_skipped: dict[str, str] | None = None,
    orchestrate_executed: bool = True,
) -> dict:
    """Recompute closeout governance fields from state/receipts."""
    nodes = _loop_nodes(state)
    required = list(required_node_ids) if required_node_ids is not None else [n["id"] for n in nodes]
    declared_skipped = declared_skipped or {}
    node_by_id = {n["id"]: n for n in nodes}
    labels: dict[str, str] = {}
    executed = []
    skipped = []
    not_run = []
    for nid in required:
        node = node_by_id.get(nid)
        verified = False
        if node is not None and node.get("status") == _LOOP_TERMINAL:
            if root is not None:
                verified = bool(verify_done_node(root, state, nid).get("ok"))
            else:
                verified = bool(is_hex64(node.get("artifact_digest"))
                                and is_hex64(node.get("verifier_receipt_digest"))
                                and node.get("evidence_ref"))
        if verified:
            labels[nid] = "EXECUTED"
            executed.append(nid)
        elif nid in declared_skipped:
            labels[nid] = "SKIPPED"
            skipped.append(nid)
        else:
            labels[nid] = "NOT_RUN"
            not_run.append(nid)
    total = len(required)
    manual_commands = state.get("manual_commands")
    if isinstance(manual_commands, bool) or not isinstance(manual_commands, int):
        manual_commands = None
    gov_rate = round(len(executed) / total, 4) if total else None
    completed_per_cmd = (
        round(len(executed) / manual_commands, 4)
        if manual_commands and manual_commands > 0 else None
    )
    skipped_rate = round(len(skipped) / total, 4) if total else None
    compliant = (
        bool(orchestrate_executed)
        and not not_run
        and gov_rate == 1.0
    )
    report = seal({
        "ok": True,
        "kind": "AES_R21_CLOSEOUT_GOVERNANCE",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "governance_status": (
            "GOVERNANCE_EXECUTED" if compliant
            else ("GOVERNANCE_NOT_RUN_DECLARED" if not orchestrate_executed else "GOVERNANCE_INCOMPLETE")
        ),
        "compliant": compliant,
        "orchestrate_executed": bool(orchestrate_executed),
        "labels": labels,
        "executed": executed,
        "skipped": skipped,
        "not_run": not_run,
        "declared_skipped": dict(declared_skipped),
        "manual_commands": manual_commands,
        "metrics": {
            "governance_execution_rate": gov_rate,
            "completed_steps_per_manual_command": completed_per_cmd,
            "declared_skipped_rate": skipped_rate,
        },
    })
    return report


def validate_record_result(record: dict, *, root: str | Path | None = None) -> dict:
    """Shared record-result gate: decision_id + artifact manifest + verifier PASS."""
    if not isinstance(record, dict):
        return {"ok": False, "error_code": "RECORD_RESULT_INVALID",
                "detail": "record must be an object"}
    decision_id = record.get("decision_id")
    if isinstance(decision_id, dict):
        try:
            verify_seal(decision_id, code="DECISION_ID_TAMPERED")
            decision_id = decision_id.get("digest")
        except R21Error as exc:
            return {"ok": False, "error_code": "DECISION_ID_INVALID", "detail": exc.message}
    if not is_hex64(decision_id):
        return {"ok": False, "error_code": "DECISION_ID_REQUIRED",
                "detail": "record-result requires a 64-hex decision_id"}
    manifest = record.get("artifact_manifest")
    if not isinstance(manifest, dict) or not manifest:
        return {"ok": False, "error_code": "ARTIFACT_MANIFEST_REQUIRED",
                "detail": "artifact_manifest must map artifact path -> sha256"}
    root_path = Path(root).resolve() if root is not None else None
    for rel, digest in manifest.items():
        if not is_hex64(digest):
            return {"ok": False, "error_code": "ARTIFACT_MANIFEST_INVALID",
                    "detail": f"artifact digest malformed for {rel!r}"}
        if root_path is not None:
            try:
                target = resolve_under(root_path, rel, name="artifact manifest path")
            except R21Error as exc:
                return {"ok": False, "error_code": exc.code, "detail": exc.message}
            if not target.is_file() or target.stat().st_size == 0:
                return {"ok": False, "error_code": "ARTIFACT_MISSING",
                        "detail": f"artifact missing or empty: {rel}"}
            if sha256_file(target) != digest:
                return {"ok": False, "error_code": "ARTIFACT_TAMPERED",
                        "detail": f"artifact digest mismatch: {rel}"}
    try:
        verifier_digest = _verify_verifier_receipt(record.get("verifier"))
    except R21Error as exc:
        return {"ok": False, "error_code": exc.code, "detail": exc.message}
    return seal({
        "ok": True,
        "kind": "AES_R21_RECORD_RESULT_WRAPPER",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "decision_id": decision_id,
        "artifact_manifest_digest": canonical_digest(manifest),
        "verifier_receipt_digest": verifier_digest,
        "state_transition_allowed": True,
    })


def wrapper_record_result(record: dict, *, root: str | Path | None = None) -> dict:
    """The only wrapper that may authorize recording a node result (no bypass)."""
    return validate_record_result(record, root=root)


def _ckrs_cli_path(ckrs_root: str | Path) -> Path:
    root = Path(ckrs_root).resolve()
    for cand in (root / "scripts" / "ckrs.py", root / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"):
        if cand.is_file():
            return cand
    raise R21Error("CKRS_CLI_MISSING", f"CKRS CLI not found under {root}")


def _run_ckrs(ckrs_root: str | Path, args: list[str], *, cwd: str | Path | None = None,
              runner=None) -> dict:
    cli = _ckrs_cli_path(ckrs_root)
    argv = [sys.executable, "-B", str(cli), *args]
    run = runner or subprocess.run
    try:
        proc = run(argv, cwd=str(cwd or cli.parent.parent), capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=45)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "exit_code": None, "error": f"{type(exc).__name__}: {exc}"}
    try:
        body = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        body = None
        parse_error = str(exc)
    else:
        parse_error = None
    return {
        "ok": getattr(proc, "returncode", None) == 0 and isinstance(body, dict)
        and body.get("ok") is True,
        "exit_code": getattr(proc, "returncode", None),
        "body": body,
        "parse_error": parse_error,
        "stderr_tail": str(getattr(proc, "stderr", ""))[-400:],
    }


def ckrs_jit_init(ckrs_root: str | Path, brief_path: str | Path, out_dir: str | Path,
                  *, runner=None) -> dict:
    return _run_ckrs(ckrs_root, ["jit-init", "--brief-file", str(brief_path),
                                 "--out", str(out_dir)], runner=runner)


def _reject_empty_json_document(path: Path, label: str) -> None:
    data = path.read_bytes()
    if not data.strip():
        raise R21Error("ARTIFACT_MISSING", f"{label} is empty")
    if path.suffix.lower() == ".json":
        try:
            parsed = json.loads(data.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise R21Error("ARTIFACT_INVALID", f"{label} malformed JSON: {exc}") from exc
        if not isinstance(parsed, (dict, list)) or len(parsed) == 0:
            raise R21Error("ARTIFACT_EMPTY_JSON",
                           f"{label} must be a non-empty JSON object/array, not a bare string/empty")


def ckrs_jit_advance_wrapper(
    ckrs_root: str | Path,
    state_dir: str | Path,
    node_id: str,
    *,
    artifact_rel: str,
    evidence_ref: str,
    runner=None,
) -> dict:
    """Wrapper that validates canonical artifact/evidence then really calls CKRS jit-advance."""
    root = Path(state_dir).resolve()
    state_file = root / "jit-state.json"
    if not state_file.is_file():
        return {"ok": False, "error_code": "JIT_STATE_MISSING", "side_effects": 0}
    try:
        art_rel = safe_relative(artifact_rel, "artifact")
        art_path = resolve_under(root, art_rel, name="artifact")
        if not art_path.is_file():
            raise R21Error("ARTIFACT_MISSING", "artifact missing")
        _reject_empty_json_document(art_path, "artifact")
        ev_rel = safe_relative(evidence_ref, "evidence_ref")
        ev_path = resolve_under(root, ev_rel, name="evidence_ref")
        if not ev_path.is_file():
            raise R21Error("EVIDENCE_REQUIRED", "evidence node must resolve to a file")
        _reject_empty_json_document(ev_path, "evidence")
    except R21Error as exc:
        return {"ok": False, "error_code": exc.code, "detail": exc.message, "side_effects": 0}
    if not is_hex64(sha256_file(art_path)) or not is_hex64(sha256_file(ev_path)):
        return {"ok": False, "error_code": "DIGEST_INVALID", "side_effects": 0}
    result = _run_ckrs(
        ckrs_root,
        ["jit-advance", "--state-file", str(state_file), "--node", node_id,
         "--status", "DONE", "--artifact", art_rel, "--evidence-ref", ev_rel],
        cwd=root, runner=runner,
    )
    if not result["ok"]:
        return {
            "ok": False,
            "kind": "AES_R21_JIT_ADVANCE_WRAPPER_RECEIPT",
            "error_code": "CKRS_JIT_ADVANCE_FAILED",
            "exit_code": result.get("exit_code"),
            "stderr_tail": result.get("stderr_tail"),
            "side_effects": 0,
        }
    return seal({
        "ok": True,
        "kind": "AES_R21_JIT_ADVANCE_WRAPPER_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "node_id": node_id,
        "artifact_rel": art_rel,
        "artifact_digest": sha256_file(art_path),
        "evidence_ref": ev_rel,
        "evidence_digest": sha256_file(ev_path),
        "ckrs_exit_code": result["exit_code"],
        "ckrs_state_sha256": sha256_file(state_file),
    })


def validate_closeout_governance_report(report: dict) -> str:
    verify_seal(report, code="CLOSEOUT_REPORT_TAMPERED")
    if report.get("kind") != "AES_R21_CLOSEOUT_GOVERNANCE":
        raise R21Error("CLOSEOUT_REPORT_INVALID", "wrong kind")
    metrics = report.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("CLOSEOUT_REPORT_INVALID", "metrics missing")
    for key in ("governance_execution_rate", "completed_steps_per_manual_command",
                "declared_skipped_rate"):
        if key not in metrics:
            raise R21Error("CLOSEOUT_REPORT_INVALID", f"metric missing: {key}")
    return report["digest"]


# --------------------------------------------------------------------------
# WP-05A three-site release and legacy verification matrix
# --------------------------------------------------------------------------

LEGACY_DEFECT_MEMBERS = (
    ("scope_case", "scope 大小寫"),
    ("route_m1_m2", "route M1/M2"),
    ("bind_goal_import_native_serial", "bind-goal/import-native 串跑"),
    ("binding_v1_lf", "binding_v1 LF"),
    ("loop_anchor_shipped_bytes", "loop anchor equals shipped bytes"),
    ("task_id_binding", "task_id binding"),
)
POST_CLOSEOUT_MEMBER = ("post_closeout_install_readback", "post-closeout install/readback")
MATRIX_MEMBERS = LEGACY_DEFECT_MEMBERS + (POST_CLOSEOUT_MEMBER,)
LEGACY_MEMBER_IDS = tuple(m[0] for m in LEGACY_DEFECT_MEMBERS)
ALL_MEMBER_IDS = tuple(m[0] for m in MATRIX_MEMBERS)
SITE_NAMES = ("PC", "Hermes", "VM-Muse")


def build_site_matrix_plan() -> dict:
    plan = seal({
        "kind": "AES_R21_SITE_MATRIX_PLAN",
        "schema_version": 1,
        "members": [{"id": mid, "title": title} for mid, title in MATRIX_MEMBERS],
        "legacy_defect_ids": list(LEGACY_MEMBER_IDS),
        "sites": list(SITE_NAMES),
        "claim_ceiling": CLAIM_CEILING,
    })
    return plan


def record_site_receipt(
    site: str,
    *,
    host: str,
    commit: str,
    tree: str,
    version: str,
    date: str,
    results: dict,
) -> dict:
    """Record one reachable site's full matrix result with identity fields."""
    require_text(site, "site")
    for name, value in (("host", host), ("commit", commit), ("tree", tree),
                        ("version", version), ("date", date)):
        require_text(value, name, "SITE_METADATA_REQUIRED")
    if not isinstance(results, dict):
        raise R21Error("MATRIX_RESULTS_INVALID", "results must be a map")
    members = []
    passed = 0
    for mid in ALL_MEMBER_IDS:
        entry = results.get(mid)
        if not isinstance(entry, dict):
            status = "MISSING"
            members.append({"id": mid, "status": status, "receipt_digest": None})
            continue
        status = entry.get("status")
        receipt_digest = entry.get("receipt_digest")
        if status == "PASS":
            if not is_hex64(receipt_digest):
                raise R21Error("DEDICATED_RECEIPT_REQUIRED",
                               f"PASS member {mid} needs a 64-hex dedicated receipt digest")
            passed += 1
        elif status not in ("FAIL", "NOT_VERIFIED", "SKIPPED"):
            raise R21Error("MATRIX_RESULTS_INVALID", f"unknown member status for {mid}")
        members.append({
            "id": mid,
            "status": status,
            "receipt_digest": receipt_digest if is_hex64(receipt_digest) else None,
            "evidence": entry.get("evidence"),
        })
    total = len(ALL_MEMBER_IDS)
    rate = round(passed / total, 4)
    failed = [m["id"] for m in members if m["status"] != "PASS"]
    site_status = "VERIFIED" if not failed else "FAILED"
    return seal({
        "ok": site_status == "VERIFIED",
        "kind": "AES_R21_SITE_MATRIX_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "site": site,
        "host": host,
        "commit": commit,
        "tree": tree,
        "version": version,
        "date": date,
        "status": site_status,
        "members": members,
        "failed_members": failed,
        "metrics": {
            "matrix_pass_rate": rate,
            "legacy_defects_verified": sum(
                1 for m in members if m["id"] in LEGACY_MEMBER_IDS and m["status"] == "PASS"
                and is_hex64(m.get("receipt_digest"))
            ),
        },
    })


def mark_site_unreachable(site: str, *, reason: str) -> dict:
    require_text(site, "site")
    require_text(reason, "reason")
    return seal({
        "ok": True,
        "kind": "AES_R21_SITE_MATRIX_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "site": site,
        "status": "NOT_VERIFIED",
        "reason": reason,
        "host": None,
        "commit": None,
        "tree": None,
        "version": None,
        "date": None,
        "inferred_from_memory": False,
        "members": [],
        "metrics": {"matrix_pass_rate": None},
    })


def rollback_dry_run(
    *,
    site: str,
    from_version: str,
    to_version: str = "1.0.0",
    steps: list[str] | None = None,
) -> dict:
    require_text(site, "site")
    require_text(from_version, "from_version")
    require_text(to_version, "to_version")
    steps = list(steps or [
        f"quiesce writers on {site}",
        f"verify LKG {to_version} artifact digests",
        f"restore {to_version} at {site}",
        "readback version/tree/profile",
    ])
    return seal({
        "ok": True,
        "kind": "AES_R21_ROLLBACK_DRY_RUN_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "site": site,
        "from_version": from_version,
        "to_version": to_version,
        "lkg": True,
        "dry_run": True,
        "executed": False,
        "steps": steps,
        "date": utcnow(),
    })


def vm_muse_preflight(
    *,
    reachable: bool,
    version: str | None = None,
    lkg_version: str | None = None,
    rollback_rehearsal: dict | None = None,
    probe_source: str = "LIVE_PROBE",
) -> dict:
    """VM Muse must be proven reachable with LKG rollback before upgrade."""
    if probe_source != "LIVE_PROBE":
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "NOT_VERIFIED", "upgrade_allowed": False,
            "reason": "NOT_INFERRED_FROM_MEMORY_OR_OLD_BASELINE",
        })
    if not reachable:
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "NOT_VERIFIED", "upgrade_allowed": False,
            "reason": "VM_UNREACHABLE",
        })
    if not isinstance(version, str) or not version.strip():
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "NOT_VERIFIED", "upgrade_allowed": False,
            "reason": "VERSION_NOT_PROVEN",
        })
    if lkg_version != "1.0.0":
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "REACHABLE_LKG_NOT_PROVEN", "upgrade_allowed": False,
            "reason": "LKG_1_0_0_NOT_PROVEN",
        })
    if not isinstance(rollback_rehearsal, dict, ):
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "REACHABLE_ROLLBACK_NOT_REHEARSED", "upgrade_allowed": False,
            "reason": "ROLLBACK_DRY_RUN_REQUIRED",
        })
    try:
        verify_seal(rollback_rehearsal, code="ROLLBACK_RECEIPT_TAMPERED")
    except R21Error as exc:
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "ROLLBACK_RECEIPT_INVALID", "upgrade_allowed": False,
            "reason": exc.code,
        })
    if rollback_rehearsal.get("to_version") != "1.0.0" or rollback_rehearsal.get("dry_run") is not True:
        return seal({
            "ok": False, "kind": "AES_R21_VM_PREFLIGHT",
            "status": "ROLLBACK_RECEIPT_INVALID", "upgrade_allowed": False,
            "reason": "ROLLBACK_TARGET_OR_MODE_INVALID",
        })
    return seal({
        "ok": True,
        "kind": "AES_R21_VM_PREFLIGHT",
        "status": "VERIFIED_REACHABLE",
        "upgrade_allowed": True,
        "reachable": True,
        "version": version,
        "lkg_version": lkg_version,
        "rollback_receipt_digest": rollback_rehearsal["digest"],
    })


def detect_hidden_failure(
    baseline_failures: dict,
    candidate_failures: dict,
    *,
    version_bumped: bool,
    candidate_claimed_pass: bool,
) -> dict:
    """An identical failing test cannot be hidden by a version bump."""
    if not isinstance(baseline_failures, dict) or not isinstance(candidate_failures, dict):
        raise R21Error("FAILURE_SET_INVALID", "failure sets must be maps test_id -> fingerprint")
    hidden = []
    for test_id, fingerprint in baseline_failures.items():
        if test_id in candidate_failures and candidate_failures[test_id] == fingerprint:
            hidden.append(test_id)
    hidden.sort()
    blocked = bool(hidden) and (candidate_claimed_pass or version_bumped)
    return seal({
        "ok": not blocked,
        "kind": "AES_R21_VERSION_BUMP_FAILURE_GATE",
        "error_code": "IDENTICAL_FAILING_TEST_HIDDEN_BY_VERSION_BUMP" if blocked else None,
        "hidden_failures": hidden if blocked else [],
        "identical_failures": hidden,
        "version_bumped": bool(version_bumped),
        "candidate_claimed_pass": bool(candidate_claimed_pass),
        "claim_ceiling": CLAIM_CEILING,
    })


def compile_site_matrix_release(site_receipts: list[dict]) -> dict:
    if not isinstance(site_receipts, list) or not site_receipts:
        raise R21Error("SITE_RECEIPTS_REQUIRED", "at least one site receipt is required")
    by_site: dict[str, dict] = {}
    legacy_dedicated = set()
    for receipt in site_receipts:
        verify_seal(receipt, code="SITE_RECEIPT_TAMPERED")
        if receipt.get("kind") != "AES_R21_SITE_MATRIX_RECEIPT":
            raise R21Error("SITE_RECEIPT_INVALID", "wrong kind")
        site = receipt.get("site")
        require_text(site, "site")
        by_site[site] = receipt
        if receipt.get("status") == "VERIFIED":
            for member in receipt.get("members", []):
                if (member.get("id") in LEGACY_MEMBER_IDS and member.get("status") == "PASS"
                        and is_hex64(member.get("receipt_digest"))):
                    legacy_dedicated.add(member["id"])
    rates = {}
    for site, receipt in sorted(by_site.items()):
        rates[site] = receipt.get("metrics", {}).get("matrix_pass_rate")
    all_verified = all(r.get("status") == "VERIFIED" for r in site_receipts
                       if r.get("status") != "NOT_VERIFIED")
    return seal({
        "ok": all_verified,
        "kind": "AES_R21_THREE_SITE_MATRIX_RELEASE",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "site_statuses": {site: r.get("status") for site, r in sorted(by_site.items())},
        "site_receipt_digests": {site: r["digest"] for site, r in sorted(by_site.items())},
        "not_verified_sites": sorted(s for s, r in by_site.items() if r.get("status") == "NOT_VERIFIED"),
        "metrics": {
            "matrix_pass_rate_by_site": rates,
            "legacy_defects_with_dedicated_receipt": len(legacy_dedicated),
        },
    })


# --------------------------------------------------------------------------
# WP-07A safe hygiene index
# --------------------------------------------------------------------------

HYGIENE_CLASSES = ("TRACKED", "PROTECTED", "EVIDENCE", "ACTIVE", "REGENERABLE", "OTHER")


def _digest_or_compute(root: Path | None, entry: dict, rel: str) -> str:
    digest = entry.get("sha256")
    if is_hex64(digest):
        return digest
    if root is not None:
        p = resolve_under(root, rel, name="hygiene path")
        if p.is_file():
            return sha256_file(p)
    raise R21Error("HYGIENE_INDEX_INVALID", f"entry {rel} lacks sha256")


def build_hygiene_index(
    *,
    files: list[dict] | None = None,
    root: str | Path | None = None,
    tracked: list[str] | None = None,
    protected: list[str] | None = None,
    evidence: list[str] | None = None,
    pinned: list[str] | None = None,
    active: list[str] | None = None,
    active_writers: int = 0,
) -> dict:
    """Build a classified workspace/ZIP inventory with duplicate report."""
    root_path = Path(root).resolve() if root is not None else None
    tracked_set = {safe_relative(p) for p in (tracked or [])}
    protected_set = {safe_relative(p) for p in (protected or [])}
    evidence_set = {safe_relative(p) for p in (evidence or [])}
    pinned_set = {safe_relative(p) for p in (pinned or [])}
    active_set = {safe_relative(p) for p in (active or [])}
    if not isinstance(active_writers, int) or isinstance(active_writers, bool) or active_writers < 0:
        raise R21Error("HYGIENE_INDEX_INVALID", "active_writers must be a non-negative integer")
    entries: list[dict] = []
    if files is None:
        if root_path is None:
            raise R21Error("HYGIENE_INDEX_INVALID", "files or root is required")
        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames[:] = sorted(d for d in dirnames if d not in (".git", "__pycache__"))
            for name in sorted(filenames):
                path = Path(dirpath) / name
                if path.is_symlink() or not path.is_file():
                    continue
                rel = path.relative_to(root_path).as_posix()
                entries.append({
                    "path": rel,
                    "bytes": path.stat().st_size,
                    "sha256": sha256_file(path),
                    "zip": rel.lower().endswith(".zip"),
                })
    else:
        for item in files:
            if not isinstance(item, dict):
                raise R21Error("HYGIENE_INDEX_INVALID", "file entry must be an object")
            rel = safe_relative(item.get("path"), "file path")
            digest = _digest_or_compute(root_path, item, rel)
            size = item.get("bytes")
            if size is None:
                if root_path is not None:
                    p = resolve_under(root_path, rel)
                    size = p.stat().st_size if p.is_file() else 0
                else:
                    size = 0
            if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                raise R21Error("HYGIENE_INDEX_INVALID", f"bad size for {rel}")
            entries.append({
                "path": rel,
                "bytes": size,
                "sha256": digest,
                "zip": bool(item.get("zip", rel.lower().endswith(".zip"))),
                "duplicate_of": item.get("duplicate_of"),
                "regeneration_command": item.get("regeneration_command"),
                "active_writer": bool(item.get("active_writer", False)),
            })
    # duplicate report on content hash
    by_hash: dict[str, list[dict]] = {}
    for entry in entries:
        by_hash.setdefault(entry["sha256"], []).append(entry)
    duplicate_report = []
    for digest in sorted(by_hash):
        group = sorted(by_hash[digest], key=lambda e: e["path"])
        if len(group) <= 1:
            continue
        # Prefer keeping tracked/protected/evidence as canonical copy.
        def keep_rank(e):
            rel = e["path"]
            if rel in tracked_set:
                return (0, rel)
            if rel in protected_set or rel in pinned_set or rel in evidence_set:
                return (1, rel)
            return (2, rel)
        ranked = sorted(group, key=keep_rank)
        kept = ranked[0]["path"]
        for e in ranked[1:]:
            if not e.get("duplicate_of"):
                e["duplicate_of"] = kept
        duplicate_report.append({
            "sha256": digest,
            "paths": [e["path"] for e in ranked],
            "kept": kept,
            "copies": [e["path"] for e in ranked[1:]],
        })
    # classify
    for entry in entries:
        rel = entry["path"]
        if rel in pinned_set:
            entry["class"] = "PROTECTED"
            entry["pinned"] = True
        elif rel in tracked_set:
            entry["class"] = "TRACKED"
            entry["pinned"] = rel in pinned_set
        elif rel in evidence_set or is_evidence_path(rel):
            entry["class"] = "EVIDENCE"
            entry["pinned"] = rel in pinned_set
        elif rel in protected_set:
            entry["class"] = "PROTECTED"
            entry["pinned"] = rel in pinned_set
        elif rel in active_set or entry.get("active_writer"):
            entry["class"] = "ACTIVE"
            entry["pinned"] = False
        elif entry.get("duplicate_of") and entry.get("regeneration_command"):
            entry["class"] = "REGENERABLE"
            entry["pinned"] = False
        else:
            entry["class"] = "OTHER"
            entry["pinned"] = False
    zip_counts = {cls: 0 for cls in HYGIENE_CLASSES}
    for entry in entries:
        if entry.get("zip"):
            zip_counts[entry["class"]] += 1
    index = seal({
        "kind": "AES_R21_HYGIENE_INDEX",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "active_writers": active_writers,
        "entries": sorted(entries, key=lambda e: e["path"]),
        "duplicate_report": duplicate_report,
        "zip_count_by_class": zip_counts,
        "classes": list(HYGIENE_CLASSES),
    })
    return index


def hygiene_dry_run(index: dict) -> dict:
    """Dry-run delete list must contain zero tracked/protected/evidence/pinned paths."""
    verify_seal(index, code="HYGIENE_INDEX_TAMPERED")
    if index.get("kind") != "AES_R21_HYGIENE_INDEX":
        raise R21Error("HYGIENE_INDEX_INVALID", "wrong kind")
    candidates = []
    refused = []
    invariant_violations = []
    for entry in index.get("entries", []):
        rel = entry.get("path")
        cls = entry.get("class")
        if cls in ("TRACKED", "PROTECTED", "EVIDENCE", "ACTIVE", "OTHER"):
            if cls == "REGENERABLE":
                pass
            continue
        # cls == REGENERABLE
        if entry.get("pinned") or entry.get("class") in ("TRACKED", "PROTECTED", "EVIDENCE"):
            invariant_violations.append(rel)
            refused.append({"path": rel, "reason": "PROTECTED_CLASS"})
            continue
        if not entry.get("duplicate_of"):
            refused.append({"path": rel, "reason": "NOT_A_DUPLICATE_COPY"})
            continue
        if not is_hex64(entry.get("sha256")):
            refused.append({"path": rel, "reason": "MISSING_HASH"})
            continue
        if not (isinstance(entry.get("regeneration_command"), str)
                and entry["regeneration_command"].strip()):
            refused.append({"path": rel, "reason": "MISSING_REGEN_COMMAND"})
            continue
        if entry.get("active_writer") or int(index.get("active_writers") or 0) != 0:
            refused.append({"path": rel, "reason": "ACTIVE_WRITER"})
            continue
        if is_evidence_path(rel) or rel.startswith("evidence/") or rel.lower().endswith(".zip") and any(
            token in rel.lower() for token in ("r14", "r15", "r16", "r17", "r18", "r19", "r20", "history")
        ):
            invariant_violations.append(rel)
            refused.append({"path": rel, "reason": "HISTORICAL_OR_EVIDENCE"})
            continue
        candidates.append({
            "path": rel,
            "sha256": entry["sha256"],
            "bytes": entry.get("bytes", 0),
            "duplicate_of": entry["duplicate_of"],
            "regeneration_command": entry["regeneration_command"],
        })
    if invariant_violations:
        raise R21Error("HYGIENE_INVARIANT_VIOLATION",
                       f"protected paths reached delete list: {invariant_violations}")
    return seal({
        "ok": True,
        "kind": "AES_R21_HYGIENE_DRY_RUN",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "index_digest": index["digest"],
        "candidates": candidates,
        "refused": refused,
        "invariant_tracked_in_delete_list": 0,
        "metrics": {
            "dry_run_delete_count": len(candidates),
            "dry_run_delete_bytes": sum(c["bytes"] for c in candidates),
        },
    })


def hygiene_execute(
    root: str | Path,
    index: dict,
    dry_run: dict,
    *,
    active_writers: int,
    manifest_path: str | Path,
    redirect_path: str | Path,
) -> dict:
    """Execute only the dry-run approved, active-writer=0 duplicate cleanup."""
    root_path = Path(root).resolve()
    verify_seal(index, code="HYGIENE_INDEX_TAMPERED")
    verify_seal(dry_run, code="HYGIENE_DRY_RUN_TAMPERED")
    if dry_run.get("kind") != "AES_R21_HYGIENE_DRY_RUN":
        raise R21Error("HYGIENE_DRY_RUN_INVALID", "wrong dry-run kind")
    if dry_run.get("index_digest") != index["digest"]:
        raise R21Error("HYGIENE_INDEX_DRIFT", "dry-run was produced for another index")
    if isinstance(active_writers, bool) or not isinstance(active_writers, int) or active_writers < 0:
        raise R21Error("HYGIENE_ACTIVE_WRITER_INVALID", "active_writers must be an integer")
    if active_writers != 0:
        raise R21Error("ACTIVE_WRITER_EXISTS", "cleanup refused while an active writer exists")
    entries_by_path = {e["path"]: e for e in index.get("entries", [])}
    removed = []
    refused = []
    for cand in dry_run.get("candidates", []):
        rel = safe_relative(cand.get("path"), "cleanup path")
        entry = entries_by_path.get(rel)
        if entry is None or entry.get("class") != "REGENERABLE":
            refused.append({"path": rel, "reason": "NOT_REGENERABLE_IN_INDEX"})
            continue
        if entry.get("pinned") or entry.get("class") in ("TRACKED", "PROTECTED", "EVIDENCE"):
            refused.append({"path": rel, "reason": "PROTECTED_PATH_REFUSED"})
            continue
        if not is_hex64(cand.get("sha256")) or not (isinstance(cand.get("regeneration_command"), str)
                                                    and cand["regeneration_command"].strip()):
            refused.append({"path": rel, "reason": "MISSING_HASH_OR_REGEN_COMMAND"})
            continue
        target = resolve_under(root_path, rel, name="cleanup path")
        if not target.is_file():
            refused.append({"path": rel, "reason": "FILE_MISSING"})
            continue
        actual = sha256_file(target)
        if actual != cand["sha256"]:
            refused.append({"path": rel, "reason": "HASH_MISMATCH"})
            continue
        # Run the delete only after all checks above pass.
        target.unlink()
        removed.append({
            "path": rel,
            "sha256": actual,
            "bytes": cand.get("bytes", 0),
            "duplicate_of": cand.get("duplicate_of"),
            "regeneration_command": cand["regeneration_command"],
        })
    manifest_obj = {
        "kind": "AES_R21_HYGIENE_CLEANUP_MANIFEST",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "index_digest": index["digest"],
        "dry_run_digest": dry_run["digest"],
        "active_writers_at_execution": active_writers,
        "removed": removed,
        "refused": refused,
        "preserved": [e["path"] for e in index.get("entries", []) if e["path"] not in {r["path"] for r in removed}],
        "metrics": {
            "zip_count_by_class": dict(index.get("zip_count_by_class", {})),
            "regenerable_bytes": sum(r["bytes"] for r in removed),
            "pinned_paths_untouched": sum(
                1 for e in index.get("entries", []) if e.get("pinned")
            ),
        },
    }
    manifest = seal(manifest_obj)
    redirect = seal({
        "kind": "AES_R21_HYGIENE_REDIRECT",
        "schema_version": 1,
        "removed_to_kept": {r["path"]: {"kept": r["duplicate_of"], "sha256": r["sha256"]}
                            for r in removed},
        "manifest_path": Path(manifest_path).as_posix(),
        "claim_ceiling": CLAIM_CEILING,
    })
    write_json(manifest_path, manifest)
    write_json(redirect_path, redirect)
    return manifest


def verify_pinned_fixtures(root: str | Path, pinned: dict[str, str]) -> dict:
    root_path = Path(root).resolve()
    if not isinstance(pinned, dict) or not pinned:
        raise R21Error("PINNED_FIXTURES_REQUIRED", "pinned digest map must be non-empty")
    untouched = 0
    mismatched = []
    missing = []
    for rel, expected in sorted(pinned.items()):
        try:
            path = resolve_under(root_path, rel, name="pinned fixture")
        except R21Error:
            mismatched.append(rel)
            continue
        if not path.is_file():
            missing.append(rel)
            continue
        if sha256_file(path) == expected:
            untouched += 1
        else:
            mismatched.append(rel)
    return {
        "ok": not missing and not mismatched,
        "kind": "AES_R21_PINNED_FIXTURE_VERIFY",
        "checked": len(pinned),
        "pinned_paths_untouched": untouched,
        "mismatched": mismatched,
        "missing": missing,
    }


def validate_hygiene_manifest(manifest: dict) -> str:
    verify_seal(manifest, code="HYGIENE_MANIFEST_TAMPERED")
    if manifest.get("kind") != "AES_R21_HYGIENE_CLEANUP_MANIFEST":
        raise R21Error("HYGIENE_MANIFEST_INVALID", "wrong kind")
    metrics = manifest.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("HYGIENE_MANIFEST_INVALID", "metrics missing")
    for key in ("zip_count_by_class", "regenerable_bytes", "pinned_paths_untouched"):
        if key not in metrics:
            raise R21Error("HYGIENE_MANIFEST_INVALID", f"metric missing: {key}")
    for item in manifest.get("removed", []):
        if not is_hex64(item.get("sha256")) or not item.get("regeneration_command"):
            raise R21Error("HYGIENE_MANIFEST_INVALID", "removed item lacks hash/regeneration command")
    return manifest["digest"]


# --------------------------------------------------------------------------
# AC-AES-436 receipt families and AC-AES-439 policy amendment controls
# --------------------------------------------------------------------------

RECEIPT_FAMILIES = (
    "AES_POLICY_DECISION_V1",
    "CLAIM_RECEIPT_V1",
    "AES_GATE_DECISION_V1",
    "AES_STOP_DECISION_V1",
    "RuntimeFeedbackEnvelopeV1",
    "CONVERGENCE_RECEIPT_V1",
)

_FAMILY_XREF_FIELDS = {
    "CLAIM_RECEIPT_V1": (),
    "AES_STOP_DECISION_V1": ("feedback_digest",),
    "AES_GATE_DECISION_V1": ("policy_decision_digest", "claim_receipt_digest"),
    "AES_POLICY_DECISION_V1": (),
    "RuntimeFeedbackEnvelopeV1": (),
    "CONVERGENCE_RECEIPT_V1": ("claim_receipt_digest", "gate_receipt_digest"),
}


def receipt_family_contract() -> dict:
    return {
        "families": list(RECEIPT_FAMILIES),
        "distinct": len(set(RECEIPT_FAMILIES)) == len(RECEIPT_FAMILIES),
        "xref_fields": {k: list(v) for k, v in _FAMILY_XREF_FIELDS.items()},
        "self_digest_field": "digest",
        "claim_ceiling": CLAIM_CEILING,
    }


def verify_receipt_family_set(receipts: list[dict]) -> dict:
    """Every family is a distinct sealed object; cross-references must chain."""
    if not isinstance(receipts, list):
        raise R21Error("RECEIPT_SET_INVALID", "receipts must be a list")
    by_kind: dict[str, dict] = {}
    issues = []
    for receipt in receipts:
        if not isinstance(receipt, dict):
            issues.append({"issue": "NOT_OBJECT"})
            continue
        try:
            verify_seal(receipt, code="RECEIPT_TAMPERED")
        except R21Error as exc:
            issues.append({"issue": exc.code, "kind": receipt.get("kind")})
            continue
        kind = receipt.get("kind")
        if kind not in RECEIPT_FAMILIES:
            issues.append({"issue": "UNKNOWN_FAMILY", "kind": kind})
            continue
        if kind in by_kind:
            issues.append({"issue": "DUPLICATE_FAMILY_IN_SET", "kind": kind})
            continue
        by_kind[kind] = receipt
    known_digests = {r["digest"]: r["kind"] for r in by_kind.values()}
    xref_checks = []
    for kind, receipt in sorted(by_kind.items()):
        for field in _FAMILY_XREF_FIELDS.get(kind, ()):
            value = receipt.get(field)
            if value is None:
                continue
            if not is_hex64(value):
                issues.append({"issue": "XREF_NOT_HEX64", "kind": kind, "field": field})
                continue
            if field == "acceptance_digest":
                # acceptance digest may refer to an external outcome receipt
                xref_checks.append({"kind": kind, "field": field, "value": value, "resolved": True})
                continue
            if value not in known_digests:
                issues.append({"issue": "XREF_UNRESOLVED", "kind": kind, "field": field})
            else:
                xref_checks.append({
                    "kind": kind, "field": field, "value": value,
                    "resolved_to": known_digests[value],
                })
    return {
        "ok": not issues,
        "kind": "AES_R21_RECEIPT_FAMILY_CHECK",
        "families_present": sorted(by_kind),
        "distinct_digests": len(known_digests),
        "xref_checks": xref_checks,
        "issues": issues,
        "claim_ceiling": CLAIM_CEILING,
    }


def policy_task_write_receipt(task_id: str, path: str) -> dict:
    """A task-flow write into a policy path produces an FB-01 FORBID receipt."""
    rel = safe_relative(path, "policy path")
    is_policy_path = rel.startswith("policy/") or rel.startswith("AES/owner-policy/") or "policy_pack" in rel
    if not is_policy_path:
        return seal({
            "ok": True,
            "kind": "AES_R21_POLICY_PATH_CHECK",
            "task_id": task_id,
            "path": rel,
            "policy_path": False,
        })
    return seal({
        "ok": False,
        "kind": "AES_R21_FORBID_RECEIPT",
        "code": "FB-01",
        "verdict": "FORBID",
        "task_id": task_id,
        "path": rel,
        "reason": "task flow may not write the owner policy path",
        "claim_ceiling": CLAIM_CEILING,
    })


def policy_amendment(
    *,
    amendment_kind: str,
    current_digest: str,
    proposed_rules: dict,
    guardian_review: dict | None,
    replay_receipt: dict | None,
    plain_language_notice: str | None = None,
    owner_notice: bool = False,
    now: float = 0.0,
) -> dict:
    """RELAX needs guardian+replay+plain notice; TIGHTEN/CLARIFY auto after guardian+replay."""
    if amendment_kind not in ("RELAX", "TIGHTEN", "CLARIFY"):
        raise R21Error("AMENDMENT_KIND_INVALID", "kind must be RELAX/TIGHTEN/CLARIFY")
    require_hex64(current_digest, "current_digest")
    if not isinstance(proposed_rules, dict) or not proposed_rules:
        raise R21Error("AMENDMENT_INVALID", "proposed_rules must be an object")
    if not isinstance(replay_receipt, dict) or replay_receipt.get("verdict") != "PASS":
        raise R21Error("REPLAY_REQUIRED", "replay PASS receipt is required")
    if amendment_kind == "RELAX":
        if not (isinstance(plain_language_notice, str) and plain_language_notice.strip()):
            raise R21Error("PLAIN_LANGUAGE_NOTICE_REQUIRED",
                           "RELAX requires a plain-language notice")
        if owner_notice is not True:
            raise R21Error("OWNER_NOTICE_REQUIRED", "RELAX requires owner-visible notice")
    new_digest = canonical_digest({
        "previous": current_digest,
        "kind": amendment_kind,
        "rules": proposed_rules,
    })
    # Card21 HCS-S6-046: a plain {"verdict": "PASS"} or hash-only receipt is
    # never sufficient.  Require the same externally signed guardian receipt
    # verified by the pinned trust-anchor store and bound to new_digest.
    from .policy_runtime import _validate_guardian_review
    guardian_ok, guardian_reason = _validate_guardian_review(
        guardian_review, new_digest, candidate_version=None, now=now)
    if not guardian_ok:
        raise R21Error("GUARDIAN_REVIEW_REQUIRED",
                       f"guardian review PASS is required ({guardian_reason})")
    return seal({
        "ok": True,
        "kind": "AES_POLICY_AMENDMENT_RECEIPT",
        "schema_version": 1,
        "cr_subtype": "POLICY_AMENDMENT",
        "change_class": PRODUCT_CHANGE,
        "amendment_kind": amendment_kind,
        "previous_policy_digest": current_digest,
        "new_policy_digest": new_digest,
        "proposed_rules": proposed_rules,
        "guardian_review_digest": canonical_digest(guardian_review),
        "replay_digest": canonical_digest(replay_receipt),
        "plain_language_notice": plain_language_notice,
        "auto_effective": amendment_kind in ("TIGHTEN", "CLARIFY"),
        "reversible": True,
        "claim_ceiling": CLAIM_CEILING,
    })


def revert_policy_amendment(
    amendment_receipt: dict,
    current_grants: list[dict],
) -> dict:
    """Revert restores the previous signed digest and invalidates old grants."""
    verify_seal(amendment_receipt, code="AMENDMENT_RECEIPT_TAMPERED")
    if amendment_receipt.get("kind") != "AES_POLICY_AMENDMENT_RECEIPT":
        raise R21Error("AMENDMENT_RECEIPT_INVALID", "wrong kind")
    restore = amendment_receipt["previous_policy_digest"]
    amended = amendment_receipt["new_policy_digest"]
    invalidated = []
    for grant in current_grants or []:
        if not isinstance(grant, dict):
            continue
        if grant.get("policy_digest") == amended:
            g2 = dict(grant)
            g2["state"] = "INVALIDATED_BY_REVERT"
            invalidated.append(g2)
        elif grant.get("policy_digest") == restore:
            pass
    return seal({
        "ok": True,
        "kind": "AES_R21_POLICY_REVERT_RECEIPT",
        "schema_version": 1,
        "restored_policy_digest": restore,
        "reverted_amendment_digest": amendment_receipt["digest"],
        "invalidated_grants": invalidated,
        "active_policy_digest": restore,
        "claim_ceiling": CLAIM_CEILING,
    })
