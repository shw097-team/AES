"""WP-JS-01 Stopping Rules: sealed policy, budgets, progress, family, UNKNOWN, degrade."""
import json

import pytest

from aes.r21 import runtime_loops as rl
from aes.r21.common import R21Error, seal, verify_seal, write_json


def _policy(**over):
    base = {
        "mission_id": "R21-STOP",
        "outcome_predicate_digest": "a" * 64,
        "allowed_verifiers": ["pytest", "acceptance-gate"],
        "budgets": {
            "steps": 5, "rounds": 3, "tool_calls": 10,
            "tokens": 1000, "wall_s": 60, "cost": 2.0,
        },
        "wrap_up_reserve": {
            "steps": 1, "rounds": 0, "tool_calls": 1,
            "tokens": 100, "wall_s": 5, "cost": 0.2,
        },
        "single_call_caps": {"cost": 1.0, "tokens": 600},
        "rolling": {"window_s": 100, "caps": {"cost": 1.5}},
        "progress_max_repeats": 2,
        "max_strategy_switches": 1,
        "family_limit": 2,
    }
    base.update(over)
    return rl.seal_loop_policy(base)


def _acceptance(**over):
    base = {
        "verdict": "PASS",
        "acceptance_digest": "b" * 64,
        "predicate_digest": "a" * 64,
        "verifier": "pytest",
    }
    base.update(over)
    return seal(base)


def test_wp_wp_js_01(tmp_path):
    policy = _policy()
    assert policy["kind"] == "AES_LOOP_POLICY_V1"
    rl.verify_loop_policy(policy)
    # unsealed/tampered policy refused
    bad_policy = dict(policy)
    bad_policy["budgets"] = dict(policy["budgets"], cost=999)
    with pytest.raises(R21Error):
        rl.StopController(bad_policy)

    ctrl = rl.StopController(policy)
    # reserve/charge before step
    charge = ctrl.reserve_and_charge({"steps": 1, "tokens": 200, "cost": 0.4, "wall_s": 10})
    assert charge["ok"] is True and charge["decision"] == "ALLOW_CHARGE"
    assert charge["zero_side_effects_before_charge"] is True
    # over-budget denied before dispatch, ESCALATE_HOLD + owner-facing proposed clause
    ctrl2 = rl.StopController(policy)
    ok1 = ctrl2.reserve_and_charge({"cost": 0.9, "tokens": 100})
    assert ok1["ok"] is True
    over = ctrl2.reserve_and_charge({"cost": 0.95, "tokens": 100})
    assert over["ok"] is False
    assert over["decision"] == "ESCALATE_HOLD"
    assert over["verdict"] == "STOPPED_BUDGET"
    assert ctrl2.budget_overrun_count == 1
    assert ctrl2.used["cost"] == 0.9  # no charge applied on deny
    receipt = over["receipt"]
    verify_seal(receipt)
    assert receipt["acceptance_digest"] is None
    assert receipt["details"]["zero_side_effects"] is True
    assert "owner_facing_proposed_clause" in receipt["details"]

    # single-call cap enforced
    ctrl3 = rl.StopController(policy)
    cap_hit = ctrl3.reserve_and_charge({"cost": 1.2, "tokens": 10})
    assert cap_hit["ok"] is False and cap_hit["verdict"] == "STOPPED_BUDGET"

    # unknown telemetry is null/UNKNOWN, never zero; conservative reservation holds
    ctrl_unknown = rl.StopController(policy)
    unknown = ctrl_unknown.reserve_and_charge({"tokens": None, "cost": None})
    assert unknown["ok"] is False and unknown["verdict"] == "STOPPED_BUDGET"
    assert ctrl_unknown.telemetry_log[-1]["telemetry_status"] == "UNKNOWN"
    assert ctrl_unknown.telemetry_log[-1]["tokens"] is None
    assert ctrl_unknown.telemetry_log[-1]["cost"] is None
    um = ctrl_unknown.metrics_receipt()
    assert um["budget_telemetry_missing"] is True
    assert um["budget_telemetry_last_status"] == "UNKNOWN"
    assert um["metrics"]["budget_overrun_count"] == 1

    # repeated signature routes strategy switch then stops without ACCEPTED
    ctrl_sig = rl.StopController(policy)
    result = {"same": True}
    r1 = ctrl_sig.observe_progress({"x": 1, "timestamp": "t1"},
                                   {"do": "patch", "ts": "t1"},
                                   result, "FAIL", "F-SCHEMA")
    assert r1["action"] == "CONTINUE"
    r2 = ctrl_sig.observe_progress({"x": 1, "timestamp": "t2"},
                                   {"do": "patch", "ts": "t2"},
                                   result, "FAIL", "F-SCHEMA")
    assert r2["action"] == "SWITCH_STRATEGY"
    r3 = ctrl_sig.observe_progress({"x": 1, "timestamp": "t3"},
                                   {"do": "patch", "ts": "t3"},
                                   result, "FAIL", "F-SCHEMA")
    assert r3["kind"] == "AES_STOP_DECISION_V1"
    assert r3["verdict"] == "NO_PROGRESS"
    assert r3["acceptance_digest"] is None
    assert ctrl_sig.stagnation_rounds_wasted >= 2
    assert "ACCEPTED" not in ctrl_sig.stop_counts

    # family: second blocking escalates; third same-instance patch denied
    ctrl_fam = rl.StopController(policy)
    b1 = ctrl_fam.family_blocking("F-BUDGET", instance_id="inst-1")
    assert b1["stopped"] is False
    b2 = ctrl_fam.family_blocking("F-BUDGET", instance_id="inst-1")
    assert b2["stopped"] is True
    assert b2["decision"]["verdict"] == "FAMILY_REPEAT"
    assert b2["escalation"]["kind"] == "AES_ESCALATION_RECEIPT"
    other_family = ctrl_fam.family_blocking("F-OTHER", instance_id="inst-1")
    assert other_family["stopped"] is False
    p1 = ctrl_fam.request_family_patch("F-BUDGET", instance_id="inst-1")
    p2 = ctrl_fam.request_family_patch("F-BUDGET", instance_id="inst-1")
    p3 = ctrl_fam.request_family_patch("F-BUDGET", instance_id="inst-1")
    assert p1["ok"] is True and p2["ok"] is True
    assert p3["ok"] is False and p3["error_code"] == "THIRD_FAMILY_PATCH_DENIED"
    assert ctrl_fam.third_family_patch_attempts == 1

    # UNKNOWN effect retry denied; reconcile then NOT_APPLIED retry allowed
    ctrl_eff = rl.StopController(policy)
    eff_receipt = ctrl_eff.record_unknown_effect("EFF-1")
    assert eff_receipt["verdict"] == "EFFECT_UNKNOWN"
    assert eff_receipt["acceptance_digest"] is None
    assert eff_receipt["next_permitted_action"] == ["RECONCILE", "HUMAN_REVIEW"]
    retry_denied = ctrl_eff.request_effect_retry("EFF-1")
    assert retry_denied["ok"] is False
    assert retry_denied["error_code"] == "UNKNOWN_EFFECT_RETRY_DENIED"
    assert ctrl_eff.unknown_effect_retries == 1
    reconcile = seal({"kind": "AES_EFFECT_RECONCILE_RECEIPT", "effect_id": "EFF-1",
                      "state": "NOT_APPLIED"})
    ctrl_eff.reconcile_effect("EFF-1", authoritative_state="NOT_APPLIED", receipt=reconcile)
    retry_ok = ctrl_eff.request_effect_retry("EFF-1")
    assert retry_ok["ok"] is True and retry_ok["decision"] == "ALLOW_ONE_RETRY"

    # ACCEPTED only via outcome predicate receipt with acceptance digest
    ctrl_acc = rl.StopController(policy)
    with pytest.raises(R21Error):
        ctrl_acc.stop("ACCEPTED", reason="string-only")
    accepted = ctrl_acc.outcome_accept(_acceptance())
    assert accepted["verdict"] == "ACCEPTED"
    assert accepted["acceptance_digest"] == "b" * 64
    with pytest.raises(R21Error):
        ctrl_acc.outcome_accept(_acceptance(predicate_digest="c" * 64))
    with pytest.raises(R21Error):
        ctrl_acc.stop("NO_PROGRESS", reason="x", acceptance_digest="b" * 64)
    non_accepted = ctrl_acc.stop("BLOCKED", reason="blocked")
    assert non_accepted["acceptance_digest"] is None

    # epsilon/fixed-point termination only for subsystems with a defined residual
    assert rl.epsilon_termination_allowed({"metric_type": "none"})["allowed"] is False
    assert rl.epsilon_termination_allowed(
        {"metric_type": "residual", "residual_defined": True,
         "certificate_verifier": "symbolic-check"})["allowed"] is True

    # degrade lists omissions/critical invariants/resume cursor and is never ACCEPTED
    ctrl_deg = rl.StopController(policy)
    deg = ctrl_deg.degrade(
        artifact_digest="d" * 64,
        completed=["step-1"],
        omitted=["step-2", "step-3"],
        critical_invariants={"scope_fence": "PRESERVED", "evidence_chain": "PRESERVED"},
        resume_cursor="cursor-step-2",
        cannot_auto_resume_reason="budget reserve exhausted; owner review required",
    )
    assert deg["verdict"] == "DEGRADED_PARTIAL"
    assert deg["decision"]["acceptance_digest"] is None
    details = deg["decision"]["details"]
    for field in ("artifact_digest", "completed", "omitted", "critical_invariants",
                  "resume_cursor", "cannot_auto_resume_reason"):
        assert field in details
    bad_deg = ctrl_deg.degrade(
        artifact_digest="d" * 64, completed=["step-1"], omitted=[],
        critical_invariants={"scope_fence": "BROKEN"},
        resume_cursor="", cannot_auto_resume_reason="")
    assert bad_deg["verdict"] == "BLOCKED"
    assert bad_deg["decision"]["acceptance_digest"] is None

    # escalation receipts for host-blocked and exhausted; coverage measured
    ctrl_esc = rl.StopController(policy)
    hb = ctrl_esc.host_blocked("host hook absent")
    assert hb["decision"]["verdict"] == "BLOCKED"
    assert hb["escalation"]["reason"] == "HOST_BLOCKED"
    ex = ctrl_esc.exhausted("strategy budget exhausted")
    assert ex["decision"]["verdict"] == "HUMAN_ESCALATION"
    assert ex["escalation"]["reason"] == "EXHAUSTED"
    mrec = ctrl_esc.metrics_receipt()
    assert mrec["metrics"]["escalation_receipt_coverage"] == 1.0
    for key in ("stop_reason_distribution", "budget_overrun_count",
                "stagnation_rounds_wasted", "third_family_patch_attempts",
                "unknown_effect_retries", "escalation_receipt_coverage"):
        assert key in mrec["metrics"]
    rl.validate_stop_metrics_receipt(mrec)
    tampered = dict(mrec)
    tampered["metrics"] = dict(mrec["metrics"], budget_overrun_count=99)
    with pytest.raises(R21Error):
        rl.validate_stop_metrics_receipt(tampered)
    write_json(tmp_path / "stop-metrics.json", mrec)


def test_ac_aes_349():
    policy = _policy()
    # single call cap -> ESCALATE_HOLD + proposed clause, no further effect
    ctrl = rl.StopController(policy)
    before = dict(ctrl.used)
    res = ctrl.reserve_and_charge({"cost": 1.5})
    assert res["ok"] is False and res["decision"] == "ESCALATE_HOLD"
    assert res["receipt"]["details"]["owner_facing_proposed_clause"]
    assert ctrl.used == before
    assert len(ctrl.charges) == 0
    # cumulative + split/rename/subagent does not reset cumulative
    ctrl2 = rl.StopController(policy)
    assert ctrl2.reserve_and_charge({"cost": 0.6}, root_id="ROOT", alias="a")["ok"]
    assert ctrl2.reserve_and_charge({"cost": 0.6}, root_id="ROOT", alias="b")["ok"]
    split = ctrl2.reserve_and_charge(
        {"cost": 0.7}, root_id="ROOT", alias="renamed-child", subagent=True,
        parent_root_id="ROOT")
    assert split["ok"] is False and split["verdict"] == "STOPPED_BUDGET"
    assert ctrl2.aggregate_used["ROOT"]["cost"] == 1.2
    # rolling window cap
    ctrl3 = rl.StopController(policy)
    assert ctrl3.reserve_and_charge({"cost": 0.7}, now=0.0)["ok"]
    assert ctrl3.reserve_and_charge({"cost": 0.7}, now=1.0)["ok"]
    roll = ctrl3.reserve_and_charge({"cost": 0.2}, now=2.0)
    assert roll["ok"] is False
    assert roll["verdict"] == "STOPPED_BUDGET"
    # unknown cost reserves conservatively and is not treated as zero
    ctrl4 = rl.StopController(policy)
    unknown = ctrl4.reserve_and_charge({"tokens": None, "cost": None})
    assert unknown["ok"] is False
    assert ctrl4.telemetry_log[-1]["telemetry_status"] == "UNKNOWN"
    assert ctrl4.telemetry_log[-1]["tokens"] is None
    assert ctrl4.telemetry_log[-1]["cost"] is None
    assert ctrl4.budget_overrun_count >= 1


def test_ac_aes_350():
    policy = _policy()
    ctrl = rl.StopController(policy)
    # BLOCKED_UNKNOWN only allows RECONCILE or HUMAN path
    unknown_receipt = ctrl.record_unknown_effect("EFF-X")
    assert unknown_receipt["next_permitted_action"] == ["RECONCILE", "HUMAN_REVIEW"]
    retry = ctrl.request_effect_retry("EFF-X")
    assert retry["ok"] is False
    assert retry["next_permitted_action"] == ["RECONCILE", "HUMAN_REVIEW"]
    # family third same-instance patch blocked
    assert ctrl.request_family_patch("F1", instance_id="I1")["ok"] is True
    assert ctrl.request_family_patch("F1", instance_id="I1")["ok"] is True
    third = ctrl.request_family_patch("F1", instance_id="I1")
    assert third["ok"] is False
    assert third["error_code"] == "THIRD_FAMILY_PATCH_DENIED"
    assert third["verdict"] == "FAMILY_REPEAT"
    # non-outcome-predicate verdicts always carry acceptance_digest=null
    for verdict in rl.ALLOWED_STOP_VERDICTS:
        rec = ctrl.stop(verdict, reason="test")
        assert rec["acceptance_digest"] is None
    with pytest.raises(R21Error):
        ctrl.stop("ACCEPTED", reason="no receipt")
    # only outcome predicate PASS can accept
    accepted = ctrl.outcome_accept(_acceptance())
    assert accepted["verdict"] == "ACCEPTED" and accepted["acceptance_digest"] == "b" * 64
    with pytest.raises(R21Error):
        ctrl.outcome_accept({"verdict": "PASS", "acceptance_digest": "b" * 64})


def test_ac_aes_351():
    ctrl = rl.StopController(_policy())
    result = ctrl.degrade(
        artifact_digest="1" * 64,
        completed=["a", "b"],
        omitted=["c"],
        critical_invariants={"evidence_chain": "PRESERVED", "scope_fence": "PRESERVED"},
        resume_cursor="cursor:c",
        cannot_auto_resume_reason="owner approval required",
    )
    assert result["verdict"] == "DEGRADED_PARTIAL"
    receipt = result["decision"]
    assert receipt["verdict"] != "ACCEPTED"
    assert receipt["acceptance_digest"] is None
    details = receipt["details"]
    assert details["artifact_digest"] == "1" * 64
    assert details["completed"] == ["a", "b"]
    assert details["omitted"] == ["c"]
    assert details["critical_invariants"]["scope_fence"] == "PRESERVED"
    assert details["resume_cursor"] == "cursor:c"
    assert details["cannot_auto_resume_reason"] == "owner approval required"
    # broken critical invariant -> BLOCKED, not DEGRADED_PARTIAL, never ACCEPTED
    broken = ctrl.degrade(
        artifact_digest="1" * 64, completed=["a"], omitted=["b"],
        critical_invariants={"scope_fence": "BROKEN"},
        resume_cursor="cursor:b", cannot_auto_resume_reason="needs owner")
    assert broken["verdict"] == "BLOCKED"
    assert broken["decision"]["verdict"] == "BLOCKED"
    assert broken["decision"]["acceptance_digest"] is None
    # missing omissions/cursor also blocked
    missing = ctrl.degrade(
        artifact_digest="1" * 64, completed=["a"], omitted=[],
        critical_invariants={"scope_fence": "PRESERVED"},
        resume_cursor=None, cannot_auto_resume_reason=None)
    assert missing["verdict"] == "BLOCKED"


def test_ac_aes_412(tmp_path):
    policy = _policy()
    ctrl = rl.StopController(policy)
    # third same-family patch denied
    assert ctrl.request_family_patch("F-1", instance_id="I-1")["ok"]
    assert ctrl.request_family_patch("F-1", instance_id="I-1")["ok"]
    assert ctrl.request_family_patch("F-1", instance_id="I-1")["ok"] is False
    # repeated signature routes strategy switch then stops without ACCEPTED
    action = {"tool": "patch", "file": "x.py"}
    result = {"diff": "same"}
    r1 = ctrl.observe_progress("s", action, result, "FAIL", "F-SIG")
    r2 = ctrl.observe_progress("s", action, result, "FAIL", "F-SIG")
    r3 = ctrl.observe_progress("s", action, result, "FAIL", "F-SIG")
    assert r1["action"] == "CONTINUE"
    assert r2["action"] == "SWITCH_STRATEGY"
    assert r3["kind"] == "AES_STOP_DECISION_V1"
    assert r3["verdict"] == "NO_PROGRESS"
    assert r3["acceptance_digest"] is None
    # over-budget call denied before dispatch
    over = ctrl.reserve_and_charge({"cost": 1.9})
    assert over["ok"] is False and over["verdict"] == "STOPPED_BUDGET"
    assert ctrl.used["cost"] == 0
    # unknown effect retry denied
    ctrl.record_unknown_effect("EFF-9")
    retry = ctrl.request_effect_retry("EFF-9")
    assert retry["ok"] is False and retry["error_code"] == "UNKNOWN_EFFECT_RETRY_DENIED"
    # budget telemetry missing is null/UNKNOWN, not 0
    ctrl4 = rl.StopController(policy)
    ctrl4.reserve_and_charge({"tokens": None})
    assert ctrl4.telemetry_log[-1]["tokens"] is None
    assert ctrl4.telemetry_log[-1]["telemetry_status"] == "UNKNOWN"
    # ACCEPTED requires acceptance digest
    with pytest.raises(R21Error):
        ctrl4.stop("ACCEPTED", reason="no digest")
    ok = ctrl4.outcome_accept(_acceptance(acceptance_digest="e" * 64))
    assert ok["verdict"] == "ACCEPTED" and ok["acceptance_digest"] == "e" * 64
    # degrade never accepted
    ctrl5 = rl.StopController(policy)
    deg = ctrl5.degrade(
        artifact_digest="2" * 64, completed=["x"], omitted=["y"],
        critical_invariants={"scope": "PRESERVED"}, resume_cursor="c",
        cannot_auto_resume_reason="owner")
    assert deg["verdict"] == "DEGRADED_PARTIAL"
    assert deg["decision"]["acceptance_digest"] is None
    # escalation receipts for exhausted/unknown/host-blocked
    for esc_kind in ("host_blocked", "exhausted"):
        c = rl.StopController(policy)
        if esc_kind == "host_blocked":
            out = c.host_blocked("no host hook")
            assert out["escalation"]["reason"] == "HOST_BLOCKED"
        else:
            out = c.exhausted("rounds exhausted")
            assert out["escalation"]["reason"] == "EXHAUSTED"
        assert out["decision"]["acceptance_digest"] is None
        m = c.metrics_receipt()
        assert m["metrics"]["escalation_receipt_coverage"] == 1.0
        rl.validate_stop_metrics_receipt(m)
    c = rl.StopController(policy)
    unk = c.record_unknown_effect("EFF-ESC")
    esc = c.escalation_receipt("UNKNOWN_EFFECT", state={"effect": "EFF-ESC"},
                               permitted_actions=["RECONCILE", "HUMAN_REVIEW"])
    assert esc["kind"] == "AES_ESCALATION_RECEIPT"
    verify_seal(esc)
    assert unk["verdict"] == "EFFECT_UNKNOWN"
    m = c.metrics_receipt()
    assert all(key in m["metrics"] for key in (
        "stop_reason_distribution", "budget_overrun_count", "stagnation_rounds_wasted",
        "third_family_patch_attempts", "unknown_effect_retries", "escalation_receipt_coverage"))
    assert m["metrics"]["stop_reason_distribution"].get("EFFECT_UNKNOWN", 0) >= 1
    assert ctrl.metrics_receipt()["metrics"]["third_family_patch_attempts"] >= 1
    write_json(tmp_path / "ac412-metrics.json", m)


def test_stop_controller_cannot_reset_root_by_rename_or_mismatched_parent():
    """R2-B04 regression: root binding is controller-wide, not per alias."""
    ctrl = rl.StopController(_policy())
    first = ctrl.reserve_and_charge({"cost": 0.6}, root_id="R1", alias="main")
    assert first["ok"] is True
    renamed = ctrl.reserve_and_charge(
        {"cost": 0.5}, root_id="R1-RENAMED", alias="renamed-child")
    assert renamed["ok"] is True
    assert "R1-RENAMED" not in ctrl.aggregate_used
    assert ctrl.aggregate_used["R1"]["cost"] == 1.1
    with pytest.raises(R21Error) as exc:
        ctrl.reserve_and_charge(
            {"cost": 0.1}, root_id="R1-RENAMED",
            parent_root_id="OTHER-ROOT")
    assert exc.value.code == "ROOT_BINDING_CONFLICT"
