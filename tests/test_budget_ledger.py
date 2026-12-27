"""WP-PP-06 anti-splitting budget ledger acceptance tests."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = AES_ROOT / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def _calibrated(doc, unit="tool_calls", single=100, cumulative=100, rolling=None):
    cal = copy.deepcopy(doc)
    cal["budget_model"]["hard_caps"][unit] = {"single_max": single, "cumulative_max": cumulative}
    if rolling is not None:
        cal["budget_model"]["scope"]["rolling_window_hours"] = rolling
    return cal, pe.policy_digest_of(cal)


def _rows(ledger):
    return ledger.con.execute("SELECT COUNT(*) AS n FROM budget_charges").fetchone()["n"]


def test_wp_wp_pp_06(policy):
    doc, digest = policy
    ledger = pr.BudgetLedger(doc, digest)
    try:
        # uncalibrated caps stay null; four units recorded
        assert ledger.usage("M-0")["rolling_window_hours"] is None
        for unit in ("wall_seconds", "tool_calls", "tokens_host_measured", "verification_passes"):
            r = ledger.reserve(mission_id="M-0", unit=unit, amount=2.0, charge_id=f"u-{unit}", now=1.0)
            assert r["allowed"] is True
            assert r["state"] == "RESERVED"  # reservation before charge
            assert pr.verify_receipt_digest(r["reservation"], kind="AES_BUDGET_RESERVATION_RECEIPT_V1")
            charged = ledger.charge(f"u-{unit}", 1.5, now=2.0)
            assert charged["state"] == "CHARGED"
            assert pr.verify_receipt_digest(charged["receipt"], kind="AES_BUDGET_CHARGE_RECEIPT_V1")
        u = ledger.usage("M-0", now=3.0)
        for unit in u["units"]:
            assert u["units"][unit]["cumulative_used"] == 1.5
            assert u["units"][unit]["single_used"] == 1.5
            assert u["units"][unit]["rolling_used"] is None
            assert u["units"][unit]["rolling_status"] == "NOT_MEASURED_WINDOW_NULL"
        # hard cap null -> huge usage does not invent a threshold
        big = ledger.reserve(mission_id="M-0", unit="tool_calls", amount=10**12, charge_id="big", now=4.0)
        assert big["allowed"] is True
    finally:
        ledger.close()

    cal, cdig = _calibrated(doc)
    bl = pr.BudgetLedger(cal, cdig)
    try:
        # anti-splitting across rename/subagent/retry
        a = bl.reserve(mission_id="M-ROOT", unit="tool_calls", amount=60, charge_id="a1", now=1.0)
        assert a["allowed"] is True
        b = bl.reserve(
            mission_id="M-CHILD-RENAMED",
            unit="tool_calls",
            amount=60,
            parent_mission_id="M-ROOT",
            agent_id="subagent-x",
            lane_id="lane-2",
            retry=True,
            charge_id="a2",
            now=2.0,
        )
        assert b["overrun"] is True
        assert b["decision"] == "ESCALATE_HOLD"
        assert b["owner_facing"] is True
        assert b["exception_class"] == "BUDGET_OVERRUN"
        assert b["further_side_effects_allowed"] is False
        assert pr.verify_receipt_digest(b["proposed_clause"], kind="AES_BUDGET_OVERRUN_CLAUSE_V1")
        assert b["proposed_clause"]["safe_default"] == "STOP_AND_HOLD_FAIL_CLOSED"
        assert b["proposed_clause"]["hard_cap_overridable_by_approval"] is False
        assert _rows(bl) == 1  # zero further side effects
        # further effect attempt on overrun root still blocked with no new row
        c = bl.reserve(mission_id="M-ROOT", unit="tool_calls", amount=1, charge_id="a3", now=3.0)
        assert c["overrun"] is True and c["further_side_effects_allowed"] is False
        assert _rows(bl) == 1
        assert bl.budget_state("M-ROOT")["state"] == "OVERRUN"
        # unknown cost conservatively reserves remaining cap
        tok_unknown = bl.issue_root_binding("M-UNKNOWN")
        unk = bl.reserve(mission_id="M-UNKNOWN", unit="tool_calls", amount=None,
                         charge_id="unk", now=1.0, root_binding=tok_unknown)
        assert unk["allowed"] is True and unk["state"] == "RESERVED_UNKNOWN"
        uu = bl.usage("M-UNKNOWN", now=2.0)
        assert uu["units"]["tool_calls"]["cumulative_used"] is None  # missing/null, not 0
        assert uu["units"]["tool_calls"]["conservative_reserved"] == 100.0
        next_res = bl.reserve(mission_id="M-UNKNOWN", unit="tool_calls", amount=1, charge_id="unk2", now=3.0)
        assert next_res["overrun"] is True
        # unrelated mission independent
        tok_other = bl.issue_root_binding("M-OTHER")
        other = bl.reserve(mission_id="M-OTHER", unit="tool_calls", amount=10,
                           charge_id="other1", now=1.0, root_binding=tok_other)
        assert other["allowed"] is True
        # R2-B04: unlinked rename cannot split the sole root; arbitrary
        # budget_root or a new self-root without a trusted binding is denied.
        bl_split = pr.BudgetLedger(cal, cdig)
        try:
            assert bl_split.reserve(
                mission_id="M-R2-ROOT", unit="tool_calls", amount=60,
                charge_id="r2-a", now=1.0)["allowed"] is True
            renamed = bl_split.reserve(
                mission_id="M-R2-ROOT-RENAMED", unit="tool_calls", amount=60,
                charge_id="r2-b", now=2.0)
            assert renamed["overrun"] is True
            with pytest.raises(pr.PolicyRuntimeError) as e1:
                bl_split.reserve(mission_id="M-R2-UNBOUND", unit="tool_calls",
                                 budget_root="M-R2-ROOT", amount=1,
                                 charge_id="r2-c", now=3.0)
            assert e1.value.code == "BUDGET_ROOT_BINDING_REQUIRED"
            with pytest.raises(pr.PolicyRuntimeError) as e2:
                bl_split.reserve(mission_id="M-R2-NEW-ROOT", unit="tool_calls",
                                 budget_root="M-R2-NEW-ROOT", amount=1,
                                 charge_id="r2-d", now=4.0)
            assert e2.value.code == "BUDGET_ROOT_BINDING_REQUIRED"
        finally:
            bl_split.close()
    finally:
        bl.close()


def test_ac_aes_423(policy):
    doc, digest = policy
    # caps null until G0 calibration
    assert all(
        cap == {"single_max": None, "cumulative_max": None}
        for cap in doc["budget_model"]["hard_caps"].values()
    )
    assert doc["budget_model"]["calibration"]["values_adopted"] is False
    cal, cdig = _calibrated(doc, single=100, cumulative=100)
    ledger = pr.BudgetLedger(cal, cdig)
    try:
        # split by rename + subagent still aggregates
        r1 = ledger.reserve(
            mission_id="M-423",
            unit="tool_calls",
            amount=55,
            agent_id="main",
            charge_id="x1",
            now=1.0,
        )
        r2 = ledger.reserve(
            mission_id="M-423-renamed",
            unit="tool_calls",
            amount=45,
            parent_mission_id="M-423",
            agent_id="subagent",
            retry=True,
            charge_id="x2",
            now=2.0,
        )
        assert r1["allowed"] is True and r2["allowed"] is True
        usage = ledger.usage("M-423", now=2.0)
        assert usage["budget_root"] == "M-423"
        assert usage["units"]["tool_calls"]["cumulative_used"] == 100.0
        r3 = ledger.reserve(
            mission_id="M-423-retry",
            unit="tool_calls",
            amount=1,
            parent_mission_id="M-423",
            retry=True,
            charge_id="x3",
            now=3.0,
        )
        assert r3["overrun"] is True and r3["further_side_effects_allowed"] is False
        assert _rows(ledger) == 2
        # unknown cost reserves conservatively
        cal2, cdig2 = _calibrated(doc, unit="wall_seconds", single=50, cumulative=200)
        ledger2 = pr.BudgetLedger(cal2, cdig2)
        try:
            unk = ledger2.reserve(mission_id="M-423-UNK", unit="wall_seconds", amount=None, charge_id="u1", now=1.0)
            assert unk["allowed"] is True and unk["state"] == "RESERVED_UNKNOWN"
            usage2 = ledger2.usage("M-423-UNK", now=1.0)
            assert usage2["units"]["wall_seconds"]["unknown_reservations"] == 1
            assert usage2["units"]["wall_seconds"]["cumulative_used"] is None
            assert usage2["units"]["wall_seconds"]["conservative_reserved"] == 200.0
            blocked = ledger2.reserve(mission_id="M-423-UNK", unit="wall_seconds", amount=1, charge_id="u2", now=2.0)
            assert blocked["overrun"] is True and blocked["decision"] == "ESCALATE_HOLD"
        finally:
            ledger2.close()
        # overrun produces owner-facing proposed clause and zero further side effects
        clause = r3["proposed_clause"]
        assert clause["owner_facing"] is True
        assert clause["proposed_clause_kind"] == "RAISE_HARD_CAP_OR_SCOPE_DOWN"
        assert clause["further_side_effects_allowed"] is False
        assert clause["plain_language_zh"]
        assert r3["decision"] == "ESCALATE_HOLD"
        assert r3["routing"] == "ESCALATE_OWNER"
        rows_after = _rows(ledger)
        again = ledger.reserve(mission_id="M-423", unit="tool_calls", amount=1, charge_id="x4", now=4.0)
        assert again["overrun"] is True
        assert _rows(ledger) == rows_after
        # malformed inputs fail closed
        with pytest.raises(pr.PolicyRuntimeError):
            ledger.reserve(mission_id="M-423", unit="not_a_unit", amount=1)
        with pytest.raises(pr.PolicyRuntimeError):
            ledger.reserve(mission_id="M-423-NEW", unit="tool_calls", amount=-5)
        with pytest.raises(pr.PolicyRuntimeError):
            ledger.charge("missing-charge-id", 1.0)
        neg_ledger = pr.BudgetLedger(doc, digest)
        try:
            assert neg_ledger.reserve(mission_id="M-NEG", unit="tool_calls", amount=1, charge_id="neg1")["allowed"]
            with pytest.raises(pr.PolicyRuntimeError):
                neg_ledger.charge("neg1", -1.0)
        finally:
            neg_ledger.close()
    finally:
        ledger.close()


def test_single_cumulative_and_rolling_limits(policy):
    doc, _ = policy
    cal, cdig = _calibrated(doc, unit="wall_seconds", single=50, cumulative=100)
    ledger = pr.BudgetLedger(cal, cdig)
    try:
        # single cap
        single_hit = ledger.reserve(mission_id="M-S", unit="wall_seconds", amount=51, charge_id="s1", now=1.0)
        assert single_hit["overrun"] is True
        assert "wall_seconds:single" in single_hit["overrun_hits"]
        # within single, over cumulative
        tok_cum = ledger.issue_root_binding("M-CUM")
        assert ledger.reserve(mission_id="M-CUM", unit="wall_seconds", amount=40,
                              charge_id="s2", now=1.0, root_binding=tok_cum)["allowed"]
        assert ledger.reserve(mission_id="M-CUM", unit="wall_seconds", amount=40,
                              charge_id="s3", now=2.0, root_binding=tok_cum)["allowed"]
        cum_hit = ledger.reserve(mission_id="M-CUM", unit="wall_seconds", amount=40,
                                 charge_id="s4", now=3.0, root_binding=tok_cum)
        assert cum_hit["overrun"] is True
        assert "wall_seconds:cumulative" in cum_hit["overrun_hits"]
    finally:
        ledger.close()
    # rolling window: null uncalibrated vs calibrated window view
    cal_r, cdig_r = _calibrated(doc, unit="wall_seconds", single=50, cumulative=200, rolling=1.0)
    lr = pr.BudgetLedger(cal_r, cdig_r)
    try:
        assert lr.usage("M-R")["rolling_window_hours"] == 1.0
        assert lr.usage("M-R")["rolling_window_status"] == "CALIBRATED"
        assert lr.reserve(mission_id="M-R", unit="wall_seconds", amount=40, charge_id="r1", now=0.0)["allowed"]
        # inside 1h window -> rolling includes both
        assert lr.reserve(mission_id="M-R", unit="wall_seconds", amount=30, charge_id="r2", now=1800.0)["allowed"]
        usage_inside = lr.usage("M-R", now=1800.0)
        assert usage_inside["units"]["wall_seconds"]["rolling_used"] == 70.0
        # after window passes (2h), old r1 falls out; r3 keeps total under cumulative
        assert lr.reserve(mission_id="M-R", unit="wall_seconds", amount=20, charge_id="r3", now=7200.0)["allowed"]
        usage_later = lr.usage("M-R", now=7200.0)
        assert usage_later["units"]["wall_seconds"]["rolling_used"] == 20.0
        assert usage_later["units"]["wall_seconds"]["cumulative_used"] == 90.0
    finally:
        lr.close()


def test_charge_settlement_and_idempotency(policy):
    doc, _ = policy
    cal, cdig = _calibrated(doc, single=100, cumulative=100, rolling=1.0)
    ledger = pr.BudgetLedger(cal, cdig)
    try:
        res = ledger.reserve(mission_id="M-C", unit="tool_calls", amount=60, charge_id="c1", now=0.0)
        assert res["allowed"] is True
        # idempotent reserve does not double count
        again = ledger.reserve(mission_id="M-C", unit="tool_calls", amount=60, charge_id="c1", now=1.0)
        assert again["idempotent"] is True
        assert ledger.usage("M-C", now=1.0)["units"]["tool_calls"]["cumulative_used"] == 60.0
        # charge within cap
        ch = ledger.charge("c1", 55, now=2.0)
        assert ch["state"] == "CHARGED"
        assert ledger.charge("c1", 55, now=3.0)["idempotent"] is True
        # reserve + actual charge above cap -> overrun and zero further side effects
        res2 = ledger.reserve(mission_id="M-C", unit="tool_calls", amount=40, charge_id="c2", now=4.0)
        assert res2["allowed"] is True
        over = ledger.charge("c2", 60, now=5.0)
        assert over["overrun"] is True
        assert over["decision"] == "ESCALATE_HOLD"
        assert ledger.budget_state("M-C")["state"] == "OVERRUN"
        before = _rows(ledger)
        blocked = ledger.reserve(mission_id="M-C", unit="tool_calls", amount=1, charge_id="c3", now=6.0)
        assert blocked["overrun"] is True
        assert _rows(ledger) == before
    finally:
        ledger.close()
