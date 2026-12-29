"""R-11: calibrate the eight policy hard-cap values from real history.

No number is invented: every cap is derived by a stated rule from the P0
defect-trend ledger and recorded historical costs (G0 disposable run + P0
session/review totals).  Incremental verification (delta review + receipt
reuse) is the default; terminal acceptance always runs the full suite.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING

SCHEMA_VERSION = 1
COST_HISTORY_REL = "evidence/p1-pev3/COST-HISTORY.json"
DEFECT_TREND_REL = "evidence/p1-pev3/DEFECT-TREND-P1-SOURCE.tsv"
CALIBRATION_REL = "evidence/p1-pev3/BUDGET-CALIBRATION.json"
OVERLAY_REL = "core/policies/aes-owner-policy-pack.v1.0.p1-budget-calibration.json"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _cjson(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(obj: Any) -> str:
    return _sha(_cjson(obj).encode("utf-8"))


def derive_caps(trend_rows: list[dict[str, str]], history: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    round_wall = 0.0
    round_tokens = 0
    reopen_events = 0
    for r in trend_rows:
        try:
            round_wall = max(round_wall, float(r.get("wall_s") or 0))
        except ValueError:
            pass
        cost = str(r.get("cost") or "")
        if "tokens=" in cost:
            try:
                round_tokens = max(round_tokens, int(cost.split("tokens=")[1].split(";")[0]))
            except ValueError:
                pass
        try:
            reopen_events += int(r.get("reopened") or 0)
        except ValueError:
            pass
    observed_rounds = len(trend_rows)
    g0 = history["g0_baseline"]
    sess = history["p0_session"]
    tokens_single = math.ceil(1.5 * max(sess["tokens_used"], g0["tokens_max"]) / 100000) * 100000
    tokens_cum = math.ceil(2.0 * sess["tokens_used"] / 100000) * 100000
    tool_single = max(60, math.ceil(1.5 * g0["tool_calls_max"] / 10) * 10)
    tool_cum = tool_single * 3
    wall_single = math.ceil(1.5 * max(round_wall, g0["wall_seconds_max"]) / 60) * 60
    wall_cum = math.ceil(1.25 * sess["wall_seconds_used"] / 60) * 60
    ver_single = max(1, math.ceil(observed_rounds / 2))
    ver_cum = max(ver_single, observed_rounds + reopen_events)
    caps = {
        "tokens_host_measured": {"single_max": tokens_single, "cumulative_max": tokens_cum},
        "tool_calls": {"single_max": tool_single, "cumulative_max": tool_cum},
        "verification_passes": {"single_max": ver_single, "cumulative_max": ver_cum},
        "wall_seconds": {"single_max": wall_single, "cumulative_max": wall_cum},
    }
    meta = {
        "status": "CALIBRATED",
        "source": "P1_DEFECT_TREND_AND_HISTORICAL_COST_2026-12-28",
        "measured_session_tokens_max": sess["tokens_used"],
        "measured_session_wall_seconds_max": sess["wall_seconds_used"],
        "measured_review_round_wall_seconds_max": round_wall,
        "measured_review_round_tokens_max": round_tokens,
        "g0_tokens_max": g0["tokens_max"],
        "g0_tool_calls_max": g0["tool_calls_max"],
        "g0_wall_seconds_max": g0["wall_seconds_max"],
        "token_rule": "single=ceil(1.5*max(session_tokens,g0)/100000)*100000; cumulative=ceil(2.0*session_tokens/100000)*100000",
        "wall_rule": "single=ceil(1.5*max(round_wall,g0_wall)/60)*60; cumulative=ceil(1.25*session_wall/60)*60",
        "tool_rule": "single=max(60,ceil(1.5*g0_tool/10)*10); cumulative=3*single",
        "observed_review_rounds": observed_rounds,
        "observed_reopen_events": reopen_events,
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
    return caps, meta


def decide_verification(*, terminal: bool, subject_changed: bool,
                        receipt_subject_matches: bool,
                        grade: str = "S") -> dict[str, Any]:
    """Incremental verification default; terminal full suite is never skipped."""
    if terminal:
        return {"mode": "FULL_TERMINAL", "full_suite": True, "delta_review": True,
                "receipt_reuse": False, "reason": "TERMINAL_ACCEPTANCE_FULL_SUITE_NOT_SKIPPED"}
    if subject_changed or not receipt_subject_matches:
        return {"mode": "INCREMENTAL_RECOMPUTE", "full_suite": False, "delta_review": True,
                "receipt_reuse": False,
                "scope": "affected_closure+fixed_sentinel",
                "reason": "SUBJECT_CHANGED_OR_RECEIPT_MISMATCH"}
    return {"mode": "DELTA_REVIEW_WITH_RECEIPT_REUSE", "full_suite": False,
            "delta_review": True, "receipt_reuse": True,
            "scope": "affected_closure+fixed_sentinel",
            "reason": "SAME_SUBJECT_RECEIPT_REUSE_DEFAULT"}


def load_history(root: str | Path) -> tuple[list[dict[str, str]], dict[str, Any]]:
    rootp = Path(root)
    hist = json.loads((rootp / COST_HISTORY_REL).read_text(encoding="utf-8"))
    with (rootp / DEFECT_TREND_REL).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    return rows, hist


def build_calibration(root: str | Path) -> dict[str, Any]:
    rootp = Path(root)
    rows, hist = load_history(rootp)
    caps, meta = derive_caps(rows, hist)
    doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "AES_PEV3_BUDGET_CALIBRATION",
        "created_at": "2026-12-28T00:00:00Z",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "hard_caps": caps,
        "calibration": meta,
        "sources": {
            "defect_trend": {"rel": DEFECT_TREND_REL,
                             "sha256": _sha((rootp / DEFECT_TREND_REL).read_bytes()),
                             "rows": len(rows)},
            "cost_history": {"rel": COST_HISTORY_REL,
                             "sha256": _sha((rootp / COST_HISTORY_REL).read_bytes())},
        },
        "incremental_verification": {
            "default": "DELTA_REVIEW_WITH_RECEIPT_REUSE",
            "receipt_reuse_requires_same_subject_digest": True,
            "terminal_acceptance_full_suite": True,
            "full_suite_skippable": False,
        },
    }
    doc["calibration_digest"] = _digest(doc)
    return doc


def write_calibration(root: str | Path) -> dict[str, Any]:
    rootp = Path(root)
    doc = build_calibration(rootp)
    cal = rootp / CALIBRATION_REL
    cal.parent.mkdir(parents=True, exist_ok=True)
    cal.write_bytes((json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    overlay = {
        "schema_version": 1,
        "kind": "AES_POLICY_BUDGET_CALIBRATION_OVERLAY",
        "additive": True,
        "base_policy_ref": "core/policies/aes-owner-policy-pack.v1.0.json",
        "base_policy_digest": "95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938",
        "calibration_ref": CALIBRATION_REL,
        "calibration_digest": doc["calibration_digest"],
        "hard_caps": doc["hard_caps"],
        "calibration": doc["calibration"],
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    overlay["overlay_digest"] = _digest(overlay)
    op = rootp / OVERLAY_REL
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_bytes((json.dumps(overlay, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return doc


__all__ = ["build_calibration", "decide_verification", "derive_caps",
           "load_history", "write_calibration"]
