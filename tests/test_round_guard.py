import time

import pytest

from aes.orchestration import canonical_digest
from aes.round_guard import GuardError, RoundGuard


def future(seconds=600):
    return time.time() + seconds


ACCEPTANCE_DIGEST = "e" * 64
EVIDENCE_REF = "evidence://test/acceptance-receipt.json"
GOAL1 = "1" * 64
GOAL2 = "2" * 64


def act_receipt(mission, plan="a" * 64, mode="M1", goal=None, lanes=None, host=None,
                ckrs=None, aid=None):
    if mode in ("M2", "M3", "M4"):
        goal = goal or "b" * 64
        lanes = lanes or "c" * 64
        host = host or "d" * 64
    elif mode == "M1":
        lanes = lanes or "c" * 64
    computed = "act-" + canonical_digest({
        "mission": mission, "mode": mode, "goal": goal, "plan": plan,
        "host": host, "lanes": lanes, "ckrs": ckrs,
    })[:16]
    return {
        "schema_version": 1, "kind": "AES_ACTIVATION_RECEIPT", "ok": True,
        "status": "LOCAL_TEST_ENV_ONLY", "activation_id": aid or computed,
        "mission_id": mission, "mode": mode, "profile": "aes-joint",
        "goal_digest": goal, "plan_digest": plan, "lane_matrix_digest": lanes,
        "host_capability_digest": host, "ckrs_binding_digest": ckrs,
        "host_authenticity_verified": False, "created_at": "2026-12-19T00:00:00Z",
    }


def activate(g, mission, digest="a" * 64, mode="M1", aid=None):
    return g.register_activation(mission, act_receipt(mission, plan=digest, mode=mode, aid=aid))


def init_ready(g, mission="m1", binding="b", **kw):
    gk = kw.pop("goal_key", GOAL1 if mission == "m1" else GOAL2)
    g.init(mission, binding, future(), goal_key=gk, **kw)
    activate(g, mission)
    return g


def test_init_idempotent_and_binding_change_rejected(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    m = g.init("m1", "bind-A", future(), goal_key=GOAL1)
    assert m["mission"]["state"] == "READY"
    again = g.init("m1", "bind-A", m["mission"]["deadline"], goal_key=GOAL1)
    assert again["mission"]["rounds_used"] == 0
    with pytest.raises(GuardError) as e:
        g.init("m1", "bind-B", future(), goal_key=GOAL1)
    assert e.value.code == "MISSION_BINDING_CHANGED"


def test_invalid_scope_and_max_rounds(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    with pytest.raises(GuardError) as e:
        g.init("", "b", future(), goal_key=GOAL1)
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.init("m1", "b", time.time() - 1, goal_key=GOAL1)
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.init("m2", "b", future(), max_rounds=4, goal_key=GOAL2)
    assert e.value.code == "INVALID_MAX_ROUNDS"


def test_activation_required_before_begin_and_effect_begin(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future(), goal_key=GOAL1)
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "ACTIVATION_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a1")
    assert e.value.code == "ACTIVATION_REQUIRED"
    rec = activate(g, "m1")
    assert rec["reused"] is False and rec["mode"] == "M1"
    assert g.begin("m1", "b")["round"] == 1
    assert g.finish("m1", "b", 1, "c1", "FAILED")["state"] == "READY"
    assert g.effect_begin("eff-1", "m1", "a1")["state"] == "IN_FLIGHT"


def test_begin_accepts_activation_receipt_and_enforces_single_active_plan(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future(), goal_key=GOAL1)
    receipt = act_receipt("m1", plan="a" * 64, mode="M2")
    out = g.begin("m1", "b", activation_receipt=receipt)
    assert out["round"] == 1 and out["activation_id"] == receipt["activation_id"]
    assert activate(g, "m1", digest="a" * 64, mode="M2")["reused"] is True
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", act_receipt("m1", plan="b" * 64, mode="M2"))
    assert e.value.code == "ACTIVATION_CONFLICT"
    st = g.status("m1")
    assert len(st["activations"]) == 1 and st["activations"][0]["plan_digest"] == "a" * 64


def test_activation_receipt_rejects_null_digests_missing_fields_and_forged_id(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future(), goal_key=GOAL1)
    base = act_receipt("m1", plan="a" * 64, mode="M2")
    for key in ("goal_digest", "plan_digest", "lane_matrix_digest", "host_capability_digest"):
        bad = dict(base)
        bad[key] = None
        with pytest.raises(GuardError) as e:
            g.register_activation("m1", bad)
        assert e.value.code == "ACTIVATION_INVALID", key
        bad["activation_id"] = "act-" + canonical_digest({
            "mission": "m1", "mode": "M2", "goal": bad.get("goal_digest"),
            "plan": bad.get("plan_digest"), "host": bad.get("host_capability_digest"),
            "lanes": bad.get("lane_matrix_digest"), "ckrs": None})[:16]
        with pytest.raises(GuardError) as e:
            g.register_activation("m1", bad)
        assert e.value.code == "ACTIVATION_INVALID"
    for key, value in (("profile", None), ("status", "ACTIVE")):
        bad = dict(base)
        bad[key] = value
        with pytest.raises(GuardError) as e:
            g.register_activation("m1", bad)
        assert e.value.code == "ACTIVATION_INVALID"
    bad = dict(base)
    bad.pop("profile")
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", bad)
    assert e.value.code == "ACTIVATION_INVALID"
    forged = dict(base)
    forged["activation_id"] = "act-0000000000000000"
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", forged)
    assert e.value.code == "ACTIVATION_INVALID"


def test_activation_receipt_validation_errors(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future(), goal_key=GOAL1)
    g.init("m2", "b2", future(), goal_key=GOAL2)
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", act_receipt("m2"))
    assert e.value.code == "ACTIVATION_MISSION_MISMATCH"
    bad_kind = act_receipt("m1")
    bad_kind["kind"] = "OTHER"
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", bad_kind)
    assert e.value.code == "ACTIVATION_INVALID"
    auth = act_receipt("m1")
    auth["host_authenticity_verified"] = True
    with pytest.raises(GuardError) as e:
        g.register_activation("m1", auth)
    assert e.value.code == "ACTIVATION_INVALID"
    with pytest.raises(GuardError) as e:
        g.register_activation("missing", act_receipt("missing"))
    assert e.value.code == "MISSION_NOT_FOUND"


def test_three_rounds_failure_exhausts_and_early_stop(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    for n in (1, 2):
        assert g.begin("m1", "b")["round"] == n
        out = g.finish("m1", "b", n, f"cand-{n}", "FAILED")
        assert out["state"] == "READY"
    assert g.begin("m1", "b")["round"] == 3
    out = g.finish("m1", "b", 3, "cand-3", "FAILED")
    assert out["state"] == "EXHAUSTED"
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "TERMINAL_STATE"

    g.init("m2", "b2", future(), goal_key=GOAL2)
    activate(g, "m2")
    g.begin("m2", "b2")
    with pytest.raises(GuardError) as e:
        g.finish("m2", "b2", 1, "cand-A", "ACCEPTED",
                 acceptance_digest=ACCEPTANCE_DIGEST,
                 evidence_ref=EVIDENCE_REF)
    assert e.value.code == "ACCEPTANCE_BINDING_REQUIRED"
    assert g.status("m2")["mission"]["state"] == "IN_FLIGHT"
    assert g.finish("m2", "b2", 1, "cand-A", "FAILED")["state"] == "READY"
    assert g.begin("m2", "b2")["round"] == 2
    assert g.finish("m2", "b2", 2, "cand-B", "FAILED")["state"] == "READY"
    assert g.begin("m2", "b2")["round"] == 3
    assert g.finish("m2", "b2", 3, "cand-C", "FAILED")["state"] == "EXHAUSTED"
    with pytest.raises(GuardError) as e:
        g.begin("m2", "b2")
    assert e.value.code == "TERMINAL_STATE"


def test_unknown_terminal_and_no_reopen(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.begin("m1", "b")
    out = g.finish("m1", "b", 1, "cand", "UNKNOWN")
    assert out["state"] == "BLOCKED_UNKNOWN"
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "TERMINAL_STATE"


def test_resume_init_never_resets_rounds(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    m = g.init("m1", "b", g.status("m1")["mission"]["deadline"], goal_key=GOAL1)
    g.begin("m1", "b")
    g.finish("m1", "b", 1, "c", "FAILED")
    st = g.init("m1", "b", m["mission"]["deadline"], goal_key=GOAL1)
    assert st["mission"]["rounds_used"] == 1
    assert g.begin("m1", "b")["round"] == 2


def test_expired_deadline_rejects_begin(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", time.time() + 0.05, goal_key=GOAL1)
    activate(g, "m1")
    time.sleep(0.08)
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "SCOPE_EXPIRED"


def test_stale_and_invalid_finish(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.begin("m1", "b")
    with pytest.raises(GuardError) as e:
        g.finish("m1", "b", 2, "c", "FAILED")
    assert e.value.code == "STALE_ROUND"
    with pytest.raises(GuardError) as e:
        g.finish("m1", "b", 1, "", "FAILED")
    assert e.value.code == "INVALID_CANDIDATE"
    with pytest.raises(GuardError) as e:
        g.finish("m1", "b", 1, "c", "DONE")
    assert e.value.code == "INVALID_OUTCOME"
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "IN_FLIGHT"


def test_strategy_cap_two_per_root_cause(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future(), goal_key=GOAL1)
    r1 = g.record_strategy("m1", "F01", "s1", 1)
    r2 = g.record_strategy("m1", "F01", "s2", 1)
    assert r1["count"] == 1 and r2["count"] == 2
    assert g.record_strategy("m1", "F01", "s1")["count"] == 2
    with pytest.raises(GuardError) as e:
        g.record_strategy("m1", "F01", "s3", 2)
    assert e.value.code == "STRATEGY_CAP"
    assert g.record_strategy("m1", "F02", "s1")["count"] == 1


def test_effect_applied_idempotent(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    b = g.effect_begin("eff-1", "m1", "a1")
    assert b["state"] == "IN_FLIGHT"
    c = g.effect_complete("eff-1", "a1", "m1")
    assert c["state"] == "APPLIED" and c["reused"] is False
    again = g.effect_begin("eff-1", "m1", "a2")
    assert again["state"] == "APPLIED" and again["reused"] is True
    assert g.effect_complete("eff-1", "a1", "m1")["reused"] is True


def test_effect_id_stable_attempt_id_changes(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.effect_begin("stable-effect", "m1", "attempt-round1")
    g.effect_complete("stable-effect", "attempt-round1", "m1")
    g.effect_begin("stable-effect", "m1", "attempt-round2")
    rows = [e for e in g.status("m1")["effects"] if e["effect_id"] == "stable-effect"]
    assert len(rows) == 1
    assert rows[0]["attempt_id"] == "attempt-round1" and rows[0]["state"] == "APPLIED"


def test_effect_unknown_blocks_until_reconciled(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.effect_begin("eff-1", "m1", "a1")
    g.effect_unknown("eff-1", "a1", "crash after intent", mission_id="m1")
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a2")
    assert e.value.code == "UNKNOWN_BLOCKS_RECONCILE"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("eff-1", "APPLIED", "   ", mission_id="m1")
    assert e.value.code == "EVIDENCE_REQUIRED"
    rec = g.effect_reconcile("eff-1", "APPLIED", "receiver readback: row exists id=7", mission_id="m1")
    assert rec["state"] == "APPLIED"
    assert g.effect_begin("eff-1", "m1", "a3")["reused"] is True


def test_effect_not_applied_allows_one_retry_then_exhausts(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.effect_begin("eff-1", "m1", "a1")
    g.effect_unknown("eff-1", "a1", mission_id="m1")
    g.effect_reconcile("eff-1", "NOT_APPLIED", "receiver: not found", mission_id="m1")
    b = g.effect_begin("eff-1", "m1", "a2")
    assert b["retried"] is True
    g.effect_unknown("eff-1", "a2", mission_id="m1")
    g.effect_reconcile("eff-1", "NOT_APPLIED", "receiver: still not found", mission_id="m1")
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a3")
    assert e.value.code == "RETRY_EXHAUSTED"


def test_effect_stale_attempt_and_invalid_transitions(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.effect_begin("eff-1", "m1", "a1")
    with pytest.raises(GuardError) as e:
        g.effect_complete("eff-1", "wrong", "m1")
    assert e.value.code == "STALE_ATTEMPT"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("eff-1", "APPLIED", "x", mission_id="m1")
    assert e.value.code == "NOT_RECONCILABLE"
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a2")
    assert e.value.code == "EFFECT_IN_FLIGHT"
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-2", "missing", "a1")
    assert e.value.code == "MISSION_NOT_FOUND"


def test_status_reports_rounds_strategies_effects_activations(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.begin("m1", "b")
    g.finish("m1", "b", 1, "c1", "FAILED")
    g.record_strategy("m1", "root", "s1", 1)
    g.effect_begin("e1", "m1", "a1")
    st = g.status("m1")
    assert st["mission"]["rounds_used"] == 1
    assert len(st["rounds"]) == 1 and st["rounds"][0]["outcome"] == "FAILED"
    assert len(st["strategies"]) == 1 and len(st["effects"]) == 1
    assert len(st["activations"]) == 1 and st["activations"][0]["mode"] == "M1"


def test_effect_cross_mission_rejected_and_attempt_required(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b1", future(), goal_key=GOAL1); activate(g, "m1")
    g.init("m2", "b2", future(), goal_key=GOAL2); activate(g, "m2")
    g.effect_begin("shared-effect", "m1", "a1")
    with pytest.raises(GuardError) as e:
        g.effect_begin("shared-effect", "m2", "a1")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", None, "m1")
    assert e.value.code == "ATTEMPT_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", "", "m1")
    assert e.value.code == "ATTEMPT_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", "a1", mission_id="m2")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"
    assert g.effect_complete("shared-effect", "a1", mission_id="m1")["state"] == "APPLIED"
    with pytest.raises(GuardError) as e:
        g.effect_status("shared-effect", mission_id="m2")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"


def test_all_effect_operations_require_mission_scope(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.effect_begin("e", "m1", "a1")
    with pytest.raises(GuardError) as e:
        g.effect_complete("e", "a1")
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.effect_unknown("e", "a1", "x")
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("e", "APPLIED", "evidence")
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.effect_status("e")
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("e", "APPLIED", "ev", mission_id="")
    assert e.value.code == "INVALID_SCOPE"


def test_goal_key_blocks_mission_alias_reset(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "bind-shared", future(), goal_key=GOAL1)
    activate(g, "m1")
    for n in (1, 2, 3):
        g.begin("m1", "bind-shared")
        g.finish("m1", "bind-shared", n, f"c{n}", "FAILED")
    with pytest.raises(GuardError) as e:
        g.init("m1-renamed", "bind-shared", future(), goal_key=GOAL1)
    assert e.value.code == "GOAL_KEY_CONFLICT"
    with pytest.raises(GuardError) as e:
        g.begin("m1", "bind-shared")
    assert e.value.code == "TERMINAL_STATE"


def test_goal_key_required_and_same_key_blocks_changed_binding_alias(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    with pytest.raises(GuardError) as e:
        g.init("m1", "same-binding", future())
    assert e.value.code == "GOAL_KEY_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.init("m1", "same-binding", future(), goal_key="short")
    assert e.value.code == "GOAL_KEY_REQUIRED"
    g.init("m1", "bind-1", future(), goal_key=GOAL1)
    activate(g, "m1")
    for n in (1, 2, 3):
        g.begin("m1", "bind-1")
        g.finish("m1", "bind-1", n, f"c{n}", "FAILED")
    with pytest.raises(GuardError) as e:
        g.init("m2", "bind-2", future(), goal_key=GOAL1)
    assert e.value.code == "GOAL_KEY_CONFLICT"


def test_acceptance_requires_digest_and_evidence(tmp_path):
    g = init_ready(RoundGuard(tmp_path / "state.db"))
    g.begin("m1", "b")
    for kwargs in ({}, {"acceptance_digest": "e" * 64},
                   {"evidence_ref": "evidence://raw.json"}):
        with pytest.raises(GuardError) as e:
            g.finish("m1", "b", 1, "cand", "ACCEPTED", **kwargs)
        assert e.value.code == "ACCEPTANCE_EVIDENCE_REQUIRED"
    assert g.status("m1")["mission"]["state"] == "IN_FLIGHT"
    with pytest.raises(GuardError) as e:
        g.finish("m1", "b", 1, "cand", "ACCEPTED",
                 acceptance_digest="e" * 64,
                 evidence_ref="evidence://raw.json")
    assert e.value.code == "ACCEPTANCE_BINDING_REQUIRED"
    assert g.status("m1")["mission"]["state"] == "IN_FLIGHT"
