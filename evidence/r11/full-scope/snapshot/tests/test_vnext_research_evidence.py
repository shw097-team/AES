import json
import hashlib
import os
import shutil
from pathlib import Path

import pytest

from aes import control_ledger, paases_evidence, plan_registry, research_adapter
from aes.orchestration import AESError, canonical_digest, validate_goal_card

ROOT = Path(__file__).resolve().parents[1]
CFRS_RUN = ROOT / "evidence" / "external" / "ckrs-v050-run-2026-12-20"


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _setup_research_binding(state: Path, run_dir: Path = CFRS_RUN,
                            mission: str = "m-research", request_id: str = "req-1",
                            plan_id: str = "plan-r"):
    goal = {
        "goal_id": "g-research", "mission_id": mission, "objective": "research binding test",
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:research", "source": "PORTABLE_GOAL",
    }
    gc = validate_goal_card(goal)
    plan_doc = {
        "plan_id": plan_id, "goal_id": "g-research", "change_reason": "init",
        "tasks": [
            {"task_id": "t1", "depends_on": [], "lane_id": "lane-1",
             "write_scope": ["evidence/research-t1"], "expected": "ok",
             "input_digest": "1" * 64, "acceptance_ref": "AC-AES-63",
             "rollback_ref": "git-revert"},
            {"task_id": "t2", "depends_on": [], "lane_id": "lane-2",
             "write_scope": ["evidence/research-t2"], "expected": "done2",
             "input_digest": "2" * 64, "acceptance_ref": "AC-AES-64",
             "rollback_ref": "git-revert"},
        ],
    }
    imp = plan_registry.import_native_plan(state, mission, goal, plan_doc)
    brief_path = run_dir / "brief.json"
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    brief_digest = hashlib.sha256(brief_path.read_bytes()).hexdigest()
    scope_id = brief["scope"]["scope_id"]
    body = {
        "schema_version": 1, "kind": "CKRSResearchRequest",
        "request_id": request_id, "mission_id": mission,
        "question": brief.get("question", ""), "scope_id": scope_id,
        "brief_digest": brief_digest, "policy_binding": {},
    }
    body["request_digest"] = canonical_digest(body)
    body["created_at"] = control_ledger.utcnow()
    with control_ledger.tx(state) as con:
        con.execute(
            "INSERT INTO research_requests(request_id,mission_id,scope_id,question,"
            "request_digest,request_json,created_at) VALUES(?,?,?,?,?,?,?)",
            (request_id, mission, scope_id, body["question"], body["request_digest"],
             json.dumps(body, ensure_ascii=False, sort_keys=True), body["created_at"]),
        )
        control_ledger.bump_revision(con)
    return gc, imp


def test_research_handoff_collect_and_verify(tmp_path):
    state = tmp_path / "state.db"
    gc, imp = _setup_research_binding(state)
    plan_rev = imp["plan_revision"]
    h = research_adapter.collect_handoff(
        state, CFRS_RUN, request_id="req-1", mission_id="m-research",
        goal_digest=gc["canonical_digest"], plan_id="plan-r",
        plan_revision=plan_rev["revision"], plan_digest=plan_rev["digest"],
        lane_id="research-lane", task_id="t1", task_input_digest="1" * 64,
        task_expected_digest=canonical_digest("ok"))
    assert h["ok"] is True
    handoff = h["handoff"]
    assert handoff["kind"] == "CKRSResearchHandoff"
    assert handoff["semantic_quality_status"] == "NOT_ASSESSED"
    assert handoff["host_authenticity_verified"] is False
    assert handoff["brief_digest"] == handoff["brief_digest"]
    assert len(handoff["handoff_digest"]) == 64
    assert handoff["binding_digest"] and handoff["task_binding_digest"]
    assert research_adapter.verify_handoff(handoff)["handoff_id"] == handoff["handoff_id"]
    assert research_adapter.verify_handoff(handoff, state_path=state)["ok"] is True
    assert research_adapter.verify_handoff(handoff, state_path=state,
                                           run_dir=CFRS_RUN)["ok"] is True
    again = research_adapter.collect_handoff(
        state, CFRS_RUN, request_id="req-1", mission_id="m-research",
        goal_digest=gc["canonical_digest"], plan_id="plan-r",
        plan_revision=plan_rev["revision"], plan_digest=plan_rev["digest"],
        lane_id="research-lane", task_id="t1", task_input_digest="1" * 64,
        task_expected_digest=canonical_digest("ok"))
    assert again["reused"] is True
    # same request cannot bind different task identity
    with pytest.raises(AESError) as e:
        research_adapter.collect_handoff(
            state, CFRS_RUN, request_id="req-1", mission_id="m-research",
            goal_digest=gc["canonical_digest"], plan_id="plan-r",
            plan_revision=plan_rev["revision"], plan_digest=plan_rev["digest"],
            lane_id="research-lane", task_id="t2", task_input_digest="2" * 64,
            task_expected_digest=canonical_digest("done2"))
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
            plan_id="p", plan_revision=1, plan_digest="b" * 64,
            task_id="t1", task_input_digest="1" * 64,
            task_expected_digest="2" * 64)
    assert e.value.code == "CKRS_LEGACY_0_6_REJECTED"


def test_research_request_uses_pinned_v050_cli(tmp_path):
    ckrs_root = Path(os.environ.get("AES_CKRS_TEST_ROOT")
                     or (ROOT.parent / "AES-CKRS")) / "plugin-dist" / "ckrs"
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
