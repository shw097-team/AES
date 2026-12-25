"""AC-AES-304 positive: Owner decision/freeze provenance and authority separation."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger
from aes import intent_governance_v1


def _decision(**overrides):
    rec = {
        "decision_id": "DR-1",
        "subject_id": "FREEZE-R17",
        "change_kind": "FREEZE",
        "authority": "OWNER",
        "state": "OWNER_APPROVED",
        "owner_decision_ref": "O-CUR-01/decision",
        "owner_anchor_id": "O-CUR-01",
        "owner_explicit": "Owner MUST keep legacy history immutable.",
        "reviewer_inference": "independent reviewer agrees",
        "ai_proposal": "AI suggested version 1.1.0",
        "owner_repo": "AES",
    }
    rec.update(overrides)
    return rec


def test_req_156_positive_owner_decision_bound_to_anchor():
    ledger = make_ledger()
    anchors = ledger["owner_intent_anchors"]
    rec = intent_governance_v1.validate_decision_record(_decision(), anchors)
    assert rec["ok"] and rec["status"] == "PASS"
    assert rec["fields"]["owner_explicit"] and rec["fields"]["ai_proposal"]
    # AI proposal remains in its own field and never occupies Owner decision.
    assert any("AI suggested" in x for x in rec["fields"]["ai_proposal"])
    reg = intent_governance_v1.validate_decision_registry(
        [_decision()], anchors)
    assert reg["ok"] and reg["record_count"] == 1
    assert reg["receipt_digest"] == intent_governance_v1.canonical_digest(
        {k: v for k, v in reg.items() if k != "receipt_digest"})


def test_req_156_positive_owner_correction_supersedes_and_invalidates():
    ledger = make_ledger()
    rec = _decision(
        decision_id="DR-CORR-1",
        change_kind="OWNER_CORRECTION",
        correction=True,
        supersedes=["ASSUMPTION-01"],
        downstream_invalidation=["T229", "T231"],
    )
    out = intent_governance_v1.validate_decision_record(
        rec, ledger["owner_intent_anchors"])
    assert out["ok"]


def test_req_156_positive_historical_and_reviewer_fields_separated():
    ledger = make_ledger()
    rec = _decision(
        decision_id="DR-HIST-1",
        authority="HISTORICAL",
        change_kind="HISTORICAL",
        owner_decision_ref=None,
        owner_anchor_id=None,
        owner_explicit=None,
        ai_proposal=None,
        reviewer_inference=None,
    )
    out = intent_governance_v1.validate_decision_record(
        rec, ledger["owner_intent_anchors"])
    assert out["ok"] and out["fields"]["historical"] == []


def test_req_156_positive():
    test_req_156_positive_owner_decision_bound_to_anchor()
