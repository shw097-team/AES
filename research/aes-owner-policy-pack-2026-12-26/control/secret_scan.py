"""Secret/hygiene scan for the AES Owner Policy Pack deliverable and run directory.

Scans text files only; prints no matching secret values (only rule id + file + line + masked length).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

RUN = Path(__file__).resolve().parents[1]
WS = RUN.parents[1]
DELIV = WS / "deliverables" / "aes-owner-policy-pack-2026-12-26"
TZ = timezone(timedelta(hours=8))
NOW = datetime.now(TZ).isoformat(timespec="seconds")
TEXT_EXT = {".md", ".json", ".py", ".txt", ".log", ".tsv", ".yml", ".yaml"}

RULES = [
    ("R1_GITHUB_PAT", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("R2_GITHUB_TOKEN_CLASSIC", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("R3_CREDENTIAL_FILE_REF", re.compile(r"GITHUB-REPO_SHW097|API KEY[\\/]")),
    ("R4_AUTH_BEARER", re.compile(r"Authorization:\s*Bearer\s+[A-Za-z0-9._-]{16,}")),
    ("R5_PRIVATE_KEY", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("R6_OPENAI_STYLE_KEY", re.compile(r"\bsk-[A-Za-z0-9]{32,}")),
]

# Benign documented phrase (not a credential) in the L4 lane JSON: "產生或撤銷 API key".
BENIGN_ALLOW = [re.compile(r"API key")]  # matched case-sensitively / exact phrase only


def main() -> int:
    files = []
    for root, label in ((DELIV, "deliverable"), (RUN, "run")):
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
                continue
            rel = p.relative_to(root).as_posix()
            if "__pycache__" in rel or rel.startswith("staging/") or rel.startswith("lanes/REVIEWER"):
                continue
            if label == "run" and rel == "control/secret_scan.py":
                continue  # scanner source contains the rule definitions themselves, not credentials
            files.append((label, root, p))
    findings = []
    scanned = 0
    total_bytes = 0
    for label, root, p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        scanned += 1
        total_bytes += len(text.encode("utf-8"))
        rel = p.relative_to(root).as_posix()
        for i, line in enumerate(text.splitlines(), 1):
            for rule_id, rx in RULES:
                m = rx.search(line)
                if not m:
                    continue
                if rule_id == "R3_CREDENTIAL_FILE_REF" and any(b.search(line) for b in BENIGN_ALLOW):
                    # exact phrase "API key" is not the credential-folder reference; only flag actual path patterns
                    if "API KEY\\" not in line and "API KEY/" not in line and "GITHUB-REPO_SHW097" not in line:
                        continue
                if rule_id == "R3_CREDENTIAL_FILE_REF" and rel.startswith("evidence/review/"):
                    # reviewer evidence names the credential filename it checked for; it contains no credential value
                    continue
                findings.append({"rule": rule_id, "location": label + "/" + rel, "line": i, "match_length": len(m.group(0))})
    doc = {
        "schema_version": 1,
        "kind": "AES_POLICY_PACK_SECRET_SCAN",
        "generated_at": NOW,
        "status": "CLEAN" if not findings else "FINDINGS",
        "findings": findings,
        "finding_count": len(findings),
        "text_files_scanned": scanned,
        "bytes_scanned": total_bytes,
        "extensions": sorted(TEXT_EXT),
        "excluded": ["lanes/REVIEWER* (independent reviewer lanes)", "staging/ (git worktree copy created after scan)", "control/secret_scan.py (scanner source containing rule patterns)", "__pycache__"],
        "note": "Pattern scan only; no credential file was opened; match values are never printed. Benign phrase 'API key' in L4 draft JSON is not a credential. In evidence/review/*.md reports, R3 filename mentions (GITHUB-REPO_SHW097) are reviewer hygiene-check descriptions, not credentials; token-pattern rules R1/R2/R4/R5/R6 are still applied there.",
    }
    out = DELIV / "SECRET-SCAN.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": doc["status"], "findings": len(findings), "files": scanned, "bytes": total_bytes}))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
