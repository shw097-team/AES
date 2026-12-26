"""AC-AES-280 positive: atoms/projections/PACK01-02 preserve full quote."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from pa_ases import compiler, intent_projection_v1 as ip
from pa_ases.v1_common import canonical_digest
from intent_fidelity_fixtures import materialize_intent_evidence


def _ledger():
    text = "Owner MUST preserve exact intent."
    owner_text = text + " Owner authorizes owner-decision narrowing."
    led = {
        "owner_intent_anchors": [{
            "anchor_id": "O-1", "role": "explicit", "speaker": "Owner",
            "authority": "OWNER_EXPLICIT", "source_kind": "VERIFIED_OWNER_TURN",
            "verified_owner_explicit": True, "session_id": "S1", "turn_index": 1,
            "timestamp_utc": "2026-12-24T00:00:00Z",
            "locator": "session:S1/turn:1", "verbatim_text": owner_text,
            "verbatim_sha256": hashlib.sha256(owner_text.encode()).hexdigest(),
            "evidence": {"path": "S1.txt", "sha256": "a" * 64,
                         "locator": "session:S1/turn:1", "session_id": "S1",
                         "turn_index": 1},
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
    materialize_intent_evidence(led["owner_intent_anchors"])
    led["ledger_digest"] = canonical_digest(led)
    return led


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
        "owner_authority_ref": "O-1#owner-decision",
        "semantic_review_ref": "review:1",
        "loss_descriptor": {"change_kind": "NARROWED",
                            "drift_codes": ["SCOPE_NARROWED"],
                            "rationale": "owner approved summary",
                            "semantic_review_ref": "review:1"},
    }
    led.pop("ledger_digest", None)
    led["ledger_digest"] = canonical_digest(led)
    rp = __import__("pathlib").Path(os.environ["AES_INTENT_EVIDENCE_ROOT"]) / "reviews" / "1.json"
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps({"ok": True, "projection_id": "P1",
                              "ledger_digest": led["ledger_digest"],
                              "verdict": "PASS"}), encoding="utf-8")
    assert ip.validate_intent_ledger(led)["ok"] is True


def test_req_148_positive():
    test_req_148_positive_projection_and_pack_text()
