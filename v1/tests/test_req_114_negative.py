import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes.orchestration import AESError
from aes import plan_registry, stages_v1
from test_vnext_runtime import goal_card, plan_doc, task

def test_req_114_negative(tmp_path):
    state = tmp_path / "state.db"
    plan_registry.import_native_plan(state, "m-vnext", goal_card(), plan_doc([
        task("t1", "lane-1", ["src/a/file.py"])]))
    with pytest.raises(AESError) as e:
        plan_registry.import_plan(state, "m-vnext", plan_doc([task("t2","lane-2",["src/b"])], plan_id="plan-2"))
    assert e.value.code == "PLAN_ACTIVE_EXISTS"
    overlap = stages_v1.verify_active_children([
        {"child_id":"c1","worktree":"w","write_scope":["src/a"],"started_at":"2026-12-23T01:00:00Z","ended_at":"2026-12-23T01:10:00Z"},
        {"child_id":"c2","worktree":"w2","write_scope":["src/a"],"started_at":"2026-12-23T01:00:00Z","ended_at":"2026-12-23T01:10:00Z"},
    ])
    assert overlap["ok"] is False and any("WRITE_SCOPE_OVERLAP" in x for x in overlap["errors"])
    no_time = stages_v1.verify_active_children([
        {"child_id":"c1","worktree":"w","write_scope":["src/a"],"started_at":"2026-12-23T01:00:00Z","ended_at":"2026-12-23T01:10:00Z"},
        {"child_id":"c2","worktree":"w2","write_scope":["src/c"],"started_at":"2026-12-23T01:20:00Z","ended_at":"2026-12-23T01:30:00Z"},
    ])
    assert no_time["ok"] is False and "NO_TIME_OVERLAP" in no_time["errors"]
    with pytest.raises(AESError) as e:
        stages_v1.verify_active_children([
            {"child_id":str(i),"worktree":f"w{i}","write_scope":[f"src/{i}"],
             "started_at":"2026-12-23T01:00:00Z","ended_at":"2026-12-23T01:10:00Z"} for i in range(4)])
    assert e.value.code == "ACTIVE_CHILDREN_EXCEEDED"
