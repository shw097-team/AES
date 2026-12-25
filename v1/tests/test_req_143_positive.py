"""AC-AES-265 positive: baseline RED -> fixed fixture GREEN harness."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger, make_mutants, make_goal_card
from aes import intent_binding_v1
from aes.orchestration import AESError


def test_req_143_positive_baseline_red_fixed_green_and_mutants():
    ledger = make_ledger()
    # Baseline RED: deliberately unbound old artifact is rejected.
    try:
        intent_binding_v1.validate_goal_card_intent(
            {"goal_id": "G-OLD", "objective": "unbound"}, ledger)
    except AESError as exc:
        assert exc.code == "INTENT_BINDING_MISSING"
    else:
        raise AssertionError("baseline probe was not RED")
    # Fixed fixture GREEN.
    assert intent_binding_v1.validate_goal_card_intent(
        make_goal_card(ledger), ledger)["ok"]
    # 19 negative mutants all caught.
    cases = make_mutants(ledger)
    assert len(cases) == 19
    for name, fn, expected in cases:
        try:
            fn()
        except AESError as exc:
            assert exc.code == expected or exc.code.startswith(expected + ":"), name
        else:
            raise AssertionError(f"mutant passed: {name}")


def test_req_143_positive():
    test_req_143_positive_baseline_red_fixed_green_and_mutants()
