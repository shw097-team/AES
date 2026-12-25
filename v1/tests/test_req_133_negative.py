"""AC-AES-236 negative: stale 0.6 / missing consumer / inconsistent version fail."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from aes import runtime_distribution as rd

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
CKRS = WORKSPACE / "AES-CKRS"


def test_req_133_negative_stale_version_and_missing_consumer(tmp_path):
    src = CKRS / "plugin-dist/ckrs"
    dst = tmp_path / "ckrs"
    shutil.copytree(src, dst)
    plugin = dst / "plugin.json"
    meta = json.loads(plugin.read_text(encoding="utf-8"))
    meta["version"] = "0.6.0"
    plugin.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rec = rd.inspect_ckrs_plugin(dst)
    assert rec["ok"] is False and "CKRS_RUNTIME_VERSION_MISMATCH" in rec["errors"]
    (dst / "scripts/ckrs_runtime/knowledge_v1.py").unlink()
    rec2 = rd.inspect_ckrs_plugin(dst)
    assert "CKRS_RUNTIME_MODULE_MISSING:knowledge_v1.py" in rec2["errors"]
    text = (src / "scripts/ckrs_runtime/builtin.py").read_text(encoding="utf-8")
    assert "knowledge_cli.register" in text and "knowledge_cli" in text


def test_req_133_negative(tmp_path):
    test_req_133_negative_stale_version_and_missing_consumer(tmp_path)
