"""AC-AES-289/290/291 positive: scope, review axis, handoff capsule."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger
from aes import full_scope, intent_handoff_v1, intent_binding_v1, stages_v1
from aes.orchestration import canonical_digest


def _scope(ledger):
    return {
        "schema_version": 2,
        "kind": "AES_FULL_SCOPE_CONTRACT",
        "mission_id": "M-INTENT",
        "source_manifest_ref": "AMBP/r17/sources.json",
        "owner_authority_ref": "AMBP/r17/OWNER-AUTHORIZATION-2026-12-25-r17.md",
        "claim_ceiling": "TEST_ENV_ONLY",
        "scope_revision": 18,
        "intent_binding_required": True,
        "intent_ledger_digest": ledger["ledger_digest"],
        "intent_projection_id": "P-GOAL",
        "intent_projection_text": (
            "Owner MUST preserve exact intent and MUST NOT silently narrow scope."),
        "intent_active_atoms": ["A1", "A2", "A3"],
        "outcomes": [{
            "id": "OUT-1", "necessity": "REQUIRED",
            "statement": "Owner MUST preserve exact intent",
            "cases": ["AC-1"], "source_refs": ["turn:U01"],
        }],
    }


def test_req_151_positive_scope_and_review_axis():
    ledger = make_ledger()
    errors = full_scope.validate_scope_contract(_scope(ledger))
    assert not [e for e in errors if e.startswith("INTENT_")]
    review = {
        "schema_version": 1,
        "kind": "AES_V1_REVIEW_RECEIPT",
        "profile": "ABAR",
        "axes": [
            *({"axis": a, "status": "OK"} for a in stages_v1.ABAR_AXES),
            {"axis": "intent_fidelity", "status": "OK",
             "semantic_alignment": {"status": "OK", "basis": "raw quote exact"},
             "atom_to_projection": {"A1": "P-GOAL", "A2": "P-GOAL", "A3": "P-LEGACY"}},
        ],
    }
    out = stages_v1.validate_intent_fidelity_axis(review, required=True)
    assert out["ok"] and out["status"] == "VALID"


def test_req_151_positive_handoff_capsule_roundtrip():
    ledger = make_ledger()
    capsule = intent_handoff_v1.create_handoff_capsule(
        ledger, projection_id="P-GOAL", decision_pending=["CR-OPEN-1"])
    receipt = intent_handoff_v1.verify_handoff_capsule(
        capsule, ledger=ledger, expected_ledger_digest=ledger["ledger_digest"])
    assert receipt["ok"] and receipt["active_atom_count"] == 3
    assert capsule["must_atoms"] == ["A1", "A3"]
    assert capsule["must_not_atoms"] == ["A2"]
    handoff = intent_handoff_v1.attach_capsule_to_handoff(
        {"kind": "CKRSResearchHandoff", "ok": True}, capsule)
    assert intent_handoff_v1.validate_handoff_intent(
        handoff, ledger=ledger, strict=True)["ok"] is True
    assert capsule["capsule_digest"] == canonical_digest(
        {k: v for k, v in capsule.items() if k != "capsule_digest"})


def test_req_151_positive_trace_recomputes_digests():
    ledger = make_ledger()
    capsule = intent_handoff_v1.create_handoff_capsule(
        ledger, projection_id="P-GOAL")
    assert capsule["ledger_digest"] == ledger["ledger_digest"]
    assert len(capsule["verbatim_anchors"]) >= 2


def test_req_151_positive():
    test_req_151_positive_scope_and_review_axis()
