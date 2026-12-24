import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import evidence_v1

def test_req_126_positive(tmp_path):
    raw = tmp_path / "raw.txt"; raw.write_text("1 passed in 0.1s\n", encoding="utf-8")
    r = evidence_v1.make_evidence_receipt(case_id="AC-AES-216", test_node="v1/tests/test_req_126_positive.py::test_req_126_positive",
        executable="src/aes/evidence_v1.py", raw_path=raw, exit_code=0, subject_digest="a"*64)
    assert r["ok"] is True and r["status"] == "PASS_TESTED" and r["raw_sha256"]
    assert r["claim_ceiling"] == "TEST_ENV_ONLY" and r["host_authenticity_verified"] is False
    chk = evidence_v1.reject_structure_only_pass(r)
    assert chk["ok"] is True
    assert evidence_v1.reject_structure_only_pass({"test_node":"n","raw_path":"r","raw_sha256":"a"*64})["ok"] is True
