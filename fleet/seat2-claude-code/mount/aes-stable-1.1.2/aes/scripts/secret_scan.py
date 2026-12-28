#!/usr/bin/env python3
"""Push-time secret scan for AES repo.

Checks text files for token/credential patterns and for the exact local token
value (read in memory only; never printed). Writes a JSON receipt.
"""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "evidence" / "security" / "secret-scan.json"
TOKEN_PATH = Path(r"C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt")
EXCLUDE_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "node_modules"}
PATTERNS = {
    "github_pat": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    "ghp": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "bearer_header": re.compile(r"Authorization\s*[:=]\s*Bearer\s+[A-Za-z0-9._\-]{20,}", re.I),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "aws_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "jwt_token": re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    "generic_password": re.compile(
        r"(?i)\b(?:password|passwd|secret)\s*[:=]\s*['\"]"
        r"(?P<value>[^'\"\s]{8,})['\"]"),
}
TEXT_SUFFIXES = {".md", ".txt", ".py", ".json", ".tsv", ".yml", ".yaml", ".toml", ".sh", ".ps1", ".cfg", ".ini", ""}
BENIGN_FIXTURE_MARKERS = ("SYNTHETIC", "PLACEHOLDER", "EXAMPLE", "DUMMY", "FIXTURE")


def fixture_marked_value(value: str) -> bool:
    v = (value or "").strip().upper()
    return any(v == m or v.startswith(m + "-") or v.startswith(m + "_")
               for m in BENIGN_FIXTURE_MARKERS)


def main() -> int:
    parser = argparse.ArgumentParser(description="AES repo secret scan")
    parser.add_argument("--out", default=str(DEFAULT_OUT),
                        help="output JSON path (relative to repo root by default)")
    args = parser.parse_args()
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out = out.resolve()
    try:
        out.relative_to(ROOT.resolve())
    except ValueError:
        raise SystemExit("OUT_MUST_BE_WITHIN_REPO")
    token = TOKEN_PATH.read_text(encoding="utf-8").strip() if TOKEN_PATH.is_file() else ""
    exact_token_checked = bool(token and len(token) > 20)
    findings = []
    scanned = 0
    skipped = []
    zip_members_scanned = 0
    def scan_text_value(text: str, rel: str) -> None:
        nonlocal scanned
        scanned += 1
        if token and len(token) > 20 and token in text:
            findings.append({"file": rel, "pattern": "EXACT_LOCAL_TOKEN", "line": None})
        for name, rx in PATTERNS.items():
            for i, line in enumerate(text.splitlines(), 1):
                for match in rx.finditer(line):
                    if name == "generic_password":
                        value = match.groupdict().get("value") or ""
                        if fixture_marked_value(value):
                            continue
                    findings.append({"file": rel, "pattern": name, "line": i})

    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.resolve() == out:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if p.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(p) as zf:
                    for info in sorted(zf.infolist(), key=lambda i: i.filename):
                        if info.is_dir():
                            continue
                        member = Path(info.filename)
                        if member.suffix.lower() not in TEXT_SUFFIXES:
                            skipped.append(f"{rel}::{info.filename}")
                            continue
                        if info.file_size > 4 * 1024 * 1024:
                            skipped.append(f"{rel}::{info.filename}:size")
                            continue
                        zip_members_scanned += 1
                        scan_text_value(
                            zf.read(info.filename).decode("utf-8", errors="replace"),
                            f"{rel}::{info.filename}",
                        )
            except (zipfile.BadZipFile, OSError):
                findings.append({"file": rel, "pattern": "ARCHIVE_UNREADABLE", "line": None})
            continue
        if p.suffix.lower() not in TEXT_SUFFIXES:
            skipped.append(rel)
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            skipped.append(rel)
            continue
        scan_text_value(text, rel)
    result = {
        "schema_version": 1,
        "kind": "AES_SECRET_SCAN",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files_scanned": scanned,
        "zip_members_scanned": zip_members_scanned,
        "files_skipped": skipped,
        "patterns": sorted(PATTERNS) + ["EXACT_LOCAL_TOKEN"],
        "findings": findings,
        "findings_count": len(findings),
        "exact_token_check": "CHECKED" if exact_token_checked else "TOKEN_UNAVAILABLE",
        "ok": len(findings) == 0 and exact_token_checked,
        "scope": "repo files only; token value compared in memory, never written; missing token fails closed for push gate",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
