"""AC-AES-229 positive: four packaged artifacts carry complete canonical runtime."""
from __future__ import annotations

from pathlib import Path

from aes import runtime_distribution as rd

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def test_req_131_positive_all_four_artifacts_packaged():
    receipt = rd.inspect_four_artifacts(ROOT, WORKSPACE)
    assert receipt["ok"] is True, receipt["errors"]
    assert receipt["artifact_count"] == 4
    for name, entry in receipt["artifacts"].items():
        assert entry["ok"] is True, (name, entry)
    pa = receipt["artifacts"]["pa-ases-blueprint-compiler"]
    fde = receipt["artifacts"]["pa-ases-fde-stack"]
    assert pa["runtime_digest"] == fde["runtime_digest"]
    assert pa["version"] == "0.6.0"
    assert fde["version"] == "0.5.0"
    assert receipt["artifacts"]["ckrs"]["version"] == "0.8.0"
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    assert receipt["host_authenticity_verified"] is False


def test_req_131_positive():
    test_req_131_positive_all_four_artifacts_packaged()
