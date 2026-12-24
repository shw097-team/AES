"""Thin resolver for canonical inner-chain runtime modules.

AES keeps control-plane contracts and evidence gates, while domain
implementations live in the CKRS and PA-ASES owner plugins.  This module
locates an installed or workspace-adjacent owner runtime.  It contains no
domain implementation; missing owners fail closed with a named error.
"""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path


class ChildRuntimeError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _ancestors() -> list[Path]:
    here = Path(__file__).resolve()
    bases: list[Path] = [here.parent, *here.parents]
    try:
        cwd = Path.cwd().resolve()
        bases.extend([cwd, *cwd.parents])
    except OSError:
        pass
    out: list[Path] = []
    seen: set[str] = set()
    for base in bases:
        key = str(base).casefold()
        if key not in seen:
            seen.add(key)
            out.append(base)
    return out


def _normalize_ckrs(candidate: str | Path) -> Path | None:
    base = Path(candidate).expanduser()
    direct = (
        base,
        base / "plugin-dist" / "ckrs",
        base / "ckrs",
        base / "ckrs" / "0.7.0",
    )
    for item in direct:
        if (item / "scripts" / "ckrs_runtime" / "__init__.py").is_file():
            return item.resolve()
    ckrs_dir = base / "ckrs"
    if ckrs_dir.is_dir():
        for version_dir in sorted(
            (p for p in ckrs_dir.iterdir() if p.is_dir()),
            key=lambda p: p.name,
            reverse=True,
        ):
            if (version_dir / "scripts" / "ckrs_runtime" / "__init__.py").is_file():
                return version_dir.resolve()
    return None


def resolve_ckrs_root() -> Path | None:
    for env_name in ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME"):
        raw = os.environ.get(env_name)
        if raw:
            found = _normalize_ckrs(raw)
            if found is not None:
                return found
    for base in _ancestors():
        for candidate in (
            base / "AES-CKRS" / "plugin-dist" / "ckrs",
            base / "codex-local-plugins" / "fullstack-v100" / "ckrs",
            base / "ckrs",
        ):
            found = _normalize_ckrs(candidate)
            if found is not None:
                return found
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if cache.is_dir():
        for pattern in ("*/ckrs/*", "*/ckrs"):
            try:
                matches = sorted(cache.glob(pattern), reverse=True)
            except OSError:
                matches = []
            for item in matches:
                if item.is_dir():
                    found = _normalize_ckrs(item)
                    if found is not None:
                        return found
    return None


def _normalize_pa(candidate: str | Path) -> Path | None:
    base = Path(candidate).expanduser()
    for item in (base, base / "src", base / "AES-PA-ASES" / "src"):
        if (item / "pa_ases" / "__init__.py").is_file():
            return item.resolve()
    return None


def resolve_pa_root() -> Path | None:
    for env_name in ("AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"):
        raw = os.environ.get(env_name)
        if raw:
            found = _normalize_pa(raw)
            if found is not None:
                return found
    for base in _ancestors():
        for candidate in (
            base / "AES-PA-ASES" / "src",
            base / "src",
            base / "AES-PA-ASES",
        ):
            found = _normalize_pa(candidate)
            if found is not None:
                return found
    return None


def _load(module_name: str, owner: str, owner_root: Path | None,
          root_label: str) -> object:
    if owner_root is not None:
        root_text = str(owner_root)
        if root_text not in sys.path:
            sys.path.insert(0, root_text)
        try:
            return importlib.import_module(module_name)
        except Exception as exc:  # noqa: BLE001
            raise ChildRuntimeError(
                f"CHILD_RUNTIME_LOAD_FAILED:{owner}",
                f"無法載入 {owner} canonical runtime {module_name}: {type(exc).__name__}: {exc}",
            ) from exc
    try:
        return importlib.import_module(module_name)
    except Exception as exc:  # noqa: BLE001
        raise ChildRuntimeError(
            f"CHILD_RUNTIME_MISSING:{owner}",
            f"找不到 {owner} owner runtime（{root_label}）以載入 {module_name}",
        ) from exc


def load_ckrs_module(name: str) -> object:
    root = resolve_ckrs_root()
    if root is not None and str(root / "scripts") not in sys.path:
        sys.path.insert(0, str(root / "scripts"))
    return _load(f"ckrs_runtime.{name}", "AES-CKRS", root, "scripts/ckrs_runtime")


def load_pa_module(name: str) -> object:
    return _load(f"pa_ases.{name}", "AES-PA-ASES", resolve_pa_root(), "src/pa_ases")


def owner_runtime_status() -> dict:
    return {
        "ckrs_root": str(resolve_ckrs_root()) if resolve_ckrs_root() else None,
        "pa_ases_src_root": str(resolve_pa_root()) if resolve_pa_root() else None,
    }
