"""卡21: mechanical baseline-patch rule gate.

Owner rule (2026-12-29): the P2 private baseline is frozen; only
fake-completion-class defects may patch the baseline and must carry delta
revalidation.  Capability expansion belongs to the MAKER angle and must not
mutate the baseline.  This gate is the mechanical enforcement point.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING

SCHEMA_VERSION = 1
FROZEN_BASELINE_TAG = "v1.1.2-p2-20261229"
FROZEN_BASELINE_COMMIT = "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223"
FROZEN_BASELINE_SUBJECT = "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1"
ALLOWED_DEFECT_CLASSES = ("FAKE_COMPLETION", "CAPABILITY_EXPANSION", "MAINTENANCE", "UNKNOWN")
ALLOWED_CHANGED_PREFIXES = (
    "src/", "core/", "tests/", "v1/tests/", "scripts/", "AMBP/governance/",
    "evidence/p2/CARD21", "evidence/p2/U1-FETCH-RECEIPTS.jsonl",
    "evidence/p2/MODEL-CHAIN-DECISION.json", "evidence/p2/RESEAL-METRICS.json",
    "evidence/p2/CB01", "evidence/p1-pev3/CARD21", "plugin-dist/", "release/",
    "README.md", "AGENTS.md",
)
PROTECTED_PREFIXES = (
    "AMBP/r14/", "AMBP/r16/", "AMBP/r17/", "AMBP/r18/", "AMBP/r19/", "AMBP/r20/",
    "AMBP/r21/", "AMBP/r22/", "AMBP/r23/", "evidence/r14/", "evidence/r16/",
    "evidence/r17/", "evidence/r18/", "evidence/r19/", "evidence/r20/",
    "evidence/r21/", "evidence/r22/", "evidence/r23/",
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _canonical(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _digest(obj: Any) -> str:
    return hashlib.sha256(_canonical(obj).encode("utf-8")).hexdigest()


def _resolve_workspace_ref(ws: Path, ref: str) -> Path | None:
    if not isinstance(ref, str) or not ref.strip():
        return None
    p = Path(ref)
    if p.is_absolute():
        return None
    target = (ws / p).resolve()
    try:
        target.relative_to(ws.resolve())
    except Exception:  # noqa: BLE001
        return None
    return target


def _check_file_ref(
    ws: Path, ref: str, expected_sha: str, code: str, errors: list[str]
) -> dict | None:
    p = _resolve_workspace_ref(ws, ref)
    if p is None or not p.is_file():
        errors.append(code + "_REF_MISSING")
        return None
    if not isinstance(expected_sha, str) or len(expected_sha) != 64:
        errors.append(code + "_SHA_INVALID")
        return None
    if _sha256_file(p) != expected_sha:
        errors.append(code + "_SHA_MISMATCH")
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        errors.append(code + "_JSON_INVALID")
        return None


def evaluate_patch(
    plan: dict[str, Any],
    *,
    aes_root: str | Path,
) -> dict[str, Any]:
    """Evaluate a planned baseline patch; returns ALLOW/DENY receipt."""
    root = Path(aes_root).resolve()
    ws = root.parent
    errors: list[str] = []
    checks: dict[str, Any] = {}
    if not isinstance(plan, dict):
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": "AES_BASELINE_PATCH_GATE_RECEIPT",
            "allowed": False, "ok": False,
            "errors": ["PATCH_PLAN_NOT_OBJECT"],
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
    for key in ("ticket", "defect_class", "defect_ids", "owner_authorization_ref",
                "owner_authorization_sha256", "delta_revalidation", "changed_paths",
                "target_subject_digest"):
        if key not in plan:
            errors.append("PATCH_PLAN_FIELD_MISSING:" + key)
    defect_class = plan.get("defect_class")
    if defect_class not in ALLOWED_DEFECT_CLASSES:
        errors.append("PATCH_DEFECT_CLASS_INVALID")
    elif defect_class == "CAPABILITY_EXPANSION":
        errors.append("CAPABILITY_EXPANSION_REQUIRES_MAKER_ANGLE_NOT_BASELINE_PATCH")
    elif defect_class != "FAKE_COMPLETION":
        errors.append("ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE")
    checks["defect_class"] = defect_class
    ids = plan.get("defect_ids")
    if not isinstance(ids, list) or not ids or any(not isinstance(x, str) or not x for x in ids):
        errors.append("PATCH_DEFECT_IDS_REQUIRED")
    elif len(ids) != len(set(ids)):
        errors.append("PATCH_DEFECT_IDS_DUPLICATE")
    checks["defect_ids"] = ids
    if plan.get("baseline_tag") != FROZEN_BASELINE_TAG:
        errors.append("FROZEN_BASELINE_TAG_MISMATCH")
    if plan.get("baseline_commit") != FROZEN_BASELINE_COMMIT:
        errors.append("FROZEN_BASELINE_COMMIT_MISMATCH")
    if plan.get("baseline_subject_digest") != FROZEN_BASELINE_SUBJECT:
        errors.append("FROZEN_BASELINE_SUBJECT_MISMATCH")
    checks["frozen_baseline"] = {
        "tag": FROZEN_BASELINE_TAG,
        "commit": FROZEN_BASELINE_COMMIT,
        "subject_digest": FROZEN_BASELINE_SUBJECT,
    }

    # Compute actual subject from the AES tree; never trust the caller value.
    try:
        from .. import full_scope
        current_subject, subject_files = full_scope._subject_from_root(root)
    except Exception as exc:  # noqa: BLE001
        current_subject, subject_files = "", 0
        errors.append("CURRENT_SUBJECT_RECOMPUTE_FAILED:" + type(exc).__name__)
    target = plan.get("target_subject_digest")
    if not current_subject:
        pass
    elif current_subject == FROZEN_BASELINE_SUBJECT:
        errors.append("NO_BASELINE_SUBJECT_CHANGE")
    elif target != current_subject:
        errors.append("TARGET_SUBJECT_DOES_NOT_MATCH_ACTUAL_TREE")
    checks["subject"] = {
        "actual_subject_digest": current_subject,
        "subject_file_count": subject_files,
        "target_subject_digest": target,
        "changed_from_frozen_baseline": current_subject != FROZEN_BASELINE_SUBJECT,
    }

    # Owner authorization: a real workspace file bound by sha.
    auth = _check_file_ref(
        ws, plan.get("owner_authorization_ref"),
        str(plan.get("owner_authorization_sha256") or ""),
        "OWNER_AUTHORIZATION", errors)
    if auth is not None:
        auth_text = json.dumps(auth, ensure_ascii=False)
        if "Owner" not in auth_text and "owner" not in auth_text:
            errors.append("OWNER_AUTHORIZATION_CONTENT_UNVERIFIED")
        checks["owner_authorization"] = {
            "ref": plan.get("owner_authorization_ref"),
            "sha256": plan.get("owner_authorization_sha256"),
        }

    # Delta revalidation receipt bound to the current subject.
    delta = plan.get("delta_revalidation")
    if not isinstance(delta, dict):
        errors.append("DELTA_REVALIDATION_RECEIPT_REQUIRED")
        delta_doc = None
    else:
        delta_doc = _check_file_ref(
            ws, delta.get("ref"), str(delta.get("sha256") or ""),
            "DELTA_REVALIDATION", errors)
    if isinstance(delta_doc, dict):
        if delta_doc.get("ok") is not True or delta_doc.get("blocking", -1) != 0:
            errors.append("DELTA_REVALIDATION_NOT_GREEN")
        if delta_doc.get("subject_digest") != current_subject:
            errors.append("DELTA_REVALIDATION_SUBJECT_MISMATCH")
        if delta_doc.get("negative_matrix_ok") is not True:
            errors.append("DELTA_REVALIDATION_NEGATIVE_MATRIX_NOT_GREEN")
        if delta_doc.get("mutation_red") is not True:
            errors.append("DELTA_REVALIDATION_MUTATION_RED_NOT_PROVEN")
        checks["delta_revalidation"] = {
            "ref": delta.get("ref"), "sha256": delta.get("sha256"),
            "subject_digest": delta_doc.get("subject_digest"),
        }

    # Changed paths: no protected historical bytes, all within allowed patch surface.
    changed = plan.get("changed_paths")
    if not isinstance(changed, list) or not changed or any(
            not isinstance(x, str) or not x.strip() for x in changed):
        errors.append("CHANGED_PATHS_REQUIRED")
        changed = []
    norm_changed: list[str] = []
    for raw in changed:
        rel = str(raw).replace("\\", "/").strip()
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts:
            errors.append("CHANGED_PATH_UNCONFINED:" + rel)
            continue
        rel = rel.lstrip("./")
        norm_changed.append(rel)
        if any(rel == pref.rstrip("/") or rel.startswith(pref) for pref in PROTECTED_PREFIXES):
            errors.append("PROTECTED_HISTORY_PATH_CHANGED:" + rel)
        if not any(rel == pref or rel.startswith(pref) for pref in ALLOWED_CHANGED_PREFIXES):
            errors.append("CHANGED_PATH_OUTSIDE_ALLOWED_PATCH_SCOPE:" + rel)
    checks["changed_paths_count"] = len(norm_changed)
    checks["protected_prefixes"] = list(PROTECTED_PREFIXES)

    allowed = not errors
    out = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_BASELINE_PATCH_GATE_RECEIPT",
        "ticket": plan.get("ticket"),
        "allowed": allowed,
        "ok": allowed,
        "verdict": "ALLOW" if allowed else "DENY",
        "rule": "ONLY_FAKE_COMPLETION_CLASS_PATCHES_BASELINE_WITH_DELTA_REVALIDATION",
        "errors": sorted(set(errors)),
        "checks": checks,
        "plan_digest": _digest(plan),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = _digest(out)
    return out


__all__ = [
    "FROZEN_BASELINE_TAG", "FROZEN_BASELINE_COMMIT", "FROZEN_BASELINE_SUBJECT",
    "ALLOWED_DEFECT_CLASSES", "PROTECTED_PREFIXES", "ALLOWED_CHANGED_PREFIXES",
    "evaluate_patch",
]
