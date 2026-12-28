"""Fresh read-only reviewer gate with distinct-principal signed verdicts."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import CLAIM_CEILING

VERDICT_KIND = "AES_FRESH_REVIEW_VERDICT_V1"
TRUST_KIND = "AES_REVIEWER_TRUST_STORE_V1"
ROLE_R1 = "R1_STRUCTURAL"
ROLE_R2 = "R2_ADVERSARIAL"
ROLE_ALIASES = {
    "R1": ROLE_R1, "R1_STRUCTURAL": ROLE_R1,
    "R2": ROLE_R2, "R2_ADVERSARIAL": ROLE_R2,
}
REQUIRED_VERDICT_FIELDS = (
    "schema_version", "kind", "reviewer_role", "reviewer_principal",
    "key_id", "key_thumbprint", "subject_digest", "tree_digest",
    "file_count", "decided_at", "nonce", "model", "session_id",
    "command", "exit_code", "verdict", "read_only", "no_repair",
    "fresh_context", "signature_algorithm", "signature_b64",
    "requested_run_id",
)
MAX_VERDICT_AGE = timedelta(hours=24)
FUTURE_SKEW = timedelta(minutes=5)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_iso(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _win_acl(path: Path) -> tuple[bool, str | None]:
    if platform.system() != "Windows" or not Path(os.environ.get("SystemRoot", "C:/Windows")).exists():
        return False, None
    try:
        proc = subprocess.run(
            ["icacls", str(path)], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=20,
        )
        return proc.returncode == 0, sha256_bytes(proc.stdout.encode("utf-8"))
    except Exception:
        return False, None


def path_main_writable(path: str | Path) -> bool:
    """Observe whether the current Main principal can write the path."""
    p = Path(path)
    if not p.exists():
        return True
    if p.is_dir():
        probe = p / f".aes_write_probe_{os.getpid()}_{time.time_ns()}"
        try:
            with probe.open("x", encoding="utf-8") as fh:
                fh.write("probe")
            probe.unlink()
            return True
        except OSError:
            return False
    try:
        with p.open("r+b"):
            pass
        return True
    except OSError:
        return False


def acl_receipt(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    ok, acl_sha = _win_acl(p)
    return {
        "path": str(p),
        "exists": p.exists(),
        "main_writable": path_main_writable(p),
        "acl_readable": ok,
        "acl_sha256": acl_sha,
        "claim_ceiling": CLAIM_CEILING,
    }


WRITE_RIGHT_BITS = 0x2 | 0x4 | 0x10 | 0x40 | 0x100 | 0x10000 | 0x40000 | 0x80000
BROAD_MAIN_GROUP_SIDS = {
    "S-1-1-0",      # Everyone
    "S-1-5-11",     # Authenticated Users
    "S-1-5-32-545", # BUILTIN\Users
}
PROTECTED_OWNER_SIDS = {
    "S-1-5-18",     # NT AUTHORITY\SYSTEM
    "S-1-5-32-544", # BUILTIN\Administrators
}
CANONICAL_TRUST_STORE_PATH = Path(
    r"C:\ProgramData\AES\trust\reviewers\trust-store.json")
CANONICAL_TRUST_PIN_PATH = Path(
    r"C:\ProgramData\AES\trust\reviewers\trust-store.pin.json")
CANONICAL_REVIEW_ARCHIVE_ROOT = Path(r"C:\ProgramData\AES\review-archive")
CANONICAL_REVIEW_AUDIT_ROOT = Path(r"C:\ProgramData\AES\audit")


def inspect_windows_acl(paths: list[str | Path]) -> dict[str, dict[str, Any]]:
    """Read owner SID and DACL rules for paths without trusting the caller."""
    items = [str(Path(p)) for p in paths]
    if platform.system() != "Windows":
        return {p: {"exists": False, "owner_sid": None, "rules": [],
                    "error": "WINDOWS_ACL_UNAVAILABLE"} for p in items}
    payload = base64.b64encode(json.dumps(items).encode("utf-8")).decode("ascii")
    script = r'''
$ErrorActionPreference = 'Stop'
$json = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('__PAYLOAD__'))
$items = $json | ConvertFrom-Json
$out = [ordered]@{}
foreach ($item in $items) {
    $p = [string]$item
    try {
        $acl = Get-Acl -LiteralPath $p -ErrorAction Stop
        $owner = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
        $rules = @()
        foreach ($rule in $acl.Access) {
            try {
                $sid = $rule.IdentityReference.Translate(
                    [System.Security.Principal.SecurityIdentifier]).Value
            } catch { $sid = [string]$rule.IdentityReference }
            $rules += [ordered]@{
                sid = $sid
                rights = [int]$rule.FileSystemRights
                type = [string]$rule.AccessControlType
                inherited = [bool]$rule.IsInherited
            }
        }
        $out[$p] = [ordered]@{
            exists = $true; owner_sid = $owner; rules = $rules; error = $null
        }
    } catch {
        $out[$p] = [ordered]@{
            exists = (Test-Path -LiteralPath $p); owner_sid = $null;
            rules = @(); error = $_.Exception.Message
        }
    }
}
$out | ConvertTo-Json -Depth 8 -Compress
'''.replace("__PAYLOAD__", payload)
    encoded = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    try:
        exe = shutil.which("pwsh") or "powershell.exe"
        env = os.environ.copy()
        if Path(exe).name.lower() == "powershell.exe":
            sysroot = Path(os.environ.get("SystemRoot", r"C:\Windows"))
            env["PSModulePath"] = ";".join(
                str(p) for p in (
                    sysroot / "System32" / "WindowsPowerShell" / "v1.0" / "Modules",
                    sysroot.parent / "Program Files" / "WindowsPowerShell" / "Modules",
                ) if p.is_dir())
        proc = subprocess.run(
            [exe, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=60, env=env,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            raise RuntimeError("ACL_PROBE_FAILED")
        raw = json.loads(proc.stdout)
        if not isinstance(raw, dict):
            raise RuntimeError("ACL_PROBE_INVALID")
        return raw
    except Exception as exc:  # noqa: BLE001
        return {p: {"exists": False, "owner_sid": None, "rules": [],
                    "error": f"ACL_PROBE_ERROR:{type(exc).__name__}"} for p in items}


def protected_path_violations(
        report: dict[str, Any] | None,
        main_sids: set[str] | list[str] | tuple[str, ...],
        *,
        allowed_owner_sids: set[str] | None = None) -> list[str]:
    allowed_owners = set(allowed_owner_sids or PROTECTED_OWNER_SIDS)
    if not isinstance(report, dict):
        return ["ACL_REPORT_MISSING"]
    if report.get("error") or report.get("exists") is not True:
        return [f"ACL_UNREADABLE:{report.get('error') or 'MISSING'}"]
    violations: list[str] = []
    owner = str(report.get("owner_sid") or "")
    if owner not in allowed_owners:
        violations.append(f"OWNER_NOT_PROTECTED:{owner or 'NONE'}")
    main_set = {str(s) for s in main_sids}
    for rule in report.get("rules") or []:
        if not isinstance(rule, dict):
            continue
        if str(rule.get("type") or "").lower() != "allow":
            continue
        sid = str(rule.get("sid") or "")
        try:
            rights = int(rule.get("rights") or 0)
        except Exception:  # noqa: BLE001
            rights = 0
        if rights & WRITE_RIGHT_BITS and (sid in main_set or sid in BROAD_MAIN_GROUP_SIDS):
            violations.append(f"WRITE_ACE:{sid}:0x{rights:x}")
    return violations


def strict_protected_acl_violations(report: dict[str, Any] | None) -> list[str]:
    """Require protected owner and prohibit any non-admin write ACE."""
    if not isinstance(report, dict):
        return ["ACL_REPORT_MISSING"]
    if report.get("error") or report.get("exists") is not True:
        return [f"ACL_UNREADABLE:{report.get('error') or 'MISSING'}"]
    violations: list[str] = []
    owner = str(report.get("owner_sid") or "")
    if owner not in PROTECTED_OWNER_SIDS:
        violations.append(f"OWNER_NOT_PROTECTED:{owner or 'NONE'}")
    for rule in report.get("rules") or []:
        if not isinstance(rule, dict):
            continue
        if str(rule.get("type") or "").lower() != "allow":
            continue
        sid = str(rule.get("sid") or "")
        try:
            rights = int(rule.get("rights") or 0)
        except Exception:  # noqa: BLE001
            rights = 0
        if rights & WRITE_RIGHT_BITS and sid not in PROTECTED_OWNER_SIDS:
            violations.append(f"NON_ADMIN_WRITE_ACE:{sid}:0x{rights:x}")
    return violations


def strict_protected_paths_errors(paths: list[str | Path]) -> list[str]:
    keys = list(dict.fromkeys(str(Path(p)) for p in paths))
    reports = inspect_windows_acl(keys)
    errors: list[str] = []
    for key in keys:
        violations = strict_protected_acl_violations(reports.get(key))
        if violations:
            errors.append(
                f"PROTECTED_PATH_ACL_VIOLATION:{Path(key).name}:{violations[0]}")
    return errors


def _verify_signature(public_key_pem: str, algorithm: str,
                      payload: bytes, signature: bytes) -> bool:
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec, ed25519
    except Exception:
        return False
    try:
        pub = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        if algorithm == "ED25519":
            if not isinstance(pub, ed25519.Ed25519PublicKey):
                return False
            pub.verify(signature, payload)
            return True
        if algorithm == "ECDSA-P256-SHA256":
            if not isinstance(pub, ec.EllipticCurvePublicKey):
                return False
            try:
                pub.verify(signature, payload, ec.ECDSA(hashes.SHA256()))
                return True
            except Exception:
                # Windows CNG ECDSA usually returns the fixed-width IEEE
                # P1363 r||s form (64 bytes for P-256), while ``cryptography``
                # expects DER.  Accept the equivalent raw form so an OS CNG
                # non-exportable reviewer key can sign verdicts without any
                # private-key export.
                if len(signature) != 64:
                    return False
                from cryptography.hazmat.primitives.asymmetric.utils import (
                    encode_dss_signature,
                )
                der = encode_dss_signature(
                    int.from_bytes(signature[:32], "big"),
                    int.from_bytes(signature[32:], "big"),
                )
                pub.verify(der, payload, ec.ECDSA(hashes.SHA256()))
                return True
    except Exception:
        return False
    return False


def public_key_thumbprint(public_key_pem: str) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
        pub = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        der = pub.public_bytes(
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        return sha256_bytes(der)
    except Exception:
        # Fall back to the canonical PEM hash only for malformed/keyless
        # negative fixtures; a real verifier still fails signature checking.
        return sha256_bytes(public_key_pem.encode("utf-8"))


def signed_payload(verdict: dict[str, Any]) -> bytes:
    body = {k: v for k, v in verdict.items()
            if k not in ("signature_b64", "verdict_digest")}
    return canonical_json(body).encode("utf-8")


def seal_verdict(verdict: dict[str, Any]) -> dict[str, Any]:
    out = dict(verdict)
    out["verdict_digest"] = canonical_digest(
        {k: v for k, v in out.items() if k not in ("signature_b64", "verdict_digest")}
    )
    return out


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def validate_trust_store(trust_store: Any, *, pinned_digest: str | None,
                         require_protected_path: bool = True,
                         trust_path: str | Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(trust_store, dict) or trust_store.get("kind") != TRUST_KIND:
        return {"ok": False, "errors": ["TRUST_STORE_KIND_INVALID"]}
    raw_digest = canonical_digest(trust_store)
    if pinned_digest is not None and raw_digest != pinned_digest:
        errors.append("TRUST_STORE_PIN_MISMATCH")
    reviewers = trust_store.get("reviewers")
    if not isinstance(reviewers, dict):
        errors.append("TRUST_STORE_REVIEWERS_INVALID")
        reviewers = {}
    by_role: dict[str, dict] = {}
    for role, entry in reviewers.items():
        canonical_role = ROLE_ALIASES.get(role, role)
        if canonical_role not in (ROLE_R1, ROLE_R2):
            errors.append(f"TRUST_STORE_ROLE_INVALID:{role}")
            continue
        if canonical_role in by_role:
            errors.append(f"TRUST_STORE_ROLE_DUPLICATE:{canonical_role}")
        if not isinstance(entry, dict):
            errors.append(f"TRUST_STORE_ENTRY_INVALID:{role}")
            continue
        by_role[canonical_role] = entry
    if set(by_role) != {ROLE_R1, ROLE_R2}:
        errors.append("TRUST_STORE_NEEDS_R1_AND_R2")
    else:
        r1, r2 = by_role[ROLE_R1], by_role[ROLE_R2]
        if r1.get("principal") == r2.get("principal"):
            errors.append("R1_R2_SAME_PRINCIPAL")
        if r1.get("key_thumbprint") == r2.get("key_thumbprint"):
            errors.append("R1_R2_SAME_KEY")
        if r1.get("key_id") == r2.get("key_id"):
            errors.append("R1_R2_SAME_KEY_ID")
        for role, entry in by_role.items():
            if entry.get("revoked") is True:
                errors.append(f"REVIEWER_REVOKED:{role}")
            if ROLE_ALIASES.get(str(entry.get("role")), entry.get("role")) != role:
                errors.append(f"REVIEWER_ROLE_MISMATCH:{role}")
            pem = entry.get("public_key_pem")
            if not isinstance(pem, str) or not pem.strip():
                errors.append(f"REVIEWER_PUBLIC_KEY_MISSING:{role}")
            elif public_key_thumbprint(pem) != entry.get("key_thumbprint"):
                errors.append(f"REVIEWER_THUMBPRINT_MISMATCH:{role}")
            if entry.get("non_exportable_os_key") is not True:
                errors.append(f"REVIEWER_OS_NONEXPORTABLE_KEY_UNVERIFIED:{role}")
            if entry.get("os_principal_verified") is not True:
                errors.append(f"REVIEWER_OS_PRINCIPAL_UNVERIFIED:{role}")
    if require_protected_path:
        if trust_path is None:
            errors.append("TRUST_STORE_PROTECTED_PATH_REQUIRED")
        else:
            p = Path(trust_path)
            if not p.is_file():
                errors.append("TRUST_STORE_FILE_MISSING")
            else:
                if path_main_writable(p) or path_main_writable(p.parent):
                    errors.append("TRUST_STORE_MAIN_WRITABLE")
                report = inspect_windows_acl([str(p.resolve())]).get(
                    str(p.resolve()))
                violations = strict_protected_acl_violations(report)
                if violations:
                    errors.append(
                        "TRUST_STORE_PROTECTED_ACL_VIOLATION:" + violations[0])
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "trust_store_digest": raw_digest,
        "reviewers": by_role,
        "acl": acl_receipt(trust_path) if trust_path is not None else None,
    }


def validate_verdict(
    verdict: Any,
    *,
    trust_store: dict[str, Any],
    expected_role: str | None = None,
    subject_digest: str,
    expected_tree_digest: str | None = None,
    expected_file_count: int | None = None,
    expected_run_id: str | None = None,
    allow_reject: bool = False,
    seen_nonces: set[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(verdict, dict) or verdict.get("kind") != VERDICT_KIND:
        return {"ok": False, "errors": ["VERDICT_KIND_INVALID"]}
    for key in REQUIRED_VERDICT_FIELDS:
        if key not in verdict:
            errors.append(f"VERDICT_FIELD_MISSING:{key}")
    role = ROLE_ALIASES.get(str(verdict.get("reviewer_role")), verdict.get("reviewer_role"))
    if role not in (ROLE_R1, ROLE_R2):
        errors.append("VERDICT_ROLE_INVALID")
    if expected_role is not None and role != ROLE_ALIASES.get(expected_role, expected_role):
        errors.append("VERDICT_ROLE_MISMATCH")
    if verdict.get("verdict") == "REJECT":
        if not allow_reject:
            errors.append("REVIEW_REJECTED")
        bf = verdict.get("blocking_findings")
        if not isinstance(bf, list) or not bf:
            errors.append("REJECT_WITHOUT_BLOCKING_FINDINGS")
        elif verdict.get("blocker_count") not in (None, len(bf)):
            errors.append("REJECT_BLOCKER_COUNT_MISMATCH")
    elif verdict.get("verdict") != "ACCEPT":
        errors.append("VERDICT_NOT_ACCEPT")
    if verdict.get("verdict") == "ACCEPT" and verdict.get("blocking_findings"):
        errors.append("ACCEPT_WITH_BLOCKING_FINDINGS")
    if verdict.get("verdict") == "ACCEPT" and verdict.get("blocker_count") not in (None, 0):
        errors.append("ACCEPT_WITH_NONZERO_BLOCKERS")
    if verdict.get("read_only") is not True or verdict.get("no_repair") is not True:
        errors.append("REVIEWER_NOT_READ_ONLY_NO_REPAIR")
    if verdict.get("fresh_context") is not True:
        errors.append("REVIEWER_NOT_FRESH_CONTEXT")
    cmd = verdict.get("command")
    cmd_text = " ".join(cmd) if isinstance(cmd, list) else str(cmd or "")
    if "read-only" not in cmd_text and "readonly" not in cmd_text.lower():
        errors.append("REVIEWER_NOT_SANDBOX_READ_ONLY")
    if verdict.get("exit_code") != 0:
        errors.append("REVIEWER_EXIT_NONZERO")
    if verdict.get("subject_digest") != subject_digest:
        errors.append("VERDICT_SUBJECT_DIGEST_MISMATCH")
    derived_run_id = "r23-p0-" + str(subject_digest)[:12]
    if expected_run_id is not None and verdict.get("requested_run_id") != expected_run_id:
        errors.append("VERDICT_RUN_ID_MISMATCH")
    elif verdict.get("requested_run_id") != derived_run_id:
        errors.append("VERDICT_RUN_ID_MISMATCH")
    if expected_tree_digest is not None and verdict.get("tree_digest") != expected_tree_digest:
        errors.append("VERDICT_TREE_DIGEST_MISMATCH")
    if expected_file_count is not None and verdict.get("file_count") != expected_file_count:
        errors.append("VERDICT_FILE_COUNT_MISMATCH")
    if isinstance(verdict.get("blocking_findings"), list) is False:
        errors.append("VERDICT_BLOCKING_LIST_INVALID")
    if not isinstance(verdict.get("nonce"), str) or len(verdict.get("nonce")) < 16:
        errors.append("VERDICT_NONCE_INVALID")
    elif seen_nonces and verdict.get("nonce") in seen_nonces:
        errors.append("VERDICT_REPLAY_DETECTED")
    decided = parse_iso(verdict.get("decided_at"))
    now_dt = now or datetime.now(timezone.utc)
    if decided is None:
        errors.append("VERDICT_TIMESTAMP_INVALID")
    else:
        if decided > now_dt + FUTURE_SKEW:
            errors.append("VERDICT_FROM_FUTURE")
        if now_dt - decided > MAX_VERDICT_AGE:
            errors.append("VERDICT_STALE")
    if not isinstance(verdict.get("command"), (str, list)):
        errors.append("VERDICT_COMMAND_INVALID")
    if not isinstance(verdict.get("model"), str) or not verdict.get("model"):
        errors.append("VERDICT_MODEL_MISSING")
    if not isinstance(verdict.get("session_id"), str) or not verdict.get("session_id"):
        errors.append("VERDICT_SESSION_MISSING")
    reviewers = trust_store.get("reviewers") if isinstance(trust_store, dict) else {}
    if not isinstance(reviewers, dict):
        reviewers = {}
    role_entry = None
    for key, entry in reviewers.items():
        if ROLE_ALIASES.get(key, key) == role and isinstance(entry, dict):
            role_entry = entry
            break
    if role_entry is None:
        errors.append("VERDICT_ROLE_NOT_IN_TRUST_STORE")
    else:
        if verdict.get("reviewer_principal") != role_entry.get("principal"):
            errors.append("VERDICT_PRINCIPAL_MISMATCH")
        if verdict.get("key_id") != role_entry.get("key_id"):
            errors.append("VERDICT_KEY_ID_MISMATCH")
        if verdict.get("key_thumbprint") != role_entry.get("key_thumbprint"):
            errors.append("VERDICT_KEY_THUMBPRINT_MISMATCH")
        algorithm = verdict.get("signature_algorithm")
        try:
            sig = base64.b64decode(str(verdict.get("signature_b64") or ""), validate=True)
        except Exception:
            sig = b""
            errors.append("VERDICT_SIGNATURE_BASE64_INVALID")
        payload = signed_payload(verdict)
        if not sig or not _verify_signature(
                str(role_entry.get("public_key_pem") or ""),
                str(algorithm or ""), payload, sig):
            errors.append("VERDICT_SIGNATURE_INVALID")
    expected_digest = canonical_digest(
        {k: v for k, v in verdict.items() if k not in ("signature_b64", "verdict_digest")}
    )
    if verdict.get("verdict_digest") not in (None, expected_digest):
        errors.append("VERDICT_DIGEST_MISMATCH")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "role": role,
        "verdict_digest": expected_digest,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def validate_review_bundle(
    r1_path: str | Path | dict,
    r2_path: str | Path | dict,
    *,
    trust_store_path: str | Path,
    pinned_trust_digest: str,
    subject_digest: str,
    expected_tree_digest: str | None = None,
    expected_file_count: int | None = None,
    expected_run_id: str | None = None,
    allow_reject: bool = False,
    require_protected_path: bool = True,
    seen_nonces: set[str] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    tpath = Path(trust_store_path)
    try:
        trust = load_json(tpath)
    except Exception as exc:
        return {"ok": False, "errors": [f"TRUST_STORE_UNREADABLE:{type(exc).__name__}"]}
    t_valid = validate_trust_store(
        trust, pinned_digest=pinned_trust_digest,
        require_protected_path=require_protected_path, trust_path=tpath,
    )
    errors = list(t_valid.get("errors", []))
    try:
        r1 = r1_path if isinstance(r1_path, dict) else load_json(r1_path)
    except Exception as exc:
        return {"ok": False, "errors": [f"REVIEW_R1_UNREADABLE:{type(exc).__name__}"],
                "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False}
    try:
        r2 = r2_path if isinstance(r2_path, dict) else load_json(r2_path)
    except Exception as exc:
        return {"ok": False, "errors": [f"REVIEW_R2_UNREADABLE:{type(exc).__name__}"],
                "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False}
    v1 = validate_verdict(
        r1, trust_store=trust, expected_role=ROLE_R1,
        subject_digest=subject_digest, expected_tree_digest=expected_tree_digest,
        expected_file_count=expected_file_count,
        expected_run_id=expected_run_id, allow_reject=allow_reject,
        seen_nonces=seen_nonces, now=now,
    )
    v2 = validate_verdict(
        r2, trust_store=trust, expected_role=ROLE_R2,
        subject_digest=subject_digest, expected_tree_digest=expected_tree_digest,
        expected_file_count=expected_file_count,
        expected_run_id=expected_run_id, allow_reject=allow_reject,
        seen_nonces=seen_nonces, now=now,
    )
    errors.extend(v1.get("errors", []))
    errors.extend(v2.get("errors", []))
    if isinstance(r1, dict) and isinstance(r2, dict):
        if r1.get("reviewer_principal") == r2.get("reviewer_principal"):
            errors.append("R1_R2_SAME_PRINCIPAL_IN_VERDICTS")
        if r1.get("key_thumbprint") == r2.get("key_thumbprint"):
            errors.append("R1_R2_SAME_KEY_IN_VERDICTS")
        if r1.get("nonce") == r2.get("nonce"):
            errors.append("R1_R2_SAME_NONCE")
    receipt = {
        "schema_version": 1,
        "kind": "AES_R23_FRESH_REVIEW_GATE",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "subject_digest": subject_digest,
        "r1": v1,
        "r2": v2,
        "trust_store": t_valid,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def _file_sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_protected_review_bundle(
    subject_digest: str,
    expected_file_count: int | None = None,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Load and verify the closure review only from protected ProgramData paths."""
    if not isinstance(subject_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", subject_digest):
        return {"ok": False, "errors": ["PROTECTED_REVIEW_SUBJECT_INVALID"],
                "run_id": None, "config": None, "review_gate": None,
                "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False}
    run_id = "r23-p0-" + subject_digest[:12]
    trust_path = CANONICAL_TRUST_STORE_PATH
    pin_path = CANONICAL_TRUST_PIN_PATH
    archive_dir = CANONICAL_REVIEW_ARCHIVE_ROOT / run_id
    gate_path = archive_dir / "gate-receipt.json"
    errors: list[str] = []
    try:
        pin = load_json(pin_path)
    except Exception:  # noqa: BLE001
        pin = {}
        errors.append("TRUST_PIN_UNREADABLE")
    if not isinstance(pin, dict) or pin.get("kind") != "AES_REVIEWER_TRUST_STORE_PIN":
        errors.append("TRUST_PIN_KIND_INVALID")
        pin = pin if isinstance(pin, dict) else {}
    if Path(str(pin.get("trust_store_path") or "")).resolve() != trust_path.resolve():
        errors.append("TRUST_PIN_PATH_MISMATCH")
    try:
        trust = load_json(trust_path)
    except Exception:  # noqa: BLE001
        trust = {}
        errors.append("TRUST_STORE_UNREADABLE")
    if trust_path.is_file():
        if pin.get("trust_store_sha256") != _file_sha256(trust_path):
            errors.append("TRUST_STORE_SHA256_PIN_MISMATCH")
    else:
        errors.append("TRUST_STORE_FILE_MISSING")
    if isinstance(trust, dict) and trust:
        if pin.get("trust_store_digest") != canonical_digest(trust):
            errors.append("TRUST_STORE_CANONICAL_PIN_MISMATCH")
        t_valid = validate_trust_store(
            trust, pinned_digest=str(pin.get("trust_store_digest") or ""),
            require_protected_path=False)
        errors.extend(t_valid.get("errors") or [])
    else:
        t_valid = {"ok": False, "errors": ["TRUST_STORE_INVALID"]}
    try:
        gate = load_json(gate_path)
    except Exception:  # noqa: BLE001
        gate = {}
        errors.append("REVIEW_ARCHIVE_GATE_RECEIPT_MISSING")
    if not isinstance(gate, dict) or not gate:
        gate = {}
    if gate.get("kind") != "AES_R23_P0_8_REVIEW_GATE":
        errors.append("REVIEW_GATE_KIND_INVALID")
    if gate.get("run_id") != run_id:
        errors.append("REVIEW_GATE_RUN_ID_MISMATCH")
    if (gate.get("ok") is not True or gate.get("status") != "ACCEPTED"
            or gate.get("exit_code") != 0):
        errors.append("REVIEW_GATE_NOT_ACCEPTED")
    if gate.get("expected_subject_digest") != subject_digest:
        errors.append("REVIEW_GATE_SUBJECT_MISMATCH")
    if expected_file_count is not None and gate.get("file_count") != expected_file_count:
        errors.append("REVIEW_GATE_FILE_COUNT_MISMATCH")
    roles = gate.get("roles") if isinstance(gate.get("roles"), list) else []
    by_role: dict[str, dict[str, Any]] = {}
    for row in roles:
        if isinstance(row, dict) and row.get("role") in ("R1", "R2"):
            role = str(row["role"])
            if role in by_role:
                errors.append(f"REVIEW_GATE_ROLE_DUPLICATE:{role}")
            by_role[role] = row
    if set(by_role) != {"R1", "R2"}:
        errors.append("REVIEW_GATE_ROLES_INCOMPLETE")
    acl_paths: list[str | Path] = [
        pin_path, trust_path, gate_path, archive_dir,
        CANONICAL_REVIEW_ARCHIVE_ROOT,
    ]
    rpaths: dict[str, str] = {}
    for role in ("R1", "R2"):
        gr = by_role.get(role) or {}
        if gr.get("decision") != "ACCEPT":
            errors.append(f"REVIEW_GATE_ROLE_NOT_ACCEPT:{role}")
        if gr.get("blockers"):
            errors.append(f"REVIEW_GATE_ROLE_BLOCKERS:{role}")
        ver = gr.get("verification") if isinstance(gr.get("verification"), dict) else {}
        if (ver.get("ok") is not True or ver.get("status") != "ACCEPT"
                or ver.get("decision") != "ACCEPT" or ver.get("exit_code") != 0):
            errors.append(f"REVIEW_GATE_ROLE_VERIFY_INVALID:{role}")
        arc = gr.get("archive") if isinstance(gr.get("archive"), dict) else {}
        arc_path = Path(str(arc.get("path") or "")).resolve() if arc.get("path") else None
        expected_arc = (archive_dir / role).resolve()
        if arc_path != expected_arc:
            errors.append(f"REVIEW_GATE_ARCHIVE_PATH_INVALID:{role}")
            continue
        vp = arc_path / "verdict.json"
        rp = arc_path / "runner-receipt.json"
        if not vp.is_file() or not rp.is_file():
            errors.append(f"REVIEW_GATE_ARCHIVE_FILES_MISSING:{role}")
            continue
        if _file_sha256(vp) != str(gr.get("verdict_sha256") or ""):
            errors.append(f"REVIEW_GATE_VERDICT_SHA_MISMATCH:{role}")
        exp_rr = str(gr.get("runner_receipt_sha256")
                     or ver.get("runner_receipt_sha256") or "")
        if not exp_rr or _file_sha256(rp) != exp_rr:
            errors.append(f"REVIEW_GATE_RUNNER_SHA_MISMATCH:{role}")
        rpaths[role] = str(vp)
        acl_paths.extend([arc_path, vp, rp])
    errors.extend(strict_protected_paths_errors(acl_paths))
    bundle = None
    if set(rpaths) == {"R1", "R2"}:
        bundle = validate_review_bundle(
            rpaths["R1"], rpaths["R2"],
            trust_store_path=trust_path,
            pinned_trust_digest=str(pin.get("trust_store_digest") or ""),
            subject_digest=subject_digest,
            expected_tree_digest=subject_digest,
            expected_file_count=expected_file_count,
            expected_run_id=run_id,
            require_protected_path=True,
            now=now,
        )
        if bundle.get("ok") is not True:
            errors.extend(bundle.get("errors") or ["REVIEW_BUNDLE_FAILED"])
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "run_id": run_id,
        "config": {
            "r1_path": rpaths.get("R1", ""),
            "r2_path": rpaths.get("R2", ""),
            "trust_store_path": str(trust_path),
            "pinned_trust_digest": str(pin.get("trust_store_digest") or ""),
            "run_id": run_id,
        },
        "review_gate": bundle,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def sign_verdict_with_key(verdict: dict[str, Any], *,
                          private_key_pem: str | bytes) -> dict[str, Any]:
    """Test/reviewer-side signer.  It never derives a key from Main trust."""
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, ed25519
    key = serialization.load_pem_private_key(
        private_key_pem.encode("utf-8") if isinstance(private_key_pem, str)
        else private_key_pem,
        password=None,
    )
    out = {k: v for k, v in verdict.items()
           if k not in ("signature_b64", "verdict_digest")}
    if isinstance(key, ed25519.Ed25519PrivateKey):
        out["signature_algorithm"] = "ED25519"
        data = signed_payload(out)
        sig = key.sign(data)
    elif isinstance(key, ec.EllipticCurvePrivateKey):
        out["signature_algorithm"] = "ECDSA-P256-SHA256"
        data = signed_payload(out)
        sig = key.sign(data, ec.ECDSA(hashes.SHA256()))
    else:
        raise ValueError("unsupported reviewer key type")
    out["signature_b64"] = base64.b64encode(sig).decode("ascii")
    return seal_verdict(out)


__all__ = [
    "REQUIRED_VERDICT_FIELDS",
    "ROLE_R1",
    "ROLE_R2",
    "TRUST_KIND",
    "VERDICT_KIND",
    "acl_receipt",
    "canonical_digest",
    "canonical_json",
    "path_main_writable",
    "public_key_thumbprint",
    "seal_verdict",
    "sign_verdict_with_key",
    "signed_payload",
    "validate_review_bundle",
    "validate_trust_store",
    "validate_verdict",
]
