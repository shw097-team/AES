#!/usr/bin/env python3
"""Push-time secret scan for AES repo.

Checks text files for token/credential patterns and for the exact local token
value (read in memory only; never printed). Writes a JSON receipt.
"""

from __future__ import annotations

import argparse
import json
import re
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
}
TEXT_SUFFIXES = {".md", ".txt", ".py", ".json", ".tsv", ".yml", ".yaml", ".toml", ".sh", ".ps1", ".cfg", ".ini", ""}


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
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        if p.resolve() == out:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        rel = p.relative_to(ROOT).as_posix()
        if token and len(token) > 20 and token in text:
            findings.append({"file": rel, "pattern": "EXACT_LOCAL_TOKEN", "line": None})
        for name, rx in PATTERNS.items():
            for i, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    findings.append({"file": rel, "pattern": name, "line": i})
    result = {
        "schema_version": 1,
        "kind": "AES_SECRET_SCAN",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files_scanned": scanned,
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
