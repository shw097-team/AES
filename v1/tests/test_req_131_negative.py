"""AC-AES-230 negative: metadata-only / missing / tampered artifacts rejected."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from aes import runtime_distribution as rd

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def test_req_131_negative_missing_or_tampered_runtime_rejected(tmp_path):
    pa = WORKSPACE / "AES-PA-ASES" / "plugin-dist" / "pa-ases-blueprint-compiler"
    dst = tmp_path / "pa-ases-blueprint-compiler"
    shutil.copytree(pa, dst)
    (dst / "src/pa_ases/compiler_v1.py").write_text("# tampered\n", encoding="utf-8")
    rec = rd.inspect_pa_plugin(dst)
    assert rec["ok"] is False
    assert "PA_RUNTIME_DIGEST_MISMATCH" in rec["errors"]
    (dst / "src/pa_ases/assure_v1.py").unlink()
    rec2 = rd.inspect_pa_plugin(dst)
    assert "PA_RUNTIME_MODULE_MISSING:assure_v1.py" in rec2["errors"]


def test_req_131_negative_metadata_only_and_wrong_version(tmp_path):
    pa = WORKSPACE / "AES-PA-ASES" / "plugin-dist" / "pa-ases-fde-stack"
    dst = tmp_path / "pa-ases-fde-stack"
    dst.mkdir()
    (dst / "plugin.json").write_text(
        json.dumps({"name": "pa-ases-fde-stack", "version": "0.5.0"}),
        encoding="utf-8")
    rec = rd.inspect_pa_plugin(dst)
    assert rec["ok"] is False
    assert "PA_RUNTIME_MANIFEST_INVALID" in rec["errors"]
    ckrs = WORKSPACE / "AES-CKRS" / "plugin-dist" / "ckrs"
    ck = tmp_path / "ckrs"
    shutil.copytree(ckrs, ck)
    (ck / "plugin.json").write_text(
        (ck / "plugin.json").read_text(encoding="utf-8").replace('"0.9.0"', '"0.6.0"'),
        encoding="utf-8")
    ckrec = rd.inspect_ckrs_plugin(ck)
    assert ckrec["ok"] is False and "CKRS_RUNTIME_VERSION_MISMATCH" in ckrec["errors"]


def test_req_131_negative(tmp_path):
    test_req_131_negative_missing_or_tampered_runtime_rejected(tmp_path)
