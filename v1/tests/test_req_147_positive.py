"""AC-AES-277 positive: PA trusted-pin anchor ingest + legacy reclassification."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_anchor_v1, oirp_v1


def _anchor():
    text = "Owner MUST preserve exact intent."
    return {
        "anchor_id": "O-CUR-01", "role": "explicit", "speaker": "Owner",
        "authority": "OWNER_EXPLICIT", "session_id": "S1", "turn_index": 1,
        "locator": "session:S1/turn:1", "verbatim_text": text,
        "verbatim_sha256": hashlib.sha256(text.encode()).hexdigest(),
    }


def test_req_147_positive_verified_anchor_and_stable_digest():
    a = _anchor()
    pins = {a["locator"]: a["verbatim_sha256"]}
    ledger = intent_anchor_v1.ingest_anchors(
        {"turns": [{"anchor_id": "O-CUR-01", "id": "U1", "role": "explicit",
                    "speaker": "Owner", "authority": "OWNER_EXPLICIT",
                    "session_id": "S1", "turn_index": 1,
                    "locator": a["locator"], "verbatim_text": a["verbatim_text"],
                    "verbatim_sha256": a["verbatim_sha256"]}]},
        trusted_pins=pins, required_locators=[a["locator"]])
    assert ledger["ok"] is True and ledger["owner_explicit_count"] == 1
    again = intent_anchor_v1.ingest_anchors(
        {"owner_intent_anchors": [a]}, trusted_pins=pins,
        required_locators=[a["locator"]])
    assert ledger["ledger_digest"] == again["ledger_digest"]
    legacy = oirp_v1.ingest_sources({
        "turns": [{"id": "U1", "role": "explicit", "speaker": "Owner", "text": "legacy"}],
    })
    assert legacy["owner_explicit_count"] == 0


def test_req_147_positive():
    test_req_147_positive_verified_anchor_and_stable_digest()
