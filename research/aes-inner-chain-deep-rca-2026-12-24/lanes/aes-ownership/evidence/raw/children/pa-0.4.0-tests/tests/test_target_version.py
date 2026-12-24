"""R58: the packaged tree must declare its own version; no silent vN label."""
from __future__ import annotations

import json

import pytest

from pa_ases.deliver import build_dist
from pa_ases.util import PaAsesError


def _product(tmp_path, pyproject: str | None, core: dict | None = None):
    product = tmp_path / "product"
    (product / "src" / "pkg").mkdir(parents=True)
    (product / "src" / "pkg" / "x.py").write_text("x = 1\n", encoding="utf-8")
    if pyproject is not None:
        (product / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    if core is not None:
        (product / "core").mkdir()
        (product / "core" / "manifest.json").write_text(
            json.dumps(core) + "\n", encoding="utf-8")
    return product


def test_dynamic_version_is_refused(tmp_path):
    product = _product(
        tmp_path, '[project]\nname = "x"\ndynamic = ["version"]\n')
    with pytest.raises(PaAsesError) as exc:
        build_dist(product, tmp_path / "dist")
    assert exc.value.code == "TARGET_VERSION_UNKNOWN"


def test_version_outside_project_section_is_refused(tmp_path):
    product = _product(
        tmp_path,
        '[tool.commitizen]\nversion = "0.0.7"\n\n[project]\nname = "x"\n')
    with pytest.raises(PaAsesError) as exc:
        build_dist(product, tmp_path / "dist")
    assert exc.value.code == "TARGET_VERSION_UNKNOWN"


def test_invalid_core_manifest_is_refused(tmp_path):
    product = _product(tmp_path, '[project]\nname = "x"\nversion = "1.2.3"\n',
                       core={"core_version": ""})
    with pytest.raises(PaAsesError) as exc:
        build_dist(product, tmp_path / "dist")
    assert exc.value.code == "TARGET_CORE_VERSION_UNKNOWN"


def test_bare_fixture_falls_back_to_executing_version(tmp_path):
    product = _product(tmp_path, None)
    manifest = build_dist(product, tmp_path / "dist")
    assert manifest["version"]
