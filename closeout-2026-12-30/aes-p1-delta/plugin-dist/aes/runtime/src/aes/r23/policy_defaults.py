"""Conservative, explicitly UNCALIBRATED policy defaults for r23 P0."""
from __future__ import annotations

import copy
from typing import Any

from . import CLAIM_CEILING

UNCALIBRATED = "UNCALIBRATED_CONSERVATIVE_DEFAULTS"

# Eight null hard-cap values become conservative local defaults.  These are
# deliberately marked UNCALIBRATED; a G0 baseline may calibrate them later.
CONSERVATIVE_HARD_CAPS = {
    "tokens_host_measured": {"single_max": 500000, "cumulative_max": 2000000},
    "tool_calls": {"single_max": 60, "cumulative_max": 180},
    "verification_passes": {"single_max": 3, "cumulative_max": 9},
    "wall_seconds": {"single_max": 900, "cumulative_max": 3600},
}
# G0 baseline calibration from the two real disposable r23 host runs:
# observed max tokens 539,440; conservative rule ceil(1.5 * max / 100k) * 100k
# -> 900,000.  Tool-call/wall caps keep the original conservative values
# because 60/900 already exceed 2x/5x the observed maxima.
G0_CALIBRATED_HARD_CAPS = {
    "tokens_host_measured": {"single_max": 900000, "cumulative_max": 3600000},
    "tool_calls": {"single_max": 60, "cumulative_max": 180},
    "verification_passes": {"single_max": 3, "cumulative_max": 9},
    "wall_seconds": {"single_max": 900, "cumulative_max": 3600},
}
G0_CALIBRATED_META = {
    "status": "G0_BASELINE_CALIBRATED",
    "source": "R23_REAL_DISPOSABLE_G0_RUN_BASELINE",
    "measured_tokens_max": 539440,
    "measured_tool_calls_max": 26,
    "measured_wall_seconds_max": 165.455,
    "token_cap_rule": "ceil(1.5 * max_observed / 100000) * 100000",
    "values_adopted": True,
    "pending_decision_max": 0,
    "approval_ttl_hours": 1,
    "rolling_window_hours": 24,
    "cost_cap_local_usd": 5.0,
    "claim_ceiling": CLAIM_CEILING,
}
PEV3_CALIBRATED_HARD_CAPS = {
    "tokens_host_measured": {"single_max": 8200000, "cumulative_max": 10900000},
    "tool_calls": {"single_max": 60, "cumulative_max": 180},
    "verification_passes": {"single_max": 3, "cumulative_max": 12},
    "wall_seconds": {"single_max": 4080, "cumulative_max": 22260},
}
PEV3_CALIBRATED_META = {
    "status": "CALIBRATED",
    "source": "P1_DEFECT_TREND_AND_HISTORICAL_COST_2026-12-28",
    "measured_session_tokens_max": 5416780,
    "measured_session_wall_seconds_max": 17792,
    "measured_review_round_wall_seconds_max": 2700.0,
    "measured_review_round_tokens_max": 29372873,
    "g0_tokens_max": 539440,
    "g0_tool_calls_max": 26,
    "g0_wall_seconds_max": 165.455,
    "token_rule": "single=ceil(1.5*max(session_tokens,g0)/100000)*100000; cumulative=ceil(2.0*session_tokens/100000)*100000",
    "wall_rule": "single=ceil(1.5*max(round_wall,g0_wall)/60)*60; cumulative=ceil(1.25*session_wall/60)*60",
    "tool_rule": "single=max(60,ceil(1.5*g0_tool/10)*10); cumulative=3*single",
    "observed_review_rounds": 6,
    "observed_reopen_events": 6,
    "verification_rule": "single=ceil(observed_review_rounds/2); cumulative=observed_review_rounds+observed_reopen_events",
    "incremental_verification_default": "DELTA_REVIEW_WITH_RECEIPT_REUSE",
    "terminal_full_suite_required": True,
    "values_adopted": True,
    "pending_decision_max": 0,
    "approval_ttl_hours": 1,
    "rolling_window_hours": 24,
    "cost_cap_local_usd": 5.0,
    "claim_ceiling": CLAIM_CEILING,
}
CONSERVATIVE_META = {
    "status": UNCALIBRATED,
    "source": "AES_P0_R23_CONSERVATIVE_LOCAL_DEFAULT",
    "values_adopted": False,
    "pending_decision_max": 0,
    "approval_ttl_hours": 1,
    "rolling_window_hours": 24,
    "cost_cap_local_usd": 5.0,
    "claim_ceiling": CLAIM_CEILING,
}


def conservative_policy_view(policy: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with conservative caps while preserving sealed bytes."""
    view = copy.deepcopy(policy)
    bm = view.setdefault("budget_model", {})
    bm.setdefault("hard_caps", {})
    for unit, caps in CONSERVATIVE_HARD_CAPS.items():
        bm["hard_caps"][unit] = dict(caps)
    bm["calibration"] = dict(CONSERVATIVE_META)
    bm.setdefault("scope", {})
    bm["scope"]["rolling_window_hours"] = CONSERVATIVE_META["rolling_window_hours"]
    bm["conservative_defaults"] = {
        "status": UNCALIBRATED,
        "pending_decision_max": 0,
        "approval_ttl_hours": 1,
        "cost_cap_local_usd": 5.0,
    }
    return view


def g0_calibrated_policy_view(policy: dict[str, Any]) -> dict[str, Any]:
    """Return the G0-baseline-calibrated view without touching sealed policy."""
    view = copy.deepcopy(policy)
    bm = view.setdefault("budget_model", {})
    bm.setdefault("hard_caps", {})
    for unit, caps in G0_CALIBRATED_HARD_CAPS.items():
        bm["hard_caps"][unit] = dict(caps)
    bm["calibration"] = dict(G0_CALIBRATED_META)
    bm.setdefault("scope", {})
    bm["scope"]["rolling_window_hours"] = G0_CALIBRATED_META["rolling_window_hours"]
    view["g0_calibration"] = dict(G0_CALIBRATED_META)
    return view


def pev3_calibrated_policy_view(policy: dict[str, Any]) -> dict[str, Any]:
    """P1 calibrated view from defect trend + historical cost (additive)."""
    view = copy.deepcopy(policy)
    bm = view.setdefault("budget_model", {})
    bm.setdefault("hard_caps", {})
    for unit, caps in PEV3_CALIBRATED_HARD_CAPS.items():
        bm["hard_caps"][unit] = dict(caps)
    bm["calibration"] = dict(PEV3_CALIBRATED_META)
    bm.setdefault("scope", {})
    bm["scope"]["rolling_window_hours"] = PEV3_CALIBRATED_META["rolling_window_hours"]
    view["pev3_calibration"] = dict(PEV3_CALIBRATED_META)
    return view


def calibration_status(policy: dict[str, Any]) -> dict[str, Any]:
    bm = (policy or {}).get("budget_model") or {}
    caps = bm.get("hard_caps") or {}
    nulls = sorted(
        f"{unit}.{field}"
        for unit, spec in caps.items()
        if isinstance(spec, dict)
        for field in ("single_max", "cumulative_max")
        if spec.get(field) is None
    )
    status = (bm.get("calibration") or {}).get("status", "MISSING")
    calibrated = status in (
        "CALIBRATED_G0", "CALIBRATED", "G0_BASELINE_CALIBRATED",
    ) and not nulls
    return {
        "ok": calibrated,
        "code": "CALIBRATED" if calibrated else "BUDGET_CAPS_UNCALIBRATED",
        "status": status,
        "null_cap_count": len(nulls),
        "null_caps": nulls,
        "claim_ceiling": CLAIM_CEILING,
    }


def gate_status(policy: dict[str, Any]) -> dict[str, Any]:
    """Machine-readable router response; never asks the Owner to decide."""
    result = calibration_status(policy)
    result["owner_decision_required"] = False
    result["default"] = (
        "USE_CONSERVATIVE_UNCALIBRATED_CAPS"
        if result["code"] == "BUDGET_CAPS_UNCALIBRATED"
        else "USE_CALIBRATED_CAPS"
    )
    return result


def budget_exceeded(
    caps: dict[str, Any],
    *,
    wall_seconds: float | None = None,
    tool_calls: int | None = None,
    tokens: float | None = None,
) -> list[str]:
    """Return the exceeded conservative single-run cap units."""
    hits: list[str] = []
    if wall_seconds is not None and wall_seconds > float(
            (caps.get("wall_seconds") or {}).get("single_max", 0)):
        hits.append("wall_seconds")
    if tool_calls is not None and tool_calls > int(
            (caps.get("tool_calls") or {}).get("single_max", 0)):
        hits.append("tool_calls")
    if tokens is not None and tokens > float(
            (caps.get("tokens_host_measured") or {}).get("single_max", 0)):
        hits.append("tokens_host_measured")
    return hits


__all__ = [
    "CONSERVATIVE_HARD_CAPS",
    "CONSERVATIVE_META",
    "G0_CALIBRATED_HARD_CAPS",
    "G0_CALIBRATED_META",
    "PEV3_CALIBRATED_HARD_CAPS",
    "PEV3_CALIBRATED_META",
    "UNCALIBRATED",
    "calibration_status",
    "budget_exceeded",
    "conservative_policy_view",
    "g0_calibrated_policy_view",
    "pev3_calibrated_policy_view",
    "gate_status",
]
