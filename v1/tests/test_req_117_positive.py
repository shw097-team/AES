import inspect, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import effects_v2, orchestrator
from test_vnext_runtime import setup_mission

def test_req_117_positive(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    t = orchestrator.issue_ticket(state, "m-vnext", act)
    g = orchestrator.issue_grant(state, t["ticket"])
    assert "authorized_by" not in inspect.signature(effects_v2.begin_effect).parameters
    kw = dict(scope="src/a/file.py", goal_digest=gc["canonical_digest"], logical_operation="write",
              target="src/a/file.py", semantic_input_digest="1"*64, plan_revision=1, round_no=1,
              lane_id="lane-1", nonce=t["ticket"]["single_use_nonce"],
              grant_id=g["grant"]["grant_id"], lease_id=g["lease"]["lease_id"])
    a = effects_v2.begin_effect(state, "m-vnext", **kw)
    assert a["state"] == "IN_FLIGHT"
    b = effects_v2.complete_effect(state, a["effect_id"], a["attempt_id"], "m-vnext")
    assert b["state"] == "APPLIED"
    c = effects_v2.begin_effect(state, "m-vnext", **kw)
    assert c["state"] == "APPLIED" and c["reused"] is True
    kw2 = dict(kw, semantic_input_digest="2"*64)
    u = effects_v2.begin_effect(state, "m-vnext", **kw2)
    effects_v2.mark_unknown_effect(state, u["effect_id"], u["attempt_id"], "m-vnext", "crash")
    rec = effects_v2.reconcile_effect(state, u["effect_id"], "NOT_APPLIED", "evidence://reconciled", "m-vnext")
    assert rec["state"] == "NOT_APPLIED"
    retry = effects_v2.begin_effect(state, "m-vnext", **dict(kw2, nonce="n3"))
    assert retry["state"] == "IN_FLIGHT" and retry["retried"] is True
