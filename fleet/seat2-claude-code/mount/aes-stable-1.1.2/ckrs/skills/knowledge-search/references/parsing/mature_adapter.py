#!/usr/bin/env python3
"""Mature optional parser adapter (pdfplumber/pypdfium2/python-docx/openpyxl/python-pptx).

Runs only in the caller-configured mature Python runtime. It preserves original
page/sheet/slide/cell locators and never rewrites source documents.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def versions():
    import importlib.metadata as md
    names = ["pdfplumber", "pypdfium2", "python-docx", "openpyxl",
             "python-pptx", "Pillow"]
    out = {}
    for n in names:
        try:
            out[n] = md.version(n)
        except Exception:
            out[n] = "unknown"
    return out


def reject_unsafe_zip(path: Path):
    with zipfile.ZipFile(path) as zf:
        total = 0
        for info in zf.infolist():
            name = info.filename.replace("\\", "/")
            if name.startswith("/") or ".." in Path(name).parts or ":" in name:
                raise ValueError("ZIP_TRAVERSAL")
            if info.flag_bits & 0x1:
                raise ValueError("ZIP_SYMLINK_REJECTED")
            total += info.file_size
            if total > 128 * 1024 * 1024:
                raise ValueError("ZIP_BOMB_REJECTED")


def windows_ocr_png(png_bytes: bytes, ps1: Path) -> dict:
    fd, name = tempfile.mkstemp(suffix=".png")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(png_bytes)
        env = {**os.environ, "CKRS_OCR_IMAGE": name, "PYTHONUTF8": "1"}
        if not shutil.which("powershell.exe"):
            return {"ok": False, "error": "WINDOWS_OCR_UNAVAILABLE"}
        script = (
            "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n"
            + ps1.read_text(encoding="utf-8"))
        encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        cmd = ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
               "-EncodedCommand", encoded]
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=30, check=False)
        try:
            raw_text = (proc.stdout or "").strip()
            start, end = raw_text.find("{"), raw_text.rfind("}")
            body = json.loads(raw_text[start:end + 1]) if start >= 0 else {}
        except Exception:
            body = {"ok": False, "error": (proc.stderr or proc.stdout or "")[-300:]}
        if proc.returncode != 0 or body.get("ok") is not True:
            return {"ok": False, "error": body.get("error") or "OCR_FAILED"}
        return body
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


def parse_pdf(path: Path, ps1: Path) -> dict:
    import pdfplumber
    import pypdfium2 as pdfium
    pages, tables, blocks, warnings = [], [], [], []
    status = "COMPLETE"
    with pdfplumber.open(str(path)) as pdf:
        doc_v = pdfium.PdfDocument(str(path))
        try:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                p_tables = []
                try:
                    extracted = page.extract_tables() or []
                except Exception as exc:
                    extracted = []
                    warnings.append(f"PAGE_{i}_TABLE_EXTRACTION_PARTIAL:{type(exc).__name__}")
                    status = "PARTIAL"
                for ti, tbl in enumerate(extracted, start=1):
                    cells, rows = [], []
                    for ri, row in enumerate(tbl, start=1):
                        row_vals = []
                        for ci, cell in enumerate(row, start=1):
                            val = "" if cell is None else str(cell)
                            row_vals.append(val)
                            cells.append({
                                "row": ri, "col": ci, "text": val,
                                "locator": f"pdf:page={i}:table={ti}:row={ri}:col={ci}",
                            })
                        rows.append(row_vals)
                    t = {"table": ti, "rows": rows, "cells": cells,
                         "locator": f"pdf:page={i}:table={ti}"}
                    tables.append(t)
                    p_tables.append(t)
                ocr = None
                page_text = text
                if not text.strip():
                    try:
                        bitmap = doc_v[i - 1].render(scale=2)
                        img = bitmap.to_pil()
                        buf = io.BytesIO()
                        img.save(buf, format="PNG")
                        ocr = windows_ocr_png(buf.getvalue(), ps1)
                    except Exception as exc:
                        ocr = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
                    if ocr and ocr.get("ok"):
                        page_text = str(ocr.get("text") or "")
                        if not page_text.strip():
                            status = "PARTIAL"
                            warnings.append(f"PAGE_{i}_OCR_UNRELIABLE")
                    else:
                        status = "PARTIAL"
                        warnings.append(f"PAGE_{i}_OCR_UNAVAILABLE")
                pg = {
                    "page": i, "text": page_text, "status": "OK" if page_text or p_tables else "EMPTY",
                    "locator": f"pdf:page={i}",
                    "blocks": [], "tables": p_tables,
                }
                if ocr is not None:
                    pg["ocr"] = {
                        "engine": ocr.get("engine", "Windows.Media.Ocr") if ocr.get("ok") else "Windows.Media.Ocr",
                        "text": ocr.get("text", ""),
                        "lines": ocr.get("lines", []),
                        **({"error": ocr.get("error")} if not ocr.get("ok") else {}),
                    }
                pages.append(pg)
        finally:
            doc_v.close()
    return {
        "parse_status": status,
        "locator_schema": "pdf:page=N[:table=T:row=R:col=C|:ocr-line=N]",
        "pages": pages, "tables": tables, "blocks": blocks, "warnings": warnings,
        "mature_features": ["pdfplumber_text", "pdfplumber_tables",
                            "pypdfium2_render", "Windows.Media.Ocr"],
    }


def parse_docx(path: Path) -> dict:
    reject_unsafe_zip(path)
    import docx
    d = docx.Document(str(path))
    blocks, tables = [], []
    for i, p in enumerate(d.paragraphs, start=1):
        if p.text:
            blocks.append({"kind": "paragraph", "paragraph": i,
                           "text": p.text,
                           "locator": f"docx:paragraph={i}"})
    for ti, t in enumerate(d.tables, start=1):
        rows, cells = [], []
        for ri, row in enumerate(t.rows, start=1):
            vals = []
            for ci, cell in enumerate(row.cells, start=1):
                txt = cell.text
                vals.append(txt)
                cells.append({"row": ri, "col": ci, "text": txt,
                              "locator": f"docx:table={ti}:row={ri}:col={ci}"})
            rows.append(vals)
        tables.append({"table": ti, "rows": rows, "cells": cells,
                       "locator": f"docx:table={ti}"})
    return {
        "parse_status": "COMPLETE",
        "locator_schema": "docx:paragraph=N | docx:table=T:row=R:col=C",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
        "mature_features": ["python-docx_paragraphs", "python-docx_tables"],
    }


def parse_xlsx(path: Path) -> dict:
    reject_unsafe_zip(path)
    import openpyxl
    from openpyxl.utils import get_column_letter
    wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
    blocks, tables = [], []
    for ws in wb.worksheets:
        cells, maxr, maxc = [], 0, 0
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is None:
                    continue
                val = str(cell.value)
                r, c = cell.row, cell.column
                ref = f"{get_column_letter(c)}{r}"
                loc = f"xlsx:sheet={ws.title}!{ref}"
                item = {"sheet": ws.title, "ref": ref, "row": r, "col": c,
                        "text": val, "locator": loc}
                cells.append(item)
                blocks.append({"kind": "cell", **item})
                maxr, maxc = max(maxr, r), max(maxc, c)
        tables.append({"sheet": ws.title, "locator": f"xlsx:sheet={ws.title}",
                       "rows": maxr, "cols": maxc, "cells": cells})
    wb.close()
    return {
        "parse_status": "COMPLETE", "locator_schema": "xlsx:sheet=NAME!A1",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
        "mature_features": ["openpyxl_workbook", "openpyxl_cells"],
    }


def parse_pptx(path: Path) -> dict:
    reject_unsafe_zip(path)
    from pptx import Presentation
    prs = Presentation(str(path))
    blocks, tables = [], []
    for si, slide in enumerate(prs.slides, start=1):
        for hi, shape in enumerate(slide.shapes, start=1):
            if not getattr(shape, "has_text_frame", False):
                continue
            for pi, para in enumerate(shape.text_frame.paragraphs, start=1):
                text = para.text
                if text:
                    blocks.append({
                        "kind": "shape_text", "slide": si, "shape": hi,
                        "text": text,
                        "locator": f"pptx:slide={si}:shape={hi}:paragraph={pi}",
                    })
    return {
        "parse_status": "COMPLETE",
        "locator_schema": "pptx:slide=S:shape=H:paragraph=P",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
        "mature_features": ["python-pptx_slides", "python-pptx_shapes"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ocr-script", type=Path, required=True)
    ns = ap.parse_args()
    ext = ns.path.suffix.lower()
    if ext == ".pdf":
        res = parse_pdf(ns.path, ns.ocr_script)
    elif ext == ".docx":
        res = parse_docx(ns.path)
    elif ext == ".xlsx":
        res = parse_xlsx(ns.path)
    elif ext == ".pptx":
        res = parse_pptx(ns.path)
    else:
        raise ValueError(f"UNSUPPORTED_MATURE_EXTENSION:{ext}")
    res["parser"] = {
        "name": "ckrs_mature_runtime_adapter",
        "version": "; ".join(f"{k}={v}" for k, v in versions().items()),
        "libraries": versions(),
    }
    ns.out.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps({"ok": True, "parser": res["parser"],
                      "parse_status": res["parse_status"]}))


if __name__ == "__main__":
    main()
