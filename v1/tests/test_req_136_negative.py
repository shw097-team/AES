"""AC-AES-245 negative: AES facade / wrong-owner path / missing evidence rejected."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent
BASES = {"AES": ROOT, "AES-PA-ASES": WORKSPACE / "AES-PA-ASES",
         "AES-CKRS": WORKSPACE / "AES-CKRS"}


def _validate(rows):
    errors = []
    for row in rows:
        if not str(row.get("cr_id", "")).startswith("CR-R16-"):
            continue
        if not row.get("status", "").startswith("CLOSED"):
            continue
        if not row.get("receipt_ref"):
            errors.append(f"CLOSED_CR_RECEIPT_MISSING:{row['cr_id']}")
        owner = row.get("owner_repo")
        if owner not in BASES:
            errors.append(f"UNKNOWN_OWNER_REPO:{row['cr_id']}:{owner}")
            continue
        base = BASES[owner]
        for mod in str(row.get("canonical_module") or "").split(";"):
            if not mod:
                continue
            if owner != "AES" and (mod == "src/aes" or mod.startswith("src/aes/")):
                errors.append(f"AES_FACADE_NOT_CHILD_OWNER:{row['cr_id']}:{mod}")
            if not (base / mod).is_file():
                errors.append(f"OWNER_PATH_MISSING:{row['cr_id']}:{owner}:{mod}")
        test_node = str(row.get("test_node") or "")
        if not test_node:
            errors.append(f"OWNER_TEST_MISSING:{row['cr_id']}:{owner}")
        elif not (base / test_node).is_file():
            errors.append(f"OWNER_TEST_MISSING:{row['cr_id']}:{owner}:{test_node}")
    return errors


def test_req_136_negative_facade_and_missing_paths_rejected():
    p = ROOT / "AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert _validate(rows) == []
    bad = [dict(r) for r in rows]
    # CR-R16-01 owner is AES-PA-ASES: citing src/aes is AES-facade substitution
    bad[0]["canonical_module"] = "src/aes/full_scope.py"
    # CR-R16-02 owner is AES: nonexistent canonical path rejected
    bad[1]["canonical_module"] = "src/aes/does_not_exist_v1.py"
    errs = _validate(bad)
    assert any("AES_FACADE" in e for e in errs), errs
    assert any("OWNER_PATH_MISSING" in e for e in errs), errs
    bad2 = [dict(r) for r in rows]
    bad2[0]["receipt_ref"] = ""
    assert any("RECEIPT_MISSING" in e for e in _validate(bad2))
    bad3 = [dict(r) for r in rows]
    bad3[0]["test_node"] = "v1/tests/test_req_131_positive.py"  # AES-only test for PA-owned CR
    assert any("OWNER_TEST_MISSING" in e and "CR-R16-01" in e for e in _validate(bad3))


def test_req_136_negative():
    test_req_136_negative_facade_and_missing_paths_rejected()
