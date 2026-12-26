import copy, json, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import stages_v1, v1_audit
from aes.control_ledger import canonical_digest

def test_req_130_negative(tmp_path):
    assert len(v1_audit.REQUIRED_AUDITS) == 13
    # Generate the receipts for the current candidate subject in an isolated
    # directory.  Copying historical evidence/v1 audits would bind old
    # subjects and cannot exercise the current gate positively.
    audits = tmp_path / "audits"
    summary = v1_audit.run_audits(ROOT, out_dir=audits)
    assert summary["ok"] is True, summary["blocking_findings"]
    (tmp_path / "evidence/v1").mkdir(parents=True)
    binding = v1_audit.audit_subject_binding(ROOT)
    checker = {"schema_version": 1, "kind": "AES_V1_CHECKER_NEGATIVE_TESTS",
               "ok": True, "status": "PASS", "blocking_findings": [],
               "binding": binding, "claim_ceiling": "TEST_ENV_ONLY"}
    checker["receipt_digest"] = canonical_digest(checker)
    (tmp_path / "evidence/v1/checker-negative-tests.json").write_text(
        json.dumps(checker), encoding="utf-8")
    review = tmp_path / "review.json"
    raw = ROOT / "evidence/v1/review/fsar-raw.md"
    valid = stages_v1.issue_review_receipt(
        "FSAR", reviewer_context_id="fresh", maker_context_id="main",
        subject_digest=binding["subject_digest"],
        plan_digest=binding["plan_digest"],
        oracle_digest=binding["oracle_digest"],
        revision="r14",
        axes=[{"axis": "identity_and_digests", "status": "PASS"}],
        raw_ref=str(raw),
    )
    review.write_text(json.dumps(valid), encoding="utf-8")
    ok = v1_audit.final_gate(tmp_path, audits_dir=audits, review_path=review,
                             subject_digest=binding["subject_digest"],
                             plan_digest=binding["plan_digest"],
                             oracle_digest=binding["oracle_digest"])
    assert ok["ok"] is True
    unsealed = tmp_path / "unsealed.json"
    unsealed_doc = json.loads(json.dumps(valid))
    unsealed_doc.pop("receipt_digest", None)
    unsealed.write_text(json.dumps(unsealed_doc), encoding="utf-8")
    assert v1_audit.final_gate(tmp_path, audits_dir=audits, review_path=unsealed,
                               subject_digest=binding["subject_digest"],
                               plan_digest=binding["plan_digest"],
                               oracle_digest=binding["oracle_digest"])["ok"] is False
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
