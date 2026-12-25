"""AC-AES-274 positive: committed clean baseline earns credit; WIP does not."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_req_146_positive_clean_committed_baseline(tmp_path):
    fx = make_release_workspace(tmp_path)
    rec = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec["ok"] is True
    assert not any(e.startswith("DIRTY_WIP") for e in rec["errors"])
    assert rec["decision"] == "HOLD_NO_RELEASE"


def test_req_146_positive(tmp_path):
    test_req_146_positive_clean_committed_baseline(tmp_path)
