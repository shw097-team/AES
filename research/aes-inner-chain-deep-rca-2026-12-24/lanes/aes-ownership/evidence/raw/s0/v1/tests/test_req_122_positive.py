import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import host_v1, orchestration

def test_req_122_positive():
    prof = orchestration.load_profile(ROOT)
    assert prof["max_delivery_rounds"] == 3 and prof["max_same_root_cause_strategies"] == 2
    assert prof["reset_rounds_on_resume"] is False
    matrix = host_v1.build_host_matrix()
    assert matrix["host_authenticity_verified"] is False
    assert set(matrix["capabilities"]) == set(host_v1.REQUIRED_CAPABILITIES)
    assert all(v["host_authenticity_verified"] is False for v in matrix["capabilities"].values())
    for kind in host_v1.FAILURE_ROUTES:
        r = host_v1.route_failure(kind)
        assert r["automatic"] is True and r["route"] == host_v1.FAILURE_ROUTES[kind]
    b = host_v1.resume_budget({"rounds_used":2,"strategies_by_root":{"r":["s1"]},"unknown_effects":["e1"]},
                              rounds_used=1, strategies_by_root={"r":["s2"]}, unknown_effects=["e2"])
    assert b["rounds_used"] == 2 and b["rounds_remaining"] == 1 and b["reset"] is False
    assert b["strategies_by_root"]["r"] == ["s1","s2"] and b["unknown_effects"] == ["e1","e2"]
    assert b["unknown_blocks_progress"] is True
