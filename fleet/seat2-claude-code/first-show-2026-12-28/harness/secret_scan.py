#!/usr/bin/env python3
"""Scan first-show artifacts for credential material without printing values."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

SEAT = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code")
FIRST = SEAT / "first-show-2026-12-28"
OUT = FIRST / "tests" / "secret-scan"
ROOTS = [FIRST, SEAT / "countersigns"]
PATTERNS = {
    "opencode_key_shape": re.compile(rb"oc_sk_[A-Za-z0-9_\-]{16,}"),
    "anthropic_key_shape": re.compile(rb"sk-ant-[A-Za-z0-9_\-]{16,}"),
    "bearer_token_shape": re.compile(rb"Bearer\s+[A-Za-z0-9._\-]{20,}"),
}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    env_key = os.environ.get("OPENCODE_API_KEY") or ""
    exact_key = env_key.encode("utf-8") if len(env_key) >= 12 else b""
    scan_files = []
    for root in ROOTS:
        if root.is_file():
            scan_files.append(root)
        elif root.is_dir():
            scan_files.extend(p for p in root.rglob("*") if p.is_file())
    findings = []
    scanned_bytes = 0
    for p in sorted(set(scan_files)):
        try:
            data = p.read_bytes()
        except OSError as exc:
            findings.append({"file": str(p), "kind": "READ_ERROR", "detail": type(exc).__name__})
            continue
        scanned_bytes += len(data)
        for name, rx in PATTERNS.items():
            for m in rx.finditer(data):
                findings.append(
                    {
                        "file": str(p),
                        "kind": name,
                        "offset": m.start(),
                        "matched_length": len(m.group(0)),
                        "value_redacted": True,
                    }
                )
        if exact_key and exact_key in data:
            findings.append(
                {
                    "file": str(p),
                    "kind": "EXACT_OPENCODE_API_KEY_ENV_VALUE",
                    "offset": data.find(exact_key),
                    "value_redacted": True,
                }
            )
    clean = not findings
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_SECRET_SCAN_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "roots": [str(r) for r in ROOTS],
        "files_scanned": len(set(scan_files)),
        "bytes_scanned": scanned_bytes,
        "patterns_checked": list(PATTERNS.keys()) + ["exact OPENCODE_API_KEY env value (length hidden)"],
        "findings_count": len(findings),
        "findings": findings,
        "clean": clean,
        "note": "Only presence/shape metadata is recorded; no credential value is written or printed.",
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = OUT / "SECRET-SCAN-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"clean": clean, "files_scanned": receipt["files_scanned"], "bytes_scanned": scanned_bytes, "findings_count": len(findings), "out": str(out)}, ensure_ascii=False))
    return 0 if clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
