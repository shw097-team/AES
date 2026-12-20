import json
import shutil
from pathlib import Path

import pytest

from aes import paases_evidence, research_adapter
from aes.orchestration import AESError

ROOT = Path(__file__).resolve().parents[1]
CFRS_RUN = ROOT / "evidence" / "external" / "ckrs-v050-run-2026-12-20"


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_research_handoff_collect_and_verify(tmp_path):
    state = tmp_path / "state.db"
    h = research_adapter.collect_handoff(
        state, CFRS_RUN, request_id="req-1", mission_id="m-research",
        goal_digest="a" * 64, plan_id="plan-r", plan_revision=1,
        plan_digest="b" * 64, lane_id="research-lane",
        task_id="t1", task_input_digest="req-digest", task_expected_digest="exp-digest")
    assert h["ok"] is True
    handoff = h["handoff"]
    assert handoff["kind"] == "CKRSResearchHandoff"
    assert handoff["semantic_quality_status"] == "NOT_ASSESSED"
    assert handoff["host_authenticity_verified"] is False
    assert handoff["brief_digest"] == handoff["brief_digest"]
    assert len(handoff["handoff_digest"]) == 64
    assert research_adapter.verify_handoff(handoff)["handoff_id"] == handoff["handoff_id"]
    again = research_adapter.collect_handoff(
        state, CFRS_RUN, request_id="req-1", mission_id="m-research",
        goal_digest="a" * 64, plan_id="plan-r", plan_revision=1,
        plan_digest="b" * 64, lane_id="research-lane",
        task_id="t1", task_input_digest="req-digest", task_expected_digest="exp-digest")
    assert again["reused"] is True
    # same request cannot bind different task/plan identity
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state, CFRS_RUN, request_id="req-1", mission_id="m-research",
            goal_digest="a" * 64, plan_id="plan-other", plan_revision=1,
            plan_digest="b" * 64, lane_id="research-lane")
    assert e.value.code == "HANDOFF_CONFLICT"
    # tamper handoff digest rejected
    bad = dict(handoff, semantic_quality_status="PASS")
    with pytest.raises(AESError) as e:
        research_adapter.verify_handoff(bad)
    assert e.value.code == "HANDOFF_INVALID"


def test_research_handoff_rejects_legacy_artifacts(tmp_path):
    run = tmp_path / "legacy-run"
    shutil.copytree(CFRS_RUN, run)
    (run / "research-gate.json").write_text("{}", encoding="utf-8")
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            None, run, request_id="req-legacy", mission_id="m", goal_digest="a" * 64,
            plan_id="p", plan_revision=1, plan_digest="b" * 64)
    assert e.value.code == "CKRS_LEGACY_0_6_REJECTED"


def test_research_request_uses_pinned_v050_cli(tmp_path):
    ckrs_root = ROOT.parent / "AES-CKRS" / "plugin-dist" / "ckrs"
    if not (ckrs_root / "scripts" / "ckrs.py").is_file():
        pytest.skip("frozen AES-CKRS sibling snapshot absent")
    out = tmp_path / "req-run"
    req = research_adapter.create_request(
        out, "研究 AES vNext 測試範圍",
        {"scope_id": "test-scope", "authorized_sources": [{"id": "local", "root": str(tmp_path), "type": "local"}]},
        mission_id="m-request", ckrs_root=ckrs_root, state_path=tmp_path / "s.db")
    assert req["ok"] is True and req["request_digest"]
    assert (out / "brief.json").is_file() and (out / "jit-state.json").is_file()
    again = research_adapter.create_request(
        out, "研究 AES vNext 測試範圍",
        {"scope_id": "test-scope", "authorized_sources": [{"id": "local", "root": str(tmp_path), "type": "local"}]},
        mission_id="m-request", ckrs_root=ckrs_root, state_path=tmp_path / "s.db")
    assert again["request_digest"] == req["request_digest"]


def test_paases_evidence_validation_and_unified_manifest(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / "case.txt").write_text("ok", encoding="utf-8")
    raw_sha = "4160dd0f0e5b1e96d85c1e3b8f0b37f1a0c5e5aa3a4d6a1c6459755e5b0b0f63"
    # use the actual digest rather than a hard-coded guess
    import hashlib
    raw_sha = hashlib.sha256((raw_dir / "case.txt").read_bytes()).hexdigest()
    receipt = {
        "schema_version": 1,
        "kind": "PAASES_ASSURANCE_RECORD",
        "verdict": "PASS",
        "subject_tree_digest": "1" * 64,
        "exact_set": ["AC-1"],
        "failures": [],
        "problems": [],
        "cases": [{"case_id": "AC-1", "exit": 0, "raw_ref": "case.txt", "raw_sha256": raw_sha}],
    }
    rp = write_json(tmp_path / "assure.json", receipt)
    ok = paases_evidence.validate_assure_receipt(rp, raw_root=raw_dir,
                                                 expected_subject_digest="1" * 64)
    assert ok["ok"] is True
    bad = dict(receipt, verdict="FAIL")
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(write_json(tmp_path / "bad.json", bad))
    assert e.value.code == "ASSURE_RECEIPT_INVALID"
    bad2 = dict(receipt, cases=[dict(receipt["cases"][0], raw_sha256="0" * 64)])
    with pytest.raises(AESError) as e:
        paases_evidence.validate_assure_receipt(write_json(tmp_path / "bad2.json", bad2),
                                                raw_root=raw_dir)
    assert e.value.code == "ASSURE_RECEIPT_INVALID"

    install = {
        "schema_version": 1,
        "kind": "PAASES_INSTALL_RECEIPT",
        "version": "0.1.0",
        "dist_digest": "2" * 64,
        "file_count": 1,
        "readback": [{"path": "x", "ok": True}],
    }
    ip = write_json(tmp_path / "install.json", install)
    assert paases_evidence.validate_install_receipt(ip, expected_dist_digest="2" * 64)["ok"]
    with pytest.raises(AESError) as e:
        paases_evidence.validate_install_receipt(ip, expected_dist_digest="3" * 64)
    assert e.value.code == "INSTALL_RECEIPT_INVALID"

    run = tmp_path / "run"
    run.mkdir()
    (run / "a.txt").write_text("hello", encoding="utf-8")
    out = tmp_path / "manifest.json"
    rec = paases_evidence.build_integration_manifest(run, out)
    assert rec["ok"] is True and rec["verification"]["ok"] is True
    mv = paases_evidence.verify_integration_manifest(out, run)
    assert mv["ok"] is True and mv["file_count"] == 1
