"""Secret handling, minimal permissions, dependency pins and supply-chain checks."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from .control_ledger import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
SECRET_PATTERNS = {
    "github_token": re.compile(r"\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{20,}\b"),
    "openai_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}
ALLOWED_TLS_HOSTS = ("github.com", "api.github.com")


def scan_text(text: str, *, source: str = "memory") -> list[dict]:
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind, pattern in SECRET_PATTERNS.items():
            if pattern.search(line):
                findings.append({
                    "kind": kind, "source": source, "line": lineno,
                    "sha256_line": hashlib.sha256(line.encode("utf-8")).hexdigest(),
                })
    return findings


def scan_files(root: str | Path, *, exclude_dirs: tuple[str, ...] = (".git", "__pycache__"),
               exclude_names: tuple[str, ...] = ("secret-scan.json",)) -> dict:
    base = Path(root).resolve()
    findings = []
    scanned = 0
    for path in sorted(base.rglob("*")):
        if not path.is_file() or any(part in exclude_dirs for part in path.parts):
            continue
        if path.name in exclude_names or path.suffix in (".zip", ".png", ".jpg", ".pyc"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        scanned += 1
        findings.extend(scan_text(text, source=path.relative_to(base).as_posix()))
    return {
        "schema_version": 1,
        "kind": "AES_V1_SECURITY_SCAN",
        "ok": not findings,
        "files_scanned": scanned,
        "findings": findings,
        "scanner": "aes-v1-security-scan",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def check_argv(argv: list[str]) -> dict:
    bad = []
    for item in argv or []:
        if any(pattern.search(str(item)) for pattern in SECRET_PATTERNS.values()):
            bad.append(True)
    return {"ok": not bad, "secret_in_argv": bool(bad), "claim_ceiling": CLAIM_CEILING}


def check_host_allowlist(url: str) -> dict:
    from urllib.parse import urlparse
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return {
        "ok": parsed.scheme == "https" and host in ALLOWED_TLS_HOSTS,
        "host": host,
        "allowed_hosts": list(ALLOWED_TLS_HOSTS),
        "claim_ceiling": CLAIM_CEILING,
    }


def dependency_inventory(repo_root: str | Path) -> dict:
    """Pin inventory without leaking local paths or credential values."""
    root = Path(repo_root).resolve()
    deps = []
    for rel in ("pyproject.toml", "requirements-aes-ci.lock"):
        p = root / rel
        if p.is_file():
            deps.append({
                "path": rel, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "bytes": p.stat().st_size,
            })
    out = {
        "schema_version": 1,
        "kind": "AES_V1_SUPPLY_CHAIN_INVENTORY",
        "ok": bool(deps),
        "dependency_files": deps,
        "pinned_by_hash": True,
        "claim_ceiling": CLAIM_CEILING,
    }
    out["inventory_digest"] = canonical_digest(out)
    return out


def scan_remote_readback_guard(readback: dict) -> dict:
    errors = []
    if not isinstance(readback, dict):
        return {"ok": False, "errors": ["READBACK_NOT_OBJECT"]}
    for key in ("repo", "branch", "commit", "remote_branch_sha"):
        if not readback.get(key):
            errors.append(f"MISSING:{key}")
    if readback.get("repo") and "shw097-team/AES" not in str(readback.get("repo")):
        errors.append("UNEXPECTED_REMOTE")
    if readback.get("branch") == "main" and readback.get("force_push") is True:
        errors.append("UNAUTHORIZED_MAIN_OVERWRITE")
    if readback.get("ruleset_changed") is True:
        errors.append("RULESET_CHANGE_FORBIDDEN")
    if readback.get("commit") and readback.get("remote_branch_sha") \
            and readback["commit"] != readback["remote_branch_sha"]:
        errors.append("READBACK_COMMIT_MISMATCH")
    return {"ok": not errors, "errors": errors, "claim_ceiling": CLAIM_CEILING}


def check_release_grant(grant: dict, *, expected_version: str) -> dict:
    errors = []
    if not isinstance(grant, dict):
        return {"ok": False, "errors": ["GRANT_NOT_OBJECT"], "claim_ceiling": CLAIM_CEILING}
    if grant.get("owner") != "Owner":
        errors.append("OWNER_REQUIRED")
    if grant.get("version") != expected_version:
        errors.append("GRANT_VERSION_MISMATCH")
    if grant.get("allow_publish") is not True:
        errors.append("PUBLISH_NOT_GRANTED")
    if grant.get("scope") not in ("branch", "local_install", "release"):
        errors.append("GRANT_SCOPE_INVALID")
    if grant.get("external_attestation_required") is True:
        errors.append("EXTERNAL_ATTESTATION_MUST_BE_NONBLOCKING")
    return {"ok": not errors, "errors": sorted(set(errors)), "claim_ceiling": CLAIM_CEILING}
