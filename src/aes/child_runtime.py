"""Thin resolver for canonical inner-chain runtime modules.

AES keeps control-plane contracts and evidence gates, while domain
implementations live in the CKRS and PA-ASES owner plugins.  The resolver is
fail-closed: explicit invalid roots do not fall back, only pinned versions are
accepted, ambiguous runtime trees are rejected, and an owner module can never
come from an ambient site-packages copy.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
import sys
from pathlib import Path


class ChildRuntimeError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


_PA_REQUIRED = (
    "v1_common.py",
    "oirp_v1.py",
    "compiler_v1.py",
    "sbb_v1.py",
    "fde_v1.py",
    "delivery_v1.py",
    "assure_v1.py",
    "policy_gate.py",
    "chain_gates.py",
)


def _aes_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _read_json(path: Path) -> dict:
    try:
        obj = json.loads(path.read_text(encoding="utf-8-sig"))
        return obj if isinstance(obj, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def expected_bindings() -> dict:
    """Return pinned child versions from the AES integration lock."""
    lock = _read_json(_aes_root() / "core" / "AES.lock.json")
    components = lock.get("components") or {}
    ckrs = components.get("AES-CKRS") or {}
    pa = components.get("AES-PA-ASES") or {}
    pa_plugins = pa.get("plugins") or {}
    versions = {
        str(pa_plugins.get("pa-ases-blueprint-compiler") or ""),
        str(pa_plugins.get("pa-ases-fde-stack") or ""),
    } - {""}
    return {
        "ckrs_version": str(ckrs.get("product_version") or ""),
        "ckrs_tree": str(
            ckrs.get("plugin_tree_lf_sha256")
            or ckrs.get("plugin_tree_sha256")
            or ""
        ) or None,
        "pa_versions": tuple(sorted(versions)),
        "pa_runtime_digest": str(pa.get("runtime_payload_sha256") or "") or None,
    }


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


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _runtime_digest(pkg_dir: Path) -> str:
    rows: list[str] = []
    if not pkg_dir.is_dir():
        return hashlib.sha256(b"").hexdigest()
    for path in sorted(pkg_dir.rglob("*.py")):
        rel = path.relative_to(pkg_dir)
        if any(part in {"__pycache__", ".pytest_cache"} for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + _sha(path) + "\n")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()


def pa_runtime_digest(root: str | Path) -> str:
    """Hash canonical PA Python files for package and cache identity."""
    base = Path(root)
    pkg = base if base.name == "pa_ases" else base / "pa_ases"
    if not pkg.is_dir():
        pkg = base / "src" / "pa_ases"
    if not pkg.is_dir():
        pkg = base / "runtime" / "pa_ases"
    return _runtime_digest(pkg)


def _ckrs_tree_digest(root: Path) -> str:
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    text_suffixes = {".md", ".json", ".py", ".txt", ".yaml", ".yml", ".ps1", ".toml"}
    rows = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in skip_parts for part in rel.parts):
            continue
        if path.suffix in {".pyc", ".pyo"}:
            continue
        data = path.read_bytes()
        if path.suffix.lower() in text_suffixes:
            data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        rows.append(rel.as_posix() + "\0" + hashlib.sha256(data).hexdigest() + "\n")
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def _version_key(text: str):
    parts = re.split(r"[.\-+]", str(text))
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts)


def _valid_ckrs_root(root: Path, expected: dict) -> bool:
    runtime = root / "scripts" / "ckrs_runtime"
    if not (runtime / "__init__.py").is_file():
        return False
    if not (runtime / "knowledge_v1.py").is_file():
        return False
    manifest = _read_json(root / "plugin.json")
    version = str(manifest.get("version") or "")
    if expected.get("ckrs_version") and version != expected["ckrs_version"]:
        return False
    tree = expected.get("ckrs_tree")
    if tree and _ckrs_tree_digest(root) != tree:
        return False
    return True


def _pa_source_dir(plugin_root: Path) -> Path | None:
    for candidate in (
        plugin_root / "src",
        plugin_root / "runtime",
        plugin_root,
    ):
        if (candidate / "pa_ases" / "__init__.py").is_file():
            return candidate.resolve()
    return None


def _valid_pa_runtime_dir(runtime_dir: Path, expected: dict) -> bool:
    pkg = runtime_dir / "pa_ases"
    if not (pkg / "__init__.py").is_file():
        return False
    if any(not (pkg / name).is_file() for name in _PA_REQUIRED):
        return False
    digest = _runtime_digest(pkg)
    wanted = expected.get("pa_runtime_digest")
    plugin_root = runtime_dir.parent
    manifest = _read_json(plugin_root / "plugin.json")
    if manifest:
        version = str(manifest.get("version") or "")
        if version not in set(expected.get("pa_versions") or ()):
            return False
        runtime = _read_json(plugin_root / "runtime.json")
        if runtime.get("kind") != "PA_ASES_PLUGIN_RUNTIME":
            return False
        if runtime.get("plugin_version") != version:
            return False
        if runtime.get("runtime_digest") != digest:
            return False
        if wanted and digest != wanted:
            return False
    elif wanted and digest != wanted:
        return False
    elif not (plugin_root / "pyproject.toml").is_file():
        # An unmanifested directory that is not the source repo cannot satisfy
        # the owner-runtime contract.
        return False
    return True


def _valid_ckrs_dir(root: Path, expected: dict) -> Path | None:
    candidates = [root]
    if not (root / "plugin.json").is_file():
        for version_root in (root, root / "ckrs"):
            if version_root.is_dir():
                try:
                    candidates.extend(sorted(
                        (p for p in version_root.iterdir() if p.is_dir()),
                        key=lambda p: _version_key(p.name), reverse=True,
                    ))
                except OSError:
                    pass
    for candidate in candidates:
        if _valid_ckrs_root(candidate, expected):
            return candidate.resolve()
    return None


def _valid_pa_dir(root: Path, expected: dict) -> Path | None:
    candidates = [root]
    if root.is_dir():
        plugin_dirs = []
        try:
            plugin_dirs = [
                p for p in root.iterdir()
                if p.is_dir() and p.name in {
                    "pa-ases-blueprint-compiler", "pa-ases-fde-stack"
                }
            ]
        except OSError:
            plugin_dirs = []
        for pdir in sorted(plugin_dirs, key=lambda p: p.name):
            candidates.append(pdir)
            try:
                candidates.extend(sorted(
                    (v for v in pdir.iterdir() if v.is_dir()),
                    key=lambda p: _version_key(p.name), reverse=True,
                ))
            except OSError:
                pass
    for candidate in candidates:
        runtime_dir = _pa_source_dir(candidate)
        if runtime_dir is not None and _valid_pa_runtime_dir(runtime_dir, expected):
            return runtime_dir
    return None


def _pick_unique(
    candidates: list[Path], owner: str, digest_fn
) -> Path | None:
    if not candidates:
        return None
    by_resolved = {}
    for candidate in candidates:
        resolved = candidate.resolve()
        by_resolved.setdefault(str(resolved).casefold(), resolved)
    unique = sorted(by_resolved.values(), key=lambda p: str(p).casefold())
    if len(unique) == 1:
        return unique[0]
    digests = {digest_fn(path) for path in unique}
    if len(digests) == 1:
        return unique[0]
    raise ChildRuntimeError(
        f"CHILD_RUNTIME_AMBIGUOUS:{owner}",
        f"{owner} 同時存在多個內容不同的 pinned runtime，拒絕猜測："
        + ", ".join(str(p) for p in unique[:4]),
    )


def _env_root(names: tuple[str, ...], resolver, owner: str) -> Path | None:
    for env_name in names:
        raw = os.environ.get(env_name)
        if not raw:
            continue
        found = resolver(Path(raw).expanduser())
        if found is None:
            raise ChildRuntimeError(
                f"CHILD_RUNTIME_INVALID_ENV:{owner}",
                f"{env_name} 指向無效或版本不符的 {owner} root：{raw}",
            )
        return found
    return None


def _cache_plugin_roots(plugin_names: tuple[str, ...]) -> list[Path]:
    cache = Path.home() / ".codex" / "plugins" / "cache"
    if not cache.is_dir():
        return []
    roots: list[Path] = []
    try:
        marketplaces = sorted(
            (p for p in cache.iterdir() if p.is_dir()),
            key=lambda p: p.name.casefold(),
        )
    except OSError:
        return []
    for market in marketplaces:
        for name in plugin_names:
            pdir = market / name
            if not pdir.is_dir():
                continue
            try:
                roots.extend(sorted(
                    (v for v in pdir.iterdir() if v.is_dir()),
                    key=lambda p: _version_key(p.name), reverse=True,
                ))
            except OSError:
                pass
            roots.append(pdir)
    return roots


def resolve_ckrs_root() -> Path | None:
    expected = expected_bindings()

    def valid(path: Path) -> Path | None:
        return _valid_ckrs_dir(path, expected)

    explicit = _env_root(
        ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME"),
        valid,
        "AES-CKRS",
    )
    if explicit is not None:
        return explicit

    for base in _ancestors():
        candidates = []
        for candidate in (
            base / "AES-CKRS" / "plugin-dist" / "ckrs",
            base / "codex-local-plugins" / "fullstack-v100" / "ckrs",
            base / "ckrs",
        ):
            found = valid(candidate)
            if found is not None:
                candidates.append(found)
        chosen = _pick_unique(
            candidates, "AES-CKRS",
            # Candidate validity already enforces the pinned CKRS tree. Use
            # the LF-normalized tree digest here so a ZIP-extracted local copy
            # (LF) and a CRLF checkout of the same tree are one runtime, not
            # an ambiguous duplicate.
            _ckrs_tree_digest,
        )
        if chosen is not None:
            return chosen

    cache_candidates = []
    for candidate in _cache_plugin_roots(("ckrs",)):
        found = valid(candidate)
        if found is not None:
            cache_candidates.append(found)
    return _pick_unique(
        cache_candidates, "AES-CKRS",
        _ckrs_tree_digest,
    )


def resolve_pa_root() -> Path | None:
    expected = expected_bindings()

    def valid(path: Path) -> Path | None:
        return _valid_pa_dir(path, expected)

    explicit = _env_root(
        ("AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"),
        valid,
        "AES-PA-ASES",
    )
    if explicit is not None:
        return explicit

    for base in _ancestors():
        candidates = []
        for candidate in (
            base / "AES-PA-ASES" / "src",
            base / "pa-ases-blueprint-compiler",
            base / "pa-ases-fde-stack",
            base,
        ):
            found = valid(candidate)
            if found is not None:
                candidates.append(found)
        chosen = _pick_unique(
            candidates, "AES-PA-ASES", lambda p: _runtime_digest(p / "pa_ases")
        )
        if chosen is not None:
            return chosen

    cache_candidates = []
    for candidate in _cache_plugin_roots(
        ("pa-ases-blueprint-compiler", "pa-ases-fde-stack")
    ):
        found = valid(candidate)
        if found is not None:
            cache_candidates.append(found)
    return _pick_unique(
        cache_candidates, "AES-PA-ASES", lambda p: _runtime_digest(p / "pa_ases")
    )


def _load(
    module_name: str,
    owner: str,
    owner_root: Path | None,
    allowed_dir: Path | None = None,
) -> object:
    if owner_root is None:
        raise ChildRuntimeError(
            f"CHILD_RUNTIME_MISSING:{owner}",
            f"找不到 pinned {owner} owner runtime",
        )
    root_text = str(owner_root)
    if root_text in sys.path:
        sys.path.remove(root_text)
    sys.path.insert(0, root_text)
    allowed = (allowed_dir or owner_root).resolve()

    # Evict modules imported from a different root so an old or ambient copy
    # cannot satisfy a pinned load.
    top = module_name.split(".", 1)[0]
    for key in [k for k in list(sys.modules)
                if k == top or k.startswith(top + ".")]:
        mod = sys.modules.get(key)
        mod_file = getattr(mod, "__file__", None)
        if not mod_file:
            break
        try:
            Path(mod_file).resolve().relative_to(allowed)
        except Exception:  # noqa: BLE001
            sys.modules.pop(key, None)

    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # noqa: BLE001
        raise ChildRuntimeError(
            f"CHILD_RUNTIME_LOAD_FAILED:{owner}",
            f"無法載入 {owner} canonical runtime {module_name}: "
            f"{type(exc).__name__}: {exc}",
        ) from exc
    module_file = getattr(module, "__file__", None)
    if not module_file:
        raise ChildRuntimeError(
            f"CHILD_RUNTIME_LOAD_FAILED:{owner}",
            f"{owner} runtime {module_name} 沒有檔案來源",
        )
    try:
        Path(module_file).resolve().relative_to(allowed)
    except Exception as exc:  # noqa: BLE001
        raise ChildRuntimeError(
            f"CHILD_RUNTIME_PATH_ESCAPE:{owner}",
            f"{module_name} 實際載入非 pinned root：{module_file}",
        ) from exc
    return module


def load_ckrs_module(name: str) -> object:
    root = resolve_ckrs_root()
    if root is None:
        return _load(f"ckrs_runtime.{name}", "AES-CKRS", None, None)
    allowed = root / "scripts"
    return _load(f"ckrs_runtime.{name}", "AES-CKRS", allowed, allowed)


def load_pa_module(name: str) -> object:
    root = resolve_pa_root()
    return _load(f"pa_ases.{name}", "AES-PA-ASES", root, root)


def owner_runtime_status() -> dict:
    result = {"ckrs_root": None, "pa_ases_src_root": None}
    for key, fn in (("ckrs_root", resolve_ckrs_root),
                    ("pa_ases_src_root", resolve_pa_root)):
        try:
            value = fn()
            result[key] = str(value) if value else None
        except ChildRuntimeError as exc:
            result[key] = None
            result[key + "_error"] = exc.code
    return result
