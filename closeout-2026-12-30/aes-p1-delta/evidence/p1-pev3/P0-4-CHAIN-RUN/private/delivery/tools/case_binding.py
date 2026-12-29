#!/usr/bin/env python3
"""Bind each remaining case to the exact candidate subject, or report why not.

This is a *binding* checker, not an adjudicator.  It never signs PASS.  For a
case it answers one question: does the evidence actually belong to the exact
subject/run being promoted, and does the frozen expectation still match the
authority?  Anything else is a named HOLD so the next legal action is obvious.

  python case_binding.py --docket CASE-DOCKET-R25.json \
         --cases acceptance/cases.tsv --subject <40hex> --run <id> \
         --manifest RESULT-MANIFEST.json --ambp-root <AMBP> \
         --evidence-root <M/evidence> --out CASE-BINDING.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from adjudication_record import _under_root

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
SUBJECT_KEYS = {"candidate_sha", "subject", "subject_sha", "candidate",
                "candidate_commit", "product_candidate"}
RUN_KEYS = {"run_id", "run", "formal_run"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def expected_map(cases_path: Path) -> dict:
    with cases_path.open(encoding="utf-8-sig", newline="") as fh:
        return {r["case_id"]: r["expected"] for r in csv.DictReader(fh, delimiter="\t")}


def walk_subjects(obj, subjects: set, runs: set) -> None:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in SUBJECT_KEYS and isinstance(value, str) and HEX40.match(value):
                subjects.add(value)
            if key in RUN_KEYS and isinstance(value, (str, int)) and str(value).isdigit():
                runs.add(str(value))
            walk_subjects(value, subjects, runs)
    elif isinstance(obj, list):
        for item in obj:
            walk_subjects(item, subjects, runs)


def resolve_ref(ref: str, evidence_root: Path, ambp_root: Path | None,
                repo_root: Path | None = None) -> Path | None:
    """Resolve a ref inside one of the declared roots, or None if it escapes."""
    def under(root, rel):
        found = _under_root(root, rel)
        return Path(found) if found is not None else None

    if ref.startswith("AMBP/"):
        if ambp_root is None:
            return None
        return under(ambp_root, ref[len("AMBP/"):])
    if ref.startswith("evidence/"):
        base = under(evidence_root, ref[len("evidence/"):])
    elif repo_root is not None and ref.startswith(("product/", "openspec/", "delivery/")):
        candidates = [under(repo_root, ref)]
        if ref.startswith("product/"):
            candidates.append(under(repo_root, ref[len("product/"):]))
        for candidate in candidates:
            if candidate is not None and candidate.is_file():
                return candidate
        base = candidates[0]
    else:
        base = under(evidence_root, ref)
    if base is not None and base.is_file():
        return base
    # Historical dockets encoded "<x>.json/<inner>" for a directory.
    if base is not None and ".json/" in str(base):
        alt = Path(str(base).replace(".json/", "/", 1))
        if alt.is_file():
            return alt
    return base


def bind(docket, cases, *, subject, run, manifest, evidence_root,
         ambp_root=None, repo_root=None, rebind=None) -> dict:
    expected = expected_map(cases)
    details = ((manifest or {}).get("product_subject") or {}).get("case_details") or {}
    manifest_subject = (manifest or {}).get("candidate_sha")
    overrides = ((rebind or {}).get("overrides") or {}) if isinstance(rebind, dict) else {}
    rows, counts = [], {}
    for entry in docket.get("entries") or []:
        cid = entry.get("case_id")
        if cid in overrides and isinstance(overrides[cid], dict):
            entry = {**entry, **overrides[cid]}
        evidence = entry.get("evidence") or []
        # A case that is not in the frozen authority cannot be bound to it.
        known = cid in expected
        frozen_ok = (known and entry.get("frozen_expected") is not None
                     and expected[cid] == entry.get("frozen_expected"))
        missing = []
        undigested = []
        digests_ok = True
        subjects, runs = set(), set()
        for ref in evidence:
            rel = ref.get("ref") if isinstance(ref, dict) else str(ref)
            path = resolve_ref(rel, evidence_root, ambp_root, repo_root) if rel else None
            if path is None or not path.is_file():
                missing.append(rel)
                continue
            # An evidence ref without a digest asserts nothing that can be
            # checked; it is not allowed to count as clean evidence.
            digest = ref.get("sha256") if isinstance(ref, dict) else None
            if not isinstance(digest, str) or not HEX64.match(digest):
                undigested.append(rel)
            elif sha256_file(path) != digest:
                digests_ok = False
            if path.suffix.lower() == ".json":
                try:
                    walk_subjects(load_json(path), subjects, runs)
                except Exception:
                    pass
        manifest_bound = (cid in details and str(details.get(cid)).upper() == "ACCEPTED"
                          and manifest_subject == subject)
        # With a run pin, the evidence has to name that run; a bare subject in
        # some other run is not the same binding.
        target_bound = subject in subjects and (not run or str(run) in runs)
        if not known:
            verdict, reason = "FOREIGN", "CASE_NOT_IN_AUTHORITY"
        elif not frozen_ok:
            verdict, reason = "DRIFT", "FROZEN_EXPECTATION_MISMATCH"
        elif missing:
            verdict, reason = "MISSING_EVIDENCE", "MISSING:" + ",".join(missing[:3])
        elif undigested:
            verdict, reason = "UNVERIFIED", "EVIDENCE_DIGEST_MISSING:" + ",".join(
                str(x) for x in undigested[:3])
        elif not digests_ok:
            verdict, reason = "MISSING_EVIDENCE", "EVIDENCE_DIGEST_MISMATCH"
        elif manifest_bound or target_bound:
            verdict, reason = "BOUND", "SUBJECT_BOUND"
        elif subjects or runs:
            verdict, reason = "STALE", "EVIDENCE_BOUND_TO_OTHER_SUBJECT"
        else:
            verdict, reason = "UNBOUND", "NO_SUBJECT_BINDING_IN_EVIDENCE"
        rows.append({
            "case_id": cid,
            "docket_status": entry.get("adjudication_status"),
            "frozen_expected_ok": frozen_ok,
            "evidence_count": len(evidence),
            "evidence_missing": missing,
            "evidence_undigested": undigested,
            "evidence_digest_ok": digests_ok,
            "evidence_subjects": sorted(subjects),
            "evidence_runs": sorted(runs),
            "manifest_bound": manifest_bound,
            "verdict": verdict,
            "reason": reason,
        })
        counts[verdict] = counts.get(verdict, 0) + 1
    return {
        "schema_version": 1,
        "kind": "CASE_SUBJECT_BINDING",
        "subject": subject,
        "run": run,
        "cases": len(rows),
        "counts": counts,
        "formal": False,
        "signed_by": None,
        "note": "Binding only; not an adjudication and never a PASS signature.",
        "rows": rows,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--docket", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--run", default="")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--rebind", default="")
    ap.add_argument("--ambp-root", default="")
    ap.add_argument("--repo-root", default="")
    ap.add_argument("--evidence-root", required=True)
    ap.add_argument("--out", default="CASE-BINDING.json")
    args = ap.parse_args(argv)
    docket = load_json(Path(args.docket))
    manifest = load_json(Path(args.manifest)) if args.manifest else {}
    rebind = load_json(Path(args.rebind)) if args.rebind else None
    out = bind(docket, Path(args.cases), subject=args.subject, run=args.run,
               manifest=manifest, evidence_root=Path(args.evidence_root),
               ambp_root=Path(args.ambp_root) if args.ambp_root else None,
               repo_root=Path(args.repo_root) if args.repo_root else None,
               rebind=rebind)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps(out["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
