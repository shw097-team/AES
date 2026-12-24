import sys, time
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import plan_registry
from aes.orchestration import AESError
from aes.round_guard import GuardError, RoundGuard
from test_round_guard import act_receipt
from test_vnext_runtime import setup_mission, plan_doc, task

def test_req_116_negative(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    new_doc = plan_doc([task("t1","lane-1",["src/a/file.py"], input_digest="9"*64),
                        task("t2","lane-2",["src/b/file.py"], deps=["t1"])])
    rev = plan_registry.revise_plan(state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert rev["revision"] == 2
    with pytest.raises(AESError) as e:
        plan_registry.revise_plan(state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert e.value.code == "PLAN_CAS_CONFLICT"
    # stale old task result cannot be reused as DONE in new revision
    old = plan_registry.get_plan_revision(state, "plan-vnext", 1)
    assert old["status"] == "SUPERSEDED"
