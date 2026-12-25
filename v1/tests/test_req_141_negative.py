"""AC-AES-260 negative: ungranted release, dirty WIP, missing receipt block."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_req_141_negative_claim_without_grant_and_dirty_block(tmp_path):
    fx = make_release_workspace(tmp_path)
    rec = evaluate_release_gate(fx["aes"], fx["workspace"],
                                claim_release=True, require_closure=True)
    assert rec["ok"] is False and rec["decision"] == "BLOCK"
    assert "RELEASE_GRANT_MISSING" in rec["errors"]
    # Dirty WIP makes even the no-grant HOLD fail closed.
    (fx["aes"] / "dirty.txt").write_text("wip\n", encoding="utf-8")
    rec2 = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec2["ok"] is False
    assert any(e.startswith("DIRTY_WIP:") for e in rec2["errors"])
    # Missing required child evidence blocks too.
    fx3 = make_release_workspace(tmp_path / "third")
    (fx3["aes"] / "AMBP/r17/evidence/R17-SELF-CHECK.json").unlink()
    rec3 = evaluate_release_gate(fx3["aes"], fx3["workspace"], require_closure=False)
    assert rec3["ok"] is False
    assert any("REQUIRED_EVIDENCE_MISSING" in e for e in rec3["errors"])


def test_req_141_negative(tmp_path):
    test_req_141_negative_claim_without_grant_and_dirty_block(tmp_path)
