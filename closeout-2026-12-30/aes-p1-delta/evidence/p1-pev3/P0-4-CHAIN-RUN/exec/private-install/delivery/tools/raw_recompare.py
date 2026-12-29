#!/usr/bin/env python3
"""Recompare artifact raw evidence with a local re-run, case by case (R23).

  python raw_recompare.py --artifact-zip <product-subject.zip> \
         --local-raw <dir with case raw json> --out RAW-RECOMPARE.json

Compares ``exit``, ``expected``, ``observed`` and ``detail`` keyed by case_id.
Requires a non-empty exact set on both sides, no duplicates, and no missing
cases.  Timestamps and subject_sha are intentionally ignored.
"""
import argparse
import json
import zipfile
from pathlib import Path

FIELDS = ("exit", "expected", "observed", "detail")


def load_artifact(path):
    cases = {}
    duplicates = 0
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if not (name.startswith("raw/") and name.endswith(".json")):
                continue
            doc = json.loads(zf.read(name).decode("utf-8"))
            cid = doc["case_id"]
            if cid in cases:
                duplicates += 1
            cases[cid] = doc
    return cases, duplicates


def load_local(dirpath):
    cases = {}
    for p in Path(dirpath).glob("*.json"):
        doc = json.loads(p.read_text(encoding="utf-8"))
        cases[doc["case_id"]] = doc
    return cases, 0


def evaluate(artifact_cases, local_cases, duplicate_cases=0):
    problems = []
    if not artifact_cases:
        problems.append("ARTIFACT_EMPTY")
    if not local_cases:
        problems.append("LOCAL_EMPTY")
    if duplicate_cases:
        problems.append(f"DUPLICATE_CASE:{duplicate_cases}")
    missing_local = sorted(set(artifact_cases) - set(local_cases))
    extra_local = sorted(set(local_cases) - set(artifact_cases))
    if missing_local:
        problems.append(f"MISSING_LOCAL:{len(missing_local)}")
    if extra_local:
        problems.append(f"EXTRA_LOCAL:{len(extra_local)}")
    mismatches = []
    for cid in sorted(set(artifact_cases) & set(local_cases)):
        a, l = artifact_cases[cid], local_cases[cid]
        bad = [k for k in FIELDS if a.get(k) != l.get(k)]
        if bad:
            mismatches.append({"case": cid, "fields": bad})
    if mismatches:
        problems.append(f"MISMATCH:{len(mismatches)}")
    return {"kind": "RAW_RECOMPARE", "cases": len(artifact_cases),
            "compared": len(artifact_cases) - len(missing_local),
            "fields": list(FIELDS), "missing_local": missing_local[:20],
            "extra_local": extra_local[:20], "mismatches": mismatches[:20],
            "problems": problems,
            "verdict": "MATCH" if not problems else "DIFFERENCES"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact-zip", required=True)
    ap.add_argument("--local-raw", required=True)
    ap.add_argument("--out", default="RAW-RECOMPARE.json")
    args = ap.parse_args()
    art, dups = load_artifact(args.artifact_zip)
    loc, _ = load_local(args.local_raw)
    out = evaluate(art, loc, dups)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(out["verdict"], out["compared"], "/", out["cases"], out["problems"])
    return 0 if out["verdict"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main())
