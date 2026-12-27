"""WP-04E governance execution receipts and loop-step wrapper."""
import json
from pathlib import Path

import pytest

from aes.r21 import governance as gov
from aes.r21.common import R21Error, sha256_file, verify_seal, write_json

ROOT = Path(__file__).resolve().parents[1]
CKRS_ROOT = ROOT.parent / "AES-CKRS"


def _state():
    return {
        "manual_commands": 0,
        "nodes": [
            {"id": "T01", "depends_on": [], "status": "READY",
             "required_artifact": "artifacts/t01.json", "command": "verify t01"},
            {"id": "T02", "depends_on": ["T01"], "status": "READY",
             "required_artifact": "artifacts/t02.json", "command": "verify t02"},
        ],
    }


def _workspace(tmp_path):
    root = tmp_path / "ws"
    (root / "artifacts").mkdir(parents=True, exist_ok=True)
    (root / "evidence").mkdir(parents=True, exist_ok=True)
    art = root / "artifacts" / "t01.json"
    art.write_text('{"artifact": "t01", "ok": true}', encoding="utf-8")
    evi = root / "evidence" / "t01-evidence.json"
    evi.write_text('{"evidence": "t01", "ok": true}', encoding="utf-8")
    state = _state()
    write_json(root / "state.json", state)
    return root, art, evi, state


def test_wp_wp_04e(tmp_path):
    root, art, evi, state = _workspace(tmp_path)
    nxt = gov.loop_step_next(state)
    assert nxt["ok"] is True and nxt["node_id"] == "T01"
    assert nxt["required_artifact"] == "artifacts/t01.json"

    # node without artifact rejects DONE
    missing = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/missing.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert missing["ok"] is False and missing["error_code"] == "ARTIFACT_MISSING"
    # empty artifact fails verify
    empty = root / "artifacts" / "empty.json"
    empty.write_text("", encoding="utf-8")
    empty_res = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/empty.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert empty_res["ok"] is False and empty_res["error_code"] == "ARTIFACT_MISSING"
    # string-only verifier/DONE rejected
    string_only = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier="DONE", evidence_ref="evidence/t01-evidence.json")
    assert string_only["ok"] is False and string_only["error_code"] == "VERIFIER_FAILED"
    # tampered verifier receipt digest rejected
    bad_verifier = gov.make_verifier_receipt("pytest")
    bad_verifier["verdict"] = "FAIL"
    tampered_verifier = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=bad_verifier, evidence_ref="evidence/t01-evidence.json")
    assert tampered_verifier["ok"] is False and tampered_verifier["error_code"] == "VERIFIER_FAILED"
    # evidence-ref must resolve, not be a bare string
    bad_evidence = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="not-a-real-evidence-node")
    assert bad_evidence["ok"] is False and bad_evidence["error_code"] == "EVIDENCE_REQUIRED"

    # one command path completes one bounded step
    verifier = gov.make_verifier_receipt("pytest", detail={"passed": 3})
    done = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=verifier, evidence_ref="evidence/t01-evidence.json")
    assert done["ok"] is True
    state_after = json.loads((root / "state.json").read_text(encoding="utf-8"))
    t01 = next(n for n in state_after["nodes"] if n["id"] == "T01")
    t02 = next(n for n in state_after["nodes"] if n["id"] == "T02")
    assert t01["status"] == "DONE"
    assert t01["artifact_digest"] == sha256_file(art)
    assert t01["verifier_receipt_digest"] == verifier["receipt_digest"]
    assert t01["completed_by"] and t01["tool_version"]
    assert t02["status"] != "DONE"  # exactly one bounded step completed
    assert state_after["manual_commands"] == 1
    assert gov.verify_done_node(root, state_after, "T01")["ok"] is True

    # renamed artifact for T02 fails
    renamed = gov.loop_step_command(
        root, "state.json", node_id="T02", artifact_rel="artifacts/renamed.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert renamed["ok"] is False and renamed["error_code"] == "ARTIFACT_MISSING"
    # tampered artifact fails expected digest verification
    art2 = root / "artifacts" / "t02.json"
    art2.write_text('{"artifact": "t02"}', encoding="utf-8")
    state_after["artifact_expected_digests"] = {"T02": "0" * 64}
    write_json(root / "state.json", state_after)
    tampered = gov.loop_step_command(
        root, "state.json", node_id="T02", artifact_rel="artifacts/t02.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert tampered["ok"] is False and tampered["error_code"] == "ARTIFACT_TAMPERED"
    # artifact modified after DONE fails verify
    art.write_text('{"artifact": "t01", "mutated": true}', encoding="utf-8")
    assert gov.verify_done_node(root, state_after, "T01")["ok"] is False

    # closeout shows executed / skipped / NOT_RUN and recomputed metrics
    state_close = json.loads((root / "state.json").read_text(encoding="utf-8"))
    state_close["nodes"].append({
        "id": "T03", "depends_on": ["T02"], "status": "READY",
        "required_artifact": "artifacts/t03.json", "command": "verify t03"})
    # restore artifact so T01 is verified executed
    art.write_text('{"artifact": "t01", "ok": true}', encoding="utf-8")
    report = gov.closeout_governance_report(
        state_close, root=root, required_node_ids=["T01", "T02", "T03"],
        declared_skipped={"T02": "not required for this release"}, orchestrate_executed=True)
    assert report["labels"] == {"T01": "EXECUTED", "T02": "SKIPPED", "T03": "NOT_RUN"}
    assert report["executed"] == ["T01"]
    assert report["skipped"] == ["T02"]
    assert report["not_run"] == ["T03"]
    metrics = report["metrics"]
    assert metrics["governance_execution_rate"] == round(1 / 3, 4)
    assert metrics["completed_steps_per_manual_command"] == 1.0
    assert metrics["declared_skipped_rate"] == round(1 / 3, 4)
    assert report["compliant"] is False
    gov.validate_closeout_governance_report(report)
    skipped_orchestrate = gov.closeout_governance_report(
        state_close, root=root, required_node_ids=["T01", "T02", "T03"],
        declared_skipped={"T02": "not required"}, orchestrate_executed=False)
    assert skipped_orchestrate["governance_status"] == "GOVERNANCE_NOT_RUN_DECLARED"
    assert skipped_orchestrate["compliant"] is False
    # metrics missing/unmeasured -> null, never fabricated
    unmeasured = dict(state_close, manual_commands=None)
    ur = gov.closeout_governance_report(
        unmeasured, root=root, required_node_ids=["T01"], orchestrate_executed=True)
    assert ur["metrics"]["completed_steps_per_manual_command"] is None
    # tampered closeout receipt fails closed
    bad = dict(report)
    bad["compliant"] = True
    with pytest.raises(R21Error):
        gov.validate_closeout_governance_report(bad)
    write_json(tmp_path / "closeout.json", report)


def test_ac_aes_352(tmp_path):
    root, art, evi, state = _workspace(tmp_path)
    decision = gov.seal({"kind": "AES_POLICY_DECISION_V1", "decision": "ALLOW"})
    valid_verifier = gov.make_verifier_receipt("pytest")
    valid_manifest = {"artifacts/t01.json": sha256_file(art)}
    # valid record passes
    good = gov.wrapper_record_result({
        "node_id": "T01", "decision_id": decision["digest"],
        "artifact_manifest": valid_manifest, "verifier": valid_verifier,
    }, root=root)
    assert good["ok"] is True and good["state_transition_allowed"] is True
    # missing decision_id rejected
    no_decision = gov.wrapper_record_result({
        "node_id": "T01", "artifact_manifest": valid_manifest, "verifier": valid_verifier,
    }, root=root)
    assert no_decision["ok"] is False and no_decision["error_code"] == "DECISION_ID_REQUIRED"
    # missing artifact manifest rejected
    no_manifest = gov.wrapper_record_result({
        "node_id": "T01", "decision_id": decision["digest"], "verifier": valid_verifier,
    }, root=root)
    assert no_manifest["ok"] is False and no_manifest["error_code"] == "ARTIFACT_MANIFEST_REQUIRED"
    # verifier missing/FAIL rejected
    no_verifier = gov.wrapper_record_result({
        "node_id": "T01", "decision_id": decision["digest"],
        "artifact_manifest": valid_manifest,
    }, root=root)
    assert no_verifier["ok"] is False and no_verifier["error_code"] == "VERIFIER_FAILED"
    fail_verifier = gov.make_verifier_receipt("pytest", verdict="FAIL")
    failed = gov.wrapper_record_result({
        "node_id": "T01", "decision_id": decision["digest"],
        "artifact_manifest": valid_manifest, "verifier": fail_verifier,
    }, root=root)
    assert failed["ok"] is False
    # both CLI loop-step and runtime wrapper reject the same invalid result
    loop_result = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier={"verdict": "PASS", "verifier": "pytest"},
        evidence_ref="evidence/t01-evidence.json")
    assert loop_result["ok"] is False and loop_result["error_code"] == "VERIFIER_FAILED"
    # no bypass DONE: a string-only DONE node fails verify
    state["nodes"][0]["status"] = "DONE"
    assert gov.verify_done_node(root, state, "T01")["ok"] is False
    assert gov.verify_done_node(root, state, "T01")["reason"] == "STRING_ONLY_DONE_REJECTED"


def test_ac_aes_353(tmp_path):
    # Real CKRS jit-init state and real CKRS jit-advance through the AES wrapper
    assert CKRS_ROOT.is_dir()
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({
        "kind": "ResearchBrief",
        "research_mode": "local",
        "outcome_contract": {"requested_dimensions": [], "canonical_report": "research-report.md"},
    }), encoding="utf-8")
    run_dir = tmp_path / "jit-run"
    init = gov.ckrs_jit_init(CKRS_ROOT, brief, run_dir)
    assert init["ok"] is True, init
    state_file = run_dir / "jit-state.json"
    assert state_file.is_file()
    (run_dir / "artifacts").mkdir(parents=True)
    (run_dir / "evidence").mkdir(parents=True)
    art = run_dir / "artifacts" / "o0.json"
    art.write_text('{"artifact": "o0", "ok": true}', encoding="utf-8")
    evi = run_dir / "evidence" / "o0.json"
    evi.write_text('{"evidence": "o0", "ok": true}', encoding="utf-8")

    # empty JSON evidence and pure-string JSON artifact are refused before CKRS call
    empty_ev = run_dir / "evidence" / "empty.json"
    empty_ev.write_text("{}", encoding="utf-8")
    bad_ev = gov.ckrs_jit_advance_wrapper(
        CKRS_ROOT, run_dir, "O0", artifact_rel="artifacts/o0.json",
        evidence_ref="evidence/empty.json")
    assert bad_ev["ok"] is False and bad_ev["error_code"] == "ARTIFACT_EMPTY_JSON"
    string_art = run_dir / "artifacts" / "string.json"
    string_art.write_text('"just-a-string"', encoding="utf-8")
    bad_art = gov.ckrs_jit_advance_wrapper(
        CKRS_ROOT, run_dir, "O0", artifact_rel="artifacts/string.json",
        evidence_ref="evidence/o0.json")
    assert bad_art["ok"] is False and bad_art["error_code"] == "ARTIFACT_EMPTY_JSON"
    missing = gov.ckrs_jit_advance_wrapper(
        CKRS_ROOT, run_dir, "O0", artifact_rel="artifacts/missing.json",
        evidence_ref="evidence/o0.json")
    assert missing["ok"] is False and missing["error_code"] == "ARTIFACT_MISSING"

    # real CKRS jit-advance is called and records canonical artifact + evidence
    ok = gov.ckrs_jit_advance_wrapper(
        CKRS_ROOT, run_dir, "O0", artifact_rel="artifacts/o0.json",
        evidence_ref="evidence/o0.json")
    assert ok["ok"] is True, ok
    assert ok["ckrs_exit_code"] == 0
    assert ok["artifact_digest"] == sha256_file(art)
    assert ok["evidence_digest"] == sha256_file(evi)
    state = json.loads(state_file.read_text(encoding="utf-8"))
    assert state["nodes"]["O0"]["status"] == "DONE"
    assert "evidence/o0.json" in state["nodes"]["O0"]["evidence_refs"]
    assert any(a["path"] == "artifacts/o0.json" and a["sha256"] == sha256_file(art)
               for a in state["artifacts"])


def test_ac_aes_354(tmp_path):
    root, art, evi, state = _workspace(tmp_path)
    result = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert result["ok"] is True
    state_disk = json.loads((root / "state.json").read_text(encoding="utf-8"))
    report = gov.closeout_governance_report(
        state_disk, root=root, required_node_ids=["T01", "T02"], orchestrate_executed=True)
    # recomputed from receipts
    assert report["labels"]["T01"] == "EXECUTED"
    assert report["labels"]["T02"] == "NOT_RUN"
    assert report["metrics"]["governance_execution_rate"] == 0.5
    assert report["metrics"]["completed_steps_per_manual_command"] == 1.0
    assert report["metrics"]["declared_skipped_rate"] == 0.0
    verify_seal(report)
    # unmeasured stays null, never 0
    state_none = dict(state_disk, manual_commands=None)
    report_none = gov.closeout_governance_report(
        state_none, root=root, required_node_ids=["T01"], orchestrate_executed=True)
    assert report_none["metrics"]["completed_steps_per_manual_command"] is None
    # mounted-but-not-executed DONE node is reported NOT_RUN, not executed
    mounted = json.loads(json.dumps(state_disk))
    mounted["nodes"][1]["status"] = "DONE"  # no artifact/verifier/evidence recorded
    mounted_report = gov.closeout_governance_report(
        mounted, root=root, required_node_ids=["T01", "T02"], orchestrate_executed=True)
    assert mounted_report["labels"]["T02"] == "NOT_RUN"
    # explicitly declared skipped is shown as SKIPPED with declared_skipped_rate
    declared = gov.closeout_governance_report(
        state_disk, root=root, required_node_ids=["T01", "T02"],
        declared_skipped={"T02": "owner waived"}, orchestrate_executed=True)
    assert declared["labels"]["T02"] == "SKIPPED"
    assert declared["metrics"]["declared_skipped_rate"] == 0.5
    # skipped orchestrate is clearly labeled and not compliant
    not_run = gov.closeout_governance_report(
        state_disk, root=root, required_node_ids=["T01", "T02"], orchestrate_executed=False)
    assert not_run["governance_status"] == "GOVERNANCE_NOT_RUN_DECLARED"
    assert not_run["compliant"] is False
    assert not_run["orchestrate_executed"] is False
    gov.validate_closeout_governance_report(not_run)


def test_ac_aes_409(tmp_path):
    root, art, evi, state = _workspace(tmp_path)
    # node without artifact rejects DONE
    no_art = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/none.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert no_art["ok"] is False and no_art["error_code"] == "ARTIFACT_MISSING"
    # empty artifact fails verify
    (root / "artifacts" / "zero.json").write_bytes(b"")
    zero = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/zero.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert zero["ok"] is False
    # renamed artifact fails verify
    renamed = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/renamed.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert renamed["ok"] is False
    # tampered artifact fails verify
    state["artifact_expected_digests"] = {"T01": "0" * 64}
    write_json(root / "state.json", state)
    tampered = gov.loop_step_command(
        root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert tampered["ok"] is False and tampered["error_code"] == "ARTIFACT_TAMPERED"

    # one command path completes one bounded step in sample workflow
    fresh_root = _workspace(tmp_path / "fresh")[0]
    ws_art = fresh_root / "artifacts" / "t01.json"
    ws_evi = fresh_root / "evidence" / "t01-evidence.json"
    nxt = gov.loop_step_command(fresh_root, "state.json")
    assert nxt["ok"] is True and nxt["node_id"] == "T01"
    step = gov.loop_step_command(
        fresh_root, "state.json", node_id="T01", artifact_rel="artifacts/t01.json",
        verifier=gov.make_verifier_receipt("pytest"), evidence_ref="evidence/t01-evidence.json")
    assert step["ok"] is True
    after = json.loads((fresh_root / "state.json").read_text(encoding="utf-8"))
    assert after["manual_commands"] == 1
    assert sum(1 for n in after["nodes"] if n["status"] == "DONE") == 1
    assert gov.loop_step_next(after)["node_id"] == "T02"
    assert sha256_file(ws_art) == step["artifact_digest"]
    assert sha256_file(ws_evi) == step["evidence_digest"]

    # if orchestrate is skipped, closeout labels NOT_RUN, not compliant, and metrics measured
    skipped = gov.closeout_governance_report(
        after, root=fresh_root, required_node_ids=["T01", "T02"],
        orchestrate_executed=False)
    assert skipped["labels"] == {"T01": "EXECUTED", "T02": "NOT_RUN"}
    assert skipped["governance_status"] == "GOVERNANCE_NOT_RUN_DECLARED"
    assert skipped["metrics"]["governance_execution_rate"] == 0.5
    assert skipped["metrics"]["completed_steps_per_manual_command"] == 1.0
    assert skipped["metrics"]["declared_skipped_rate"] == 0.0
