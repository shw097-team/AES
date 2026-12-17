from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PRODUCT = Path(__file__).resolve().parents[2]
DELIVERY = PRODUCT / "delivery"
if str(DELIVERY) not in sys.path:
    sys.path.insert(0, str(DELIVERY))
import fresh_review_receipt as frr  # noqa: E402


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fixture(tmp_path: Path, monkeypatch):
    prod = tmp_path / "product"
    (prod / "plugin-dist/ckrs").mkdir(parents=True)
    (prod / "plugin-dist/ckrs/plugin.json").write_text(
        json.dumps({"version": "0.3.0"}), encoding="utf-8")
    (prod / "cases").mkdir()
    (prod / "cases/expected-case-ids.json").write_text(
        json.dumps(["CKRS-01-P", "CKRS-31-P"]), encoding="utf-8")
    (prod / "cases/cases.tsv").write_text(
        "case_id\texpected\tkind\nCKRS-01-P\ttrue\tPOS\nCKRS-31-P\ttrue\tPOS\n",
        encoding="utf-8")
    reviewed = {}
    for rel in sorted(frr.REQUIRED_REVIEWED_PATHS):
        p = prod / rel
        if p.is_file():
            reviewed[rel] = _sha(p.read_bytes())
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        data = f"fixture:{rel}\n".encode()
        p.write_bytes(data)
        reviewed[rel] = _sha(data)
    monkeypatch.setattr(frr.exact, "tree_digest", lambda root: "S" * 64)
    monkeypatch.setattr(frr.exact, "_validate_records", lambda *a, **k: [])
    behavior_case = {"case_id": "CKRS-01-P", "verdict": "PASS"}
    behavior = {
        "kind": "CKRSBehaviorSetReceipt", "verdict": "PASS", "harness_exit": 0,
        "subject_digest": "S" * 64, "version": "0.3.0", "validation_errors": [],
        "created_at": "2026-12-17T20:00:00Z", "cases": [behavior_case],
    }
    work = tmp_path / "review"
    work.mkdir()
    behavior_path = work / "behavior-set-receipt.json"
    behavior_path.write_text(json.dumps(behavior), encoding="utf-8")
    record_sha = frr.exact._canonical_case_digest(behavior_case)
    review_data = {
        "product_subject": "S" * 64, "verdict": "ACCEPT", "must_fix": [],
        "reviewer_id": "reviewer-1",
        "reviewed_at": "2026-12-17T20:01:00Z",
        "reviewed_paths": reviewed,
        "case_reviews": {
            "CKRS-01-P": {"record_sha256": record_sha, "verdict": "CONFIRMED"},
        },
    }
    review_path = work / "review-data.json"
    review_path.write_text(json.dumps(review_data), encoding="utf-8")
    transcript_path = work / "review.md"
    transcript_path.write_text(
        "subject=" + "S" * 64 + "\nreviewer=reviewer-1\nCKRS-01-P\nverdict=ACCEPT\n",
        encoding="utf-8")
    rollout_path = work / "rollout.jsonl"
    rollout_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(
        frr.exact, "_parse_host_rollout",
        lambda *a, **k: {
            "completed": True, "session_id": "thread-1",
            "first_ts": frr.exact._parse_iso_ts("2026-12-17T20:01:30Z"),
            "assistant_texts": ["ACCEPT"],
        })
    monkeypatch.setattr(
        frr.exact, "_validate_review_receipt", lambda *a, **k: ([], {}))
    args = SimpleNamespace(
        product_root=prod, behavior_receipt=behavior_path,
        review_data=review_path, transcript=transcript_path,
        host_rollout=rollout_path, reviewer_id="reviewer-1",
        author_id="author-1", reviewer_thread_id="thread-1",
        subject_frozen_at="2026-12-17T20:00:30Z",
        out=work / "fresh-review-receipt.json")
    return args, review_data, review_path


def test_assembles_wrapper_from_independent_reviewer_artifacts(tmp_path, monkeypatch):
    args, _review_data, _path = _fixture(tmp_path, monkeypatch)
    result = frr.assemble(args)
    assert result["ok"] is True and result["case_count"] == 1
    receipt = json.loads(Path(result["out"]).read_text(encoding="utf-8"))
    assert receipt["kind"] == "FreshReviewReceipt"
    assert receipt["reviewer_id"] != receipt["author_id"]
    assert receipt["exact_set_reviewed"]["verdict"] == "PASS"


def test_rejects_same_reviewer_and_author(tmp_path, monkeypatch):
    args, _review_data, _path = _fixture(tmp_path, monkeypatch)
    args.author_id = args.reviewer_id
    with pytest.raises(ValueError, match="REVIEWER_NOT_INDEPENDENT"):
        frr.assemble(args)


def test_rejects_mismatched_review_subject(tmp_path, monkeypatch):
    args, review_data, path = _fixture(tmp_path, monkeypatch)
    review_data["product_subject"] = "X" * 64
    path.write_text(json.dumps(review_data), encoding="utf-8")
    with pytest.raises(ValueError, match="REVIEW_DATA_IDENTITY_OR_VERDICT_INVALID"):
        frr.assemble(args)


def test_rejects_incomplete_reviewed_paths(tmp_path, monkeypatch):
    args, review_data, path = _fixture(tmp_path, monkeypatch)
    review_data["reviewed_paths"].pop("README.md")
    path.write_text(json.dumps(review_data), encoding="utf-8")
    with pytest.raises(ValueError, match="REVIEWED_PATHS_COVERAGE_INCOMPLETE"):
        frr.assemble(args)
