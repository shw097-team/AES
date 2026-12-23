"""Deterministic delivery manifest build/verify (read-only verification)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path

_SKIP_DIR_NAMES = {"__pycache__", ".pytest_cache", ".git", ".mypy_cache", ".venv"}
_SHA64 = re.compile(r"^[0-9a-f]{64}$")


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _safe_rel(rel: str) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel:
        return False
    if rel.startswith("/"):
        return False
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return False
    return p.as_posix() == rel


def _is_link(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        st = path.lstat()
        attrs = getattr(st, "st_file_attributes", 0)
        flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        return bool(attrs & flag)
    except OSError:
        return True


def _walk(root: Path):
    files: dict[str, Path] = {}
    links: list[str] = []

    def walk(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name.casefold())
        except OSError:
            return
        for entry in entries:
            p = Path(entry.path)
            rel = p.relative_to(root).as_posix()
            if _is_link(p):
                links.append(rel)
                continue
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_file = entry.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_dir:
                if entry.name in _SKIP_DIR_NAMES:
                    continue
                walk(p)
            elif is_file:
                files[rel] = p

    walk(root)
    return dict(sorted(files.items())), sorted(links)


def _normalize_excludes(exclude: list[str] | None) -> set[str]:
    out: set[str] = set()
    for item in exclude or []:
        if not isinstance(item, str):
            raise ValueError("UNSAFE_EXCLUDE: exclude 必須是字串")
        raw = item.strip().replace("\\", "/")
        if not raw or raw.startswith("/") or ":" in raw:
            raise ValueError(f"UNSAFE_EXCLUDE: {item!r}")
        s = "/".join(part for part in raw.split("/") if part not in ("", "."))
        if not s or any(part == ".." for part in s.split("/")):
            raise ValueError(f"UNSAFE_EXCLUDE: {item!r}")
        out.add(s)
    return out


def build_manifest(run_dir: str | Path, out: str | Path,
                   exclude: list[str] | None = None) -> dict:
    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise ValueError(f"run_dir missing: {root}")
    out_path = Path(out).resolve()
    try:
        out_rel = out_path.relative_to(root).as_posix()
    except ValueError:
        out_rel = None
    skip = _normalize_excludes(exclude)
    if out_rel is not None:
        skip.add(out_rel)
    all_files, links = _walk(root)
    entries = []
    total = 0
    for rel, p in all_files.items():
        if rel in skip:
            continue
        size = p.stat().st_size
        entries.append({"path": rel, "sha256": sha256_file(p), "bytes": size})
        total += size
    issues = ["UNSAFE_LINK:" + rel for rel in links]
    manifest = {
        "schema_version": 1,
        "kind": "AES_DELIVERY_MANIFEST",
        "created_at": _utcnow(),
        "file_count": len(entries),
        "total_bytes": total,
        "files": entries,
        "excluded": sorted(skip),
        "issues": issues,
        "ok": not issues,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": not issues, "issues": issues, "manifest_ref": out_path.name,
            "file_count": len(entries), "total_bytes": total,
            "links_skipped": links, "manifest_sha256": sha256_file(out_path)}


def verify_manifest(manifest_path: str | Path, run_dir: str | Path) -> dict:
    root = Path(run_dir).resolve()
    mp = Path(manifest_path).resolve()
    errors: list[str] = []
    missing: list[str] = []
    unlisted: list[str] = []
    hash_mismatch: list[str] = []
    bytes_mismatch: list[str] = []
    unsafe_paths: list[str] = []
    duplicates: list[str] = []
    if not mp.is_file():
        return {"ok": False, "errors": ["MANIFEST_MISSING"]}
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"MANIFEST_INVALID:{exc}"]}
    if not isinstance(manifest, dict):
        return {"ok": False, "errors": ["MANIFEST_NOT_OBJECT"]}
    if manifest.get("kind") != "AES_DELIVERY_MANIFEST":
        errors.append("MANIFEST_KIND_INVALID")
    if manifest.get("schema_version") != 1:
        errors.append("SCHEMA_VERSION_INVALID")
    files_list = manifest.get("files")
    if not isinstance(files_list, list):
        errors.append("FILES_NOT_LIST")
        files_list = []
    try:
        manifest_rel = mp.relative_to(root).as_posix()
    except ValueError:
        manifest_rel = None
    listed: dict[str, tuple[str, int]] = {}
    listed_bytes = 0
    for entry in files_list:
        if not isinstance(entry, dict):
            errors.append("FILE_ROW_INVALID")
            continue
        rel = entry.get("path")
        if not isinstance(rel, str) or not _safe_rel(rel):
            unsafe_paths.append(str(rel))
            continue
        if rel in listed:
            duplicates.append(rel)
            continue
        digest = entry.get("sha256")
        size = entry.get("bytes")
        if not isinstance(digest, str) or not _SHA64.match(digest):
            errors.append("SHA256_INVALID:" + rel)
            digest = ""
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            errors.append("BYTES_INVALID:" + rel)
            size = 0
        listed[rel] = (digest, size)
        listed_bytes += size
    excluded = manifest.get("excluded") or []
    excluded_set: set[str] = set()
    if not isinstance(excluded, list):
        errors.append("EXCLUDED_NOT_LIST")
        excluded = []
    for item in excluded:
        if isinstance(item, str) and _safe_rel(item):
            harness_allowed = {"DELIVERY-MANIFEST.json", "MANIFEST.json",
                               "REVIEW-BRIEF.json", "snapshot-MANIFEST.json"}
            evidence_allowed = {
                "evidence/r12/full-scope/snapshot-MANIFEST.json",
                "evidence/r12/full-scope/prior-round1/fsar-review.json",
                "evidence/r12/full-scope/prior-round1/fsar-review-raw.md",
                "evidence/r14/full-scope/snapshot-MANIFEST.json",
                "evidence/r14/full-scope/fsar-review.json",
                "evidence/r14/full-scope/acceptance-result.json",
                "evidence/r14/full-scope/mission-acceptance-e2e.json",
                "evidence/v1/delivery/remote-readback.json",
                "evidence/v1/delivery/manifest-verify.json",
                "evidence/v1/delivery/delivery-verification.json"}
            if item in listed:
                excluded_set.add(item)
                continue
            if item == manifest_rel or item == "delivery-manifest.json" \
                    or item in harness_allowed or item in evidence_allowed:
                excluded_set.add(item)
                continue
            protected_prefix = ("src/", "AMBP/", "core/", "tests/", "scripts/",
                                "release/", "docs/", ".github/", ".codex/", "gpt-upgrade-",
                                "plugin-dist/", "evidence/")
            protected_exact = {"README.md", "AGENTS.md", "CLOSEOUT.md", "HANDOFF.md",
                               "RELEASE-v0.11.0.md", "pyproject.toml", ".gitignore",
                               ".gitattributes", "requirements-aes-ci.lock"}
            if "/" not in item or item.startswith(protected_prefix) or item in protected_exact:
                errors.append("EXCLUDED_PROTECTED_PATH:" + item)
            else:
                excluded_set.add(item)
        else:
            errors.append("EXCLUDED_PATH_UNSAFE")
    if manifest_rel is not None and manifest_rel in listed:
        errors.append("MANIFEST_SELF_LISTED:" + manifest_rel)
    for rel in sorted(set(listed) & excluded_set):
        errors.append("LISTED_AND_EXCLUDED:" + rel)
    actual_files, links = _walk(root)
    for rel, p in actual_files.items():
        if manifest_rel is not None and rel == manifest_rel:
            continue
        if rel not in listed:
            if rel in excluded_set:
                continue
            unlisted.append(rel)
            continue
        digest, size = listed[rel]
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            hash_mismatch.append(rel)
        if len(data) != size:
            bytes_mismatch.append(rel)
    for rel in listed:
        if rel not in actual_files:
            missing.append(rel)
    if manifest.get("file_count") != len(listed):
        errors.append("FILE_COUNT_MISMATCH")
    if manifest.get("total_bytes") != listed_bytes:
        errors.append("TOTAL_BYTES_MISMATCH")
    if duplicates:
        errors.append("DUPLICATE_PATH")
    if links:
        unsafe_paths.extend(links)
    if manifest.get("issues"):
        errors.extend("MANIFEST_ISSUE:" + str(x) for x in manifest["issues"])
    ok = not any([errors, missing, unlisted, hash_mismatch, bytes_mismatch, unsafe_paths, duplicates])
    verified = len(set(listed) - set(missing) - set(hash_mismatch) - set(bytes_mismatch))
    return {
        "ok": ok,
        "file_count_manifest": manifest.get("file_count"),
        "files_verified": verified,
        "missing": missing,
        "unlisted": unlisted,
        "hash_mismatch": hash_mismatch,
        "bytes_mismatch": bytes_mismatch,
        "unsafe_paths": unsafe_paths,
        "duplicates": duplicates,
        "errors": errors,
    }

def verify_remote_readback(record: dict, *, expected_commit: str, expected_tag: str) -> dict:
    """LOOP-10: remote readback must prove CI/release for the CURRENT head SHA."""
    errors: list[str] = []
    if not isinstance(record, dict) or record.get("kind") != "AES_REMOTE_READBACK":
        return {"ok": False, "errors": ["READBACK_KIND_INVALID"]}
    if record.get("main_matches") is not True:
        errors.append("MAIN_MISMATCH")
    if record.get("local_main") != expected_commit or record.get("remote_main") != expected_commit:
        errors.append("MAIN_COMMIT_MISMATCH")
    if record.get("tag") != expected_tag \
            or record.get("local_tag_commit") != expected_commit \
            or record.get("remote_tag_commit") != expected_commit:
        errors.append("TAG_COMMIT_MISMATCH")
    runs = [r for r in (record.get("actions_runs") or [])
            if isinstance(r, dict) and r.get("head_sha") == expected_commit]
    if not runs:
        errors.append("CI_RUN_MISSING_FOR_CURRENT_HEAD")
    for r in runs:
        if r.get("status") != "completed" or r.get("conclusion") != "success":
            errors.append(f"CI_NOT_GREEN:{r.get('conclusion')}")
    checks = [c for c in (record.get("check_runs") or []) if isinstance(c, dict)]
    if not checks or any(c.get("status") != "completed" or c.get("conclusion") != "success"
                         for c in checks):
        errors.append("CHECK_NOT_GREEN")
    rel = record.get("release")
    if not isinstance(rel, dict) or rel.get("tag_name") != expected_tag:
        errors.append("RELEASE_TAG_MISMATCH")
    else:
        assets = [a for a in (rel.get("assets") or []) if isinstance(a, dict)]
        if not any(a.get("state") == "uploaded" and str(a.get("name", "")).endswith(".zip")
                   for a in assets):
            errors.append("RELEASE_ASSET_MISSING")
    return {"ok": not errors, "errors": sorted(set(errors))}
