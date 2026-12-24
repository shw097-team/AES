import copy, json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import v1_audit

def test_req_130_negative(tmp_path):
    assert len(v1_audit.REQUIRED_AUDITS) == 13
    audits = tmp_path / "audits"; shutil.copytree(ROOT / "evidence/v1/audits", audits)
    (tmp_path / "evidence/v1").mkdir(parents=True)
    shutil.copy(ROOT / "evidence/v1/checker-negative-tests.json", tmp_path / "evidence/v1/checker-negative-tests.json")
    binding = v1_audit.audit_subject_binding(ROOT)
    review = tmp_path / "review.json"
    review.write_text(json.dumps({"kind":"AES_V1_REVIEW_RECEIPT","verdict":"ACCEPT",
        "blocking_findings":[],"subject_digest":binding["subject_digest"],
        "plan_digest":binding["plan_digest"],"oracle_digest":binding["oracle_digest"],
        "reviewer_context_id":"fresh","maker_context_id":"main"}), encoding="utf-8")
    ok = v1_audit.final_gate(tmp_path, audits_dir=audits, review_path=review,
                             subject_digest=binding["subject_digest"],
                             plan_digest=binding["plan_digest"],
                             oracle_digest=binding["oracle_digest"])
    assert ok["ok"] is True
    bad = json.loads((audits / "drift.json").read_text(encoding="utf-8"))
    bad["ok"] = False; bad["blocking_findings"] = ["FORCED"]
    (audits / "drift.json").write_text(json.dumps(bad), encoding="utf-8")
    assert v1_audit.final_gate(tmp_path, audits_dir=audits, review_path=review,
                               subject_digest=binding["subject_digest"],
                               plan_digest=binding["plan_digest"],
                               oracle_digest=binding["oracle_digest"])["ok"] is False
    (audits / "drift.json").unlink()
    assert v1_audit.final_gate(tmp_path, audits_dir=audits, review_path=review,
                               subject_digest=binding["subject_digest"],
                               plan_digest=binding["plan_digest"],
                               oracle_digest=binding["oracle_digest"])["ok"] is False
