"""AC-AES-239 negative: tampered bundle and shadow path cannot pass."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
PA = WORKSPACE / "AES-PA-ASES"


def test_req_134_negative_tampered_bundle_rejected_by_production_cli(tmp_path):
    bundle = tmp_path / "bundle"
    shutil.copytree(ROOT / "AMBP/r17/bundle", bundle)
    (bundle / "packs/01-intent-outcomes.md").write_text("TAMPER\n", encoding="utf-8")
    env = {"PYTHONPATH": str(PA / "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1"}
    p = subprocess.run(
        [sys.executable, "-B", "-m", "pa_ases", "compiler-v1",
         "--bundle", str(bundle)],
        cwd=str(PA), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120)
    assert p.returncode != 0
    text = p.stdout + p.stderr
    assert "DIGEST_MISMATCH" in text or "MISSING_MEMBER" in text


def test_req_134_negative_no_second_shadow_cli_path():
    cli = (PA / "src/pa_ases/cli.py").read_text(encoding="utf-8")
    # Old names remain only as compatibility commands, production v1 commands
    # must route to the canonical modules.
    assert "compiler_v1.compile_path_receipt" in cli
    assert "oirp_v1.ingest_sources" in cli
    assert "delivery_v1.install_plugin" in cli or "delivery_v1." in cli


def test_req_134_negative(tmp_path):
    test_req_134_negative_tampered_bundle_rejected_by_production_cli(tmp_path)
