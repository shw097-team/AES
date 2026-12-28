#!/usr/bin/env python3
"""C03 slice verifier."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[6]
CLI = PRODUCT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = PRODUCT / "tests" / "knowledge-search" / "parsing" / "fixtures"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(raw: Path, name: str, cmd, timeout=120):
    proc = subprocess.run(cmd, cwd=str(PRODUCT), env=ENV, capture_output=True,
                          text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=False)
    (raw / f"{name}.stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
    (raw / f"{name}.stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
    (raw / f"{name}.exit.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
    return proc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--formal-root", required=True)
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--artifact-rel-dir", required=True)
    a = ap.parse_args()
    art = Path(a.artifact_dir)
    raw = art / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "ok": bool(cond), "detail": str(detail)})
        if not cond:
            raise RuntimeError(f"C03_CHECK_FAILED:{name}:{detail}")

    p = run(raw, "pytest", [sys.executable, "-m", "pytest", "-q",
                            "tests/knowledge-search/parsing/test_c03.py"])
    ok("pytest", p.returncode == 0, p.stderr[-300:] or p.stdout[-300:])

    pdf_out = art / "pdf"
    p = run(raw, "parse_pdf", [sys.executable, str(CLI), "parse", "--path",
                               str(FIX / "pdf" / "multi_page_table.pdf"),
                               "--out", str(pdf_out)])
    doc = (json.loads(p.stdout).get("document") or {})
    cells = [c for t in doc.get("tables", []) for c in t.get("cells", [])]
    ok("pdf_table_page_locator",
       p.returncode == 0 and doc.get("parse_status") == "COMPLETE"
       and any(c.get("text") == "ROW2_COL2_2279"
               and c.get("locator") == "pdf:page=2:table=1:row=2:col=2"
               for c in cells), "table cell locator")
    pages = doc.get("pages", [])
    ok("pdf_scan_ocr",
       len(pages) >= 3 and "SCAN-4821-ZEBRA" in (pages[2].get("text") or "")
       and (pages[2].get("ocr") or {}).get("engine") == "Windows.Media.Ocr"
       and pages[2]["ocr"].get("lines"),
       "page 3 OCR text/bbox")

    office_out = art / "office"
    p = run(raw, "parse_office", [sys.executable, str(CLI), "parse", "--path",
                                  str(FIX / "office" / "sample.docx"),
                                  "--out", str(office_out)])
    odoc = json.loads(p.stdout).get("document") or {}
    ocells = [c for t in odoc.get("tables", []) for c in t.get("cells", [])]
    ok("docx_cell",
       p.returncode == 0
       and any(c.get("locator") == "docx:table=1:row=2:col=2"
               and c.get("text") == "DOCX-CELL-8820" for c in ocells),
       "docx table cell locator")

    p = run(raw, "parse_xlsx", [sys.executable, str(CLI), "parse", "--path",
                                str(FIX / "office" / "sample.xlsx")])
    xdoc = json.loads(p.stdout).get("document") or {}
    ok("xlsx_cell",
       p.returncode == 0 and any(b.get("locator") == "xlsx:sheet=Data!B2"
                                 and b.get("text") == "XLSX-CELL-6403"
                                 for b in xdoc.get("blocks", [])),
       "xlsx sheet/cell locator")

    idx = art / "hybrid-index"
    p = run(raw, "hybrid_index", [sys.executable, str(CLI), "hybrid-index",
                                  "--registry", str(FIX / "hybrid-registry.json"),
                                  "--index-dir", str(idx)])
    ok("hybrid_index", p.returncode == 0 and (idx / "index.json").is_file(),
       "index raw")
    oracle = json.loads((FIX / "oracle" / "relevance.json").read_text(
        encoding="utf-8"))
    for case in oracle["cases"]:
        out = art / f"hybrid-{case['kind']}"
        p = run(raw, f"hybrid_{case['kind']}", [
            sys.executable, str(CLI), "hybrid-search",
            "--index-dir", str(idx), "--registry",
            str(FIX / "hybrid-registry.json"), "--query", case["query"],
            "--out", str(out)])
        body = json.loads(p.stdout) if p.returncode == 0 else {}
        results = body.get("results") or []
        ok(f"oracle_{case['kind']}",
           p.returncode == 0 and body.get("status") == "HIT"
           and results and results[0].get("path") == case["expected_top"]
           and body.get("mode") == "local_hybrid_bm25_charvector_rerank",
           f"top={results[0].get('path') if results else None}")

    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C03VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    formal = Path(a.formal_root).resolve()
    artifacts = {}
    for pth in sorted(art.resolve().rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C03",
        "evidence": [
            {"kind": "pytest", "raw": f"{a.artifact_rel_dir}/raw/pytest.stdout.txt"},
            {"kind": "pdf-table-ocr",
             "raw": f"{a.artifact_rel_dir}/raw/parse_pdf.stdout.txt"},
            {"kind": "hybrid-oracle",
             "raw": f"{a.artifact_rel_dir}/raw/hybrid_synonym_zh.stdout.txt"},
            {"kind": "summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
