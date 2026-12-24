import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import oirp_v1

def test_req_109_negative():
    sources = {
        "turns": [{"id": "A01", "speaker": "assistant", "role": "explicit", "text": "AI suggestion"}],
        "attachments": [{"id": "A1", "name": "missing.pdf"}],
    }
    ledger = oirp_v1.ingest_sources(sources)
    assert ledger["ok"] is False
    assert any("AI_SUGGESTION_NOT_OWNER_EXPLICIT:A01" in e for e in ledger["errors"])
    assert any("MISSING_MEMBER:attachment:A1" in e for e in ledger["errors"])
    assert ledger["owner_explicit_count"] == 0
    with pytest.raises(oirp_v1.OirpError) as e:
        oirp_v1.route_request("UNKNOWN_ROUTE", "CREATE")
    assert e.value.code == "OIRP_ROUTE_INVALID"
    with pytest.raises(oirp_v1.OirpError) as e:
        oirp_v1.ingest_sources({"turns": []})
    assert e.value.code == "MISSING_MEMBER"
