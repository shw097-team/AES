"""R58: building vN+1 with vN's tool must label the *target* product version.

``build_dist`` used the executing package's ``__version__``/``CORE_VERSION``,
so a self-hosting build of 0.2.1 by the installed 0.2.0 produced a manifest
that claimed 0.2.0.  The manifest must describe the tree being packaged.
"""
import json
from pathlib import Path

from pa_ases.deliver import build_dist


def test_build_uses_target_pyproject_and_core_manifest(tmp_path):
    product = tmp_path / "product"
    (product / "src" / "pkg").mkdir(parents=True)
    (product / "src" / "pkg" / "x.py").write_text("x = 1\n", encoding="utf-8")
    (product / "core").mkdir()
    (product / "core" / "manifest.json").write_text(
        json.dumps({"core_version": "core/target-r9"}) + "\n", encoding="utf-8")
    (product / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "9.9.9"\n', encoding="utf-8")
    manifest = build_dist(product, tmp_path / "dist")
    assert manifest["version"] == "9.9.9"
    assert manifest["core_version"] == "core/target-r9"
