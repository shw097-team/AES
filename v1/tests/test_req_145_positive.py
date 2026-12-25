"""AC-AES-271 positive: gate requires four-component substance or HOLD."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_req_145_positive_four_component_hold_receipt(tmp_path):
    fx = make_release_workspace(tmp_path)
    rec = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec["ok"] is True, rec["errors"]
    assert rec["decision"] == "HOLD_NO_RELEASE"
    assert len([e for e in rec["evidence"] if e.get("ok")]) >= 6
    assert rec["published"] is False
    assert rec["receipt_digest"] == __import__(
        "aes.orchestration", fromlist=["x"]).canonical_digest(
        {k: v for k, v in rec.items() if k != "receipt_digest"})


def test_req_145_positive(tmp_path):
    test_req_145_positive_four_component_hold_receipt(tmp_path)
