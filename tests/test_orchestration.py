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
        "stop_conditions": ["3 loop cap", "safety violation"],
        "acceptance_ref": "AMBP/acceptance/cases.tsv", "scope_ref": "scope:aes-v02",
        "source": "PORTABLE_GOAL",
    }


def task(tid, lane, scope, deps=None, expected="ok"):
    return {"id": tid, "lane": lane, "write_scope": scope, "depends_on": deps or [], "expected": expected}


def plan(tasks):
    return {"plan_id": "plan-1", "plan_version": 1, "goal_id": "goal-aes-1",
            "status": "ACTIVE", "change_reason": "initial", "tasks": tasks}


def lane(n, scope, role="researcher", **kw):
    d = {"lane_id": f"l{n}", "role": role, "write_scope": [scope], "read_only": True,
         "canonical_writer": False, "worktree": f"../wt-{n}", "base_commit": "a" * 40,
         "single_lane_reason": "single disjoint slice"}
    d.update(kw)
    return d


def lanes2():
    return [lane(1, "lane/a"), lane(2, "lane/b")]


def host_ok_tools():
    return ["goals__get_goal", "spawn_agent", "multi_agent_v1__send_input",
            "wait_agent", "close_agent"]


def kcrs_receipt(gc, plan_doc, mission="AES"):
    return {
        "kind": "AES_CKRS_V050_BINDING_RECEIPT", "ok": True, "mission_id": mission,
        "contract_family": "ckrs-v0.5.0",
        "plugin_binding": {
            "id": "ckrs", "version": "0.6.0",
            "plugin_tree_sha256": "6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1",
        },
        "parent": {"goal_digest": validate_goal_card(gc)["canonical_digest"],
                   "plan_digest": canonical_digest(plan_doc)},
        "checks": {
            "brief_jit_bound": True, "jit_complete": True,
            "query_summary_computed": True, "report_audit_ok": True,
            "report_hash_bound": True, "manifest_verified": True,
            "triggered_challenge_complete": True,
            "run_binding_verified": True,
        },
        "child_ckrs_run": {
            "brief_sha256": "1" * 64, "jit_state_sha256": "2" * 64,
            "report_audit_sha256": "3" * 64, "query_summary_sha256": "4" * 64,
            "delivery_manifest_sha256": "5" * 64,
            "canonical_report_sha256": "6" * 64,
            "files_manifest_verified": 6, "jit_status": "COMPLETE",
        },
        "host_authenticity_verified": False, "acceptance_scope": "LOCAL_TEST_ENV_ONLY_STRUCTURAL",
    }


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


def test_probe_host_token_boundary_no_substring_false_positive():
    r = probe_host(["goalkeeper_tool", "planner", "spawner_agent", "sender_agent",
                    "waiter_agent", "closer_agent"])
    assert r["ok"] is False and r["status"] == "BLOCKED_HOST_CAPABILITY"
    assert set(r["missing"]) == {"goal", "spawn", "send", "wait", "close"}
    assert r["plan_available"] is False


def test_profile_loads_and_contract_values():
    p = load_profile(ROOT)
    assert p["profile"] == "aes-joint" and p["product_version"] == "0.9.0"
    assert p["ambp_revision"] == "2026.12.21-r10"
    assert p["plugin_bindings"]["ckrs"] == "0.6.0"
    assert p["max_delivery_rounds"] == 3
    assert p["lanes"]["shared_max_active_children"] == 3
    assert p["lanes"]["ckrs_full_min_readonly_lanes"] == 2
    assert p["lanes"]["ckrs_full_max_readonly_lanes"] == 4
    assert p["activation"]["require_lane_matrix_for_modes"] == ["M1", "M2", "M3", "M4"]
    assert set(p["claim_status"]) == {"native_plan_e2e", "formal_release"}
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


def test_plan_scope_alias_traversal_and_absolute_rejected():
    for bad_scope in ("src/../core", "/abs/x", "C:/abs/x", "src\\..\\core", "//server/share", ".", "./"):
        with pytest.raises(AESError) as e:
            validate_plan(plan([task("a", "lane-1", [bad_scope])]))
        assert e.value.code == "SCOPE_INVALID", bad_scope
    # alias normalization: duplicate slash / case / ./ collapse to same scope => overlap detected
    with pytest.raises(AESError) as e:
        validate_plan(plan([task("a", "lane-1", ["SRC//a"]), task("b", "lane-2", ["./src/a"])]))
    assert e.value.code == "WRITE_SCOPE_OVERLAP"


def test_lanes_ckrs_range_waves_and_disjoint():
    lanes = [lane(1, "lane/a"), lane(2, "lane/b"),
             lane(3, "lane/c", role="reviewer"), lane(4, "lane/d")]
    prof = load_profile(ROOT)
    res = validate_lanes(lanes, prof, ckrs_full=True)
    assert res["lane_count"] == 4 and res["waves"] == [3, 1]
    assert res["worktree_isolation_verified"] is True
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
    dup = [lane(1, "same/x"), lane(2, "same/x")]
    with pytest.raises(AESError) as e:
        validate_lanes(dup, prof, ckrs_full=True)
    assert e.value.code == "LANE_SCOPE_OVERLAP"
    bad = [{"lane_id": "l1", "role": "researcher", "write_scope": ["a"], "read_only": True, "canonical_writer": True}]
    with pytest.raises(AESError) as e:
        validate_lanes(bad, prof)
    assert e.value.code == "LANES_CANONICAL_WRITER"
    with pytest.raises(AESError) as e:
        validate_lanes([dict(bad[0], canonical_writer=False, worktree="../wt-1", base_commit="a" * 40),
                        dict(bad[0], canonical_writer=False, write_scope=["b"], worktree="../wt-2",
                             base_commit="a" * 40)], prof)
    assert e.value.code == "LANES_DUPLICATE"


def test_lanes_multilane_requires_distinct_worktree_isolation():
    prof = load_profile(ROOT)
    missing = [{"lane_id": "l1", "role": "researcher", "write_scope": ["a"], "read_only": True, "canonical_writer": False},
               lane(2, "b")]
    with pytest.raises(AESError) as e:
        validate_lanes(missing, prof, ckrs_full=True)
    assert e.value.code == "LANE_WORKTREE_REQUIRED"
    dup_wt = [lane(1, "a", worktree="../wt-same"), lane(2, "b", worktree="../wt-same")]
    with pytest.raises(AESError) as e:
        validate_lanes(dup_wt, prof, ckrs_full=True)
    assert e.value.code == "LANE_WORKTREE_DUPLICATE"
    alias_wt = [lane(1, "a", worktree="../wt-same"), lane(2, "b", worktree="../wt-same/")]
    with pytest.raises(AESError) as e:
        validate_lanes(alias_wt, prof, ckrs_full=True)
    assert e.value.code == "LANE_WORKTREE_DUPLICATE"
    ok = validate_lanes([lane(1, "a", worktree="../wt/./one"), lane(2, "b", worktree="../wt-two/")],
                        prof, ckrs_full=True)
    assert ok["worktree_isolation_verified"] is True
    assert ok["worktree_isolation_basis"] == "DECLARED_PLANNED_PATHS_ONLY_NOT_FILESYSTEM_ATTESTED"
    bad_commit = [lane(1, "a", base_commit="zzz"), lane(2, "b")]
    with pytest.raises(AESError) as e:
        validate_lanes(bad_commit, prof, ckrs_full=True)
    assert e.value.code == "LANE_WORKTREE_REQUIRED"


def test_canonical_digest_independent_of_key_order():
    assert canonical_digest({"a": 1, "b": [2]}) == canonical_digest({"b": [2], "a": 1})


def test_activation_modes_require_goal_plan_lanes_host_and_portable_flag():
    prof = load_profile(ROOT)
    plan_doc = plan([task("t1", "lane-1", ["src/a"]), task("t2", "lane-2", ["src/b"])])
    gc = goal_card()
    host_ok = probe_host(host_ok_tools())
    lanes = lanes2()
    rec = validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok, lanes=lanes)
    assert rec["kind"] == "AES_ACTIVATION_RECEIPT" and rec["mode"] == "M2" and rec["ok"] is True
    assert rec["host_authenticity_verified"] is False
    assert rec["lane_matrix_digest"] == canonical_digest(lanes)
    assert rec["activation_id"].startswith("act-")
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", plan=plan_doc, host_receipt=host_ok, lanes=lanes)
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, lanes=lanes)
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok)
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok, lanes=lanes[:1])
    assert e.value.code == "LANE_COUNT"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", goal_card=gc)
    assert e.value.code == "ACTIVATION_REQUIRED"
    blocked = probe_host(["goals__get_goal"])
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=blocked, lanes=lanes)
    assert e.value.code == "BLOCKED_HOST_CAPABILITY"
    m3 = validate_activation(prof, "M3", goal_card=gc, plan=plan_doc, host_receipt=host_ok, lanes=lanes)
    assert m3["strict_native_claim"] == "BLOCKED_LIMITED_PORTABLE_FALLBACK"
    m0 = validate_activation(prof, "M0")
    assert m0["mode"] == "M0" and m0["plan_digest"] is None
    m1 = validate_activation(prof, "M1", plan=plan_doc, lanes=[lane(1, "lane/a")])
    assert m1["mode"] == "M1" and m1["goal_digest"] is None and m1["lane_matrix_digest"]
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", plan=plan_doc, lanes=lanes)
    assert e.value.code == "LANE_COUNT"


def test_activation_rejects_bad_host_receipt_draft_plan_and_bare_binding():
    prof = load_profile(ROOT)
    plan_doc = plan([task("t1", "lane-1", ["src/a"]), task("t2", "lane-2", ["src/b"])])
    gc = goal_card()
    host_ok = probe_host(host_ok_tools())
    lanes = lanes2()
    bad_host = dict(host_ok, ok=False)
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=bad_host, lanes=lanes)
    assert e.value.code == "HOST_RECEIPT_INVALID"
    missing_host = dict(host_ok, ok=False, missing=["goal"])
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=missing_host, lanes=lanes)
    assert e.value.code == "BLOCKED_HOST_CAPABILITY"
    flag_host = dict(host_ok, spawn_available=False)
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=flag_host, lanes=lanes)
    assert e.value.code == "HOST_RECEIPT_INVALID"
    auth_host = dict(host_ok, host_authenticity_verified=True)
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=auth_host, lanes=lanes)
    assert e.value.code == "HOST_RECEIPT_INVALID"
    draft = dict(plan_doc, status="DRAFT")
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=draft, host_receipt=host_ok, lanes=lanes)
    assert e.value.code == "PLAN_NOT_ACTIVE"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok,
                            lanes=lanes, ckrs_binding={"kind": "AES_CKRS_BINDING_RECEIPT"})
    assert e.value.code == "DEPRECATED_CKRS_BINDING"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok,
                            lanes=lanes, ckrs_full=True)
    assert e.value.code == "CKRS_BINDING_REQUIRED"
    cb = kcrs_receipt(gc, plan_doc)
    ok = validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok,
                             lanes=lanes, ckrs_binding=cb, ckrs_full=True)
    assert ok["ckrs_binding_digest"] == canonical_digest(cb)
    tampered = kcrs_receipt(gc, plan_doc)
    tampered["parent"]["plan_digest"] = "b" * 64
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M2", goal_card=gc, plan=plan_doc, host_receipt=host_ok,
                            lanes=lanes, ckrs_binding=tampered)
    assert e.value.code == "CKRS_BINDING_INVALID"


def test_activation_single_lane_reason_and_m1_shape():
    prof = load_profile(ROOT)
    plan_doc = plan([task("t1", "lane-1", ["src/a"])])
    lane_ok = lane(1, "lane/a")
    no_reason = dict(lane_ok)
    no_reason.pop("single_lane_reason")
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", plan=plan_doc, lanes=[no_reason])
    assert e.value.code == "SINGLE_LANE_JUSTIFIED_REQUIRED"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", plan=plan_doc, lanes=[1])
    assert e.value.code == "LANES_INVALID"
    with pytest.raises(AESError) as e:
        validate_activation(prof, "M1", plan=plan_doc, lanes=[lane_ok], ckrs_full=True)
    assert e.value.code == "CKRS_FULL_MODE_INVALID"
