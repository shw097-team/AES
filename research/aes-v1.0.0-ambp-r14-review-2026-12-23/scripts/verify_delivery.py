#!/usr/bin/env python3
"""Fail-closed verification of delivery manifest, SHA256SUMS, secret scan and remote readback.

Writes delivery/readback-verification.json (dynamic local receipt, excluded from manifest).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = ROOT / "delivery"
DYNAMIC = {"delivery/delivery-manifest.json", "delivery/SHA256SUMS.txt",
           "delivery/remote-readback.json", "delivery/readback-verification.json"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def main() -> int:
    findings = []
    manifest_path = DELIVERY / "delivery-manifest.json"
    sums_path = DELIVERY / "SHA256SUMS.txt"
    scan_path = DELIVERY / "secret-scan.json"
    readback_path = DELIVERY / "remote-readback.json"
    manifest = load(manifest_path, {}) or {}
    if not manifest_path.is_file():
        findings.append("delivery-manifest.json missing")
    files = manifest.get("files", [])
    by_path = {f.get("path"): f for f in files}
    for f in files:
        p = ROOT / f.get("path", "")
        if not p.is_file():
            findings.append("manifest file missing: " + str(f.get("path")))
            continue
        if p.stat().st_size != f.get("bytes"):
            findings.append("manifest size mismatch: " + f["path"])
        if sha(p) != f.get("sha256"):
            findings.append("manifest sha mismatch: " + f["path"])
    actual = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
                    if p.is_file() and "__pycache__" not in p.parts
                    and p.relative_to(ROOT).as_posix() not in DYNAMIC)
    if sorted(by_path) != actual:
        findings.append(f"manifest unlisted/missing: listed={len(by_path)} actual={len(actual)}")
    if manifest.get("file_count") != len(files):
        findings.append("manifest file_count mismatch")
    if manifest.get("total_bytes") != sum(int(f.get("bytes", 0)) for f in files):
        findings.append("manifest total_bytes mismatch")
    # SHA256SUMS
    if not sums_path.is_file():
        findings.append("SHA256SUMS.txt missing")
    else:
        seen = set()
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            parts = line.split("  ", 1)
            if len(parts) != 2:
                findings.append("malformed SHA256SUMS line")
                continue
            digest, rel = parts
            if rel in DYNAMIC:
                continue
            seen.add(rel)
            p = ROOT / rel
            if not p.is_file():
                findings.append("SHA256SUMS path missing: " + rel)
            elif sha(p) != digest:
                findings.append("SHA256SUMS sha mismatch: " + rel)
        for rel in actual:
            if rel not in seen and rel not in ("delivery/SHA256SUMS.txt",):
                findings.append("SHA256SUMS missing actual file: " + rel)
    # Secret scan receipt must exist, be ok, and carry scanner metadata.
    scan = load(scan_path, {}) or {}
    if not scan_path.is_file():
        findings.append("secret-scan.json missing")
    elif not (scan.get("ok") is True and scan.get("token_in_artifact") is False and not scan.get("findings")):
        findings.append("secret scan not ok")
    if not scan.get("scanner_version") or not scan.get("patterns") or not scan.get("receipt_sha256_inputs"):
        findings.append("secret scan receipts/metadata incomplete")
    # Remote readback receipt
    readback = load(readback_path, {}) or {}
    if not readback_path.is_file():
        findings.append("remote-readback.json missing")
    else:
        if readback.get("branch_head_matches") is not True:
            findings.append("readback branch_head_matches is not true")
        if readback.get("tree_has_package_root") is not True:
            findings.append("readback tree_has_package_root is not true")
        if readback.get("secret_scan_ok") is not True:
            findings.append("readback secret_scan_ok is not true")
        bundle = load(ROOT / "deliverable/AMBP/bundle/bundle.json", {}) or {}
        if readback.get("bundle_digest") != bundle.get("bundle_digest"):
            findings.append("readback bundle_digest mismatch")
        if int(readback.get("remote_files_under_package", 0)) <= 0:
            findings.append("readback remote files <= 0")
        if not (readback.get("remote_commit_matches_local_package") is True
                and readback.get("branch_head_matches") is True
                and readback.get("commit") == readback.get("remote_branch_sha")):
            findings.append("readback remote_commit_matches_local_package missing/false")
    status = "PASS" if not findings else "FAIL_CLOSED"
    obj = {
        "schema_version": 1, "kind": "AES_V1_AMBP_DELIVERY_VERIFICATION_R14",
        "generated_at": datetime.now(timezone.utc).isoformat(), "status": status,
        "ok": not findings, "findings": findings,
        "manifest_file_count": len(files), "manifest_total_bytes": manifest.get("total_bytes"),
        "bundle_digest": (load(ROOT / "deliverable/AMBP/bundle/bundle.json", {}) or {}).get("bundle_digest"),
        "readback_branch": readback.get("branch"), "readback_commit": readback.get("commit"),
        "boundary": "TEST_ENV_ONLY; verification of local package and remote readback receipt, not host attestation",
        "note": "dynamic readback files are excluded from manifest/SHA256SUMS by design; remote-readback.json is self-referential, final verification is this local receipt",
    }
    DELIVERY.mkdir(parents=True, exist_ok=True)
    (DELIVERY / "readback-verification.json").write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    return 0 if not findings else 2


if __name__ == "__main__":
    raise SystemExit(main())
