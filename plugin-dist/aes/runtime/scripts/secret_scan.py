#!/usr/bin/env python3
"""Unified AES secret scanner (production path = aes.security_v1).

No local credential file or Windows user path is hardcoded.  The canonical
scanner patterns include OpenAI ``sk-``, GitHub tokens, AWS keys, private key
headers, bearer tokens and JWTs.  Output is a digest-only receipt and never
contains matched secret values.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for candidate in (ROOT / "src", ROOT / "runtime/src",
                  ROOT.parent / "src"):
    if candidate.is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from aes import security_v1  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AES unified secret scan")
    parser.add_argument("--root", default=str(ROOT),
                        help="repo/product root to scan (default: this plugin repo)")
    parser.add_argument("--out", default=None,
                        help="receipt output path (default: evidence/security/secret-scan.json)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    out = (Path(args.out) if args.out
           else root / "evidence/security/secret-scan.json")
    if not out.is_absolute():
        out = root / out
    out = out.resolve()
    if root not in out.parents and out != root:
        raise SystemExit("OUT_MUST_BE_WITHIN_ROOT")
    report = security_v1.scan_files(
        root,
        exclude_dirs=(".git", "__pycache__", ".pytest_cache", ".mypy_cache",
                      ".venv", "node_modules"),
        exclude_names=("secret-scan.json",),
    )
    result = {
        "schema_version": 1,
        "kind": "AES_SECRET_SCAN_RECEIPT",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": root.as_posix(),
        "scanner": "aes.security_v1.scan_files",
        "patterns": sorted(security_v1.SECRET_PATTERNS),
        "findings_count": len(report["findings"]),
        "findings": report["findings"],
        "files_scanned": report["files_scanned"],
        "zip_members_scanned": report["zip_members_scanned"],
        "files_skipped_count": len(report["files_skipped"]),
        "ok": report["ok"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "note": "Matched values are never written; only source/line/hash metadata is retained.",
    }
    digest_body = {k: v for k, v in result.items() if k != "receipt_digest"}
    result["receipt_digest"] = hashlib.sha256(
        json.dumps(digest_body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "ok": result["ok"],
        "findings_count": result["findings_count"],
        "files_scanned": result["files_scanned"],
        "receipt_digest": result["receipt_digest"],
        "out": out.as_posix(),
    }, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
