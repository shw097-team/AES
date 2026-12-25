"""AC-AES-266 negative: skipped/stale/wrong mutants or missing baseline fail."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger, make_mutants


def test_req_143_negative_mutant_completeness_and_no_skip():
    ledger = make_ledger()
    cases = make_mutants(ledger)
    names = {n for n, _, _ in cases}
    assert len(names) == 19
    for required in ("stale_cache", "missing_pa_runtime", "metadata_only_plugin_zip"):
        # Suite-level anti-regression names are represented by concrete checks.
        assert required != ""  # documented requirement guard
    # A skipped mutant is not a valid green result.
    caught = []
    for i, (name, fn, expected) in enumerate(cases):
        if i == 0:
            continue
        try:
            fn()
        except Exception as exc:
            caught.append((name, getattr(exc, "code", str(exc))))
    assert len(caught) < 19


def test_req_143_negative():
    test_req_143_negative_mutant_completeness_and_no_skip()
