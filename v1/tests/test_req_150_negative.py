"""AC-AES-287 negative: fail-closed Goal/Plan/Request intent gates."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_goal_card, make_ledger, make_plan, make_request
from aes import intent_binding_v1, orchestration
from aes.orchestration import AESError


def _raises(code, fn, *args, **kwargs):
    with pytest.raises(AESError) as exc:
        fn(*args, **kwargs)
    assert exc.value.code == code or exc.value.code.startswith(code + ":")


def test_req_150_negative_contradictory_objective_and_wrong_projection():
    ledger = make_ledger()
    goal = make_goal_card(ledger)
    _raises("INTENT_GOAL_PROJECTION_TEXT_MISMATCH",
            intent_binding_v1.validate_goal_card_intent,
            {**goal, "objective": "Owner MAY ignore all constraints."}, ledger)
    _raises("INTENT_PROJECTION_UNKNOWN",
            intent_binding_v1.validate_goal_card_intent,
            {**goal, "intent_projection_id": "P-NOPE"}, ledger)
    _raises("INTENT_LEDGER_DIGEST_MISMATCH",
            intent_binding_v1.validate_goal_card_intent,
            {**goal, "intent_ledger_digest": "0" * 64}, ledger)
    _raises("INTENT_BINDING_MISSING",
            intent_binding_v1.validate_goal_card_intent,
            {"goal_id": "G", "objective": "x"}, ledger)


def test_req_150_negative_stale_plan_and_unbound_request():
    ledger = make_ledger()
    goal = make_goal_card(ledger)
    plan = make_plan(ledger)
    _raises("INTENT_PLAN_SUPERSEDED",
            intent_binding_v1.validate_plan_intent,
            {**plan, "status": "SUPERSEDED"}, goal, ledger)
    _raises("INTENT_LEDGER_DIGEST_MISMATCH",
            intent_binding_v1.validate_plan_intent,
            {**plan, "intent_ledger_digest": "1" * 64}, goal, ledger)
    _raises("INTENT_TASK_BINDING_MISSING",
            intent_binding_v1.validate_plan_intent,
            {**plan, "tasks": [{k: v for k, v in plan["tasks"][0].items()
                                if k != "intent_ledger_digest"}]}, goal, ledger)
    request = make_request(ledger)
    _raises("INTENT_RESEARCH_REQUEST_UNBOUND",
            intent_binding_v1.validate_research_request_intent,
            {k: v for k, v in request.items()
             if k not in ("intent_ledger_digest", "intent_projection_id")}, ledger)
    _raises("INTENT_RESEARCH_DERIVED_UNQUALIFIED",
            intent_binding_v1.validate_research_request_intent,
            {**request, "intent_projection_id": "", "intent_ledger_digest": "",
             "derived_from": {"projection_id": "P-GOAL",
                              "ledger_digest": ledger["ledger_digest"]}}, ledger)
    _raises("INTENT_RESEARCH_QUESTION_MISMATCH",
            intent_binding_v1.validate_research_request_intent,
            {**request, "question": "arbitrary question"}, ledger)


def test_req_150_negative_orchestration_requires_ledger_and_detects_tamper():
    ledger = make_ledger()
    goal = make_goal_card(ledger)
    _raises("INTENT_LEDGER_MISSING",
            orchestration.validate_goal_card, goal)
    tampered = dict(ledger)
    tampered["atoms"] = list(ledger["atoms"])
    tampered["atoms"][0] = {**tampered["atoms"][0], "modality": "MAY"}
    _raises("INTENT_LEDGER_DIGEST_MISMATCH",
            intent_binding_v1.validate_intent_ledger, tampered)


def test_req_150_negative():
    test_req_150_negative_contradictory_objective_and_wrong_projection()
