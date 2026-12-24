"""U07 host-native raw export + M2/M3 activation gating (local structural, TEST_ENV_ONLY)."""
import json
import time
from pathlib import Path

import pytest

from aes import host_adapter, orchestrator, plan_registry
from aes.orchestration import AESError, canonical_digest, load_profile, probe_host
from aes.round_guard import RoundGuard

ROOT = Path(__file__).resolve().parents[1]
MISSION = "R7-HOST-NATIVE"
GOAL = {"goal_id": "goal-host-native", "mission_id": MISSION, "objective": "host native test",
        "constraints": ["c"], "verification": ["v"], "stop_conditions": ["3 rounds"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:test", "source": "PORTABLE_GOAL"}


def _plan(tasks):
    return {"plan_id": "plan-host-native-r1", "goal_id": "goal-host-native", "change_reason": "host native test",
            "tasks": tasks}


def _task(tid, lane, scope):
    return {"task_id": tid, "depends_on": [], "lane_id": lane, "write_scope": [scope], "expected": "ok",
            "input_digest": "a" * 64, "acceptance_ref": "AC-1", "rollback_ref": "r.md"}


def _lane(lid, scope, wt):
    return {"lane_id": lid, "role": "implementer", "write_scope": [scope], "read_only": False,
            "canonical_writer": False, "worktree": wt, "base_commit": "a" * 40,
            "single_lane_reason": "single slice"}


def test_host_raw_export_under_trusted_root_is_local_verified(tmp_path, monkeypatch):
    gc = plan_registry.validate_goal_card(GOAL)
    plan = _plan([_task("T01", "lane-main", "evidence/test")])
    raw = host_adapter.build_raw_export(gc["goal_id"], gc["canonical_digest"],
                                        plan["plan_id"], canonical_digest(plan))
    raw_path = tmp_path / "raw-export.json"
    raw_path.write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setenv("AES_HOST_RAW_ROOT", str(tmp_path))
    rec = host_adapter.build_native_binding(raw, raw_path, goal_card=gc, plan=plan)
    assert rec["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
    assert rec["host_authenticity_verified"] is False
    assert rec["claim_ceiling"] == "TEST_ENV_ONLY_NOT_ATTESTATION"
    assert host_adapter.is_strict_native(rec) is True
    host_adapter.verify_native_binding(rec, expected_goal_digest=gc["canonical_digest"],
                                       expected_plan_digest=canonical_digest(plan))
    # Untrusted caller path (outside AES_HOST_RAW_ROOT) fails closed
    monkeypatch.delenv("AES_HOST_RAW_ROOT")
    with pytest.raises(AESError) as e:
        host_adapter.build_native_binding(raw, raw_path, goal_card=gc, plan=plan)
    assert e.value.code == "NATIVE_BINDING_UNAVAILABLE"


def test_m2_m3_activation_gating_with_host_receipt(tmp_path):
    prof = load_profile(ROOT)
    # Real session tool surface (no native plan tool) -> AVAILABLE, plan_available False
    hr_no_plan = probe_host(["goals__get_goal", "multi_agent_v1__spawn_agent",
                             "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
                             "multi_agent_v1__close_agent"])
    assert hr_no_plan["ok"] is True and hr_no_plan["plan_available"] is False
    # Caller-supplied list with a plan tool -> plan_available True (still not attestation)
    hr_plan = probe_host(["goals__get_goal", "update_plan", "multi_agent_v1__spawn_agent",
                          "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
                          "multi_agent_v1__close_agent"])
    assert hr_plan["plan_available"] is True and hr_plan["plan_mode"] == "native_plan"

    # M2: two disjoint lanes + host receipt (plan_available False allowed for M2)
    st = tmp_path / "m2.db"
    plan2 = _plan([_task("T01", "lane-a", "evidence/a"), _task("T02", "lane-b", "evidence/b")])
    plan_registry.import_native_plan(st, MISSION, GOAL, plan2)
    lanes2 = [_lane("lane-a", "evidence/a", "C:/tmp/wt-a"), _lane("lane-b", "evidence/b", "C:/tmp/wt-b")]
    act2 = orchestrator.activate(st, MISSION, "M2", lanes=lanes2, host_receipt=hr_no_plan, profile=prof)
    assert act2["ok"] is True and act2["activation"]["mode"] == "M2"

    # M3 with plan_available False fails closed
    st3 = tmp_path / "m3.db"
    plan1 = _plan([_task("T01", "lane-main", "evidence/test")])
    plan_registry.import_native_plan(st3, MISSION, GOAL, plan1)
    lanes1 = [_lane("lane-main", "evidence/test", "C:/tmp/wt-main")]
    with pytest.raises(AESError) as e:
        orchestrator.activate(st3, MISSION, "M3", lanes=lanes1, host_receipt=hr_no_plan, profile=prof)
    assert e.value.code == "STRICT_NATIVE_PLAN_REQUIRED"
    # M3 with plan_available True host receipt succeeds (local structural)
    act3 = orchestrator.activate(st3, MISSION, "M3", lanes=lanes1, host_receipt=hr_plan, profile=prof)
    assert act3["ok"] is True and act3["activation"]["mode"] == "M3"
    assert act3["activation"]["host_capability_digest"] is not None
