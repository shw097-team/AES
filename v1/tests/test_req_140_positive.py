"""AC-AES-256/258 positive: deterministic child packaging and archive identity."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
PA = WORKSPACE / "AES-PA-ASES"
CKRS = WORKSPACE / "AES-CKRS"


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "pa_builder_req140", PA / "scripts/build-plugins.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_req_140_positive_deterministic_pa_zip_and_ckrs_manifest(tmp_path):
    builder = _load_builder()
    out1, out2 = tmp_path / "one", tmp_path / "two"
    builder.OUT = out1
    assert builder.main() == 0
    builder.OUT = out2
    assert builder.main() == 0
    for name, spec in builder.PLUGINS.items():
        fname = builder.archive_name(name, spec)
        assert (out1 / fname).read_bytes() == (out2 / fname).read_bytes()
    ck_meta = json.loads((CKRS / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))
    rel_dir = CKRS / "releases" / str(ck_meta.get("buildRevision") or "")
    if not rel_dir.is_dir():
        rel_dir = CKRS / "releases"
    version = ck_meta["version"]
    manifest = json.loads((rel_dir / f"ckrs-{version}-package-manifest.json").read_text(encoding="utf-8"))
    receipt = json.loads((rel_dir / f"ckrs-{version}-release-receipt.json").read_text(encoding="utf-8"))
    archive = rel_dir / f"ckrs-{version}-skills-plugin.zip"
    assert manifest["version"] == "0.9.0"
    assert receipt["version"] == "0.9.0"
    assert receipt["release_status"] == "RELEASED_CKRS_0_9_0_MAIN_LOCAL_TEST_ENV_ONLY"
    assert receipt["source_commit"] and len(receipt["source_commit"]) == 40
    assert receipt["release_artifact"]["sha256"] == hashlib.sha256(
        archive.read_bytes()).hexdigest()
    assert receipt["release_artifact"]["bytes"] == archive.stat().st_size
    assert receipt["plugin_tree_sha256"] == manifest.get("plugin_tree_sha256", receipt["plugin_tree_sha256"])
    with zipfile.ZipFile(archive) as zf:
        names = set(zf.namelist())
        assert "plugin.json" in names or any(n.endswith("/plugin.json") for n in names)
        # Every manifest member hash must verify against the archive bytes.
        if "plugin.json" in names:
            root_name = ""
        else:
            root_name = next((n.split("/")[0] for n in names if n.endswith("/plugin.json")), None)
        assert root_name is not None
        for entry in manifest["files"]:
            member = ((f"{root_name}/" if root_name else "") + entry["path"]).replace("\\", "/")
            if member not in names:
                member = entry["path"]
            assert member in names, entry["path"]
            data = zf.read(member)
            assert hashlib.sha256(data).hexdigest() == entry["sha256"], entry["path"]
            assert len(data) == entry["bytes"]


def test_req_140_positive(tmp_path):
    test_req_140_positive_deterministic_pa_zip_and_ckrs_manifest(tmp_path)
