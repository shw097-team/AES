import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import compiler_v1, oirp_v1

def test_req_112_positive():
    bundle = ROOT / "AMBP/bundle"
    rec = compiler_v1.validate_bundle_v1(bundle)
    assert rec["ok"] is True and rec["member_count"] == 6
    assert set(rec["roles"]) == set(compiler_v1.REQUIRED_ROLES)
    assert rec["scope_state"] == "OPEN"
    legacy = compiler_v1.legacy_reader_projection(bundle)
    assert legacy["unknown_fields_ignored"] is True
    assert set(legacy["members"]) == {"pack01", "pack02", "pack03", "pack04", "dag"}
    for path in oirp_v1.COMPILE_PATHS:
        r = compiler_v1.compile_path_receipt(bundle, route="NATIVE_DIRECT", compile_path=path,
                                             change={"requirement_ids": ["REQ-AES-107"]})
        assert r["ok"] is True and r["compile_path"] == path
        if path in ("REVISE", "DELTA", "RCA_REBUILD"):
            assert r["delta_impact"]["affected_requirements"]
            assert {"T121", "T150", "T208"} <= set(r["delta_impact"]["affected_tasks"])
            assert {"AC-AES-178", "AC-AES-179"} <= set(r["delta_impact"]["affected_cases"])
