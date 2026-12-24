import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import scope_v1, security_v1, v1_audit

def test_req_aes_130_audit():
    summary = json.loads((ROOT / "evidence/v1/audits/summary.json").read_text(encoding="utf-8"))
    assert summary["ok"] is True
    assert set(summary["checks"]) == set(v1_audit.REQUIRED_AUDITS) and len(summary["checks"]) == 13
    assert all(v["ok"] for v in summary["checks"].values())
    gate = json.loads((ROOT / "evidence/v1/audits/final-gate.json").read_text(encoding="utf-8"))
    assert gate["ok"] is True and not gate["blocking_findings"]
    review = json.loads((ROOT / "evidence/v1/review/review.json").read_text(encoding="utf-8"))
    assert review["verdict"] == "ACCEPT" and not review["blocking_findings"]

def test_req_aes_124_audit():
    rec = scope_v1.validate_scope_counts(ROOT / "AMBP")
    assert rec["ok"] is True, rec["errors"]
    assert rec["counts"]["requirements"] == 130 and rec["counts"]["named_workstreams"] == 78
    assert rec["counts"]["gates"] == 11 and rec["counts"]["tools"] == 229 and rec["counts"]["cr"] == 20
    scope = json.loads((ROOT / "AMBP/full_scope/scope.json").read_text(encoding="utf-8"))
    assert len(scope["outcomes"]) == 24 and len(scope["inherited_outcomes"]) == 106
    assert scope["committed_outcome_count"] == 130

def test_req_aes_129_audit():
    rb = json.loads((ROOT / "evidence/v1/delivery/remote-readback.json").read_text(encoding="utf-8"))
    assert security_v1.scan_remote_readback_guard(rb)["ok"] is True
    manifest = json.loads((ROOT / "evidence/v1/delivery/manifest-verify.json").read_text(encoding="utf-8"))
    assert manifest["ok"] is True
    secret = json.loads((ROOT / "evidence/v1/security/secret-scan.json").read_text(encoding="utf-8"))
    assert secret["ok"] is True and secret["findings"] == []
    install = json.loads((ROOT / "evidence/v1/delivery/install-readback.json").read_text(encoding="utf-8"))
    assert install["ok"] is True
