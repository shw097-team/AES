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
        cp = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=15)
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


def _plugin_entry(
    plugin_id: str,
    declared: str,
    *,
    dist_dir: Path | None,
    archive: Path | None,
    source_version: str,
    runtime_source: Path | None,
    cache_dir: Path | None,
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
    release_zip = repo / "release" / f"aes-{aes_version}-plugin.zip"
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
    plugins = {
        "pa-ases-blueprint-compiler": _plugin_entry(
            "pa-ases-blueprint-compiler",
            str(bindings.get("pa-ases-blueprint-compiler") or ""),
            dist_dir=pa_root / "plugin-dist/pa-ases-blueprint-compiler",
            archive=pa_root / "plugin-dist/pa-ases-blueprint-compiler.zip",
            source_version="0.1.0",
            runtime_source=pa_root / "src/pa_ases/compiler.py",
            cache_dir=Path.home() / ".codex/plugins/cache/created-by-me-remote/pa-ases-blueprint-compiler/0.5.0",
        ),
        "pa-ases-fde-stack": _plugin_entry(
            "pa-ases-fde-stack",
            str(bindings.get("pa-ases-fde-stack") or ""),
            dist_dir=pa_root / "plugin-dist/pa-ases-fde-stack",
            archive=pa_root / "plugin-dist/pa-ases-fde-stack.zip",
            source_version="0.1.0",
            runtime_source=pa_root / "src/pa_ases/deliver.py",
            cache_dir=Path.home() / ".codex/plugins/cache/created-by-me-remote/pa-ases-fde-stack/0.4.0",
        ),
        "ckrs": _plugin_entry(
            "ckrs",
            str(bindings.get("ckrs") or ""),
            dist_dir=ckrs_root / "plugin-dist/ckrs",
            archive=ckrs_root / "releases" / f"ckrs-{bindings.get('ckrs', '')}-skills-plugin.zip",
            source_version="0.7.0",
            runtime_source=ckrs_root / "plugin-dist/ckrs/scripts/ckrs_runtime/__init__.py",
            cache_dir=Path.home() / ".codex/plugins/cache/ckrs-local/ckrs/0.7.0",
        ),
    }
    # Lock metadata is part of the live binding, never a decorative copy:
    # manifest/ZIP hashes and child commit/tree/dirty state must agree.
    lock_components = lock.get("components") or {}
    ckrs_lock = lock_components.get("AES-CKRS") or {}
    locked_ckrs_manifest = str(ckrs_lock.get("plugin_manifest_sha256") or "")
    actual_ckrs_manifest = sha256_file(ckrs_root / "plugin-dist/ckrs/plugin.json")
    if locked_ckrs_manifest and locked_ckrs_manifest != actual_ckrs_manifest:
        plugins["ckrs"]["errors"].append("LOCK_MISMATCH:CKRS_MANIFEST_SHA256")
    pa_lock = lock_components.get("AES-PA-ASES") or {}
    locked_pa_zips = pa_lock.get("plugin_zip_sha256") or {}
    for pid in ("pa-ases-blueprint-compiler", "pa-ases-fde-stack"):
        locked_zip_sha = str(locked_pa_zips.get(f"{pid}.zip") or "")
        actual_zip = pa_root / "plugin-dist" / f"{pid}.zip"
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
    # Git commit/tree metadata changes on every delivery commit while the
    # artifact bytes and live bindings stay identical.  Exclude those volatile
    # fields from the stable matrix digest so audit receipts remain bound to
    # the current artifact state across commits; the commit/tree fields remain
    # visible in the matrix for provenance.
    stable = json.loads(json.dumps(matrix, ensure_ascii=False))
    stable["aes"].pop("commit", None)
    stable["aes"].pop("tree", None)
    matrix["matrix_digest"] = canonical_digest(stable)
    return matrix


def verify_version_matrix(matrix: dict, *, require_release_zip: bool = False) -> list[str]:
    """Return all binding errors without trusting any caller-supplied status."""
    errors: list[str] = []
    if not isinstance(matrix, dict) or matrix.get("kind") != "AES_V1_VERSION_MATRIX":
        return ["MATRIX_INVALID"]
    stable = json.loads(json.dumps(matrix, ensure_ascii=False))
    provided_digest = stable.pop("matrix_digest", None)
    aes_stable = stable.get("aes") if isinstance(stable.get("aes"), dict) else {}
    aes_stable.pop("commit", None)
    aes_stable.pop("tree", None)
    if provided_digest != canonical_digest(stable):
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
