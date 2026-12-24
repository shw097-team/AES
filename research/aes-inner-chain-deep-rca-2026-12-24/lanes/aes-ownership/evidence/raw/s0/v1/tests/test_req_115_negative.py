import sqlite3, sys, time
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes.round_guard import GuardError, RoundGuard
from test_round_guard import act_receipt
from test_vnext_runtime import setup_mission

def test_req_115_negative(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    binding = "b" * 24
    g = RoundGuard(state)
    g.init("m-vnext", binding, time.time() + 600, goal_key="1" * 64)
    g.register_activation("m-vnext", act_receipt("m-vnext", plan=imp["plan_revision"]["digest"], mode="M2"))
    g.begin("m-vnext", binding)
    with pytest.raises(GuardError) as e:
        g.finish("m-vnext", binding, 1, "cand", "ACCEPTED", acceptance_digest="e"*64,
                 evidence_ref="evidence://missing")
    assert e.value.code == "ACCEPTANCE_BINDING_REQUIRED"
    con = sqlite3.connect(state)
    assert con.execute("SELECT state FROM missions WHERE mission_id='m-vnext'").fetchone()[0] == "IN_FLIGHT"
    assert con.execute("SELECT state FROM rounds WHERE mission_id='m-vnext' AND round_no=1").fetchone()[0] == "IN_FLIGHT"
    con.close()
