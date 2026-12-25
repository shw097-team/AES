"""AC-AES-242 negative: cross-repo/broad/overlap/owner mismatch rejected."""
from __future__ import annotations

import copy
import csv
from pathlib import Path

from aes import governance_v1

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
R18 = ROOT / "AMBP/r18"


def _rows():
    with (R18 / "dag.tsv").open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _task(rows, tid):
    return next(r for r in rows if r["task_id"] == tid)


def test_req_135_negative_mutations_fail_closed():
    rows = _rows()
    bad = copy.deepcopy(rows)
    _task(bad, "T210")["write_scope"] += ";AES::src/aes/__init__.py"
    errs = governance_v1.validate_write_scope_exclusivity(
        bad, root=ROOT, workspace_root=WORKSPACE)
    assert any("DAG_SCOPE_CROSS_REPO" in e for e in errs)
    bad = copy.deepcopy(rows)
    _task(bad, "T211")["write_scope"] += ";AES-PA-ASES::src/pa_ases"
    errs = governance_v1.validate_write_scope_exclusivity(
        bad, root=ROOT, workspace_root=WORKSPACE)
    assert any("DAG_SCOPE_BROAD_OR_UNSAFE" in e for e in errs)
    bad = copy.deepcopy(rows)
    _task(bad, "T213")["write_scope"] += \
        ";AES-CKRS::plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py"
    errs = governance_v1.validate_write_scope_exclusivity(
        bad, root=ROOT, workspace_root=WORKSPACE)
    assert any("DAG_SCOPE_OVERLAP" in e for e in errs)
    bad = copy.deepcopy(rows)
    _task(bad, "T220")["owner_repo"] = "AES-CKRS"
    errs = governance_v1.validate_write_scope_exclusivity(
        bad, root=ROOT, workspace_root=WORKSPACE)
    assert any("DAG_SCOPE_CROSS_REPO" in e for e in errs)


def test_req_135_negative():
    test_req_135_negative_mutations_fail_closed()
