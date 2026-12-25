"""AC-AES-290 negative: stale/orphan/link-only/intent-axis failures."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger
from aes import full_scope, intent_handoff_v1, intent_binding_v1, stages_v1
from aes.orchestration import AESError


def _raises(code, fn, *args, **kwargs):
    with pytest.raises(AESError) as exc:
        fn(*args, **kwargs)
    assert exc.value.code == code or exc.value.code.startswith(code + ":")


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


def test_req_151_negative_link_only_and_capsule_tamper():
    ledger = make_ledger()
    _raises("HANDOFF_INTENT_CAPSULE_MISSING",
            intent_handoff_v1.validate_handoff_intent,
            {"kind": "CKRSResearchHandoff", "links": ["HANDOFF.md"]},
            ledger=ledger, strict=True)
    capsule = intent_handoff_v1.create_handoff_capsule(ledger, projection_id="P-GOAL")
    _raises("HANDOFF_INTENT_CAPSULE_MISMATCH",
            intent_handoff_v1.verify_handoff_capsule,
            {**capsule, "objective": "changed"}, ledger=ledger)
    _raises("HANDOFF_INTENT_CAPSULE_MISMATCH",
            intent_handoff_v1.verify_handoff_capsule,
            capsule, expected_ledger_digest="0" * 64)


def test_req_151_negative_not_performed_axis_and_scope_mismatch():
    ledger = make_ledger()
    review = {
        "schema_version": 1, "kind": "AES_V1_REVIEW_RECEIPT", "profile": "ABAR",
        "axes": [{"axis": "intent_fidelity", "status": "NOT_PERFORMED"}],
    }
    _raises("INTENT_FIDELITY_NOT_PERFORMED",
            stages_v1.validate_intent_fidelity_axis, review, required=True)
    scope = _scope(ledger)
    errors = full_scope.validate_scope_contract(
        {k: v for k, v in scope.items() if k != "intent_projection_text"})
    assert "INTENT_SCOPE_PROJECTION_TEXT_MISSING" in errors
    # Orphan active atom in PA ledger is rejected by the single validator.
    orphan = make_ledger()
    orphan["atoms"].append({
        "atom_id": "A4", "anchor_id": "O-CUR-01",
        "quote": "Owner MUST preserve exact intent",
        "modality": "MUST", "authority": "OWNER_EXPLICIT", "status": "ACTIVE",
    })
    orphan.pop("ledger_digest")
    orphan["ledger_digest"] = intent_binding_v1.canonical_digest(orphan)
    _raises("INTENT_OBLIGATION_UNMAPPED",
            intent_binding_v1.validate_intent_ledger, orphan)


def test_req_151_negative_legacy_never_promoted():
    res = stages_v1.validate_intent_fidelity_axis(
        {"axes": []}, required=False)
    assert res["ok"] is False and res["status"] == "UNVERIFIED_LEGACY"
    res2 = intent_handoff_v1.validate_handoff_intent(
        {"kind": "CKRSResearchHandoff"}, strict=False)
    assert res2["ok"] is False and res2["status"] == "UNVERIFIED_LEGACY"


def test_req_151_negative():
    test_req_151_negative_link_only_and_capsule_tamper()
