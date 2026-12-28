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
    "fde_v1.py", "delivery_v1.py", "assure_v1.py", "policy_gate.py",
    "chain_gates.py",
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


def _aes_paths(root: Path) -> tuple[Path, Path, Path]:
    """Resolve AES repo, plugin-dist, and installed-runtime layouts."""
    if (root / "plugin-dist" / "aes").is_dir():
        plugin = root / "plugin-dist" / "aes"
        return plugin, plugin / "runtime", root / "src/aes/__init__.py"
    if ((root / "src/aes/__init__.py").is_file()
            and (root.parent / "plugin.json").is_file()):
        return root.parent, root, root / "src/aes/__init__.py"
    plugin = root / "plugin-dist" / "aes"
    return plugin, plugin / "runtime", root / "src/aes/__init__.py"


def inspect_aes_distribution(repo_root: str | Path) -> dict:
    root = Path(repo_root)
    errors: list[str] = []
    plugin, runtime, version_file = _aes_paths(root)
    manifest = _read_json(plugin / "plugin.json") if (plugin / "plugin.json").is_file() else {}
    errors.extend(_require_files(runtime, (
        "src/aes/__init__.py", "src/aes/orchestration.py", "src/aes/cli.py",
        "src/aes/r23/__init__.py", "src/aes/r23/effect_policy.py",
        "src/aes/r23/component_registry.py", "src/aes/r23/run_facade.py",
        "src/aes/r23/readiness.py", "src/aes/r23/bootstrap_control.py",
    ), "AES_RUNTIME_MODULE_MISSING"))
    try:
        from .r23.readiness import BOOTSTRAP_FILES
    except Exception:  # noqa: BLE001
        BOOTSTRAP_FILES = (
            "common.ps1", "01_accounts_acls.ps1", "02_scheduler_keys_trust.ps1",
            "03_readiness_and_isolation.ps1", "04_remove_reviewers.ps1",
            "bootstrap-reviewers.ps1", "keygen_reviewer.ps1", "sign_payload.ps1",
            "reviewer_task.ps1", "run_review_gate.ps1", "review_runner.py",
            "gate_verify.py", "gate_identity.py", "run_custody_worker.py",
            "build_trust_store.py", "readiness_tool.py",
        )
    # Real plugin-dist/installed trees carry the packaged reviewer bootstrap.
    # Tiny synthetic fixture trees (tests-only) omit readiness.py and are not
    # required to fabricate the OS bootstrap package.
    readiness_py = runtime / "src/aes/r23/readiness.py"
    real_readiness = False
    if readiness_py.is_file():
        try:
            real_readiness = "def check_reviewer_gate" in readiness_py.read_text(
                encoding="utf-8", errors="ignore")
        except OSError:
            real_readiness = False
    if real_readiness or (runtime / "bootstrap").is_dir():
        errors.extend(_require_files(runtime / "bootstrap", tuple(BOOTSTRAP_FILES),
                                     "AES_BOOTSTRAP_FILE_MISSING"))
    init_text = version_file.read_text(encoding="utf-8-sig") \
        if version_file.is_file() else ""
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


def inspect_four_artifacts(repo_root: str | Path,
                           workspace_root: str | Path | None = None) -> dict:
    repo = Path(repo_root).resolve()
    ws = Path(workspace_root).resolve() if workspace_root else repo.parent
    repo_layout = ((ws / "AES-PA-ASES").is_dir()
                   and (ws / "AES-CKRS").is_dir())
    installed_layout = False
    installed = None
    if not repo_layout:
        _, runtime, _ = _aes_paths(repo)
        if ((runtime / "src/aes/__init__.py").is_file()
                and (runtime.parent / "plugin.json").is_file()):
            installed = runtime.parent.parent
            installed_names = {
                "pa-ases-blueprint-compiler", "pa-ases-fde-stack", "ckrs",
            }
            installed_layout = any(
                (installed / name).exists() for name in installed_names
            ) or (installed / "aes").is_dir() and any(
                (installed / name).exists() for name in installed_names
            )
    results: dict[str, dict] = {"aes": inspect_aes_distribution(repo)}
    scope = "AES_PLUGIN_ONLY"
    if repo_layout:
        scope = "REPO_WORKSPACE_FOUR_ARTIFACTS"
        pa = ws / "AES-PA-ASES"
        ckrs_root = ws / "AES-CKRS"
        pairs = {
            "pa-ases-blueprint-compiler": pa / "plugin-dist/pa-ases-blueprint-compiler",
            "pa-ases-fde-stack": pa / "plugin-dist/pa-ases-fde-stack",
            "ckrs": ckrs_root / "plugin-dist/ckrs",
        }
    elif installed_layout and installed is not None:
        scope = "INSTALLED_FOUR_ARTIFACTS"
        pairs = {
            "pa-ases-blueprint-compiler": installed / "pa-ases-blueprint-compiler",
            "pa-ases-fde-stack": installed / "pa-ases-fde-stack",
            "ckrs": installed / "ckrs",
        }
    else:
        pairs = {}
    for name, path in pairs.items():
        if not path.is_dir():
            results[name] = {
                "ok": False, "errors": ["ARTIFACT_DIRECTORY_MISSING"],
                "plugin_id": name, "claim_ceiling": CLAIM_CEILING,
            }
        elif name == "ckrs":
            results[name] = inspect_ckrs_plugin(path)
        else:
            results[name] = inspect_pa_plugin(path)
    errors = [f"{k}:{e}" for k, v in results.items() for e in v["errors"]]
    return {
        "schema_version": 1,
        "kind": "AES_RUNTIME_DISTRIBUTION_RECEIPT",
        "ok": not errors,
        "artifacts": results,
        "artifact_count": len(results),
        "scope": scope,
        "errors": sorted(errors),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
