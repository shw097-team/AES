"""T223 required anti-regression suite: 19 exact mutants all caught."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger, make_mutants
from aes.orchestration import AESError


def test_r16_anti_regression_19_mutants():
    cases = make_mutants(make_ledger())
    assert len(cases) == 19
    for name, fn, expected in cases:
        try:
            fn()
        except AESError as exc:
            assert exc.code == expected or exc.code.startswith(expected + ":"), (
                name, expected, exc.code)
        else:
            raise AssertionError(f"anti-regression mutant passed: {name}")
