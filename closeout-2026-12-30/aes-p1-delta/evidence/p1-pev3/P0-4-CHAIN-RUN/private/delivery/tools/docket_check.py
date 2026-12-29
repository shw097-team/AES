"""Verify the 65-case adjudication docket against the frozen authority.

The docket is the instrument an independent adjudicator signs.  This checker
proves the instrument itself is not corrupted: every remaining case is unique,
inside the 291 denominator, disjoint from the 226 protected cases, carries the
verbatim frozen expectation and authority anchor, references existing evidence
with matching digests, and matches the sign-off table row-for-row.

It does not set any verdict; a clean run only means the instrument is usable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROW = re.compile(r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_cases(path: Path) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    header = None
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        cells = line.split("\t")
        if header is None:
            header = cells
            continue
        row = dict(zip(header, cells))
        rows[row["case_id"]] = row
    return rows


def executed_ids(manifest: dict) -> set[str]:
    subject = manifest.get("product_subject") or {}
    details = subject.get("case_details") or {}
    return set(details)


def signoff_ids(path: Path) -> list[str]:
    found = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        match = ROW.match(line)
        if match:
            found.append(match.group(1))
    return found


def evaluate(docket, cases, manifest, signoff, active_target, evidence_root,
             ambp_root=None,
             expected_denominator=291, expected_remaining=65) -> dict:
    evidence_root = Path(evidence_root)
    ambp_root = Path(ambp_root) if ambp_root else None
    cases = dict(cases)
    entries = list(docket.get("entries") or [])
    ids = [entry.get("case_id") for entry in entries]
    executed = executed_ids(manifest)
    active_spec = (active_target or {}).get("spec_sha256")
    authority = docket.get("authority") or {}
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        return bool(ok)

    add("denominator", len(cases) == expected_denominator,
        f"cases={len(cases)} expected={expected_denominator}")
    add("remaining_count", len(entries) == expected_remaining,
        f"entries={len(entries)} expected={expected_remaining}")
    add("unique_ids", len(ids) == len(set(ids)),
        f"unique={len(set(ids))} total={len(ids)}")
    add("all_ids_in_authority", set(ids) <= set(cases),
        f"unknown={sorted(set(ids) - set(cases))[:5]}")
    add("disjoint_from_executed", not (set(ids) & executed),
        f"overlap={sorted(set(ids) & executed)[:5]}")
    partition = executed | set(ids)
    add("exact_partition", partition == set(cases),
        f"missing={sorted(set(cases) - partition)[:5]} extra={sorted(partition - set(cases))[:5]}")

    expected_mismatch = []
    anchor_mismatch = []
    for entry in entries:
        cid = entry.get("case_id")
        row = cases.get(cid)
        if row is None:
            continue
        if entry.get("frozen_expected") != row.get("expected"):
            expected_mismatch.append(cid)
        if entry.get("authority_anchor") != row.get("source"):
            anchor_mismatch.append(cid)
    add("frozen_expected_verbatim", not expected_mismatch, f"mismatch={expected_mismatch[:5]}")
    add("authority_anchor_matches_source", not anchor_mismatch, f"mismatch={anchor_mismatch[:5]}")

    missing, bad_digest = [], []

    def resolve(ref: str) -> Path:
        if ref.startswith("AMBP/") and ambp_root is not None:
            return ambp_root / ref[len("AMBP/"):]
        return evidence_root / ref

    for entry in entries:
        for item in entry.get("evidence") or []:
            path = resolve(item.get("ref", ""))
            if not path.is_file():
                missing.append(item.get("ref"))
                continue
            if path.stat().st_size != item.get("bytes") or sha256_file(path) != item.get("sha256"):
                bad_digest.append(item.get("ref"))
    add("evidence_exists", not missing, f"missing={missing[:5]}")
    add("evidence_digest", not bad_digest, f"mismatch={bad_digest[:5]}")

    declared = Counter(entry.get("adjudication_status") for entry in entries)
    counts = docket.get("counts") or {}
    add("counts_histogram", dict(declared) == dict(counts),
        f"declared={dict(declared)} counts={counts}")

    sign_ids = signoff_ids(signoff) if signoff else []
    add("signoff_rows", len(sign_ids) == expected_remaining,
        f"rows={len(sign_ids)} expected={expected_remaining}")
    add("signoff_ids_match", set(sign_ids) == set(ids),
        f"missing={sorted(set(ids) - set(sign_ids))[:5]} extra={sorted(set(sign_ids) - set(ids))[:5]}")

    add("spec_digest_matches_active", authority.get("spec_sha256") == active_spec,
        f"docket={authority.get('spec_sha256')} active={active_spec}")
    add("revision_matches_active", authority.get("revision") == (active_target or {}).get("revision"),
        f"docket={authority.get('revision')} active={(active_target or {}).get('revision')}")

    return {
        "schema_version": 1,
        "kind": "DOCKET_CHECK",
        "checks": checks,
        "passed": sum(1 for check in checks if check["ok"]),
        "total": len(checks),
        "verdict": "PASS" if all(check["ok"] for check in checks) else "FAIL",
        "note": "instrument only: PASS means the docket is internally consistent, not that any case is adjudicated",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="check the 65-case docket")
    parser.add_argument("--docket", required=True)
    parser.add_argument("--cases", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--signoff", required=True)
    parser.add_argument("--active-target", required=True)
    parser.add_argument("--evidence-root", required=True)
    parser.add_argument("--ambp-root")
    parser.add_argument("--expected-denominator", type=int, default=291)
    parser.add_argument("--expected-remaining", type=int, default=65)
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    result = evaluate(
        load_json(args.docket), load_cases(args.cases), load_json(args.manifest),
        Path(args.signoff), load_json(args.active_target), args.evidence_root,
        ambp_root=args.ambp_root,
        expected_denominator=args.expected_denominator,
        expected_remaining=args.expected_remaining,
    )
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(f"{result['verdict']} {result['passed']}/{result['total']}")
    for check in result["checks"]:
        if not check["ok"]:
            print(f"FAIL {check['name']}: {check['detail']}", file=sys.stderr)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
