"""Deterministic delivery manifest build/verify (read-only verification)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(rel: str) -> bool:
    if not rel or "\\" in rel:
        return False
    p = Path(rel)
    return not p.is_absolute() and ".." not in p.parts and ":" not in rel


def build_manifest(run_dir: str | Path, out: str | Path,
                   exclude: list[str] | None = None) -> dict:
    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise ValueError(f"run_dir missing: {root}")
    out_path = Path(out).resolve()
    skip = {"delivery-manifest.json"} | set(exclude or [])
    entries = []
    total = 0
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or ".pytest_cache" in p.parts or ".git" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        if p.name in skip or rel == "DELIVERY-MANIFEST.json":
            continue
        size = p.stat().st_size
        entries.append({"path": rel, "sha256": sha256_file(p), "bytes": size})
        total += size
    manifest = {
        "schema_version": 1,
        "kind": "AES_DELIVERY_MANIFEST",
        "created_at": _utcnow(),
        "file_count": len(entries),
        "total_bytes": total,
        "files": entries,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "manifest_ref": out_path.name, "file_count": len(entries),
            "total_bytes": total, "manifest_sha256": sha256_file(out_path)}


def verify_manifest(manifest_path: str | Path, run_dir: str | Path) -> dict:
    root = Path(run_dir).resolve()
    mp = Path(manifest_path).resolve()
    errors: list[str] = []
    missing: list[str] = []
    unlisted: list[str] = []
    hash_mismatch: list[str] = []
    bytes_mismatch: list[str] = []
    unsafe_paths: list[str] = []
    if not mp.is_file():
        return {"ok": False, "errors": ["MANIFEST_MISSING"]}
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"MANIFEST_INVALID:{exc}"]}
    if manifest.get("kind") != "AES_DELIVERY_MANIFEST":
        errors.append("MANIFEST_KIND_INVALID")
    listed: set[str] = set()
    for entry in manifest.get("files") or []:
        rel = entry.get("path")
        if not isinstance(rel, str) or not _safe_rel(rel):
            unsafe_paths.append(str(rel))
            continue
        listed.add(rel)
        target = root / rel
        if not target.is_file():
            missing.append(rel)
            continue
        actual_size = target.stat().st_size
        if actual_size != entry.get("bytes"):
            bytes_mismatch.append(rel)
        if sha256_file(target) != entry.get("sha256"):
            hash_mismatch.append(rel)
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if "__pycache__" in p.parts or ".pytest_cache" in p.parts or ".git" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        if p.name in ("delivery-manifest.json", "DELIVERY-MANIFEST.json") or rel == "delivery-manifest.json":
            continue
        if rel not in listed:
            unlisted.append(rel)
    ok = not any([errors, missing, unlisted, hash_mismatch, bytes_mismatch, unsafe_paths])
    return {
        "ok": ok,
        "file_count_manifest": manifest.get("file_count"),
        "files_verified": len(listed) - len(missing),
        "missing": missing,
        "unlisted": unlisted,
        "hash_mismatch": hash_mismatch,
        "bytes_mismatch": bytes_mismatch,
        "unsafe_paths": unsafe_paths,
        "errors": errors,
    }
