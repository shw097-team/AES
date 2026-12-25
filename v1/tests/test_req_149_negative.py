"""AC-AES-284 negative: unmapped task/AC and empty affected case set fail."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PA = ROOT.parent / "AES-PA-ASES"
if str(PA / "src") not in sys.path:
    sys.path.insert(0, str(PA / "src"))

from pa_ases import intent_delta_v1 as d


def test_req_149_negative_unmapped_and_empty_cases():
    base = {
        "requirements": [{"id": "REQ-AES-1", "text": "old"}],
        "acceptance_cases": [],
        "turns": [], "non_goals": [],
        "dag": [{"task_id": "T1", "depends_on": [], "requirement_refs": ["REQ-AES-1"]}],
        "requirement_traceability": [{"requirement_id": "REQ-AES-1",
                                      "tasks": ["T1"], "acceptance_cases": []}],
    }
    new = {**base, "requirements": [{"id": "REQ-AES-1", "text": "reversed"}]}
    out = d.semantic_delta(base, new)
    assert out["ok"] is False
    assert "INTENT_DELTA_CASE_UNMAPPED:REQ-AES-1" in out["errors"]
    assert "INTENT_DELTA_CASE_SET_EMPTY" in out["errors"]
    # Missing task mapping.
    base2 = {"requirements": [{"id": "REQ-AES-1", "text": "old"}],
             "acceptance_cases": [{"id": "AC-1", "requirement": "REQ-AES-1",
                                    "expected": "old"}],
             "dag": [], "requirement_traceability": [], "turns": [], "non_goals": []}
    new2 = {**base2, "requirements": [{"id": "REQ-AES-1", "text": "new"}]}
    out2 = d.semantic_delta(base2, new2)
    assert "INTENT_DELTA_TASK_UNMAPPED:REQ-AES-1" in out2["errors"]
    assert out2["ok"] is False


def test_req_149_negative():
    test_req_149_negative_unmapped_and_empty_cases()
