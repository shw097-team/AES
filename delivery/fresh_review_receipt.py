#!/usr/bin/env python3
"""Assemble and validate a FreshReviewReceipt from real independent reviewer output.

This helper is an automation seam only: it never creates or edits the independent
reviewer's transcript, per-case review data, or host rollout.  It verifies those
artifacts, binds their hashes and the sealed behavior-set receipt, then writes the
receipt consumed by C10.  Reviewer identity must differ from the author identity.
"""
from __future__ import annotations

import os
import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import re
from datetime import timezone
from pathlib import Path

import ckrs_exact_set as exact


REQUIRED_REVIEWED_PATHS = {
    "README.md", "cases/cases.tsv", "delivery/ckrs_exact_set.py",
    "plugin-dist/ckrs/plugin.json",
    "plugin-dist/ckrs/skills/research/SKILL.md",
    "plugin-dist/ckrs/skills/knowledge-search/SKILL.md",
    "plugin-dist/ckrs/skills/technical-investigation/SKILL.md",
    "config/ckrs/dependencies.json",
    "plugin-dist/ckrs/config/ckrs/research/specialists/registry.json",
    "plugin-dist/ckrs/config/ckrs/knowledge/connectors/u1-policy.json",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path, label: str):
    if not path.is_file():
        raise ValueError(f"{label}_MISSING:{path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"{label}_INVALID_JSON:{type(exc).__name__}") from exc


def _case_maps(product_root: Path):
    expected_ids = json.loads(
        (product_root / "cases/expected-case-ids.json").read_text(encoding="utf-8"))
    behavior_ids = [cid for cid in expected_ids if cid != "CKRS-31-P"]
    import csv
    rows = list(csv.DictReader(
        (product_root / "cases/cases.tsv").open(encoding="utf-8-sig"),
        delimiter="\t"))
    expected_map = {r["case_id"]: r["expected"] for r in rows
                    if r["case_id"] != "CKRS-31-P"}
    kind_map = {r["case_id"]: r["kind"] for r in rows
                if r["case_id"] != "CKRS-31-P"}
    return behavior_ids, expected_map, kind_map


def assemble(args) -> dict:
    product = args.product_root.resolve()
    subject = exact.tree_digest(product)
    version = json.loads(
        (product / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"]
    behavior_path = args.behavior_receipt.resolve()
    behavior = _load_json(behavior_path, "BEHAVIOR_RECEIPT")
    behavior_ids, expected_map, kind_map = _case_maps(product)
    if (behavior.get("kind") != "CKRSBehaviorSetReceipt"
            or behavior.get("verdict") != "PASS"
            or behavior.get("harness_exit") != 0
            or behavior.get("subject_digest") != subject
            or behavior.get("version") != version):
        raise ValueError("BEHAVIOR_RECEIPT_INVALID_OR_STALE")
    if behavior.get("validation_errors") != []:
        raise ValueError("BEHAVIOR_RECEIPT_HAS_VALIDATION_ERRORS")
    records = behavior.get("cases")
    if not isinstance(records, list):
        raise ValueError("BEHAVIOR_CASES_MISSING")
    rec_errors = exact._validate_records(
        records, behavior_ids, subject, exact.HOST, expected_map,
        behavior_path.parent, version=version,
        ambp_subject=behavior.get("ambp_subject"), kind_map=kind_map)
    if rec_errors:
        raise ValueError("BEHAVIOR_CASES_INVALID:" + ",".join(rec_errors[:5]))
    record_sha = {str(rec.get("case_id")): exact._canonical_case_digest(rec)
                  for rec in records}

    if not args.reviewer_id or not args.author_id or args.reviewer_id == args.author_id:
        raise ValueError("REVIEWER_NOT_INDEPENDENT_FROM_AUTHOR")
    if not args.reviewer_thread_id:
        raise ValueError("REVIEWER_THREAD_MISSING")
    frozen = exact._parse_iso_ts(args.subject_frozen_at)
    behavior_created = exact._parse_iso_ts(behavior.get("created_at") or "")

    review_data_path = args.review_data.resolve()
    review_data = _load_json(review_data_path, "REVIEW_DATA")
    if not isinstance(review_data, dict):
        raise ValueError("REVIEW_DATA_NOT_OBJECT")
    if (review_data.get("product_subject") != subject
            or review_data.get("verdict") != "ACCEPT"
            or review_data.get("must_fix") != []
            or review_data.get("reviewer_id") != args.reviewer_id):
        raise ValueError("REVIEW_DATA_IDENTITY_OR_VERDICT_INVALID")
    reviewed_at = review_data.get("reviewed_at")
    if not isinstance(reviewed_at, str) or not reviewed_at.strip():
        raise ValueError("REVIEWED_AT_MISSING")
    reviewed = review_data.get("reviewed_paths")
    if not isinstance(reviewed, dict) or not REQUIRED_REVIEWED_PATHS <= set(reviewed):
        raise ValueError("REVIEWED_PATHS_COVERAGE_INCOMPLETE")
    for rel, digest in reviewed.items():
        target = (product / str(rel)).resolve()
        try:
            target.relative_to(product)
        except ValueError as exc:
            raise ValueError(f"REVIEWED_PATH_ESCAPE:{rel}") from exc
        if not target.is_file() or _sha(target) != str(digest):
            raise ValueError(f"REVIEWED_PATH_DIGEST_MISMATCH:{rel}")
    case_reviews = review_data.get("case_reviews")
    if isinstance(case_reviews, list):
        case_reviews = {str(x.get("case_id")): x for x in case_reviews
                        if isinstance(x, dict)}
    if not isinstance(case_reviews, dict) or set(case_reviews) != set(behavior_ids):
        raise ValueError("REVIEW_CASE_COVERAGE_INCOMPLETE")
    for cid in behavior_ids:
        entry = case_reviews.get(cid)
        if (not isinstance(entry, dict)
                or entry.get("record_sha256") != record_sha[cid]
                or str(entry.get("verdict") or "").upper()
                not in ("CONFIRMED", "ACCEPT", "PASS", "REVIEWED")):
            raise ValueError(f"REVIEW_CASE_BINDING_INVALID:{cid}")

    transcript_path = args.transcript.resolve()
    if not transcript_path.is_file():
        raise ValueError("TRANSCRIPT_MISSING")
    transcript = transcript_path.read_text(encoding="utf-8", errors="replace")
    if subject[:16] not in transcript or "ACCEPT" not in transcript \
            or args.reviewer_id not in transcript \
            or not re.search(r"CKRS-\d\d-[PN]", transcript) \
            or any(cid not in transcript for cid in behavior_ids):
        raise ValueError("TRANSCRIPT_BINDING_INCOMPLETE")

    rollout = exact._parse_host_rollout(args.host_rollout.resolve(), "fresh-reviewer")
    if rollout.get("completed") is not True:
        raise ValueError("REVIEWER_HOST_TRACE_DID_NOT_COMPLETE")
    if rollout["session_id"] != args.reviewer_thread_id:
        raise ValueError("REVIEWER_HOST_TRACE_SESSION_MISMATCH")
    if rollout["first_ts"] < frozen or rollout["first_ts"] < behavior_created:
        raise ValueError("REVIEWER_HOST_TRACE_BEFORE_FREEZE_OR_BEHAVIOR_SET")
    if "ACCEPT" not in "\n".join(rollout["assistant_texts"]).upper():
        raise ValueError("REVIEWER_HOST_TRACE_LACKS_ACCEPT_VERDICT")

    receipt = {
        "schema_version": 1,
        "kind": "FreshReviewReceipt",
        "reviewer_context": "fresh_subagent",
        "did_not_author": True,
        "reviewer_id": args.reviewer_id,
        "author_id": args.author_id,
        "reviewer_thread_id": args.reviewer_thread_id,
        "product_subject": subject,
        "subject_frozen_at": args.subject_frozen_at,
        "verdict": "ACCEPT",
        "must_fix": [],
        "reviewed_paths": reviewed,
        "exact_set_reviewed": {
            "subject_digest": subject,
            "verdict": "PASS",
            "receipt_path": str(behavior_path),
            "receipt_sha256": _sha(behavior_path),
            "case_ids": behavior_ids,
            "case_record_sha256": record_sha,
            "reviewed_at": reviewed_at,
        },
        "review_data_path": str(review_data_path),
        "review_data_sha256": _sha(review_data_path),
        "transcript_path": str(transcript_path),
        "transcript_sha256": _sha(transcript_path),
        "reviewer_trace": {
            "path": str(args.host_rollout.resolve()),
            "sha256": _sha(args.host_rollout.resolve()),
        },
        "generated_by": "ckrs_fresh_review_receipt_assembler",
        "note": "Wrapper binds actual independent reviewer artifacts and host rollout; it does not author reviewer evidence or self-sign.",
    }
    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    candidate = out.with_name(out.name + ".candidate")
    candidate.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    errs, _ = exact._validate_review_receipt(str(candidate), subject, product)
    if errs:
        candidate.unlink(missing_ok=True)
        raise ValueError("RECEIPT_VALIDATION_FAILED:" + ",".join(errs[:8]))
    os.replace(candidate, out)
    return {"ok": True, "out": str(out), "sha256": _sha(out),
            "subject": subject, "case_count": len(behavior_ids)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--product-root", type=Path,
                    default=Path(__file__).resolve().parents[1])
    ap.add_argument("--behavior-receipt", type=Path, required=True)
    ap.add_argument("--review-data", type=Path, required=True)
    ap.add_argument("--transcript", type=Path, required=True)
    ap.add_argument("--host-rollout", type=Path, required=True)
    ap.add_argument("--reviewer-id", required=True)
    ap.add_argument("--author-id", required=True)
    ap.add_argument("--reviewer-thread-id", required=True)
    ap.add_argument("--subject-frozen-at", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    try:
        result = assemble(args)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}:{exc}"},
                         ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
