"""r4: profile governance against CKRS v0.5.0 receipt contracts."""
from __future__ import annotations

import json

import pytest

from web_muse import CORE_VERSION, __version__
from web_muse.governance import create_brief, report_audit
from web_muse.util import DEFAULT_CKRS_CLI, WebMuseError


def test_r4_versions():
    assert CORE_VERSION == "0.5.0"
    assert __version__ == "0.5.0-web-muse.r5"


def test_brief_receipt_contract(tmp_path):
    scope = {
        "scope_id": "r4-probe",
        "authorized_sources": [{"family": "web",
                                "kind": "exact_host_allowlist",
                                "hosts": ["example.com"]}],
        "authorized_hosts": ["example.com"],
        "delivery_format": ["conclusion.md"],
    }
    brief, raw = create_brief(DEFAULT_CKRS_CLI, tmp_path,
                              "r4 receipt contract probe research", scope)
    assert brief["kind"] == "ResearchBrief"
    assert brief["status"] == "READY_FOR_RESEARCH"
    assert brief["outcome_contract"]["kind"] == "OutcomeContract"
    receipt = json.loads(raw["stdout"])
    assert receipt["kind"] == "BriefReceipt"


def test_report_audit_advisory_and_strict(tmp_path):
    report = tmp_path / "report.md"
    report.write_text("# comparison\n\ncomparison evidence text.\n",
                      encoding="utf-8")
    receipt, _raw = report_audit(
        DEFAULT_CKRS_CLI, report, None,
        ["comparison", "limitations"], tmp_path / "audit.json")
    assert receipt["kind"] == "ReportAuditReceipt"
    assert receipt["ok"] is False
    assert "limitations" in receipt["missing_dimensions"]
    with pytest.raises(WebMuseError) as exc:
        report_audit(DEFAULT_CKRS_CLI, report, None,
                     ["comparison", "limitations"],
                     tmp_path / "audit2.json", strict=True)
    assert exc.value.code == "REPORT_AUDIT_FAILED"
