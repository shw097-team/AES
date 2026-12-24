import hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import full_scope, v1_audit

def test_req_130_positive():
    summary = v1_audit.run_audits(ROOT)
    assert summary["ok"] is True, summary["blocking_findings"]
    assert set(summary["checks"]) == set(v1_audit.REQUIRED_AUDITS) and len(summary["checks"]) == 13
    neg = v1_audit.checker_negative_tests(ROOT)
    assert neg["ok"] is True
    subj, _ = full_scope._subject_from_root(ROOT)
    plan_digest = hashlib.sha256((ROOT / "AMBP/sources.json").read_bytes()).hexdigest()
    oracle = __import__("json").loads((ROOT / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    oracle_digest = full_scope.oracle_digest(oracle)
    gate = v1_audit.final_gate(ROOT, subject_digest=subj, plan_digest=plan_digest,
                               oracle_digest=oracle_digest)
    assert gate["ok"] is True, gate["blocking_findings"]
