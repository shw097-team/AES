"""R-11 tests: 8 hard caps calibrated from defect trend + cost history."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aes.r23 import budget_calibration as bc
from aes.r23 import policy_defaults as pd
from aes.r23 import run_facade

REPO = Path(__file__).resolve().parents[1]


def test_eight_caps_derived_from_real_history_and_landed():
    doc = bc.write_calibration(REPO)
    assert doc["hard_caps"] == pd.PEV3_CALIBRATED_HARD_CAPS
    assert doc["calibration"] == pd.PEV3_CALIBRATED_META
    values = [v for unit in doc["hard_caps"].values() for v in unit.values()]
    assert len(values) == 8 and all(isinstance(v, int) and v > 0 for v in values)
    # Derived numbers match the stated rules from real P0 artifacts.
    assert doc["hard_caps"]["tokens_host_measured"] == {
        "single_max": 8200000, "cumulative_max": 10900000}
    assert doc["hard_caps"]["wall_seconds"] == {
        "single_max": 4080, "cumulative_max": 22260}
    assert doc["sources"]["defect_trend"]["rows"] >= 6
    assert doc["sources"]["defect_trend"]["sha256"] == hashlib.sha256(
        (REPO / bc.DEFECT_TREND_REL).read_bytes()).hexdigest()
    assert doc["sources"]["cost_history"]["sha256"] == hashlib.sha256(
        (REPO / bc.COST_HISTORY_REL).read_bytes()).hexdigest()
    # Calibration overlay is separate/additive; base policy digest preserved.
    overlay = json.loads((REPO / bc.OVERLAY_REL).read_text(encoding="utf-8"))
    assert overlay["additive"] is True
    assert overlay["base_policy_digest"] == "95f3faf4ea033a4fbb82faba74609aec6f221aba6f4fbe52be9195f7ed015938"
    assert overlay["hard_caps"] == doc["hard_caps"]
    od = dict(overlay)
    dg = od.pop("overlay_digest")
    assert dg == hashlib.sha256(json.dumps(od, sort_keys=True, separators=(",", ":"),
                                           ensure_ascii=False).encode()).hexdigest()
    # Existing P0 G0 constants are untouched (legacy tests/fixtures remain valid).
    assert pd.G0_CALIBRATED_HARD_CAPS["tokens_host_measured"]["single_max"] == 900000
    assert pd.G0_CALIBRATED_META["status"] == "G0_BASELINE_CALIBRATED"


def test_calibrated_view_status_and_boundary_enforcement():
    policy, _digest, _pin = __import__("aes.r21.policy_runtime", fromlist=["x"]).load_pinned_policy()
    view = pd.pev3_calibrated_policy_view(policy)
    st = pd.calibration_status(view)
    assert st["ok"] is True and st["null_cap_count"] == 0 and st["code"] == "CALIBRATED"
    caps = pd.PEV3_CALIBRATED_HARD_CAPS
    assert pd.budget_exceeded(caps, wall_seconds=4080, tool_calls=60, tokens=8200000) == []
    assert pd.budget_exceeded(caps, wall_seconds=4081, tool_calls=61, tokens=8200001) == [
        "wall_seconds", "tool_calls", "tokens_host_measured"]


def test_incremental_default_and_terminal_full_suite_never_skipped():
    inc = bc.decide_verification(terminal=False, subject_changed=False,
                                 receipt_subject_matches=True)
    assert inc["mode"] == "DELTA_REVIEW_WITH_RECEIPT_REUSE"
    assert inc["delta_review"] is True and inc["receipt_reuse"] is True
    assert bc.decide_verification(terminal=False, subject_changed=True,
                                  receipt_subject_matches=True)["mode"] == "INCREMENTAL_RECOMPUTE"
    assert bc.decide_verification(terminal=False, subject_changed=False,
                                  receipt_subject_matches=False)["receipt_reuse"] is False
    term = bc.decide_verification(terminal=True, subject_changed=False,
                                  receipt_subject_matches=True)
    assert term["mode"] == "FULL_TERMINAL" and term["full_suite"] is True
    assert term["receipt_reuse"] is False


def test_worker_budget_mirror_matches_plugin_dist_bytes():
    a = REPO / "bootstrap/run_custody_worker.py"
    b = REPO / "plugin-dist/aes/runtime/bootstrap/run_custody_worker.py"
    assert a.read_bytes() == b.read_bytes()
    text = a.read_text(encoding="utf-8")
    for token in ("8200000", "10900000", "4080", "22260",
                  "P1_DEFECT_TREND_AND_HISTORICAL_COST_2026-12-28"):
        assert token in text
    # Verify accepts both legacy G0 fixtures and new calibrated worker receipts.
    assert run_facade.PEV3_CALIBRATED_HARD_CAPS == pd.PEV3_CALIBRATED_HARD_CAPS
