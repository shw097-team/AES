"""REQ-AES-146 baseline/WIP preflight (T209)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_wip_preflight_dirty_fails_and_clean_has_zero_wip_credit():
    fx = make_release_workspace(ROOT / "tmp" / "preflight")
    clean = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert clean["ok"] is True
    (fx["aes"] / "wip.py").write_text("# wip\n", encoding="utf-8")
    dirty = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert dirty["ok"] is False
    assert "DIRTY_WIP:AES" in dirty["errors"]
    baseline = ROOT / "AMBP/r18/baseline/WIP-ABSORPTION.json"
    assert baseline.is_file()
    rec = __import__("json").loads(baseline.read_text(encoding="utf-8"))
    assert rec["dirty_wip_credit"] == 0
