"""Delivery manifest build/verify and installed-cache consistency checks."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING, REVISION

IGNORED_PARTS = {
    "__pycache__", ".pytest_cache", ".mypy_cache", ".git",
    "tests", "node_modules",
}
IGNORED_NAMES = {
    ".codex-plugin", "install-receipt.json", "plugin-package-manifests.json",
}
IGNORED_SUFFIXES = {".pyc", ".pyo"}
EXPECTED_RELEASE_TAGS = {
    "AES": ["v1.1.2-r23-20261227"],
    "AES-PA-ASES": ["v0.1.0-r23-20261228-p0r8"],
    "AES-CKRS": ["v0.9.0-r23-20261227"],
}
PLUGIN_DIST_PATHS = {
    "AES": "AES/plugin-dist/aes",
    "PA_BLUEPRINT_COMPILER": "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
    "PA_FDE_STACK": "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
    "CKRS": "AES-CKRS/plugin-dist/ckrs",
}


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def file_map(root: str | Path, *, product_only: bool = False) -> dict[str, dict[str, Any]]:
    base = Path(root).resolve()
    out: dict[str, dict[str, Any]] = {}
    if not base.is_dir():
        return out
    for p in sorted(base.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(base).as_posix()
        if any(part in IGNORED_PARTS for part in p.parts):
            continue
        if product_only and p.name in IGNORED_NAMES:
            continue
        if p.suffix.lower() in IGNORED_SUFFIXES:
            continue
        out[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    return out


def tree_digest(root: str | Path, *, product_only: bool = False) -> dict[str, Any]:
    files = file_map(root, product_only=product_only)
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(files[rel]["sha256"].encode("ascii"))
        h.update(b"\n")
    return {"tree_sha256": h.hexdigest(), "file_count": len(files),
            "bytes": sum(v["bytes"] for v in files.values())}


def compare_trees(a: str | Path, b: str | Path, *, product_only: bool = True) -> dict[str, Any]:
    fa = file_map(a, product_only=product_only)
    fb = file_map(b, product_only=product_only)
    only_a = sorted(set(fa) - set(fb))
    only_b = sorted(set(fb) - set(fa))
    changed = sorted(k for k in set(fa) & set(fb)
                     if fa[k]["sha256"] != fb[k]["sha256"])
    return {
        "ok": not (only_a or only_b or changed),
        "a": str(Path(a).resolve()),
        "b": str(Path(b).resolve()),
        "a_files": len(fa),
        "b_files": len(fb),
        "only_a": only_a,
        "only_b": only_b,
        "changed": changed,
        "identical_common": not (only_a or only_b or changed),
        "product_only": product_only,
    }


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", f"safe.directory={repo}", "-C", str(repo), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60,
    )


def repo_state(repo: str | Path) -> dict[str, Any]:
    r = Path(repo)
    if not (r / ".git").exists():
        return {"ok": False, "error": "NOT_A_GIT_REPO", "path": str(r)}
    head = _git(r, "rev-parse", "HEAD")
    tree = _git(r, "rev-parse", "HEAD^{tree}")
    status = _git(r, "status", "--porcelain=v1")
    tags = _git(r, "tag", "--points-at", "HEAD")
    return {
        "ok": head.returncode == 0 and tree.returncode == 0 and status.returncode == 0,
        "head": head.stdout.strip(),
        "tree": tree.stdout.strip(),
        "status": status.stdout,
        "clean": status.stdout == "",
        "tags_at_head": [x for x in tags.stdout.splitlines() if x.strip()],
    }


def build_delivery_manifest(workspace: str | Path, *,
                            installed_cache_root: str | Path | None = None) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    repos = {
        "AES": repo_state(ws / "AES"),
        "AES-PA-ASES": repo_state(ws / "AES-PA-ASES"),
        "AES-CKRS": repo_state(ws / "AES-CKRS"),
    }
    plugin_dist = {
        "AES": tree_digest(ws / "AES/plugin-dist/aes", product_only=True),  # plugin
        "PA_BLUEPRINT_COMPILER": tree_digest(
            ws / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
            product_only=True),
        "PA_FDE_STACK": tree_digest(
            ws / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
            product_only=True),
        "CKRS": tree_digest(ws / "AES-CKRS/plugin-dist/ckrs",
                            product_only=True),
    }
    artifacts = []
    for repo, base, pattern in (
        ("AES", ws / "AES/release", "*-r23-*.zip"),
        ("AES-PA-ASES", ws / "AES-PA-ASES/plugin-dist", "*-r23-*.zip"),
        ("AES-CKRS", ws / "AES-CKRS/releases/r23-20261227", "*.zip"),
    ):
        if not base.is_dir():
            continue
        for p in sorted(base.glob(pattern)):
            artifacts.append({
                "repo": repo,
                "path": p.relative_to(ws).as_posix(),
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
            })
    cache = None
    if installed_cache_root is not None:
        cr = Path(installed_cache_root)
        cache = {
            "path": str(cr),
            "AES": compare_trees(ws / "AES/plugin-dist/aes",
                                 cr / "aes/1.1.2", product_only=True),
            "PA_BLUEPRINT_COMPILER": compare_trees(
                ws / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
                cr / "pa-ases-blueprint-compiler/0.6.1", product_only=True),
            "PA_FDE_STACK": compare_trees(
                ws / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
                cr / "pa-ases-fde-stack/0.5.1", product_only=True),
            "CKRS": compare_trees(ws / "AES-CKRS/plugin-dist/ckrs",
                                  cr / "ckrs/0.9.0", product_only=True),
        }
    elif Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226").is_dir():
        cr = Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226")
        cache = {
            "path": str(cr),
            "AES": compare_trees(ws / "AES/plugin-dist/aes",
                                 cr / "aes/1.1.2", product_only=True),
            "PA_BLUEPRINT_COMPILER": compare_trees(
                ws / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
                cr / "pa-ases-blueprint-compiler/0.6.1", product_only=True),
            "PA_FDE_STACK": compare_trees(
                ws / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
                cr / "pa-ases-fde-stack/0.5.1", product_only=True),
            "CKRS": compare_trees(ws / "AES-CKRS/plugin-dist/ckrs",
                                  cr / "ckrs/0.9.0", product_only=True),
        }
    manifest = {
        "schema_version": 1,
        "kind": "AES_R23_DELIVERY_MANIFEST",
        "revision": REVISION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repos": repos,
        "release_tags": EXPECTED_RELEASE_TAGS,
        "plugin_dist": plugin_dist,
        "artifacts": artifacts,
        "installed_cache": cache,
        "policy_gate_sha256": sha256_file(
            ws / "AES-PA-ASES/src/pa_ases/policy_gate.py"),
        "aes_bootstrap_package": {
            "dir": "AES/plugin-dist/aes/runtime/bootstrap",
            "tree": tree_digest(ws / "AES/plugin-dist/aes/runtime/bootstrap"),
            "entry": "aes bootstrap-reviewers",
            "doctor_check": "reviewer_gate",
            "files": sorted(file_map(ws / "AES/plugin-dist/aes/runtime/bootstrap")),
        },
        "claims": {
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "formal_qualification": False,
            "production_release": False,
        },
    }
    manifest["manifest_digest"] = canonical_digest(manifest)
    return manifest


def verify_delivery_manifest(manifest_path: str | Path,
                             workspace: str | Path,
                             *, expected_clean: bool = True) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    errors = []
    try:
        manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8-sig"))
    except Exception:
        return {"ok": False, "errors": ["MANIFEST_UNREADABLE"]}
    if not isinstance(manifest, dict) or manifest.get("kind") != "AES_R23_DELIVERY_MANIFEST":
        return {"ok": False, "errors": ["MANIFEST_KIND_INVALID"]}
    body = {k: v for k, v in manifest.items() if k != "manifest_digest"}
    if manifest.get("manifest_digest") != canonical_digest(body):
        errors.append("MANIFEST_DIGEST_MISMATCH")
    for repo, expected in (manifest.get("repos") or {}).items():
        state = repo_state(ws / repo)
        if not state.get("ok"):
            errors.append(f"REPO_UNREADABLE:{repo}")
            continue
        if expected_clean and not state.get("clean"):
            errors.append(f"REPO_DIRTY:{repo}")
        if state.get("head") != expected.get("head"):
            errors.append(f"REPO_HEAD_MISMATCH:{repo}")
        if state.get("tree") != expected.get("tree"):
            errors.append(f"REPO_TREE_MISMATCH:{repo}")
        if sorted(state.get("tags_at_head") or []) != sorted(
                expected.get("tags_at_head") or []):
            errors.append(f"REPO_TAG_MISMATCH:{repo}")
    for repo, tags in (manifest.get("release_tags") or {}).items():
        state = repo_state(ws / repo)
        actual = set(state.get("tags_at_head") or [])
        for tag in tags or []:
            if tag not in actual:
                errors.append(f"RELEASE_TAG_MISSING:{repo}:{tag}")
    plugin_roots = {
        "AES": "AES/plugin-dist/aes",
        "PA_BLUEPRINT_COMPILER": "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler",
        "PA_FDE_STACK": "AES-PA-ASES/plugin-dist/pa-ases-fde-stack",
        "CKRS": "AES-CKRS/plugin-dist/ckrs",
    }
    for key, rel in plugin_roots.items():
        expected = (manifest.get("plugin_dist") or {}).get(key)
        if not isinstance(expected, dict):
            errors.append(f"PLUGIN_DIST_ROW_MISSING:{key}")
            continue
        actual = tree_digest(ws / rel, product_only=True)
        for field in ("tree_sha256", "file_count", "bytes"):
            if actual.get(field) != expected.get(field):
                errors.append(f"PLUGIN_DIST_DRIFT:{key}:{field}")
    for art in manifest.get("artifacts") or []:
        p = ws / str(art.get("path"))
        if not p.is_file():
            errors.append(f"ARTIFACT_MISSING:{art.get('path')}")
        elif sha256_file(p) != art.get("sha256"):
            errors.append(f"ARTIFACT_HASH_MISMATCH:{art.get('path')}")
    expected_pg = manifest.get("policy_gate_sha256")
    if not isinstance(expected_pg, str) or sha256_file(
            ws / "AES-PA-ASES/src/pa_ases/policy_gate.py") != expected_pg:
        errors.append("POLICY_GATE_SHA_MISMATCH")
    boot = manifest.get("aes_bootstrap_package")
    if not isinstance(boot, dict):
        errors.append("AES_BOOTSTRAP_PACKAGE_MISSING")
    else:
        actual_boot = tree_digest(ws / "AES/plugin-dist/aes/runtime/bootstrap")
        if actual_boot.get("tree_sha256") != (boot.get("tree") or {}).get("tree_sha256"):
            errors.append("AES_BOOTSTRAP_PACKAGE_DRIFT")
        try:
            from .readiness import BOOTSTRAP_FILES
        except Exception:  # noqa: BLE001
            BOOTSTRAP_FILES = ()
        actual_files = set(file_map(ws / "AES/plugin-dist/aes/runtime/bootstrap"))
        for rel in BOOTSTRAP_FILES:
            if rel not in actual_files:
                errors.append(f"AES_BOOTSTRAP_FILE_MISSING:{rel}")
    cache = manifest.get("installed_cache")
    if isinstance(cache, dict):
        for key in ("AES", "PA_BLUEPRINT_COMPILER", "PA_FDE_STACK", "CKRS"):
            row = cache.get(key) or {}
            if row.get("ok") is not True:
                errors.append(f"INSTALLED_CACHE_DRIFT:{key}")
    else:
        errors.append("INSTALLED_CACHE_CHECK_MISSING")
    claims = manifest.get("claims") or {}
    if claims.get("claim_ceiling") != CLAIM_CEILING:
        errors.append("CLAIM_CEILING_INVALID")
    if claims.get("host_authenticity_verified") is not False:
        errors.append("HOST_ATTESTATION_OVERCLAIM")
    if claims.get("formal_qualification") is not False:
        errors.append("FORMAL_QUALIFICATION_OVERCLAIM")
    if claims.get("production_release") is not False:
        errors.append("PRODUCTION_RELEASE_OVERCLAIM")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING}


def release_gate_check(workspace: str | Path, *,
                       expected_versions: dict[str, str] | None = None,
                       require_clean: bool = True,
                       expected_tags: dict[str, list[str]] | None = None) -> dict[str, Any]:
    ws = Path(workspace).resolve()
    errors = []
    expected_versions = expected_versions or {
        "AES": "1.1.2",
        "AES-PA-ASES": "0.1.0",
        "AES-CKRS": "0.9.0",
    }
    expected_tags = expected_tags or EXPECTED_RELEASE_TAGS
    for repo in ("AES", "AES-PA-ASES", "AES-CKRS"):
        st = repo_state(ws / repo)
        if not st.get("ok"):
            errors.append(f"REPO_UNREADABLE:{repo}")
            continue
        if require_clean and not st.get("clean"):
            errors.append(f"REPO_DIRTY:{repo}")
        actual_tags = set(st.get("tags_at_head") or [])
        for tag in expected_tags.get(repo, []):
            if tag not in actual_tags:
                errors.append(f"REPO_TAG_MISMATCH:{repo}:{tag}")
    # Core truth checks without treating package version 1.1.2 as a bump.
    try:
        py = (ws / "AES/pyproject.toml").read_text(encoding="utf-8")
        if 'version = "1.1.2"' not in py:
            errors.append("VERSION_MISMATCH:AES")
        profile = json.loads((ws / "AES/core/profiles/aes-joint.json").read_text(encoding="utf-8"))
        if profile.get("product_version") != "1.1.2":
            errors.append("VERSION_MISMATCH:AES_PROFILE")
        aes_plugin = json.loads((ws / "AES/plugin-dist/aes/plugin.json").read_text(encoding="utf-8"))
        if aes_plugin.get("version") != "1.1.2":
            errors.append("VERSION_MISMATCH:AES_PLUGIN_DIST")
        pa_c = json.loads((ws / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler/plugin.json").read_text(encoding="utf-8"))
        pa_f = json.loads((ws / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json").read_text(encoding="utf-8"))
        if pa_c.get("version") != "0.6.1" or pa_f.get("version") != "0.5.1":
            errors.append("VERSION_MISMATCH:PA_PLUGINS")
        pa_py = (ws / "AES-PA-ASES/pyproject.toml").read_text(encoding="utf-8")
        if f'version = "{expected_versions["AES-PA-ASES"]}"' not in pa_py:
            errors.append("VERSION_MISMATCH:PA_REPO")
        r23_rev = json.loads((ws / "AES/core/r23-revision.json").read_text(encoding="utf-8"))
        if r23_rev.get("carried_product_version") != expected_versions["AES"]:
            errors.append("VERSION_MISMATCH:AES_CARRIED")
        ckrs = json.loads((ws / "AES-CKRS/plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))
        if ckrs.get("version") != "0.9.0":
            errors.append("VERSION_MISMATCH:CKRS")
    except Exception as exc:
        errors.append(f"VERSION_CHECK_FAILED:{type(exc).__name__}")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "decision": "ALLOW" if not errors else "BLOCK",
            "claim_ceiling": CLAIM_CEILING}


__all__ = [
    "EXPECTED_RELEASE_TAGS",
    "build_delivery_manifest",
    "canonical_digest",
    "compare_trees",
    "file_map",
    "release_gate_check",
    "repo_state",
    "sha256_file",
    "tree_digest",
    "verify_delivery_manifest",
]
