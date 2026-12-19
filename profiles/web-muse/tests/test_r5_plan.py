import time

from web_muse import __version__
from web_muse.plan import (classify_mode, cost_summary, local_leg_disclosure,
                           new_execplan, register_lane, verify_lanes)


def test_r5_version():
    assert __version__ == "0.5.0-web-muse.r5"


def test_mode_classification_ignores_prompt_length():
    assert classify_mode(est_sources=50, cross_document=True) == "exhaustive"
    assert classify_mode(est_sources=20) == "adaptive"
    assert classify_mode(est_sources=2, decomposable=False) == "quick"
    assert classify_mode(stakes="high") == "standard"


def test_lane_floor_and_artifact_binding(tmp_path):
    plan = new_execplan(task_id="t", goal_ref="g", question="q",
                        mode="adaptive")
    assert verify_lanes(plan)["ok"] is False  # floor 2, none registered
    for i in (1, 2):
        art = tmp_path / f"lane{i}.md"
        register_lane(plan, lane_id=f"L{i}", role="research",
                      artifact_path=str(art))
        art.write_text(f"lane {i} findings " * 200, encoding="utf-8")
    result = verify_lanes(plan)
    assert result["ok"] is True
    assert result["receipt_class"] == "TAMPER_EVIDENT_NOT_HOST_RECEIPT"
    assert all(l.get("sha256") for l in plan["lanes"])


def test_lane_mtime_before_register_blocked(tmp_path):
    plan = new_execplan(task_id="t", goal_ref="g", question="q", mode="quick")
    art = tmp_path / "old.md"
    art.write_text("pre-written fake lane " * 100, encoding="utf-8")
    register_lane(plan, lane_id="L1", role="r", artifact_path=str(art))
    plan["lanes"][0]["registered_at_epoch"] = time.time() + 3600
    result = verify_lanes(plan)
    assert result["ok"] is False
    assert any("MTIME_BEFORE_REGISTER" in e for e in result["errors"])


def test_local_leg_degraded_disclosure():
    assert local_leg_disclosure(
        {"local_leg": {"qmd_vsearch_rounds": 1,
                       "local_hits": 0}}) == "LOCAL_LEG_DEGRADED"
    assert local_leg_disclosure(
        {"local_leg": {"qmd_vsearch_rounds": 1,
                       "local_hits": 3}}) == "LOCAL_LEG_OK"


def test_cost_summary_token_unmeasured():
    s = cost_summary([{"event": "jit_plan_created"}, {"event": "x"}])
    assert s["token_cost"] == "UNMEASURED_HOST_NO_INTERFACE"


def test_same_artifact_cannot_fill_two_lanes(tmp_path):
    plan = new_execplan(task_id="t", goal_ref="g", question="q",
                        mode="adaptive")
    art = tmp_path / "one.md"
    register_lane(plan, lane_id="L1", role="r", artifact_path=str(art))
    try:
        register_lane(plan, lane_id="L2", role="r", artifact_path=str(art))
        raise AssertionError("duplicate artifact accepted")
    except ValueError:
        pass


def test_hash_drift_detected(tmp_path):
    plan = new_execplan(task_id="t", goal_ref="g", question="q", mode="quick")
    art = tmp_path / "lane.md"
    register_lane(plan, lane_id="L1", role="r", artifact_path=str(art))
    art.write_text("v1 " * 400, encoding="utf-8")
    assert verify_lanes(plan)["ok"] is True
    art.write_text("v2 tampered " * 400, encoding="utf-8")
    result = verify_lanes(plan)
    assert result["ok"] is False
    assert any("HASH_DRIFT" in e for e in result["errors"])


def test_lane_too_shallow_blocked(tmp_path):
    plan = new_execplan(task_id="t", goal_ref="g", question="q",
                        mode="adaptive")
    for i in (1, 2):
        art = tmp_path / f"s{i}.md"
        register_lane(plan, lane_id=f"L{i}", role="r",
                      artifact_path=str(art))
        art.write_text("thin", encoding="utf-8")
    result = verify_lanes(plan)
    assert result["ok"] is False
    assert any("TOO_SHALLOW" in e for e in result["errors"])
