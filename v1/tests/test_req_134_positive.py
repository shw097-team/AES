"""AC-AES-238 positive: PA production CLI/chain consume canonical *_v1."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
PA = WORKSPACE / "AES-PA-ASES"


def _run(args):
    env = {"PYTHONPATH": str(PA / "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, "-B", "-m", "pa_ases", *args],
                       cwd=str(PA), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return p


def test_req_134_positive_compiler_v1_production_roundtrip():
    bundle = ROOT / "AMBP/r17/bundle"
    p = _run(["compiler-v1", "--bundle", str(bundle),
              "--route", "CONTRACT_PROJECTION", "--compile-path", "CREATE"])
    assert p.returncode == 0, p.stderr
    rec = json.loads(p.stdout)
    assert rec["ok"] is True and rec["route"] == "CONTRACT_PROJECTION"
    assert len(rec["bundle_digest"]) == 64
    for mod in ("compiler_v1", "oirp_v1", "sbb_v1", "fde_v1",
                "assure_v1", "delivery_v1"):
        assert mod in (PA / "src/pa_ases/cli.py").read_text(encoding="utf-8")
    chain = (PA / "src/pa_ases/chain.py").read_text(encoding="utf-8")
    for mod in ("compiler_v1", "delivery_v1", "fde_v1", "assure_v1",
                "oirp_v1", "sbb_v1"):
        assert mod in chain


def test_req_134_positive_pa_help_exposes_v1_paths():
    p = _run(["--help"])
    assert p.returncode == 0
    for cmd in ("compiler-v1", "delivery-v1", "assure-v1", "fde-v1",
                "sbb-v1", "oirp-v1"):
        assert cmd in p.stdout


def test_req_134_positive():
    test_req_134_positive_compiler_v1_production_roundtrip()
