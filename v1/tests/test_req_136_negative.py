"""AC-AES-245 negative: AES facade / nonexistent child path / CLOSED without evidence."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def _validate(rows):
    errors = []
    for row in rows:
        if not str(row.get("cr_id", "")).startswith("CR-R16-"):
            continue
        if not row.get("status", "").startswith("CLOSED"):
            continue
        if not row.get("receipt_ref"):
            errors.append(f"CLOSED_CR_RECEIPT_MISSING:{row['cr_id']}")
        for mod in str(row.get("canonical_module") or "").split(";"):
            if not mod:
                continue
            if "src/aes/" in mod and "pa_ases" not in mod and "ckrs_runtime" not in mod:
                errors.append(f"AES_FACADE_NOT_CHILD_OWNER:{row['cr_id']}:{mod}")
            cands = [ROOT / mod, WORKSPACE / "AES-PA-ASES" / mod,
                     WORKSPACE / "AES-CKRS" / mod]
            if not any(c.is_file() for c in cands):
                errors.append(f"CHILD_PATH_MISSING:{row['cr_id']}:{mod}")
    return errors


def test_req_136_negative_facade_and_missing_paths_rejected():
    p = ROOT / "AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert _validate(rows) == []
    bad = [dict(r) for r in rows]
    bad[0]["canonical_module"] = "src/aes/full_scope.py"
    bad[1]["canonical_module"] = "src/pa_ases/does_not_exist_v1.py"
    errs = _validate(bad)
    assert any("AES_FACADE" in e or "CHILD_PATH_MISSING" in e for e in errs)
    bad2 = [dict(r) for r in rows]
    bad2[0]["receipt_ref"] = ""
    assert any("RECEIPT_MISSING" in e for e in _validate(bad2))


def test_req_136_negative():
    test_req_136_negative_facade_and_missing_paths_rejected()
