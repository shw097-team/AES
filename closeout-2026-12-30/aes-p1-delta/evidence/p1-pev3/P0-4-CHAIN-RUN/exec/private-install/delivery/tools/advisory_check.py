#!/usr/bin/env python3
"""Check an advisory docket: real files, real digests, only approved cases.

An advisory docket maps cases to raw artifacts.  It is not a verdict, but it
must still be true about its own contents: every listed case has to be on the
approved adjudicated side, and every referenced artifact has to exist with the
digest the docket claims.

  python advisory_check.py --docket DOCKET.json --cases acceptance/cases.tsv \
         --contract PHASE-CONTRACT.json --evidence-root <M/evidence> --out out.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from adjudication_record import _under_root

SUPPORT = {"DIRECT", "PARTIAL"}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(*, docket, cases_path, contract, evidence_root,
          docket_sha256=None, cases_sha256=None, contract_sha256=None) -> dict:
    problems = []
    with Path(cases_path).open(encoding="utf-8-sig", newline="") as fh:
        authority = {r["case_id"].strip() for r in csv.DictReader(fh, delimiter="\t")}
    adjudicated = set((contract.get("adjudicated") or {}).get("case_ids") or [])
    if not adjudicated:
        problems.append({"code": "CONTRACT_NOT_APPROVED_OR_EMPTY"})
    rows = docket.get("rows") or []
    if not rows:
        problems.append({"code": "DOCKET_EMPTY"})
    seen = set()
    root = Path(evidence_root)
    for row in rows:
        cid = row.get("case_id")
        if cid not in authority:
            problems.append({"code": "CASE_NOT_IN_AUTHORITY", "detail": cid})
            continue
        if adjudicated and cid not in adjudicated:
            problems.append({"code": "CASE_NOT_ADJUDICATED", "detail": cid})
        if cid in seen:
            problems.append({"code": "CASE_DUPLICATE", "detail": cid})
        seen.add(cid)
        if row.get("support") not in SUPPORT:
            problems.append({"code": "SUPPORT_UNKNOWN", "detail": f"{cid}:{row.get('support')}"})
        arts = row.get("artifacts") or []
        if not arts:
            problems.append({"code": "NO_ARTIFACT", "detail": cid})
        for art in arts:
            rel = art.get("path")
            if not isinstance(rel, str) or not rel.strip():
                problems.append({"code": "ARTIFACT_PATH_MALFORMED",
                                 "detail": f"{cid}:{rel!r}"})
                continue
            # An advisory row must not borrow evidence from outside the
            # declared root: ".." segments and absolute paths are refusals,
            # not a different location for the same file.
            target = _under_root(root, rel)
            if target is None:
                problems.append({"code": "ARTIFACT_PATH_ESCAPE",
                                 "detail": f"{cid}:{rel}"})
                continue
            if not Path(target).is_file():
                problems.append({"code": "ARTIFACT_MISSING", "detail": f"{cid}:{rel}"})
                continue
            if art.get("sha256") != sha(target):
                problems.append({"code": "ARTIFACT_DIGEST_MISMATCH",
                                 "detail": f"{cid}:{rel}"})
    return {
        "schema_version": 1,
        "kind": "ADVISORY_DOCKET_CHECK",
        "verdict": "PASS" if not problems else "FAIL",
        "cases": len(rows),
        "adjudicated_set": len(adjudicated),
        "problems": problems,
        "inputs": {
            "docket_sha256": docket_sha256,
            "cases_sha256": cases_sha256,
            "contract_sha256": contract_sha256,
        },
        "note": "Checks the docket's own claims; it never turns an advisory row into a PASS.",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docket", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--evidence-root", required=True)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    out = check(docket=json.loads(Path(a.docket).read_text(encoding="utf-8")),
                cases_path=Path(a.cases),
                contract=json.loads(Path(a.contract).read_text(encoding="utf-8")),
                evidence_root=Path(a.evidence_root),
                docket_sha256=sha(Path(a.docket)),
                cases_sha256=sha(Path(a.cases)),
                contract_sha256=sha(Path(a.contract)))
    if a.out:
        Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"], "problems": out["problems"]},
                     ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
