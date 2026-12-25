"""AC-AES-305 negative: AI/history/unknown owner/duplicate/conflict fail-closed."""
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
        "decision_id": "DR-1", "subject_id": "S1", "change_kind": "FREEZE",
        "authority": "OWNER", "state": "OWNER_APPROVED",
        "owner_decision_ref": "O-CUR-01/decision",
        "owner_anchor_id": "O-CUR-01", "owner_repo": "AES",
    }
    rec.update(overrides)
    return rec


def _errors(rec):
    return rec["errors"]


def test_req_156_negative_ai_and_unapproved_lossy_fail():
    ledger = make_ledger()
    anchors = ledger["owner_intent_anchors"]
    ai = intent_governance_v1.validate_decision_record(
        _decision(decision_id="DR-AI", authority="AI_PROPOSAL",
                  owner_decision_ref=None, owner_anchor_id=None,
                  approved_by="Owner", state="OWNER_APPROVED"), anchors)
    assert not ai["ok"] and any("INTENT_AUTHORITY_LAUNDERED" in e for e in _errors(ai))
    lossy = intent_governance_v1.validate_decision_record(
        _decision(change_kind="LOSSY_PROJECTION", owner_decision_ref=None), anchors)
    assert not lossy["ok"] and any("INTENT_DECISION_UNAUTHORIZED" in e for e in _errors(lossy))
    missing_anchor = intent_governance_v1.validate_decision_record(
        _decision(owner_anchor_id="O-NOPE"), anchors)
    assert not missing_anchor["ok"]
    bad_owner = intent_governance_v1.validate_decision_record(
        _decision(owner_repo="UNKNOWN-REPO"), anchors)
    assert not bad_owner["ok"] and any("UNKNOWN_OWNER_REPO" in e for e in _errors(bad_owner))


def test_req_156_negative_forged_anchor_and_conflicting_authority():
    ledger = make_ledger()
    anchors = [dict(a) for a in ledger["owner_intent_anchors"]]
    anchors[0]["verbatim_sha256"] = "0" * 64
    forged = intent_governance_v1.validate_decision_record(_decision(), anchors)
    assert not forged["ok"] and any("QUOTE_SHA_MISMATCH" in e for e in _errors(forged))
    dup = intent_governance_v1.validate_decision_registry([
        _decision(decision_id="DR-A", owner_decision_ref="ref-a", chosen="A"),
        _decision(decision_id="DR-B", owner_decision_ref="ref-b", chosen="B"),
    ], make_ledger()["owner_intent_anchors"])
    assert not dup["ok"] and any("INTENT_GOVERNANCE_CONFLICT" in e for e in dup["errors"])


def test_req_156_negative_correction_requires_invalidation():
    ledger = make_ledger()
    out = intent_governance_v1.validate_decision_record(
        _decision(correction=True, supersedes=["OLD"]),
        ledger["owner_intent_anchors"])
    assert not out["ok"] and any("OWNER_CORRECTION_INVALIDATION_MISSING" in e
                                 for e in out["errors"])


def test_req_156_negative():
    test_req_156_negative_ai_and_unapproved_lossy_fail()
