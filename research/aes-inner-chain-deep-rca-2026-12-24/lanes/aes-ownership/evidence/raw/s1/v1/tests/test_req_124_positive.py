import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import scope_v1

def test_req_124_positive():
    rec = scope_v1.validate_scope_counts(ROOT / "AMBP")
    assert rec["ok"] is True, rec
    assert rec["counts"]["requirements"] == 130 and rec["counts"]["dag"] == 208
    assert rec["counts"]["acceptance"] == 228 and rec["counts"]["named_workstreams"] == 78
    assert rec["counts"]["gates"] == 11 and rec["counts"]["tools"] == 229 and rec["counts"]["cr"] == 20
    assert scope_v1.reject_slice_substitute("full scope 78 workstreams")["ok"] is True
