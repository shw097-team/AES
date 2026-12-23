#!/usr/bin/env python3
"""Fail-closed post-compile normalization for PACK04 Markdown table cells.

Blueprint Compiler projects dag.expected into PACK04 table cells verbatim; when expected text
contains a literal '|' (e.g. r12 T75 "loop audit|status"), the Markdown row is broken. This step
escapes unescaped pipes in DAG table rows, verifies 208 rows are 3-column, then recomputes member
sha256/content_digest/bundle_digest. sources.json and dag.tsv are NOT changed. Deterministic apart
from the compiler's created_at.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BDIR = ROOT / "deliverable" / "AMBP" / "bundle"


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def strip_escaped_pipes(line: str) -> str:
    return line.replace("\\|", "")


def main() -> int:
    bundle_path = BDIR / "bundle.json"
    pack_path = BDIR / "packs" / "04-implementation-verification.md"
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    text = pack_path.read_text(encoding="utf-8")
    out_lines = []
    changed = 0
    dag_rows = 0
    for line in text.splitlines():
        if re.match(r"^\| T\d+ \|", line):
            cells = re.split(r"(?<!\\)\|", line)
            if not line.endswith("|") or len(cells) < 5:
                raise SystemExit("PACK04 malformed DAG row: " + line[:160])
            if len(cells) > 5:
                first, second = cells[1], cells[2]
                expected = "|".join(cells[3:-1])
                expected = re.sub(r"(?<!\\)\|", r"\\|", expected)
                line = "|" + first + "|" + second + "|" + expected + "|"
                changed += 1
            remaining = strip_escaped_pipes(line)
            if remaining.count("|") != 4:
                raise SystemExit("PACK04 DAG row not 3-column after escape: " + line[:160])
            dag_rows += 1
        out_lines.append(line)
    if dag_rows != 208:
        raise SystemExit(f"PACK04 DAG table rows != 208: {dag_rows}")
    new_text = "\n".join(out_lines) + "\n"
    if new_text != text:
        pack_path.write_text(new_text, encoding="utf-8", newline="\n")
    # Recompute member SHA for all six members (only pack04 changed, but verify all).
    for item in bundle.get("files", []):
        p = BDIR / item["path"]
        if not p.is_file():
            raise SystemExit("bundle member missing: " + item["path"])
        item["sha256"] = sha_bytes(p.read_bytes())
    bundle.pop("bundle_digest", None)
    bundle.pop("content_digest", None)
    content_body = {k: v for k, v in bundle.items() if k != "created_at"}
    bundle["content_digest"] = sha_bytes(canonical(content_body).encode("utf-8"))
    bundle["bundle_digest"] = sha_bytes(canonical(bundle).encode("utf-8"))
    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"escaped_rows": changed, "dag_rows": dag_rows,
                      "content_digest": bundle["content_digest"], "bundle_digest": bundle["bundle_digest"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
