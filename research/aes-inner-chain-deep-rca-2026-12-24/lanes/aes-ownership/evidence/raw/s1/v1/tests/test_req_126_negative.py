import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import evidence_v1

def test_req_126_negative(tmp_path):
    raw = tmp_path / "raw.txt"; raw.write_text("fail\n", encoding="utf-8")
    bad = evidence_v1.make_evidence_receipt(case_id="c", test_node="n", executable="e",
        raw_path=raw, exit_code=1, subject_digest="a"*64, status="PASS_TESTED")
    assert bad["ok"] is False and "NONZERO_EXIT_CANNOT_PASS" in bad["errors"]
    missing = evidence_v1.make_evidence_receipt(case_id="c", test_node="n", executable="e",
        raw_path=tmp_path / "missing.raw", exit_code=0, subject_digest="a"*64)
    assert missing["ok"] is False and "RAW_OUTPUT_MISSING" in missing["errors"]
    assert evidence_v1.reject_structure_only_pass({"summary":"pytest green only","test_node":"n","raw_path":"r","raw_sha256":"a"*64})["ok"] is False
    assert evidence_v1.reject_structure_only_pass({"claim":"STRUCTURAL_PASS_ONLY","test_node":"n","raw_path":"r","raw_sha256":"a"*64})["ok"] is False
