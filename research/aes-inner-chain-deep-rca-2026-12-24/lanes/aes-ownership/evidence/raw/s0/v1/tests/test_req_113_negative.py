import sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes.orchestration import AESError
from aes import stages_v1

def test_req_113_negative(tmp_path):
    rawp = tmp_path / "raw.md"; rawp.write_text("review\n", encoding="utf-8"); raw = str(rawp)
    r = stages_v1.issue_review_receipt("FSAR", reviewer_context_id="fresh", maker_context_id="main",
        subject_digest="a"*64, plan_digest="b"*64, oracle_digest="c"*64, revision="r14",
        axes=[{"axis":"full","status":"PASS"}], raw_ref=raw)
    with pytest.raises(AESError) as e:
        stages_v1.stage_admission("ABAR", r, expected_subject_digest="a"*64,
                                  expected_plan_digest="b"*64, expected_oracle_digest="c"*64)
    assert e.value.code == "REVIEW_PROFILE_MISMATCH"
    with pytest.raises(AESError) as e:
        stages_v1.issue_review_receipt("RRR", reviewer_context_id="same", maker_context_id="same",
            subject_digest="a"*64, plan_digest="b"*64, oracle_digest="c"*64, revision="r14",
            axes=[{"axis":"full","status":"PASS"}], raw_ref=raw)
    assert e.value.code == "REVIEW_SELF_REVIEW"
    with pytest.raises(AESError) as e:
        stages_v1.issue_review_receipt("RRR", reviewer_context_id="fresh", maker_context_id="main",
            subject_digest="a"*64, plan_digest="b"*64, oracle_digest="c"*64, revision="r14",
            axes=[{"axis":"full","status":"PASS"}], raw_ref=raw,
            authority_flags={"no_repair": False})
    assert e.value.code == "REVIEW_AUTHORITY_VIOLATION"
    with pytest.raises(AESError) as e:
        stages_v1.verify_review_receipt(r, expected_profile="FSAR", expected_subject_digest="a"*64,
            expected_plan_digest="b"*64, expected_oracle_digest="c"*64, stale=True)
    assert e.value.code == "REVIEW_STALE"
    with pytest.raises(AESError) as e:
        stages_v1.verify_review_receipt(r, expected_profile="FSAR", expected_subject_digest="x"*64,
            expected_plan_digest="b"*64, expected_oracle_digest="c"*64)
    assert e.value.code == "REVIEW_SUBJECT_MISMATCH"
