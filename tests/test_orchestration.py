from pathlib import Path

import pytest

from aes.orchestration import (AESError, canonical_digest, load_profile, probe_host,
                               validate_activation, validate_goal_card, validate_lanes, validate_plan)

ROOT = Path(__file__).resolve().parents[1]


def goal_card():
    return {
        "goal_id": "goal-aes-1", "mission_id": "AES", "objective": "first usable AES",
        "constraints": ["read-only PA-ASES/CKRS workspaces"],
        "verification": ["pytest passes", "AMBP bundle verified"],
        "stop_conditions": ["5 loop cap", "safety violation"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:aes-first-usable",
        "source": "PORTABLE_GOAL",
    }


def task(tid, lane, scope, deps=None, expected="ok"):
    return {"id": tid, "lane": lane, "write_scope": scope, "depends_on": deps or [], "expected": expected}


def plan(tasks):
    return {"plan_id": "plan-1", "plan_version": 1, "goal_id": "goal-aes-1",
            "status": "ACTIVE", "change_reason": "initial", "tasks": tasks}


def test_probe_host_portable_fallback():
    tools = ["goals__create_goal", "goals__get_goal", "goals__update_goal",
             "multi_agent_v1__spawn_agent", "multi_agent_v1__send_input",
             "multi_agent_v1__wait_agent", "multi_agent_v1__close_agent"]
    r = probe_host(tools)
    assert r["ok"] is True and r["status"] == "AVAILABLE"
    assert r["plan_available"] is False
    assert r["plan_mode"] == "portable_execplan_fallback"
    assert r["portable_plan_fallback"] == "PORTABLE_EXECPLAN_FALLBACK_REQUIRED"
    assert r["strict_native_plan_claim"] == "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    assert r["host_authenticity_verified"] is False
    assert r["missing"] == []


def test_probe_host_native_plan_and_blocked():
    tools = {"tools": ["goal_tool", "spawn_agent", "multi_agent_v1__send_input", "wait_agent", "close_agent", "update_plan"]}
    r = probe_host(tools)
    assert r["ok"] is True and r["plan_available"] is True and r["plan_mode"] == "native_plan"
    blocked = probe_host(["goal_tool", "wait_agent"])
    assert blocked["ok"] is False and blocked["status"] == "BLOCKED_HOST_CAPABILITY"
    assert set(blocked["missing"]) == {"spawn", "send", "close"}


def test_probe_host_bad_tools():
    with pytest.raises(AESError) as e:
        probe_host("not-a-list")
    assert e.value.code == "BAD_TOOLS"


def test_profile_loads_and_contract_values():
    p = load_profile(ROOT)
    assert p["profile"] == "aes-joint" and p["max_delivery_rounds"] == 3
    assert p["lanes"]["shared_max_active_children"] == 3
    assert p["lanes"]["ckrs_full_min_readonly_lanes"] == 2
    assert p["lanes"]["ckrs_full_max_readonly_lanes"] == 4
    assert p["claim_status"]["synergy_1plus1_gt_2"] == "NOT_PROVEN"
    assert set(p["modes"]) == {"M0", "M1", "M2", "M3", "M4"}


def test_goal_card_validation_and_digest_stability():
    g = validate_goal_card(goal_card())
    assert len(g["canonical_digest"]) == 64
    assert g["canonical_digest"] == validate_goal_card(goal_card())["canonical_digest"]
    bad = goal_card()
    bad["source"] = "SOMETHING"
    with pytest.raises(AESError) as e:
        validate_goal_card(bad)
    assert e.value.code == "GOAL_CARD_INVALID"


def test_plan_valid_toposort_and_independent_slices():
    res = validate_plan(plan([
        task("t3", "main", ["src/c"], ["t1", "t2"]),
        task("t1", "lane-1", ["src/a"]),
        task("t2", "lane-2", ["src/b"]),
    ]), goal_card=goal_card())
    assert res["ok"] is True
    assert res["topological_order"] == ["t1", "t2", "t3"]
    assert res["lane_count"] == 2
    assert res["independent_slices"] == 2


def test_plan_cycle_and_unknown_dep():
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["src/a"], ["b"]),
                            task("b", "lane-2", ["src/b"], ["a"])]))
    assert e.value.code == "PLAN_CYCLE"
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["src/a"], ["missing"])]))
    assert e.value.code == "PLAN_UNKNOWN_DEP"


def test_plan_duplicate_and_strict_lane_scope_requirements():
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["src/a"]), task("a", "lane-2", ["src/b"])]))
    assert e.value.code == "PLAN_DUPLICATE_TASK"
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "", ["src/a"])]))
    assert e.value.code == "PLAN_LANE_MISSING"
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", [])]))
    assert e.value.code == "PLAN_SCOPE_MISSING"
    lenient = validate_plan(plan([task("a", "", [])]), strict=False)
    assert lenient["ok"] is True and lenient["warnings"]


def test_plan_goal_mismatch_and_bad_version():
    g = goal_card()
    g["goal_id"] = "other"
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["src/a"])]), goal_card=g)
    assert e.value.code == "GOAL_PLAN_MISMATCH"
    p = plan([task("a", "lane-1", ["src/a"])])
    p["plan_version"] = 0
    with pytest.raises(AESError) as e:
        validate_plan(p)
    assert e.value.code == "PLAN_INVALID"


def test_plan_overlap_rejected_for_parallel_lanes_and_allowed_sequential():
    with pytest.raises(AESError) as e:
        validate_plan(plan([
            task("a", "lane-1", ["core/x"]),
            task("b", "lane-2", ["core/x/file.py"]),
        ]))
    assert e.value.code == "WRITE_SCOPE_OVERLAP"
    ok = validate_plan(plan([
        task("a", "lane-1", ["core/x"]),
        task("b", "lane-2", ["core/x"], ["a"]),
    ]))
    assert ok["ok"] is True


def test_plan_same_lane_overlap_allowed_but_not_same_leaf_overlap():
    ok = validate_plan(plan([task("a", "lane-1", ["core/x"]), task("b", "lane-1", ["core/x"])]))
    assert ok["ok"] is True
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["*"]), task("b", "lane-2", ["core/x"])]))
    assert e.value.code == "WRITE_SCOPE_OVERLAP"


def test_lanes_ckrs_range_waves_and_disjoint():
    lanes = [
        {"lane_id": "l1", "role": "researcher", "write_scope": ["lane/a"], "read_only": True, "canonical_writer": False},
        {"lane_id": "l2", "role": "researcher", "write_scope": ["lane/b"], "read_only": True, "canonical_writer": False},
        {"lane_id": "l3", "role": "reviewer", "write_scope": ["lane/c"], "read_only": True, "canonical_writer": False},
        {"lane_id": "l4", "role": "researcher", "write_scope": ["lane/d"], "read_only": True, "canonical_writer": False},
    ]
    prof = load_profile(ROOT)
    res = validate_lanes(lanes, prof, ckrs_full=True)
    assert res["lane_count"] == 4 and res["waves"] == [3, 1]
    with pytest.raises(AESError) as e:
        validate_lanes(lanes[:1], prof, ckrs_full=True)
    assert e.value.code == "LANE_COUNT"
    three = validate_lanes(lanes[:3], prof, ckrs_full=False)
    assert three["lane_count"] == 3 and three["waves"] == [3]
    not_ro = [dict(lanes[0], read_only=False), lanes[1]]
    with pytest.raises(AESError) as e:
        validate_lanes(not_ro, prof, ckrs_full=True)
    assert e.value.code == "LANES_READ_ONLY"


def test_lanes_overlap_duplicate_canonical_writer():
    prof = load_profile(ROOT)
    dup = [
        {"lane_id": "l1", "role": "researcher", "write_scope": ["same/x"], "read_only": True, "canonical_writer": False},
        {"lane_id": "l2", "role": "researcher", "write_scope": ["same/x"], "read_only": True, "canonical_writer": False},
    ]
    with pytest.raises(AESError) as e:
        validate_lanes(dup, prof, ckrs_full=True)
    assert e.value.code == "LANE_SCOPE_OVERLAP"
    bad = [{"lane_id": "l1", "role": "researcher", "write_scope": ["a"], "read_only": True, "canonical_writer": True}]
    with pytest.raises(AESError) as e:
        validate_lanes(bad, prof)
    assert e.value.code == "LANES_CANONICAL_WRITER"
    with pytest.raises(AESError) as e:
        validate_lanes([bad[0] | {"canonical_writer": False, "lane_id": "l1"},
                        bad[0] | {"canonical_writer": False, "lane_id": "l1", "write_scope": ["b"]}], prof)
    assert e.value.code == "LANES_DUPLICATE"


def test_canonical_digest_independent_of_key_order():
    assert canonical_digest({"a": 1, "b": [2]}) == canonical_digest({"b": [2], "a": 1})


def test_activation_modes_require_goal_plan_host_and_portable_flag():
    prof = load_profile(ROOT)
    plan_doc = plan([task("t1", "lane-1", ["src/a"])])
    gc = goal_card()
    host_ok = probe_host(["goals__get_goal", "spawn_agent", "multi_agent_v1__send_input",
                          "wait_agent", "close_agent"])
    rec = validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok)
    assert rec["kind"] == "AES_ACTIVATION_RECEIPT" and rec["mode"] == "M2"
    assert rec["host_authenticity_verified"] is False
    assert rec["activation_id"].startswith("act-")
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", plan=plan_doc, host_receipt=host_ok)
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc)
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", goal_card=gc)
    assert e.value.code == "ACTIVATION_REQUIRED"
    blocked = probe_host(["goals__get_goal"])
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=blocked)
    assert e.value.code == "BLOCKED_HOST_CAPABILITY"
    m3 = validate_activation(prof, "M3", goal_card=gc, plan=plan_doc, host_receipt=host_ok)
    assert m3["strict_native_claim"] == "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    m0 = validate_activation(prof, "M0")
    assert m0["mode"] == "M0" and m0["plan_digest"] is None
