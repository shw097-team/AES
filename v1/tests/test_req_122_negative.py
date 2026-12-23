import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import host_v1
from aes.orchestration import AESError

def test_req_122_negative(tmp_path, monkeypatch):
    raw = tmp_path / "raw.json"; raw.write_text("{}", encoding="utf-8")
    monkeypatch.delenv("AES_HOST_RAW_ROOT", raising=False)
    r = host_v1.verify_host_raw_observation({"raw_ref": str(raw), "host_authenticity_verified": True})
    assert r["host_authenticity_verified"] is False and r["evidence_class"] == "LOCAL_LIMITED_NO_TRUSTED_RAW"
    monkeypatch.setenv("AES_HOST_RAW_ROOT", str(tmp_path / "trusted"))
    r2 = host_v1.verify_host_raw_observation({"raw_ref": str(raw)})
    assert r2["evidence_class"] == "CALLER_SELF_REPORT_REJECTED"
    with pytest.raises(AESError) as e:
        host_v1.resume_budget({"rounds_used":3}, rounds_used=4)
    assert e.value.code == "ROUNDS_EXHAUSTED"
    with pytest.raises(AESError) as e:
        host_v1.resume_budget({"strategies_by_root":{"r":["a","b"]}}, rounds_used=1, strategies_by_root={"r":["c"]})
    assert e.value.code == "STRATEGY_CAP"
    with pytest.raises(AESError) as e:
        host_v1.route_failure("CALLER_DECLARED_PASS")
    assert e.value.code == "FAILURE_ROUTE_UNKNOWN"
