import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import orchestrator, plan_registry
from aes.control_ledger import tx
from test_vnext_runtime import setup_mission, plan_doc, task

def test_req_116_positive(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    t1 = orchestrator.issue_ticket(state, "m-vnext", act)
    g1 = orchestrator.issue_grant(state, t1["ticket"])
    tid = t1["ticket"]["ticket_id"]
    with tx(state) as con:
        con.execute("INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,ticket_id,grant_id,status,result_digest,raw_json,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    ("plan-vnext", 1, "t1", "m-vnext", tid, g1["grant"]["grant_id"], "DONE", "0"*64, "{}", "2026-12-23T00:00:00Z"))
        con.execute("INSERT INTO effect_attempts(effect_id,attempt_id,mission_id,state,grant_id,lease_id,retry_count,evidence_ref,reason,updated_at,attempt_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    ("eff-116", "att-116", "m-vnext", "APPLIED", g1["grant"]["grant_id"], None, 0, "evidence://applied", "applied", "2026-12-23T00:00:00Z", "{}"))
        con.execute("INSERT INTO reviewer_receipts(receipt_id,reviewer_context_id,candidate_digest,plan_digest,oracle_digest,verdict,digest,receipt_json,created_at,status) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    ("rev-old", "fresh", "a"*64, imp["plan_revision"]["digest"], "b"*64, "ACCEPT", "c"*64, "{}", "2026-12-23T00:00:00Z", "ACTIVE"))
        con.execute("INSERT INTO acceptance_bindings(binding_id,mission_id,activation_id,plan_id,plan_revision,plan_digest,subject_digest,acceptance_digest,acceptance_ref,reviewer_receipt_digest,verdict,receipt_json,digest,created_at,status) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    ("acb-old", "m-vnext", "act-x", "plan-vnext", 1, imp["plan_revision"]["digest"], "a"*64, "d"*64, "evidence://old", "c"*64, "ACCEPTED", '{"acceptance_scope":"TASK","terminal":false}', "e"*64, "2026-12-23T00:00:00Z", "ACTIVE"))
    new_doc = plan_doc([task("t1","lane-1",["src/a/file.py"]), task("t2","lane-2",["src/b/file.py"]),
                        task("repair-1","lane-1",["src/a/file.py"], deps=["t1"])])
    new_doc["change_reason"] = "add repair task after finding"
    res = plan_registry.revise_plan(state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert res["ok"] is True and "repair-1" in res["invalidated_tasks"]
    assert res["stale_reviewer_receipts"] >= 1 and res["stale_acceptance_bindings"] >= 1
    assert res["applied_effects_preserved"] >= 1
    assert res["affected_stage_closure"]["policy"] == "EARLIEST_AFFECTED_STAGE_CLOSURE"
    assert res["carried_forward_results"] >= 1
    assert set(res["unaffected_tasks"]) >= {"t1", "t2"}
    assert res["affected_stage_closure"]["policy"] == "EARLIEST_AFFECTED_STAGE_CLOSURE"
    with tx(state) as con:
        assert con.execute("SELECT status FROM reviewer_receipts WHERE receipt_id='rev-old'").fetchone()[0] == "STALE"
        assert con.execute("SELECT status FROM acceptance_bindings WHERE binding_id='acb-old'").fetchone()[0] == "STALE"
        assert con.execute("SELECT state FROM effect_attempts WHERE effect_id='eff-116'").fetchone()[0] == "APPLIED"
