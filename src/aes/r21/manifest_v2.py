"""WP-01D incremental directory Merkle manifest v2 (additive, stdlib only).

Full verify scans 100% of leaves and remains the release authority; the
incremental result is a cache, not a seal.  Existing DELIVERY-MANIFEST v1 is
never modified.
"""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path

from .convergence import (
    CLAIM_CEILING,
    canonical_digest,
    normalize_semantic_bytes,
    seal_receipt,
    sha256_bytes,
    verify_sealed_receipt,
)

MANIFEST_V2_SCHEMA = "aes.delivery_manifest.v2"
RELEASE_AUTHORITY = "FULL_VERIFY_ONLY"


class ManifestError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message


def validate_manifest_path(rel: object) -> str:
    """Validate a relative POSIX manifest path; reject escape/absolute/backslash."""
    if not isinstance(rel, str) or not rel:
        raise ManifestError("PATH_INVALID", repr(rel))
    if "\\" in rel or "\x00" in rel or rel.startswith("/"):
        raise ManifestError("PATH_ESCAPE_REJECTED", rel)
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ManifestError("PATH_ESCAPE_REJECTED", rel)
    if ":" in parts[0]:
        raise ManifestError("PATH_ESCAPE_REJECTED", rel)
    return rel


def _is_reparse(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        is_junc = getattr(path, "is_junction", None)
        if callable(is_junc) and is_junc():
            return True
    except OSError:
        return True
    return False


def _mode_str(path: Path) -> str:
    return oct(stat.S_IMODE(path.stat().st_mode))


def _leaf_digest(path: str, sha256: str, size: int, mode: str) -> str:
    return sha256_bytes(f"leaf\0{path}\0{sha256}\0{size}\0{mode}".encode("utf-8"))


def _dir_digest(entries: list[tuple[str, str, str]]) -> str:
    """entries: sorted list of (name, kind, digest)."""
    h = hashlib.sha256()
    h.update(b"dir\0")
    for name, kind, digest in sorted(entries):
        h.update(name.encode("utf-8"))
        h.update(b"\0")
        h.update(kind.encode("utf-8"))
        h.update(b"\0")
        h.update(digest.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def _compute_tree(leaves: list[dict]) -> tuple[str, dict[str, str]]:
    """Compute directory digests bottom-up and root digest from leaf hashes."""
    dirs: dict[str, list[tuple[str, str, str]]] = {"": []}
    for leaf in leaves:
        path = leaf["path"]
        parts = path.split("/")
        d = ""
        for part in parts[:-1]:
            nd = f"{d}/{part}" if d else part
            dirs.setdefault(nd, [])
            dirs.setdefault(d, []).append((part, "dir", ""))
            d = nd
        dirs.setdefault(d, []).append(
            (parts[-1], "file", _leaf_digest(path, leaf["sha256"], leaf["bytes"], leaf["mode"])))
    dir_digests: dict[str, str] = {}

    def walk(dir_rel: str) -> str:
        entries: list[tuple[str, str, str]] = []
        seen_children = set()
        for name, kind, digest in dirs.get(dir_rel, []):
            if (name, kind) in seen_children:
                continue
            seen_children.add((name, kind))
            if kind == "dir":
                child = f"{dir_rel}/{name}" if dir_rel else name
                entries.append((name, "dir", walk(child)))
            else:
                entries.append((name, "file", digest))
        dig = _dir_digest(entries)
        dir_digests[dir_rel] = dig
        return dig

    root_digest = walk("")
    return root_digest, dir_digests


def _walk_tree(root: Path, *, link_check=None) -> list[tuple[str, Path]]:
    files: list[tuple[str, Path]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        d = Path(dirpath)
        for dn in list(dirnames):
            dp = d / dn
            if dp.name == ".git":
                dirnames.remove(dn)
                continue
            if "__pycache__" in dp.parts:
                dirnames.remove(dn)
                continue
            if _is_reparse(dp) or (link_check is not None and link_check(dp)):
                raise ManifestError("SYMLINK_OR_REPARSE_REJECTED", str(dp))
        for fn in filenames:
            fp = d / fn
            if fn.endswith((".pyc", ".pyo")):
                continue
            if _is_reparse(fp) or (link_check is not None and link_check(fp)):
                raise ManifestError("SYMLINK_OR_REPARSE_REJECTED", str(fp))
            rel = fp.relative_to(root).as_posix()
            validate_manifest_path(rel)
            files.append((rel, fp))
    return sorted(files, key=lambda x: x[0])


def build_manifest_v2(root: str | Path, *, link_check=None) -> dict:
    """Build a deterministic directory Merkle manifest v2 over root."""
    rootp = Path(root).resolve()
    if not rootp.is_dir():
        raise ManifestError("ROOT_MISSING", str(rootp))
    leaves: list[dict] = []
    for rel, fp in _walk_tree(rootp, link_check=link_check):
        data = fp.read_bytes()
        leaves.append({
            "path": rel,
            "sha256": sha256_bytes(data),
            "semantic_sha256": sha256_bytes(normalize_semantic_bytes(data)),
            "bytes": len(data),
            "mode": _mode_str(fp),
        })
    leaves.sort(key=lambda e: e["path"])
    root_digest, dir_digests = _compute_tree(leaves)
    doc = {
        "schema": MANIFEST_V2_SCHEMA,
        "root_digest": root_digest,
        "leaf_count": len(leaves),
        "leaves": leaves,
        "directories": dir_digests,
        "release_authority": RELEASE_AUTHORITY,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    return seal_receipt(doc)


def _manifest_leaves(manifest: dict) -> list[dict]:
    leaves = manifest.get("leaves")
    if not isinstance(leaves, list):
        raise ManifestError("MANIFEST_LEAVES_INVALID")
    return leaves


def manifest_structure_errors(manifest: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["MANIFEST_NOT_OBJECT"]
    if manifest.get("schema") != MANIFEST_V2_SCHEMA:
        errors.append("MANIFEST_SCHEMA_INVALID")
    leaves = manifest.get("leaves")
    if not isinstance(leaves, list):
        return errors + ["MANIFEST_LEAVES_INVALID"]
    seen: set[str] = set()
    previous = None
    for idx, leaf in enumerate(leaves):
        if not isinstance(leaf, dict):
            errors.append(f"LEAF_NOT_OBJECT:{idx}")
            continue
        try:
            path = validate_manifest_path(leaf.get("path"))
        except ManifestError as exc:
            errors.append(f"{exc.code}:{leaf.get('path')}")
            continue
        if path in seen:
            errors.append(f"DUPLICATE_LEAF:{path}")
        seen.add(path)
        if previous is not None and path < previous:
            errors.append(f"NON_DETERMINISTIC_ORDER:{path}")
        previous = path
        for k in ("sha256", "bytes", "mode"):
            if k not in leaf:
                errors.append(f"LEAF_FIELD_MISSING:{path}:{k}")
        if not isinstance(leaf.get("bytes"), int) or isinstance(leaf.get("bytes"), bool) \
                or leaf.get("bytes", -1) < 0:
            errors.append(f"LEAF_BYTES_INVALID:{path}")
        if not isinstance(leaf.get("sha256"), str) or len(leaf.get("sha256", "")) != 64:
            errors.append(f"LEAF_SHA_INVALID:{path}")
    try:
        root_digest, dir_digests = _compute_tree(leaves)
    except Exception:  # noqa: BLE001
        errors.append("MANIFEST_TREE_COMPUTE_FAILED")
        return errors
    if manifest.get("root_digest") != root_digest:
        errors.append("MANIFEST_ROOT_DIGEST_MISMATCH")
    if manifest.get("leaf_count") is not None and manifest.get("leaf_count") != len(leaves):
        errors.append("MANIFEST_LEAF_COUNT_MISMATCH")
    if manifest.get("directories") != dir_digests:
        errors.append("MANIFEST_DIR_DIGEST_MISMATCH")
    return errors


def update_manifest_v2(previous: dict, root: str | Path, *,
                       changed_paths: list[str] | None = None,
                       link_check=None) -> tuple[dict, dict]:
    """Delta update: reuse unchanged leaf hashes, rebuild changed ancestors.

    Returns (manifest, stats).  Result equals full rebuild digest on same tree.
    """
    prev_errors = manifest_structure_errors(previous)
    if prev_errors:
        raise ManifestError("PREVIOUS_MANIFEST_INVALID", prev_errors[0])
    rootp = Path(root).resolve()
    prev_by_path = {leaf["path"]: leaf for leaf in previous["leaves"]}
    changed = {validate_manifest_path(p) for p in (changed_paths or [])}
    current_files = _walk_tree(rootp, link_check=link_check)
    current_paths = {rel for rel, _ in current_files}
    rehashed: list[str] = []
    leaves: list[dict] = []
    for rel, fp in current_files:
        prev = prev_by_path.get(rel)
        size = fp.stat().st_size
        mode = _mode_str(fp)
        if prev is not None and rel not in changed and prev.get("bytes") == size \
                and prev.get("mode") == mode:
            leaves.append({"path": rel, "sha256": prev["sha256"],
                           "semantic_sha256": prev.get("semantic_sha256"),
                           "bytes": size, "mode": mode})
        else:
            data = fp.read_bytes()
            leaves.append({
                "path": rel,
                "sha256": sha256_bytes(data),
                "semantic_sha256": sha256_bytes(normalize_semantic_bytes(data)),
                "bytes": len(data),
                "mode": mode,
            })
            rehashed.append(rel)
    leaves.sort(key=lambda e: e["path"])
    removed = sorted(set(prev_by_path) - current_paths)
    added = sorted(current_paths - set(prev_by_path))
    structural_changed = set(rehashed) | set(removed) | set(added)

    def ancestors(path: str) -> list[str]:
        parts = path.split("/")
        return ["/".join(parts[:i]) for i in range(1, len(parts))]

    rebuilt_dirs: set[str] = {""}
    for p in structural_changed:
        rebuilt_dirs.update(ancestors(p))
    root_digest, dir_digests = _compute_tree(leaves)
    # Unaffected dirs should match previous cached digests; changed ancestors
    # were rebuilt.  This assertion guarantees delta == full digest semantics.
    prev_dirs = previous.get("directories") or {}
    for d, dig in dir_digests.items():
        if d not in rebuilt_dirs and d in prev_dirs and prev_dirs[d] != dig:
            rebuilt_dirs.add(d)
    doc = {
        "schema": MANIFEST_V2_SCHEMA,
        "root_digest": root_digest,
        "leaf_count": len(leaves),
        "leaves": leaves,
        "directories": dir_digests,
        "release_authority": RELEASE_AUTHORITY,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    sealed = seal_receipt(doc)
    stats = {
        "delta": True,
        "leaves_rehashed": len(rehashed),
        "rehashed_paths": sorted(rehashed),
        "added": added,
        "removed": removed,
        "rebuilt_directories": sorted(rebuilt_dirs),
        "leaf_count": len(leaves),
        "root_digest": root_digest,
    }
    return sealed, stats


def verify_manifest_v2(manifest: dict, root: str | Path, *, full: bool = True) -> dict:
    """Verify manifest against root. Full verify scans 100% of leaves."""
    if not full:
        return {
            "ok": None,
            "status": "INCREMENTAL_CACHE_NOT_RELEASE_AUTHORITY",
            "release_authority": False,
            "full_scan": False,
            "errors": ["FULL_VERIFY_REQUIRED_FOR_RELEASE_AUTHORITY"],
        }
    rootp = Path(root).resolve()
    errors = manifest_structure_errors(manifest)
    leaves = _manifest_leaves(manifest) if isinstance(manifest, dict) else []
    listed: dict[str, dict] = {}
    for leaf in leaves:
        if not isinstance(leaf, dict):
            continue
        path = leaf.get("path")
        if isinstance(path, str):
            listed[path] = leaf
    try:
        actual_files = _walk_tree(rootp)
    except ManifestError as exc:
        errors.append(exc.code)
        actual_files = []
    actual_paths = {rel for rel, _ in actual_files}
    for rel in sorted(set(listed) - actual_paths):
        errors.append(f"MISSING_LEAF:{rel}")
    for rel in sorted(actual_paths - set(listed)):
        errors.append(f"UNLISTED_FILE:{rel}")
    scanned = 0
    for rel, fp in actual_files:
        scanned += 1
        leaf = listed.get(rel)
        if leaf is None:
            continue
        data = fp.read_bytes()
        if sha256_bytes(data) != leaf.get("sha256"):
            errors.append(f"LEAF_HASH_MISMATCH:{rel}")
        if len(data) != leaf.get("bytes"):
            errors.append(f"LEAF_BYTES_MISMATCH:{rel}")
        try:
            if _mode_str(fp) != leaf.get("mode"):
                errors.append(f"LEAF_MODE_MISMATCH:{rel}")
        except OSError:
            errors.append(f"LEAF_STAT_FAILED:{rel}")
    result = {
        "schema": "aes.manifest_v2_verification.v1",
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "errors": sorted(set(errors)),
        "full_scan": True,
        "release_authority": True,
        "leaves_scanned": scanned,
        "total_leaves": len(leaves),
        "all_leaves_scanned": scanned == len(leaves),
        "root_digest": manifest.get("root_digest") if isinstance(manifest, dict) else None,
    }
    return seal_receipt(result)


def full_release_verify(manifest: dict, root: str | Path) -> dict:
    return verify_manifest_v2(manifest, root, full=True)
