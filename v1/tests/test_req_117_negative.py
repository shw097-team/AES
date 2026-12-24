import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "tests"))
from aes import effects_v2, orchestrator
from aes.orchestration import AESError
from test_vnext_runtime import setup_mission

def test_req_117_negative(tmp_path):
    state, gc, imp, act = setup_mission(tmp_path)
    t = orchestrator.issue_ticket(state, "m-vnext", act)
    g = orchestrator.issue_grant(state, t["ticket"])
    kw = dict(scope="src/a/file.py", goal_digest=gc["canonical_digest"], logical_operation="write",
              target="src/a/file.py", semantic_input_digest="1"*64, plan_revision=1, round_no=1,
              lane_id="lane-1", nonce=t["ticket"]["single_use_nonce"],
              grant_id=g["grant"]["grant_id"], lease_id=g["lease"]["lease_id"])
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, "m-vnext", **dict(kw, grant_id=None))
    assert e.value.code == "GRANT_REQUIRED"
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, "m-vnext", **dict(kw, target="src/other/file.py"))
    assert e.value.code == "EFFECT_GRANT_SCOPE_MISMATCH"
    a = effects_v2.begin_effect(state, "m-vnext", **kw)
    effects_v2.mark_unknown_effect(state, a["effect_id"], a["attempt_id"], "m-vnext")
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, "m-vnext", **dict(kw, nonce="n2"))
    assert e.value.code == "UNKNOWN_BLOCKS_RECONCILE"
    effects_v2.reconcile_effect(state, a["effect_id"], "NOT_APPLIED", "evidence://r1", "m-vnext")
    retry = effects_v2.begin_effect(state, "m-vnext", **dict(kw, nonce="n2"))
    effects_v2.mark_unknown_effect(state, retry["effect_id"], retry["attempt_id"], "m-vnext")
    effects_v2.reconcile_effect(state, a["effect_id"], "NOT_APPLIED", "evidence://r2", "m-vnext")
    with pytest.raises(AESError) as e:
        effects_v2.begin_effect(state, "m-vnext", **dict(kw, nonce="n3"))
    assert e.value.code == "RETRY_EXHAUSTED"
