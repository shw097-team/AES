"""REQ-AES-135: additive r18 DAG has no broad/overlap/cross-repo scope."""
from __future__ import annotations

import csv
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]


def test_r16_write_scope_exclusivity():
    with (ROOT / "AMBP/r19/dag.tsv").open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert governance_v1.validate_write_scope_exclusivity(
        rows, root=ROOT, workspace_root=ROOT.parent) == []
