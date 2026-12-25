"""AC-AES-283/285 positive: same-ID semantic delta and REVISE recompile digest."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_delta_v1 as d


def _doc(text="original", expected="expected-original"):
    return {
        "requirements": [{"id": "REQ-AES-1", "text": text}],
        "acceptance_cases": [{"id": "AC-1", "requirement": "REQ-AES-1",
                              "expected": expected}],
        "turns": [{"id": "U1", "text": "original", "role": "explicit",
                   "supersedes": []}],
        "non_goals": ["no fourth runtime"],
        "dag": [{"task_id": "T1", "depends_on": [], "requirement_refs": ["REQ-AES-1"]},
                {"task_id": "T2", "depends_on": ["T1"], "requirement_refs": []}],
        "requirement_traceability": [{"requirement_id": "REQ-AES-1", "tasks": ["T1"],
                                      "acceptance_cases": ["AC-1"]}],
        "atoms": [{"atom_id": "A1", "modality": "MUST", "quote": "x"}],
        "projections": [{"projection_id": "P1", "text": "x"}],
    }


def test_req_149_positive_same_id_change_without_id_list_and_revise_receipt():
    base, new = _doc(), _doc("reversed", "expected-reversed")
    new["turns"][0]["text"] = "corrected"
    new["non_goals"] = ["different"]
    new["atoms"][0]["modality"] = "MAY"
    new["projections"][0]["text"] = "y"
    delta = d.semantic_delta(base, new)
    assert delta["ok"] is True and delta["requires_recompile"] is True
    assert delta["changed_requirements"] == ["REQ-AES-1"]
    assert delta["affected_cases"] == ["AC-1"]
    assert delta["affected_tasks"] == ["T1", "T2"]
    assert delta["base_digest"] and delta["new_digest"]
    assert delta["base_digest"] != delta["new_digest"]
    rev = d.revise_recompile(base, new)
    assert rev["compiled_bundle_digest"]
    assert d.require_recompile(delta) is True
    assert d.require_recompile(d.semantic_delta(base, _doc())) is False


def test_req_149_positive():
    test_req_149_positive_same_id_change_without_id_list_and_revise_receipt()
