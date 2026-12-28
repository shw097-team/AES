"""Inner-chain runtime resolution must work from installed plugins only.

The installed AES package must find the canonical child runtimes by pinned
version, reject old metadata-only plugin caches, reject ambiguous runtime
trees, and fail closed on an explicitly configured invalid root.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from aes import child_runtime as cr


ROOT = Path(__file__).resolve().parents[2]


def _lock_versions() -> dict:
    lock = json.loads((ROOT / "core" / "AES.lock.json").read_text(encoding="utf-8-sig"))
    comps = lock["components"]
    return {
        "ckrs": comps["AES-CKRS"]["product_version"],
        "compiler": comps["AES-PA-ASES"]["plugins"]["pa-ases-blueprint-compiler"],
        "fde": comps["AES-PA-ASES"]["plugins"]["pa-ases-fde-stack"],
    }


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _make_ckrs(
    root: Path,
    version: str,
    *,
    with_knowledge: bool = True,
    marker: str = "v1",
) -> Path:
    _write(root / "plugin.json", json.dumps({"name": "ckrs", "version": version}))
    scripts = root / "scripts" / "ckrs_runtime"
    _write(scripts / "__init__.py", "# fixture\n")
    if with_knowledge:
        _write(scripts / "knowledge_v1.py", f"# {marker}\n")
    return root


def _make_pa_plugin(root: Path, version: str, *, marker: str = "v1") -> Path:
    _write(
        root / "plugin.json",
        json.dumps({"name": root.name, "version": version}),
    )
    pkg = root / "src" / "pa_ases"
    _write(pkg / "__init__.py", "# fixture\n")
    for name in (
        "v1_common.py",
        "oirp_v1.py",
        "compiler_v1.py",
        "sbb_v1.py",
        "fde_v1.py",
        "delivery_v1.py",
        "assure_v1.py",
        "policy_gate.py",
        "chain_gates.py",
    ):
        _write(pkg / name, f"# {marker} {name}\n")
    _write(
        root / "runtime.json",
        json.dumps({
            "schema_version": 1,
            "kind": "PA_ASES_PLUGIN_RUNTIME",
            "plugin_version": version,
            "runtime_root": "src/pa_ases",
            "runtime_digest": cr.pa_runtime_digest(pkg),
        }),
    )
    return root


def _pin_home(tmp_path: Path, monkeypatch) -> Path:
    versions = _lock_versions()
    home = tmp_path / "home"
    home.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    for name in (
        "AES_CKRS_ROOT",
        "CKRS_PLUGIN_ROOT",
        "CKRS_HOME",
        "AES_PA_ASES_ROOT",
        "PA_ASES_ROOT",
        "PA_ASES_HOME",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(cr, "_ancestors", lambda: [])
    monkeypatch.setattr(cr, "expected_bindings", lambda: {
        "ckrs_version": versions["ckrs"],
        "ckrs_tree": None,
        "pa_versions": (versions["compiler"], versions["fde"]),
        "pa_runtime_digest": None,
    })
    return home


def test_installed_cache_selects_pinned_ckrs_and_rejects_old_tree(tmp_path, monkeypatch):
    versions = _lock_versions()
    home = _pin_home(tmp_path, monkeypatch)
    cache = home / ".codex" / "plugins" / "cache"
    old = _make_ckrs(cache / "ckrs-local" / "ckrs" / "0.6.0", "0.6.0")
    new = _make_ckrs(
        cache / "aes-current-v100" / "ckrs" / versions["ckrs"],
        versions["ckrs"],
    )
    assert old.is_dir() and new.is_dir()
    assert cr.resolve_ckrs_root() == new.resolve()


def test_ckrs_cache_with_different_runtime_trees_fails_closed(tmp_path, monkeypatch):
    versions = _lock_versions()
    home = _pin_home(tmp_path, monkeypatch)
    cache = home / ".codex" / "plugins" / "cache"
    _make_ckrs(cache / "a" / "ckrs" / versions["ckrs"], versions["ckrs"], marker="tree-a")
    _make_ckrs(cache / "b" / "ckrs" / versions["ckrs"], versions["ckrs"], marker="tree-b")
    with pytest.raises(cr.ChildRuntimeError) as exc:
        cr.resolve_ckrs_root()
    assert exc.value.code.startswith("CHILD_RUNTIME_AMBIGUOUS:AES-CKRS")


def test_installed_cache_finds_packaged_pa_runtime(tmp_path, monkeypatch):
    versions = _lock_versions()
    home = _pin_home(tmp_path, monkeypatch)
    cache = home / ".codex" / "plugins" / "cache"
    _make_pa_plugin(
        cache / "pa-ases-local" / "pa-ases-blueprint-compiler" / "0.3.0",
        "0.3.0",
        marker="stale",
    )
    good = _make_pa_plugin(
        cache / "aes-current-v100" / "pa-ases-blueprint-compiler" / versions["compiler"],
        versions["compiler"],
    )
    assert cr.resolve_pa_root() == (good / "src").resolve()


def test_metadata_only_or_tampered_pa_runtime_is_rejected(tmp_path, monkeypatch):
    versions = _lock_versions()
    home = _pin_home(tmp_path, monkeypatch)
    cache = home / ".codex" / "plugins" / "cache"
    metadata_only = cache / "old" / "pa-ases-fde-stack" / versions["fde"]
    _write(metadata_only / "plugin.json", json.dumps({"version": versions["fde"]}))
    assert cr.resolve_pa_root() is None

    tampered = _make_pa_plugin(
        cache / "new" / "pa-ases-fde-stack" / versions["fde"],
        versions["fde"],
    )
    _write(tampered / "src" / "pa_ases" / "oirp_v1.py", "# tampered after manifest\n")
    assert cr.resolve_pa_root() is None


def test_invalid_explicit_runtime_root_fails_closed(tmp_path, monkeypatch):
    home = _pin_home(tmp_path, monkeypatch)
    bad = home / "not-a-plugin"
    bad.mkdir(parents=True)
    monkeypatch.setenv("AES_CKRS_ROOT", str(bad))
    with pytest.raises(cr.ChildRuntimeError) as exc:
        cr.resolve_ckrs_root()
    assert exc.value.code == "CHILD_RUNTIME_INVALID_ENV:AES-CKRS"

    monkeypatch.delenv("AES_CKRS_ROOT")
    monkeypatch.setenv("AES_PA_ASES_ROOT", str(bad))
    with pytest.raises(cr.ChildRuntimeError) as exc2:
        cr.resolve_pa_root()
    assert exc2.value.code == "CHILD_RUNTIME_INVALID_ENV:AES-PA-ASES"


def test_ancestor_cache_root_resolves_sibling_plugins(tmp_path, monkeypatch):
    versions = _lock_versions()
    _pin_home(tmp_path, monkeypatch)
    cache_root = tmp_path / "cache-root"
    ckrs = _make_ckrs(cache_root / "ckrs" / versions["ckrs"], versions["ckrs"])
    pa = _make_pa_plugin(
        cache_root / "pa-ases-fde-stack" / versions["fde"],
        versions["fde"],
    )
    monkeypatch.setattr(cr, "_ancestors", lambda: [cache_root])
    assert cr.resolve_ckrs_root() == ckrs.resolve()
    assert cr.resolve_pa_root() == (pa / "src").resolve()


def test_ckrs_lf_and_crlf_equivalent_trees_are_not_ambiguous(tmp_path, monkeypatch):
    versions = _lock_versions()
    home = _pin_home(tmp_path, monkeypatch)
    cache = home / ".codex" / "plugins" / "cache"
    lf = _make_ckrs(
        cache / "a" / "ckrs" / versions["ckrs"], versions["ckrs"], marker="same")
    crlf = _make_ckrs(
        cache / "b" / "ckrs" / versions["ckrs"], versions["ckrs"], marker="same")
    for p in crlf.rglob("*"):
        if p.is_file():
            p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert cr._ckrs_tree_digest(lf) == cr._ckrs_tree_digest(crlf)
    # Equivalent pinned trees differing only in line endings must resolve to
    # one candidate rather than raising CHILD_RUNTIME_AMBIGUOUS.
    assert cr.resolve_ckrs_root() in (lf.resolve(), crlf.resolve())
