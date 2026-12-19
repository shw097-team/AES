from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=60, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def make_sources(root: Path, count: int = 5) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        lines = [f"DOC-{i} line {j} content" for j in range(1, 16)]
        (root / f"doc{i}.md").write_text(
            "\n".join(lines) + "\n", encoding="utf-8")


def full_report() -> str:
    return """# SUNF-VNMCE 報告
## 原始意圖
原始意圖說明見 doc1.md:1；原文定位《doc1》:2；另見 file:doc2.md:1；L3。
## 設計原意
設計原意見 doc2.md:2；《doc2》:3；file:doc3.md:1；L4。
## 需求
需求見 doc3.md:2；《doc3》:3；file:doc4.md:1；L5。
## 痛點
痛點見 doc4.md:2；《doc4》:3；file:doc1.md:4；L6。
## 功能
功能見 doc1.md:5；《doc1》:6；file:doc2.md:5；L7。
## 定位
定位見 doc2.md:6；《doc2》:7；file:doc3.md:5；L8。
## 目標
目標見 doc3.md:6；《doc3》:7；file:doc4.md:5；L9。
## 證據
證據見 doc4.md:6；《doc4》:7；file:doc1.md:8。
## 比較
比較見 doc2.md:8；《doc2》:9；file:doc3.md:8。
## 反證
反證見 doc3.md:9；《doc3》:10；file:doc4.md:8。
## 限制
限制：只有單一來源群，不能冒充獨立多方驗證；見 doc1.md:9。
"""


def test_v05_brief_obligations_and_strict_report_audit_pass(tmp_path):
    src = tmp_path / "sources"
    make_sources(src, 5)
    scope = {
        "scope_id": "v05-scope",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }
    brief = tmp_path / "brief.json"
    proc, body = cli(
        "brief", "--question",
        "請深入研究並比較多來源證據，整理原始意圖、設計原意、需求、痛點、"
        "功能、定位、要求與目標，列出反證與後續路線。",
        "--scope-json", json.dumps(scope, ensure_ascii=False),
        "--out", str(brief))
    assert proc.returncode == 0, proc.stderr
    assert body["kind"] == "BriefReceipt"
    b = json.loads(brief.read_text(encoding="utf-8"))
    contract = b["outcome_contract"]
    obligations = contract["coverage_obligations"]
    assert obligations["requested_dimensions"] == contract["requested_dimensions"]
    assert obligations["source_inventory_required"] is True
    assert obligations["audit_thresholds"]["min_locators"] == 12
    assert obligations["audit_thresholds"]["min_source_coverage_ratio"] == 0.25
    assert any("report-audit" in c for c in contract["completion_criteria"])

    report = tmp_path / "research-report.md"
    report.write_text(full_report(), encoding="utf-8")
    audit_out = tmp_path / "report-audit.json"
    proc, receipt = cli(
        "report-audit", "--report", str(report),
        "--brief-file", str(brief),
        "--source-root", str(src), "--strict-coverage",
        "--out", str(audit_out))
    assert proc.returncode == 0, (receipt, proc.stderr)
    assert receipt["kind"] == "ReportAuditReceipt"
    assert receipt["ok"] is True
    audit = json.loads(audit_out.read_text(encoding="utf-8"))
    assert audit["kind"] == "ReportAudit"
    assert audit["missing_dimensions"] == []
    assert audit["locator_count"] >= 12
    assert audit["explicit_file_locators"]["valid"] > 0
    assert audit["explicit_file_locators"]["invalid"] == []
    assert audit["source_inventory"]["source_coverage_ratio"] >= 0.25
    assert audit["errors"] == []


def test_v05_report_audit_fail_closed_cases(tmp_path):
    src = tmp_path / "sources"
    make_sources(src, 4)
    good = full_report()

    # Missing requested dimension.
    report = tmp_path / "missing.md"
    report.write_text(
        good.replace("## 目標\n目標見 doc3.md:6；《doc3》:7；file:doc4.md:5；L9。\n", ""),
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(report),
        "--dimension", "target_missing_dim",
        "--source-root", str(src), "--strict-coverage",
        "--min-source-coverage", "0")
    assert proc.returncode != 0
    assert "target_missing_dim" in body["missing_dimensions"]
    assert any(e.startswith("MISSING_DIMENSION:") for e in body["errors"])

    # Low locator count: strict fails, non-strict warns and remains ok.
    short = tmp_path / "short.md"
    short.write_text(
        "# 原始意圖\n只有一個定位 file:doc1.md:1。\n", encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(short),
        "--dimension", "original_intent",
        "--min-locators", "3", "--strict-coverage")
    assert proc.returncode != 0
    assert any(e.startswith("LOCATOR_COUNT_BELOW_MIN:")
               for e in body["errors"])
    proc, body = cli(
        "report-audit", "--report", str(short),
        "--dimension", "original_intent", "--min-locators", "3")
    assert proc.returncode == 0 and body["ok"] is True
    assert any(w.startswith("LOCATOR_COUNT_BELOW_MIN:")
               for w in body["warnings"])

    # Low source coverage in strict mode.
    low = tmp_path / "low.md"
    low.write_text(
        "# 原始意圖\n"
        "doc1.md:1 doc1.md:2 doc1.md:3 "
        "file:doc1.md:1 file:doc1.md:2 file:doc1.md:3 "
        "《doc1》:4 《doc1》:5 《doc1》:6\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(low),
        "--dimension", "original_intent",
        "--source-root", str(src), "--strict-coverage",
        "--min-source-files", "2", "--min-source-coverage", "0.5")
    assert proc.returncode != 0
    assert any(e.startswith("SOURCE_COVERAGE_BELOW_MIN:")
               for e in body["errors"])
    assert any(e.startswith("SOURCE_FILE_COUNT_BELOW_MIN:")
               for e in body["errors"])

    # Invalid explicit file locator (line out of range and missing file).
    bad = tmp_path / "bad.md"
    bad.write_text(
        "# 原始意圖\nfile:doc1.md:999 file:missing.md:1",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(bad),
        "--dimension", "original_intent",
        "--source-root", str(src),
        "--min-locators", "0", "--strict-coverage")
    assert proc.returncode != 0
    invalid = body["explicit_file_locators"]["invalid"]
    assert len(invalid) == 2
    assert any(e.startswith("INVALID_FILE_LOCATOR:")
               for e in body["errors"])


def test_v05_report_audit_rejects_unsafe_duplicate_and_bad_thresholds(tmp_path):
    src = tmp_path / "sources"
    make_sources(src, 3)

    # Traversal / absolute file refs must be invalid, not silently skipped.
    unsafe = tmp_path / "unsafe.md"
    unsafe.write_text(
        "# 原始意圖\nfile:../outside.md:1 file:/etc/passwd:1 "
        "file:C:\\secret.md:1\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(unsafe),
        "--dimension", "original_intent",
        "--source-root", str(src),
        "--min-locators", "0", "--strict-coverage")
    assert proc.returncode != 0
    invalid = body["explicit_file_locators"]["invalid"]
    assert len(invalid) == 3
    assert all(x["reason"] in {"UNSAFE_OR_INVALID_PATH", "INVALID_LINE"}
               for x in invalid)
    assert any(e.startswith("INVALID_FILE_LOCATOR:")
               for e in body["errors"])

    # Repeated identical locators must not satisfy distinct-locator threshold.
    repeated = tmp_path / "repeated.md"
    repeated.write_text(
        "# 原始意圖\n" + " ".join(["L1"] * 12) + "\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(repeated),
        "--dimension", "original_intent",
        "--min-locators", "3", "--strict-coverage",
        "--source-root", str(src))
    assert proc.returncode != 0
    assert body["distinct_locator_count"] == 1
    assert any(e.startswith("LOCATOR_COUNT_BELOW_MIN:")
               for e in body["errors"])
    assert "NO_VALIDATED_FILE_LOCATOR" in body["errors"]

    # Strict coverage without source-root fails closed.
    report = tmp_path / "basic.md"
    report.write_text("# 原始意圖\nfile:doc1.md:1\n", encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(report),
        "--dimension", "original_intent",
        "--strict-coverage")
    assert proc.returncode != 0
    assert "SOURCE_ROOT_REQUIRED_FOR_STRICT_COVERAGE" in body["errors"]

    # Invalid thresholds fail closed (negative / NaN).
    proc, body = cli(
        "report-audit", "--report", str(report),
        "--dimension", "original_intent",
        "--min-source-coverage", "-1")
    assert proc.returncode != 0
    assert body["error"]["code"] == "BAD_THRESHOLD"
    proc, body = cli(
        "report-audit", "--report", str(report),
        "--dimension", "original_intent",
        "--min-source-coverage", "nan")
    assert proc.returncode != 0
    assert body["error"]["code"] == "BAD_THRESHOLD"

    # Incidental mention in prose is not a substantive dimension coverage.
    incidental = tmp_path / "incidental.md"
    incidental.write_text(
        "# 摘要\n這份報告尚未處理需求，也沒有來源證據。\n",
        encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(incidental),
        "--dimension", "requirements", "--min-locators", "0")
    assert proc.returncode != 0
    assert "requirements" in body["missing_dimensions"]

    # Filename range tail with Chinese colon must be validated.
    tail = tmp_path / "tail.md"
    tail.write_text("# 原始意圖\nfile:doc1.md:1-999\n", encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(tail),
        "--dimension", "original_intent",
        "--source-root", str(src), "--min-locators", "0",
        "--strict-coverage")
    assert proc.returncode != 0
    assert body["explicit_file_locators"]["invalid"][0]["reason"] == "LINE_OUT_OF_RANGE"
    colon = tmp_path / "colon.md"
    colon.write_text("# 原始意圖\ndoc1.md：15\n", encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(colon),
        "--dimension", "original_intent",
        "--source-root", str(src), "--min-locators", "0",
        "--min-source-files", "0", "--min-source-coverage", "0",
        "--strict-coverage")
    assert proc.returncode == 0
    assert body["explicit_file_locators"]["valid"] == 1

    # Ambiguous duplicate basename is not silently accepted as validated.
    amb = tmp_path / "amb"
    (amb / "a").mkdir(parents=True)
    (amb / "b").mkdir(parents=True)
    (amb / "a" / "same.md").write_text("one\n", encoding="utf-8")
    (amb / "b" / "same.md").write_text("two\n", encoding="utf-8")
    ambiguous = tmp_path / "ambiguous.md"
    ambiguous.write_text("# 原始意圖\nsame.md:1\n", encoding="utf-8")
    proc, body = cli(
        "report-audit", "--report", str(ambiguous),
        "--dimension", "original_intent",
        "--source-root", str(amb), "--min-locators", "0",
        "--strict-coverage")
    assert proc.returncode != 0
    assert any(x["reason"] == "UNKNOWN_OR_AMBIGUOUS_SOURCE"
               for x in body["explicit_file_locators"]["unresolved"])
    assert "NO_VALIDATED_FILE_LOCATOR" in body["errors"]
