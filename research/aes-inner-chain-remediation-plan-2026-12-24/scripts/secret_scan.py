"""Scan research artifacts for credential-like strings without echoing secrets."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

PATTERNS = {
    "fine_grained_github_pat": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    "classic_github_pat": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key_header": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "authorization_bearer": re.compile(r"(?i)Authorization\s*:\s*Bearer\s+[A-Za-z0-9._~+/=-]{16,}"),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ns = ap.parse_args()
    root = Path(ns.root).resolve()
    findings = []
    files = 0
    for p in sorted(root.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.suffix.lower() in {".pyc", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".pdf"}:
            continue
        files += 1
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for name, rx in PATTERNS.items():
            for m in rx.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                findings.append(
                    {
                        "file": str(p.relative_to(root)),
                        "line": line,
                        "pattern": name,
                        "match_chars": len(m.group(0)),
                    }
                )
    payload = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "files_scanned": files,
        "findings": findings,
        "finding_count": len(findings),
        "status": "CLEAN" if not findings else "FINDINGS_PRESENT",
    }
    out = Path(ns.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": payload["status"], "files_scanned": files, "finding_count": len(findings)}))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
