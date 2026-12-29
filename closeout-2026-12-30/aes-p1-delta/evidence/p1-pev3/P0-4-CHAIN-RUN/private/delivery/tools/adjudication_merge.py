#!/usr/bin/env python3
"""Merge harness results and per-case adjudications into one 291-case manifest.

The trusted harness decides 226 cases for an exact subject.  The remaining 65
cases are host triggers, private-install/use/restore observations and
governance gates, so they are decided by a subject-bound independent
adjudication record, not by a static harness.  A full PREQUAL manifest is the
union of both inputs -- and nothing else.

Every refusal below is a *missing case*, never a silently smaller denominator:

* a case outside ``acceptance/cases.tsv`` is FOREIGN
* a case decided twice is DUPLICATE
* a missing adjudication, or an adjudication whose subject/tree/expected
  differ from the authority, is MISSING/DRIFT
* a PASS signed by the maker, an unadmitted principal or an unsigned record is
  refused
* an adjudication whose own ``record_sha256`` does not recompute is refused
  (``RECORD_DIGEST_MISMATCH``); this catches an edited record, not a forged
  signature -- only the protected signer can settle identity
* observation bytes are mandatory: a merge without ``--observation-root`` is
  refused (``OBSERVATION_ROOT_REQUIRED``), one blob may not underwrite several
  cases (``OBSERVATION_REUSED_ACROSS_CASES``), and a future or stale
  ``signed_at`` is refused, so freshness is a bound in both directions
* a harness manifest with no subject, or a per-case value outside the harness
  vocabulary ``ACCEPTED``/``REJECTED``, is refused rather than guessed
* when ``--phase-contract`` is supplied, the approved 226/65 partition is
  enforced: a case decided in the wrong partition is ``PARTITION_MISMATCH``

  python adjudication_merge.py merge \
      --cases acceptance/cases.tsv \
      --harness-manifest HARNESS-MANIFEST.json \
      --adjudications ADJ/*.json --policy RELEASE-POLICY.json \
      --subject <40hex> --tree <40hex> --out RESULT-MANIFEST.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from adjudication_record import (KIND as RECORD_KIND, _record_digest,
                                 _under_root, sha_file)

HEX40 = re.compile(r"^[0-9a-f]{40}$")
VERDICTS = {"PASS", "FAIL"}
# The trusted harness reports per-case observations, not adjudication verdicts.
HARNESS_VERDICTS = {"ACCEPTED", "REJECTED"}
PHASE_KIND = "QUALIFICATION_PHASE_CONTRACT"


def _parse_time(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else None


def read_expected(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {r["case_id"].strip(): r.get("expected", "") for r in
                csv.DictReader(fh, delimiter="\t")}


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def expected_digest(text) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def set_digest(case_ids) -> str:
    text = json.dumps(sorted(case_ids), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _check_phase_contract(contract, case_set, problems):
    """Return (harness_ids, adjudicated_ids) or (None, None) when unusable."""
    if isinstance(contract, dict) and contract.get("_unreadable"):
        problems.append({"code": "PHASE_CONTRACT_UNREADABLE",
                         "detail": contract.get("_path", "")})
        return None, None
    if not isinstance(contract, dict) or contract.get("kind") != PHASE_KIND:
        problems.append({"code": "PHASE_CONTRACT_MALFORMED", "detail": []})
        return None, None
    if contract.get("approved") is not True or contract.get("verdict") != "APPROVED":
        problems.append({"code": "PHASE_CONTRACT_NOT_APPROVED",
                         "detail": contract.get("verdict")})
        return None, None
    if contract.get("problems"):
        problems.append({"code": "PHASE_CONTRACT_NOT_APPROVED",
                         "detail": contract.get("problems")})
        return None, None
    if contract.get("cr_problems"):
        problems.append({"code": "CR_PROBLEMS_PRESENT",
                         "detail": contract.get("cr_problems")})
        return None, None
    harness_ids = set((contract.get("harness") or {}).get("case_ids") or [])
    adj_ids = set((contract.get("adjudicated") or {}).get("case_ids") or [])
    ok = True
    for name, ids in (("harness", harness_ids), ("adjudicated", adj_ids)):
        block = contract.get(name) or {}
        if block.get("count") != len(ids) or block.get("case_set_sha256") != set_digest(ids):
            problems.append({"code": "PHASE_CONTRACT_DIGEST_MISMATCH",
                             "detail": name})
            ok = False
    if harness_ids & adj_ids:
        problems.append({"code": "PHASE_CONTRACT_DIGEST_MISMATCH",
                         "detail": "overlap"})
        ok = False
    if harness_ids | adj_ids != case_set or contract.get("case_count") != len(case_set):
        problems.append({"code": "PHASE_CONTRACT_DIGEST_MISMATCH",
                         "detail": "union"})
        ok = False
    return (harness_ids, adj_ids) if ok else (None, None)


def merge(*, expected, harness_manifest, adjudications, policy, subject, tree,
          now=None, max_age_hours=None, phase_contract=None,
          observation_root=None) -> dict:
    now = now or datetime.now(timezone.utc)
    problems = []
    maker = (policy or {}).get("maker")
    principals = {p for p in ((policy or {}).get("trusted_principals") or [])
                  if isinstance(p, str) and p.strip()}
    age = max_age_hours if max_age_hours is not None else (policy or {}).get("max_age_hours", 72)
    if not isinstance(age, (int, float)) or not 0 < age <= 168:
        problems.append({"code": "MAX_AGE_INVALID", "detail": repr(age)})
        age = 0
    if not principals:
        problems.append({"code": "NO_TRUSTED_PRINCIPAL", "detail": []})
    if not isinstance(maker, str) or not maker.strip():
        # Independence is "signer != maker"; an absent maker would let the
        # maker's own name pass as an independent principal.
        problems.append({"code": "POLICY_MAKER_MISSING", "detail": []})
    if not isinstance(subject, str) or not HEX40.match(subject):
        problems.append({"code": "SUBJECT_MALFORMED", "detail": repr(subject)})
    if not isinstance(tree, str) or not HEX40.match(tree):
        problems.append({"code": "TREE_MALFORMED", "detail": repr(tree)})
    # A PASS manifest is a claim about observed bytes.  Without a root there
    # is nothing to open, so the old "no root, no opinion" behaviour let a
    # record carry any observation_sha256 it liked and still read as PASS.
    if not observation_root or not str(observation_root).strip():
        problems.append({"code": "OBSERVATION_ROOT_REQUIRED", "detail": []})

    case_set = set(expected)
    if not case_set:
        # An empty denominator can never be a complete merge; otherwise
        # len(details) == len(case_set) == 0 would read as PASS.
        problems.append({"code": "CASE_SET_EMPTY", "detail": []})
    partition = None
    if phase_contract is not None:
        harness_ids, adj_ids = _check_phase_contract(phase_contract, case_set, problems)
        if harness_ids is not None:
            partition = (harness_ids, adj_ids)
    details: dict = {}
    harness_count = 0
    harness_subject = (harness_manifest or {}).get("candidate_sha")
    if not isinstance(harness_manifest, dict):
        problems.append({"code": "HARNESS_MANIFEST_MISSING", "detail": []})
        harness_manifest = {}
    elif harness_manifest.get("verdict") != "PASS":
        problems.append({"code": "HARNESS_NOT_PASS",
                         "detail": harness_manifest.get("verdict")})
    if not isinstance(harness_subject, str) or not HEX40.match(harness_subject):
        problems.append({"code": "HARNESS_SUBJECT_MISSING", "detail": []})
    elif harness_subject != subject:
        problems.append({"code": "HARNESS_SUBJECT_MISMATCH",
                         "detail": harness_subject})

    harness_details = (harness_manifest.get("case_details")
                       or (harness_manifest.get("product_subject") or {}).get("case_details")
                       or {})
    for raw_cid, verdict in harness_details.items():
        cid = str(raw_cid)
        if not cid or cid != cid.strip():
            problems.append({"code": "HARNESS_CASE_ID_NOT_NORMALIZED",
                             "detail": repr(raw_cid)})
            continue
        if cid not in case_set:
            problems.append({"code": "FOREIGN_CASE", "detail": cid})
            continue
        if verdict not in HARNESS_VERDICTS:
            problems.append({"code": "HARNESS_VERDICT_UNKNOWN",
                             "detail": f"{cid}:{verdict!r}"})
            continue
        if partition is not None and cid not in partition[0]:
            problems.append({"code": "PARTITION_MISMATCH",
                             "detail": f"harness:{cid}"})
            continue
        if cid in details:
            problems.append({"code": "DUPLICATE_CASE", "detail": cid})
            continue
        details[cid] = verdict
        harness_count += 1

    adjudicated = 0
    for record in adjudications:
        if not isinstance(record, dict):
            problems.append({"code": "RECORD_MALFORMED", "detail": []})
            continue
        if record.get("kind") != RECORD_KIND:
            problems.append({"code": "RECORD_MALFORMED",
                             "detail": record.get("case_id")})
            continue
        cid = record.get("case_id")
        if not isinstance(cid, str) or cid not in case_set:
            problems.append({"code": "FOREIGN_CASE", "detail": cid})
            continue
        if record.get("record_sha256") != _record_digest(record):
            problems.append({"code": "RECORD_DIGEST_MISMATCH", "detail": cid})
            continue
        if not record.get("observation_sha256") or not record.get("procedure"):
            problems.append({"code": "OBSERVATION_MISSING", "detail": cid})
            continue
        if observation_root is not None and str(observation_root).strip():
            ref = record.get("observation_ref")
            if not isinstance(ref, str) or not ref.strip():
                problems.append({"code": "OBSERVATION_REF_MISSING", "detail": cid})
                continue
            path = _under_root(observation_root, ref)
            if path is None:
                problems.append({"code": "OBSERVATION_PATH_ESCAPE", "detail": cid})
                continue
            if not os.path.isfile(path):
                problems.append({"code": "OBSERVATION_NOT_FOUND", "detail": cid})
                continue
            if record.get("observation_bytes") != os.path.getsize(path):
                problems.append({"code": "OBSERVATION_SIZE_MISMATCH", "detail": cid})
                continue
            if sha_file(Path(path)) != record.get("observation_sha256"):
                problems.append({"code": "OBSERVATION_DIGEST_MISMATCH", "detail": cid})
                continue
        if partition is not None and cid not in partition[1]:
            problems.append({"code": "PARTITION_MISMATCH",
                             "detail": f"adjudicated:{cid}"})
            continue
        if cid in details:
            problems.append({"code": "DUPLICATE_CASE", "detail": cid})
            continue
        if record.get("subject") != subject:
            problems.append({"code": "CASE_SUBJECT_MISMATCH", "detail": cid})
            continue
        if record.get("tree") != tree:
            problems.append({"code": "CASE_TREE_MISMATCH", "detail": cid})
            continue
        if record.get("expected_sha256") != expected_digest(expected[cid]):
            problems.append({"code": "FROZEN_EXPECTATION_DRIFT", "detail": cid})
            continue
        verdict = record.get("verdict")
        if verdict not in VERDICTS:
            problems.append({"code": "VERDICT_NOT_DECIDED", "detail": f"{cid}:{verdict!r}"})
            continue
        signer = record.get("signer")
        if not isinstance(signer, str) or not signer.strip() or signer == maker:
            problems.append({"code": "SIGNER_NOT_INDEPENDENT", "detail": cid})
            continue
        if signer not in principals:
            problems.append({"code": "SIGNER_NOT_ADMITTED", "detail": cid})
            continue
        signed_at = _parse_time(record.get("signed_at"))
        if signed_at is None:
            problems.append({"code": "RECORD_UNDATED", "detail": cid})
            continue
        if signed_at - now > timedelta(minutes=5):
            problems.append({"code": "FUTURE_TIMESTAMP", "detail": cid})
            continue
        if now - signed_at > timedelta(hours=float(age)):
            problems.append({"code": "RECORD_STALE", "detail": cid})
            continue
        details[cid] = verdict
        adjudicated += 1

    # One blob may not underwrite several independent cases.
    sha_to_cases: dict = {}
    for record in adjudications or []:
        if not isinstance(record, dict):
            continue
        cid = record.get("case_id")
        digest = record.get("observation_sha256")
        if isinstance(cid, str) and isinstance(digest, str) and digest:
            sha_to_cases.setdefault(digest, set()).add(cid)
    for digest, cids in sha_to_cases.items():
        if len(cids) > 1:
            problems.append({"code": "OBSERVATION_REUSED_ACROSS_CASES",
                             "detail": sorted(cids)[0]})

    missing = sorted(case_set - set(details))
    for cid in missing:
        problems.append({"code": "CASE_MISSING", "detail": cid})

    by_verdict = {}
    for verdict in details.values():
        by_verdict[verdict] = by_verdict.get(verdict, 0) + 1
    ok = not problems and len(details) == len(case_set)
    refused = by_verdict.get("FAIL", 0) or by_verdict.get("REJECTED", 0)
    manifest = {
        "schema_version": 1,
        "kind": "RESULT-MANIFEST",
        "verdict": "PASS" if ok and not refused else "FAIL",
        "formal": False,
        "note": ("Merged from the trusted harness plus subject-bound "
                 "adjudications. formal=false: publishing needs the protected "
                 "producer and the dedicated App."),
        "candidate_sha": subject,
        "tree": tree,
        "cases": len(details),
        "counts": by_verdict,
        "inputs": {"harness_cases": harness_count, "adjudicated_cases": adjudicated},
        "case_details": dict(sorted(details.items())),
        "problems": problems,
    }
    if phase_contract is not None:
        manifest["phase_contract"] = {
            "kind": PHASE_KIND,
            "approved": bool(partition is not None),
            "harness_case_set_sha256": (phase_contract.get("harness") or {}).get("case_set_sha256"),
            "adjudicated_case_set_sha256": (phase_contract.get("adjudicated") or {}).get("case_set_sha256"),
        }
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("merge")
    m.add_argument("--cases", required=True)
    m.add_argument("--harness-manifest", required=True)
    m.add_argument("--adjudications", nargs="*", default=[])
    m.add_argument("--policy", required=True)
    m.add_argument("--phase-contract", default="")
    m.add_argument("--observation-root", default="")
    m.add_argument("--subject", required=True)
    m.add_argument("--tree", required=True)
    m.add_argument("--out", default="RESULT-MANIFEST.json")
    a = ap.parse_args(argv)

    records = []
    for path in a.adjudications:
        doc = load_json(Path(path))
        records.extend(doc if isinstance(doc, list) else [doc])
    phase_contract = None
    if a.phase_contract:
        try:
            phase_contract = load_json(Path(a.phase_contract))
        except (OSError, ValueError):
            phase_contract = {"_unreadable": True, "_path": a.phase_contract}
    out = merge(expected=read_expected(Path(a.cases)),
                harness_manifest=load_json(Path(a.harness_manifest)),
                adjudications=records, policy=load_json(Path(a.policy)),
                subject=a.subject, tree=a.tree, phase_contract=phase_contract,
                observation_root=a.observation_root or None)
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": out["verdict"], "cases": out["cases"],
                      "inputs": out["inputs"], "problems": len(out["problems"])},
                     ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
