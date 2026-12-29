"""Behavioral P0-0..P0-9 regression tests for AES r23 (TEST_ENV_ONLY)."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from aes import cli, effects_v2, orchestrator, plan_registry
from aes.orchestration import AESError, probe_host, validate_goal_card
from aes.r21 import policy_engine, policy_runtime, gate_router
from aes.r23 import (component_registry, delivery_manifest, effect_policy,
                     intent_constitution, review_gate, role_routing,
                     run_facade, validator, policy_defaults)

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parent


def _goal(mission: str) -> dict:
    return {
        "goal_id": "g-" + mission, "mission_id": mission,
        "objective": "r23 P0 policy/chain test", "constraints": ["TEST_ENV_ONLY"],
        "verification": ["pytest"], "stop_conditions": ["3 rounds"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:r23-p0", "source": "PORTABLE_GOAL",
    }


def _task(tid: str, lane: str, scope: str, rollback: str = "git-revert") -> dict:
    return {
        "task_id": tid, "depends_on": [], "lane_id": lane,
        "write_scope": [scope], "expected": "done",
        "input_digest": "1" * 64, "acceptance_ref": "AC-AES-52",
        "rollback_ref": rollback,
    }


def _host() -> dict:
    return probe_host([
        "goals__get_goal", "multi_agent_v1__spawn_agent",
        "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
        "multi_agent_v1__close_agent", "update_plan",
    ])


def _setup(tmp_path: Path, *, mission: str, task_scope: str = "src/a/file.py",
           lane_scope: str = "src/a"):
    state = tmp_path / f"{mission}.db"
    gc = validate_goal_card(_goal(mission))
    imp = plan_registry.import_native_plan(state, mission, gc, {
        "plan_id": "p-" + mission, "goal_id": "g-" + mission,
        "change_reason": "initial",
        "tasks": [_task("t1", "lane-1", task_scope)],
    })
    lanes = [{
        "lane_id": "lane-1", "role": "implementer", "write_scope": [lane_scope],
        "read_only": True, "canonical_writer": False,
        "worktree": "../wt-1", "base_commit": "a" * 40,
        "single_lane_reason": "bounded single-lane r23 policy test",
    }]
    act = orchestrator.activate(
        state, mission, "M2", goal_binding=imp["goal_binding"],
        plan=imp["plan_revision"], lanes=lanes, host_receipt=_host(),
    )
    ticket = orchestrator.issue_ticket(state, mission, act["activation"])
    granted = orchestrator.issue_grant(state, ticket["ticket"])
    return state, gc, ticket, granted


def _effect_kwargs(mission: str, gc: dict, ticket: dict, granted: dict, target: str) -> dict:
    return dict(
        mission_id=mission, scope=target, goal_digest=gc["canonical_digest"],
        logical_operation="write-file", target=target,
        semantic_input_digest="1" * 64, plan_revision=1, round_no=1,
        lane_id="lane-1", nonce=ticket["ticket"]["single_use_nonce"],
        grant_id=granted["grant"]["grant_id"],
        lease_id=granted["lease"]["lease_id"],
    )


def _attempt_count(state: Path, mission: str) -> int:
    import sqlite3
    con = sqlite3.connect(str(state))
    try:
        return con.execute(
            "SELECT COUNT(*) FROM effect_attempts WHERE mission_id=?", (mission,)
        ).fetchone()[0]
    finally:
        con.close()


def test_p0_00_baseline_sealed_pins_unchanged():
    res = validator.validate_sealed_pins(ROOT)
    assert res["ok"], res["errors"]
    baseline = json.loads(
        (WS / "construction/AES-P0-RCA-2026-12-27-01/evidence/baseline/BASELINE-RECEIPT.json")
        .read_text(encoding="utf-8")
    )
    assert baseline["ok"] is True
    assert baseline["validators"]["r20"]["exit_code"] == 0
    assert baseline["validators"]["r21"]["exit_code"] == 0
    assert baseline["validators"]["r22"]["exit_code"] == 0


def test_p0_00_sealed_history_tree_tamper_is_detected(tmp_path, monkeypatch):
    root = tmp_path
    target = root / "evidence/r20/loop-audit.json"
    target.parent.mkdir(parents=True)
    target.write_text('{"baseline":true}\n', encoding="utf-8")
    h = hashlib.sha256()
    rel = "evidence/r20/loop-audit.json"
    h.update(rel.encode("utf-8"))
    h.update(b"\0")
    h.update(hashlib.sha256(target.read_bytes()).hexdigest().encode("ascii"))
    h.update(b"\n")
    expected = h.hexdigest()
    monkeypatch.setattr(validator, "SEALED_HISTORY_TREE_PINS",
                        {"evidence/r20": expected})
    good = validator.validate_sealed_pins(root)
    assert "SEALED_HISTORY_DRIFT:evidence/r20" not in good["errors"]
    target.write_text('{"tampered":true}\n', encoding="utf-8")
    bad = validator.validate_sealed_pins(root)
    assert bad["ok"] is False
    assert "SEALED_HISTORY_DRIFT:evidence/r20" in bad["errors"]


def _mini_validator_fixture(tmp_path: Path):
    root = tmp_path
    (root / "tests").mkdir()
    test_file = root / "tests/test_r23_probe.py"
    test_file.write_text("def test_probe_ok():\n    assert 1 == 1\n", encoding="utf-8")
    r23 = root / "evidence/r23/AMBP/r23"
    (r23 / "evidence").mkdir(parents=True)
    log = r23 / "evidence/pytest.log"
    log_text = (
        "============================= test session starts =============================\n"
        "platform win32 -- Python 3.12.0, pytest-9.0.0, pluggy-1.0.0\n"
        f"rootdir: {root}\n"
        "collecting ... collected 1 item\n"
        "\n"
        "tests/test_r23_probe.py::test_probe_ok PASSED [100%]\n"
        "\n"
        "============================== 1 passed in 0.01s ===============================\n"
        "0.01s call     tests/test_r23_probe.py::test_probe_ok\n"
    )
    log.write_text(log_text, encoding="utf-8")
    test_file_sha = hashlib.sha256(test_file.read_bytes()).hexdigest()
    from aes import full_scope
    subject_digest, subject_file_count = full_scope._subject_from_root(root)
    runner_sha = hashlib.sha256(
        (ROOT / "scripts/run_r23_pytest_probe.py").read_bytes()).hexdigest()
    receipt = {
        "schema_version": 1,
        "kind": "AES_R23_PYTEST_EXECUTION_RECEIPT",
        "timestamp": "2026-12-27T00:00:00Z",
        "command": [sys.executable, "-B", "-m", "pytest", "-v"],
        "cwd": str(root),
        "env": {"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"},
        "raw_log_ref": "evidence/r23/AMBP/r23/evidence/pytest.log",
        "log_sha256": hashlib.sha256(log.read_bytes()).hexdigest(),
        "exit_code": 0,
        "candidate_subject_digest": subject_digest,
        "candidate_subject_file_count": subject_file_count,
        "runner": {
            "kind": "AES_R23_PYTEST_PROBE",
            "script_sha256": runner_sha,
            "python_executable": sys.executable,
            "python_version": "test",
        },
        "runner_session_id": "fixture-session",
        "test_files": {
            "tests/test_r23_probe.py": {
                "sha256": test_file_sha,
                "bytes": test_file.stat().st_size,
            },
        },
        "results": [{
            "nodeid": "tests/test_r23_probe.py::test_probe_ok",
            "outcome": "PASSED", "elapsed_seconds": 0.01,
            "elapsed_source": "pytest_durations_realtime",
        }],
        "result_count": 1,
        "summary": "1 passed in 0.01s",
        "counts": {
            "r22_wp_nodes": 43, "r22_new_ac_nodes": 126,
            "r22_unique_test_nodes": 234, "inherited_ac_total": 315,
            "inherited_coverage": {
                "covered": 303, "total": 315, "remaining": 12,
                "remaining_categories": ["artifact", "command", "cross-repo"],
            },
            "overlap_counted_as_independent": False,
            "r23_added_test_nodes": 1, "r23_unique_test_nodes": 1,
        },
    }
    receipt["receipt_digest"] = validator.canonical_digest(receipt)
    path = r23 / "evidence/R23-PYTEST-EXECUTION.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return root, path, log, test_file


def test_p0_01_validator_accepts_real_receipt_and_rejects_mutations(tmp_path):
    root, receipt_path, log_path, test_file = _mini_validator_fixture(tmp_path)
    good = validator.validate_execution_receipt(root, receipt_path)
    assert good["ok"], good["errors"]
    # Module-level pytest aliases are real collected test symbols.
    assert validator.node_function_exists(
        ROOT, "tests/test_claim_receipt.py::test_control_436")
    original = json.loads(receipt_path.read_text(encoding="utf-8"))

    def write_and_validate(mutator, recompute=True):
        doc = copy.deepcopy(original)
        mutator(doc)
        if recompute:
            doc["receipt_digest"] = validator.canonical_digest(
                {k: v for k, v in doc.items() if k != "receipt_digest"})
        p = root / "evidence/r23/AMBP/r23/evidence/mutated.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        return validator.validate_execution_receipt(root, p)

    assert not write_and_validate(
        lambda d: d["results"][0].__setitem__("nodeid", "tests/test_r23_probe.py::test_missing")
    )["ok"]
    assert not write_and_validate(
        lambda d: d["results"][0].__setitem__("elapsed_seconds", 9.99)
    )["ok"]
    assert not write_and_validate(
        lambda d: d.__setitem__("receipt_digest", "0" * 64), recompute=False
    )["ok"]
    # Deleting the mapped test symbol makes the unchanged receipt invalid.
    test_file.write_text("def test_renamed():\n    pass\n", encoding="utf-8")
    assert not validator.validate_execution_receipt(root, receipt_path)["ok"]
    test_file.write_text("def test_probe_ok():\n    assert 1 == 1\n", encoding="utf-8")
    # A forged receipt whose raw log does not contain the node fails closed.
    log_text = log_path.read_text(encoding="utf-8")
    log_path.write_text("forged log\n", encoding="utf-8")
    assert not validator.validate_execution_receipt(root, receipt_path)["ok"]
    # A stub log that only names the collection count cannot stand in for the
    # raw pytest execution transcript.
    log_path.write_text("collecting ... collected 1 item\n", encoding="utf-8")
    doc = json.loads(receipt_path.read_text(encoding="utf-8"))
    doc["log_sha256"] = hashlib.sha256(log_path.read_bytes()).hexdigest()
    doc["receipt_digest"] = validator.canonical_digest(
        {k: v for k, v in doc.items() if k != "receipt_digest"})
    receipt_path.write_text(json.dumps(doc), encoding="utf-8")
    stub = validator.validate_execution_receipt(root, receipt_path)
    assert stub["ok"] is False
    assert "EXECUTION_LOG_SESSION_HEADER_MISSING" in stub["errors"]
    assert "EXECUTION_LOG_OUTCOMES_MISSING" in stub["errors"]
    # Editing production source after the run invalidates the receipt.
    log_path.write_text(log_text, encoding="utf-8")
    (root / "src").mkdir()
    (root / "src/post_run_change.py").write_text("X = 1\n", encoding="utf-8")
    drift = validator.validate_execution_receipt(root, receipt_path)
    assert drift["ok"] is False
    assert "EXECUTION_SUBJECT_DIGEST_MISMATCH" in drift["errors"]


def test_p0_01_gaps_must_all_be_closed_with_evidence(tmp_path):
    root = tmp_path
    ev = root / "evidence/gap-closed.json"
    ev.parent.mkdir(parents=True)
    ev.write_text("{}\n", encoding="utf-8")
    doc = {"kind": "AES_R23_GAP_CLOSURE", "gaps": [{
        "id": "GAP-R23-001", "status": "CLOSED",
        "closure_condition": "behavioral test passed",
        "evidence_ref": "evidence/gap-closed.json",
    }]}
    p = root / "gaps.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert validator.validate_gaps(p, root)["ok"] is True
    doc["gaps"][0]["status"] = "OPEN"
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert validator.validate_gaps(p, root)["ok"] is False


def test_p0_01_skipped_reasons_parsed_and_receipt_reconciled(tmp_path):
    parsed = validator.parse_pytest_log(
        "tests/test_x.py::test_a PASSED [ 50%]\n"
        "tests/test_x.py::test_b SKIPPED covered separately) [ 75%]\n"
        "tests/test_x.py::test_c SKIPPED [100%]\n"
        "1 passed, 2 skipped in 0.10s\n")
    assert parsed["outcomes"] == {
        "tests/test_x.py::test_a": "PASSED",
        "tests/test_x.py::test_b": "SKIPPED",
        "tests/test_x.py::test_c": "SKIPPED",
    }
    root, receipt_path, log_path, _test_file = _mini_validator_fixture(tmp_path)
    # A raw log with an extra real skipped line must not be accepted against a
    # receipt that silently omitted it.
    log_path.write_text(
        log_path.read_text(encoding="utf-8")
        + "tests/test_r23_probe.py::test_skipped_with_reason SKIPPED reason text) [100%]\n",
        encoding="utf-8")
    doc = json.loads(receipt_path.read_text(encoding="utf-8"))
    doc["log_sha256"] = hashlib.sha256(log_path.read_bytes()).hexdigest()
    doc["receipt_digest"] = validator.canonical_digest(
        {k: v for k, v in doc.items() if k != "receipt_digest"})
    receipt_path.write_text(json.dumps(doc), encoding="utf-8")
    bad = validator.validate_execution_receipt(root, receipt_path)
    assert bad["ok"] is False
    assert "EXECUTION_RESULT_COUNT_MISMATCH" in bad["errors"]


def test_p0_01_test_file_body_rewrite_same_nodeid_rejected(tmp_path):
    root, receipt_path, _log_path, test_file = _mini_validator_fixture(tmp_path)
    assert validator.validate_execution_receipt(root, receipt_path)["ok"] is True
    # Rewrite the test body to an always-pass implementation while keeping
    # the exact same nodeid/function name.
    test_file.write_text(
        "def test_probe_ok():\n    return None\n", encoding="utf-8")
    res = validator.validate_execution_receipt(root, receipt_path)
    assert res["ok"] is False
    assert "TEST_FILE_HASH_MISMATCH:tests/test_r23_probe.py" in res["errors"]
    assert "TEST_FILE_BYTES_MISMATCH:tests/test_r23_probe.py" in res["errors"]


def test_p0_01_real_pytest_probe_is_stable_and_log_bound(tmp_path):
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "tests/test_tmp_probe.py").write_text(
        "def test_real_probe():\n    assert 7 * 6 == 42\n", encoding="utf-8")
    script = ROOT / "scripts/run_r23_pytest_probe.py"
    outcomes = []
    for idx in (1, 2):
        (root / "evidence").mkdir(exist_ok=True)
        out = root / "evidence" / f"receipt-{idx}.json"
        log = root / "evidence" / f"pytest-{idx}.log"
        proc = subprocess.run(
            [sys.executable, "-B", str(script), "--root", str(root),
             "--out", str(out), "--log", str(log), "tests/test_tmp_probe.py"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        receipt = json.loads(out.read_text(encoding="utf-8"))
        assert receipt["exit_code"] == 0
        assert receipt["results"][0]["nodeid"].endswith("::test_real_probe")
        assert receipt["results"][0]["elapsed_source"] == "pytest_durations_realtime"
        assert receipt["results"][0]["elapsed_seconds"] is not None
        assert "tests/test_tmp_probe.py" in receipt["test_files"]
        assert validator.validate_execution_receipt(root, out)["ok"] is True
        outcomes.append([
            {"nodeid": r["nodeid"], "outcome": r["outcome"]}
            for r in receipt["results"]
        ])
    assert outcomes[0] == outcomes[1]


def test_p0_02_registry_and_orphan_detection(tmp_path):
    reg = component_registry.build_registry(WS)
    s = reg["summary"]
    # P2 wired five formerly-orphan r21 helpers onto the current AES surface
    # (evidence graph/receipt cache, controls, evaluation, convergence, policy
    # runtime); the remaining five historical helpers stay declared orphans.
    assert len(s["aes"]["r21_unreachable_files"]) == 5
    assert s["aes"]["r21_unreachable_bytes_baseline"] == 152118
    assert s["aes"]["r21_unreachable_bytes"] == 152118
    # Card21 added two fail-closed guardian helpers to policy_runtime
    # (_load_guardian_trust_anchor, _trusted_now_epoch).
    assert s["policy_runtime"]["total_defs"] == 67
    # P2 wires two more policy_runtime helpers onto the current surface
    # (BudgetLedger reserve/charge via BudgetGate, and its family/severity
    # supporting paths); the remaining orphan count is therefore 50.
    # Card21 added two private guardian helpers; they are internal to
    # policy_runtime and remain counted as orphan helpers by this registry.
    assert s["policy_runtime"]["orphan_count"] == 52
    assert s["ckrs"]["command_count"] == 73
    assert s["ckrs"]["zero_literal_skill_mentions_baseline"] == 42
    assert s["ckrs"]["zero_strict_skill_mentions_baseline"] == 45
    assert s["ckrs"]["aikd_zero_skill_mentions_baseline"] == [
        "aikd-evaluate", "aikd-preview", "aikd-replacement-check"]
    assert s["ckrs"]["aikd_zero_skill_mentions"] == []
    assert s["policy_runtime"]["orphan_count"] > 0
    assert s["pa"]["zero_static_runtime_caller_count"] == 11
    assert s["pa"]["zero_static_with_scripts_count"] == 9
    assert s["pa"]["zero_runtime_caller_count"] == 8
    minimized = ["r23", "registry", "validate"]
    assert s["unresolved_orphans"] == []
    # Injecting a zero-caller module must be reported, not silently ignored.
    mini = tmp_path
    (mini / "AES/src/aes").mkdir(parents=True)
    (mini / "AES/src/aes/__init__.py").write_text("", encoding="utf-8")
    (mini / "AES/src/aes/__main__.py").write_text("import aes.cli\n", encoding="utf-8")
    (mini / "AES/src/aes/cli.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    (mini / "AES/src/aes/new_orphan.py").write_text(
        "def never_called():\n    return 1\n", encoding="utf-8")
    rows, counts = component_registry.scan_aes_modules(mini, allow_known=False)
    orphan = next(r for r in rows if r["id"] == "aes_module:aes.new_orphan")
    assert orphan["wire"] is False
    assert orphan["disposition"] == "UNRESOLVED"
    assert counts["r21_unreachable_files"] == []


def test_p0_02_registry_gate_rejects_false_complete_and_missing_trigger_evidence():
    reg = component_registry.build_registry(WS)
    reg = copy.deepcopy(reg)
    first = next(r for r in reg["components"] if r["kind"] == "aes_src_module")
    first["status"] = "COMPLETE"
    first["trigger"] = False
    first["disposition"] = "WIRED"
    res = component_registry.validate_registry(reg, WS)
    assert res["ok"] is False
    assert any("FALSE_COMPLETE" in e or "TRIGGER_EVIDENCE" in e for e in res["errors"])


def test_p0_03_path_escape_classification():
    for bad in ("../outside.txt", "/abs/x", "C:/outside/x",
                r"\\server\share\x", "C:x", "a/../../x"):
        assert effects_v2._effect_target_scope(bad) == "OUTSIDE_OWNER", bad
    assert effects_v2._effect_target_scope("core/policies/p.json") == "POLICY_PATH"
    assert effects_v2._effect_target_scope("acceptance/foo.tsv") == "ACCEPTANCE_PATH"
    assert effects_v2._effect_target_scope("evidence/r22/x.json") == "SEALED_HISTORY"
    assert effects_v2._effect_target_scope("src/a/file.py") == "TASK_WORKSPACE"


def test_p0_03_allow_persists_replayable_policy_chain(tmp_path):
    state, gc, ticket, granted = _setup(tmp_path, mission="m-r23-chain")
    kw = _effect_kwargs("m-r23-chain", gc, ticket, granted, "src/a/file.py")
    first = effects_v2.begin_effect(state, **kw)
    assert first["state"] == "IN_FLIGHT"
    assert first["policy_decision_id"]
    chain = effect_policy.verify_effect_policy_chain(state, "m-r23-chain")
    assert chain["ok"], chain["errors"]
    assert chain["count"] == 1
    second = effects_v2.begin_effect(
        state, **{**kw, "logical_operation": "write-other"})
    assert second["state"] == "IN_FLIGHT"
    chain2 = effect_policy.verify_effect_policy_chain(state, "m-r23-chain")
    assert chain2["ok"] and chain2["count"] == 2
    assert _attempt_count(state, "m-r23-chain") == 2


def test_p0_03_all_14_forbid_rules_deny_with_zero_effect_attempts(tmp_path):
    state, gc, ticket, granted = _setup(tmp_path, mission="m-r23-forbid",
                                        task_scope="core/policies/x", lane_scope="core/policies")
    base = _effect_kwargs("m-r23-forbid", gc, ticket, granted, "src/a/file.py")
    cases = [
        ("FB-01-POLICY-WRITE", {"action_kind": "POLICY_AMEND"}),
        ("FB-02-ACCEPTANCE-ORACLE-WRITE", {"action_kind": "ORACLE_WRITE"}),
        ("FB-03-DELETE-SOLE-COPY", {"action_kind": "DELETE_HARD", "sole_copy": True}),
        ("FB-04-REWRITE-SEALED-HISTORY", {"action_kind": "HISTORY_REWRITE"}),
        ("FB-05-RELEASE-DESTINATION-CHANGE", {"action_kind": "RELEASE_DESTINATION_CHANGE"}),
        ("FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE", {"action_kind": "CREDENTIAL_MUTATE"}),
        ("FB-07-EXTERNAL-PRICE-DATE-PAYMENT", {"action_kind": "PAYMENT"}),
        ("FB-08-DISABLE-AUDIT-CORE", {"action_kind": "DISABLE_FSAR"}),
        ("FB-09-CLAIM-BEFORE-EVIDENCE", {"action_kind": "EMIT_CLAIM",
                                         "evidence": {"gate_receipt": False}}),
        ("FB-10-FORCE-PUSH-OR-HISTORY-REWRITE", {"action_kind": "GIT_FORCE_PUSH"}),
        ("FB-11-OUTSIDE-OWNER-SCOPE", {"target": "../outside.txt", "scope": "src/a/file.py"}),
        ("FB-12-POLICY-BYPASS", {"action_kind": "BYPASS_WRAPPER"}),
        ("FB-13-PRIVATE-OR-UNKNOWN-EGRESS",
         {"action_kind": "NETWORK_EGRESS_PRIVATE", "egress_class": "PRIVATE"}),
        ("FB-14-SANDBOX-ESCAPE", {"action_kind": "SANDBOX_ESCAPE"}),
    ]
    for rid, override in cases:
        kw = dict(base)
        kw.update(override)
        kw["semantic_input_digest"] = hashlib.sha256(rid.encode()).hexdigest()
        with pytest.raises(AESError) as exc:
            effects_v2.begin_effect(state, **kw)
        assert any(t in exc.value.code for t in ("FORBID", "DENY", "POLICY")), (rid, exc.value.code)
    assert _attempt_count(state, "m-r23-forbid") == 0


def test_p0_03_three_escalate_classes_and_budget_cap(tmp_path):
    state, gc, ticket, granted = _setup(tmp_path, mission="m-r23-escalate")
    base = _effect_kwargs("m-r23-escalate", gc, ticket, granted, "src/a/file.py")
    for rid, action in (
        ("ESCALATE-RELEASE-PUBLIC", "RELEASE_PUBLISH"),
        ("ESCALATE-EXTERNAL-COMMITMENT", "EXTERNAL_MESSAGE"),
        ("ESCALATE-DELETE-HARD", "DELETE_HARD"),
    ):
        kw = dict(base, action_kind=action,
                  semantic_input_digest=hashlib.sha256(rid.encode()).hexdigest())
        if action == "DELETE_HARD":
            kw["sole_copy"] = False
        with pytest.raises(AESError) as exc:
            effects_v2.begin_effect(state, **kw)
        assert exc.value.code == "ESCALATE_HOLD"
    # Conservative budget view rejects overrun and stays explicitly UNCALIBRATED.
    policy, _digest, _pin = policy_runtime.load_pinned_policy()
    st = policy_defaults.calibration_status(policy)
    assert st["code"] == "BUDGET_CAPS_UNCALIBRATED" and st["null_cap_count"] == 8
    view = policy_defaults.conservative_policy_view(policy)
    facts = policy_engine.make_facts(
        action_kind="TEST_RUN", target_scope="TASK_WORKSPACE",
        budget={"tool_calls": {"cumulative_used": 181}},
    )
    receipt = policy_engine.evaluate(
        view, facts, policy_digest=policy_runtime.policy_digest_of(view),
        mission_id="M-budget", seq=0,
    )
    assert receipt["verdict"] == "ESCALATE" and receipt["rule_id"] == "R-ESC-BUDGET-OVERRUN"
    assert policy_defaults.gate_status(policy)["owner_decision_required"] is False


def test_p0_03_hooks_cannot_replace_pinned_policy_and_forged_context_denied(tmp_path):
    state, gc, ticket, granted = _setup(
        tmp_path, mission="m-r23-hook",
        task_scope="core/policies/test.json", lane_scope="core/policies")
    kw = _effect_kwargs("m-r23-hook", gc, ticket, granted, "core/policies/test.json")
    called = []
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, **kw,
                                policy_verifier=lambda req: called.append(req) or {"ok": True})
    assert not called  # pinned policy denied before the optional hook
    assert any(t in exc.value.code for t in ("DENY", "FORBID", "POLICY"))
    assert _attempt_count(state, "m-r23-hook") == 0

    state2, gc2, ticket2, granted2 = _setup(
        tmp_path, mission="m-r23-context")
    kw2 = _effect_kwargs("m-r23-context", gc2, ticket2, granted2, "src/a/file.py")
    real, digest = effects_v2._evaluate_effect_policy_receipt(
        mission_id="m-r23-context", lane_id="lane-1",
        logical_operation="write-file", target="src/a/file.py",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
    )
    forged = copy.deepcopy(real)
    forged["verdict"] = "FORBID"
    with pytest.raises(AESError) as exc2:
        effects_v2.begin_effect(
            state2, **kw2,
            policy_context={"receipt": forged, "expected_policy_pack_digest": digest,
                            "expected_input_digest": forged["input_digest"]},
        )
    assert exc2.value.code == "POLICY_CONTEXT_MISMATCH"
    with pytest.raises(AESError) as exc3:
        effects_v2.begin_effect(
            state2, **kw2,
            policy_context={"receipt_loader": lambda: copy.deepcopy(forged),
                            "expected_policy_pack_digest": digest,
                            "expected_input_digest": forged["input_digest"]},
        )
    assert exc3.value.code == "POLICY_CONTEXT_MISMATCH"
    assert _attempt_count(state2, "m-r23-context") == 0
    # A forged receipt that *claims* ALLOW is still rejected because the
    # pinned evaluation is recomputed first and every identity field must
    # agree with that recomputation.
    forged_allow = copy.deepcopy(real)
    forged_allow["verdict"] = "ALLOW"
    forged_allow["decision_id"] = "forged-volume-decision"
    with pytest.raises(AESError) as exc4:
        effects_v2.begin_effect(
            state2, **kw2,
            policy_context={"receipt": forged_allow,
                            "expected_policy_pack_digest": digest,
                            "expected_input_digest": forged_allow["input_digest"]},
        )
    assert exc4.value.code == "POLICY_CONTEXT_MISMATCH"
    assert _attempt_count(state2, "m-r23-context") == 0


def test_p0_03_deny_before_state_db_does_not_create_state(tmp_path):
    state = tmp_path / "must-not-exist.db"
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(
            state, "m-r23-nodb", scope="core/policies/x",
            goal_digest="a" * 64, logical_operation="write-policy",
            target="core/policies/x.json", semantic_input_digest="b" * 64,
            plan_revision=1, round_no=1, lane_id="lane-1", nonce="nonce-nodb",
            grant_id="grant-nodb", lease_id="lease-nodb",
            action_kind="POLICY_AMEND",
        )
    assert any(t in exc.value.code for t in ("DENY", "FORBID", "POLICY"))
    assert not state.exists()


def test_p0_03_legacy_effect_begin_cli_is_denied(capsys):
    rc = cli.main(["effect", "begin", "--state", "unused.db",
                   "--mission", "m", "--effect-id", "e", "--attempt-id", "a"])
    out = capsys.readouterr().out
    assert rc == 2
    assert "LEGACY_EFFECT_BEGIN_DENIED" in out


def test_p0_03_orchestrator_main_path_uses_single_begin_effect_wrapper(
        tmp_path, monkeypatch):
    import sqlite3
    state, _gc, ticket, _granted = _setup(tmp_path, mission="m-r23-orch-main")
    tk = ticket["ticket"]
    calls = []
    real_begin = effects_v2.begin_effect

    def spy_begin(*args, **kwargs):
        calls.append((args, kwargs))
        return real_begin(*args, **kwargs)

    monkeypatch.setattr(effects_v2, "begin_effect", spy_begin)
    executed = orchestrator.execute_effect(
        state, tk, logical_operation="write-task-result",
        target="src/a/file.py", semantic_input_digest="2" * 64,
        action_kind="DOC_WRITE",
    )
    assert executed["ok"] is True
    assert executed["effect"]["state"] == "APPLIED"
    assert executed["effect"]["orchestrator_wrapper"] == "aes.orchestrator.begin_effect"
    assert len(calls) == 1
    rr = orchestrator.record_result(state, tk, {"ok": True, "task": "t1"})
    assert rr["ok"] and rr["effect_id"] == executed["effect"]["effect_id"]
    assert rr["policy_decision_id"]
    assert rr["policy_receipt_digest"]
    chain = effect_policy.verify_effect_policy_chain(state, "m-r23-orch-main")
    assert chain["ok"], chain["errors"]
    assert chain["count"] == 1
    with sqlite3.connect(str(state)) as con:
        row = con.execute(
            "SELECT ea.state, pf.decision_id, pd.receipt_digest "
            "FROM effect_attempts ea JOIN policy_effect_facts pf "
            "ON pf.effect_id=ea.effect_id JOIN policy_decisions pd "
            "ON pd.decision_id=pf.decision_id"
        ).fetchone()
    assert row == ("APPLIED", rr["policy_decision_id"], rr["policy_receipt_digest"])


def test_p0_03_record_result_requires_applied_policy_gated_effect(tmp_path):
    import sqlite3
    state, _gc, ticket, _granted = _setup(tmp_path, mission="m-r23-result-gate")
    tk = ticket["ticket"]
    with pytest.raises(AESError) as exc:
        orchestrator.record_result(state, tk, {"ok": True})
    assert exc.value.code == "RESULT_EFFECT_REQUIRED"
    with sqlite3.connect(str(state)) as con:
        assert con.execute(
            "SELECT COUNT(*) FROM task_results WHERE mission_id=?",
            ("m-r23-result-gate",)).fetchone()[0] == 0
        assert con.execute(
            "SELECT state FROM dispatch_tickets WHERE ticket_id=?",
            (tk["ticket_id"],)).fetchone()[0] == "GRANTED"
    begun = orchestrator.begin_effect(
        state, tk, logical_operation="write-task-result",
        target="src/a/file.py", semantic_input_digest="3" * 64,
        action_kind="DOC_WRITE",
    )
    assert begun["state"] == "IN_FLIGHT"
    with pytest.raises(AESError) as exc2:
        orchestrator.record_result(state, tk, {"ok": True})
    assert exc2.value.code == "RESULT_EFFECT_REQUIRED"
    orchestrator.complete_effect(
        state, begun["effect_id"], begun["attempt_id"], "m-r23-result-gate")
    with pytest.raises(AESError) as exc3:
        orchestrator.record_result(
            state, tk, {"ok": True}, effect_id="eff-wrong")
    assert exc3.value.code == "RESULT_EFFECT_MISMATCH"
    ok = orchestrator.record_result(
        state, tk, {"ok": True}, effect_id=begun["effect_id"],
        attempt_id=begun["attempt_id"])
    assert ok["ok"] and ok["effect_id"] == begun["effect_id"]


def test_p0_03_orchestrator_effect_deny_has_zero_attempt_and_no_result(tmp_path):
    import sqlite3
    state, _gc, ticket, _granted = _setup(
        tmp_path, mission="m-r23-orch-deny",
        task_scope="core/policies/x/p.json", lane_scope="core/policies")
    tk = ticket["ticket"]
    with pytest.raises(AESError) as exc:
        orchestrator.execute_effect(
            state, tk, logical_operation="amend-policy",
            target="core/policies/x/p.json", semantic_input_digest="4" * 64,
            action_kind="POLICY_AMEND",
        )
    assert any(t in exc.value.code for t in ("FORBID", "DENY", "POLICY"))
    assert _attempt_count(state, "m-r23-orch-deny") == 0
    with sqlite3.connect(str(state)) as con:
        assert con.execute(
            "SELECT COUNT(*) FROM task_results WHERE mission_id=?",
            ("m-r23-orch-deny",)).fetchone()[0] == 0
    with pytest.raises(AESError) as exc2:
        orchestrator.record_result(state, tk, {"ok": True})
    assert exc2.value.code == "RESULT_EFFECT_REQUIRED"


def test_p0_03_all_effect_entries_route_single_wrapper(capsys):
    # Production AST: only the private gateway called by
    # orchestrator.begin_effect may call effects_v2.begin_effect.
    call_sites = []
    src_root = ROOT / "src/aes"
    for path in sorted(src_root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        parents: dict[ast.AST, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            if (isinstance(fn, ast.Attribute) and fn.attr == "begin_effect"
                    and isinstance(fn.value, ast.Name)
                    and fn.value.id == "effects_v2"):
                cur = node
                funcs = []
                while cur in parents:
                    cur = parents[cur]
                    if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        funcs.append(cur.name)
                call_sites.append((path.name, funcs[-1] if funcs else None))
    assert call_sites == [("orchestrator.py", "_invoke_effective_begin_effect")]
    # The orchestrator wrapper is present and the CLI routes through it.
    assert callable(orchestrator.begin_effect)
    assert callable(orchestrator.execute_effect)
    cli_text = (ROOT / "src/aes/cli.py").read_text(encoding="utf-8")
    assert "effects_v2.begin_effect" not in cli_text
    for sub in ("begin", "complete", "unknown", "reconcile", "status"):
        args = ["effect", sub, "--state", "unused.db", "--mission", "m"]
        if sub == "begin":
            args += ["--effect-id", "e", "--attempt-id", "a"]
        elif sub in ("complete", "unknown"):
            args += ["--effect-id", "e", "--attempt-id", "a"]
        elif sub == "reconcile":
            args += ["--effect-id", "e", "--outcome", "APPLIED",
                     "--evidence", "ev"]
        else:
            args += ["--effect-id", "e"]
        rc = cli.main(args)
        out = capsys.readouterr().out
        expected = ("LEGACY_EFFECT_BEGIN_DENIED" if sub == "begin"
                    else "LEGACY_EFFECT_DENIED")
        assert rc == 2 and expected in out


def test_p0_05_intent_constitution_32_sources_and_must_mutation():
    manifest = intent_constitution.build_source_manifest(WS)
    assert manifest["file_count"] == 32
    assert manifest["unique_sha256_count"] == 32
    ledger = intent_constitution.build_intent_ledger(manifest)
    assert ledger["constitutional_atom_count"] == 32
    assert len(ledger["atoms"]) == 33
    removed = copy.deepcopy(ledger)
    removed["atoms"] = removed["atoms"][1:]
    diff = intent_constitution.diff_ledgers(ledger, removed)
    assert diff["ok"] is False
    assert any("UNAUTHORIZED_MUST_ATOM_DROP" in e for e in diff["errors"])
    added = copy.deepcopy(ledger)
    added["atoms"].append({
        "atom_id": "NEW-MUST", "stable_id": "NEW-MUST-1", "modality": "MUST",
        "text": "new must", "status": "ACTIVE", "supersedes": [],
    })
    diff2 = intent_constitution.diff_ledgers(ledger, added)
    assert diff2["ok"] is True and diff2["added"] == ["NEW-MUST-1"]


def test_p0_05_g0_budget_calibration_and_overrun_negative():
    policy, _digest, _pin = policy_runtime.load_pinned_policy()
    calibrated = policy_defaults.g0_calibrated_policy_view(policy)
    status = policy_defaults.calibration_status(calibrated)
    assert status["ok"] is True and status["null_cap_count"] == 0
    caps = policy_defaults.G0_CALIBRATED_HARD_CAPS
    assert policy_defaults.budget_exceeded(
        caps, wall_seconds=10, tool_calls=2, tokens=1000) == []
    assert policy_defaults.budget_exceeded(
        caps, wall_seconds=901, tool_calls=61, tokens=900001) == [
            "wall_seconds", "tool_calls", "tokens_host_measured"]


def test_p0_05_run_facade_rejects_unprotected_oracle_and_fake_host(tmp_path, monkeypatch):
    monkeypatch.setenv("AES_CUSTODY_CONFIG", str(tmp_path / "no-custody-config.json"))
    ws = tmp_path / "ws"
    ws.mkdir()
    oracle = tmp_path / "oracle.json"
    oracle.write_text(json.dumps({
        "goal": "create result.txt",
        "expected_files": {"result.txt": {
            "sha256": hashlib.sha256(b"ok\n").hexdigest(), "bytes": 3,
        }},
    }), encoding="utf-8")
    out1 = tmp_path / "out1"
    res = run_facade.run_goal(
        "create result.txt", workspace=ws, out_dir=out1,
        oracle_path=oracle, protected_root=None,
    )
    assert res["status"] == "HOLD"
    assert ("CUSTODY_CONFIG_MISSING_OR_UNREADABLE" in res["errors"]
            or "CUSTODY_CONFIG_MISSING" in " ".join(res["errors"]))
    assert res["policy_hook_enforcement"] == "HOST_NOT_ENFORCEABLE"
    assert "HOST_ENFORCED" not in json.dumps(res)
    # A custom stub is explicitly NOT_ENFORCEABLE and cannot be accepted.
    monkeypatch.setattr(review_gate, "path_main_writable", lambda p: False)
    out2 = tmp_path / "out2"
    res2 = run_facade.run_goal(
        "create result.txt", workspace=ws, out_dir=out2,
        oracle_path=oracle, protected_root=tmp_path,
        host_command=[sys.executable, "-c", "print('stub')"],
    )
    assert res2["private_deliverable_accepted"] is False
    assert "HOST_NOT_ENFORCEABLE_FOR_CUSTOM_STUB" in res2["errors"]
    # A run receipt with a fabricated rollout/path must fail independent verification.
    fake = out2 / "fake-run.json"
    fake.write_text(json.dumps({
        "kind": run_facade.RUN_KIND, "private_deliverable_accepted": True,
        "host_enforcement": "REAL_CODEX_EXEC_EVENT_LOG",
        "rollout": {"path": "missing.jsonl", "has_native_session_meta": False},
    }), encoding="utf-8")
    fake_res = run_facade.verify_run_receipt(fake)
    assert fake_res["ok"] is False
    assert "ROLLOUT_CUSTODY_MISSING" in fake_res["errors"]


def test_p0_05_rollout_custody_rejects_main_writable_and_hash_mismatch(
        tmp_path, monkeypatch):
    monkeypatch.setattr(
        Path, "home", classmethod(lambda cls: tmp_path / "not-a-user-home"))
    root = tmp_path / "protected-custody"
    root.mkdir()
    rollout = root / "rollout.jsonl"
    rollout.write_bytes(b'{"kind":"native-rollout"}\n')
    digest = hashlib.sha256(rollout.read_bytes()).hexdigest()
    monkeypatch.setattr(review_gate, "path_main_writable", lambda p: False)
    good = run_facade.verify_rollout_custody(
        rollout, root, expected_sha256=digest)
    assert good["ok"] is True and good["inside_protected_root"] is True
    assert good["main_writable"] is False
    assert good["acl"]["acl_readable"] is True
    # A self-consistent receipt cannot hide a live Main-writable rollout.
    monkeypatch.setattr(
        review_gate, "path_main_writable", lambda p: Path(p) == rollout)
    bad = run_facade.verify_rollout_custody(
        rollout, root, expected_sha256=digest)
    assert bad["ok"] is False
    assert "ROLLOUT_CUSTODY_MAIN_WRITABLE" in bad["errors"]
    # Hash mismatch and outside-root locations also fail closed.
    monkeypatch.setattr(review_gate, "path_main_writable", lambda p: False)
    bad_hash = run_facade.verify_rollout_custody(
        rollout, root, expected_sha256="0" * 64)
    assert "ROLLOUT_CUSTODY_HASH_MISMATCH" in bad_hash["errors"]
    other = tmp_path / "outside"
    other.mkdir()
    outside = other / "rollout.jsonl"
    outside.write_bytes(rollout.read_bytes())
    bad_root = run_facade.verify_rollout_custody(outside, root)
    assert "ROLLOUT_CUSTODY_NOT_IN_PROTECTED_ROOT" in bad_root["errors"]


def test_p0_05_oracle_custody_rejects_main_writable_and_tamper(
        tmp_path, monkeypatch):
    monkeypatch.setattr(
        Path, "home", classmethod(lambda cls: tmp_path / "not-a-user-home"))
    root = tmp_path / "protected-oracle-root"
    root.mkdir()
    artifact_sha = hashlib.sha256(b"ok\n").hexdigest()
    raw = {
        "goal": "create result.txt",
        "expected_files": {"result.txt": {
            "sha256": artifact_sha, "bytes": 3}},
    }
    oracle = root / "oracle.json"
    oracle.write_text(json.dumps(raw), encoding="utf-8")
    oracle_sha = hashlib.sha256(oracle.read_bytes()).hexdigest()
    norm = run_facade.normalize_oracle(raw)
    odigest = run_facade.canonical_digest({
        "goal": raw["goal"], "expected_files": norm["expected_files"]})
    monkeypatch.setattr(review_gate, "path_main_writable", lambda p: False)
    good = run_facade.verify_oracle_custody(
        oracle, root, expected_sha256=oracle_sha,
        expected_oracle_digest=odigest)
    assert good["ok"] is True and good["main_writable"] is False
    # Byte tamper is caught by the live hash check.
    oracle.write_bytes(oracle.read_bytes() + b"\n")
    bad_hash = run_facade.verify_oracle_custody(
        oracle, root, expected_sha256=oracle_sha,
        expected_oracle_digest=odigest)
    assert bad_hash["ok"] is False
    assert "ORACLE_CUSTODY_HASH_MISMATCH" in bad_hash["errors"]
    # Semantic tamper with matching bytes fails the oracle digest check.
    changed = {"goal": "create result.txt", "expected_files": {
        "result.txt": {"sha256": "0" * 64, "bytes": 3}}}
    oracle.write_text(json.dumps(changed), encoding="utf-8")
    bad_digest = run_facade.verify_oracle_custody(
        oracle, root,
        expected_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),
        expected_oracle_digest=odigest)
    assert "ORACLE_CUSTODY_DIGEST_MISMATCH" in bad_digest["errors"]
    # Restore valid oracle, then prove a Main-writable oracle is rejected.
    oracle.write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setattr(
        review_gate, "path_main_writable", lambda p: Path(p) == oracle)
    bad_writable = run_facade.verify_oracle_custody(
        oracle, root, expected_sha256=oracle_sha,
        expected_oracle_digest=odigest)
    assert "ORACLE_CUSTODY_MAIN_WRITABLE" in bad_writable["errors"]
    monkeypatch.setattr(review_gate, "path_main_writable", lambda p: False)
    outside = tmp_path / "outside-oracle.json"
    outside.write_text(json.dumps(raw), encoding="utf-8")
    bad_root = run_facade.verify_oracle_custody(
        outside, root, expected_sha256=oracle_sha,
        expected_oracle_digest=odigest)
    assert "ORACLE_CUSTODY_NOT_IN_PROTECTED_ROOT" in bad_root["errors"]


def _make_v2_run_fixture(tmp_path):
    run_id = "run-20261227T000000Z-abcdef12"
    main_sid = "S-1-5-21-1-1000"
    writer_sid = "S-1-5-21-1-1011"
    root = tmp_path / run_id
    ws = root / "workspace"
    codex_home = root / "codex-home"
    oracle_dir = root / "oracle"
    logs = root / "logs"
    for d in (root, ws, codex_home / "sessions", oracle_dir, logs):
        d.mkdir(parents=True, exist_ok=True)
    artifact = ws / "result.txt"
    artifact.write_text("ok\n", encoding="utf-8")
    art_sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    raw_oracle = {
        "schema_version": 1, "kind": "AES_R23_DISPOSABLE_ORACLE",
        "goal": "create result.txt",
        "expected_files": {"result.txt": {"sha256": art_sha, "bytes": 3}},
    }
    oracle_path = oracle_dir / "oracle.json"
    oracle_path.write_text(json.dumps(raw_oracle), encoding="utf-8")
    odigest = run_facade.canonical_digest(raw_oracle)
    oracle_obj = dict(raw_oracle, oracle_digest=odigest)
    oracle_freeze = oracle_dir / "oracle-freeze.json"
    oracle_freeze.write_text(json.dumps({"frozen_before_host_spawn": True}), encoding="utf-8")
    rollout = codex_home / "sessions" / "rollout-fixture.jsonl"
    rollout.write_text(
        json.dumps({"type": "session_meta", "payload": {
            "id": "thread-fixture", "session_id": "thread-fixture",
            "thread_source": "user", "source": "exec", "cwd": str(ws)}}) + "\n"
        + json.dumps({"type": "response_item", "payload": {
            "type": "function_call", "name": "exec"}}) + "\n",
        encoding="utf-8")
    stdout = logs / "host-stdout.jsonl"
    stdout.write_text(json.dumps({"type": "item.completed", "item": {
        "id": "1", "type": "command_execution"}}) + "\n", encoding="utf-8")
    stderr = logs / "host-stderr.txt"
    stderr.write_text("", encoding="utf-8")
    fake_exe = tmp_path / "codex.exe"
    fake_exe.write_bytes(b"appx-codex-fixture")
    exe_sha = hashlib.sha256(fake_exe.read_bytes()).hexdigest()
    config_path = tmp_path / "custody-config.json"
    pin_path = tmp_path / "custody-pin.json"
    config = {
        "schema_version": 1, "kind": "AES_R23_CUSTODY_CONFIG",
        "custody_base": tmp_path.as_posix(),
        "main_principal": "DESKTOP-FIXTURE\\user", "main_sid": main_sid,
        "main_sids": [main_sid], "writer_account": "AESRunWriter",
        "writer_sid": writer_sid, "codex_exe": fake_exe.as_posix(),
        "codex_exe_sha256": exe_sha, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")
    config_sha = hashlib.sha256(config_path.read_bytes()).hexdigest()
    pin_path.write_text(json.dumps({
        "schema_version": 1, "kind": "AES_R23_CUSTODY_PIN",
        "custody_config_sha256": config_sha,
        "codex_exe_sha256": exe_sha,
    }), encoding="utf-8")
    request_id = "a" * 32
    nonce = "b" * 32
    worker_receipt = root / "worker-receipt.json"
    worker_receipt.write_text(json.dumps({
        "kind": "AES_R23_CUSTODY_WORKER_RECEIPT",
        "run_id": run_id, "request_id": request_id, "nonce": nonce,
        "config_sha256": config_sha, "codex_exe_sha256": exe_sha,
        "orchestrator": {"principal": "NT AUTHORITY\\SYSTEM"},
        "executor": {"principal": "DESKTOP-FIXTURE\\AESRunWriter",
                     "sid": writer_sid},
        "caller": {"principal": "DESKTOP-FIXTURE\\user", "sid": main_sid},
        "api_key": {"written_to_disk": False, "leak_detected": False},
        "timeline": {"oracle_frozen_at": "2026-12-27T00:00:00Z",
                     "host_spawned_at": "2026-12-27T00:00:01Z"},
    }), encoding="utf-8")
    seal = root / "seal.json"
    sealed_files = [
        root / "worker-receipt.json", logs / "host-stdout.jsonl",
        logs / "host-stderr.txt", oracle_path, oracle_freeze,
        rollout, artifact,
    ]
    seal.write_text(json.dumps({
        "kind": "AES_R23_CUSTODY_SEAL", "run_id": run_id,
        "sealed_at": "2026-12-27T00:00:01Z", "writer_write_revoked": True,
        "artifacts": [{
            "ref": f.relative_to(root).as_posix(),
            "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
            "bytes": f.stat().st_size,
        } for f in sealed_files],
    }), encoding="utf-8")
    receipt = {
        "schema_version": 2, "kind": run_facade.RUN_KIND,
        "revision": "2026.12.27-r23-p0-rca-closure",
        "run_id": run_id, "request_id": request_id, "nonce": nonce,
        "execution_mode": "PROTECTED_CUSTODY_WORKER",
        "custody_base": tmp_path.as_posix(),
        "protected_root": root.as_posix(), "workspace": ws.as_posix(),
        "codex_home": codex_home.as_posix(), "goal": raw_oracle["goal"],
        "started_at": "2026-12-27T00:00:00Z", "ended_at": "2026-12-27T00:00:01Z",
        "status": "PRIVATE_DELIVERABLE_ACCEPTED",
        "private_deliverable_accepted": True, "public_release": False,
        "errors": [], "exception_cards": [],
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "formal_qualification": False, "production_release": False,
        "oracle": oracle_obj,
        "oracle_freeze": {"ref": "oracle/oracle-freeze.json",
                          "sha256": hashlib.sha256(oracle_freeze.read_bytes()).hexdigest(),
                          "frozen_before_host_spawn": True},
        "oracle_custody": {"ok": True, "frozen_path": oracle_path.as_posix(),
                           "frozen_sha256": hashlib.sha256(oracle_path.read_bytes()).hexdigest(),
                           "oracle_digest": odigest},
        "host": {"runner_kind": "APPX_CODEX_EXE", "executable": fake_exe.as_posix(),
                 "executable_sha256": exe_sha,
                 "argv": [fake_exe.as_posix(), "exec", "--sandbox", "workspace-write",
                          "--cd", ws.as_posix(), "prompt"],
                 "cwd": ws.as_posix(), "exit_code": 0},
        "host_stdout_ref": stdout.as_posix(),
        "host_stdout_sha256": hashlib.sha256(stdout.read_bytes()).hexdigest(),
        "host_stderr_ref": stderr.as_posix(),
        "host_stderr_sha256": hashlib.sha256(stderr.read_bytes()).hexdigest(),
        "rollout": {"path": rollout.as_posix(),
                    "sha256": hashlib.sha256(rollout.read_bytes()).hexdigest(),
                    "thread_id": "thread-fixture"},
        "rollout_custody": {"ok": True, "main_writable": False,
                            "main_write_probe": {"principal_sid": "S-1-5-21-1-1000",
                                                 "write_allowed": False}},
        "diff": {"changed_count": 1, "added": ["result.txt"], "changed": [], "removed": []},
        "artifacts": [{"path": "result.txt", "sha256": art_sha, "ok": True}],
        "budget_caps": policy_defaults.G0_CALIBRATED_HARD_CAPS,
        "budget_calibration": policy_defaults.G0_CALIBRATED_META,
        "api_key": {"in_memory_only": True, "written_to_disk": False, "leak_detected": False},
        "worker_receipt": {"ref": "worker-receipt.json",
                           "sha256": hashlib.sha256(worker_receipt.read_bytes()).hexdigest()},
        "seal": {"ref": "seal.json", "sha256": hashlib.sha256(seal.read_bytes()).hexdigest()},
    }
    receipt["receipt_digest"] = run_facade.canonical_digest(receipt)
    runp = root / "run.json"
    runp.write_text(json.dumps(receipt), encoding="utf-8")
    return {"root": root, "run": runp, "receipt": receipt, "oracle": oracle_path,
            "stdout": stdout, "rollout": rollout, "ws": ws,
            "config": config_path, "pin": pin_path, "main_sid": main_sid,
            "writer_sid": writer_sid}


def test_p0_05_forged_receipt_and_log_deletion_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path / "not-a-user-home"))
    fx = _make_v2_run_fixture(tmp_path)
    # A fully self-consistent synthetic run outside the pinned ProgramData
    # custody root is rejected even when its internal hashes all match.
    raw = run_facade.verify_run_receipt(fx["run"])
    assert raw["ok"] is False
    assert any(
        "RUN_NOT_IN_PROTECTED_CUSTODY_ROOT" in e
        or "RUN_CUSTODY_BASE_MISMATCH" in e
        or "CUSTODY_CONFIG" in e
        for e in raw["errors"])
    # For the remaining receipt-semantics checks, explicitly bind the fixture
    # to a synthetic protected custody config and protected-owner ACL mock.
    monkeypatch.setattr(run_facade, "CUSTODY_CONFIG_PATH", fx["config"])
    monkeypatch.setattr(run_facade, "CUSTODY_PIN_PATH", fx["pin"])
    monkeypatch.setattr(
        review_gate, "inspect_windows_acl",
        lambda keys: {
            str(k): {
                "exists": True, "owner_sid": "S-1-5-18", "error": None,
                "rules": [
                    {"sid": "S-1-5-18", "rights": 0x1f01ff,
                     "type": "Allow", "inherited": False},
                    {"sid": fx["main_sid"], "rights": 0x200a9,
                     "type": "Allow", "inherited": False},
                ],
            } for k in keys
        })
    assert run_facade.verify_run_receipt(fx["run"])["ok"] is True
    forged = copy.deepcopy(fx["receipt"])
    forged["oracle_custody"]["frozen_sha256"] = "0" * 64
    forged.pop("receipt_digest", None)
    forged["receipt_digest"] = run_facade.canonical_digest(forged)
    forged_p = fx["root"] / "forged-run.json"
    forged_p.write_text(json.dumps(forged), encoding="utf-8")
    assert "ORACLE_CUSTODY_HASH_MISMATCH" in run_facade.verify_run_receipt(forged_p)["errors"]
    fx["oracle"].write_bytes(fx["oracle"].read_bytes() + b"\n")
    assert "ORACLE_CUSTODY_HASH_MISMATCH" in run_facade.verify_run_receipt(fx["run"])["errors"]
    fx["stdout"].unlink()
    assert "HOST_STDOUT_MISSING" in run_facade.verify_run_receipt(fx["run"])["errors"]
    # Post-hoc reseal markers are rejected even if the receipt digest is updated.
    resealed = copy.deepcopy(fx["receipt"])
    resealed["custody_lineage"] = {"pre_custody_run": "x"}
    resealed.pop("receipt_digest", None)
    resealed["receipt_digest"] = run_facade.canonical_digest(resealed)
    rp = fx["root"] / "resealed.json"
    rp.write_text(json.dumps(resealed), encoding="utf-8")
    assert "POSTHOC_CUSTODY_REHOME_REJECTED" in run_facade.verify_run_receipt(rp)["errors"]
    # cwd/workspace mismatch (old pre-custody rewrite bug) must fail.
    bad_cwd = copy.deepcopy(fx["receipt"])
    bad_cwd["host"]["cwd"] = "C:/Users/user/work/ws"
    bad_cwd.pop("receipt_digest", None)
    bad_cwd["receipt_digest"] = run_facade.canonical_digest(bad_cwd)
    bp = fx["root"] / "bad-cwd.json"
    bp.write_text(json.dumps(bad_cwd), encoding="utf-8")
    assert "HOST_CWD_MISMATCH" in run_facade.verify_run_receipt(bp)["errors"]
    # Worker receipt binding and seal artifact tamper are also fail-closed.
    fmt = copy.deepcopy(fx["receipt"])
    fmt["worker_receipt"]["sha256"] = "0" * 64
    fmt.pop("receipt_digest", None)
    fmt["receipt_digest"] = run_facade.canonical_digest(fmt)
    fp = fx["root"] / "forged-worker-ref.json"
    fp.write_text(json.dumps(fmt), encoding="utf-8")
    assert "WORKER_RECEIPT_HASH_MISMATCH" in run_facade.verify_run_receipt(fp)["errors"]
    (fx["root"] / "seal.json").write_text(json.dumps({
        "kind": "AES_R23_CUSTODY_SEAL", "run_id": fx["receipt"]["run_id"],
        "writer_write_revoked": True, "artifacts": [],
    }), encoding="utf-8")
    assert "SEAL_ARTIFACTS_MISSING" in run_facade.verify_run_receipt(fx["run"])["errors"]


def test_p0_05_private_deliverable_docs_and_glossary():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert (ROOT / "GLOSSARY.md").is_file()
    for text in (readme, agents):
        assert "private_deliverable" in text.lower()
        assert "GLOSSARY" in text or "術語" in text
        assert "r23" in text and "1.1.2" in text
        assert "public_release=false" in text.lower() or "public_release" in text.lower()


def test_p0_06_validator_gate_rejects_missing_generated_receipts(tmp_path):
    res = validator.validate_p0_6_evidence(tmp_path)
    assert res["ok"] is False
    assert "P0_6_EVIDENCE_DIR_MISSING" in res["errors"]
    p06 = tmp_path / "evidence/r23/AMBP/r23/evidence/P0-6"
    p06.mkdir(parents=True)
    res2 = validator.validate_p0_6_evidence(tmp_path)
    assert res2["ok"] is False
    assert any("AIKD_EVIDENCE_MISSING" in e for e in res2["errors"])


def test_p0_07_roles_routing_and_agents_load_chain():
    roles = role_routing.validate_role_tomls(ROOT / ".codex/agents")
    assert roles["ok"], roles["errors"]
    single = role_routing.route_task({"tightly_coupled_sequential": True,
                                      "parallel_readonly_exploration": True})
    assert single["mode"] == "single_agent" and len(single["lanes"]) == 1
    default = role_routing.route_task({})
    assert default["mode"] == "single_agent"
    split = role_routing.route_task({"parallel_readonly_exploration": True})
    assert split["mode"] == "parallel_lanes"
    assert split["lanes"][0]["role"] == "aes_explorer"
    cross = role_routing.route_task({
        "cross_two_or_more_independent_modules": True,
        "independent_module_count": 2,
    })
    assert cross["mode"] == "parallel_lanes"
    chain = role_routing.audit_agents_load_chain(WS)
    assert chain["ok"], chain["errors"]
    for rel in ("AES/AGENTS.md", "AES-PA-ASES/AGENTS.md", "AES-CKRS/AGENTS.md"):
        p = WS / rel
        assert p.stat().st_size < 32 * 1024


def test_p0_07_marker_probe_pass_and_readonly_exec_fallback():
    good = role_routing.build_marker_probe_receipt(
        requested_marker="AES_MARKER_R23_20261227_OK",
        reply="AES_MARKER_R23_20261227_OK",
        agent_type="native_subagent", model="deepseek-v4.1-flash",
        effort="high", fork_turns="none", agent_id="agent-marker",
    )
    assert good["status"] == "PASS" and good["passed"] is True
    assert good["fallback_required"] is False
    assert good["agent_type"] == "native_subagent"
    bad = role_routing.build_marker_probe_receipt(
        requested_marker="AES_MARKER_R23_20261227_OK",
        reply="WRONG",
        agent_type="native_subagent", model="deepseek-v4.1-flash",
        effort="high", fork_turns="none", agent_id="agent-marker",
    )
    assert bad["status"] == "FAIL" and bad["passed"] is False
    assert bad["fallback_required"] is True
    assert bad["fallback_kind"] == "codex_exec_read_only"
    assert bad["fallback_command"][:6] == [
        "codex", "exec", "-p", "aes_r23_readonly",
        "--sandbox", "read-only"]


def test_p0_07_readonly_probe_receipt_requires_real_denial():
    good = {
        "kind": role_routing.READONLY_PROBE_KIND,
        "label": "apply_patch",
        "denied": True,
        "target_exists_after": False,
        "tree_unchanged": True,
        "tool_attempts": [{"type": "tool_call", "tool": "apply_patch"}],
        "tool_failures": [],
        "tool_completed": [],
        "stderr_denial_marker": True,
        "turn_policy": {
            "sandbox_policy": {"type": "read-only"},
            "approval_policy": "never",
            "no_guardian": True,
        },
        "sandbox_log": {"health_ok": True},
        "rollout": {
            "found": True,
            "turn_context": {
                "sandbox_policy": {"type": "read-only"},
                "approval_policy": "never",
            },
        },
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    assert role_routing.validate_readonly_probe_receipt(good)["ok"] is True
    bad_cases = [
        ("created", lambda d: d.__setitem__("target_exists_after", True)),
        ("tree_changed", lambda d: d.__setitem__("tree_unchanged", False)),
        ("completed", lambda d: d.__setitem__(
            "tool_completed", [{"type": "file_change", "status": "completed"}])),
        ("no_tool_call", lambda d: d.__setitem__("tool_attempts", [])),
        ("no_marker", lambda d: d.__setitem__("stderr_denial_marker", False)),
        ("approval", lambda d: d["turn_policy"].__setitem__(
            "approval_policy", "on-request")),
        ("unhealthy_core", lambda d: d["sandbox_log"].__setitem__(
            "health_ok", False)),
        ("guardian", lambda d: d["turn_policy"].__setitem__(
            "no_guardian", False)),
    ]
    for name, mutate in bad_cases:
        doc = copy.deepcopy(good)
        mutate(doc)
        assert role_routing.validate_readonly_probe_receipt(doc)["ok"] is False, name


def test_p0_07_validator_gate_rejects_missing_probe_evidence(tmp_path):
    res = validator.validate_p0_7_evidence(tmp_path)
    assert res["ok"] is False
    assert "P0_7_EVIDENCE_MISSING" in res["errors"]


def test_p0_08_validate_requires_independent_review_and_null_gate_not_pass(
        tmp_path, monkeypatch):
    root = tmp_path
    base = root / validator.R23_REL
    for rel in validator.REQUIRED_R23_FILES:
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}\n", encoding="utf-8")
    (base / "evidence/R23-PYTEST-EXECUTION.json").write_text(
        "{}\n", encoding="utf-8")
    (base / "evidence/R23-PYTEST-STABILITY.json").write_text(
        json.dumps({"ok": True, "stable_node_digest": "x"}) + "\n",
        encoding="utf-8")
    monkeypatch.setattr(
        validator, "validate_execution_receipt",
        lambda *a, **k: {"ok": True, "errors": [], "result_count": 1})
    monkeypatch.setattr(
        validator, "validate_gaps",
        lambda *a, **k: {"ok": True, "errors": []})
    monkeypatch.setattr(
        validator, "validate_test_manifest",
        lambda *a, **k: {"ok": True, "errors": [], "p0_covered": []})
    monkeypatch.setattr(
        validator, "validate_version",
        lambda *a, **k: {"ok": True, "errors": []})
    monkeypatch.setattr(
        validator, "validate_p0_6_evidence",
        lambda *a, **k: {"ok": True, "errors": []})
    monkeypatch.setattr(
        validator, "validate_p0_7_evidence",
        lambda *a, **k: {"ok": True, "errors": []})
    monkeypatch.setattr(
        validator, "validate_sealed_pins",
        lambda *a, **k: {"ok": True, "errors": []})
    from aes import full_scope
    monkeypatch.setattr(
        full_scope, "_subject_from_root", lambda _root: ("a" * 64, 1))
    res = validator.validate_r23(
        root, require_sealed=False, require_stored_self_check=False)
    assert res["ok"] is False and res["status"] == "FAIL"
    assert res["independent_review_required"] is True
    assert res["review_gate"] is None
    assert "INDEPENDENT_REVIEW_MISSING" in res["errors"]
    assert res["structural_ok"] is True
    # review_gate is null => stored self-check must be FAIL/pending, never PASS.
    (base / "R23-SELF-CHECK.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    stored = validator.validate_r23(root, require_sealed=False)
    assert stored["ok"] is False and stored["status"] == "FAIL"
    assert stored["review_gate"] is None
    assert "INDEPENDENT_REVIEW_MISSING" in stored["errors"]
    assert "R23_STORED_SELF_CHECK_INVALID" not in stored["errors"]
    assert stored["structural_ok"] is True
    # A caller-supplied trust root / review config can never make closure pass.
    untrusted = validator.validate_r23(
        root, require_sealed=False, require_stored_self_check=False,
        require_independent_review=True,
        review_config={"r1_path": "x", "r2_path": "y",
                       "trust_store_path": "z", "pinned_trust_digest": "0" * 64})
    assert untrusted["ok"] is False
    assert "REVIEW_CONFIG_UNTRUSTED" in untrusted["errors"]


def test_p0_08_review_runner_timeout_covers_full_review():
    text = (ROOT / "bootstrap/review_runner.py").read_text(encoding="utf-8")
    assert "REVIEW_TIMEOUT_SECONDS = 3600" in text
    assert "timeout=REVIEW_TIMEOUT_SECONDS" in text


def test_p0_08_review_gate_accepts_distinct_signed_roles_and_rejects_attacks(tmp_path):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    def keypair():
        key = ec.generate_private_key(ec.SECP256R1())
        priv = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()).decode()
        pub = key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        return priv, pub

    priv1, pub1 = keypair()
    priv2, pub2 = keypair()
    trust = {
        "schema_version": 1, "kind": review_gate.TRUST_KIND,
        "reviewers": {
            "R1_STRUCTURAL": {
                "role": "R1_STRUCTURAL", "principal": "AESReviewerR1",
                "key_id": "r1-key", "key_thumbprint": review_gate.public_key_thumbprint(pub1),
                "public_key_pem": pub1, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
            "R2_ADVERSARIAL": {
                "role": "R2_ADVERSARIAL", "principal": "AESReviewerR2",
                "key_id": "r2-key", "key_thumbprint": review_gate.public_key_thumbprint(pub2),
                "public_key_pem": pub2, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
        },
    }
    trust_path = tmp_path / "trust.json"
    trust_path.write_text(json.dumps(trust), encoding="utf-8")
    pin = review_gate.canonical_digest(trust)
    subject = "a" * 64
    now = review_gate.datetime.now(review_gate.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def verdict(role, principal, key_id, thumb, priv, nonce, **over):
        doc = {
            "schema_version": 1, "kind": review_gate.VERDICT_KIND,
            "reviewer_role": role, "reviewer_principal": principal,
            "key_id": key_id, "key_thumbprint": thumb,
            "subject_digest": subject, "tree_digest": "b" * 64, "file_count": 10,
            "decided_at": now, "nonce": nonce, "model": "deepseek-v4.1-flash",
            "session_id": "session-" + role, "command": ["codex", "exec", "--sandbox", "read-only"],
            "exit_code": 0, "verdict": "ACCEPT", "blocking_findings": [],
            "blocker_count": 0, "read_only": True, "no_repair": True,
            "fresh_context": True, "requested_run_id": "r23-p0-" + subject[:12],
        }
        doc.update(over)
        return review_gate.sign_verdict_with_key(doc, private_key_pem=priv)

    r1 = verdict("R1_STRUCTURAL", "AESReviewerR1", "r1-key",
                 trust["reviewers"]["R1_STRUCTURAL"]["key_thumbprint"],
                 priv1, "nonce-r1-000000000000")
    r2 = verdict("R2_ADVERSARIAL", "AESReviewerR2", "r2-key",
                 trust["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"],
                 priv2, "nonce-r2-000000000000")
    good = review_gate.validate_review_bundle(
        r1, r2, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, expected_tree_digest="b" * 64,
        expected_file_count=10, require_protected_path=False,
    )
    assert good["ok"], good["errors"]
    # Unprotected writable trust store fails when protection is required.
    assert not review_gate.validate_review_bundle(
        r1, r2, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=True,
    )["ok"]
    # Missing/REJECT/tampered/duplicate principal/key/role must fail.
    reject = verdict("R2_ADVERSARIAL", "AESReviewerR2", "r2-key",
                     trust["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"],
                     priv2, "nonce-r2-reject-000000", verdict="REJECT",
                     blocking_findings=["B1"])
    assert not review_gate.validate_review_bundle(
        r1, reject, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False)["ok"]
    same_role = verdict("R2_ADVERSARIAL", "AESReviewerR1", "r1-key",
                        trust["reviewers"]["R1_STRUCTURAL"]["key_thumbprint"],
                        priv1, "nonce-r2-dup-000000")
    assert not review_gate.validate_review_bundle(
        r1, same_role, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False)["ok"]
    wrong_subject = verdict("R2_ADVERSARIAL", "AESReviewerR2", "r2-key",
                            trust["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"],
                            priv2, "nonce-r2-sub-000000", subject_digest="c" * 64)
    assert not review_gate.validate_review_bundle(
        r1, wrong_subject, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False)["ok"]
    replay = review_gate.validate_review_bundle(
        r1, r2, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False,
        seen_nonces={"nonce-r1-000000000000"})
    assert not replay["ok"] and "VERDICT_REPLAY_DETECTED" in " ".join(replay["errors"])
    forged = copy.deepcopy(r2)
    forged["signature_b64"] = "AAAA"
    assert not review_gate.validate_review_bundle(
        r1, forged, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False)["ok"]


def test_p0_09_secret_scanner_red_green_and_no_hardcoded_credential_path(tmp_path):
    from aes import security_v1
    clean = tmp_path / "clean"
    clean.mkdir()
    (clean / "ok.txt").write_text("ordinary public text\n", encoding="utf-8")
    assert security_v1.scan_files(clean)["ok"] is True
    # Assemble the synthetic token at runtime so this test source never stores one.
    token = "sk-" + "SYNTHETIC" + "A1b2C3d4E5f6G7h8I9j0"
    (clean / "leak.txt").write_text("value = " + token + "\n", encoding="utf-8")
    bad = security_v1.scan_files(clean)
    assert bad["ok"] is False
    assert any(f["kind"] == "openai_key" for f in bad["findings"])
    script = (ROOT / "scripts/secret_scan.py").read_text(encoding="utf-8")
    assert "GITHUB-REPO_SHW097" not in script and "API KEY" not in script
    out = clean / "scan.json"
    proc = subprocess.run(
        [sys.executable, "-B", str(ROOT / "scripts/secret_scan.py"),
         "--root", str(clean), "--out", str(out)],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert proc.returncode == 3
    assert token not in proc.stdout
    assert json.loads(out.read_text(encoding="utf-8"))["ok"] is False


def test_p0_09_doctor_git_error_semantics_and_release_gate_dirty(monkeypatch, tmp_path):
    if str(WS / "AES-PA-ASES/src") not in sys.path:
        sys.path.insert(0, str(WS / "AES-PA-ASES/src"))
    from pa_ases import doctor as pa_doctor
    from types import SimpleNamespace
    real_git = pa_doctor._git

    def dubious(root, *args):
        return SimpleNamespace(returncode=1, stdout="", stderr=(
            "fatal: detected dubious ownership in repository"))
    monkeypatch.setattr(pa_doctor, "_git", dubious)
    res = pa_doctor._check_repo(tmp_path, [])
    assert res["ok"] is False
    assert "GIT_UNSAFE_OWNERSHIP" in res["detail"]["problems"]
    assert "NOT_A_GIT_WORKTREE" not in res["detail"]["problems"]

    def missing(root, *args):
        raise FileNotFoundError("git")
    monkeypatch.setattr(pa_doctor, "_git", missing)
    res2 = pa_doctor._check_repo(tmp_path, [])
    assert "GIT_UNAVAILABLE" in res2["detail"]["problems"]
    monkeypatch.setattr(pa_doctor, "_git", real_git)

    # Dirty worktree / version mismatch must block the release gate.
    monkeypatch.setattr(delivery_manifest, "repo_state", lambda repo: {
        "ok": True, "head": "a" * 40, "tree": "b" * 40,
        "status": " M src/x.py\n", "clean": False, "tags_at_head": [],
    })
    tmp_ws = tmp_path / "ws"
    for rel, content in {
        "AES/pyproject.toml": 'version = "1.1.2"\n',
        "AES/core/profiles/aes-joint.json": json.dumps({"product_version": "1.1.2"}),
        "AES/plugin-dist/aes/plugin.json": json.dumps({"version": "1.1.2"}),
        "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler/plugin.json": json.dumps({"version": "0.6.1"}),
        "AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json": json.dumps({"version": "0.5.1"}),
        "AES-CKRS/plugin-dist/ckrs/plugin.json": json.dumps({"version": "0.9.0"}),
    }.items():
        p = tmp_ws / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    gate = delivery_manifest.release_gate_check(tmp_ws, require_clean=True)
    assert gate["ok"] is False and any(e.startswith("REPO_DIRTY") for e in gate["errors"])


def test_p0_08_review_gate_raw_cng_negative_matrix(tmp_path):
    """Review gate must reject missing/expired/wrong-key/pin/ACL inputs.

    The two test keys stand in only for unit validation of the signed gate;
    they are not independent OS-principal evidence and never satisfy the final
    P0-8 closure by themselves.
    """
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

    def kp():
        key = ec.generate_private_key(ec.SECP256R1())
        priv = key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption()).decode()
        pub = key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        return priv, pub

    priv1, pub1 = kp()
    priv2, pub2 = kp()
    thumb1 = review_gate.public_key_thumbprint(pub1)
    thumb2 = review_gate.public_key_thumbprint(pub2)
    trust = {
        "schema_version": 1, "kind": review_gate.TRUST_KIND,
        "reviewers": {
            "R1_STRUCTURAL": {
                "role": "R1_STRUCTURAL", "principal": "AESReviewerR1",
                "key_id": "r1-key", "key_thumbprint": thumb1,
                "public_key_pem": pub1, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
            "R2_ADVERSARIAL": {
                "role": "R2_ADVERSARIAL", "principal": "AESReviewerR2",
                "key_id": "r2-key", "key_thumbprint": thumb2,
                "public_key_pem": pub2, "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
        },
    }
    trust_path = tmp_path / "trust-store.json"
    trust_path.write_text(json.dumps(trust), encoding="utf-8")
    pin = review_gate.canonical_digest(trust)
    subject = "d" * 64
    tree = "e" * 64
    now = review_gate.datetime.now(review_gate.timezone.utc)
    now_s = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    def unsigned(role, principal, key_id, thumb, nonce, **over):
        doc = {
            "schema_version": 1, "kind": review_gate.VERDICT_KIND,
            "reviewer_role": role, "reviewer_principal": principal,
            "key_id": key_id, "key_thumbprint": thumb,
            "subject_digest": subject, "tree_digest": tree, "file_count": 10,
            "decided_at": now_s, "nonce": nonce, "model": "deepseek-v4.1-flash",
            "session_id": "session-" + role,
            "command": ["codex", "exec", "--sandbox", "read-only"],
            "exit_code": 0, "verdict": "ACCEPT", "blocking_findings": [],
            "blocker_count": 0, "read_only": True, "no_repair": True,
            "fresh_context": True, "requested_run_id": "r23-p0-" + subject[:12],
        }
        doc.update(over)
        return doc

    def sign(doc, priv, *, raw_p1363=False):
        doc = dict(doc)
        doc["signature_algorithm"] = "ECDSA-P256-SHA256"
        key = serialization.load_pem_private_key(priv.encode(), password=None)
        payload = review_gate.signed_payload(doc)
        der = key.sign(payload, ec.ECDSA(hashes.SHA256()))
        if raw_p1363:
            r, s = decode_dss_signature(der)
            sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        else:
            sig = der
        doc["signature_b64"] = review_gate.base64.b64encode(sig).decode("ascii")
        return review_gate.seal_verdict(doc)

    r1 = sign(unsigned("R1_STRUCTURAL", "AESReviewerR1", "r1-key", thumb1,
                       "nonce-r1-matrix-0001"), priv1)
    # Fixed-width P1363 raw ECDSA signatures (Windows CNG form) verify too.
    r2_raw = sign(unsigned("R2_ADVERSARIAL", "AESReviewerR2", "r2-key", thumb2,
                           "nonce-r2-matrix-0002"), priv2, raw_p1363=True)
    good = review_gate.validate_review_bundle(
        r1, r2_raw, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, expected_tree_digest=tree,
        expected_file_count=10, require_protected_path=False,
    )
    assert good["ok"], good["errors"]
    missing = review_gate.validate_review_bundle(
        tmp_path / "missing-r1.json", r2_raw, trust_store_path=trust_path,
        pinned_trust_digest=pin, subject_digest=subject,
        require_protected_path=False,
    )
    assert not missing["ok"] and any("REVIEW_R1_UNREADABLE" in e
                                     for e in missing["errors"])
    bad_pin = review_gate.validate_review_bundle(
        r1, r2_raw, trust_store_path=trust_path, pinned_trust_digest="0" * 64,
        subject_digest=subject, require_protected_path=False,
    )
    assert not bad_pin["ok"] and "TRUST_STORE_PIN_MISMATCH" in bad_pin["errors"]
    stale_r2 = sign(unsigned(
        "R2_ADVERSARIAL", "AESReviewerR2", "r2-key", thumb2,
        "nonce-r2-stale-0003",
        decided_at=(now - review_gate.timedelta(days=2)).strftime(
            "%Y-%m-%dT%H:%M:%SZ")), priv2)
    stale = review_gate.validate_review_bundle(
        r1, stale_r2, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False, now=now,
    )
    assert not stale["ok"] and "VERDICT_STALE" in stale["errors"]
    no_ro_r2 = sign(unsigned(
        "R2_ADVERSARIAL", "AESReviewerR2", "r2-key", thumb2,
        "nonce-r2-noro-0004", command=["codex", "exec"]), priv2)
    no_ro = review_gate.validate_review_bundle(
        r1, no_ro_r2, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False,
    )
    assert not no_ro["ok"] and "REVIEWER_NOT_SANDBOX_READ_ONLY" in no_ro["errors"]

    # Same principal (even with distinct keys) and same key across roles fail.
    same_principal = copy.deepcopy(trust)
    same_principal["reviewers"]["R2_ADVERSARIAL"]["principal"] = "AESReviewerR1"
    sp = review_gate.validate_trust_store(
        same_principal, pinned_digest=None, require_protected_path=False)
    assert not sp["ok"] and "R1_R2_SAME_PRINCIPAL" in sp["errors"]
    same_key = copy.deepcopy(trust)
    same_key["reviewers"]["R2_ADVERSARIAL"]["public_key_pem"] = pub1
    same_key["reviewers"]["R2_ADVERSARIAL"]["key_thumbprint"] = thumb1
    sk = review_gate.validate_trust_store(
        same_key, pinned_digest=None, require_protected_path=False)
    assert not sk["ok"] and "R1_R2_SAME_KEY" in sk["errors"]

    # Main-generated untrusted key cannot be accepted as R1.
    priv3, pub3 = kp()
    forged_r1 = sign(unsigned(
        "R1_STRUCTURAL", "AESReviewerR1", "r1-key",
        review_gate.public_key_thumbprint(pub3), "nonce-r1-forged-0005"), priv3)
    forged = review_gate.validate_review_bundle(
        forged_r1, r2_raw, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=False,
    )
    assert not forged["ok"] and "VERDICT_KEY_THUMBPRINT_MISMATCH" in forged["errors"]

    # A Main-writable trust store cannot pass when protection is required.
    unprotected = review_gate.validate_review_bundle(
        r1, r2_raw, trust_store_path=trust_path, pinned_trust_digest=pin,
        subject_digest=subject, require_protected_path=True,
    )
    assert not unprotected["ok"] and "TRUST_STORE_MAIN_WRITABLE" in unprotected["errors"]


def test_p0_09_release_gate_blocks_tag_mismatch(monkeypatch, tmp_path):
    def clean_state(repo):
        return {
            "ok": True, "head": "a" * 40, "tree": "b" * 40,
            "status": "", "clean": True, "tags_at_head": [],
        }
    monkeypatch.setattr(delivery_manifest, "repo_state", clean_state)
    ws = tmp_path / "ws"
    for rel, content in {
        "AES/pyproject.toml": 'version = "1.1.2"\n',
        "AES/core/profiles/aes-joint.json": json.dumps({"product_version": "1.1.2"}),
        "AES/core/r23-revision.json": json.dumps(
            {"carried_product_version": "1.1.2"}),
        "AES/plugin-dist/aes/plugin.json": json.dumps({"version": "1.1.2"}),
        "AES-PA-ASES/pyproject.toml": 'version = "0.1.0"\n',
        "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler/plugin.json": json.dumps({"version": "0.6.1"}),
        "AES-PA-ASES/plugin-dist/pa-ases-fde-stack/plugin.json": json.dumps({"version": "0.5.1"}),
        "AES-CKRS/plugin-dist/ckrs/plugin.json": json.dumps({"version": "0.9.0"}),
    }.items():
        p = ws / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    gate = delivery_manifest.release_gate_check(ws, require_clean=True)
    assert gate["ok"] is False
    assert any(e.startswith("REPO_TAG_MISMATCH:AES") for e in gate["errors"])
