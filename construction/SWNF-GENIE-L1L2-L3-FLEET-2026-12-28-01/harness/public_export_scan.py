#!/usr/bin/env python3
"""Fail-closed secret/personal-path/exclusion scanner for the public SWNF-GENIE repo."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXCLUDED_SEGMENTS = {"node_modules", "__pycache__", ".pytest_cache", "runtime", "_mocktest", "sessions", "tmp"}
EXCLUDED_SUFFIXES = {
    ".pyc", ".pyo", ".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite-wal", ".sqlite-shm",
    ".exe", ".node", ".dll", ".so", ".dylib", ".zip", ".gz", ".tgz", ".zst",
    ".key", ".pem", ".png", ".jpg", ".jpeg", ".ico", ".tar",
}
ALLOWED_EMAILS = {"codex-main@local.invalid", "git@github.com"}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rules() -> dict[str, re.Pattern[str]]:
    return {
        "github_fine_pat": re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
        "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
        "sk_generic": re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}"),
        "sk_ant": re.compile(r"(?<![A-Za-z0-9])sk-ant-[A-Za-z0-9_-]{20,}"),
        "opencode_key": re.compile(r"oc_sk_[A-Za-z0-9_\-]{20,}"),
        "aws_akid": re.compile(r"(?:AKIA|ASIA)[A-Z0-9]{16}"),
        "gcp_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
        "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
        "jwt": re.compile(r"eyJ[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}"),
        "pem_private_key": re.compile(r"BEGIN (?:RSA |OPENSSH |EC |ENCRYPTED )?" + "PRIVATE KEY"),
        "bearer_auth": re.compile(r"Authorization:\s*Bearer\s+[A-Za-z0-9._-]{12,}"),
        "credential_filename": re.compile("GITHUB-" + "REPO_SHW097-4"),
        "windows_drive_path": re.compile(r"(?i)(?<![A-Za-z0-9])[A-Za-z]:[\\/]"),
        "encoded_user_project_path": re.compile(r"C--(?:Projects|Users)[A-Za-z0-9-]*"),
        "macos_personal_path": re.compile(r"(?<![A-Za-z0-9])/Users/[A-Za-z0-9._-]+/"),
        "linux_personal_path": re.compile(r"(?<![A-Za-z0-9])/home/[a-z0-9._-]+/"),
        "appdata_path": re.compile(r"(?i)AppData[\\/](?:Roaming|Local)"),
        "local_runtime_id_field": re.compile(
            r'"(?:machineID|userID|runtimeId|terminal_handle|terminalHandle|paneKey|ptyId|worktreeId|messagingSocketPath|processId)"\s*:\s*(?:"[^"]+"|\d+)'
        ),
        "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    }


def _exclusion_hit(rel: str) -> str | None:
    parts = rel.split("/")
    for seg in parts:
        if seg in EXCLUDED_SEGMENTS:
            return f"excluded_segment:{seg}"
        if seg.startswith("claude-config"):
            return "excluded_claude_config"
    if "/seal/git-stage/" in f"/{rel}" or "/seal/readback-clone/" in f"/{rel}":
        return "excluded_seal_worktree"
    if "/evidence/T07/" in f"/{rel}" and "/run/subject/" in f"/{rel}":
        return "excluded_duplicate_review_subject"
    name = parts[-1] if parts else rel
    if name == "orca-session.json" or (name.startswith("orca-terminal-") and name.endswith(".json")):
        return "excluded_local_runtime_state"
    if name.endswith(".log"):
        return "excluded_log"
    for suf in EXCLUDED_SUFFIXES:
        if name.lower().endswith(suf):
            return f"excluded_suffix:{suf}"
    return None


def scan_tree(
    root: Path,
    *,
    actual_github_token: str | None = None,
    actual_opencode_key: str | None = None,
) -> dict[str, Any]:
    patterns = _rules()
    hits: list[dict[str, Any]] = []
    exclusion_hits: list[dict[str, Any]] = []
    files_scanned = 0
    allowed_emails: list[dict[str, Any]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in {"__pycache__", ".git"})
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            if p.is_symlink():
                exclusion_hits.append({"path": p.relative_to(root).as_posix(), "reason": "symlink_forbidden"})
                continue
            if not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            reason = _exclusion_hit(rel)
            if reason:
                exclusion_hits.append({"path": rel, "reason": reason})
                continue
            raw = p.read_bytes()
            if b"\x00" in raw[:4096]:
                exclusion_hits.append({"path": rel, "reason": "binary_nul_bytes"})
                continue
            text = raw.decode("utf-8", errors="ignore")
            files_scanned += 1
            for rule, pat in patterns.items():
                for m in pat.finditer(text):
                    if rule == "email":
                        val = m.group(0)
                        if val.lower() in ALLOWED_EMAILS:
                            allowed_emails.append({"path": rel, "line": text.count("\n", 0, m.start()) + 1})
                            continue
                    hits.append({
                        "path": rel,
                        "rule": rule,
                        "line": text.count("\n", 0, m.start()) + 1,
                        "column": m.start() - (text.rfind("\n", 0, m.start()) + 1) + 1,
                    })
            if actual_github_token and len(actual_github_token) >= 20 and actual_github_token in text:
                hits.append({"path": rel, "rule": "actual_github_token_value", "line": 1, "column": 1})
            if actual_opencode_key and len(actual_opencode_key) >= 20 and actual_opencode_key in text:
                hits.append({"path": rel, "rule": "actual_opencode_key_value", "line": 1, "column": 1})
    return {
        "schema": "SWNF_PUBLIC_EXPORT_SECRET_SCAN_V1",
        "scanned_at_utc": utc_now(),
        "root_label": "$PUBLIC_STAGING_ROOT",
        "files_scanned": files_scanned,
        "rules": sorted(patterns) + ["actual_github_token_value", "actual_opencode_key_value"],
        "ruleset_sha256": hashlib.sha256(
            json.dumps(sorted(patterns), separators=(",", ":")).encode()
        ).hexdigest(),
        "hits": hits,
        "exclusion_hits": exclusion_hits,
        "allowed_emails_ignored": len(allowed_emails),
        "actual_github_token_checked": bool(actual_github_token),
        "actual_opencode_key_checked": bool(actual_opencode_key),
        "secret_values_logged": False,
        "ok": not hits and not exclusion_hits,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--token-file", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    gh_token = None
    if args.token_file:
        p = Path(args.token_file)
        if p.is_file():
            lines = [ln.strip() for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]
            gh_token = lines[0] if len(lines) == 1 else None
    result = scan_tree(
        Path(args.root).resolve(),
        actual_github_token=gh_token,
        actual_opencode_key=os.environ.get("OPENCODE_API_KEY"),
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": result["ok"],
        "files_scanned": result["files_scanned"],
        "hits": len(result["hits"]),
        "exclusion_hits": len(result["exclusion_hits"]),
        "out": str(out),
    }, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
