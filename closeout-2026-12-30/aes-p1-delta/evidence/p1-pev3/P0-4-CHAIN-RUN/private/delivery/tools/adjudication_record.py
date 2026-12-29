#!/usr/bin/env python3
"""Build and verify one per-case adjudication record.

This is the seam between raw evidence and the merge: a signer reads the
observation, states a verdict, and the record binds case id, subject, tree,
frozen expectation, observation digest, signer and time.  The tool never
invents a signer and never decides which verdict is right; it refuses a record
whose parts do not hold together.

  python adjudication_record.py make --cases acceptance/cases.tsv \
      --case SRC04:T22 --subject <40hex> --tree <40hex> \
      --observation RAW.json --procedure "..." --verdict PASS \
      --signer <identity> --out REC.json

  python adjudication_record.py verify --record REC.json \
      --cases acceptance/cases.tsv --policy RELEASE-POLICY.json \
      [--observation-root .] --out VERIFY.json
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

HEX40 = re.compile(r"^[0-9a-f]{40}$")
VERDICTS = {"PASS", "FAIL"}
KIND = "CASE_ADJUDICATION_RECORD"


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def observation_ref_for(observation: Path, root=None) -> str:
    """A relative, forward-slash name for one observation file.

    With an explicit ``root`` the ref is the file's path relative to it, so a
    later verify can find the same bytes.  Without one the bare file name is
    the only relative name that exists, and that is what legacy callers get.
    """
    path = Path(observation)
    if root is None or not str(root).strip():
        return path.name
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        raise ValueError(f"OBSERVATION_OUTSIDE_ROOT:{path}") from None


def _under_root(root, ref):
    """Resolve ``ref`` beneath ``root``, or return None if it would escape.

    Containment is decided on real paths, so ``..`` segments, absolute refs
    and symlinks that point outside all collapse to the same refusal.  The
    caller only ever opens the returned path, and only when it is inside.
    """
    root_real = os.path.realpath(os.fspath(root))
    if not isinstance(ref, str) or not ref.strip():
        return None
    if os.path.isabs(ref) or ref[:1] in ("/", "\\") or re.match(r"^[A-Za-z]:", ref):
        return None
    candidate = os.path.realpath(os.path.join(root_real, ref))
    root_cmp = os.path.normcase(os.path.normpath(root_real))
    cand_cmp = os.path.normcase(os.path.normpath(candidate))
    try:
        common = os.path.commonpath([root_cmp, cand_cmp])
    except ValueError:
        return None
    return candidate if common == root_cmp else None


def read_expected(path: Path) -> dict:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        return {r["case_id"].strip(): r.get("expected", "") for r in
                csv.DictReader(fh, delimiter="\t")}


def _record_digest(doc: dict) -> str:
    return sha_text(canonical({k: v for k, v in doc.items() if k != "record_sha256"}))


def build_record(*, expected: dict, case_id, subject, tree, observation: Path,
                 procedure, verdict, signer, signed_at=None,
                 oracle_ref="", note="", observation_root=None) -> dict:
    if case_id not in expected:
        raise ValueError(f"CASE_NOT_IN_AUTHORITY:{case_id}")
    if verdict not in VERDICTS:
        raise ValueError(f"VERDICT_NOT_DECIDED:{verdict}")
    if not isinstance(signer, str) or not signer.strip():
        raise ValueError("SIGNER_REQUIRED")
    if not isinstance(subject, str) or not HEX40.match(subject):
        raise ValueError("SUBJECT_MALFORMED")
    if not isinstance(tree, str) or not HEX40.match(tree):
        raise ValueError("TREE_MALFORMED")
    if not isinstance(procedure, str) or not procedure.strip():
        raise ValueError("PROCEDURE_REQUIRED")
    observation = Path(observation)
    if not observation.is_file():
        raise ValueError(f"OBSERVATION_MISSING:{observation}")
    ref = observation_ref_for(observation, observation_root)
    doc = {
        "schema_version": 1,
        "kind": KIND,
        "case_id": case_id,
        "subject": subject,
        "tree": tree,
        "expected_sha256": sha_text(expected[case_id]),
        "verdict": verdict,
        "signer": signer.strip(),
        "signed_at": signed_at or datetime.now(timezone.utc).isoformat(),
        "procedure": procedure,
        "observation_ref": ref,
        "observation_sha256": sha_file(observation),
        "observation_bytes": observation.stat().st_size,
        "oracle_ref": oracle_ref,
        "note": note,
    }
    doc["record_sha256"] = _record_digest(doc)
    return doc


def verify_record(*, record, expected, policy, now=None, observation_root=None) -> dict:
    problems = []
    now = now or datetime.now(timezone.utc)
    if not isinstance(record, dict) or record.get("kind") != KIND:
        return {"ok": False, "problems": ["RECORD_MALFORMED"]}
    cid = record.get("case_id")
    if cid not in expected:
        problems.append("CASE_NOT_IN_AUTHORITY")
    elif record.get("expected_sha256") != sha_text(expected[cid]):
        problems.append("FROZEN_EXPECTATION_DRIFT")
    if not isinstance(record.get("subject"), str) or not HEX40.match(record["subject"]):
        problems.append("SUBJECT_MALFORMED")
    if not isinstance(record.get("tree"), str) or not HEX40.match(record["tree"]):
        problems.append("TREE_MALFORMED")
    if record.get("verdict") not in VERDICTS:
        problems.append("VERDICT_NOT_DECIDED")
    maker = (policy or {}).get("maker")
    principals = {p for p in ((policy or {}).get("trusted_principals") or [])
                  if isinstance(p, str) and p.strip()}
    signer = record.get("signer")
    if not isinstance(signer, str) or not signer.strip():
        problems.append("SIGNER_MISSING")
    elif signer == maker:
        problems.append("SIGNER_IS_MAKER")
    elif signer not in principals:
        problems.append("SIGNER_NOT_ADMITTED")
    age = (policy or {}).get("max_age_hours", 72)
    try:
        signed = datetime.fromisoformat(str(record.get("signed_at")))
    except Exception:
        signed = None
    if signed is None or signed.tzinfo is None:
        problems.append("RECORD_UNDATED")
    elif signed - now > timedelta(minutes=5):
        problems.append("FUTURE_TIMESTAMP")
    elif now - signed > timedelta(hours=float(age)):
        problems.append("RECORD_STALE")
    if not record.get("procedure"):
        problems.append("PROCEDURE_MISSING")
    if not record.get("observation_sha256"):
        problems.append("OBSERVATION_MISSING")
    if observation_root is not None and str(observation_root).strip():
        ref = record.get("observation_ref")
        if not isinstance(ref, str) or not ref.strip():
            problems.append("OBSERVATION_REF_MISSING")
        else:
            path = _under_root(observation_root, ref)
            if path is None:
                problems.append("OBSERVATION_PATH_ESCAPE")
            elif not os.path.isfile(path):
                problems.append("OBSERVATION_NOT_FOUND")
            elif record.get("observation_bytes") != os.path.getsize(path):
                problems.append("OBSERVATION_SIZE_MISMATCH")
            elif sha_file(Path(path)) != record.get("observation_sha256"):
                problems.append("OBSERVATION_DIGEST_MISMATCH")
    if record.get("record_sha256") != _record_digest(record):
        problems.append("RECORD_DIGEST_MISMATCH")
    return {"ok": not problems, "problems": sorted(set(problems)), "case_id": cid,
            "verdict": record.get("verdict"), "signer": signer}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--cases", required=True)
    m.add_argument("--case", required=True)
    m.add_argument("--subject", required=True)
    m.add_argument("--tree", required=True)
    m.add_argument("--observation", required=True)
    m.add_argument("--observation-root", default="")
    m.add_argument("--procedure", required=True)
    m.add_argument("--verdict", required=True)
    m.add_argument("--signer", required=True)
    m.add_argument("--signed-at", default="")
    m.add_argument("--oracle-ref", default="")
    m.add_argument("--note", default="")
    m.add_argument("--out", required=True)
    v = sub.add_parser("verify")
    v.add_argument("--record", required=True)
    v.add_argument("--cases", required=True)
    v.add_argument("--policy", required=True)
    v.add_argument("--observation-root", default="")
    v.add_argument("--out", default="")
    a = ap.parse_args(argv)

    if a.cmd == "make":
        try:
            rec = build_record(
                expected=read_expected(Path(a.cases)), case_id=a.case,
                subject=a.subject, tree=a.tree, observation=Path(a.observation),
                procedure=a.procedure, verdict=a.verdict, signer=a.signer,
                signed_at=a.signed_at or None, oracle_ref=a.oracle_ref, note=a.note,
                observation_root=a.observation_root or None)
        except ValueError as exc:
            print("REFUSED", str(exc))
            return 2
        Path(a.out).write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
        print(json.dumps({"case_id": rec["case_id"], "verdict": rec["verdict"],
                          "record_sha256": rec["record_sha256"][:16]}, ensure_ascii=False))
        return 0
    rec = json.loads(Path(a.record).read_text(encoding="utf-8"))
    pol = json.loads(Path(a.policy).read_text(encoding="utf-8"))
    out = verify_record(record=rec, expected=read_expected(Path(a.cases)),
                        policy=pol, observation_root=a.observation_root or None)
    if a.out:
        Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
    print(json.dumps({"ok": out["ok"], "problems": out["problems"]}, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
