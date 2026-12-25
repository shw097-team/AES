"""AC-AES-233 negative: stale/metadata/ambiguous/ambient roots fail closed."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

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


def _base_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home)); monkeypatch.setenv("USERPROFILE", str(home))
    for key in ("AES_CKRS_ROOT", "CKRS_PLUGIN_ROOT", "CKRS_HOME",
                "AES_PA_ASES_ROOT", "PA_ASES_ROOT", "PA_ASES_HOME"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(cr, "_ancestors", lambda: [])
    monkeypatch.setattr(cr, "expected_bindings", lambda: {
        "ckrs_version": "0.8.0", "ckrs_tree": None,
        "pa_versions": ("0.6.0",), "pa_runtime_digest": None,
    })
    return home


def test_req_132_negative_stale_metadata_and_invalid_env(tmp_path, monkeypatch):
    home = _base_env(tmp_path, monkeypatch)
    cache = home / ".codex/plugins/cache"
    _ckrs(cache / "old/ckrs/0.6.0", "0.6.0")
    assert cr.resolve_ckrs_root() is None
    meta = cache / "meta/ckrs/0.8.0"
    _write(meta / "plugin.json", '{"name":"ckrs","version":"0.8.0"}')
    assert cr.resolve_ckrs_root() is None
    bad = tmp_path / "bad-root"
    bad.mkdir()
    monkeypatch.setenv("AES_CKRS_ROOT", str(bad))
    with pytest.raises(cr.ChildRuntimeError) as exc:
        cr.resolve_ckrs_root()
    assert exc.value.code == "CHILD_RUNTIME_INVALID_ENV:AES-CKRS"


def test_req_132_negative_ambiguous_and_ambient_fallback(tmp_path, monkeypatch):
    home = _base_env(tmp_path, monkeypatch)
    cache = home / ".codex/plugins/cache"
    _ckrs(cache / "a/ckrs/0.8.0", "0.8.0", marker="different-a")
    _ckrs(cache / "b/ckrs/0.8.0", "0.8.0", marker="different-b")
    with pytest.raises(cr.ChildRuntimeError) as exc:
        cr.resolve_ckrs_root()
    assert exc.value.code.startswith("CHILD_RUNTIME_AMBIGUOUS:AES-CKRS")
    # Ambient package without manifest/root is not accepted.
    ambient = tmp_path / "ambient"
    (ambient / "pa_ases").mkdir(parents=True)
    (ambient / "pa_ases/__init__.py").write_text("# ambient\n", encoding="utf-8")
    assert cr._valid_pa_dir(ambient, {"pa_versions": ("0.6.0",),
                                      "pa_runtime_digest": None}) is None


def test_req_132_negative(tmp_path, monkeypatch):
    test_req_132_negative_stale_metadata_and_invalid_env(tmp_path, monkeypatch)
