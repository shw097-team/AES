import sqlite3, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import orchestrator, plan_registry
from aes.control_ledger import tx
from aes.round_guard import RoundGuard
from test_round_guard import act_receipt
from test_vnext_runtime import setup_mission

def test_req_115_positive(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    binding = "b" * 24
    g = RoundGuard(state)
    g.init("m-vnext", binding, time.time() + 600, goal_key="1" * 64)
    g.register_activation("m-vnext", act_receipt("m-vnext", plan=imp["plan_revision"]["digest"], mode="M2"))
    with tx(state) as con:
        activation_id = con.execute("SELECT activation_id FROM activations WHERE mission_id='m-vnext'").fetchone()[0]
        con.execute(
            "INSERT INTO acceptance_bindings(binding_id,mission_id,activation_id,plan_id,plan_revision,plan_digest,"
            "subject_digest,acceptance_digest,acceptance_ref,reviewer_receipt_digest,verdict,receipt_json,digest,created_at,status) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("bind-task-1", "m-vnext", activation_id, "plan-vnext", 1, imp["plan_revision"]["digest"],
             "a"*64, "e"*64, "evidence://task-review", "d"*64, "ACCEPTED",
             '{"acceptance_scope":"TASK","terminal":false}', "c"*64, "2026-12-23T00:00:00Z", "ACTIVE"))
    g.begin("m-vnext", binding)
    out = g.finish("m-vnext", binding, 1, "cand-1", "ACCEPTED", acceptance_digest="e"*64,
                   evidence_ref="evidence://task-review")
    assert out["acceptance_scope"] == "TASK" and out["mission_terminal"] is False
    assert out["round_state_only"] is True and out["state"] == "READY"
    con = sqlite3.connect(state)
    assert con.execute("SELECT state FROM missions WHERE mission_id='m-vnext'").fetchone()[0] == "READY"
    con.close()
    # The only mission terminal writer remains orchestrator.verify_accept
    assert callable(orchestrator.verify_accept)
