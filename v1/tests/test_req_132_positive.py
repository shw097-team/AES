"""AC-AES-232 positive: deterministic lock-pinned child runtime resolution."""
from __future__ import annotations

import json
from pathlib import Path

from aes import child_runtime as cr


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _ckrs(root: Path, version: str, marker: str = "v1") -> Path:
    _write(root / "plugin.json", json.dumps({"name": "ckrs", "version": version}))
    rt = root / "scripts/ckrs_runtime"
    _write(rt / "__init__.py", "# fixture\n")
    _write(rt / "knowledge_v1.py", f"# {marker}\n")
    return root


def _pa(root: Path, version: str) -> Path:
    _write(root / "plugin.json", json.dumps({"name": root.name, "version": version}))
    pkg = root / "src/pa_ases"
    _write(pkg / "__init__.py", "# fixture\n")
    for name in ("v1_common.py", "oirp_v1.py", "compiler_v1.py", "sbb_v1.py",
                 "fde_v1.py", "delivery_v1.py", "assure_v1.py",
                 "policy_gate.py", "chain_gates.py"):
        _write(pkg / name, "# fixture\n")
    _write(root / "runtime.json", json.dumps({
        "schema_version": 1, "kind": "PA_ASES_PLUGIN_RUNTIME",
        "plugin_version": version, "runtime_digest": cr.pa_runtime_digest(pkg),
    }))
    return root


def test_req_132_positive_pinned_cache_and_explicit_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    for key in ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME",
                "AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(cr, "_ancestors", lambda: [])
    monkeypatch.setattr(cr, "expected_bindings", lambda: {
        "ckrs_version": "0.8.1", "ckrs_tree": None,
        "pa_versions": ("0.5.1", "0.6.1"), "pa_runtime_digest": None,
    })
    cache = home / ".codex/plugins/cache"
    old = _ckrs(cache / "old/ckrs/0.6.1", "0.6.1")
    pinned = _ckrs(cache / "cur/ckrs/0.8.1", "0.8.1")
    assert cr.resolve_ckrs_root() == pinned.resolve()
    assert cr.resolve_ckrs_root() != old.resolve()
    pa = _pa(cache / "cur/pa-ases-fde-stack/0.5.1", "0.5.1")
    assert cr.resolve_pa_root() == (pa / "src").resolve()
    loaded = cr.load_ckrs_module("knowledge_v1")
    assert Path(loaded.__file__).resolve().is_relative_to(pinned.resolve())
    # Explicit pinned env root wins deterministically.
    monkeypatch.setenv("AES_CKRS_ROOT", str(pinned))
    assert cr.resolve_ckrs_root() == pinned.resolve()


def test_req_132_positive_same_content_multiple_copies_not_ambiguous(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home)); monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(cr, "_ancestors", lambda: [])
    monkeypatch.setattr(cr, "expected_bindings", lambda: {
        "ckrs_version": "0.8.1", "ckrs_tree": None,
        "pa_versions": (), "pa_runtime_digest": None,
    })
    cache = home / ".codex/plugins/cache"
    a = _ckrs(cache / "a/ckrs/0.8.1", "0.8.1", marker="same")
    b = _ckrs(cache / "b/ckrs/0.8.1", "0.8.1", marker="same")
    assert cr.resolve_ckrs_root() in (a.resolve(), b.resolve())


def test_req_132_positive(tmp_path, monkeypatch):
    test_req_132_positive_pinned_cache_and_explicit_env(tmp_path, monkeypatch)
