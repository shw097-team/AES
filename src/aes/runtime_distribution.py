"""Fail-closed runtime distribution checks for the four installed artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .child_runtime import _ckrs_tree_digest, _runtime_digest
from .orchestration import AESError

CLAIM_CEILING = "TEST_ENV_ONLY"
REQUIRED_PA_MODULES = (
    "v1_common.py", "oirp_v1.py", "compiler_v1.py", "sbb_v1.py",
    "fde_v1.py", "delivery_v1.py", "assure_v1.py",
)


def _read_json(path: Path) -> dict:
    if not path.is_file():
        raise AESError("DIST_FILE_MISSING", f"缺少檔案：{path}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("DIST_JSON_INVALID", f"{path}: {exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("DIST_JSON_INVALID", f"{path} 必須是物件")
    return obj


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_files(root: Path, rels: tuple[str, ...], code: str) -> list[str]:
    errors = []
    for rel in rels:
        if not (root / rel).is_file():
            errors.append(f"{code}:{rel}")
    return errors


def inspect_pa_plugin(plugin_dir: str | Path) -> dict:
    root = Path(plugin_dir)
    errors: list[str] = []
    manifest = _read_json(root / "plugin.json") if (root / "plugin.json").is_file() else {}
    runtime = _read_json(root / "runtime.json") if (root / "runtime.json").is_file() else {}
    pkg = root / "src" / "pa_ases"
    errors.extend(_require_files(pkg, REQUIRED_PA_MODULES, "PA_RUNTIME_MODULE_MISSING"))
    actual_digest = _runtime_digest(pkg) if pkg.is_dir() else ""
    if runtime.get("kind") != "PA_ASES_PLUGIN_RUNTIME":
        errors.append("PA_RUNTIME_MANIFEST_INVALID")
    if runtime.get("runtime_digest") != actual_digest:
        errors.append("PA_RUNTIME_DIGEST_MISMATCH")
    if runtime.get("plugin_version") != manifest.get("version"):
        errors.append("PA_RUNTIME_VERSION_MISMATCH")
    return {
        "plugin_id": root.name,
        "version": manifest.get("version"),
        "buildRevision": manifest.get("buildRevision"),
        "runtime_digest": actual_digest,
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
    }


def inspect_ckrs_plugin(plugin_dir: str | Path) -> dict:
    root = Path(plugin_dir)
    errors: list[str] = []
    manifest = _read_json(root / "plugin.json") if (root / "plugin.json").is_file() else {}
    runtime_root = root / "scripts" / "ckrs_runtime"
    rels = (
        "__init__.py", "knowledge_v1.py", "knowledge_cli.py", "builtin.py",
    )
    errors.extend(_require_files(runtime_root, rels, "CKRS_RUNTIME_MODULE_MISSING"))
    init_text = (runtime_root / "__init__.py").read_text(encoding="utf-8-sig") \
        if (runtime_root / "__init__.py").is_file() else ""
    version = manifest.get("version")
    if f'__version__ = "{version}"' not in init_text and \
            f"__version__ = '{version}'" not in init_text:
        errors.append("CKRS_RUNTIME_VERSION_MISMATCH")
    return {
        "plugin_id": manifest.get("name") or root.name,
        "version": version,
        "runtime_tree_sha256": _ckrs_tree_digest(root) if root.is_dir() else "",
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
    }


def inspect_aes_distribution(repo_root: str | Path) -> dict:
    root = Path(repo_root)
    errors: list[str] = []
    plugin = root / "plugin-dist" / "aes"
    manifest = _read_json(plugin / "plugin.json") if (plugin / "plugin.json").is_file() else {}
    runtime = plugin / "runtime"
    errors.extend(_require_files(runtime, (
        "src/aes/__init__.py", "src/aes/orchestration.py", "src/aes/cli.py",
    ), "AES_RUNTIME_MODULE_MISSING"))
    init_text = (root / "src" / "aes" / "__init__.py").read_text(encoding="utf-8-sig") \
        if (root / "src" / "aes" / "__init__.py").is_file() else ""
    for line in init_text.splitlines():
        if line.startswith("__version__"):
            version = line.split("=", 1)[1].strip().strip("\"'")
            if manifest.get("version") and manifest.get("version") != version:
                errors.append("AES_VERSION_MISMATCH")
            break
    return {
        "plugin_id": "aes",
        "version": manifest.get("version"),
        "buildRevision": manifest.get("buildRevision"),
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": CLAIM_CEILING,
    }


def inspect_four_artifacts(repo_root: str | Path, workspace_root: str | Path | None = None) -> dict:
    repo = Path(repo_root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    pa = ws / "AES-PA-ASES"
    ckrs = ws / "AES-CKRS"
    results = {
        "aes": inspect_aes_distribution(repo),
        "pa-ases-blueprint-compiler": inspect_pa_plugin(pa / "plugin-dist/pa-ases-blueprint-compiler"),
        "pa-ases-fde-stack": inspect_pa_plugin(pa / "plugin-dist/pa-ases-fde-stack"),
        "ckrs": inspect_ckrs_plugin(ckrs / "plugin-dist/ckrs"),
    }
    errors = [f"{k}:{e}" for k, v in results.items() for e in v["errors"]]
    return {
        "schema_version": 1,
        "kind": "AES_RUNTIME_DISTRIBUTION_RECEIPT",
        "ok": not errors,
        "artifacts": results,
        "artifact_count": len(results),
        "errors": sorted(errors),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
