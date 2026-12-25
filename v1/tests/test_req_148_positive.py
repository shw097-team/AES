"""AC-AES-280 positive: atoms/projections/PACK01-02 preserve full quote."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import compiler, intent_projection_v1 as ip


def _ledger():
    text = "Owner MUST preserve exact intent."
    return {
        "owner_intent_anchors": [{
            "anchor_id": "O-1", "role": "explicit", "speaker": "Owner",
            "locator": "turn:1", "verbatim_text": text,
            "verbatim_sha256": hashlib.sha256(text.encode()).hexdigest(),
        }],
        "atoms": [{"atom_id": "A1", "anchor_id": "O-1", "quote": text,
                   "modality": "MUST", "authority": "OWNER_EXPLICIT",
                   "status": "ACTIVE"}],
        "projections": [{
            "projection_id": "P1", "downstream_kind": "GOAL_CARD_OBJECTIVE",
            "downstream_id": "G1", "text": text,
            "source_atom_ids": ["A1"], "disposition": "PRESERVED",
        }],
    }


def test_req_148_positive_projection_and_pack_text():
    led = _ledger()
    assert ip.validate_intent_ledger(led)["ok"] is True
    src = {"mission_id": "M", "owner_intent_anchors": led["owner_intent_anchors"],
           "atoms": led["atoms"], "projections": led["projections"],
           "requirements": [{"id": "REQ-AES-1", "text": "Owner MUST preserve exact intent."}]}
    discovery = {"items": [{"turn": "U1", "role": "explicit",
                            "text": "Owner MUST preserve exact intent."}],
                 "conflicts": [], "missing": []}
    p1 = compiler._pack01("M", discovery, src)
    p2 = compiler._pack02("M", src)
    assert "O-1" in p1 and "A1" in p1 and "P1" in p1
    assert "P1" in p2 and "REQ-AES-1" in p2
    assert "Owner MUST preserve exact intent." in p1


def test_req_148_positive_owner_authorized_lossy_allowed():
    led = _ledger()
    led["projections"][0] = {
        "projection_id": "P1", "downstream_kind": "GOAL_CARD_OBJECTIVE",
        "downstream_id": "G1", "text": "short owner-approved goal",
        "source_atom_ids": ["A1"], "disposition": "NARROWED",
        "owner_authority_ref": "O-1/owner-decision",
        "semantic_review_ref": "review:1",
        "loss_descriptor": {"change_kind": "NARROWED",
                            "drift_codes": ["SCOPE_NARROWED"],
                            "rationale": "owner approved summary",
                            "semantic_review_ref": "review:1"},
    }
    assert ip.validate_intent_ledger(led)["ok"] is True


def test_req_148_positive():
    test_req_148_positive_projection_and_pack_text()
