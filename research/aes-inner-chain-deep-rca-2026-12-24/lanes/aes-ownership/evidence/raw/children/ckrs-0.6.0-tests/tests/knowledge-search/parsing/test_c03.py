from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = Path(__file__).resolve().parent / "fixtures"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args], cwd=str(ROOT), env=ENV,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def test_parse_pdf_pages_tables_bbox_and_scan_ocr(tmp_path):
    out = tmp_path / "parsed"
    proc, body = cli(
        "parse", "--path", str(FIX / "pdf" / "multi_page_table.pdf"),
        "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    doc = body["document"]
    assert doc["parse_status"] == "COMPLETE"
    assert len(doc["pages"]) == 3
    assert "ALPHA-4821" in doc["pages"][0]["text"]
    page2 = doc["pages"][1]
    assert page2["locator"] == "pdf:page=2"
    tables = page2["tables"]
    assert len(tables) == 1 and len(tables[0]["cells"]) == 4
    cells = {(c["row"], c["col"]): c for c in tables[0]["cells"]}
    assert cells[(2, 2)]["text"] == "ROW2_COL2_2279"
    assert cells[(2, 2)]["locator"] == "pdf:page=2:table=1:row=2:col=2"
    assert cells[(1, 2)]["text"] == "ROW1_COL2_6815"
    assert all(len(c["bbox"]) == 4 and c["bbox"][2] > c["bbox"][0]
               for c in tables[0]["cells"])
    page3 = doc["pages"][2]
    assert page3["status"] == "OCR"
    assert "SCAN-4821-ZEBRA" in page3["text"]
    assert page3["ocr"]["engine"] == "Windows.Media.Ocr"
    assert page3["ocr"]["language"] == "zh-Hant-TW"
    assert page3["ocr"]["lines"] and page3["ocr"]["lines"][0]["words"]
    bbox = page3["ocr"]["lines"][0]["words"][0]["bbox"]
    assert bbox[2] > 0 and bbox[3] > 0
    assert any(b["locator"] == "pdf:page=3:ocr-line=1"
               for b in page3["blocks"])
    raw = json.loads((out / "document.json").read_text(encoding="utf-8"))
    assert raw["source_sha256"] == doc["source_sha256"]
    assert raw["derived_only"] is True


def test_parse_office_preserves_paragraph_table_cell_slide_locators(tmp_path):
    proc, docx = cli(
        "parse", "--path", str(FIX / "office" / "sample.docx"))
    assert proc.returncode == 0
    doc = docx["document"]
    assert doc["parse_status"] == "COMPLETE"
    assert any(b["text"] == "DOCX paragraph token DOCX-PARA-5501"
               and b["locator"] == "docx:paragraph=1"
               for b in doc["blocks"])
    cells = {c["locator"]: c["text"] for t in doc["tables"]
             for c in t["cells"]}
    assert cells["docx:table=1:row=2:col=2"] == "DOCX-CELL-8820"

    proc, xlsx = cli(
        "parse", "--path", str(FIX / "office" / "sample.xlsx"))
    assert proc.returncode == 0
    blocks = {b["locator"]: b["text"] for b in xlsx["document"]["blocks"]}
    assert blocks["xlsx:sheet=Data!B2"] == "XLSX-CELL-6403"

    proc, pptx = cli(
        "parse", "--path", str(FIX / "office" / "sample.pptx"))
    assert proc.returncode == 0
    assert any(b["text"] == "PPTX-SLIDE-3307"
               and b["locator"] == "pptx:slide=1:shape=2:paragraph=1"
               for b in pptx["document"]["blocks"])

    proc, md = cli(
        "parse", "--path", str(FIX / "hybrid-docs" / "checkpoint.md"))
    assert proc.returncode == 0
    assert any(b["locator"].startswith("text:line=")
               for b in md["document"]["blocks"])


def test_parse_negative_traversal_dtd_truncated_and_unreliable_ocr(tmp_path):
    proc, body = cli(
        "parse", "--path", str(FIX / "malicious" / "zip_traversal.docx"))
    assert proc.returncode != 0 and body["ok"] is False
    assert body["error"]["code"] == "ZIP_TRAVERSAL"
    assert not (FIX / "malicious" / "escape_should_not_exist.txt").exists()

    proc, body = cli(
        "parse", "--path", str(FIX / "malicious" / "dtd.xml"))
    assert proc.returncode != 0 and body["ok"] is False
    assert body["error"]["code"] == "XML_DTD_OR_ENTITY_REJECTED"

    truncated = tmp_path / "truncated.pdf"
    data = (FIX / "pdf" / "multi_page_table.pdf").read_bytes()
    truncated.write_bytes(data[:700])
    proc, body = cli("parse", "--path", str(truncated))
    assert proc.returncode == 0 and body["ok"] is True
    doc = body["document"]
    assert doc["parse_status"] == "PARTIAL"
    assert any("TRUNCATED" in w or "EOF" in w for w in doc["warnings"])
    for cell in [c for t in doc.get("tables", []) for c in t["cells"]]:
        assert cell["locator"].startswith("pdf:page=")

    proc, body = cli(
        "parse", "--path", str(FIX / "pdf" / "blank_scan.pdf"))
    assert proc.returncode == 0
    doc = body["document"]
    assert doc["parse_status"] == "PARTIAL"
    assert any("OCR_UNRELIABLE" in w for w in doc["warnings"])
    assert doc["pages"][0]["text"] == ""


def test_hybrid_oracle_exact_chinese_english_and_synonym(tmp_path):
    oracle = json.loads((FIX / "oracle" / "relevance.json").read_text(
        encoding="utf-8"))
    idx = tmp_path / "index"
    proc, body = cli(
        "hybrid-index",
        "--registry", str(FIX / "hybrid-registry.json"),
        "--index-dir", str(idx))
    assert proc.returncode == 0 and body["ok"] is True
    assert (idx / "index.json").is_file()
    for case in oracle["cases"]:
        out = tmp_path / case["kind"]
        proc, body = cli(
            "hybrid-search", "--index-dir", str(idx),
            "--registry", str(FIX / "hybrid-registry.json"),
            "--query", case["query"], "--out", str(out))
        assert proc.returncode == 0, proc.stderr
        assert body["ok"] is True
        assert body["status"] == "HIT"
        assert body["mode"] == "local_hybrid_bm25_charvector_rerank"
        assert body["engine"]["qmd_installed"] is False
        assert "QMD" in " ".join(body["engine_limitations"])
        assert body["results"][0]["path"] == case["expected_top"]
        top = body["results"][0]
        assert top["locator"]["path"] == case["expected_top"]
        assert top["locator"]["line_start"] >= 1
        assert top["bm25"] >= 0 and top["vector"] >= 0 and top["score"] > 0
        raw = json.loads((out / "hybrid-result.json").read_text(
            encoding="utf-8"))
        assert raw["results"][0]["path"] == case["expected_top"]
        if case["kind"] == "synonym_zh":
            assert "recovery" in body["synonym_expansions"]
            assert "resume" in body["synonym_expansions"]
            assert "power loss" in body["expanded_query"]


def _copy_hybrid_base(tmp_path: Path) -> Path:
    base = tmp_path / "hybrid"
    base.mkdir(parents=True, exist_ok=True)
    shutil.copytree(FIX / "hybrid-docs", base / "hybrid-docs")
    shutil.copyfile(FIX / "hybrid-registry.json", base / "hybrid-registry.json")
    return base


def test_hybrid_negative_stale_permission_and_model(tmp_path):
    # stale file
    base = _copy_hybrid_base(tmp_path / "stale")
    idx = base / "index"
    reg = base / "hybrid-registry.json"
    proc, _ = cli("hybrid-index", "--registry", str(reg),
                  "--index-dir", str(idx))
    assert proc.returncode == 0
    with (base / "hybrid-docs" / "recovery.md").open("a", encoding="utf-8") as f:
        f.write("\nchanged after index\n")
    proc, body = cli("hybrid-search", "--index-dir", str(idx),
                     "--registry", str(reg), "--query", "斷電後續跑")
    assert proc.returncode == 0
    assert body["status"] == "PARTIAL"
    assert body["reason"] == "INDEX_STALE_OR_PARTIAL"
    assert body["results"] == []
    proc, body = cli("hybrid-search", "--index-dir", str(idx),
                     "--registry", str(reg), "--query", "斷電後續跑",
                     "--allow-exact-fallback")
    assert proc.returncode == 0
    assert body["mode"] == "exact_fallback"
    assert body["fallback_not_hybrid"] is True
    assert body["status"] == "PARTIAL"

    # permission / registry change
    base2 = _copy_hybrid_base(tmp_path / "perm")
    idx2 = base2 / "index"
    reg2 = base2 / "hybrid-registry.json"
    cli("hybrid-index", "--registry", str(reg2), "--index-dir", str(idx2))
    data = json.loads(reg2.read_text(encoding="utf-8"))
    data["roots"][0]["authorized"] = False
    reg2.write_text(json.dumps(data, indent=2), encoding="utf-8")
    proc, body = cli("hybrid-search", "--index-dir", str(idx2),
                     "--registry", str(reg2), "--query", "checkpoint-wal")
    assert body["status"] == "PARTIAL"
    assert body["reason"] == "REGISTRY_OR_AUTHORIZATION_CHANGED"
    assert body["results"] == []

    # model/config fingerprint failure
    base3 = _copy_hybrid_base(tmp_path / "model")
    idx3 = base3 / "index"
    reg3 = base3 / "hybrid-registry.json"
    cli("hybrid-index", "--registry", str(reg3), "--index-dir", str(idx3))
    cfg = json.loads((ROOT / "config" / "ckrs" / "knowledge" / "parsing" /
                      "hybrid-config.json").read_text(encoding="utf-8"))
    cfg["model_fingerprint"] = "broken-model-v0"
    bad_cfg = base3 / "bad-hybrid-config.json"
    bad_cfg.write_text(json.dumps(cfg), encoding="utf-8")
    proc, body = cli("hybrid-search", "--index-dir", str(idx3),
                     "--registry", str(reg3), "--query", "checkpoint-wal",
                     "--config", str(bad_cfg))
    assert body["status"] == "ERROR"
    assert body["reason"] == "MODEL_OR_CONFIG_FINGERPRINT_MISMATCH"
    assert body["results"] == []
