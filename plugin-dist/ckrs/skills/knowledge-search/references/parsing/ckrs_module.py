"""C03 structured parsing and local hybrid retrieval."""

from __future__ import annotations

import argparse
import base64
import collections
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

from ckrs_runtime.core import (
    CliError, SCHEMA_VERSION, atomic_write_bytes, bundled_config_path,
    canonical_bytes,
    has_reparse_in_existing_path, is_reparse_point, read_file_checked,
    read_json, sha256_bytes, sha256_file, utc_now, write_json_atomic,
)

try:  # real hardened XML when available
    from defusedxml import ElementTree as DEFUSED_ET  # type: ignore
except Exception:  # noqa: BLE001
    DEFUSED_ET = None


OCR_SCRIPT = Path(__file__).with_name("ocr_windows.ps1")
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"
P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


class ParseReject(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _same_path(a: Path, b: Path) -> bool:
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(
        str(Path(b).resolve()))


def _safe_xml(data: bytes):
    if re.search(rb"<!\s*(?:DOCTYPE|ENTITY)\b", data, re.IGNORECASE):
        raise ParseReject("XML_DTD_OR_ENTITY_REJECTED",
                          "DTD/ENTITY is disabled for source-as-data")
    try:
        if DEFUSED_ET is not None:
            return DEFUSED_ET.fromstring(data)
        return ET.fromstring(data)
    except ParseReject:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ParseReject("XML_INVALID", f"XML parse failed: {exc}") from exc


def _validate_zip(zf: zipfile.ZipFile) -> list[str]:
    names = []
    total = 0
    infos = zf.infolist()
    if len(infos) > 512:
        raise ParseReject("ZIP_BOMB", "too many zip members")
    for info in infos:
        name = info.filename.replace("\\", "/")
        if (name.startswith("/") or re.match(r"^[A-Za-z]:", name)
                or ".." in [p for p in name.split("/") if p]):
            raise ParseReject("ZIP_TRAVERSAL", f"unsafe member: {info.filename}")
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise ParseReject("ZIP_SYMLINK", f"symlink member: {info.filename}")
        if info.file_size > 20 * 1024 * 1024:
            raise ParseReject("ZIP_BOMB", "member too large")
        total += info.file_size
        if total > 50 * 1024 * 1024:
            raise ParseReject("ZIP_BOMB", "archive expands too large")
        if info.file_size > 1024 * 1024 and info.compress_size > 0:
            if info.file_size / max(1, info.compress_size) > 200:
                raise ParseReject("ZIP_BOMB", "compression ratio too high")
        names.append(name)
    return names


def _zip_read(zf: zipfile.ZipFile, name: str) -> bytes:
    return zf.read(name)


def _ocr_image(image_bytes: bytes, suffix: str = ".jpg") -> dict:
    if os.name != "nt" or not shutil.which("powershell.exe") or not OCR_SCRIPT.is_file():
        return {"ok": False, "error": "WINDOWS_OCR_UNAVAILABLE"}
    try:
        script = OCR_SCRIPT.read_text(encoding="utf-8")
        encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
        with tempfile.TemporaryDirectory(prefix="ckrs-ocr-") as td:
            image = Path(td) / f"scan{suffix}"
            image.write_bytes(image_bytes)
            env = dict(os.environ)
            env["CKRS_OCR_IMAGE"] = str(image)
            proc = subprocess.run(
                ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
                 "-EncodedCommand", encoded],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=40, env=env, check=False)
        text = (proc.stdout or "").strip()
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            return {"ok": False, "error": f"OCR_NO_JSON:rc={proc.returncode}"}
        data = json.loads(text[start:end + 1])
        if proc.returncode != 0:
            data["ok"] = False
        return data
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"OCR_ERROR:{type(exc).__name__}:{exc}"}


def _pdf_unescape(raw: str) -> str:
    def repl(m):
        g = m.group(1)
        if g in ("n", "r", "t", "b", "f"):
            return {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}[g]
        if g in ("(", ")", "\\"):
            return g
        if re.fullmatch(r"[0-7]{1,3}", g):
            return chr(int(g, 8))
        return g
    return re.sub(r"\\([nrtbf()\\]|[0-7]{1,3})", repl, raw)


def _pdf_stream_data(dict_bytes: bytes, stream: bytes):
    data = stream
    filters = re.findall(rb"/([A-Za-z0-9]+Decode)", dict_bytes)
    for flt in filters:
        if flt == b"ASCII85Decode":
            payload = data
            if not payload.startswith(b"<~"):
                payload = b"<~" + payload
            if not payload.endswith(b"~>"):
                payload = payload + b"~>"
            data = base64.a85decode(payload, adobe=True)
        elif flt == b"FlateDecode":
            data = zlib.decompress(data)
        elif flt == b"DCTDecode":
            pass
        # other filters remain undecoded and will be reported as partial
    return data, [f.decode("ascii", "replace") for f in filters]


def _pdf_objects(data: bytes) -> dict[int, dict]:
    objs = {}
    for m in re.finditer(rb"(\d+)\s+(\d+)\s+obj\b(.*?)endobj", data, re.S):
        num = int(m.group(1))
        body = m.group(3)
        s = body.find(b"stream")
        e = body.find(b"endstream", s) if s >= 0 else -1
        if s >= 0 and e >= 0:
            dict_part = body[:s]
            stream = body[s + 6:e]
            if stream.startswith(b"\r\n"):
                stream = stream[2:]
            elif stream.startswith((b"\r", b"\n")):
                stream = stream[1:]
            if stream.endswith(b"\r\n"):
                stream = stream[:-2]
            elif stream.endswith((b"\r", b"\n")):
                stream = stream[:-1]
        else:
            dict_part, stream = body, b""
        objs[num] = {"dict": dict_part, "stream": stream}
    return objs


def _pdf_page_order(objs: dict[int, dict]) -> list[int]:
    pages_root = None
    for o in objs.values():
        if re.search(rb"/Type\s*/Catalog\b", o["dict"]):
            m = re.search(rb"/Pages\s+(\d+)\s+0\s+R", o["dict"])
            if m:
                pages_root = int(m.group(1))
                break
    order: list[int] = []

    def visit(num: int, seen):
        if num in seen or num not in objs:
            return
        seen.add(num)
        d = objs[num]["dict"]
        if re.search(rb"/Type\s*/Pages\b", d):
            m = re.search(rb"/Kids\s*\[(.*?)\]", d, re.S)
            if m:
                for ref in re.findall(rb"(\d+)\s+0\s+R", m.group(1)):
                    visit(int(ref), seen)
        elif re.search(rb"/Type\s*/Page\b", d):
            order.append(num)

    if pages_root is not None:
        visit(pages_root, set())
    if not order:
        order = [num for num, o in sorted(objs.items())
                 if re.search(rb"/Type\s*/Page\b", o["dict"])
                 and not re.search(rb"/Type\s*/Pages\b", o["dict"])]
    return order


def _pdf_text_runs(content: bytes) -> list[dict]:
    text = content.decode("latin-1", errors="replace")
    x = y = 0.0
    runs = []
    for line in text.splitlines():
        tm = re.search(
            r"([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+"
            r"([-\d.]+)\s+([-\d.]+)\s+Tm\b", line)
        if tm:
            x, y = float(tm.group(5)), float(tm.group(6))
        else:
            td = re.search(r"([-\d.]+)\s+([-\d.]+)\s+T[dD]\b", line)
            if td:
                x += float(td.group(1))
                y += float(td.group(2))
        for sm in re.finditer(r"\((?:\\.|[^\\()])*\)\s*Tj\b", line):
            literal = sm.group(0).rsplit(")", 1)[0][1:]
            value = _pdf_unescape(literal)
            if value.strip():
                runs.append({"text": value, "x": round(x, 2), "y": round(y, 2)})
    return runs


def _pdf_group_lines(runs: list[dict]):
    rows = []
    for run in sorted(runs, key=lambda r: (-r["y"], r["x"])):
        found = None
        for row in rows:
            if abs(row["y"] - run["y"]) <= 4.0:
                found = row
                break
        if found is None:
            rows.append({"y": run["y"], "runs": [run]})
        else:
            found["runs"].append(run)
    for row in rows:
        row["runs"].sort(key=lambda r: r["x"])
    rows.sort(key=lambda r: -r["y"])
    return rows


def _pdf_tables(page_no: int, rows: list[dict]) -> tuple[list[dict], set[int]]:
    table_rows = []
    for ridx, row in enumerate(rows):
        runs = row["runs"]
        if len(runs) < 2:
            continue
        gaps = [runs[i + 1]["x"] - runs[i]["x"] for i in range(len(runs) - 1)]
        if any(g >= 30 for g in gaps):
            table_rows.append((ridx, row))
    if len(table_rows) < 2:
        return [], set()
    max_cols = max(len(row["runs"]) for _, row in table_rows)
    cells = []
    x_vals, y_vals = [], []
    for r_i, (_, row) in enumerate(table_rows, start=1):
        for c_i, run in enumerate(row["runs"], start=1):
            x, y = run["x"], run["y"]
            x_vals.append(x)
            y_vals.append(y)
            cells.append({
                "row": r_i, "col": c_i, "text": run["text"],
                "bbox": [x, y, x + max(20, len(run["text"]) * 6.0), y + 12],
                "locator": (
                    f"pdf:page={page_no}:table=1:row={r_i}:col={c_i}"),
            })
    table = {
        "table": 1, "page": page_no, "row_count": len(table_rows),
        "col_count": max_cols, "locator": f"pdf:page={page_no}:table=1",
        "bbox": [min(x_vals), min(y_vals),
                 max(x_vals) + 100, max(y_vals) + 12],
        "cells": cells,
        "rows": [
            [r["text"] for r in row["runs"]] for _, row in table_rows
        ],
    }
    used = {idx for idx, _ in table_rows}
    return [table], used


def _pdf_image_bytes(objs: dict[int, dict], page_dict: bytes) -> list[bytes]:
    refs = []
    # Inline XObject map, or a referenced Resources object.
    sources = [page_dict]
    rm = re.search(rb"/Resources\s+(\d+)\s+0\s+R", page_dict)
    if rm and int(rm.group(1)) in objs:
        sources.append(objs[int(rm.group(1))]["dict"])
    for src in sources:
        for xm in re.finditer(rb"/XObject\s*<<(.*?)>>", src, re.S):
            refs.extend(int(r) for r in re.findall(rb"(\d+)\s+0\s+R",
                                                   xm.group(1)))
    images = []
    seen = set()
    queue = list(refs)
    while queue:
        num = queue.pop(0)
        if num in seen or num not in objs:
            continue
        seen.add(num)
        obj = objs[num]
        d = obj["dict"]
        if re.search(rb"/Subtype\s*/Image\b", d):
            try:
                decoded, filters = _pdf_stream_data(d, obj["stream"])
                if "DCTDecode" in filters:
                    images.append(decoded)
                elif "FlateDecode" in filters:
                    # Raw raster images are kept for bounded OCR only when a
                    # standard container can be formed; DCT fixtures are the
                    # supported scanned-page fallback.
                    continue
            except Exception:  # noqa: BLE001
                continue
        for xm in re.finditer(rb"/XObject\s*<<(.*?)>>", d, re.S):
            queue.extend(int(r) for r in re.findall(rb"(\d+)\s+0\s+R",
                                                     xm.group(1)))
    return images


def _parse_pdf(data: bytes, truncated: bool) -> dict:
    warnings = []
    pages = []
    tables = []
    blocks = []
    parse_status = "COMPLETE"
    if truncated:
        warnings.append("SOURCE_TRUNCATED")
        parse_status = "PARTIAL"
    if not data.startswith(b"%PDF"):
        warnings.append("PDF_HEADER_INVALID")
        parse_status = "PARTIAL"
    if not data.rstrip().endswith(b"%%EOF"):
        warnings.append("PDF_EOF_MISSING_TRUNCATED")
        parse_status = "PARTIAL"
    objs = _pdf_objects(data)
    order = _pdf_page_order(objs)
    if not order:
        warnings.append("NO_PDF_PAGE_OBJECTS")
        parse_status = "PARTIAL"
    for pno, ref in enumerate(order[:500], start=1):
        page_obj = objs[ref]
        pdict = page_obj["dict"]
        content_chunks = []
        for cm in re.finditer(rb"/Contents\s+(\d+)\s+0\s+R", pdict):
            cref = int(cm.group(1))
            if cref not in objs:
                continue
            obj = objs[cref]
            try:
                decoded, flags = _pdf_stream_data(obj["dict"], obj["stream"])
                if any(f not in ("ASCII85Decode", "FlateDecode")
                       for f in flags):
                    warnings.append("PDF_FILTER_UNSUPPORTED")
                    parse_status = "PARTIAL"
                content_chunks.append(decoded)
            except Exception:  # noqa: BLE001
                warnings.append(f"PDF_CONTENT_DECODE_ERROR_PAGE_{pno}")
                parse_status = "PARTIAL"
        runs = []
        for chunk in content_chunks:
            runs.extend(_pdf_text_runs(chunk))
        rows = _pdf_group_lines(runs)
        p_tables, table_row_ids = _pdf_tables(pno, rows)
        tables.extend(p_tables)
        page_blocks = []
        line_no = 0
        for ridx, row in enumerate(rows):
            line_no += 1
            if ridx in table_row_ids:
                continue
            txt = " ".join(r["text"] for r in row["runs"])
            xs = [r["x"] for r in row["runs"]]
            block = {
                "page": pno, "text": txt,
                "locator": f"pdf:page={pno}:line={line_no}",
                "bbox": [min(xs), row["y"], max(xs) + len(txt) * 6.0,
                         row["y"] + 12],
            }
            page_blocks.append(block)
            blocks.append(block)
        page_text = "\n".join(
            [" ".join(r["text"] for r in row["runs"]) for row in rows])
        ocr_info = None
        page_status = "TEXT" if runs else "EMPTY"
        if not runs:
            images = _pdf_image_bytes(objs, pdict)
            if images:
                ocr = _ocr_image(images[0], ".jpg")
                if ocr.get("ok") is True:
                    ocr_text = str(ocr.get("text") or "").strip()
                    lines = ocr.get("lines") or []
                    if ocr_text and lines:
                        page_text = ocr_text
                        page_status = "OCR"
                        ocr_info = {
                            "engine": ocr.get("engine"),
                            "language": ocr.get("language"),
                            "text": ocr_text,
                            "lines": lines,
                            "confidence": "NOT_PROVIDED",
                        }
                        warnings.append("OCR_CONFIDENCE_NOT_PROVIDED")
                        for li, line in enumerate(lines, start=1):
                            b = {
                                "page": pno, "text": line.get("text", ""),
                                "locator": f"pdf:page={pno}:ocr-line={li}",
                                "words": line.get("words", []),
                            }
                            page_blocks.append(b)
                            blocks.append(b)
                    else:
                        page_status = "OCR_UNRELIABLE"
                        parse_status = "PARTIAL"
                        warnings.append(f"OCR_UNRELIABLE_PAGE_{pno}")
                        ocr_info = {"engine": ocr.get("engine"),
                                    "error": "NO_WORDS_OR_TEXT"}
                else:
                    page_status = "OCR_UNAVAILABLE"
                    parse_status = "PARTIAL"
                    warnings.append(f"OCR_UNAVAILABLE_PAGE_{pno}")
                    ocr_info = {"error": ocr.get("error")}
            elif page_blocks:
                pass
        pages.append({
            "page": pno, "text": page_text, "status": page_status,
            "locator": f"pdf:page={pno}", "blocks": page_blocks,
            "tables": p_tables, "ocr": ocr_info,
        })
    return {
        "parse_status": parse_status,
        "parser": {"name": "ckrs_pdf_stdlib_fallback",
                   "version": "1", "notes": "real PDF object/stream parser; optional rich adapters not required"},
        "locator_schema": "pdf:page=N[:line=N|:table=T:row=R:col=C|:ocr-line=N]",
        "pages": pages, "tables": tables, "blocks": blocks,
        "warnings": sorted(set(warnings)),
    }


def _docx_parse(data: bytes) -> dict:
    blocks, tables = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        _validate_zip(zf)
        if "word/document.xml" not in zf.namelist():
            raise ParseReject("DOCX_STRUCTURE", "missing word/document.xml")
        root = _safe_xml(_zip_read(zf, "word/document.xml"))
        body = root.find(W_NS + "body")
        p_no = 0
        t_no = 0
        for child in list(body) if body is not None else []:
            if child.tag == W_NS + "p":
                text = "".join(t.text or "" for t in child.iter(W_NS + "t"))
                if text:
                    p_no += 1
                    blocks.append({
                        "kind": "paragraph", "paragraph": p_no, "text": text,
                        "locator": f"docx:paragraph={p_no}",
                    })
            elif child.tag == W_NS + "tbl":
                t_no += 1
                cells = []
                rows = []
                for r_i, tr in enumerate(child.findall(W_NS + "tr"), start=1):
                    row_vals = []
                    for c_i, tc in enumerate(tr.findall(W_NS + "tc"), start=1):
                        txt = "".join(t.text or "" for t in tc.iter(W_NS + "t"))
                        row_vals.append(txt)
                        cells.append({
                            "row": r_i, "col": c_i, "text": txt,
                            "locator": f"docx:table={t_no}:row={r_i}:col={c_i}",
                        })
                    rows.append(row_vals)
                tables.append({"table": t_no, "rows": rows, "cells": cells,
                               "locator": f"docx:table={t_no}"})
    return {
        "parse_status": "COMPLETE",
        "parser": {"name": "ckrs_ooxml_stdlib", "version": "1"},
        "locator_schema": "docx:paragraph=N | docx:table=T:row=R:col=C",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
    }


def _xlsx_parse(data: bytes) -> dict:
    blocks, tables = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        _validate_zip(zf)
        names = set(zf.namelist())
        wb = _safe_xml(_zip_read(zf, "xl/workbook.xml"))
        shared = []
        if "xl/sharedStrings.xml" in names:
            sroot = _safe_xml(_zip_read(zf, "xl/sharedStrings.xml"))
            for si in sroot.findall(MAIN_NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(MAIN_NS + "t")))
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rroot = _safe_xml(_zip_read(zf, "xl/_rels/workbook.xml.rels"))
            for rel in rroot.findall(PKG_REL_NS + "Relationship"):
                rels[rel.attrib.get("Id")] = rel.attrib.get("Target", "")
        for sheet in wb.findall(".//" + MAIN_NS + "sheet"):
            sname = sheet.attrib.get("name", "Sheet")
            rid = sheet.attrib.get(REL_NS + "id")
            target = rels.get(rid, "")
            target = target.lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            if target not in names:
                continue
            sroot = _safe_xml(_zip_read(zf, target))
            cells = []
            max_r = max_c = 0
            for row in sroot.findall(".//" + MAIN_NS + "row"):
                for c in row.findall(MAIN_NS + "c"):
                    ref = c.attrib.get("r", "")
                    if not ref:
                        continue
                    t = c.attrib.get("t")
                    if t == "s":
                        v = c.find(MAIN_NS + "v")
                        try:
                            text = shared[int(v.text)] if v is not None else ""
                        except Exception:  # noqa: BLE001
                            text = ""
                    elif t == "inlineStr":
                        text = "".join(x.text or "" for x in c.iter(MAIN_NS + "t"))
                    else:
                        v = c.find(MAIN_NS + "v")
                        text = v.text if v is not None and v.text else ""
                    m = re.match(r"([A-Z]+)(\d+)", ref)
                    if m:
                        col_no = 0
                        for ch in m.group(1):
                            col_no = col_no * 26 + ord(ch) - 64
                        max_r = max(max_r, int(m.group(2)))
                        max_c = max(max_c, col_no)
                    loc = f"xlsx:sheet={sname}!{ref}"
                    cell = {"sheet": sname, "ref": ref, "row": int(m.group(2)) if m else None,
                            "col": col_no if m else None, "text": text,
                            "locator": loc}
                    cells.append(cell)
                    blocks.append({"kind": "cell", **cell})
            if cells:
                tables.append({
                    "sheet": sname, "locator": f"xlsx:sheet={sname}",
                    "rows": max_r, "cols": max_c, "cells": cells,
                })
    return {
        "parse_status": "COMPLETE",
        "parser": {"name": "ckrs_ooxml_stdlib", "version": "1"},
        "locator_schema": "xlsx:sheet=NAME!A1",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
    }


def _pptx_parse(data: bytes) -> dict:
    blocks, tables = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        _validate_zip(zf)
        slides = []
        for name in zf.namelist():
            m = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", name)
            if m:
                slides.append((int(m.group(1)), name))
        slides.sort()
        for slide_no, name in slides:
            root = _safe_xml(_zip_read(zf, name))
            shapes = root.findall(".//" + P_NS + "sp")
            shape_no = 0
            for shape in shapes:
                shape_no += 1
                texts = [t.text or "" for t in shape.iter(A_NS + "t")]
                text = " ".join(x for x in texts if x).strip()
                if text:
                    loc = f"pptx:slide={slide_no}:shape={shape_no}:paragraph=1"
                    block = {"kind": "shape_text", "slide": slide_no,
                             "shape": shape_no, "text": text, "locator": loc}
                    blocks.append(block)
                if shape.findall(".//" + A_NS + "tbl"):
                    tables.append({
                        "slide": slide_no, "shape": shape_no,
                        "locator": f"pptx:slide={slide_no}:shape={shape_no}:table=1",
                        "cells": [{"text": t.text or ""} for t in shape.iter(A_NS + "t")],
                    })
    if not blocks:
        raise ParseReject("PPTX_STRUCTURE", "no textual shapes found")
    return {
        "parse_status": "COMPLETE",
        "parser": {"name": "ckrs_ooxml_stdlib", "version": "1"},
        "locator_schema": "pptx:slide=S:shape=H:paragraph=P",
        "pages": [], "tables": tables, "blocks": blocks, "warnings": [],
    }


def _text_parse(data: bytes, ext: str) -> dict:
    text = data.decode("utf-8-sig", errors="replace")
    blocks = []
    for i, line in enumerate(text.splitlines(), start=1):
        if line.strip():
            blocks.append({"kind": "line", "line": i, "text": line.strip(),
                           "locator": f"text:line={i}"})
    return {
        "parse_status": "COMPLETE",
        "parser": {"name": f"ckrs_{ext.lstrip('.')}_text", "version": "1"},
        "locator_schema": "text:line=N",
        "pages": [], "tables": [], "blocks": blocks, "warnings": [],
    }


def _parse_xml_file(data: bytes) -> dict:
    root = _safe_xml(data)
    text = " ".join(t.strip() for t in root.itertext() if t.strip())
    return {
        "parse_status": "COMPLETE",
        "parser": {"name": "ckrs_xml_safe", "version": "1"},
        "locator_schema": "xml:root/text",
        "pages": [], "tables": [],
        "blocks": [{"kind": "xml_text", "text": text, "locator": "xml:root/text"}],
        "warnings": [],
    }


def parse_document(path: Path) -> dict:
    data, resolved, truncated = read_file_checked(path, max_bytes=16 * 1024 * 1024)
    ext = resolved.suffix.lower()
    media = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".xml": "application/xml",
        ".md": "text/markdown", ".markdown": "text/markdown",
        ".txt": "text/plain", ".html": "text/html", ".htm": "text/html",
    }.get(ext, "application/octet-stream")
    if ext == ".pdf":
        result = _parse_pdf(data, truncated)
    elif ext == ".docx":
        result = _docx_parse(data)
    elif ext == ".xlsx":
        result = _xlsx_parse(data)
    elif ext == ".pptx":
        result = _pptx_parse(data)
    elif ext == ".xml":
        result = _parse_xml_file(data)
    else:
        result = _text_parse(data, ext or ".txt")
    if truncated and result["parse_status"] == "COMPLETE":
        result["parse_status"] = "PARTIAL"
        result["warnings"] = sorted(set(result["warnings"] + ["SOURCE_TRUNCATED"]))
    sha = sha256_bytes(data)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "ParsedDocument",
        "doc_id": f"doc-{sha[:16]}",
        "path": Path(path).name,
        "source_sha256": sha,
        "bytes": len(data),
        "media_type": media,
        "derived_only": True,
        **result,
    }


def cmd_parse(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs parse", add_help=False)
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    ns = parser.parse_args(args)
    try:
        doc = parse_document(ns.path)
    except ParseReject as exc:
        raise CliError(exc.code, exc.message, 3) from exc
    except CliError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CliError("PARSE_ERROR", f"{type(exc).__name__}: {exc}", 3) from exc
    artifacts = []
    if ns.out:
        if ns.out.exists() and ns.out.is_symlink():
            raise CliError("OUTPUT_UNSAFE", "拒絕 symlink 輸出", 3)
        out = ns.out / "document.json" if ns.out.suffix.lower() != ".json" else ns.out
        write_json_atomic(out, doc)
        artifacts.append(str(out))
    return {"ok": True, "document": doc, "artifacts": artifacts}


def _find_mature_python() -> str | None:
    explicit = os.environ.get("CKRS_MATURE_PYTHON")
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    home = Path(os.environ.get("USERPROFILE") or str(Path.home()))
    candidates.append(home / ".cache/codex-runtimes/codex-primary-runtime/"
                      "dependencies/python/python.exe")
    for c in candidates:
        if c.is_file():
            return str(c)
    try:
        import importlib.util
        if importlib.util.find_spec("pdfplumber") and importlib.util.find_spec("docx"):
            return sys.executable
    except Exception:  # noqa: BLE001
        pass
    return None


def cmd_parse_mature(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs parse-mature", add_help=False)
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    ns = parser.parse_args(args)
    data, resolved, truncated = read_file_checked(ns.path, max_bytes=16 * 1024 * 1024)
    ext = resolved.suffix.lower()
    if ext not in (".pdf", ".docx", ".xlsx", ".pptx"):
        raise CliError("MATURE_FORMAT_UNSUPPORTED",
                       f"mature parser 只處理 PDF/DOCX/XLSX/PPTX：{ext}", 3)
    py = _find_mature_python()
    if not py:
        raise CliError("MATURE_RUNTIME_UNAVAILABLE",
                       "找不到已配置的成熟解析 runtime（CKRS_MATURE_PYTHON）", 3)
    adapter = OCR_SCRIPT.parent / "mature_adapter.py"
    ocr_script = OCR_SCRIPT
    if not adapter.is_file() or not ocr_script.is_file():
        raise CliError("MATURE_ADAPTER_MISSING", "adapter/OCR script missing", 3)
    tmp_dir = ns.out if ns.out else Path(tempfile.gettempdir()) / "ckrs-mature-parse"
    if tmp_dir.exists() and tmp_dir.is_symlink():
        raise CliError("OUTPUT_UNSAFE", "拒絕 symlink 輸出", 3)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    raw_out = tmp_dir / f".mature-{os.getpid()}.json"
    env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "USERPROFILE": os.environ.get("USERPROFILE", ""),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    try:
        proc = subprocess.run(
            [py, "-B", str(adapter), "--path", str(resolved),
             "--out", str(raw_out), "--ocr-script", str(ocr_script)],
            env=env, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=90, check=False)
        if proc.returncode != 0 or not raw_out.is_file():
            msg = (proc.stderr or proc.stdout or "").strip()[-800:]
            code = "ZIP_TRAVERSAL" if "ZIP_TRAVERSAL" in msg else "MATURE_PARSE_FAILED"
            raise CliError(code, msg or "mature adapter failed", 3)
        adapt = json.loads(raw_out.read_text(encoding="utf-8"))
    finally:
        try:
            raw_out.unlink()
        except OSError:
            pass
    if truncated and adapt.get("parse_status") == "COMPLETE":
        adapt["parse_status"] = "PARTIAL"
        adapt.setdefault("warnings", []).append("SOURCE_TRUNCATED")
    sha = sha256_bytes(data)
    media = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }[ext]
    doc = {
        "schema_version": SCHEMA_VERSION,
        "kind": "ParsedDocument",
        "doc_id": f"doc-{sha[:16]}",
        "path": Path(ns.path).name,
        "source_sha256": sha,
        "bytes": len(data),
        "media_type": media,
        "derived_only": True,
        **adapt,
        "mature_runtime": {
            "python": py,
            "stdout_sha256": sha256_bytes((proc.stdout or "").encode()),
            "stderr_sha256": sha256_bytes((proc.stderr or "").encode()),
            "source_truncated": truncated,
        },
    }
    artifacts = []
    if ns.out:
        out = ns.out / "document.json" if ns.out.suffix.lower() != ".json" else ns.out
        write_json_atomic(out, doc)
        artifacts.append(str(out))
    return {"ok": True, "document": doc, "artifacts": artifacts}


QMD_EXPECTED_VERSION = "2.9.0"
QMD_EXPECTED_COMMIT = "aa247d0ee2e5dc3b83e1270714c0f06ca94e2514"
QMD_MODEL_FILENAMES = (
    "embeddinggemma-300M-Q8_0.gguf",
    "qmd-query-expansion-1.7B-q4_k_m.gguf",
    "qwen3-reranker-0.6b-q8_0.gguf",
)
QMD_MODEL_CACHE_ALIASES = {
    "embeddinggemma-300M-Q8_0.gguf": (
        "embeddinggemma-300M-Q8_0.gguf",
        "hf_ggml-org_embeddinggemma-300M-Q8_0.gguf",
    ),
    "qmd-query-expansion-1.7B-q4_k_m.gguf": (
        "qmd-query-expansion-1.7B-q4_k_m.gguf",
        "hf_tobil_qmd-query-expansion-1.7B-q4_k_m.gguf",
    ),
    "qwen3-reranker-0.6b-q8_0.gguf": (
        "qwen3-reranker-0.6b-q8_0.gguf",
        "hf_ggml-org_qwen3-reranker-0.6b-q8_0.gguf",
    ),
}
QMD_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
QMD_FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")


def _qmd_package_info(qp: Path) -> tuple[Path, str | None]:
    pkg = qp.resolve().parent.parent / "package.json"
    version = None
    if pkg.is_file():
        try:
            version = json.loads(pkg.read_text(encoding="utf-8")).get("version")
        except Exception:  # noqa: BLE001
            version = None
    return pkg, version


def _qmd_runtime():
    qmd = os.environ.get("CKRS_QMD_BIN")
    if not qmd:
        raise CliError("QMD_NOT_INSTALLED",
                       "未配置 CKRS_QMD_BIN；不得以本地 fallback 冒稱 QMD", 3)
    qp = Path(qmd)
    if not qp.is_file():
        raise CliError("QMD_BINARY_MISSING", f"找不到 QMD：{qp}", 3)
    node = os.environ.get("CKRS_QMD_NODE")
    if qp.suffix.lower() in (".cmd", ".bat"):
        cmd_prefix = [os.environ.get("COMSPEC", "cmd.exe"), "/c", str(qp)]
    elif node:
        cmd_prefix = [node, str(qp)]
    else:
        cmd_prefix = [str(qp)]
    _pkg, version = _qmd_package_info(qp)
    return cmd_prefix, qp.resolve(), version


def _qmd_workdir(ns) -> Path:
    raw = Path(ns.work_dir)
    if has_reparse_in_existing_path(raw) or is_reparse_point(raw):
        raise CliError("QMD_WORKDIR_INVALID",
                       f"拒絕 symlink/reparse work-dir：{raw}", 2)
    wd = raw.resolve()
    if not wd.is_dir():
        raise CliError("QMD_WORKDIR_INVALID", f"work-dir 不合法：{wd}", 2)
    return wd


def _qmd_safe_child(work_dir: Path, raw_path: str | Path) -> Path:
    supplied = Path(raw_path)
    candidate = supplied if supplied.is_absolute() else (work_dir / supplied)
    if (has_reparse_in_existing_path(candidate)
            or is_reparse_point(candidate)):
        raise CliError("QMD_REPARSE_PATH_REJECTED",
                       f"拒絕 symlink/reparse 路徑：{candidate}", 3)
    try:
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(work_dir)
    except (OSError, ValueError) as exc:
        raise CliError("QMD_PATH_OUTSIDE_WORKDIR",
                       f"路徑必須在 work-dir 內：{raw_path}", 3) from exc
    return candidate


def _qmd_collection_name(name: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name))


def _qmd_manifest_path(work_dir: Path, collection: str) -> Path:
    return work_dir / ".ckrs" / "qmd-sections" / f"{collection}.manifest.json"


def _qmd_parse_sections(text: str) -> list[dict]:
    lines = text.splitlines()
    if not lines:
        return []
    events: list[tuple[int, int, str]] = []
    fence: str | None = None
    for idx, line in enumerate(lines, start=1):
        fm = QMD_FENCE_RE.match(line)
        if fm:
            token = fm.group(1)[0]
            if fence is None:
                fence = token
            elif fence == token:
                fence = None
            continue
        if fence is not None:
            continue
        hm = QMD_HEADING_RE.match(line)
        if hm:
            events.append((idx, len(hm.group(1)), hm.group(2).strip()))
    sections: list[dict] = []
    if not events:
        return [{
            "heading": None,
            "heading_path": [],
            "source_line_start": 1,
            "source_line_end": len(lines),
            "content": "\n".join(lines) + "\n",
        }]
    if events[0][0] > 1:
        sections.append({
            "heading": None,
            "heading_path": [],
            "source_line_start": 1,
            "source_line_end": events[0][0] - 1,
            "content": "\n".join(lines[:events[0][0] - 1]) + "\n",
        })
    stack: list[tuple[int, str]] = []
    for pos, (line_no, level, title) in enumerate(events):
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, title))
        next_line = (events[pos + 1][0]
                     if pos + 1 < len(events) else len(lines) + 1)
        end_line = next_line - 1
        content = "\n".join(lines[line_no - 1:end_line]) + "\n"
        sections.append({
            "heading": title,
            "heading_path": [item[1] for item in stack],
            "source_line_start": line_no,
            "source_line_end": end_line,
            "content": content,
        })
    return sections


def _qmd_load_section_manifest(work_dir: Path,
                               collection: str) -> dict | None:
    if not _qmd_collection_name(collection):
        return None
    path = _qmd_manifest_path(work_dir, collection)
    if (not path.is_file() or is_reparse_point(path)
            or has_reparse_in_existing_path(path)):
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    if (not isinstance(data, dict)
            or data.get("kind") != "QMDSectionManifest"
            or data.get("collection") != collection
            or not isinstance(data.get("source"), dict)
            or not isinstance(data.get("sections"), list)):
        return None
    derived_raw = data.get("derived_path")
    source_path = data["source"].get("path")
    if not isinstance(derived_raw, str) or Path(derived_raw).is_absolute():
        return None
    if not isinstance(source_path, str) or Path(source_path).is_absolute():
        return None
    try:
        (work_dir / derived_raw).resolve().relative_to(work_dir)
        (work_dir / source_path).resolve().relative_to(work_dir)
    except (OSError, ValueError):
        return None
    by_file: dict[str, dict] = {}
    for item in data["sections"]:
        if (not isinstance(item, dict) or not isinstance(item.get("file"), str)
                or not isinstance(item.get("source_line_start"), int)
                or not isinstance(item.get("source_line_end"), int)):
            return None
        by_file[Path(item["file"]).name] = item
    data["by_file"] = by_file
    return data


def _hidden_popen_kwargs() -> dict:
    """Keep every QMD helper process windowless on Windows."""
    if os.name != "nt":
        return {}
    flags = int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
    si = subprocess.STARTUPINFO()
    si.dwFlags |= int(getattr(subprocess, "STARTF_USESHOWWINDOW", 1))
    si.wShowWindow = 0
    return {"creationflags": flags, "startupinfo": si}


def _terminate_tree_async(pid: int, child) -> None:
    """Request process-tree termination without waiting on inherited handles."""
    if os.name == "nt":
        try:
            subprocess.Popen(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, close_fds=True,
                **_hidden_popen_kwargs())
            return
        except OSError:
            pass
    try:
        child.kill()
    except OSError:
        pass


def _run_qmd(ns, subargs: list[str], timeout: float = 180.0):
    cmd_prefix, qp, version = _qmd_runtime()
    wd = _qmd_workdir(ns)
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
    }
    if getattr(ns, "config_dir", None):
        cd = Path(ns.config_dir).resolve()
        cd.mkdir(parents=True, exist_ok=True)
        env["QMD_CONFIG_DIR"] = str(cd)
        env["XDG_CONFIG_HOME"] = str(cd)
    if getattr(ns, "cache_dir", None):
        ca = Path(ns.cache_dir).resolve()
        ca.mkdir(parents=True, exist_ok=True)
        env["XDG_CACHE_HOME"] = str(ca)
    argv = [*cmd_prefix, *subargs]
    # Redirect stdout/stderr to temporary files instead of pipes.  On timeout
    # a .cmd wrapper or grandchild can inherit pipe handles indefinitely; file
    # handles cannot block wait() and do not require communicate() on cleanup.
    with tempfile.TemporaryFile(mode="w+b") as out_f, \
            tempfile.TemporaryFile(mode="w+b") as err_f:
        child = subprocess.Popen(
            argv, cwd=str(wd), env=env, stdin=subprocess.DEVNULL,
            stdout=out_f, stderr=err_f, close_fds=True,
            **_hidden_popen_kwargs())
        timed_out = False
        try:
            returncode = child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            returncode = 124
            _terminate_tree_async(child.pid, child)
        if timed_out:
            out, err = "", ""
        else:
            out_f.seek(0)
            err_f.seek(0)
            out = out_f.read().decode("utf-8", errors="replace")
            err = err_f.read().decode("utf-8", errors="replace")
        proc = subprocess.CompletedProcess(argv, returncode, out, err)
    if getattr(ns, "out", None):
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "qmd-raw.json", {
            "argv": [*cmd_prefix, *subargs], "cwd": str(wd),
            "exit": proc.returncode, "stdout": proc.stdout,
            "stderr": proc.stderr,
        })
    if timed_out:
        raise subprocess.TimeoutExpired(argv, timeout, output=proc.stdout,
                                        stderr=proc.stderr)
    return proc, qp, version


def _qmd_parser(prog: str):
    p = JsonParser(prog=prog, add_help=False)
    p.add_argument("--work-dir", type=Path, required=True)
    p.add_argument("--config-dir", type=Path)
    p.add_argument("--cache-dir", type=Path)
    p.add_argument("--out", type=Path)
    return p


def cmd_qmd_init(args: list[str], ctx: dict) -> dict:
    del ctx
    ns = _qmd_parser("ckrs qmd-init").parse_args(args)
    proc, qp, version = _run_qmd(ns, ["init"])
    if proc.returncode != 0:
        raise CliError("QMD_INIT_FAILED",
                       (proc.stderr or proc.stdout or "")[-500:], 3)
    return {"schema_version": SCHEMA_VERSION, "kind": "QMDInitResult",
            "ok": True, "engine": "qmd", "qmd_version": version,
            "work_dir": str(ns.work_dir.resolve()), "exit": proc.returncode,
            "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip(),
            "stdout_sha256": sha256_bytes(proc.stdout.encode()),
            "stderr_sha256": sha256_bytes(proc.stderr.encode())}


def cmd_qmd_index(args: list[str], ctx: dict) -> dict:
    del ctx
    p = _qmd_parser("ckrs qmd-index")
    p.add_argument("--collection", required=True)
    p.add_argument("--path", type=Path, required=True)
    p.add_argument("--embed", action="store_true")
    p.add_argument("--update", action="store_true")
    ns = p.parse_args(args)
    wd = _qmd_workdir(ns)
    target = _qmd_safe_child(wd, ns.path).resolve()
    try:
        rel = target.relative_to(wd)
    except ValueError as exc:
        raise CliError("QMD_PATH_OUTSIDE_WORKDIR",
                       "QMD collection 路徑必須在隔離 work-dir 內", 3) from exc
    if not target.is_dir() or is_reparse_point(target):
        raise CliError("QMD_PATH_INVALID", str(target), 2)
    steps = []
    proc, _qp, version = _run_qmd(
        ns, ["collection", "add", str(target), "--name", ns.collection])
    steps.append({"step": "collection-add", "exit": proc.returncode,
                  "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()})
    if proc.returncode != 0:
        raise CliError("QMD_COLLECTION_ADD_FAILED",
                       (proc.stderr or proc.stdout or "")[-500:], 3)
    if ns.update or ns.embed:
        proc_u, _, _ = _run_qmd(ns, ["update"])
        steps.append({"step": "update", "exit": proc_u.returncode,
                      "stdout": proc_u.stdout.strip(), "stderr": proc_u.stderr.strip()})
        if proc_u.returncode != 0:
            raise CliError("QMD_UPDATE_FAILED",
                           (proc_u.stderr or proc_u.stdout or "")[-500:], 3)
    if ns.embed:
        proc_e, _, _ = _run_qmd(ns, ["embed"], timeout=300)
        steps.append({"step": "embed", "exit": proc_e.returncode,
                      "stdout": proc_e.stdout.strip(), "stderr": proc_e.stderr.strip()})
        if proc_e.returncode != 0:
            raise CliError("QMD_EMBED_FAILED",
                           (proc_e.stderr or proc_e.stdout or "")[-500:], 3)
    idx = wd / ".qmd" / "index.sqlite"
    if not idx.is_file():
        raise CliError("QMD_INDEX_MISSING", "QMD 未建立 .qmd/index.sqlite", 3)
    return {"schema_version": SCHEMA_VERSION, "kind": "QMDIndexResult",
            "ok": True, "engine": "qmd", "qmd_version": version,
            "collection": ns.collection, "path": rel.as_posix(),
            "index_sqlite_sha256": sha256_file(idx), "steps": steps,
            "semantic_model_used": bool(ns.embed)}


def cmd_qmd_search(args: list[str], ctx: dict) -> dict:
    del ctx
    p = _qmd_parser("ckrs qmd-search")
    p.add_argument("--query", required=True)
    p.add_argument("--collection", required=True)
    p.add_argument("--mode", choices=["query", "search", "vsearch"],
                   default="query")
    p.add_argument("--rerank", action="store_true",
                   help="opt in to QMD LLM reranking (still bounded by 15s deadline)")
    p.add_argument("--limit", type=int, default=5)
    ns = p.parse_args(args)
    try:
        deadline = float(os.environ.get(
            "CKRS_QMD_QUERY_DEADLINE_SECONDS", "15.0") or "15.0")
    except (TypeError, ValueError):
        deadline = 15.0
    if deadline != deadline or deadline in (float("inf"), float("-inf")):
        deadline = 15.0
    deadline = min(15.0, deadline)
    if deadline <= 0:
        deadline = 15.0
    started = time.monotonic()
    # Reserve a small bounded slice of the 15s query deadline for the lexical
    # fallback so a QMD timeout can still return honest degraded results.
    fallback_reserve = min(1.0, max(0.01, deadline * 0.2))
    qmd_timeout = min(deadline, max(0.01, deadline - fallback_reserve))
    use_rerank = bool(ns.mode == "query" and ns.rerank)
    subargs = [
        ns.mode, ns.query, "-c", ns.collection, "--json",
        "-n", str(max(1, min(ns.limit, 20))),
    ]
    # QMD 2.9.0 query defaults to an LLM expansion/rerank pass that regularly
    # exceeds the CKRS query deadline on CPU-only hosts. The default path uses
    # QMD hybrid retrieval (BM25 + vector RRF) without LLM reranking so it can
    # complete inside the <=15s deadline. Callers may opt in to the reranker
    # explicitly with --rerank; the same hard deadline and explicit fallback
    # remain in force.
    if ns.mode == "query" and not use_rerank:
        subargs.append("--no-rerank")
    try:
        proc, _qp, version = _run_qmd(
            ns, subargs,
            timeout=qmd_timeout)
    except subprocess.TimeoutExpired:
        return _qmd_lexical_fallback(ns, deadline, started, None)
    if proc.returncode != 0:
        raise CliError("QMD_SEARCH_FAILED",
                       (proc.stderr or proc.stdout or "")[-800:], 3)
    try:
        raw_results = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        raise CliError("QMD_OUTPUT_INVALID", f"QMD JSON 無效：{exc}", 3) from exc
    if not isinstance(raw_results, list):
        raw_results = []
    scoped, leaked = [], []
    prefix = f"qmd://{ns.collection}/"
    wd = _qmd_workdir(ns)
    manifest = _qmd_load_section_manifest(wd, ns.collection)
    for r in raw_results:
        if not isinstance(r, dict):
            continue
        f = str(r.get("file") or "")
        if not f.startswith(prefix):
            leaked.append(f)
            continue
        raw_line = r.get("line")
        line = raw_line if isinstance(raw_line, int) and raw_line >= 1 else None
        item = {
            "docid": r.get("docid"), "score": r.get("score"),
            "file": f, "line": line, "title": r.get("title"),
            "snippet": r.get("snippet"),
            "locator": f"{f}#L{line}" if line is not None else f,
            "source_locator": None,
            "locator_resolved": False,
            "exact_line_resolved": False,
            "source": None,
        }
        if manifest:
            rel_file = f[len(prefix):]
            sec = manifest["by_file"].get(Path(rel_file).name)
            if sec is not None:
                start = int(sec["source_line_start"])
                end = int(sec["source_line_end"])
                source_path = manifest["source"]["path"]
                original_line = start + line - 1 if line is not None else None
                exact = (original_line is not None
                         and start <= original_line <= end)
                if exact:
                    source_locator = f"{source_path}#L{original_line}"
                else:
                    source_locator = f"{source_path}#L{start}-L{end}"
                item["source_locator"] = source_locator
                item["locator_resolved"] = True
                item["exact_line_resolved"] = exact
                item["source"] = {
                    "path": source_path,
                    "sha256": manifest["source"].get("sha256"),
                    "bytes": manifest["source"].get("bytes"),
                    "collection": ns.collection,
                    "section_id": sec.get("id"),
                    "heading": sec.get("heading"),
                    "heading_path": sec.get("heading_path", []),
                    "line_start": start,
                    "line_end": end,
                    "line": original_line if exact else None,
                }
        scoped.append(item)
    if leaked:
        raise CliError("QMD_ACL_SCOPE_LEAK",
                       f"QMD 回傳非授權 collection：{leaked[:3]}", 3)
    elapsed = round(time.monotonic() - started, 4)
    return {
        "schema_version": SCHEMA_VERSION, "kind": "QMDHybridSearchResult",
        "ok": True, "engine": "qmd", "qmd_version": version,
        "mode": ns.mode, "collection": ns.collection, "query": ns.query,
        "status": "HIT" if scoped else "NO_MATCH",
        "acl_scope_filter_verified": True,
        "collection_scope_filter_verified": True,
        "authorization_basis": (
            "caller-requested collection prefix scope only; not a server ACL"
        ),
        "retrieval_mode": (
            "query_rrf_no_rerank"
            if ns.mode == "query" and not use_rerank
            else ns.mode
        ),
        "hybrid_retrieval": ns.mode == "query",
        "hybrid_reranked": use_rerank,
        "rerank_requested": use_rerank,
        "rerank_mode": (
            "llm" if use_rerank
            else ("rrf_only" if ns.mode == "query" else "not_applicable")
        ),
        "results": scoped,
        "stderr_diagnostics": proc.stderr.strip()[-1200:],
        "stdout_sha256": sha256_bytes(proc.stdout.encode()),
        "stderr_sha256": sha256_bytes(proc.stderr.encode()),
        "deadline_seconds": deadline,
        "query_elapsed_seconds": elapsed,
        "within_deadline": elapsed <= deadline,
    }


def _qmd_lexical_fallback(ns, deadline: float, started: float, version) -> dict:
    """Bounded lexical fallback when QMD exceeds the 15s query deadline."""
    wd = _qmd_workdir(ns)
    wd_resolved = wd.resolve()
    fallback_deadline = started + deadline
    timed_out_scan = False
    manifest = _qmd_load_section_manifest(wd, ns.collection)
    terms = [t.lower() for t in re.split(r"\s+", ns.query.strip()) if t]
    candidates: list[Path] = []
    section_root = wd / ".ckrs" / "qmd-sections" / ns.collection
    if section_root.is_dir():
        if (not is_reparse_point(section_root)
                and not has_reparse_in_existing_path(section_root)):
            for dirpath, dirnames, filenames in os.walk(
                    section_root, topdown=True, followlinks=False):
                if time.monotonic() > fallback_deadline:
                    timed_out_scan = True
                    break
                kept_dirs = []
                for d in dirnames:
                    dp = Path(dirpath) / d
                    if (not is_reparse_point(dp)
                            and not has_reparse_in_existing_path(dp)):
                        kept_dirs.append(d)
                dirnames[:] = sorted(kept_dirs)
                for name in sorted(filenames):
                    if time.monotonic() > fallback_deadline:
                        timed_out_scan = True
                        break
                    p = Path(dirpath) / name
                    try:
                        if not p.is_file():
                            continue
                        if (is_reparse_point(p)
                                or has_reparse_in_existing_path(p)):
                            continue
                        rp = p.resolve(strict=True)
                        rp.relative_to(wd_resolved)
                    except (OSError, ValueError):
                        continue
                    candidates.append(p)
                if timed_out_scan:
                    break
    elif manifest is not None:
        rel = manifest.get("source", {}).get("path")
        if rel:
            candidate = wd / rel
            try:
                if (candidate.is_file() and not is_reparse_point(candidate)
                        and not has_reparse_in_existing_path(candidate)):
                    candidate.resolve(strict=True).relative_to(wd_resolved)
                    candidates = [candidate]
            except (OSError, ValueError):
                candidates = []
    results = []
    for path in candidates:
        if time.monotonic() > fallback_deadline:
            timed_out_scan = True
            break
        try:
            lines = path.read_text(encoding="utf-8-sig",
                                   errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, start=1):
            if time.monotonic() > fallback_deadline:
                timed_out_scan = True
                break
            low = line.lower()
            hits = [t for t in terms if t in low]
            if not hits:
                continue
            sec = None
            if manifest is not None:
                sec = manifest["by_file"].get(path.name)
            locator = f"{path.relative_to(wd).as_posix()}#L{idx}"
            item = {
                "docid": None, "score": len(hits), "file":
                f"qmd://{ns.collection}/{path.relative_to(section_root).as_posix()}" if section_root.is_dir() else path.name,
                "line": idx, "title": None, "snippet": line[:240],
                "locator": locator, "source_locator": None,
                "locator_resolved": False, "exact_line_resolved": False,
                "source": None,
            }
            if sec is not None:
                start = int(sec["source_line_start"])
                end = int(sec["source_line_end"])
                source_line = start + idx - 1
                exact = start <= source_line <= end
                item["source_locator"] = (
                    f"{manifest['source']['path']}#L{source_line}" if exact
                    else f"{manifest['source']['path']}#L{start}-L{end}")
                item["locator_resolved"] = True
                item["exact_line_resolved"] = exact
                item["source"] = {
                    "path": manifest["source"]["path"],
                    "sha256": manifest["source"].get("sha256"),
                    "bytes": manifest["source"].get("bytes"),
                    "collection": ns.collection, "section_id": sec.get("id"),
                    "heading": sec.get("heading"),
                    "heading_path": sec.get("heading_path", []),
                    "line_start": start, "line_end": end,
                    "line": source_line if exact else None,
                }
            results.append(item)
            if len(results) >= max(1, min(ns.limit, 20)):
                break
        if len(results) >= max(1, min(ns.limit, 20)):
            break
    elapsed = round(time.monotonic() - started, 4)
    status = "FALLBACK" if results else "FALLBACK_NO_MATCH"
    if timed_out_scan:
        status = "PARTIAL_FALLBACK"
    return {
        "schema_version": SCHEMA_VERSION, "kind": "QMDHybridSearchResult",
        "ok": True, "engine": "ckrs_lexical_fallback",
        "qmd_version": version, "mode": ns.mode,
        "collection": ns.collection, "query": ns.query,
        "status": status,
        "fallback": True, "fallback_reason": "QMD_QUERY_DEADLINE_EXCEEDED",
        "fallback_scan_timed_out": timed_out_scan,
        "fallback_reparse_filtered": True,
        "retrieval_mode": "lexical_fallback", "hybrid_reranked": False,
        "not_hybrid_pass": True, "deadline_seconds": deadline,
        "query_elapsed_seconds": elapsed,
        "within_deadline": elapsed <= deadline,
        "acl_scope_filter_verified": True,
        "authorization_basis": "bounded lexical fallback within authorized work-dir collection only",
        "results": results,
        "stderr_diagnostics": "QMD_QUERY_DEADLINE_EXCEEDED",
        "stdout_sha256": None, "stderr_sha256": None,
    }


def cmd_qmd_update(args: list[str], ctx: dict) -> dict:
    del ctx
    p = _qmd_parser("ckrs qmd-update")
    p.add_argument("--embed", action="store_true")
    ns = p.parse_args(args)
    proc, _qp, version = _run_qmd(ns, ["update"])
    if proc.returncode != 0:
        raise CliError("QMD_UPDATE_FAILED",
                       (proc.stderr or proc.stdout or "")[-500:], 3)
    steps = [{"step": "update", "exit": proc.returncode,
              "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}]
    if ns.embed:
        proc_e, _, _ = _run_qmd(ns, ["embed"], timeout=300)
        steps.append({"step": "embed", "exit": proc_e.returncode,
                      "stdout": proc_e.stdout.strip(), "stderr": proc_e.stderr.strip()})
        if proc_e.returncode != 0:
            raise CliError("QMD_EMBED_FAILED",
                           (proc_e.stderr or proc_e.stdout or "")[-500:], 3)
    idx = ns.work_dir.resolve() / ".qmd" / "index.sqlite"
    return {"schema_version": SCHEMA_VERSION, "kind": "QMDUpdateResult",
            "ok": True, "engine": "qmd", "qmd_version": version,
            "steps": steps, "index_sqlite_sha256": sha256_file(idx) if idx.is_file() else None}


def cmd_qmd_sectionize(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs qmd-sectionize")
    p.add_argument("--work-dir", type=Path, required=True)
    p.add_argument("--collection", required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    wd = _qmd_workdir(ns)
    if not _qmd_collection_name(ns.collection):
        raise CliError("QMD_COLLECTION_INVALID",
                       "collection 僅接受 1-64 字元 [A-Za-z0-9._-]", 2)
    source = _qmd_safe_child(wd, ns.source)
    data, resolved, truncated = read_file_checked(
        source, max_bytes=16 * 1024 * 1024)
    if truncated:
        raise CliError("QMD_SOURCE_TOO_LARGE",
                       "來源超過 16 MiB 上限，拒絕產生衍生索引投影", 3)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CliError("QMD_SOURCE_ENCODING_INVALID",
                       f"Markdown 來源必須為 UTF-8：{exc}", 2) from exc
    sections = _qmd_parse_sections(text)
    if not sections:
        raise CliError("QMD_SOURCE_EMPTY",
                       "空白來源不建立 QMD section 投影", 2)
    base = wd / ".ckrs" / "qmd-sections"
    if has_reparse_in_existing_path(base):
        raise CliError("QMD_REPARSE_PATH_REJECTED",
                       f"拒絕 reparse sections 目錄：{base}", 3)
    base.mkdir(parents=True, exist_ok=True)
    derived = base / ns.collection
    if derived.exists() and (not derived.is_dir() or is_reparse_point(derived)):
        raise CliError("QMD_SECTION_OUTPUT_INVALID",
                       f"section 輸出不是安全目錄：{derived}", 3)
    derived.mkdir(parents=True, exist_ok=True)
    for child in derived.iterdir():
        if child.name.startswith("sec-") and child.suffix.lower() == ".md":
            if (child.is_symlink() or is_reparse_point(child)
                    or not child.is_file()):
                raise CliError("QMD_REPARSE_PATH_REJECTED",
                               f"拒絕不安全衍生檔：{child}", 3)
            child.unlink()
    manifest_sections = []
    for idx, section in enumerate(sections, start=1):
        sid = f"sec-{idx:04d}"
        filename = f"{sid}.md"
        payload = section["content"].encode("utf-8")
        atomic_write_bytes(derived / filename, payload)
        manifest_sections.append({
            "id": sid,
            "file": filename,
            "heading": section["heading"],
            "heading_path": section["heading_path"],
            "source_line_start": section["source_line_start"],
            "source_line_end": section["source_line_end"],
            "chars": len(section["content"]),
            "sha256": sha256_bytes(payload),
        })
    source_rel = resolved.relative_to(wd).as_posix()
    derived_rel = derived.resolve().relative_to(wd).as_posix()
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "kind": "QMDSectionManifest",
        "collection": ns.collection,
        "source": {
            "path": source_rel,
            "sha256": sha256_bytes(data),
            "bytes": len(data),
            "line_count": len(text.splitlines()),
        },
        "derived_path": derived_rel,
        "section_count": len(manifest_sections),
        "sections": manifest_sections,
    }
    manifest_path = _qmd_manifest_path(wd, ns.collection)
    write_json_atomic(manifest_path, manifest)
    result = {
        "schema_version": SCHEMA_VERSION,
        "kind": "QMDSectionizeResult",
        "ok": True,
        "collection": ns.collection,
        "source": manifest["source"],
        "derived_path": derived_rel,
        "manifest_path": manifest_path.resolve().relative_to(wd).as_posix(),
        "manifest_sha256": sha256_file(manifest_path),
        "section_count": len(manifest_sections),
    }
    if ns.out:
        write_json_atomic(ns.out / "qmd-sectionize.json", result)
    return result


def _qmd_models_dir(cache_dir: Path | None) -> Path:
    if cache_dir is not None:
        base = Path(cache_dir).resolve()
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME")
                    or (Path.home() / ".cache")).resolve()
    return base / "qmd" / "models"


def cmd_qmd_doctor(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs qmd-doctor")
    p.add_argument("--cache-dir", type=Path)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    qmd_raw = os.environ.get("CKRS_QMD_BIN")
    node_raw = os.environ.get("CKRS_QMD_NODE")
    models_dir = _qmd_models_dir(ns.cache_dir)
    present = [
        name for name in QMD_MODEL_FILENAMES
        if any((models_dir / alias).is_file()
               for alias in QMD_MODEL_CACHE_ALIASES[name])
    ]
    missing = [name for name in QMD_MODEL_FILENAMES if name not in present]
    models = {
        "cache_dir": str(models_dir),
        "required": list(QMD_MODEL_FILENAMES),
        "present": present,
        "missing": missing,
        "ready": not missing,
        "check": "filename_presence_only",
    }
    qmd_info = {
        "env_bin_present": bool(qmd_raw),
        "env_node_present": bool(node_raw),
        "bin": None,
        "node": node_raw,
        "requires_node": False,
        "node_present": False,
        "version": None,
        "version_matches_pin": False,
    }
    probe = {
        "attempted": False, "exit": None, "stdout": None, "stderr": None,
        "version_observed": None, "ok": False,
    }
    result = {
        "schema_version": SCHEMA_VERSION,
        "kind": "QMDDoctorResult",
        "ok": True,
        "ready": False,
        "status": "QMD_BIN_MISSING",
        "expected": {
            "version": QMD_EXPECTED_VERSION,
            "commit": QMD_EXPECTED_COMMIT,
            "models": list(QMD_MODEL_FILENAMES),
        },
        "qmd": qmd_info,
        "probe": probe,
        "models": models,
        "limitations": [
            "no network access and no model downloads",
            "model check verifies expected filenames only, not model digests",
            "probe executes only the configured QMD binary with --version",
        ],
    }

    def finish(status: str) -> dict:
        result["status"] = status
        result["ready"] = status == "READY"
        if ns.out:
            write_json_atomic(ns.out / "qmd-doctor.json", result)
        return result

    if not qmd_raw:
        return finish("QMD_BIN_MISSING")
    qp = Path(qmd_raw)
    if not qp.is_file():
        qmd_info["bin"] = str(qp)
        return finish("QMD_BIN_MISSING")
    qmd_info["bin"] = str(qp.resolve())
    requires_node = (os.name == "nt"
                     and qp.suffix.lower() not in (".cmd", ".bat"))
    qmd_info["requires_node"] = requires_node
    qmd_info["node_present"] = (not requires_node) or bool(
        node_raw and Path(node_raw).is_file())
    _pkg, version = _qmd_package_info(qp)
    qmd_info["version"] = version
    qmd_info["version_matches_pin"] = version == QMD_EXPECTED_VERSION
    if requires_node and not qmd_info["node_present"]:
        return finish("NODE_MISSING")
    try:
        cmd_prefix, _qp, _version = _qmd_runtime()
        proc = subprocess.run(
            [*cmd_prefix, "--version"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15, check=False)
        match = re.search(r"qmd\s+([0-9][^\s]*)", proc.stdout or "")
        observed = match.group(1) if match else None
        probe.update({
            "attempted": True,
            "exit": proc.returncode,
            "stdout": (proc.stdout or "").strip()[-500:],
            "stderr": (proc.stderr or "").strip()[-500:],
            "version_observed": observed,
            "ok": (proc.returncode == 0
                   and observed == QMD_EXPECTED_VERSION),
        })
    except Exception as exc:  # noqa: BLE001
        probe.update({
            "attempted": True, "ok": False,
            "stderr": f"{type(exc).__name__}: {exc}"[-500:],
        })
        return finish("PROBE_FAILED")
    if not probe["ok"]:
        return finish("PROBE_FAILED")
    if not qmd_info["version_matches_pin"]:
        return finish("VERSION_MISMATCH")
    if not models["ready"]:
        return finish("MODELS_MISSING")
    return finish("READY")


# ------------------------- Local hybrid retrieval -------------------------

def _load_registry(path: Path):
    raw, resolved, _ = read_file_checked(path)
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise CliError("REGISTRY_INVALID", "registry schema_version != 1")
    base = Path(data.get("allowed_base", "."))
    if not base.is_absolute():
        base = resolved.parent / base
    if not base.exists() or has_reparse_in_existing_path(base):
        raise CliError("REGISTRY_BASE", "allowed_base 不安全或不存在", 3)
    return {
        "path": resolved, "sha256": sha256_bytes(raw),
        "scope_id": data.get("scope_id"), "allowed_base": base.resolve(),
        "roots": data.get("roots") or [],
    }


def _reparse_between(path: Path, base: Path) -> bool:
    cur = Path(path)
    base_s = os.path.normcase(str(base.resolve()))
    while True:
        if cur.exists() or cur.is_symlink():
            if is_reparse_point(cur):
                return True
        if os.path.normcase(str(cur)) == base_s or cur.parent == cur:
            return False
        cur = cur.parent


def _walk_files(root: Path):
    out = []
    blocked = []
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            entries = sorted(os.scandir(d), key=lambda e: e.name.lower())
        except OSError as exc:
            blocked.append({"path": str(d), "reason": str(exc)})
            continue
        for e in entries:
            p = Path(e.path)
            if is_reparse_point(p):
                blocked.append({"path": str(p), "reason": "REPARSE_POINT"})
                continue
            try:
                if e.is_dir(follow_symlinks=False):
                    stack.append(p)
                elif e.is_file(follow_symlinks=False):
                    resolved = p.resolve(strict=True)
                    if _inside(resolved, root):
                        out.append(resolved)
            except OSError:
                blocked.append({"path": str(p), "reason": "ENTRY_ERROR"})
    return sorted(out), blocked


def _tokens(text: str) -> list[str]:
    low = (text or "").lower()
    toks = re.findall(r"[a-z0-9][a-z0-9._-]*", low)
    for chunk in re.findall(r"[\u3400-\u9fff]+", low):
        toks.append(chunk)
        for n in (2, 3, 4):
            if len(chunk) >= n:
                toks.extend(chunk[i:i + n]
                            for i in range(len(chunk) - n + 1))
    return toks


def _trigrams(text: str) -> list[str]:
    norm = re.sub(r"\s+", " ", (text or "").lower()).strip()
    if not norm:
        return []
    if len(norm) < 3:
        return [norm]
    return [norm[i:i + 3] for i in range(len(norm) - 2)]


def _load_hybrid_config(path: Path | None) -> dict:
    if path is None:
        path = bundled_config_path("knowledge", "parsing", "hybrid-config.json")
    raw, resolved, _ = read_file_checked(path)
    data = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(data, dict):
        raise CliError("HYBRID_CONFIG", "config 必須是 object", 2)
    cfg_hash = sha256_bytes(canonical_bytes(data))
    return {"data": data, "path": str(resolved), "hash": cfg_hash,
            "model_fingerprint": data.get("model_fingerprint", "unknown"),
            "label": data.get("engine_label", "local_hybrid")}


def _chunks_for_file(path: Path, base: Path, root_id: str):
    ext = path.suffix.lower()
    rel = path.relative_to(base).as_posix()
    chunks = []
    if ext in (".md", ".markdown", ".txt", ".html", ".htm"):
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
        lines = text.splitlines()
        cur, start = [], 1
        for i, line in enumerate(lines, start=1):
            cur.append(line)
            if len(cur) >= 3 or line.strip() == "" and cur:
                txt = "\n".join(cur).strip()
                if txt:
                    chunks.append({
                        "text": txt,
                        "locator": {"kind": "text", "path": rel,
                                    "line_start": start, "line_end": i,
                                    "locator": f"file:{rel}:line={start}"},
                    })
                cur, start = [], i + 1
        if cur:
            txt = "\n".join(cur).strip()
            if txt:
                chunks.append({
                    "text": txt,
                    "locator": {"kind": "text", "path": rel,
                                "line_start": start, "line_end": len(lines),
                                "locator": f"file:{rel}:line={start}"},
                })
    else:
        doc = parse_document(path)
        for b in doc.get("blocks", []):
            if b.get("text"):
                chunks.append({"text": b["text"], "locator": {
                    "kind": b.get("kind", "block"), "path": rel,
                    "locator": b.get("locator"),
                }})
        for t in doc.get("tables", []):
            for c in t.get("cells", []):
                if c.get("text"):
                    chunks.append({"text": c["text"], "locator": {
                        "kind": "cell", "path": rel,
                        "locator": c.get("locator"),
                    }})
    return chunks


def _prepare_chunk(chunk: dict) -> dict:
    tc = collections.Counter(_tokens(chunk["text"]))
    vc = collections.Counter(_trigrams(chunk["text"]))
    return {
        "text": chunk["text"], "locator": chunk["locator"],
        "token_counts": dict(tc), "trigram_counts": dict(vc),
        "length": sum(tc.values()),
    }


def cmd_hybrid_index(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs hybrid-index", add_help=False)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--index-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    ns = parser.parse_args(args)
    reg = _load_registry(ns.registry)
    cfg = _load_hybrid_config(ns.config)
    base = reg["allowed_base"]
    documents, errors, blocked_all = [], [], []
    indexed_files = 0
    for root in reg["roots"]:
        if not (root.get("enabled") is True and root.get("authorized") is True):
            continue
        rel = Path(str(root.get("path", "")))
        if rel.is_absolute() or ".." in rel.parts:
            errors.append({"root_id": root.get("root_id"),
                           "code": "ACCESS_DENIED"})
            continue
        raw = base / rel
        if _reparse_between(raw, base) or not raw.exists():
            errors.append({"root_id": root.get("root_id"),
                           "code": "ACCESS_DENIED" if _reparse_between(raw, base)
                           else "UNAVAILABLE"})
            continue
        resolved = raw.resolve(strict=True)
        if not _inside(resolved, base):
            errors.append({"root_id": root.get("root_id"), "code": "ACCESS_DENIED"})
            continue
        files, blocked = ([resolved], []) if resolved.is_file() else _walk_files(resolved)
        blocked_all.extend(blocked)
        for f in files:
            if f.suffix.lower() not in {
                    ".md", ".markdown", ".txt", ".html", ".htm", ".pdf",
                    ".docx", ".xlsx", ".pptx"}:
                continue
            try:
                raw_chunks = _chunks_for_file(f, base, str(root.get("root_id")))
                if not raw_chunks:
                    continue
                chunks = []
                for i, ch in enumerate(raw_chunks):
                    prepared = _prepare_chunk(ch)
                    prepared["chunk_id"] = f"{f.relative_to(base).as_posix()}#c{i + 1}"
                    chunks.append(prepared)
                data = f.read_bytes()
                documents.append({
                    "doc_id": f"doc-{sha256_bytes(data)[:16]}",
                    "path": f.relative_to(base).as_posix(),
                    "root_id": str(root.get("root_id")),
                    "sha256": sha256_bytes(data),
                    "size": len(data),
                    "mtime_ns": f.stat().st_mtime_ns,
                    "chunks": chunks,
                })
                indexed_files += 1
            except Exception as exc:  # noqa: BLE001
                errors.append({"path": f.relative_to(base).as_posix(),
                               "code": "INDEX_PARSE_ERROR",
                               "error": f"{type(exc).__name__}: {exc}"})
    ns.index_dir.mkdir(parents=True, exist_ok=True)
    index = {
        "schema_version": SCHEMA_VERSION,
        "kind": "CkrsHybridIndex",
        "created_at": utc_now(),
        "registry_path": str(reg["path"]),
        "registry_sha256": reg["sha256"],
        "allowed_base": str(base),
        "scope_id": reg["scope_id"],
        "config": cfg,
        "documents": documents,
        "errors": errors,
        "blocked_paths": blocked_all,
        "stats": {
            "documents": len(documents),
            "chunks": sum(len(d["chunks"]) for d in documents),
            "files_seen": indexed_files,
        },
    }
    index_path = ns.index_dir / "index.json"
    write_json_atomic(index_path, index)
    return {
        "ok": True,
        "index": {
            "path": str(index_path), "stats": index["stats"],
            "model_fingerprint": cfg["model_fingerprint"],
            "config_hash": cfg["hash"], "registry_sha256": reg["sha256"],
            "errors": errors, "blocked_paths": blocked_all,
        },
    }


def _cosine(counter_a: dict, counter_b: dict) -> float:
    if not counter_a or not counter_b:
        return 0.0
    dot = sum(v * counter_b.get(k, 0) for k, v in counter_a.items())
    na = math.sqrt(sum(v * v for v in counter_a.values()))
    nb = math.sqrt(sum(v * v for v in counter_b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _exact_fallback(reg: dict, query: str, error: str):
    results = []
    for root in reg["roots"]:
        if not (root.get("enabled") is True and root.get("authorized") is True):
            continue
        rel = Path(str(root.get("path", "")))
        if rel.is_absolute() or ".." in rel.parts:
            continue
        raw = reg["allowed_base"] / rel
        if _reparse_between(raw, reg["allowed_base"]) or not raw.exists():
            continue
        resolved = raw.resolve(strict=True)
        files, _ = ([resolved], []) if resolved.is_file() else _walk_files(resolved)
        for f in files:
            if f.suffix.lower() not in {".md", ".markdown", ".txt", ".html", ".htm"}:
                continue
            try:
                text = f.read_bytes().decode("utf-8-sig", errors="replace")
            except OSError:
                continue
            for li, line in enumerate(text.splitlines(), start=1):
                if query.casefold() in line.casefold():
                    results.append({
                        "path": f.relative_to(reg["allowed_base"]).as_posix(),
                        "root_id": root.get("root_id"), "excerpt": line.strip()[:500],
                        "locator": {"kind": "exact_fallback", "path": f.relative_to(
                            reg["allowed_base"]).as_posix(), "line": li},
                    })
    return {
        "ok": True, "status": "PARTIAL", "reason": error,
        "mode": "exact_fallback", "fallback_not_hybrid": True,
        "results": results, "limitations": [
            "Fallback mode is literal exact search, not hybrid retrieval"],
    }


def cmd_hybrid_search(args: list[str], ctx: dict) -> dict:
    del ctx
    parser = JsonParser(prog="ckrs hybrid-search", add_help=False)
    parser.add_argument("--index-dir", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--query", required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--allow-exact-fallback", action="store_true")
    parser.add_argument("--out", type=Path)
    ns = parser.parse_args(args)
    index_path = ns.index_dir / "index.json"
    if not index_path.is_file():
        raise CliError("INDEX_MISSING", f"找不到索引：{index_path}", 2)
    index = read_json(index_path)
    reg = _load_registry(ns.registry)
    query = ns.query.strip()
    if not query:
        raise CliError("QUERY_EMPTY", "query 不得為空", 2)

    def finish(result: dict):
        if ns.out:
            ns.out.mkdir(parents=True, exist_ok=True)
            write_json_atomic(ns.out / "hybrid-result.json", result)
        return {"ok": True, **result}

    if reg["sha256"] != index.get("registry_sha256"):
        if ns.allow_exact_fallback:
            return finish(_exact_fallback(
                reg, query, "REGISTRY_OR_AUTHORIZATION_CHANGED"))
        return finish({
            "status": "PARTIAL", "reason": "REGISTRY_OR_AUTHORIZATION_CHANGED",
            "mode": "hybrid_unavailable", "results": [],
            "query": query,
        })
    cfg = _load_hybrid_config(ns.config)
    stored_cfg = index.get("config") or {}
    if (cfg["hash"] != stored_cfg.get("hash")
            or cfg["model_fingerprint"] != stored_cfg.get("model_fingerprint")):
        if ns.allow_exact_fallback:
            return finish(_exact_fallback(
                reg, query, "MODEL_OR_CONFIG_FINGERPRINT_MISMATCH"))
        return finish({
            "status": "ERROR", "reason": "MODEL_OR_CONFIG_FINGERPRINT_MISMATCH",
            "mode": "hybrid_unavailable", "results": [], "query": query,
        })
    base = reg["allowed_base"]
    stale = []
    for doc in index.get("documents", []):
        p = base / doc["path"]
        if _reparse_between(p, base) or not p.is_file():
            stale.append({"path": doc["path"], "reason": "MISSING_OR_REPARSE"})
            continue
        if p.stat().st_size != doc.get("size") or sha256_file(p) != doc.get("sha256"):
            stale.append({"path": doc["path"], "reason": "CONTENT_CHANGED"})
    if stale or index.get("errors") or index.get("blocked_paths"):
        if ns.allow_exact_fallback:
            return finish(_exact_fallback(reg, query, "INDEX_STALE_OR_PARTIAL"))
        return finish({
            "status": "PARTIAL", "reason": "INDEX_STALE_OR_PARTIAL",
            "mode": "hybrid_unavailable", "results": [], "query": query,
            "stale": stale,
        })

    data = cfg["data"]
    synonyms = data.get("synonyms") or {}
    expansions = []
    for phrase, vals in synonyms.items():
        if phrase.casefold() in query.casefold() and isinstance(vals, list):
            for v in vals:
                v = str(v)
                if v not in expansions:
                    expansions.append(v)
    expanded = query + " " + " ".join(expansions)
    q_tokens = _tokens(expanded)
    q_tri = collections.Counter(_trigrams(expanded))
    chunks = []
    for doc in index.get("documents", []):
        for ch in doc.get("chunks", []):
            chunks.append((doc, ch))
    if not chunks:
        return finish({
            "status": "NO_MATCH", "mode": cfg["label"], "query": query,
            "results": [], "synonym_expansions": expansions,
            "engine_limitations": ["empty index"],
        })
    N = len(chunks)
    avgdl = sum(ch["length"] for _, ch in chunks) / N or 1.0
    df = collections.Counter()
    for _, ch in chunks:
        for term in set(ch["token_counts"]):
            df[term] += 1
    bm25_cfg = data.get("bm25") or {"k1": 1.5, "b": 0.75}
    k1 = float(bm25_cfg.get("k1", 1.5))
    b = float(bm25_cfg.get("b", 0.75))
    weights = data.get("weights") or {"bm25": 0.55, "vector": 0.35, "rerank": 0.10}
    scored = []
    for doc, ch in chunks:
        bm25 = 0.0
        for term in set(q_tokens):
            tf = ch["token_counts"].get(term, 0)
            if not tf:
                continue
            idf = math.log(1 + (N - df[term] + 0.5) / (df[term] + 0.5))
            bm25 += idf * (tf * (k1 + 1)) / (
                tf + k1 * (1 - b + b * ch["length"] / avgdl))
        vec = _cosine(q_tri, ch["trigram_counts"])
        exact_bonus = 1.0 if query.casefold() in ch["text"].casefold() else 0.0
        scored.append({
            "doc": doc, "chunk": ch, "bm25": bm25, "vector": vec,
            "exact_bonus": exact_bonus,
        })
    max_bm25 = max((x["bm25"] for x in scored), default=0.0) or 1.0
    for item in scored:
        item["score"] = (
            float(weights.get("bm25", 0.55)) * (item["bm25"] / max_bm25)
            + float(weights.get("vector", 0.35)) * item["vector"]
            + float(weights.get("rerank", 0.10)) * item["exact_bonus"])
    scored.sort(key=lambda x: (
        -x["score"], -x["bm25"], -x["vector"],
        x["doc"]["path"], x["chunk"]["chunk_id"]))
    results = []
    for item in scored[:10]:
        if item["score"] <= 0:
            continue
        doc, ch = item["doc"], item["chunk"]
        results.append({
            "doc_id": doc["doc_id"], "path": doc["path"],
            "root_id": doc["root_id"], "chunk_id": ch["chunk_id"],
            "score": round(item["score"], 6),
            "bm25": round(item["bm25"], 6),
            "vector": round(item["vector"], 6),
            "rerank_features": {
                "exact_phrase": bool(item["exact_bonus"]),
                "synonym_expansions": expansions,
            },
            "excerpt": ch["text"][:500],
            "locator": ch["locator"],
        })
    return finish({
        "schema_version": SCHEMA_VERSION,
        "kind": "HybridRetrievalResult",
        "status": "HIT" if results else "NO_MATCH",
        "mode": cfg["label"],
        "query": query,
        "expanded_query": expanded,
        "synonym_expansions": expansions,
        "engine": {
            "bm25": {"k1": k1, "b": b},
            "vector": "char_trigram_tfidf_cosine",
            "rerank": "weighted_exact_synonym_rerank",
            "qmd_installed": bool(shutil.which("qmd")),
            "model_fingerprint": cfg["model_fingerprint"],
        },
        "engine_limitations": [
            "QMD is not installed; this is CKRS local hybrid, not QMD_HYBRID",
        ],
        "results": results,
    })


def register(api) -> None:
    api.command("parse", cmd_parse,
                "解析 PDF/OOXML/Markdown/text，保留頁/表格/儲存格/OCR locator")
    api.command("parse-mature", cmd_parse_mature,
                "以既有成熟 runtime 解析 PDF/OOXML，保留原頁/表格/儲存格/OCR locator")
    api.command("qmd-init", cmd_qmd_init,
                "在隔離 work-dir 初始化 pinned QMD 專案索引")
    api.command("qmd-index", cmd_qmd_index,
                "加入授權範圍內 collection、更新並建立 QMD 語義向量")
    api.command("qmd-search", cmd_qmd_search,
                "透過已安裝 QMD 執行 scoped hybrid/rerank 或精確搜尋")
    api.command("qmd-update", cmd_qmd_update,
                "更新 pinned QMD 索引並可重建語義向量")
    api.command("qmd-sectionize", cmd_qmd_sectionize,
                "將授權 Markdown 安全投影為 heading sections 與來源行號 manifest")
    api.command("qmd-doctor", cmd_qmd_doctor,
                "唯讀檢查 QMD binary、Node、版本與模型快取，不下載模型")
    api.command("hybrid-index", cmd_hybrid_index,
                "建立本機 BM25+char-vector 索引")
    api.command("hybrid-search", cmd_hybrid_search,
                "本機混合檢索與 rerank；明示 stale/permission/model 限制")
