#!/usr/bin/env python3
"""Re-verify the 65-case adjudication dossier against the protected facts (R22).

The dossier is a review aid; it must never drift from the adjudication map or
citation list.  This checker re-derives the facts instead of trusting the file:
set equality with the adjudication, status equality, no executed case listed,
covering cases must be executed, citation files must exist, and every
EXECUTED_ELSEWHERE entry must resolve to a case, a run id or a file.

  python dossier_check.py --dossier evidence/ADJUDICATION-DOSSIER.json \
         --adjudication evidence/REMAINING-ADJUDICATION.json \
         --manifest evidence/promotion-226-r2/RESULT-MANIFEST.json \
         --search evidence --search delivery [--out DOSSIER-CHECK.json]
"""
import argparse
import json
import re
from pathlib import Path


def resolve(name, search):
    for base in search:
        p = Path(base) / name
        if p.is_file():
            return p
        hits = sorted(Path(base).glob(name + "*"))
        if hits:
            return hits[0]
    return None


def evaluate(dossier, adjudication, manifest, search):
    checks, detail = {}, {}
    entries = dossier.get("entries") or []
    ids = [e.get("case_id") for e in entries]
    remaining = {c["case_id"]: c["status"] for c in adjudication.get("cases") or []}
    executed = set(((manifest.get("product_subject") or {}).get("case_details") or {}))
    denominator = adjudication.get("denominator")

    checks["entries_unique"] = len(ids) == len(set(ids))
    checks["matches_adjudication"] = set(ids) == set(remaining)
    checks["statuses_match"] = all(remaining.get(e["case_id"]) == e.get("status")
                                   for e in entries)
    checks["no_executed_case"] = not (set(ids) & executed)
    checks["denominator"] = (isinstance(denominator, int)
                             and len(ids) + len(executed) == denominator)
    checks["expected_present"] = all(bool((e.get("expected") or "").strip())
                                     for e in entries)

    covering_bad, citation_bad, unresolved, run_bad = [], [], [], []
    for e in entries:
        for c in e.get("covering_cases") or []:
            if c not in executed:
                covering_bad.append(f"{e['case_id']}->{c}")
            if c not in remaining and c not in executed:
                covering_bad.append(f"{e['case_id']}->{c}:unknown")
        for ref in e.get("referenced_files") or []:
            name = ref.get("file")
            if not name:
                citation_bad.append(e["case_id"])
                continue
            if resolve(name, search) is None:
                citation_bad.append(f"{e['case_id']}:{name}")
        for run in e.get("referenced_runs") or []:
            if not re.fullmatch(r"\d{8,}", str(run)):
                run_bad.append(f"{e['case_id']}:{run}")
        if e.get("status") == "EXECUTED_ELSEWHERE":
            resolvable = (e.get("covering_cases") or e.get("referenced_runs")
                          or any(r.get("found") for r in (e.get("referenced_files") or [])))
            if not resolvable or e.get("proposed_disposition") == "UNRESOLVED":
                unresolved.append(e["case_id"])

    checks["covering_cases_executed"] = not covering_bad
    checks["citations_resolve"] = not citation_bad
    checks["run_ids_well_formed"] = not run_bad
    checks["executed_elsewhere_resolvable"] = not unresolved
    detail.update({"covering_bad": covering_bad, "citation_bad": citation_bad,
                   "unresolved": unresolved, "run_bad": run_bad,
                   "entries": len(entries), "executed": len(executed)})
    ok = bool(checks) and all(checks.values())
    return {"schema_version": 1, "kind": "ADJUDICATION_DOSSIER_CHECK",
            "checks": checks, "detail": detail,
            "verdict": "PASS" if ok else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dossier", required=True)
    ap.add_argument("--adjudication", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--search", action="append", default=[])
    ap.add_argument("--out", default="DOSSIER-CHECK.json")
    args = ap.parse_args()
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    out = evaluate(load(args.dossier), load(args.adjudication), load(args.manifest),
                   args.search or [str(Path(args.dossier).parent)])
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(out["verdict"], sum(1 for v in out["checks"].values() if v),
          "/", len(out["checks"]))
    for k, v in out["checks"].items():
        if not v:
            print("FALSE", k, out["detail"].get(k.replace("_", "_")))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
