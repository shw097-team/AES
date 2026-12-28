#!/usr/bin/env python3
"""Fail-closed verifier for one protected review-gate role result.

This file is deployed inside the protected gate directory and is invoked by
``run_review_gate.ps1``.  It deliberately imports only the standard library
and ``cryptography``; it must never import code from the Main-writable
candidate workspace.

Exit codes:
  0  cryptographically valid ACCEPT
  3  cryptographically valid REJECT
  4  missing, malformed, tampered or otherwise invalid
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

CLAIM = "TEST_ENV_ONLY"
TRUST_KIND = "AES_REVIEWER_TRUST_STORE_V1"
VERDICT_KIND = "AES_FRESH_REVIEW_VERDICT_V1"
ROLE_ALIASES = {
    "R1": "R1_STRUCTURAL",
    "R1_STRUCTURAL": "R1_STRUCTURAL",
    "R2": "R2_ADVERSARIAL",
    "R2_ADVERSARIAL": "R2_ADVERSARIAL",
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
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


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


def public_key_thumbprint(pem: str) -> str:
    from cryptography.hazmat.primitives import serialization
    pub = serialization.load_pem_public_key(pem.encode("utf-8"))
    der = pub.public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return hashlib.sha256(der).hexdigest()


def signed_payload(verdict: dict[str, Any]) -> bytes:
    body = {k: v for k, v in verdict.items()
            if k not in ("signature_b64", "verdict_digest")}
    return canonical_json(body).encode("utf-8")


def verify_signature(public_key_pem: str, algorithm: str,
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


def validate_trust(trust: Any, pin: Any, trust_path: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    by_role: dict[str, Any] = {}
    if not isinstance(trust, dict) or trust.get("kind") != TRUST_KIND:
        return ["TRUST_STORE_KIND_INVALID"], {}
    if not trust_path.is_file():
        return ["TRUST_STORE_FILE_MISSING"], {}
    trust_sha = sha_file(trust_path)
    if not isinstance(pin, dict):
        return ["TRUST_PIN_INVALID"], {}
    if pin.get("trust_store_digest") != canonical_digest(trust):
        errors.append("TRUST_PIN_DIGEST_MISMATCH")
    if pin.get("trust_store_sha256") != trust_sha:
        errors.append("TRUST_PIN_SHA_MISMATCH")
    reviewers = trust.get("reviewers")
    if not isinstance(reviewers, dict):
        return errors + ["TRUST_STORE_REVIEWERS_INVALID"], {}
    for key, entry in reviewers.items():
        role = ROLE_ALIASES.get(key, key)
        if role not in ("R1_STRUCTURAL", "R2_ADVERSARIAL"):
            errors.append(f"TRUST_STORE_ROLE_INVALID:{key}")
            continue
        if role in by_role:
            errors.append(f"TRUST_STORE_ROLE_DUPLICATE:{role}")
        if not isinstance(entry, dict):
            errors.append(f"TRUST_STORE_ENTRY_INVALID:{key}")
            continue
        by_role[role] = entry
    if set(by_role) != {"R1_STRUCTURAL", "R2_ADVERSARIAL"}:
        errors.append("TRUST_STORE_NEEDS_R1_AND_R2")
    else:
        r1, r2 = by_role["R1_STRUCTURAL"], by_role["R2_ADVERSARIAL"]
        if r1.get("principal") == r2.get("principal"):
            errors.append("R1_R2_SAME_PRINCIPAL")
        if r1.get("key_thumbprint") == r2.get("key_thumbprint"):
            errors.append("R1_R2_SAME_KEY")
        if r1.get("key_id") == r2.get("key_id"):
            errors.append("R1_R2_SAME_KEY_ID")
    for role, entry in by_role.items():
        if entry.get("revoked") is True:
            errors.append(f"REVIEWER_REVOKED:{role}")
        pem = entry.get("public_key_pem")
        if not isinstance(pem, str) or not pem.strip():
            errors.append(f"REVIEWER_PUBLIC_KEY_MISSING:{role}")
        else:
            try:
                if public_key_thumbprint(pem) != entry.get("key_thumbprint"):
                    errors.append(f"REVIEWER_THUMBPRINT_MISMATCH:{role}")
            except Exception:
                errors.append(f"REVIEWER_PUBLIC_KEY_INVALID:{role}")
        if entry.get("non_exportable_os_key") is not True:
            errors.append(f"REVIEWER_OS_NONEXPORTABLE_KEY_UNVERIFIED:{role}")
        if entry.get("os_principal_verified") is not True:
            errors.append(f"REVIEWER_OS_PRINCIPAL_UNVERIFIED:{role}")
    return sorted(set(errors)), by_role


def verify_role(
    *, role: str, run_id: str, verdict_path: Path, runner_path: Path,
    trust_store_path: Path, trust_pin_path: Path, subject_digest: str,
    file_count: int, expected_codex_exe: str, expected_codex_sha256: str,
    now: datetime | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    expected_role = ROLE_ALIASES.get(role)
    if expected_role not in ("R1_STRUCTURAL", "R2_ADVERSARIAL"):
        return {"ok": False, "status": "INVALID", "exit_code": 4,
                "errors": ["ROLE_ARGUMENT_INVALID"], "claim_ceiling": CLAIM,
                "host_authenticity_verified": False}
    if not verdict_path.is_file():
        errors.append("VERDICT_FILE_MISSING")
        verdict = None
    else:
        try:
            verdict = load_json(verdict_path)
        except Exception:
            verdict = None
            errors.append("VERDICT_JSON_INVALID")
    if not runner_path.is_file():
        errors.append("RUNNER_RECEIPT_MISSING")
        runner = None
    else:
        try:
            runner = load_json(runner_path)
        except Exception:
            runner = None
            errors.append("RUNNER_RECEIPT_JSON_INVALID")
    try:
        trust = load_json(trust_store_path)
        pin = load_json(trust_pin_path)
    except Exception:
        trust, pin = None, None
        errors.append("TRUST_STORE_UNREADABLE")
    t_errors, by_role = validate_trust(trust, pin, trust_store_path)
    errors.extend(t_errors)
    role_entry = by_role.get(expected_role) if isinstance(by_role, dict) else None
    if not isinstance(role_entry, dict):
        errors.append("ROLE_TRUST_ENTRY_MISSING")
        role_entry = {}

    decision = None
    blockers: list[str] = []
    verdict_sha = sha_file(verdict_path) if verdict_path.is_file() else None
    runner_sha = sha_file(runner_path) if runner_path.is_file() else None
    if isinstance(verdict, dict):
        for key in REQUIRED_VERDICT_FIELDS:
            if key not in verdict:
                errors.append(f"VERDICT_FIELD_MISSING:{key}")
        if verdict.get("kind") != VERDICT_KIND:
            errors.append("VERDICT_KIND_INVALID")
        if verdict.get("schema_version") != 1:
            errors.append("VERDICT_SCHEMA_INVALID")
        role_value = ROLE_ALIASES.get(str(verdict.get("reviewer_role")),
                                      verdict.get("reviewer_role"))
        if role_value != expected_role:
            errors.append("VERDICT_ROLE_MISMATCH")
        if verdict.get("requested_run_id") != run_id:
            errors.append("VERDICT_RUN_ID_MISMATCH")
        if verdict.get("subject_digest") != subject_digest:
            errors.append("VERDICT_SUBJECT_MISMATCH")
        if verdict.get("tree_digest") != subject_digest:
            errors.append("VERDICT_TREE_DIGEST_MISMATCH")
        if verdict.get("file_count") != file_count:
            errors.append("VERDICT_FILE_COUNT_MISMATCH")
        decision = str(verdict.get("verdict") or "")
        if decision not in ("ACCEPT", "REJECT"):
            errors.append("VERDICT_DECISION_INVALID")
        bf = verdict.get("blocking_findings")
        if not isinstance(bf, list):
            errors.append("VERDICT_BLOCKERS_NOT_LIST")
            bf = []
        blockers = [str(x) for x in bf]
        if decision == "ACCEPT" and blockers:
            errors.append("ACCEPT_WITH_BLOCKING_FINDINGS")
        if verdict.get("blocker_count") not in (None, len(blockers)):
            errors.append("VERDICT_BLOCKER_COUNT_MISMATCH")
        if verdict.get("read_only") is not True:
            errors.append("VERDICT_READ_ONLY_NOT_TRUE")
        if verdict.get("no_repair") is not True:
            errors.append("VERDICT_NO_REPAIR_NOT_TRUE")
        if verdict.get("fresh_context") is not True:
            errors.append("VERDICT_FRESH_CONTEXT_NOT_TRUE")
        if verdict.get("exit_code") != 0:
            errors.append("VERDICT_EXIT_NONZERO")
        cmd = verdict.get("command")
        cmd_text = " ".join(cmd) if isinstance(cmd, list) else str(cmd or "")
        if "read-only" not in cmd_text and "readonly" not in cmd_text.lower():
            errors.append("VERDICT_SANDBOX_READ_ONLY_MISSING")
        if isinstance(cmd, list) and cmd:
            if Path(str(cmd[0])).resolve() != Path(expected_codex_exe).resolve():
                errors.append("VERDICT_CODEX_EXE_MISMATCH")
        else:
            errors.append("VERDICT_COMMAND_NOT_LIST")
        if verdict.get("reviewer_principal") != role_entry.get("principal"):
            errors.append("VERDICT_PRINCIPAL_MISMATCH")
        if verdict.get("key_id") != role_entry.get("key_id"):
            errors.append("VERDICT_KEY_ID_MISMATCH")
        if verdict.get("key_thumbprint") != role_entry.get("key_thumbprint"):
            errors.append("VERDICT_KEY_THUMBPRINT_MISMATCH")
        if not isinstance(verdict.get("nonce"), str) or len(verdict.get("nonce") or "") < 16:
            errors.append("VERDICT_NONCE_INVALID")
        decided = parse_iso(verdict.get("decided_at"))
        now_dt = now or datetime.now(timezone.utc)
        if decided is None:
            errors.append("VERDICT_TIMESTAMP_INVALID")
        else:
            if decided > now_dt + FUTURE_SKEW:
                errors.append("VERDICT_FROM_FUTURE")
            if now_dt - decided > MAX_VERDICT_AGE:
                errors.append("VERDICT_STALE")
        if not isinstance(verdict.get("model"), str) or not verdict.get("model"):
            errors.append("VERDICT_MODEL_MISSING")
        if not isinstance(verdict.get("session_id"), str) or not verdict.get("session_id"):
            errors.append("VERDICT_SESSION_MISSING")
        algorithm = str(verdict.get("signature_algorithm") or "")
        try:
            sig = base64.b64decode(str(verdict.get("signature_b64") or ""),
                                   validate=True)
        except Exception:
            sig = b""
            errors.append("VERDICT_SIGNATURE_BASE64_INVALID")
        if not sig or not verify_signature(
                str(role_entry.get("public_key_pem") or ""), algorithm,
                signed_payload(verdict), sig):
            errors.append("VERDICT_SIGNATURE_INVALID")
        expected_digest = canonical_digest(
            {k: v for k, v in verdict.items()
             if k not in ("signature_b64", "verdict_digest")})
        if verdict.get("verdict_digest") not in (None, expected_digest):
            errors.append("VERDICT_DIGEST_MISMATCH")

    runtime: dict[str, Any] = {}
    if isinstance(runner, dict):
        if runner.get("kind") != "AES_REVIEWER_RUNNER_RECEIPT":
            errors.append("RUNNER_RECEIPT_KIND_INVALID")
        if runner.get("run_id") != run_id:
            errors.append("RUNNER_RUN_ID_MISMATCH")
        if runner.get("role") != role:
            errors.append("RUNNER_ROLE_MISMATCH")
        if runner.get("subject_digest") != subject_digest:
            errors.append("RUNNER_SUBJECT_MISMATCH")
        if runner.get("file_count") != file_count:
            errors.append("RUNNER_FILE_COUNT_MISMATCH")
        if runner.get("verdict_sha256") != verdict_sha:
            errors.append("RUNNER_VERDICT_SHA_MISMATCH")
        if isinstance(verdict, dict) and runner.get("verdict_decision") != verdict.get("verdict"):
            errors.append("RUNNER_DECISION_MISMATCH")
        if isinstance(verdict, dict) and sorted(runner.get("blocking_findings") or []) != sorted(blockers):
            errors.append("RUNNER_BLOCKERS_MISMATCH")
        review = runner.get("review") if isinstance(runner.get("review"), dict) else {}
        if review.get("exit_code") != 0:
            errors.append("RUNNER_REVIEW_EXIT_NONZERO")
        probe = runner.get("write_probe") if isinstance(runner.get("write_probe"), dict) else {}
        if probe.get("denied") is not True:
            errors.append("RUNNER_WRITE_PROBE_NOT_DENIED")
        rollout = runner.get("rollout") if isinstance(runner.get("rollout"), dict) else {}
        if rollout.get("found") is False or not rollout:
            errors.append("RUNNER_ROLLOUT_MISSING")
        runtime = runner.get("runtime") if isinstance(runner.get("runtime"), dict) else {}
        if runtime.get("runtime_kind") != "APPX_CODEX_EXE":
            errors.append("RUNNER_RUNTIME_NOT_APPX_CODEX")
        if runtime.get("codex_exe") != expected_codex_exe:
            errors.append("RUNNER_CODEX_EXE_MISMATCH")
        if runtime.get("codex_exe_sha256") != expected_codex_sha256:
            errors.append("RUNNER_CODEX_SHA_MISMATCH")
    if expected_codex_exe and Path(expected_codex_exe).is_file():
        if sha_file(Path(expected_codex_exe)) != expected_codex_sha256:
            errors.append("EXPECTED_CODEX_LIVE_SHA_MISMATCH")
        exe_resolved = str(Path(expected_codex_exe).resolve()).casefold()
        user_home = str(Path.home().resolve()).casefold()
        if exe_resolved.startswith(user_home):
            errors.append("CODEX_EXE_IN_MAIN_PROFILE")
    else:
        errors.append("EXPECTED_CODEX_MISSING")
    if expected_codex_sha256 and len(expected_codex_sha256) != 64:
        errors.append("EXPECTED_CODEX_SHA_INVALID")

    errors = sorted(set(errors))
    if errors:
        status, exit_code = "INVALID", 4
    elif decision == "ACCEPT":
        status, exit_code = "ACCEPT", 0
    else:
        status, exit_code = "REJECT", 3
    return {
        "schema_version": 1,
        "kind": "AES_REVIEW_GATE_ROLE_VERIFICATION",
        "role": role,
        "run_id": run_id,
        "ok": status == "ACCEPT",
        "status": status,
        "exit_code": exit_code,
        "errors": errors,
        "decision": decision,
        "blockers": blockers,
        "verdict_path": verdict_path.as_posix(),
        "verdict_sha256": verdict_sha,
        "runner_receipt_path": runner_path.as_posix(),
        "runner_receipt_sha256": runner_sha,
        "subject_digest": subject_digest,
        "file_count": file_count,
        "expected_codex_exe": expected_codex_exe,
        "expected_codex_sha256": expected_codex_sha256,
        "observed_runtime": runtime,
        "claim_ceiling": CLAIM,
        "host_authenticity_verified": False,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", choices=["R1", "R2"], required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--verdict", required=True)
    ap.add_argument("--runner-receipt", required=True)
    ap.add_argument("--trust-store", required=True)
    ap.add_argument("--trust-pin", required=True)
    ap.add_argument("--subject-digest", required=True)
    ap.add_argument("--file-count", type=int, required=True)
    ap.add_argument("--expected-codex-exe", required=True)
    ap.add_argument("--expected-codex-sha256", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    res = verify_role(
        role=args.role, run_id=args.run_id,
        verdict_path=Path(args.verdict),
        runner_path=Path(args.runner_receipt),
        trust_store_path=Path(args.trust_store),
        trust_pin_path=Path(args.trust_pin),
        subject_digest=args.subject_digest,
        file_count=args.file_count,
        expected_codex_exe=args.expected_codex_exe,
        expected_codex_sha256=args.expected_codex_sha256,
    )
    text = json.dumps(res, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(out.suffix + f".tmp-{os.getpid()}")
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, out)
    print(text, end="")
    return int(res["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
