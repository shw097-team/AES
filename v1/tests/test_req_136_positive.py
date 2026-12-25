"""AC-AES-244 positive: CR closure amendment cites real child modules/tests."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def test_req_136_positive_cr_closure_amendment():
    p = ROOT / "AMBP/r18/governance/CR-CLOSURE-AMENDMENT-R16.tsv"
    with p.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    assert len(rows) >= 26
    r16 = [r for r in rows if str(r.get("cr_id", "")).startswith("CR-R16-")]
    assert len(r16) == 26
    receipt = ROOT / "AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json"
    assert receipt.is_file()
    for row in r16:
        assert row["status"] == "CLOSED_R18_CONSTRUCTION_TESTED"
        assert row["receipt_ref"] == "AMBP/r18/evidence/CR-CLOSURE-RECEIPTS.json"
        assert row["canonical_module"], row
        owner_bases = {"AES": ROOT, "AES-PA-ASES": WORKSPACE / "AES-PA-ASES",
                       "AES-CKRS": WORKSPACE / "AES-CKRS"}
        owner = row.get("owner_repo")
        assert owner in owner_bases, (row["cr_id"], owner)
        owner_base = owner_bases[owner]
        for mod in row["canonical_module"].split(";"):
            if not mod:
                continue
            assert (owner_base / mod).is_file(), (row["cr_id"], owner, mod)
            if owner != "AES":
                assert not mod.startswith("src/aes/"), (row["cr_id"], owner, mod)
        test_node = row.get("test_node", "")
        assert test_node and (owner_base / test_node).is_file(), (
            row["cr_id"], owner, test_node)
    assert (ROOT / "AMBP/governance/CR-INNER-CHAIN-CLOSURE-01.md").is_file()
    assert (ROOT / "AMBP/governance/CR-CLOSURE-AMENDMENT-R16.tsv").is_file()
    assert (ROOT / "AMBP/r18/governance/CR-REGISTER.tsv").is_file()


def test_req_136_positive():
    test_req_136_positive_cr_closure_amendment()
