"""End-to-end policy gate ↔ effects_v2.begin_effect integration (WP-PP-04)."""
from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path

import pytest

from aes import effects_v2, orchestrator, plan_registry
from aes.orchestration import AESError, probe_host, validate_goal_card
from aes.r21 import pa_gate_bridge, policy_engine, policy_runtime

ROOT = Path(__file__).resolve().parents[1]


def _goal(mission):
    return {
        "goal_id": "g-" + mission, "mission_id": mission,
        "objective": "effect gate integration", "constraints": ["TEST_ENV_ONLY"],
        "verification": ["pytest"], "stop_conditions": ["3 rounds"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:policy-effect", "source": "PORTABLE_GOAL",
    }


def _task(tid, lane, scope):
    return {
        "task_id": tid, "depends_on": [], "lane_id": lane,
        "write_scope": [scope], "expected": "done", "input_digest": "1" * 64,
        "acceptance_ref": "AC-AES-52", "rollback_ref": "git-revert",
    }


def _host():
    return probe_host([
        "goals__get_goal", "multi_agent_v1__spawn_agent",
        "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
        "multi_agent_v1__close_agent", "update_plan",
    ])


def _setup(tmp_path: Path, *, mission: str, task_scope: str, lane_scope: str):
    state = tmp_path / f"{mission}.db"
    gc = validate_goal_card(_goal(mission))
    imp = plan_registry.import_native_plan(state, mission, gc, {
        "plan_id": "p-" + mission, "goal_id": "g-" + mission,
        "change_reason": "initial",
        "tasks": [_task("t1", "lane-1", task_scope),
                  _task("t2", "lane-2", "src/b/file.py")],
    })
    lanes = [
        {"lane_id": "lane-1", "role": "implementer", "write_scope": [lane_scope],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-1",
         "base_commit": "a" * 40},
        {"lane_id": "lane-2", "role": "implementer", "write_scope": ["src/b"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-2",
         "base_commit": "a" * 40},
    ]
    act = orchestrator.activate(
        state, mission, "M2", goal_binding=imp["goal_binding"],
        plan=imp["plan_revision"], lanes=lanes, host_receipt=_host(),
    )
    ticket = orchestrator.issue_ticket(state, mission, act["activation"])
    granted = orchestrator.issue_grant(state, ticket["ticket"])
    return state, gc, ticket, granted


def _attempt_count(state: Path, mission: str) -> int:
    con = sqlite3.connect(str(state))
    try:
        return con.execute("SELECT COUNT(*) FROM effect_attempts WHERE mission_id=?",
                           (mission,)).fetchone()[0]
    finally:
        con.close()


def _effect_kwargs(mission, gc, ticket, granted, target):
    return dict(
        mission_id=mission, scope=target, goal_digest=gc["canonical_digest"],
        logical_operation="write-file", target=target,
        semantic_input_digest="1" * 64, plan_revision=1, round_no=1,
        lane_id="lane-1", nonce=ticket["ticket"]["single_use_nonce"],
        grant_id=granted["grant"]["grant_id"], lease_id=granted["lease"]["lease_id"],
    )


def test_default_begin_effect_allows_and_records_after_real_policy_gate(tmp_path):
    state, gc, ticket, granted = _setup(
        tmp_path, mission="m-effect-allow",
        task_scope="src/a/file.py", lane_scope="src/a")
    res = effects_v2.begin_effect(state, **_effect_kwargs(
        "m-effect-allow", gc, ticket, granted, "src/a/file.py"))
    assert res["state"] == "IN_FLIGHT"
    assert _attempt_count(state, "m-effect-allow") == 1


def test_default_begin_effect_policy_forbid_is_zero_side_effect(tmp_path):
    state, gc, ticket, granted = _setup(
        tmp_path, mission="m-effect-deny",
        task_scope="core/policies/test.json", lane_scope="core/policies")
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, **_effect_kwargs(
            "m-effect-deny", gc, ticket, granted, "core/policies/test.json"))
    assert "POLICY" in exc.value.code or "FORBID" in exc.value.code or "DENY" in exc.value.code
    assert _attempt_count(state, "m-effect-deny") == 0


def test_default_policy_denial_does_not_create_state_file(tmp_path):
    state = tmp_path / "must-not-exist.db"
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(
            state,
            mission_id="m-no-db",
            scope="core/policies",
            goal_digest="a" * 64,
            logical_operation="write-file",
            target="core/policies/test.json",
            semantic_input_digest="b" * 64,
            plan_revision=1,
            round_no=1,
            lane_id="lane-1",
            nonce="nonce-no-db",
            grant_id="grant-placeholder",
            lease_id="lease-placeholder",
        )
    assert "POLICY" in exc.value.code or "FORBID" in exc.value.code or "DENY" in exc.value.code
    assert not state.exists()


def test_explicit_failing_verifier_denies_before_ledger_write(tmp_path):
    state, gc, ticket, granted = _setup(
        tmp_path, mission="m-effect-verifier",
        task_scope="src/a/file.py", lane_scope="src/a")
    called = []

    def deny(req):
        called.append(req)
        return {"ok": False, "outcome": "DENY_FORBID", "reason": "POLICY_TEST_DENY"}

    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, **_effect_kwargs(
            "m-effect-verifier", gc, ticket, granted, "src/a/file.py"),
            policy_verifier=deny)
    assert called and called[0]["mission_id"] == "m-effect-verifier"
    assert _attempt_count(state, "m-effect-verifier") == 0
    assert exc.value.code in ("POLICY_TEST_DENY", "DENY_FORBID")


def test_pa_bridge_accepts_real_aes_receipt_and_effect_request_shape(tmp_path):
    from aes.r21 import policy_engine

    receipt, digest = effects_v2._evaluate_effect_policy_receipt(
        mission_id="m-bridge", lane_id="lane-1",
        logical_operation="write-file", target="src/a/file.py",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
    )
    verifier = pa_gate_bridge.make_pre_effect_verifier(
        receipt=receipt,
        expected_policy_pack_digest=digest,
        expected_input_digest=receipt["input_digest"],
        require_ticket=False, require_grant=False,
    )
    ok = verifier({
        "mission_id": "m-bridge", "effect_id": "eff-1",
        "target": "src/a/file.py", "scope": "src/a",
        "plan_revision": 1, "round_no": 1, "lane_id": "lane-1",
    })
    assert ok["ok"] is True and ok["outcome"] == "ALLOW"
    assert ok["decision_id"] == receipt["decision_id"]
    assert ok["claim_ceiling"] == "TEST_ENV_ONLY"
    tampered = copy.deepcopy(receipt)
    tampered["verdict"] = "FORBID"
    bad = pa_gate_bridge.pre_effect_verify(
        mission_id="m-bridge", expected_policy_pack_digest=digest,
        expected_input_digest=receipt["input_digest"], effect_id="eff-1",
        receipt=tampered, require_ticket=False, require_grant=False,
    )
    assert bad["ok"] is False and bad["outcome"] == "DENY_FORBID"
    # PA validates the real AES receipt directly (including policy_digest alias,
    # seq=0 genesis, empty optional task/step ids).
    direct = pa_gate_bridge.evaluate_gate_phase(
        "effect", receipt=receipt, expected_policy_pack_digest=digest,
        expected_input_digest=receipt["input_digest"],
        expected_mission_id="m-bridge",
    )
    assert direct.outcome == "ALLOW"
    assert policy_engine.validate_receipt(receipt) == []


def test_policy_context_with_real_receipt_allows_effect(tmp_path):
    state, gc, ticket, granted = _setup(
        tmp_path, mission="m-effect-context",
        task_scope="src/a/file.py", lane_scope="src/a")
    receipt, digest = effects_v2._evaluate_effect_policy_receipt(
        mission_id="m-effect-context", lane_id="lane-1",
        logical_operation="write-file", target="src/a/file.py",
        evidence={"grant_valid": True, "rollback_path_recorded": True},
    )
    res = effects_v2.begin_effect(
        state, **_effect_kwargs(
            "m-effect-context", gc, ticket, granted, "src/a/file.py"),
        policy_context={
            "receipt": receipt,
            "expected_policy_pack_digest": digest,
            "expected_input_digest": receipt["input_digest"],
            "require_ticket": False, "require_grant": False,
        },
    )
    assert res["state"] == "IN_FLIGHT"
    assert _attempt_count(state, "m-effect-context") == 1
