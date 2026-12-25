"""AC-AES-241 positive: exclusive r15/r16 owner scopes, no broad/overlap."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
R18 = ROOT / "AMBP/r18"


def test_req_135_positive_scope_exclusivity_and_r14_preservation():
    with (R18 / "dag.tsv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) == 238
    errors = governance_v1.validate_write_scope_exclusivity(
        rows, root=ROOT, workspace_root=WORKSPACE, start=209, end=235)
    assert errors == []
    active = [r for r in rows if r["task_id"] in {f"T{i}" for i in range(209, 236)}]
    assert len(active) == 27
    for row in active:
        assert row["owner_repo"] in ("AES", "AES-PA-ASES", "AES-CKRS")
        assert "src/pa_ases" not in row["write_scope"].split(";")
    r14 = json.loads((ROOT / "AMBP/r14/sources.json").read_text(encoding="utf-8"))
    assert len(r14["requirements"]) == 130
    assert len(r14["dag"]) == 208
    assert len(r14["acceptance_cases"]) == 228


def test_req_135_positive():
    test_req_135_positive_scope_exclusivity_and_r14_preservation()
