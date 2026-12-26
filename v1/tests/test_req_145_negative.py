"""AC-AES-272 negative: AES-only/version-only/self-report/dirty bypass rejected."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from aes.release_gate_r16 import evaluate_release_gate
from r16_contract_helpers import make_release_workspace


def test_req_145_negative_forged_self_report_and_version_only_block(tmp_path):
    fx = make_release_workspace(tmp_path)
    rec = evaluate_release_gate(fx["aes"], fx["workspace"],
                                require_closure=True,
                                release_grant=None, claim_release=True)
    assert rec["ok"] is False and rec["decision"] == "BLOCK"
    assert "RELEASE_GRANT_MISSING" in rec["errors"]
    # Tamper only the manifest version (version-only claim).
    p = fx["ckrs"] / "plugin-dist/ckrs/plugin.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"0.8.1"', '"9.9.9"'),
                 encoding="utf-8")
    rec2 = evaluate_release_gate(fx["aes"], fx["workspace"], require_closure=False)
    assert rec2["ok"] is False and any("CKRS_RUNTIME_VERSION_MISMATCH" in e
                                       for e in rec2["errors"])
    # Self-reported status cannot bypass a missing installed E2E receipt.
    fx3 = make_release_workspace(tmp_path / "self")
    (fx3["aes"] / "evidence/r16/installed-e2e/summary.json").unlink()
    rec3 = evaluate_release_gate(fx3["aes"], fx3["workspace"],
                                 require_closure=False, claim_release=True)
    assert "INSTALLED_E2E_RECEIPT_MISSING" in rec3["errors"]


def test_req_145_negative(tmp_path):
    test_req_145_negative_forged_self_report_and_version_only_block(tmp_path)
