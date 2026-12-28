"""32-source intent constitution and cross-revision lineage checks."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING

DENOMINATOR = 32
EXPECTED_ORIGINAL_DOCUMENT = "AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md"


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def build_source_manifest(workspace: str | Path) -> dict[str, Any]:
    """Inventory the 32 distinct source documents (dedupe by SHA-256)."""
    ws = Path(workspace)
    root = ws / "source/歷史原始意圖／原意／討論／方案／報告／藍圖"
    audit = ws / "source/AUDIT" / EXPECTED_ORIGINAL_DOCUMENT
    rows: list[dict[str, Any]] = []
    seen: dict[str, dict[str, Any]] = {}
    for p in sorted(root.rglob("*.md")):
        if not p.is_file():
            continue
        digest = sha256_file(p)
        if digest in seen:
            seen[digest].setdefault("duplicates", []).append(p.relative_to(ws).as_posix())
            continue
        row = {
            "source_id": p.relative_to(root).as_posix(),
            "path": p.relative_to(ws).as_posix(),
            "sha256": digest,
            "bytes": p.stat().st_size,
            "duplicates": [],
        }
        seen[digest] = row
        rows.append(row)
    if audit.is_file():
        digest = sha256_file(audit)
        if digest not in seen:
            row = {
                "source_id": EXPECTED_ORIGINAL_DOCUMENT,
                "path": audit.relative_to(ws).as_posix(),
                "sha256": digest,
                "bytes": audit.stat().st_size,
                "duplicates": [],
                "role": "AUDIT_ORIGINAL",
            }
            seen[digest] = row
            rows.append(row)
        else:
            seen[digest].setdefault("audit_mirror_paths", []).append(
                audit.relative_to(ws).as_posix()
            )
    if len(rows) != DENOMINATOR:
        raise ValueError(f"SOURCE_DENOMINATOR_MISMATCH:{len(rows)}!={DENOMINATOR}")
    manifest = {
        "schema_version": 1,
        "kind": "AES_R23_INTENT_SOURCE_MANIFEST",
        "denominator_basis": "32 distinct files (31 formal-tree crosswalk originals + 1 source/AUDIT original; same-SHA copies deduped)",
        "file_count": len(rows),
        "unique_sha256_count": len({r["sha256"] for r in rows}),
        "duplicate_sha256_count": sum(len(r.get("duplicates", [])) for r in rows),
        "sources": rows,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    manifest["manifest_digest"] = canonical_digest(manifest)
    return manifest


def constitution_atoms(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """One enduring MUST atom per distinct source plus work-order atom."""
    atoms: list[dict[str, Any]] = []
    for row in manifest.get("sources", []):
        sid = row["source_id"]
        atoms.append({
            "atom_id": "CONST-" + hashlib.sha256(sid.encode()).hexdigest()[:12],
            "modality": "MUST",
            "stable_id": "AES-CONSTITUTION:" + row["sha256"][:16],
            "text": f"Preserve and honor original Owner intent source {sid} "
                    f"(sha256 {row['sha256']}).",
            "source_sha256": row["sha256"],
            "evidence_ref": row["path"],
            "status": "ACTIVE",
            "supersedes": [],
        })
    atoms.append({
        "atom_id": "WORKORDER-AES-P0-RCA-2026-12-27-01",
        "modality": "MUST",
        "stable_id": "AES-P0-RCA-2026-12-27-01",
        "text": "Complete all P0-0..P0-9 items, behavioral acceptance, fresh read-only review, additive freezes and readback without asking the Owner to decide technical defaults.",
        "source_sha256": manifest.get("manifest_digest"),
        "evidence_ref": "tickets/P0_修補票_AES_r22_freeze_2026-12-27.md",
        "status": "ACTIVE",
        "supersedes": [],
    })
    return atoms


def build_intent_ledger(manifest: dict[str, Any]) -> dict[str, Any]:
    atoms = constitution_atoms(manifest)
    ledger = {
        "schema_version": 1,
        "kind": "AES_R23_INTENT_CONSTITUTION_LEDGER",
        "source_manifest_digest": manifest["manifest_digest"],
        "source_count": manifest["file_count"],
        "atoms": atoms,
        "constitutional_atom_count": manifest["file_count"],
        "work_order_atom_count": 1,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    ledger["ledger_digest"] = canonical_digest(ledger)
    return ledger


def diff_ledgers(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """ADDED/PRESERVED/SUPERSEDED/UNRESOLVED diff with unauthorized DROP gate."""
    old = {a["stable_id"]: a for a in before.get("atoms", []) if "stable_id" in a}
    new = {a["stable_id"]: a for a in after.get("atoms", []) if "stable_id" in a}
    added = sorted(set(new) - set(old))
    preserved = sorted(k for k in set(old) & set(new) if old[k] == new[k])
    changed = sorted(k for k in set(old) & set(new) if old[k] != new[k])
    superseded = sorted(
        k for k in set(old) - set(new)
        if any(k in (new[n].get("supersedes") or []) for n in new)
    )
    dropped = sorted(set(old) - set(new) - set(superseded))
    unresolved = []
    for k in changed:
        unresolved.append({"stable_id": k, "reason": "CHANGED_WITHOUT_SUPERSESSION"})
    errors = []
    if dropped:
        errors.append("UNAUTHORIZED_MUST_ATOM_DROP:" + ",".join(dropped))
    if unresolved:
        errors.append("UNRESOLVED_CHANGE:" + ",".join(x["stable_id"] for x in unresolved))
    # A removal is allowed only when explicitly superseded and authorized.
    if any(k not in old for k in added):
        pass
    return {
        "schema_version": 1,
        "kind": "AES_R23_INTENT_LEDGER_DIFF",
        "added": added,
        "preserved": preserved,
        "changed": changed,
        "superseded": superseded,
        "unresolved": unresolved,
        "dropped": dropped,
        "ok": not errors,
        "errors": errors,
        "claim_ceiling": CLAIM_CEILING,
    }


__all__ = [
    "DENOMINATOR",
    "EXPECTED_ORIGINAL_DOCUMENT",
    "build_intent_ledger",
    "build_source_manifest",
    "canonical_digest",
    "constitution_atoms",
    "diff_ledgers",
    "sha256_file",
]
