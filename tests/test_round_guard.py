import time

import pytest

from aes.round_guard import GuardError, RoundGuard


def future(seconds=600):
    return time.time() + seconds


def test_init_idempotent_and_binding_change_rejected(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    m = g.init("m1", "bind-A", future())
    assert m["mission"]["state"] == "READY"
    again = g.init("m1", "bind-A", m["mission"]["deadline"])
    assert again["mission"]["rounds_used"] == 0
    with pytest.raises(GuardError) as e:
        g.init("m1", "bind-B", future())
    assert e.value.code == "MISSION_BINDING_CHANGED"


def test_invalid_scope_and_max_rounds(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    with pytest.raises(GuardError) as e:
        g.init("", "b", future())
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.init("m1", "b", time.time() - 1)
    assert e.value.code == "INVALID_SCOPE"
    with pytest.raises(GuardError) as e:
        g.init("m2", "b", future(), max_rounds=4)
    assert e.value.code == "INVALID_MAX_ROUNDS"


def test_three_rounds_failure_exhausts_and_early_stop(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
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

    g.init("m2", "b", future())
    g.begin("m2", "b")
    out = g.finish("m2", "b", 1, "cand-A", "ACCEPTED")
    assert out["state"] == "ACCEPTED"
    with pytest.raises(GuardError) as e:
        g.begin("m2", "b")
    assert e.value.code == "TERMINAL_STATE"


def test_unknown_terminal_and_no_reopen(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.begin("m1", "b")
    out = g.finish("m1", "b", 1, "cand", "UNKNOWN")
    assert out["state"] == "BLOCKED_UNKNOWN"
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "TERMINAL_STATE"


def test_resume_init_never_resets_rounds(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    m = g.init("m1", "b", future())
    g.begin("m1", "b")
    g.finish("m1", "b", 1, "c", "FAILED")
    st = g.init("m1", "b", m["mission"]["deadline"])
    assert st["mission"]["rounds_used"] == 1
    assert g.begin("m1", "b")["round"] == 2


def test_expired_deadline_rejects_begin(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", time.time() + 0.05)
    time.sleep(0.08)
    with pytest.raises(GuardError) as e:
        g.begin("m1", "b")
    assert e.value.code == "SCOPE_EXPIRED"


def test_stale_and_invalid_finish(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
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
    g.init("m1", "b", future())
    r1 = g.record_strategy("m1", "F01", "s1", 1)
    r2 = g.record_strategy("m1", "F01", "s2", 1)
    assert r1["count"] == 1 and r2["count"] == 2
    assert g.record_strategy("m1", "F01", "s1")["count"] == 2  # idempotent
    with pytest.raises(GuardError) as e:
        g.record_strategy("m1", "F01", "s3", 2)
    assert e.value.code == "STRATEGY_CAP"
    assert g.record_strategy("m1", "F02", "s1")["count"] == 1


def test_effect_applied_idempotent(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    b = g.effect_begin("eff-1", "m1", "a1")
    assert b["state"] == "IN_FLIGHT"
    c = g.effect_complete("eff-1", "a1")
    assert c["state"] == "APPLIED" and c["reused"] is False
    again = g.effect_begin("eff-1", "m1", "a2")
    assert again["state"] == "APPLIED" and again["reused"] is True
    assert g.effect_complete("eff-1", "a1")["reused"] is True


def test_effect_id_stable_attempt_id_changes(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.effect_begin("stable-effect", "m1", "attempt-round1")
    g.effect_complete("stable-effect", "attempt-round1")
    g.effect_begin("stable-effect", "m1", "attempt-round2")
    rows = [e for e in g.status("m1")["effects"] if e["effect_id"] == "stable-effect"]
    assert len(rows) == 1
    assert rows[0]["attempt_id"] == "attempt-round1" and rows[0]["state"] == "APPLIED"


def test_effect_unknown_blocks_until_reconciled(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.effect_begin("eff-1", "m1", "a1")
    g.effect_unknown("eff-1", "a1", "crash after intent")
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a2")
    assert e.value.code == "UNKNOWN_BLOCKS_RECONCILE"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("eff-1", "APPLIED", "   ")
    assert e.value.code == "EVIDENCE_REQUIRED"
    rec = g.effect_reconcile("eff-1", "APPLIED", "receiver readback: row exists id=7")
    assert rec["state"] == "APPLIED"
    assert g.effect_begin("eff-1", "m1", "a3")["reused"] is True


def test_effect_not_applied_allows_one_retry_then_exhausts(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.effect_begin("eff-1", "m1", "a1")
    g.effect_unknown("eff-1", "a1")
    g.effect_reconcile("eff-1", "NOT_APPLIED", "receiver: not found")
    b = g.effect_begin("eff-1", "m1", "a2")
    assert b["retried"] is True
    g.effect_unknown("eff-1", "a2")
    g.effect_reconcile("eff-1", "NOT_APPLIED", "receiver: still not found")
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a3")
    assert e.value.code == "RETRY_EXHAUSTED"


def test_effect_stale_attempt_and_invalid_transitions(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.effect_begin("eff-1", "m1", "a1")
    with pytest.raises(GuardError) as e:
        g.effect_complete("eff-1", "wrong")
    assert e.value.code == "STALE_ATTEMPT"
    with pytest.raises(GuardError) as e:
        g.effect_reconcile("eff-1", "APPLIED", "x")
    assert e.value.code == "NOT_RECONCILABLE"
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-1", "m1", "a2")
    assert e.value.code == "EFFECT_IN_FLIGHT"
    with pytest.raises(GuardError) as e:
        g.effect_begin("eff-2", "missing", "a1")
    assert e.value.code == "MISSION_NOT_FOUND"


def test_status_reports_rounds_strategies_effects(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b", future())
    g.begin("m1", "b")
    g.finish("m1", "b", 1, "c1", "FAILED")
    g.record_strategy("m1", "root", "s1", 1)
    g.effect_begin("e1", "m1", "a1")
    st = g.status("m1")
    assert st["mission"]["rounds_used"] == 1
    assert len(st["rounds"]) == 1 and st["rounds"][0]["outcome"] == "FAILED"
    assert len(st["strategies"]) == 1 and len(st["effects"]) == 1


def test_effect_cross_mission_rejected_and_attempt_required(tmp_path):
    g = RoundGuard(tmp_path / "state.db")
    g.init("m1", "b1", future())
    g.init("m2", "b2", future())
    g.effect_begin("shared-effect", "m1", "a1")
    with pytest.raises(GuardError) as e:
        g.effect_begin("shared-effect", "m2", "a1")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", None)
    assert e.value.code == "ATTEMPT_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", "")
    assert e.value.code == "ATTEMPT_REQUIRED"
    with pytest.raises(GuardError) as e:
        g.effect_complete("shared-effect", "a1", mission_id="m2")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"
    assert g.effect_complete("shared-effect", "a1", mission_id="m1")["state"] == "APPLIED"
    with pytest.raises(GuardError) as e:
        g.effect_status("shared-effect", mission_id="m2")
    assert e.value.code == "EFFECT_MISSION_MISMATCH"
