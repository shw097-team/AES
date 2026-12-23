#!/usr/bin/env python3
"""Refresh final security/audit/manifest evidence for AES v1.0.0 r14."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
RESEARCH = WS / "research/aes-v1.0.0-fullstack-construction-2026-12-23"
sys.path.insert(0, str(AES / "src"))

from aes import evidence, full_scope, v1_audit  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main() -> int:
    env = dict(os.environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "PYTHONPATH": str(AES / "src")})
    subprocess.run(
        [sys.executable, "-B", str(AES / "scripts/secret_scan.py"),
         "--out", "evidence/v1/security/secret-scan.json"],
        cwd=str(AES), env=env, check=True)
    summary = v1_audit.run_audits(AES)
    if not summary.get("ok"):
        raise SystemExit(f"audits failed: {summary.get('blocking_findings')}")
    neg = v1_audit.checker_negative_tests(AES)
    if not neg.get("ok"):
        raise SystemExit("checker negative tests failed")
    subj, _ = full_scope._subject_from_root(AES)
    plan_digest = sha(AES / "AMBP/sources.json")
    oracle = json.loads((AES / "AMBP/full_scope/oracle-lock.json").read_text(encoding="utf-8"))
    gate = v1_audit.final_gate(
        AES, subject_digest=subj, plan_digest=plan_digest,
        oracle_digest=full_scope.oracle_digest(oracle))
    write_json(AES / "evidence/v1/audits/final-gate.json", gate)
    if not gate.get("ok"):
        raise SystemExit(f"final gate failed: {gate.get('blocking_findings')}")
    exclude = [
        "DELIVERY-MANIFEST.json",
        "evidence/v1/delivery/remote-readback.json",
        "evidence/v1/delivery/manifest-verify.json",
        "evidence/v1/delivery/delivery-verification.json",
    ]
    built = evidence.build_manifest(AES, AES / "DELIVERY-MANIFEST.json", exclude=exclude)
    verified = evidence.verify_manifest(AES / "DELIVERY-MANIFEST.json", AES)
    write_json(AES / "evidence/v1/delivery/manifest-verify.json", {
        "schema_version": 1,
        "kind": "AES_V1_MANIFEST_VERIFY",
        "ok": bool(verified.get("ok")),
        "files_verified": verified.get("files_verified"),
        "manifest_sha256": sha(AES / "DELIVERY-MANIFEST.json"),
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    if not verified.get("ok"):
        raise SystemExit(f"manifest verification failed: {verified}")
    subprocess.run(
        [sys.executable, "-B", str(RESEARCH / "build_anchor_v1.py")],
        cwd=str(AES), env=env, check=True)
    print(json.dumps({
        "ok": True,
        "subject_digest": subj,
        "audits_ok": summary.get("ok"),
        "final_gate": gate.get("status"),
        "files_verified": verified.get("files_verified"),
        "manifest_sha256": sha(AES / "DELIVERY-MANIFEST.json"),
        "secret_scan_files": json.loads(
            (AES / "evidence/v1/security/secret-scan.json").read_text(encoding="utf-8")
        ).get("files_scanned"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
