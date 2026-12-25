"""AC-AES-295 positive: 19 exact-error-set mutants, lossy/replay controls."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import (
    make_goal_card, make_ledger, make_lossy_positive_ledger,
    make_mutants, make_plan, make_request,
)
from aes import intent_binding_v1, intent_handoff_v1
from aes.orchestration import AESError


def test_req_153_positive_nineteen_exact_error_set_mutants():
    ledger = make_ledger()
    cases = make_mutants(ledger)
    assert len(cases) == 19
    caught = {}
    for name, fn, expected in cases:
        with pytest.raises(AESError) as exc:
            fn()
        assert exc.value.code == expected or exc.value.code.startswith(expected + ":"), (
            name, expected, exc.value.code)
        caught[name] = exc.value.code
    assert len(caught) == 19


def test_req_153_positive_owner_authorized_lossy_and_roundtrip_controls():
    ledger = make_lossy_positive_ledger()
    validation = intent_binding_v1.validate_intent_ledger(ledger)
    assert validation["ok"] and validation["active_atom_count"] == 3
    goal = make_goal_card(
        ledger,
        objective="Owner wants to preserve exact intent.",
    )
    assert intent_binding_v1.validate_goal_card_intent(goal, ledger)["ok"]

    # Verified roundtrip: ledger -> Goal/Plan/Request -> handoff capsule.
    ledger2 = make_ledger()
    goal2 = make_goal_card(ledger2)
    plan2 = make_plan(ledger2)
    req2 = make_request(ledger2)
    trace = intent_binding_v1.trace_intent_chain(goal2, plan2, req2, ledger2)
    assert trace["ok"] is True
    capsule = intent_handoff_v1.create_handoff_capsule(ledger2, projection_id="P-GOAL")
    assert intent_handoff_v1.verify_handoff_capsule(capsule, ledger=ledger2)["ok"]


def test_req_153_positive_six_baseline_probes_remain_red_then_green():
    ledger = make_ledger()
    legacy_goal = {"goal_id": "G-OLD", "objective": "old unbound objective"}
    legacy_request = {"question": "old unbound question"}
    legacy_review = {"axes": [{"axis": "intent_fidelity", "status": "NOT_PERFORMED"}]}
    red = []
    for fn in (
        lambda: intent_binding_v1.validate_goal_card_intent(legacy_goal, ledger),
        lambda: intent_binding_v1.validate_research_request_intent(legacy_request, ledger),
        lambda: intent_binding_v1.validate_intent_ledger({"turns": []}),
        lambda: intent_binding_v1.validate_plan_intent({"tasks": []}, legacy_goal, ledger),
        lambda: intent_handoff_v1.validate_handoff_intent({"links": []}, strict=True),
        lambda: __import__("aes.stages_v1", fromlist=["x"]).validate_intent_fidelity_axis(
            legacy_review, required=True),
    ):
        with pytest.raises(AESError):
            fn()
        red.append(True)
    assert len(red) == 6
    # The fixed fixture is GREEN (positive control).
    goal = make_goal_card(ledger)
    assert intent_binding_v1.validate_goal_card_intent(goal, ledger)["ok"]


def test_req_153_positive():
    test_req_153_positive_nineteen_exact_error_set_mutants()
