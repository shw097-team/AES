"""AC-AES-273 audit: gate receipt lists evidence digests and no bypass."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from aes.orchestration import canonical_digest
from r16_contract_helpers import make_release_workspace


def test_req_145_audit_evidence_and_digest():
    fx = make_release_workspace(ROOT / "tmp" / "gate-audit")
    rec = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=True)
    assert rec["ok"] is True
    assert rec["decision"] == "HOLD_NO_RELEASE"
    assert rec["evidence"]
    assert all("path" in e and "ok" in e for e in rec["evidence"])
    assert rec["receipt_digest"] == canonical_digest(
        {k: v for k, v in rec.items() if k != "receipt_digest"})
    assert "bypass" not in rec and "self_report_only" not in rec
