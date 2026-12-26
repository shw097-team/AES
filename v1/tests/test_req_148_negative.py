"""AC-AES-281 negative: quote/paraphrase/orphan/lossy/drift/authority codes."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from pa_ases import intent_projection_v1 as ip
from pa_ases.v1_common import canonical_digest
from intent_fidelity_fixtures import materialize_intent_evidence


def _base():
    text = "Owner MUST preserve exact intent and MUST NOT narrow scope."
    led = {
        "owner_intent_anchors": [{
            "anchor_id": "O-1", "role": "explicit", "speaker": "Owner",
            "authority": "OWNER_EXPLICIT", "source_kind": "VERIFIED_OWNER_TURN",
            "verified_owner_explicit": True, "session_id": "S1", "turn_index": 1,
            "timestamp_utc": "2026-12-24T00:00:00Z",
            "locator": "session:S1/turn:1", "verbatim_text": text,
            "verbatim_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "evidence": {"path": "S1.txt", "sha256": "a" * 64,
                         "locator": "session:S1/turn:1", "session_id": "S1",
                         "turn_index": 1},
        }],
        "atoms": [
            {"atom_id": "A1", "anchor_id": "O-1",
             "quote": "Owner MUST preserve exact intent", "modality": "MUST",
             "authority": "OWNER_EXPLICIT", "status": "ACTIVE"},
            {"atom_id": "A2", "anchor_id": "O-1",
             "quote": " and MUST NOT narrow scope.", "modality": "MUST_NOT",
             "authority": "OWNER_EXPLICIT", "status": "ACTIVE"},
        ],
        "projections": [{
            "projection_id": "P1", "text": text,
            "source_atom_ids": ["A1", "A2"], "disposition": "PRESERVED",
        }],
    }
    materialize_intent_evidence(led["owner_intent_anchors"])
    led["ledger_digest"] = canonical_digest(led)
    return led


def test_req_148_negative_mutation_matrix():
    cases = []
    led = _base(); led["projections"][0]["text"] = "paraphrase"
    cases.append((led, "INTENT_SILENT_PARAPHRASE"))
    led = _base(); led["projections"][0]["text"] += " EXTRA"
    cases.append((led, "INTENT_PRESERVED_CONTRADICTION"))
    led = _base(); led["atoms"][0]["quote"] = "not verbatim"
    cases.append((led, "INTENT_QUOTE_NOT_VERBATIM"))
    led = _base(); led["atoms"].append({"atom_id": "A3", "anchor_id": "O-1",
                                        "quote": "Owner MUST preserve exact intent",
                                        "modality": "MUST", "status": "ACTIVE",
                                        "authority": "OWNER_EXPLICIT"})
    cases.append((led, "INTENT_OBLIGATION_UNMAPPED"))
    led = _base(); led["projections"][0] = {
        "projection_id": "P1", "text": "short", "source_atom_ids": ["A1", "A2"],
        "disposition": "NARROWED", "owner_authority_ref": "O-1",
        "semantic_review_ref": "r",
        "loss_descriptor": {"change_kind": "NARROWED", "drift_codes": [],
                            "rationale": "x", "semantic_review_ref": "r"}}
    cases.append((led, "INTENT_DRIFT_NOT_DECLARED"))
    led = _base(); led["projections"][0] = {
        "projection_id": "P1", "text": "short", "source_atom_ids": ["A1", "A2"],
        "disposition": "NARROWED", "owner_authority_ref": "O-1",
        "semantic_review_ref": "r",
        "loss_descriptor": {"change_kind": "NARROWED", "drift_codes": ["BOGUS"],
                            "rationale": "x", "semantic_review_ref": "r"}}
    cases.append((led, "INTENT_DRIFT_CODE_UNKNOWN"))
    led = _base(); led["projections"][0] = {
        "projection_id": "P1", "text": "short", "source_atom_ids": ["A1", "A2"],
        "disposition": "NARROWED", "semantic_review_ref": "r",
        "loss_descriptor": {"change_kind": "NARROWED",
                            "drift_codes": ["MUST_WEAKENED"],
                            "rationale": "x", "semantic_review_ref": "r"}}
    cases.append((led, "INTENT_LOSSY_PROJECTION_UNAUTHORIZED"))
    for ledger, expected in cases:
        ledger.pop("ledger_digest", None)
        ledger["ledger_digest"] = canonical_digest(ledger)
        with pytest.raises(ip.IntentProjectionError) as exc:
            ip.validate_intent_ledger(ledger)
        assert exc.value.code == expected or exc.value.code.startswith(expected + ":")


def test_req_148_negative():
    test_req_148_negative_mutation_matrix()
