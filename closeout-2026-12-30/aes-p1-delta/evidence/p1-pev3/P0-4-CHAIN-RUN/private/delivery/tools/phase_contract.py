#!/usr/bin/env python3
"""Derive and verify the qualification phase contract (291 exact cases).

The authority splits the 291 cases in two ways that must never be confused:

* which cases the trusted harness can evaluate for an exact subject
  (``qualification/product/oracle.json`` on the protected ref), and
* which cases can only be decided by a subject-bound independent adjudication
  (host triggers, private-install/use/restore observations, governance gates).

The tool derives both sets from frozen inputs, proves they are a partition of
the authoritative ``acceptance/cases.tsv``, and emits the exact-set digests a
release policy must freeze.  It never approves anything: without a governance
record whose ``status`` is ``APPROVED`` and whose digests match the derived
sets, the verdict is ``NOT_APPROVED`` and the exit code is 1.

This is the machine half of CR-QUALIFICATION-PHASE-CONTRACT (2026-12-10); the
denominator stays 291 and no case is dropped, renamed or re-weighted.

  python phase_contract.py derive --cases acceptance/cases.tsv \
         --harness-oracle oracle.json --cr PHASE-CONTRACT-CR.json \
         --out PHASE-CONTRACT.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

CR_KIND = "QUALIFICATION_PHASE_CONTRACT"


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def set_digest(case_ids) -> str:
    return hashlib.sha256(canonical(sorted(case_ids)).encode("utf-8")).hexdigest()


def read_cases(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    ids = [r["case_id"].strip() for r in rows]
    expected = {r["case_id"].strip(): r.get("expected", "") for r in rows}
    return {"ids": ids, "expected": expected}


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def derive(*, cases_ids, harness_ids, cr=None) -> dict:
    problems = []
    ordered = list(cases_ids)
    seen = {}
    for cid in ordered:
        seen[cid] = seen.get(cid, 0) + 1
    dupes = sorted(k for k, v in seen.items() if v > 1)
    if dupes:
        problems.append({"code": "CASE_DUPLICATE", "detail": dupes[:10]})
    case_set = set(ordered)
    harness = {str(x).strip() for x in harness_ids if str(x).strip()}
    foreign = sorted(harness - case_set)
    if foreign:
        problems.append({"code": "HARNESS_FOREIGN_CASE", "detail": foreign[:10]})
    adjudicated = case_set - harness
    if not harness:
        problems.append({"code": "HARNESS_SET_EMPTY", "detail": []})
    if not adjudicated:
        problems.append({"code": "ADJUDICATED_SET_EMPTY", "detail": []})
    if harness & adjudicated:
        problems.append({"code": "SETS_NOT_DISJOINT", "detail": sorted(harness & adjudicated)[:10]})
    union = harness | adjudicated
    if union != case_set:
        problems.append({"code": "UNION_NOT_AUTHORITATIVE",
                         "detail": sorted(case_set - union)[:10]})

    harness_digest = set_digest(harness)
    adjudicated_digest = set_digest(adjudicated)
    union_digest = set_digest(case_set)

    approved = False
    cr_problems = []
    if cr is None:
        cr_problems.append("CR_MISSING")
    elif not isinstance(cr, dict) or cr.get("kind") != CR_KIND:
        cr_problems.append("CR_KIND_MALFORMED")
    else:
        if cr.get("status") != "APPROVED":
            cr_problems.append("CR_NOT_APPROVED")
        if not isinstance(cr.get("approved_by"), str) or not cr["approved_by"].strip():
            cr_problems.append("CR_APPROVER_MISSING")
        if not isinstance(cr.get("approved_at"), str) or not cr["approved_at"].strip():
            cr_problems.append("CR_TIMESTAMP_MISSING")
        for key, want in (("case_set_sha256", union_digest),
                          ("harness_case_set_sha256", harness_digest),
                          ("adjudicated_case_set_sha256", adjudicated_digest)):
            if cr.get(key) != want:
                cr_problems.append(f"CR_{key.upper()}_MISMATCH")
        if cr.get("case_count") != len(case_set):
            cr_problems.append("CR_CASE_COUNT_MISMATCH")
    approved = not problems and not cr_problems

    return {
        "schema_version": 1,
        "kind": "QUALIFICATION_PHASE_CONTRACT",
        "case_count": len(case_set),
        "harness": {
            "count": len(harness),
            "case_set_sha256": harness_digest,
            "stage": "PRE_PROMOTION_HARNESS",
            "case_ids": sorted(harness),
        },
        "adjudicated": {
            "count": len(adjudicated),
            "case_set_sha256": adjudicated_digest,
            "stage": "PRE_PROMOTION_ADJUDICATED",
            "case_ids": sorted(adjudicated),
        },
        "union": {
            "count": len(case_set),
            "case_set_sha256": union_digest,
        },
        "problems": problems,
        "cr_problems": cr_problems,
        "approved": approved,
        "verdict": "APPROVED" if approved else "NOT_APPROVED",
        "note": ("The denominator stays 291. Harness and adjudicated sets are "
                 "both required before promotion; the union digest is what a "
                 "release policy freezes in full_prequal_case_set_sha256."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive")
    d.add_argument("--cases", required=True)
    d.add_argument("--harness-oracle", required=True)
    d.add_argument("--cr", default="")
    d.add_argument("--out", default="PHASE-CONTRACT.json")
    args = ap.parse_args(argv)

    cases = read_cases(Path(args.cases))
    oracle = load_json(Path(args.harness_oracle))
    harness_ids = list(oracle.keys()) if isinstance(oracle, dict) else list(oracle or [])
    cr = load_json(Path(args.cr)) if args.cr else None
    out = derive(cases_ids=cases["ids"], harness_ids=harness_ids, cr=cr)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"],
                      "harness": out["harness"]["count"],
                      "adjudicated": out["adjudicated"]["count"],
                      "union_sha256": out["union"]["case_set_sha256"],
                      "problems": out["problems"],
                      "cr_problems": out["cr_problems"]}, ensure_ascii=False))
    return 0 if out["approved"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
