"""AES v1.0.0 live binding and version-matrix verification.

This module closes CR-V1-01/CR-V1-02.  A label in a profile is never enough:
the live plugin-dist manifest, source/runtime tree and packaged archive bytes
must agree.  Metadata-only host caches are reported explicitly and are never
accepted as the runtime implementation.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

from .control_ledger import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"


class BindingError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tree_digest(root: str | Path, *, exclude: tuple[str, ...] = (".git", "__pycache__")) -> str:
    base = Path(root).resolve()
    entries = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if any(part in exclude for part in path.relative_to(base).parts):
            continue
        if path.suffix in (".pyc", ".pyo"):
            continue
        entries.append({
            "path": path.relative_to(base).as_posix(),
            "sha256": sha256_file(path),
        })
    return hashlib.sha256(
        json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def ckrs_tree_digest(root: str | Path) -> str:
    """Match CKRS's own version identity hash (path NUL sha newline)."""
    base = Path(root).resolve()
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    rows = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(part in skip_parts for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + sha256_file(path) + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        return obj if isinstance(obj, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def _git(root: Path, *args: str) -> str:
    try:
        cp = subprocess.run(
            ["git", "-c", f"safe.directory={Path(root).resolve()}",
             "-c", "safe.directory=*", *args],
            cwd=str(root), capture_output=True, text=True, timeout=15)
        return cp.stdout.strip() if cp.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def _archive_member_version(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        with zipfile.ZipFile(path) as zf:
            for name in zf.namelist():
                if name.endswith("/plugin.json") or name == "plugin.json":
                    try:
                        obj = json.loads(zf.read(name).decode("utf-8-sig"))
                    except Exception:  # noqa: BLE001
                        continue
                    if isinstance(obj, dict) and obj.get("version"):
                        return str(obj["version"])
    except Exception:  # noqa: BLE001
        return ""
    return ""


def _archive_members_verified(
    archive: Path, plugin_id: str, dist_dir: Path, rel_paths: list[str],
    archive_prefix: str | None = None,
) -> list[str]:
    errors: list[str] = []
    if not archive.is_file():
        return [f"ARCHIVE_MISSING:{plugin_id}"]
    try:
        with zipfile.ZipFile(archive) as zf:
            names = set(zf.namelist())
            for rel in rel_paths:
                prefix = plugin_id if archive_prefix is None else archive_prefix
                member = f"{prefix}/{rel}" if prefix else rel
                src = dist_dir / rel
                if member not in names:
                    errors.append(f"ARCHIVE_RUNTIME_MISSING:{plugin_id}:{rel}")
                elif src.is_file():
                    expected = src.read_bytes()
                    actual = zf.read(member)
                    if src.suffix.lower() in {
                        ".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"
                    }:
                        expected = expected.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                        actual = actual.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                    if actual != expected:
                        errors.append(f"ARCHIVE_RUNTIME_MISMATCH:{plugin_id}:{rel}")
    except Exception:  # noqa: BLE001
        errors.append(f"ARCHIVE_INVALID:{plugin_id}")
    return errors


def _find_cache_dir(plugin_id: str, version: str, marker_rel: str) -> Path | None:
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if not cache.is_dir():
        return None
    matches: list[Path] = []
    try:
        for market in sorted(cache.iterdir(), key=lambda p: p.name.casefold()):
            cand = market / plugin_id / version
            if cand.is_dir():
                matches.append(cand)
    except OSError:
        return None
    for cand in matches:
        if (cand / marker_rel).is_file():
            return cand
    return matches[0] if matches else None


def _active_archive_for(
    root: Path, plugin_id: str, manifest: dict, lock_component: dict
) -> Path | None:
    mapped = (lock_component.get("plugin_archives") or {}).get(plugin_id)
    if mapped:
        return root / mapped
    version = str(manifest.get("version") or "")
    revision = str(manifest.get("buildRevision") or "")
    if revision:
        if root.name == "AES-PA-ASES":
            return root / "plugin-dist" / f"{plugin_id}-{version}-{revision}.zip"
        if root.name == "AES-CKRS":
            return root / "releases" / f"ckrs-{version}-{revision}-skills-plugin.zip"
    if root.name == "AES-CKRS":
        return root / "releases" / f"ckrs-{version}-skills-plugin.zip"
    return root / "plugin-dist" / f"{plugin_id}.zip"


def _verify_ckrs_archive_lock(ckrs_lock: dict, archive: Path | None) -> list[str]:
    """Bind CKRS release archive bytes and size to the integration lock."""
    errors: list[str] = []
    pinned_sha = str((ckrs_lock or {}).get("plugin_archive_sha256") or "")
    if not pinned_sha:
        return ["LOCK_MISSING:CKRS_ARCHIVE_SHA256"]
    if archive is None or not archive.is_file():
        return ["ARCHIVE_MISSING:ckrs"]
    if sha256_file(archive) != pinned_sha:
        errors.append("LOCK_MISMATCH:CKRS_ARCHIVE_SHA256")
    pinned_bytes = (ckrs_lock or {}).get("plugin_archive_bytes")
    if not isinstance(pinned_bytes, int) or isinstance(pinned_bytes, bool):
        errors.append("LOCK_MISSING:CKRS_ARCHIVE_BYTES")
    elif archive.stat().st_size != pinned_bytes:
        errors.append("LOCK_MISMATCH:CKRS_ARCHIVE_BYTES")
    return errors


def _ckrs_dist_lock_errors(ckrs_dist: Path, ckrs_lock: dict) -> list[str]:
    """Accept only exact pinned CRLF-checkout or LF-official-CKRS ZIP bytes.

    The official CKRS GPT Chat ZIP is LF-normalized while the author checkout
    has a small set of CRLF files.  Both exact identities are pinned in
    AES.lock.json; mixed/unpinned variants still fail closed.
    """
    errors: list[str] = []
    raw_manifest = str((ckrs_lock or {}).get("plugin_manifest_sha256") or "")
    lf_manifest = str((ckrs_lock or {}).get("plugin_manifest_lf_sha256") or "")
    if not raw_manifest:
        errors.append("LOCK_MISSING:CKRS_MANIFEST_SHA256")
    elif not lf_manifest:
        errors.append("LOCK_MISSING:CKRS_MANIFEST_LF_SHA256")
    elif not (ckrs_dist / "plugin.json").is_file() \
            or sha256_file(ckrs_dist / "plugin.json") not in (raw_manifest, lf_manifest):
        errors.append("LOCK_MISMATCH:CKRS_MANIFEST_SHA256")
    raw_tree = str((ckrs_lock or {}).get("plugin_tree_sha256") or "")
    lf_tree = str((ckrs_lock or {}).get("plugin_tree_lf_sha256") or "")
    if not raw_tree:
        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE")
    elif not lf_tree:
        errors.append("LOCK_MISSING:CKRS_PLUGIN_TREE_LF")
    elif ckrs_tree_digest(ckrs_dist) not in (raw_tree, lf_tree):
        errors.append("LOCK_MISMATCH:CKRS_PLUGIN_TREE")
    return errors


def _plugin_entry(
    plugin_id: str,
    declared: str,
    *,
    dist_dir: Path | None,
    archive: Path | None,
    source_version: str,
    runtime_source: Path | None,
    required_runtime_paths: list[str] | None = None,
    cache_dir: Path | None,
    archive_prefix: str | None = None,
) -> dict:
    dist_manifest = _read_json(dist_dir / "plugin.json") if dist_dir else {}
    cache_manifest = _read_json(cache_dir / "plugin.json") if cache_dir else {}
    dist_version = str(dist_manifest.get("version") or "")
    cache_version = str(cache_manifest.get("version") or "")
    archive_version = _archive_member_version(archive) if archive else ""
    cache_is_metadata_only = bool(
        cache_dir and cache_manifest and not (
            (cache_dir / "scripts").is_dir() or (cache_dir / "src").is_dir() or (cache_dir / "runtime").is_dir()
        )
    )
    errors: list[str] = []
    if dist_version != declared:
        errors.append(f"LABEL_MISMATCH:{plugin_id}:declared={declared}:dist={dist_version}")
    if archive is not None:
        if not archive.is_file():
            errors.append(f"ARCHIVE_MISSING:{plugin_id}")
        elif archive_version != declared:
            errors.append(
                f"ARCHIVE_VERSION_MISMATCH:{plugin_id}:declared={declared}:archive={archive_version}"
            )
    if cache_dir is not None and cache_manifest and cache_version != declared:
        errors.append(f"CACHE_VERSION_MISMATCH:{plugin_id}:declared={declared}:cache={cache_version}")
    if runtime_source is None or not runtime_source.is_file():
        errors.append(f"RUNTIME_SOURCE_MISSING:{plugin_id}")
    if runtime_source is not None and cache_dir is not None and runtime_source.resolve().is_relative_to(cache_dir.resolve()):
        errors.append(f"CACHE_USED_AS_RUNTIME:{plugin_id}")
    if cache_is_metadata_only:
        artifact_kind = "METADATA_ONLY_CACHE_NOT_RUNTIME"
    elif runtime_source is not None and runtime_source.is_file():
        artifact_kind = "LIVE_RUNTIME_SOURCE"
    else:
        artifact_kind = "MISSING"
    runtime_files_verified = False
    if dist_dir and archive and required_runtime_paths:
        rt_errors = _archive_members_verified(
            archive, plugin_id, dist_dir, required_runtime_paths,
            archive_prefix=archive_prefix)
        errors.extend(rt_errors)
        runtime_files_verified = not rt_errors
    elif dist_dir and required_runtime_paths:
        runtime_files_verified = all(
            (dist_dir / rel).is_file() for rel in required_runtime_paths)
        if not runtime_files_verified:
            errors.append(f"PLUGIN_RUNTIME_MISSING:{plugin_id}")
    return {
        "plugin_id": plugin_id,
        "declared_version": declared,
        "dist_version": dist_version,
        "archive_version": archive_version,
        "source_version": source_version,
        "cache_version": cache_version,
        "cache_is_metadata_only": cache_is_metadata_only,
        "artifact_kind": artifact_kind,
        "dist_dir": str(dist_dir) if dist_dir else None,
        "dist_tree_sha256": tree_digest(dist_dir) if dist_dir and dist_dir.is_dir() else "",
        "archive_path": str(archive) if archive else None,
        "archive_sha256": sha256_file(archive) if archive and archive.is_file() else "",
        "archive_bytes": archive.stat().st_size if archive and archive.is_file() else 0,
        "required_runtime_paths": list(required_runtime_paths or []),
        "runtime_files_verified": runtime_files_verified,
        "runtime_source": str(runtime_source) if runtime_source else None,
        "runtime_source_sha256": sha256_file(runtime_source) if runtime_source and runtime_source.is_file() else "",
        "cache_dir": str(cache_dir) if cache_dir else None,
        "cache_tree_sha256": tree_digest(cache_dir) if cache_dir and cache_dir.is_dir() else "",
        "errors": errors,
    }


def build_version_matrix(repo_root: str | Path, workspace_root: str | Path | None = None) -> dict:
    """Build one canonical v1 version matrix from real files."""
    repo = Path(repo_root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    init_text = (repo / "src/aes/__init__.py").read_text(encoding="utf-8")
    aes_version = ""
    ambp_revision = ""
    for line in init_text.splitlines():
        if line.startswith("__version__"):
            aes_version = line.split("=", 1)[1].strip().strip('"\'')
        if line.startswith("AMBP_REVISION"):
            ambp_revision = line.split("=", 1)[1].strip().strip('"\'')
    profile = _read_json(repo / "core/profiles/aes-joint.json")
    lock = _read_json(repo / "core/AES.lock.json")
    bindings = profile.get("plugin_bindings") or {}
    aes_manifest = _read_json(repo / "plugin-dist/aes/plugin.json")
    release_pin = _read_json(repo / "core/release-pin.json")
    release_rel = release_pin.get("release_zip") or release_pin.get("path")
    if release_rel:
        release_zip = repo / str(release_rel)
    else:
        rev = aes_manifest.get("buildRevision")
        release_zip = repo / "release" / (
            f"aes-{aes_version}-{rev}-plugin.zip"
            if rev else f"aes-{aes_version}-plugin.zip"
        )
    plugin_dist = repo / "plugin-dist/aes"
    aes_entry = {
        "version": aes_version,
        "ambp_revision": ambp_revision,
        "profile_version": profile.get("product_version"),
        "profile_ambp_revision": profile.get("ambp_revision"),
        "lock_version": ((lock.get("components") or {}).get("AES") or {}).get("version"),
        "commit": _git(repo, "rev-parse", "HEAD"),
        "tree": _git(repo, "rev-parse", "HEAD^{tree}"),
        "release_zip": str(release_zip),
        "release_zip_sha256": sha256_file(release_zip) if release_zip.is_file() else "",
        "release_zip_bytes": release_zip.stat().st_size if release_zip.is_file() else 0,
        "plugin_dist_tree_sha256": tree_digest(plugin_dist) if plugin_dist.is_dir() else "",
    }
    pa_root = ws / "AES-PA-ASES"
    ckrs_root = ws / "AES-CKRS"
    lock_components = lock.get("components") or {}
    pa_lock = lock_components.get("AES-PA-ASES") or {}
    ckrs_lock = lock_components.get("AES-CKRS") or {}
    pa_bc_dist = pa_root / "plugin-dist/pa-ases-blueprint-compiler"
    pa_fde_dist = pa_root / "plugin-dist/pa-ases-fde-stack"
    pa_bc_manifest = _read_json(pa_bc_dist / "plugin.json")
    pa_fde_manifest = _read_json(pa_fde_dist / "plugin.json")
    ckrs_dist = ckrs_root / "plugin-dist/ckrs"
    ckrs_manifest = _read_json(ckrs_dist / "plugin.json")
    pa_bc_runtime = [
        "runtime.json",
        "src/pa_ases/__init__.py", "src/pa_ases/v1_common.py",
        "src/pa_ases/oirp_v1.py", "src/pa_ases/compiler_v1.py",
        "src/pa_ases/sbb_v1.py",
    ]
    pa_fde_runtime = [
        "runtime.json",
        "src/pa_ases/__init__.py", "src/pa_ases/v1_common.py",
        "src/pa_ases/fde_v1.py", "src/pa_ases/assure_v1.py",
        "src/pa_ases/delivery_v1.py", "src/pa_ases/sbb_v1.py",
    ]
    ckrs_runtime = [
        "scripts/ckrs_runtime/__init__.py",
        "scripts/ckrs_runtime/knowledge_v1.py",
        "scripts/ckrs_runtime/knowledge_cli.py",
        "scripts/ckrs_runtime/builtin.py",
    ]
    plugins = {
        "pa-ases-blueprint-compiler": _plugin_entry(
            "pa-ases-blueprint-compiler",
            str(bindings.get("pa-ases-blueprint-compiler") or ""),
            dist_dir=pa_bc_dist,
            archive=_active_archive_for(
                pa_root, "pa-ases-blueprint-compiler", pa_bc_manifest, pa_lock),
            source_version=str(pa_bc_manifest.get("version") or ""),
            runtime_source=pa_bc_dist / "src/pa_ases/compiler_v1.py",
            required_runtime_paths=pa_bc_runtime,
            cache_dir=_find_cache_dir(
                "pa-ases-blueprint-compiler",
                str(pa_bc_manifest.get("version") or ""),
                "src/pa_ases/compiler_v1.py",
            ),
        ),
        "pa-ases-fde-stack": _plugin_entry(
            "pa-ases-fde-stack",
            str(bindings.get("pa-ases-fde-stack") or ""),
            dist_dir=pa_fde_dist,
            archive=_active_archive_for(
                pa_root, "pa-ases-fde-stack", pa_fde_manifest, pa_lock),
            source_version=str(pa_fde_manifest.get("version") or ""),
            runtime_source=pa_fde_dist / "src/pa_ases/delivery_v1.py",
            required_runtime_paths=pa_fde_runtime,
            cache_dir=_find_cache_dir(
                "pa-ases-fde-stack",
                str(pa_fde_manifest.get("version") or ""),
                "src/pa_ases/delivery_v1.py",
            ),
        ),
        "ckrs": _plugin_entry(
            "ckrs",
            str(bindings.get("ckrs") or ""),
            dist_dir=ckrs_dist,
            archive=_active_archive_for(
                ckrs_root, "ckrs", ckrs_manifest, ckrs_lock),
            source_version=str(ckrs_manifest.get("version") or ""),
            runtime_source=ckrs_dist / "scripts/ckrs_runtime/knowledge_v1.py",
            required_runtime_paths=ckrs_runtime,
            cache_dir=_find_cache_dir(
                "ckrs", str(ckrs_manifest.get("version") or ""),
                "scripts/ckrs_runtime/knowledge_v1.py",
            ),
            archive_prefix="",
        ),
    }
    # Lock metadata is part of the live binding, never a decorative copy:
    # manifest/ZIP hashes and child commit/tree/dirty state must agree.
    plugins["ckrs"]["errors"].extend(
        _ckrs_dist_lock_errors(ckrs_dist, ckrs_lock))
    ckrs_archive = Path(str(plugins["ckrs"].get("archive_path") or ""))
    plugins["ckrs"]["errors"].extend(
        _verify_ckrs_archive_lock(ckrs_lock, ckrs_archive))
    locked_pa_zips = pa_lock.get("plugin_zip_sha256") or {}
    for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        actual_zip = Path(str(plugins[pid].get("archive_path") or ""))
        locked_zip_sha = str(
            locked_pa_zips.get(actual_zip.name)
            or locked_pa_zips.get(f"{pid}.zip")
            or ""
        )
        if locked_zip_sha and (not actual_zip.is_file()
                               or locked_zip_sha != sha256_file(actual_zip)):
            plugins[pid]["errors"].append("LOCK_MISMATCH:PLUGIN_ZIP_SHA256")
    for pid, child_root, child_lock in (
        ("ckrs", ckrs_root, ckrs_lock),
        ("pa-ases-blueprint-compiler", pa_root, pa_lock),
        ("pa-ases-fde-stack", pa_root, pa_lock),
    ):
        if not (child_root / ".git").exists():
            continue
        actual_commit = _git(child_root, "rev-parse", "HEAD")
        actual_tree = _git(child_root, "rev-parse", "HEAD^{tree}")
        lock_prefix = "AES-CKRS" if pid == "ckrs" else "AES-PA-ASES"
        plugin_name = "ckrs" if pid == "ckrs" else pid
        # Both PA plugins share one repo commit; record the key per plugin if
        # present, otherwise use the repo-level source_commit/source_tree.
        expected_commit = str(
            child_lock.get(f"{plugin_name}_commit")
            or child_lock.get("source_commit") or "")
        expected_tree = str(
            child_lock.get(f"{plugin_name}_tree")
            or child_lock.get("source_tree") or "")
        if expected_commit and actual_commit != expected_commit:
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:SOURCE_COMMIT:{lock_prefix}")
        if expected_tree and actual_tree != expected_tree:
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:SOURCE_TREE:{lock_prefix}")
        plugins[pid]["source_commit"] = actual_commit
        plugins[pid]["source_tree"] = actual_tree
        dirty = _git(child_root, "status", "--porcelain")
        plugins[pid]["source_dirty"] = bool(dirty)
        if dirty:
            plugins[pid]["errors"].append(f"CHILD_REPO_DIRTY:{lock_prefix}")
        release_tag = str(child_lock.get("release_tag") or "")
        if release_tag and not _git(child_root, "tag", "--list", release_tag):
            plugins[pid]["errors"].append(
                f"LOCK_MISMATCH:RELEASE_TAG_MISSING:{release_tag}")
    matrix = {
        "schema_version": 1,
        "kind": "AES_V1_VERSION_MATRIX",
        "workspace_root": str(ws),
        "repo_root": str(repo),
        "aes": aes_entry,
        "plugins": plugins,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    matrix["matrix_digest"] = canonical_digest(_stable_matrix(matrix))
    return matrix


def _stable_matrix(matrix: dict) -> dict:
    """Path/commit/cache-independent identity projection for deterministic digests.

    Audit receipts must reproduce bit-for-bit from the canonical repo, a clean
    worktree, or an installed cache.  Provenance paths and mutable observation
    fields stay visible in the full matrix but never define its identity.
    """
    aes = matrix.get("aes") if isinstance(matrix.get("aes"), dict) else {}
    aes_keys = (
        "version", "ambp_revision", "profile_version", "profile_ambp_revision",
        "lock_version", "release_zip_sha256", "release_zip_bytes",
        "plugin_dist_tree_sha256",
    )
    plugin_keys = (
        "plugin_id", "declared_version", "dist_version", "archive_version",
        "source_version", "cache_version", "cache_is_metadata_only",
        "artifact_kind", "dist_tree_sha256", "archive_sha256", "archive_bytes",
        "required_runtime_paths", "runtime_files_verified",
        "runtime_source_sha256", "cache_tree_sha256",
    )
    plugins = {}
    for pid, entry in (matrix.get("plugins") or {}).items():
        if isinstance(entry, dict):
            keep = {k: entry.get(k) for k in plugin_keys}
            # The local PA cache observation (presence/version) can vary by
            # host while the artifact identity stays the same.  Keep only
            # content hashes/versions that identify the artifact itself.
            keep["cache_version"] = None
            keep["cache_tree_sha256"] = None
            plugins[pid] = keep
    return {
        "schema_version": matrix.get("schema_version"),
        "kind": matrix.get("kind"),
        "aes": {k: aes.get(k) for k in aes_keys},
        "plugins": plugins,
        "claim_ceiling": matrix.get("claim_ceiling"),
        "host_authenticity_verified": matrix.get("host_authenticity_verified"),
    }


def verify_version_matrix(matrix: dict, *, require_release_zip: bool = False) -> list[str]:
    """Return all binding errors without trusting any caller-supplied status."""
    errors: list[str] = []
    if not isinstance(matrix, dict) or matrix.get("kind") != "AES_V1_VERSION_MATRIX":
        return ["MATRIX_INVALID"]
    provided_digest = matrix.get("matrix_digest")
    if provided_digest != canonical_digest(_stable_matrix(matrix)):
        errors.append("MATRIX_DIGEST_MISMATCH")
    aes = matrix.get("aes") or {}
    if aes.get("version") != aes.get("profile_version"):
        errors.append("BINDING_MISMATCH:AES_VERSION_PROFILE")
    if aes.get("version") != aes.get("lock_version"):
        errors.append("BINDING_MISMATCH:AES_VERSION_LOCK")
    if aes.get("ambp_revision") != aes.get("profile_ambp_revision"):
        errors.append("BINDING_MISMATCH:AMBP_REVISION")
    if require_release_zip:
        if not aes.get("release_zip_sha256") or not aes.get("release_zip_bytes"):
            errors.append("BINDING_MISMATCH:RELEASE_ZIP_MISSING")
        elif aes.get("release_zip_sha256") != sha256_file(aes.get("release_zip", "")):
            errors.append("BINDING_MISMATCH:RELEASE_ZIP_SHA")
    plugins = matrix.get("plugins") or {}
    if set(plugins) != {"pa-ases-blueprint-compiler", "pa-ases-fde-stack", "ckrs"}:
        errors.append("BINDING_MISMATCH:PLUGIN_SET")
    for pid, entry in plugins.items():
        errors.extend(entry.get("errors") or [])
        if entry.get("artifact_kind") == "METADATA_ONLY_CACHE_NOT_RUNTIME":
            # A metadata cache is allowed as an observation, but it can never
            # satisfy the runtime requirement on its own.
            if not entry.get("runtime_source_sha256"):
                errors.append(f"BINDING_MISMATCH:CACHE_NOT_RUNTIME:{pid}")
        if entry.get("declared_version") != entry.get("dist_version"):
            errors.append(f"BINDING_MISMATCH:VERSION:{pid}")
        if entry.get("declared_version") != entry.get("archive_version"):
            errors.append(f"BINDING_MISMATCH:ARCHIVE_BYTES:{pid}")
        if entry.get("required_runtime_paths") and not entry.get("runtime_files_verified"):
            errors.append(f"BINDING_MISMATCH:RUNTIME_FILES:{pid}")
        rs = entry.get("runtime_source")
        dd = entry.get("dist_dir")
        if not rs or not dd or not Path(rs).resolve().is_relative_to(Path(dd).resolve()):
            errors.append(f"BINDING_MISMATCH:RUNTIME_NOT_IN_DIST:{pid}")
    return sorted(set(errors))


def check_live_bindings(repo_root: str | Path, workspace_root: str | Path | None = None,
                        *, require_release_zip: bool = False) -> dict:
    matrix = build_version_matrix(repo_root, workspace_root)
    errors = verify_version_matrix(matrix, require_release_zip=require_release_zip)
    return {
        "schema_version": 1,
        "kind": "AES_V1_LIVE_BINDING_RECEIPT",
        "ok": not errors,
        "status": "PASS" if not errors else "BINDING_MISMATCH",
        "errors": errors,
        "matrix": matrix,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def classify_artifact(plugin_dir: str | Path) -> str:
    """Classify a plugin directory as runtime vs metadata-only cache."""
    p = Path(plugin_dir)
    if not p.is_dir():
        return "MISSING"
    if (p / "scripts").is_dir() or (p / "src").is_dir() or (p / "runtime").is_dir():
        return "RUNTIME_CAPABLE"
    if (p / "plugin.json").is_file():
        return "METADATA_ONLY_CACHE_NOT_RUNTIME"
    return "UNKNOWN"
