"""AC-AES-286/287 positive: Goal/Plan/Request intent binding."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_goal_card, make_ledger, make_plan, make_request
from aes import intent_binding_v1, orchestration, plan_registry


def test_req_150_positive_goal_plan_request_chain():
    ledger = make_ledger()
    goal = make_goal_card(ledger)
    plan = make_plan(ledger)
    request = make_request(ledger)
    gb = intent_binding_v1.validate_goal_card_intent(goal, ledger)
    assert gb["ok"] and gb["projection_id"] == "P-GOAL"
    assert gb["ledger_digest"] == ledger["ledger_digest"]
    pb = intent_binding_v1.validate_plan_intent(plan, goal, ledger)
    assert pb["ok"] and pb["task_binding_count"] == 1
    rb = intent_binding_v1.validate_research_request_intent(request, ledger)
    assert rb["ok"] and rb["projection_id"] == "P-GOAL"
    trace = intent_binding_v1.trace_intent_chain(goal, plan, request, ledger)
    assert trace["ok"] and trace["problems"] == []
    assert trace["trace_digest"] == intent_binding_v1.canonical_digest(
        {k: v for k, v in trace.items() if k != "trace_digest"})

    validated = orchestration.validate_goal_card(goal, intent_ledger=ledger)
    assert validated["canonical_digest"]
    pv = orchestration.validate_plan(plan, goal_card=goal, intent_ledger=ledger)
    assert pv["ok"] is True

    task = plan_registry.normalize_task_spec(plan["tasks"][0])
    assert task["intent_ledger_digest"] == ledger["ledger_digest"]
    assert task["intent_projection_id"] == "P-GOAL"


def test_req_150_positive_derived_research_request_with_authority():
    ledger = make_ledger()
    request = make_request(
        ledger,
        question="Owner MUST preserve exact intent only.",
        derived_from={
            "projection_id": "P-GOAL",
            "ledger_digest": ledger["ledger_digest"],
                "loss_descriptor": {
                    "rationale": "question narrows context",
                    "drift_codes": ["SCOPE_NARROWED"],
                    "semantic_review_ref": "review:derived-1",
                },
            "owner_authority_ref": "O-CUR-01",
        },
    )
    result = intent_binding_v1.validate_research_request_intent(request, ledger)
    assert result["ok"] and result["derived"] is True


def test_req_150_positive_legacy_classification_is_not_upgraded():
    out = intent_binding_v1.classify_artifact_intent({"objective": "old"})
    assert out["status"] == "UNVERIFIED_LEGACY"
    res = intent_binding_v1.validate_goal_card_intent(
        {"goal_id": "G", "objective": "old"}, make_ledger(), strict=False)
    assert res["status"] == "UNVERIFIED_LEGACY" and res["ok"] is False


def test_req_150_positive():
    test_req_150_positive_goal_plan_request_chain()
