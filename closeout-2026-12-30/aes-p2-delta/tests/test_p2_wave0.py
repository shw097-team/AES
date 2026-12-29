import json
import shutil
from pathlib import Path

import pytest

from aes.p2 import baseline as bl
from aes.p2 import entry_truth as et
from aes.p2 import readonly_validator as rv
from aes.r21.common import canonical_digest, sha256_file


def _ws(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    (ws / "AES" / "core").mkdir(parents=True)
    (ws / "AES" / "core" / "r23-revision.json").write_text(
        json.dumps({"carried_product_version": "1.1.2",
                    "revision": "2026.12.27-r23-p0-rca-closure"}), encoding="utf-8")
    (ws / "AES" / "HANDOFF.md").write_text("# handoff\n", encoding="utf-8")
    return ws


def test_entry_truth_single_indicator_and_handoff_hash(tmp_path):
    ws = _ws(tmp_path)
    missing = et.verify_single_entry_truth(ws)
    assert missing["ok"] is False and missing["indicator_count"] == 0
    doc = et.write_entry_truth(ws)
    assert doc["single_truth"] is True
    # Idempotent write is allowed; different content without overwrite is refused.
    assert et.write_entry_truth(ws) == doc
    (ws / "AES" / "HANDOFF.md").write_text("# changed handoff\n", encoding="utf-8")
    with pytest.raises(et.EntryTruthError) as exc:
        et.write_entry_truth(ws)
    assert exc.value.code == "ENTRY_TRUTH_OVERWRITE_REFUSED"
    verified = et.verify_single_entry_truth(ws)
    assert verified["ok"] is False
    assert "ENTRY_TRUTH_POINTER_SHA_MISMATCH" in verified["errors"]
    # A second indicator is rejected: only one entry-truth pointer may exist.
    et.write_entry_truth(ws, overwrite=True)
    (ws / "ENTRY-TRUTH-OLD.json").write_text("{}", encoding="utf-8")
    dup = et.verify_single_entry_truth(ws)
    assert dup["ok"] is False and dup["indicator_count"] == 2


def test_convergence_baseline_provenance_and_null_not_zero(tmp_path):
    ws = _ws(tmp_path)
    src = ws / "source.json"
    raw = ws / "raw.log"
    src.write_text(json.dumps({
        "session_rollout": {"wall_seconds": 12.5, "tool_calls": 7},
        "reseal_metrics": {"reseal_count": 2, "last_reseal_seconds": 3.25},
        "severity_counts": {"blocking": 0, "major": 1},
    }), encoding="utf-8")
    raw.write_text(
        "wall_seconds=12.5\ntool_calls=7\nreseal_count=2\n"
        "last_reseal_seconds=3.25\nreview_findings={\"blocking\": 0, \"major\": 1}\n",
        encoding="utf-8")
    meas = {"wall_seconds": 12.5, "tool_calls": 7,
            "blocking_severity_distribution": {"blocking": 0, "major": 1},
            "reseal_count": 2, "reseal_seconds": 3.25}
    unproven = bl.build_convergence_baseline(meas, source="unit")
    assert unproven["ok"] is False
    assert all(v is None for v in unproven["measurements"].values())
    assert "SOURCE_RECEIPT_REQUIRED" in unproven["provenance_errors"]
    missing_field = dict(meas)
    missing_field.pop("tool_calls")
    proven = bl.build_convergence_baseline(
        missing_field, source="unit", source_receipt_path=src,
        raw_log_path=raw, root=ws)
    assert proven["measurements"]["tool_calls"] is None
    assert proven["fields_status"]["tool_calls"] == "NOT_MEASURED"
    assert proven["all_required_measured"] is False
    ok = bl.build_convergence_baseline(
        meas, source="unit", source_receipt_path=src, raw_log_path=raw, root=ws)
    assert ok["ok"] is True and ok["all_required_measured"] is True
    assert bl.validate_convergence_baseline(ok, require_measured=True)["ok"] is True
    # Handwritten measurements that contradict parsed provenance are rejected.
    mismatch_meas = dict(meas, wall_seconds=99.0)
    mismatch = bl.build_convergence_baseline(
        mismatch_meas, source="unit", source_receipt_path=src, raw_log_path=raw, root=ws)
    assert mismatch["ok"] is False
    assert mismatch["measurements"]["wall_seconds"] is None
    assert "PROVENANCE_MISMATCH:wall_seconds" in mismatch["provenance_errors"]
    # A resealed doc whose stored measurement disagrees with re-parsed raw
    # provenance fails validation recomputation.
    tampered = dict(ok)
    tampered["measurements"] = dict(ok["measurements"], wall_seconds=99.0)
    tampered.pop("baseline_digest")
    tampered["baseline_digest"] = canonical_digest(tampered)
    assert bl.validate_convergence_baseline(tampered, require_measured=True)["ok"] is False
    record = bl.project_to_record(ok, {"metric": 1}, record_kind="CEE")
    assert record["convergence_baseline"]["measurements"]["tool_calls"] == 7
    assert record["record_kind"] == "CEE"
    bad = dict(ok)
    bad["provenance_ok"] = False
    assert bl.validate_convergence_baseline(bad, require_measured=True)["ok"] is False


def test_validator_readonly_protects_whole_tree_and_requires_result_ok(tmp_path):
    root = tmp_path / "aes"
    (root / "src" / "aes").mkdir(parents=True)
    (root / "evidence" / "sealed").mkdir(parents=True)
    (root / "src" / "aes" / "x.py").write_text("X = 1\n", encoding="utf-8")
    (root / "evidence" / "sealed" / "receipt.json").write_text("{}\n", encoding="utf-8")
    assert rv.is_protected_output(root, root / "evidence" / "out.json") is True
    assert rv.is_protected_output(root, root / "AMBP" / "x.json") is True
    assert rv.is_protected_output(root, root / "core" / "release-pin.json") is True
    with pytest.raises(rv.ReadonlyViolation):
        rv.guard_output_path(root, root / "evidence" / "receipt.json")
    ok_res = rv.run_readonly_validator(root, lambda out: {"ok": True}, output_path=None)
    assert ok_res["ok"] is True and ok_res["tmp_output_default"] is True
    assert not Path(ok_res["output_path"]).exists()
    false_res = rv.run_readonly_validator(root, lambda out: {"ok": False})
    assert false_res["ok"] is False
    assert "VALIDATOR_RESULT_NOT_OK" in false_res["errors"]

    def mutator(_out):
        (root / "src" / "aes" / "x.py").write_text("X = 2\n", encoding="utf-8")
        return {"ok": True}

    mutated = rv.run_readonly_validator(root, mutator)
    assert mutated["ok"] is False
    assert "SEALED_PROTECTED_TREE_MUTATED_DURING_VALIDATION" in mutated["errors"]


def test_entry_truth_binds_subject_to_closure_and_freeze(tmp_path):
    ws = _ws(tmp_path)
    ev = ws / "AES/evidence/p2"
    ev.mkdir(parents=True)
    closure = {
        "schema_version": 1, "kind": "AES_P2_CLOSURE", "ok": True,
        "subject_digest": "c" * 64, "file_count": 5,
        "p2_revision": "2026.12.29-p2-upgrade",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    closure["closure_digest"] = canonical_digest(closure)
    (ev / "P2-CLOSURE.json").write_text(json.dumps(closure), encoding="utf-8")
    pre = ev / "P2-PRE-REVIEW-CLOSURE.json"
    pre.write_text("{}\n", encoding="utf-8")
    freeze_doc = {
        "schema_version": 1, "kind": "AES_PEV3_FREEZE_BEFORE_REVIEW",
        "subject_digest": "c" * 64, "file_count": 5,
        "self_check_ref": str(pre), "self_check_sha256": sha256_file(pre),
        "frozen_at": "2026-12-29T00:00:00Z", "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    freeze_doc["freeze_digest"] = canonical_digest(freeze_doc)
    (ev / "P2-FREEZE-VERIFY.json").write_text(json.dumps({
        "freeze": freeze_doc, "freeze_digest": freeze_doc["freeze_digest"],
        "subject_digest": "c" * 64, "file_count": 5,
    }), encoding="utf-8")
    doc = et.write_entry_truth(ws, overwrite=True)
    assert doc["subject_digest"] == "c" * 64
    assert doc["closure_digest"] == closure["closure_digest"]
    assert doc["freeze_digest"] == freeze_doc["freeze_digest"]
    verified = et.verify_single_entry_truth(ws)
    assert verified["ok"] is True, verified["errors"]
    # Tampering only the indicator subject (with a recomputed indicator
    # digest) still fails against the closure/freeze recomputation.
    ind = ws / "CURRENT-STATUS.json"
    d = json.loads(ind.read_text(encoding="utf-8"))
    d["subject_digest"] = "d" * 64
    d.pop("indicator_digest")
    d["indicator_digest"] = canonical_digest(d)
    ind.write_text(json.dumps(d), encoding="utf-8")
    v2 = et.verify_single_entry_truth(ws)
    assert v2["ok"] is False
    assert "ENTRY_TRUTH_SUBJECT_MISMATCH" in v2["errors"]
