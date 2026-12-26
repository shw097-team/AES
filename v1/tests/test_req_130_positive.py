import hashlib, json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import full_scope, stages_v1, v1_audit

def test_req_130_positive():
    with tempfile.TemporaryDirectory(prefix="aes-v1-audit-ro-") as td:
        td = Path(td)
        audits = td / "audits"
        summary = v1_audit.run_audits(ROOT, out_dir=audits)
        assert summary["ok"] is True, summary["blocking_findings"]
        assert set(summary["checks"]) == set(v1_audit.REQUIRED_AUDITS) and len(summary["checks"]) == 13
        neg_path = td / "checker-negative-tests.json"
        neg = v1_audit.checker_negative_tests(ROOT, out_path=neg_path)
        assert neg["ok"] is True
        subj, _ = full_scope._subject_from_root(ROOT)
        plan_digest = hashlib.sha256((ROOT / "AMBP/sources.json").read_bytes()).hexdigest()
        oracle = __import__("json").loads((ROOT / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
        oracle_digest = full_scope.oracle_digest(oracle)
        # The repository's historical review receipt binds the historical
        # subject; exercise final_gate here with a fresh sealed receipt for
        # this temporary audit subject.  The real closeout review is issued
        # independently after the final subject is frozen.
        raw = td / "fsar-raw.md"
        raw.write_text("synthetic final-gate unit fixture\n", encoding="utf-8")
        review_path = td / "review.json"
        review = stages_v1.issue_review_receipt(
            "FSAR", reviewer_context_id="fresh", maker_context_id="main",
            subject_digest=subj, plan_digest=plan_digest,
            oracle_digest=oracle_digest, revision="r19",
            axes=[{"axis": "identity_and_digests", "status": "PASS"}],
            raw_ref=str(raw),
        )
        review_path.write_text(json.dumps(review), encoding="utf-8")
        gate = v1_audit.final_gate(ROOT, audits_dir=audits,
                                   checker_negative_path=neg_path,
                                   review_path=review_path,
                                   subject_digest=subj, plan_digest=plan_digest,
                                   oracle_digest=oracle_digest)
        assert gate["ok"] is True, gate["blocking_findings"]
