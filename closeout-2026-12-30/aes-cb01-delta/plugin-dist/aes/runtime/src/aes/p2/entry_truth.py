"""Wave 0: one workspace-level current-status pointer (entry truth)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..r21.common import (
    CLAIM_CEILING,
    canonical_digest,
    is_hex64,
    sha256_file,
    write_json,
)

INDICATOR_NAME = "CURRENT-STATUS.json"
INDICATOR_GLOBS = ("CURRENT-STATUS*.json", "ENTRY-TRUTH*.json")


class EntryTruthError(ValueError):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code


def workspace_root_from_module() -> Path:
    # AES/src/aes/p2/entry_truth.py -> workspace
    return Path(__file__).resolve().parents[4]


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_entry_truth(root: str | Path | None = None) -> dict[str, Any]:
    ws = Path(root).resolve() if root else workspace_root_from_module()
    aes = ws / "AES"
    rev = _read_json(aes / "core/r23-revision.json")
    version = str(rev.get("carried_product_version") or "1.1.2")
    current_handoff = ws / "construction/AES-P2-UPGRADE-2026-12-29-01/HANDOFF.md"
    if not current_handoff.is_file():
        p2_closeout = ws / "construction/AES-P2-UPGRADE-2026-12-29-01/CLOSEOUT-REPORT.md"
        if p2_closeout.is_file():
            current_handoff = p2_closeout
    if not current_handoff.is_file():
        current_handoff = aes / "HANDOFF.md"
    closure_candidates = [
        (
            "AES/evidence/p2/CB01-CLOSURE.json",
            "AES/evidence/p2/CB01-FREEZE-VERIFY.json",
        ),
        (
            "AES/evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json",
            "AES/evidence/p2/CARD21-FREEZE-VERIFY.json",
        ),
        (
            "AES/evidence/p2/P2-CLOSURE.json",
            "AES/evidence/p2/P2-FREEZE-VERIFY.json",
        ),
    ]
    p2_closure = None
    freeze_verify = None
    for rel, freeze_rel in closure_candidates:
        cand = aes / rel.removeprefix("AES/")
        if cand.is_file():
            p2_closure = cand
            freeze_verify = aes / freeze_rel.removeprefix("AES/")
            break
    if p2_closure is None:
        p2_closure = aes / "evidence/p2/P2-CLOSURE.json"
        freeze_verify = aes / "evidence/p2/P2-FREEZE-VERIFY.json"
    subject = None
    closure_digest = None
    closure_sha = None
    subject_file_count = None
    freeze_digest = None
    if p2_closure.is_file():
        try:
            closure = _read_json(p2_closure)
            subject = closure.get("subject_digest")
            closure_digest = closure.get("closure_digest")
            closure_sha = sha256_file(p2_closure)
            subject_file_count = closure.get("file_count")
            freeze_digest = closure.get("freeze_digest")
        except Exception:
            subject = None
    if freeze_verify.is_file():
        try:
            fv = _read_json(freeze_verify)
            freeze_digest = fv.get("freeze_digest") or (fv.get("freeze") or {}).get("freeze_digest")
        except Exception:
            pass
    handoff_sha = sha256_file(current_handoff)
    closure_ref = (
        p2_closure.relative_to(ws).as_posix() if p2_closure.is_file() else None
    )
    freeze_ref = (
        freeze_verify.relative_to(ws).as_posix()
        if freeze_verify.is_file()
        else None
    )
    doc: dict[str, Any] = {
        "schema_version": 1,
        "kind": "AES_CURRENT_STATUS_INDICATOR",
        "current_product": "AES",
        "product_version": version,
        "p2_revision": "2026.12.29-p2-upgrade",
        "current_handoff": current_handoff.relative_to(ws).as_posix(),
        "current_closeout": current_handoff.relative_to(ws).as_posix(),
        "current_handoff_sha256": handoff_sha,
        "p1_baseline_tag": "v1.1.2-p1-20261228-converged",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "owner_acceptance": "PENDING",
        "private_deliverable_accepted": False,
        "public_release": False,
        "closure_ref": closure_ref,
        "closure_digest": closure_digest,
        "closure_sha256": closure_sha,
        "subject_digest": subject,
        "subject_file_count": subject_file_count,
        "freeze_digest": freeze_digest,
        "freeze_ref": freeze_ref,
        "single_truth": True,
        "note": "Only this file is the workspace entry-truth pointer; legacy files are left untouched.",
    }
    doc["indicator_digest"] = canonical_digest(doc)
    return doc


def indicator_paths(root: str | Path | None = None) -> list[Path]:
    ws = Path(root).resolve() if root else workspace_root_from_module()
    found: set[Path] = set()
    for pattern in INDICATOR_GLOBS:
        for p in ws.glob(pattern):
            if p.is_file():
                found.add(p.resolve())
    return sorted(found)


def write_entry_truth(root: str | Path | None = None, *, overwrite: bool = False) -> dict[str, Any]:
    ws = Path(root).resolve() if root else workspace_root_from_module()
    doc = build_entry_truth(ws)
    target = ws / INDICATOR_NAME
    if target.is_file():
        try:
            existing = _read_json(target)
        except Exception:
            existing = None
        if existing != doc and not overwrite:
            raise EntryTruthError(
                "ENTRY_TRUTH_OVERWRITE_REFUSED",
                "existing indicator differs; pass overwrite=True only for intentional update",
            )
        if existing == doc:
            return doc
    write_json(target, doc)
    return doc


def verify_single_entry_truth(root: str | Path | None = None) -> dict[str, Any]:
    ws = Path(root).resolve() if root else workspace_root_from_module()
    paths = indicator_paths(ws)
    errors: list[str] = []
    if len(paths) != 1:
        errors.append(f"ENTRY_TRUTH_INDICATOR_COUNT:{len(paths)}")
    doc: dict[str, Any] = {}
    if paths:
        try:
            doc = _read_json(paths[0])
        except Exception:
            errors.append("ENTRY_TRUTH_UNREADABLE")
    if doc:
        body = {k: v for k, v in doc.items() if k != "indicator_digest"}
        if doc.get("kind") != "AES_CURRENT_STATUS_INDICATOR":
            errors.append("ENTRY_TRUTH_KIND_INVALID")
        if doc.get("indicator_digest") != canonical_digest(body):
            errors.append("ENTRY_TRUTH_DIGEST_MISMATCH")
        handoff = doc.get("current_handoff")
        if not isinstance(handoff, str) or not (ws / handoff).is_file():
            errors.append("ENTRY_TRUTH_POINTER_MISSING")
        else:
            if doc.get("current_handoff_sha256") != sha256_file(ws / handoff):
                errors.append("ENTRY_TRUTH_POINTER_SHA_MISMATCH")
        if not doc.get("current_handoff_sha256"):
            errors.append("ENTRY_TRUTH_POINTER_HASH_MISSING")
        rev = _read_json(ws / "AES/core/r23-revision.json")
        if doc.get("product_version") != str(rev.get("carried_product_version") or "1.1.2"):
            errors.append("ENTRY_TRUTH_VERSION_STALE")
        if doc.get("claim_ceiling") != CLAIM_CEILING:
            errors.append("ENTRY_TRUTH_CEILING_INVALID")
        allowed_closures = {
            "AES/evidence/p2/P2-CLOSURE.json",
            "AES/evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json",
            "AES/evidence/p2/CB01-CLOSURE.json",
        }
        closure_rel = doc.get("closure_ref") or "AES/evidence/p2/P2-CLOSURE.json"
        if closure_rel not in allowed_closures:
            errors.append("ENTRY_TRUTH_CLOSURE_REF_INVALID")
        closure_p = ws / closure_rel
        if closure_p.is_file():
            try:
                closure = _read_json(closure_p)
            except Exception:
                closure = None
                errors.append("ENTRY_TRUTH_CLOSURE_UNREADABLE")
            if isinstance(closure, dict):
                ckind = closure.get("kind")
                if ckind not in (
                    "AES_P2_CLOSURE",
                    "AES_CARD21_BASELINE_PATCH_CLOSURE",
                    "AES_CB01_BASELINE_PATCH_CLOSURE",
                ):
                    errors.append("ENTRY_TRUTH_CLOSURE_KIND_INVALID")
                if ckind in (
                    "AES_CARD21_BASELINE_PATCH_CLOSURE",
                    "AES_CB01_BASELINE_PATCH_CLOSURE",
                ):
                    if closure.get("ok") is not True:
                        errors.append("ENTRY_TRUTH_CARD21_CLOSURE_NOT_OK")
                    if closure.get("classification") != "FAKE_COMPLETION":
                        errors.append("ENTRY_TRUTH_CARD21_NOT_FAKE_COMPLETION")
                cbody = {k: v for k, v in closure.items() if k != "closure_digest"}
                recomputed_closure = canonical_digest(cbody)
                if closure.get("closure_digest") != recomputed_closure:
                    errors.append("ENTRY_TRUTH_CLOSURE_DIGEST_MISMATCH")
                if doc.get("closure_ref") != closure_rel:
                    errors.append("ENTRY_TRUTH_CLOSURE_REF_INVALID")
                if doc.get("closure_sha256") != sha256_file(closure_p):
                    errors.append("ENTRY_TRUTH_CLOSURE_SHA_MISMATCH")
                if doc.get("closure_digest") != closure.get("closure_digest"):
                    errors.append("ENTRY_TRUTH_CLOSURE_DIGEST_UNBOUND")
                csubject = closure.get("subject_digest")
                if not is_hex64(csubject):
                    errors.append("ENTRY_TRUTH_CLOSURE_SUBJECT_INVALID")
                if doc.get("subject_digest") != csubject:
                    errors.append("ENTRY_TRUTH_SUBJECT_MISMATCH")
                if doc.get("subject_file_count") != closure.get("file_count"):
                    errors.append("ENTRY_TRUTH_SUBJECT_FILE_COUNT_MISMATCH")
                fv_rel = doc.get("freeze_ref") or (
                    "AES/evidence/p2/CARD21-FREEZE-VERIFY.json"
                    if ckind == "AES_CARD21_BASELINE_PATCH_CLOSURE"
                    else "AES/evidence/p2/CB01-FREEZE-VERIFY.json"
                    if ckind == "AES_CB01_BASELINE_PATCH_CLOSURE"
                    else "AES/evidence/p2/P2-FREEZE-VERIFY.json")
                fv_p = ws / fv_rel
                if fv_p.is_file():
                    try:
                        fv = _read_json(fv_p)
                    except Exception:
                        fv = {}
                    freeze_doc = fv.get("freeze") if isinstance(fv, dict) else None
                    if not isinstance(freeze_doc, dict):
                        errors.append("ENTRY_TRUTH_FREEZE_RECORD_MISSING")
                    else:
                        fbody = {k: v for k, v in freeze_doc.items() if k != "freeze_digest"}
                        if freeze_doc.get("freeze_digest") != canonical_digest(fbody):
                            errors.append("ENTRY_TRUTH_FREEZE_DIGEST_MISMATCH")
                        if doc.get("freeze_digest") != freeze_doc.get("freeze_digest"):
                            errors.append("ENTRY_TRUTH_FREEZE_DIGEST_UNBOUND")
                        if freeze_doc.get("subject_digest") != csubject:
                            errors.append("ENTRY_TRUTH_FREEZE_SUBJECT_MISMATCH")
                        if freeze_doc.get("file_count") != closure.get("file_count"):
                            errors.append("ENTRY_TRUTH_FREEZE_FILE_COUNT_MISMATCH")
                        try:
                            from ..r23 import trust_root_slice as trs
                            fv_res = trs.verify_freeze_binding(
                                freeze_doc, root=ws / "AES",
                                current_subject_digest=csubject,
                                current_file_count=closure.get("file_count"))
                            if not fv_res.get("ok"):
                                errors.append("ENTRY_TRUTH_FREEZE_BINDING_INVALID")
                        except Exception:
                            errors.append("ENTRY_TRUTH_FREEZE_BINDING_UNREADABLE")
                if (ws / "AES/src").is_dir():
                    try:
                        from .. import full_scope
                        now_subject, now_count = full_scope._subject_from_root(ws / "AES")
                        if now_subject != csubject or now_count != closure.get("file_count"):
                            errors.append("ENTRY_TRUTH_SUBJECT_DRIFT")
                    except Exception:
                        errors.append("ENTRY_TRUTH_SUBJECT_RECOMPUTE_FAILED")
        elif doc.get("subject_digest") not in (None, ""):
            errors.append("ENTRY_TRUTH_CLOSURE_MISSING_FOR_SUBJECT")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "indicator_count": len(paths),
            "indicator_ref": paths[0].relative_to(ws).as_posix() if paths else None,
            "doc": doc, "claim_ceiling": CLAIM_CEILING}


__all__ = [
    "EntryTruthError", "INDICATOR_NAME", "build_entry_truth",
    "indicator_paths", "verify_single_entry_truth", "write_entry_truth",
]
