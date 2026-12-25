"""T223 baseline RED -> fixed fixture GREEN required probes."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_goal_card, make_ledger
from aes import intent_binding_v1, intent_handoff_v1, stages_v1
from aes.orchestration import AESError


def test_r16_baseline_red_and_fixed_green():
    ledger = make_ledger()
    probes = [
        lambda: intent_binding_v1.validate_goal_card_intent({"objective": "unbound"}, ledger),
        lambda: intent_binding_v1.validate_research_request_intent({"question": "unbound"}, ledger),
        lambda: intent_binding_v1.validate_intent_ledger({"turns": []}),
        lambda: intent_handoff_v1.validate_handoff_intent({"links": []}, strict=True),
        lambda: stages_v1.validate_intent_fidelity_axis(
            {"axes": [{"axis": "intent_fidelity", "status": "NOT_PERFORMED"}]},
            required=True),
        lambda: intent_binding_v1.validate_plan_intent(
            {"tasks": []}, {"goal_id": "G"}, ledger),
    ]
    for probe in probes:
        with pytest.raises(AESError):
            probe()
    assert intent_binding_v1.validate_goal_card_intent(
        make_goal_card(ledger), ledger)["ok"]
