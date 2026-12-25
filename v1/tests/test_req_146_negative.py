"""AC-AES-275 negative: dirty/untracked WIP zero credit."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_req_146_negative_dirty_untracked_wip_blocks(tmp_path):
    fx = make_release_workspace(tmp_path)
    (fx["aes"] / "untracked_wip.py").write_text("# wip\n", encoding="utf-8")
    rec = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec["ok"] is False
    assert "DIRTY_WIP:AES" in rec["errors"]
    # Removing WIP returns the clean baseline to HOLD.
    (fx["aes"] / "untracked_wip.py").unlink()
    rec2 = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec2["ok"] is True and rec2["decision"] == "HOLD_NO_RELEASE"


def test_req_146_negative(tmp_path):
    test_req_146_negative_dirty_untracked_wip_blocks(tmp_path)
