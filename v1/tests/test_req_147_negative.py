"""AC-AES-278 negative: forged/self-consistent/untrusted evidence fails closed."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_anchor_v1, oirp_v1


def test_req_147_negative_forged_and_untrusted_owner_explicit():
    text = "Owner MUST preserve exact intent."
    a = {
        "anchor_id": "O-FAKE", "role": "explicit", "speaker": "Owner",
        "authority": "OWNER_EXPLICIT", "session_id": "S1", "turn_index": 1,
        "locator": "session:S1/turn:1", "verbatim_text": text,
        "verbatim_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }
    rec = intent_anchor_v1.validate_anchor(a, trusted_pins={"other": a["verbatim_sha256"]})
    assert rec["ok"] is False and rec["code"] == "INTENT_EVIDENCE_NOT_TRUSTED"
    rec2 = intent_anchor_v1.validate_anchor(a, trusted_pins={a["locator"]: "0" * 64})
    assert rec2["code"] == "INTENT_EVIDENCE_DIGEST_MISMATCH"
    rec3 = intent_anchor_v1.validate_anchor({**a, "speaker": "Assistant"})
    assert rec3["code"] == "INTENT_EVIDENCE_SPEAKER_NOT_OWNER"
    rec4 = intent_anchor_v1.validate_anchor({**a, "session_id": None})
    assert rec4["code"] == "INTENT_EVIDENCE_SESSION_MISMATCH"
    ledger = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins={"other": a["verbatim_sha256"]})
    assert ledger["owner_explicit_count"] == 0
    assert ledger["ok"] is False
    legacy = oirp_v1.ingest_sources({
        "turns": [{"id": "U1", "role": "explicit", "speaker": "Owner",
                   "text": "r15 legacy no evidence"}],
    })
    assert legacy["owner_explicit_count"] == 0


def test_req_147_negative():
    test_req_147_negative_forged_and_untrusted_owner_explicit()
