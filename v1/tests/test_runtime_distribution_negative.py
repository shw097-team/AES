"""AC-AES-231/252/258 negative: missing/tampered distribution evidence rejected."""
from __future__ import annotations

from pathlib import Path

from aes import runtime_distribution as rd

ROOT = Path(__file__).resolve().parents[2]


def test_distribution_missing_files_rejected(tmp_path):
    rec = rd.inspect_four_artifacts(ROOT, ROOT.parent)
    assert rec["ok"] is True, rec["errors"]
    bad_dir = tmp_path / "aes-missing"
    rec2 = rd.inspect_aes_distribution(bad_dir)
    assert rec2["ok"] is False
    assert any("AES_RUNTIME_MODULE_MISSING" in e for e in rec2["errors"])
    rec3 = rd.inspect_pa_plugin(tmp_path / "pa-missing")
    assert rec3["ok"] is False
    assert any("PA_RUNTIME_MANIFEST_INVALID" in e for e in rec3["errors"])
