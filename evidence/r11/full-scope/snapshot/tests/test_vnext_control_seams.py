"""U02/U02b: same-DB control-plane seams and adaptive mode routing (candidate)."""
import json
from pathlib import Path

import pytest

from aes import control_ledger, orchestrator, plan_registry
from aes.orchestration import AESError, load_profile, route_mode, validate_activation
from aes.round_guard import GuardError, RoundGuard

ROOT = Path(__file__).resolve().parents[1]
MISSION = "R7-SAME-DB"
GOAL = {
    "goal_id": "goal-r7-same-db", "mission_id": MISSION,
    "objective": "same DB control seam test", "constraints": ["c1"],
    "verification": ["v1"], "stop_conditions": ["3 rounds"],
    "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:test",
    "source": "PORTABLE_GOAL",
}
PLAN = {
    "plan_id": "plan-r7-same-db-r1", "goal_id": "goal-r7-same-db",
    "change_reason": "r7 seam test",
    "tasks": [{"task_id": "T01", "depends_on": [], "lane_id": "lane-main",
               "write_scope": ["evidence/test"], "expected": "ok",
               "input_digest": "a" * 64, "acceptance_ref": "AC-1", "rollback_ref": "r.md"}],
}
LANES = [{"lane_id": "lane-main", "role": "implementer", "write_scope": ["evidence/test"],
          "read_only": False, "canonical_writer": False, "worktree": "C:/tmp/wt-r7",
          "base_commit": "a" * 40, "single_lane_reason": "single slice test"}]


def _key(goal=GOAL):
    return plan_registry.validate_goal_card(goal)["canonical_digest"]


def test_same_db_import_then_round_init_and_reverse(tmp_path):
    # Forward: plan import-native -> round init (was GOAL_KEY_CONFLICT)
    st = tmp_path / "fwd.db"
    res = plan_registry.import_native_plan(st, MISSION, GOAL, PLAN)
    gk = res["goal_binding"]["goal_key"]
    g = RoundGuard(st)
    st_res = g.init(MISSION, "b1", __import__("time").time() + 3600, 3, goal_key=gk)
    assert st_res["mission"]["state"] == "READY" and st_res["mission"]["goal_key"] == gk

    # Reverse: round init -> plan import-native (was TYPEERROR on binding_json NULL)
    st2 = tmp_path / "rev.db"
    g2 = RoundGuard(st2)
    g2.init(MISSION, "b1", __import__("time").time() + 3600, 3, goal_key=gk)
    res2 = plan_registry.import_native_plan(st2, MISSION, GOAL, PLAN)
    assert res2["ok"] is True and res2["goal_binding"]["reused"] is True
    b = plan_registry.get_goal_binding(st2, MISSION)
    assert b["goal_key"] == gk and b["goal_digest"] == gk

    # Negative: different mission same goal_key still GOAL_KEY_CONFLICT
    other = dict(GOAL, mission_id="OTHER-MISSION", goal_id="goal-other")
    g3 = RoundGuard(tmp_path / "neg.db")
    dl = __import__("time").time() + 3600
    g3.init(MISSION, "b1", dl, 3, goal_key=gk)
    with pytest.raises(GuardError) as e:
        g3.init("OTHER-MISSION", "b1", dl, 3, goal_key=gk)
    assert e.value.code == "GOAL_KEY_CONFLICT"
    # Negative: same mission different goal_key -> GOAL_KEY_CHANGED
    with pytest.raises(GuardError) as e2:
        g3.init(MISSION, "b1", dl, 3, goal_key="b" * 64)
    assert e2.value.code == "GOAL_KEY_CHANGED"


def test_same_db_single_activation_authority(tmp_path):
    st = tmp_path / "act.db"
    res = plan_registry.import_native_plan(st, MISSION, GOAL, PLAN)
    gk = res["goal_binding"]["goal_key"]
    RoundGuard(st).init(MISSION, "b1", __import__("time").time() + 3600, 3, goal_key=gk)
    prof = load_profile(ROOT)
    act = orchestrator.activate(st, MISSION, "M1", lanes=LANES, profile=prof)
    assert act["ok"] is True and act["activation"]["mode"] == "M1"
    # A v1 receipt path (activation validate --mode M0 --state same DB) adopts the
    # single vNext v2 authority instead of raising ACTIVATION_CONFLICT.
    v1 = validate_activation(prof, "M0", mission_id=MISSION)
    reg = RoundGuard(st).register_activation(MISSION, v1)
    assert reg["ok"] is True and reg["reused"] is True
    assert reg["activation_id"] == act["activation"]["activation_id"]
    assert reg["authority"] == "AES_ACTIVATION_RECEIPT_V2"
    # v1-only database: registering the same v1 receipt again is idempotent (reused)
    st2 = tmp_path / "v1only.db"
    g2 = RoundGuard(st2)
    g2.init(MISSION, "b1", __import__("time").time() + 3600, 3, goal_key=gk)
    r1 = validate_activation(prof, "M0", mission_id=MISSION)
    first = g2.register_activation(MISSION, r1)
    second = g2.register_activation(MISSION, r1)
    assert first["ok"] is True and second["ok"] is True and second["reused"] is True


def test_adaptive_route_mode_decisions():
    prof = load_profile(ROOT)
    r = route_mode(prof, risk="low", atomic=True)
    assert r["mode"] == "M0" and r["degraded"] is False
    r = route_mode(prof, risk="medium")
    assert r["mode"] == "M1" and r["strict_blocked"] is False
    r = route_mode(prof, risk="high")
    assert r["mode"] == "M1" and r["strict_blocked"] is True and r["degraded"] is True
    r = route_mode(prof, multi_slice=True)
    assert r["mode"] == "M1" and r["strict_blocked"] is True
    hr_plan_false = {"kind": "AES_HOST_CAPABILITY_RECEIPT", "ok": True, "status": "AVAILABLE",
                     "missing": [], "goal_available": True, "plan_available": False,
                     "plan_mode": "portable_execplan_fallback", "spawn_available": True,
                     "send_available": True, "wait_available": True, "close_available": True,
                     "evidence_class": "LOCAL_PROCESS_PROBE", "observed_available": True,
                     "observed_commands": {"git": "C:/Git/bin/git.exe",
                                           "codex": "C:/npm/codex.cmd"},
                     "observed": {"evidence_class": "LOCAL_PROCESS_PROBE",
                                  "observed_available": True,
                                  "command_paths": {"git": "C:/Git/bin/git.exe",
                                                    "codex": "C:/npm/codex.cmd"}},
                     "host_authenticity_verified": False}
    r = route_mode(prof, risk="high", host_receipt=hr_plan_false)
    assert r["mode"] == "M1" and r["strict_blocked"] is True
    hr_plan_true = dict(hr_plan_false, plan_available=True, plan_mode="native_plan")
    r = route_mode(prof, risk="high", host_receipt=hr_plan_true)
    assert r["mode"] == "M3" and r["strict_blocked"] is False
    r = route_mode(prof, multi_slice=True, host_receipt=hr_plan_false)
    assert r["mode"] == "M2" and r["strict_blocked"] is False
    r = route_mode(prof, evaluation=True)
    assert r["mode"] == "M4" and r["strict_blocked"] is True
    with pytest.raises(AESError) as e:
        route_mode(prof, risk="bogus")
    assert e.value.code == "MODE_ROUTE_INVALID"
