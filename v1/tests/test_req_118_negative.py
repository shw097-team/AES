import sys, zipfile
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import delivery_v1, fde_v1, trust_anchors

def test_req_118_negative(tmp_path):
    allowed = ["2 passed, 1 skipped"]
    assert trust_anchors.pytest_summary_allowed("2 passed, 1 skipped in 0.20s\ntrailing junk\n", allowed) is False
    assert trust_anchors.pytest_summary_allowed("2 passed, 1 skipped in 0.20s\n1 failed, 2 passed in 0.3s\n", allowed) is False
    assert trust_anchors.pytest_summary_allowed("==== 1 failed, 2 passed in 0.20s ====\n", allowed) is False
    bad_rca = {"depth":"R4","classification":"CODE","evidence_refs":["r"],"counterevidence":[],"hypotheses":["h"]}
    res = fde_v1.validate_rca(bad_rca)
    assert res["ok"] is False and "RCA_DEPTH_INVALID" in res["errors"] and "RCA_COUNTEREVIDENCE_REQUIRED" in res["errors"]
    gates = {g: True for g in fde_v1.NINE_GATES}; gates["fresh_review"] = False
    assert fde_v1.nine_gate_receipt(gates)["ok"] is False
    with pytest.raises(delivery_v1.DeliveryError):
        delivery_v1.verify_install(tmp_path / "none")
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("plugin.json", '{"version":"1.0.0"}')
    with pytest.raises(delivery_v1.DeliveryError) as e:
        delivery_v1.install_plugin(z, tmp_path / "install", expected_version="2.0.0")
    assert e.value.code == "VERSION_MISMATCH"
