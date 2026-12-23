import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import compiler_v1, scope_v1

def test_req_125_positive():
    r12 = json.loads((ROOT / "AMBP/r12/history/sources.json").read_text(encoding="utf-8"))
    r14 = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    rec = scope_v1.verify_lineage(r12, r14)
    assert rec["ok"] is True, rec["errors"]
    assert rec["r14_requirement_count"] == 130 and len(rec["r14_new_ids"]) == 24
    legacy = compiler_v1.legacy_reader_projection(ROOT / "AMBP/bundle")
    assert legacy["unknown_fields_ignored"] is True
    hist_zip = ROOT / "release/aes-0.11.0-plugin.zip"
    assert hist_zip.is_file()
    assert hashlib.sha256(hist_zip.read_bytes()).hexdigest() == "abf8318a1c7c5e1aac5017834f83d22b78d2ae82b86abbdacc3af292edd856ee"
    assert (ROOT / "AMBP/r12/history/sources.json").is_file()
