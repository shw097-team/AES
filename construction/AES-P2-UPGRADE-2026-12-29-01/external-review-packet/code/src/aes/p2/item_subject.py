"""Per-item subject DAG and protected verifier recomputation (AE-P1-03).

Reuses the existing repo dependency graph and adds item-level subject keys so
that a rename/delete/dynamic-import/cross-repo change invalidates only the
affected items (plus their dependents) and rejects old verdicts.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from ..r21.common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    is_hex64,
    sha256_file,
)
from ..r23 import signing, touch_surface as ts, trust_anchors

VERIFIER_CONTEXT_REL = "core/p2-verifier-policy.json"
VERIFIER_PIN_REL = "core/p2-delivery-pin.json"
VERIFIER_ANCHOR_NAME = "p2-item-verifier.json"
VERIFIER_SIGNER_NAME = "p2-item-verifier-signing.pem"


def build_item_subject_dag(
    root: str | Path,
    *,
    oracle_digest: str = "",
    policy_digest: str = "",
    base_ref: str | None = None,
) -> dict[str, Any]:
    rootp = Path(root).resolve()
    graph_data = ts.build_repo_graph(rootp)
    graph = graph_data["graph"]
    reverse = graph_data["reverse"]
    items: dict[str, dict[str, Any]] = {}
    manifest_files = graph_data.get("manifest", {}).get("files", {})
    for rel in sorted(manifest_files):
        target = rootp / rel
        if not target.is_file():
            continue
        digest = sha256_file(target)
        deps = sorted(graph.get("edges", {}).get(rel, []))
        oracle_val = oracle_digest
        if not oracle_val and (rootp / "core/release-pin.json").is_file():
            oracle_val = sha256_file(rootp / "core/release-pin.json")
        policy_val = policy_digest
        if not policy_val and (rootp / "core/OWNER_POLICY.lock.json").is_file():
            policy_val = sha256_file(rootp / "core/OWNER_POLICY.lock.json")
        body = {
            "item_id": rel,
            "artifact_sha256": digest,
            "deps": deps,
            "oracle_digest": oracle_val,
            "policy_digest": policy_val,
        }
        body["item_subject_digest"] = canonical_digest(body)
        items[rel] = body
    doc = {
        "schema_version": 1,
        "kind": "AES_P2_ITEM_SUBJECT_DAG",
        "graph_digest": graph.get("graph_digest"),
        "dynamic_markers": graph.get("dynamic_markers") or [],
        "items": items,
        "claim_ceiling": CLAIM_CEILING,
    }
    doc["dag_digest"] = canonical_digest(doc)
    return doc


def invalidate_items(
    old_dag: dict[str, Any],
    new_dag: dict[str, Any],
    *,
    renamed_or_deleted: list[str] | None = None,
    dynamic_import_changed: bool = False,
    cross_repo: bool = False,
) -> dict[str, Any]:
    """Compare item subjects and propagate stale invalidation to dependents."""
    old_items = old_dag.get("items") or {}
    new_items = new_dag.get("items") or {}
    changed = sorted(
        k for k in set(old_items) | set(new_items)
        if old_items.get(k, {}).get("item_subject_digest")
        != new_items.get(k, {}).get("item_subject_digest")
    )
    force_full = bool(dynamic_import_changed or cross_repo
                      or new_dag.get("dynamic_markers")
                      or old_dag.get("dynamic_markers"))
    # Reverse dependency map from old+new DAG.
    rev: dict[str, set[str]] = {}
    for items in (old_items, new_items):
        for item_id, row in items.items():
            for dep in row.get("deps") or []:
                rev.setdefault(dep, set()).add(item_id)
    invalid = set(changed)
    for extra in renamed_or_deleted or []:
        invalid.add(str(extra))
        rev.setdefault(str(extra), set())
    if force_full:
        invalid |= set(old_items) | set(new_items)
    queue = list(invalid)
    while queue:
        cur = queue.pop()
        for parent in rev.get(cur, set()):
            if parent not in invalid:
                invalid.add(parent)
                queue.append(parent)
    old_verdicts = old_dag.get("verdicts") or {}
    stale_verdicts = sorted(k for k in old_verdicts if k in invalid)
    out = {
        "schema_version": 1,
        "kind": "AES_P2_ITEM_INVALIDATION",
        "ok": not force_full,
        "force_full": force_full,
        "changed_items": changed,
        "invalidated_items": sorted(invalid),
        "stale_old_verdicts": stale_verdicts,
        "old_verdicts_rejected": len(stale_verdicts),
        "claim_ceiling": CLAIM_CEILING,
    }
    out["invalidation_digest"] = canonical_digest(out)
    return out


def build_verifier_context_doc(
    *,
    verifier_principal: str = "p2-independent-verifier",
    verifier_key_id: str = "p2-verifier-v1",
    author_principal: str = "aes-main",
    author_principals: list[str] | None = None,
) -> dict[str, Any]:
    authors = sorted(set(author_principals or [author_principal, "aes_main", "main"]))
    if not verifier_principal or verifier_principal in authors:
        raise R21Error("VERIFIER_CONTEXT_INVALID", "verifier must differ from author principals")
    body = {
        "schema_version": 1,
        "kind": "AES_P2_VERIFIER_CONTEXT",
        "verifier_principal": verifier_principal,
        "verifier_key_id": verifier_key_id,
        "trust_anchor_name": VERIFIER_ANCHOR_NAME,
        "author_principal": author_principal,
        "author_principals": authors,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["context_digest"] = canonical_digest(body)
    return body


def load_verifier_context(root: str | Path) -> dict[str, Any]:
    """Load the protected verifier identity config and check its pinned hash."""
    rootp = Path(root).resolve()
    errors: list[str] = []
    ctx_path = rootp / VERIFIER_CONTEXT_REL
    pin_path = rootp / VERIFIER_PIN_REL
    ctx: dict[str, Any] | None = None
    if not ctx_path.is_file():
        errors.append("VERIFIER_CONTEXT_MISSING")
    else:
        try:
            ctx = json.loads(ctx_path.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            errors.append("VERIFIER_CONTEXT_UNREADABLE")
            ctx = None
    if isinstance(ctx, dict):
        if ctx.get("kind") != "AES_P2_VERIFIER_CONTEXT":
            errors.append("VERIFIER_CONTEXT_KIND_INVALID")
        body = {k: v for k, v in ctx.items() if k != "context_digest"}
        if ctx.get("context_digest") != canonical_digest(body):
            errors.append("VERIFIER_CONTEXT_DIGEST_MISMATCH")
        if not isinstance(ctx.get("verifier_principal"), str) or not ctx.get("verifier_principal"):
            errors.append("VERIFIER_PRINCIPAL_MISSING")
        if not isinstance(ctx.get("verifier_key_id"), str) or not ctx.get("verifier_key_id"):
            errors.append("VERIFIER_KEY_ID_MISSING")
        if not isinstance(ctx.get("author_principal"), str) or not ctx.get("author_principal"):
            errors.append("AUTHOR_PRINCIPAL_MISSING")
        authors = ctx.get("author_principals")
        if not isinstance(authors, list) or not authors:
            errors.append("AUTHOR_PRINCIPALS_MISSING")
        else:
            if ctx.get("author_principal") not in authors:
                errors.append("AUTHOR_PRINCIPAL_NOT_LISTED")
            if ctx.get("verifier_principal") in authors or \
                    ctx.get("verifier_principal") == ctx.get("author_principal"):
                errors.append("MAKER_CHECKER_SAME_PRINCIPAL")
        if ctx.get("claim_ceiling") != CLAIM_CEILING:
            errors.append("VERIFIER_CONTEXT_CEILING_INVALID")
    ctx_sha = sha256_file(ctx_path) if ctx_path.is_file() else None
    if not pin_path.is_file():
        errors.append("VERIFIER_CONTEXT_PIN_MISSING")
    else:
        try:
            pin = json.loads(pin_path.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            pin = {}
            errors.append("VERIFIER_CONTEXT_PIN_UNREADABLE")
        pinned = pin.get("verifier_context_sha256") if isinstance(pin, dict) else None
        if not is_hex64(pinned):
            errors.append("VERIFIER_CONTEXT_NOT_PINNED")
        elif ctx_sha is None or pinned != ctx_sha:
            errors.append("VERIFIER_CONTEXT_PIN_MISMATCH")
    anchor: dict[str, Any] | None = None
    try:
        anchor = trust_anchors.load_pinned_json(VERIFIER_ANCHOR_NAME)
    except Exception as exc:  # noqa: BLE001
        errors.append("VERIFIER_TRUST_ANCHOR_MISSING:" + type(exc).__name__)
    if isinstance(anchor, dict):
        if anchor.get("kind") != "AES_P2_ITEM_VERIFIER_TRUST_ANCHOR":
            errors.append("VERIFIER_TRUST_ANCHOR_KIND_INVALID")
        if not isinstance(anchor.get("public_key_pem"), str) or not anchor.get("public_key_pem"):
            errors.append("VERIFIER_TRUST_ANCHOR_PUBLIC_KEY_MISSING")
        if isinstance(ctx, dict):
            if anchor.get("verifier_principal") != ctx.get("verifier_principal"):
                errors.append("VERIFIER_TRUST_ANCHOR_PRINCIPAL_MISMATCH")
            if anchor.get("verifier_key_id") != ctx.get("verifier_key_id"):
                errors.append("VERIFIER_TRUST_ANCHOR_KEY_ID_MISMATCH")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "context": ctx,
        "context_sha256": ctx_sha,
        "trust_anchor": anchor,
    }


def recompute_item_subject(
    root: str | Path,
    item_id: str,
    *,
    oracle_digest: str = "",
    policy_digest: str = "",
) -> dict[str, Any]:
    """Recompute one item's raw artifact digest and item subject from the tree."""
    rootp = Path(root).resolve()
    errors: list[str] = []
    if not isinstance(item_id, str) or not item_id:
        return {"ok": False, "errors": ["ITEM_ID_REQUIRED"]}
    dag = build_item_subject_dag(
        rootp, oracle_digest=oracle_digest, policy_digest=policy_digest)
    row = (dag.get("items") or {}).get(item_id)
    if not isinstance(row, dict):
        return {
            "ok": False, "errors": ["ITEM_NOT_IN_SUBJECT_MANIFEST"],
            "item_id": item_id, "dag_digest": dag.get("dag_digest"),
        }
    target = rootp / item_id
    if not target.is_file():
        errors.append("ITEM_FILE_MISSING")
        actual_sha = None
    else:
        actual_sha = sha256_file(target)
        if actual_sha != row.get("artifact_sha256"):
            errors.append("ARTIFACT_DIGEST_MISMATCH")
    subject_body = {
        "item_id": row.get("item_id"),
        "artifact_sha256": row.get("artifact_sha256"),
        "deps": row.get("deps") or [],
        "oracle_digest": row.get("oracle_digest") or "",
        "policy_digest": row.get("policy_digest") or "",
    }
    recomputed_subject = canonical_digest(subject_body)
    if recomputed_subject != row.get("item_subject_digest"):
        errors.append("ITEM_SUBJECT_DIGEST_MISMATCH")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "item_id": item_id,
        "item_subject_digest": recomputed_subject,
        "artifact_sha256": actual_sha,
        "deps": row.get("deps") or [],
        "oracle_digest": row.get("oracle_digest") or "",
        "policy_digest": row.get("policy_digest") or "",
        "dag_digest": dag.get("dag_digest"),
    }


def make_verifier_item_receipt(
    item_id: str,
    *,
    root: str | Path,
    oracle_digest: str = "",
    policy_digest: str = "",
    verdict: str = "PASS",
) -> dict[str, Any]:
    """Protected verifier recomputes the item subject from raw files and seals it."""
    if verdict not in ("PASS", "FAIL", "HOLD"):
        raise R21Error("VERDICT_INVALID", "verdict must be PASS/FAIL/HOLD")
    ctx_res = load_verifier_context(root)
    if not ctx_res.get("ok"):
        raise R21Error("VERIFIER_CONTEXT_INVALID",
                       ",".join(ctx_res.get("errors") or []))
    ctx = ctx_res["context"]
    anchor = ctx_res.get("trust_anchor")
    if not isinstance(anchor, dict) or not anchor.get("public_key_pem"):
        raise R21Error("VERIFIER_TRUST_ANCHOR_INVALID", "trusted verifier anchor missing")
    signer_path = trust_anchors.anchors_dir() / VERIFIER_SIGNER_NAME
    if not signer_path.is_file():
        raise R21Error("VERIFIER_SIGNER_KEY_MISSING", "verifier signing key not in trust anchors")
    signer_priv = signer_path.read_text(encoding="utf-8")
    pub_sha = signing.public_key_fingerprint(str(anchor["public_key_pem"]))
    rec_res = recompute_item_subject(
        root, item_id, oracle_digest=oracle_digest, policy_digest=policy_digest)
    if not rec_res.get("ok"):
        raise R21Error("ITEM_SUBJECT_RECOMPUTE_FAILED",
                       ",".join(rec_res.get("errors") or []))
    body = {
        "schema_version": 1,
        "kind": "AES_P2_ITEM_VERIFIER_RECEIPT",
        "item_id": item_id,
        "item_subject_digest": rec_res["item_subject_digest"],
        "artifact_sha256": rec_res["artifact_sha256"],
        "deps": rec_res["deps"],
        "oracle_digest": rec_res["oracle_digest"],
        "policy_digest": rec_res["policy_digest"],
        "dag_digest": rec_res["dag_digest"],
        "verifier_principal": ctx["verifier_principal"],
        "verifier_key_id": ctx["verifier_key_id"],
        "author_principal": ctx["author_principal"],
        "context_digest": ctx["context_digest"],
        "context_sha256": ctx_res["context_sha256"],
        "verifier_public_key_sha256": pub_sha,
        "verdict": verdict,
        "recomputed_from_raw": True,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    body["receipt_digest"] = canonical_digest(body)
    return signing.sign_object(
        body, private_key_pem=signer_priv,
        key_id=ctx["verifier_key_id"])


def verify_item_verifier_receipt(
    receipt: dict[str, Any],
    *,
    root: str | Path,
    expected_item_id: str | None = None,
    current_dag: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify seal, protected verifier identity, raw recomputation and staleness."""
    errors: list[str] = []
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_P2_ITEM_VERIFIER_RECEIPT":
        return {"ok": False, "errors": ["ITEM_RECEIPT_KIND_INVALID"]}
    sig_fields = ("signature", "signature_algorithm", "signature_key_id")
    body = {k: v for k, v in receipt.items()
            if k != "receipt_digest" and k not in sig_fields}
    if receipt.get("receipt_digest") != canonical_digest(body):
        errors.append("ITEM_RECEIPT_TAMPERED")
    ctx_res = load_verifier_context(root)
    errors.extend(ctx_res.get("errors") or [])
    ctx = ctx_res.get("context") or {}
    anchor = ctx_res.get("trust_anchor") or {}
    if ctx_res.get("ok") and isinstance(ctx, dict):
        for field in ("verifier_principal", "verifier_key_id", "author_principal",
                      "context_digest"):
            if receipt.get(field) != ctx.get(field):
                errors.append("ITEM_RECEIPT_VERIFIER_IDENTITY_MISMATCH:" + field)
        if receipt.get("context_sha256") != ctx_res.get("context_sha256"):
            errors.append("ITEM_RECEIPT_CONTEXT_SHA_MISMATCH")
        if receipt.get("verifier_principal") == receipt.get("author_principal") or \
                receipt.get("verifier_principal") in (ctx.get("author_principals") or []):
            errors.append("MAKER_CHECKER_SAME_PRINCIPAL")
        pub_pem = anchor.get("public_key_pem") if isinstance(anchor, dict) else None
        if not isinstance(pub_pem, str) or not pub_pem:
            errors.append("VERIFIER_PUBLIC_KEY_MISSING")
        else:
            if receipt.get("verifier_public_key_sha256") != \
                    signing.public_key_fingerprint(pub_pem):
                errors.append("VERIFIER_PUBLIC_KEY_SHA_MISMATCH")
            if receipt.get("signature_key_id") != ctx.get("verifier_key_id"):
                errors.append("VERIFIER_SIGNATURE_KEY_ID_MISMATCH")
            if not signing.verify_object_signature(receipt, public_key_pem=pub_pem):
                errors.append("ITEM_RECEIPT_VERIFIER_SIGNATURE_INVALID")
    if receipt.get("recomputed_from_raw") is not True:
        errors.append("RECOMPUTED_FROM_RAW_FLAG_MISSING")
    if receipt.get("verdict") not in ("PASS", "FAIL", "HOLD"):
        errors.append("VERDICT_INVALID")
    elif receipt.get("verdict") != "PASS":
        errors.append("ITEM_VERDICT_NOT_PASS")
    if receipt.get("old_subject_verdict") is True or receipt.get("stale_subject") is True:
        errors.append("OLD_ITEM_VERDICT_REUSED")
    item_id = receipt.get("item_id")
    if not isinstance(item_id, str) or not item_id:
        errors.append("ITEM_ID_REQUIRED")
    if expected_item_id is not None and item_id != expected_item_id:
        errors.append("ITEM_ID_MISMATCH")
    rec_res: dict[str, Any] = {}
    if isinstance(item_id, str) and item_id:
        try:
            rec_res = recompute_item_subject(
                root, item_id,
                oracle_digest=str(receipt.get("oracle_digest") or ""),
                policy_digest=str(receipt.get("policy_digest") or ""))
        except Exception as exc:  # noqa: BLE001
            rec_res = {"ok": False,
                       "errors": [f"ITEM_SUBJECT_RECOMPUTE_FAILED:{type(exc).__name__}"]}
        errors.extend("ITEM_SUBJECT:" + e for e in (rec_res.get("errors") or []))
        for field in ("item_subject_digest", "artifact_sha256", "deps",
                      "oracle_digest", "policy_digest"):
            if receipt.get(field) != rec_res.get(field):
                errors.append("ITEM_SUBJECT_STALE_OR_MISMATCH:" + field)
        if isinstance(current_dag, dict):
            row = (current_dag.get("items") or {}).get(item_id)
            if not isinstance(row, dict):
                errors.append("ITEM_NOT_IN_CURRENT_DAG")
            elif row.get("item_subject_digest") != receipt.get("item_subject_digest") or \
                    row.get("artifact_sha256") != receipt.get("artifact_sha256"):
                errors.append("OLD_ITEM_VERDICT_REUSED")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "item_id": item_id,
        "item_subject_digest": receipt.get("item_subject_digest"),
        "recomputed_item_subject_digest": rec_res.get("item_subject_digest"),
        "verdict": receipt.get("verdict"),
        "context_digest": ctx.get("context_digest") if isinstance(ctx, dict) else None,
    }


__all__ = [
    "VERIFIER_CONTEXT_REL", "VERIFIER_PIN_REL",
    "build_item_subject_dag", "build_verifier_context_doc",
    "invalidate_items", "load_verifier_context",
    "make_verifier_item_receipt", "recompute_item_subject",
    "verify_item_verifier_receipt",
]
