"""AC-AES-296 negative: skipped mutants / missing positive control fail self-check."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from intent_fidelity_fixtures import make_ledger, make_mutants
from aes.orchestration import AESError


def _run_suite(ledger, *, skip_name=None, required=19, positive_control=True):
    if not positive_control or required != 19:
        return {"ok": False, "errors": ["POSITIVE_CONTROL_OR_MUTANT_COUNT_INVALID"]}
    cases = make_mutants(ledger)
    caught = []
    skipped = []
    for name, fn, expected in cases:
        if name == skip_name:
            skipped.append(name)
            continue
        try:
            fn()
        except AESError as exc:
            if exc.code == expected or exc.code.startswith(expected + ":"):
                caught.append(name)
    ok = len(caught) == 19 and not skipped
    return {"ok": ok, "caught": caught, "skipped": skipped,
            "errors": [] if ok else ["MUTANT_SKIPPED_OR_NOT_CAUGHT"]}


def test_req_153_negative_no_skip_and_exact_error_set_required():
    ledger = make_ledger()
    good = _run_suite(ledger)
    assert good["ok"] and len(good["caught"]) == 19 and good["skipped"] == []
    skipped = _run_suite(ledger, skip_name="orphan_atom")
    assert skipped["ok"] is False and skipped["skipped"] == ["orphan_atom"]
    assert _run_suite(ledger, required=18)["ok"] is False
    assert _run_suite(ledger, positive_control=False)["ok"] is False


def test_req_153_negative_mutations_cannot_pass_as_green():
    ledger = make_ledger()
    # Every mutant is itself rejected; a fake PASS on one would fail exact set.
    cases = make_mutants(ledger)
    assert len({n for n, _, _ in cases}) == 19
    assert all(expected for _, _, expected in cases)
    with pytest.raises(AESError):
        cases[0][1]()


def test_req_153_negative():
    test_req_153_negative_no_skip_and_exact_error_set_required()
