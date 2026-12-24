import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import plan_registry, stages_v1
from test_vnext_runtime import goal_card, plan_doc, task

def test_req_114_positive(tmp_path):
    state = tmp_path / "state.db"
    res = plan_registry.import_native_plan(state, "m-vnext", goal_card(), plan_doc([
        task("t1", "lane-1", ["src/a/file.py"]),
        task("t2", "lane-2", ["src/b/file.py"], deps=["t1"]),
    ]))
    prop = stages_v1.propose_plan({"proposal_id":"p1","mission_id":"m-vnext","plan_id":"plan-vnext",
        "base_revision":1,"base_digest":res["plan_revision"]["digest"],"operations":[]})
    assert prop["ok"] is True and prop["canonical_write"] is False and prop["requires_cas"] is True
    rev = plan_registry.revise_plan(state, "plan-vnext", 1, res["plan_revision"]["digest"], plan_doc([
        task("t1", "lane-1", ["src/a/file.py"], input_digest="9"*64),
        task("t2", "lane-2", ["src/b/file.py"], deps=["t1"]),
    ]))
    assert rev["revision"] == 2
    assert len([r for r in plan_registry.list_plan_revisions(state, "plan-vnext")["revisions"] if r["status"] == "ACTIVE"]) == 1
    windows = [
        {"child_id":"c1","worktree":"C:/wt1","write_scope":["src/a"],"started_at":"2026-12-23T01:00:00Z","ended_at":"2026-12-23T01:10:00Z"},
        {"child_id":"c2","worktree":"C:/wt2","write_scope":["src/b"],"started_at":"2026-12-23T01:02:00Z","ended_at":"2026-12-23T01:12:00Z"},
    ]
    ac = stages_v1.verify_active_children(windows)
    assert ac["ok"] is True and len(ac["children"]) == 2
