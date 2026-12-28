#!/usr/bin/env python3
"""Validate two real reviewer CNG public keys and build the protected trust store."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

AES_SRC_DEFAULT = Path(__file__).resolve().parents[1] / "src"


def _load_review_gate(aes_src: str):
    sys.path.insert(0, str(Path(aes_src).resolve()))
    from aes.r23 import review_gate  # noqa: E402
    return review_gate


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-root", default=r"C:\ProgramData\AES\review-output")
    ap.add_argument("--trust-out", required=True)
    ap.add_argument("--pin-out", required=True)
    ap.add_argument("--receipt-out", required=True)
    ap.add_argument("--domain", required=True)
    ap.add_argument("--r1-sid", required=True)
    ap.add_argument("--r2-sid", required=True)
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--aes-src", default=str(AES_SRC_DEFAULT),
                    help="path to the AES runtime src directory (auto-detected by bootstrap)")
    args = ap.parse_args()
    review_gate = _load_review_gate(args.aes_src)
    out_root = Path(args.output_root)
    entries = {}
    receipts = {}
    role_map = [("R1", "R1_STRUCTURAL", "AESReviewerR1", args.r1_sid),
                ("R2", "R2_ADVERSARIAL", "AESReviewerR2", args.r2_sid)]
    for tag, role, account, sid in role_map:
        p = out_root / tag / "public-key.json"
        if not p.is_file():
            raise SystemExit(f"PUBLIC_KEY_MISSING:{tag}:{p}")
        doc = load(p)
        errors = []
        if doc.get("kind") != "AES_REVIEWER_CNG_PUBLIC_KEY":
            errors.append("KIND")
        if doc.get("role") != tag:
            errors.append("ROLE")
        if doc.get("account") != account:
            errors.append("ACCOUNT")
        if doc.get("os_sid") != sid or doc.get("os_identity") != f"{args.domain}\\{account}":
            errors.append("OS_IDENTITY")
        if doc.get("non_exportable") is not True or doc.get("export_policy") != "None":
            errors.append("NON_EXPORTABLE")
        if doc.get("private_export_denied") is not True:
            errors.append("PRIVATE_EXPORT_NOT_DENIED")
        pem = str(doc.get("public_key_pem") or "")
        thumb = review_gate.public_key_thumbprint(pem)
        if thumb != doc.get("key_thumbprint") or thumb != doc.get("spki_sha256"):
            errors.append("THUMBPRINT")
        chal = str(doc.get("test_challenge") or "").encode("utf-8")
        if hashlib.sha256(chal).hexdigest() != doc.get("test_challenge_sha256"):
            errors.append("CHALLENGE_HASH")
        try:
            sig = base64.b64decode(doc.get("test_signature_b64") or "", validate=True)
            alg = str(doc.get("test_signature_algorithm") or "")
            sig_ok = review_gate._verify_signature(pem, alg, chal, sig)
        except Exception:
            sig_ok = False
        if not sig_ok:
            errors.append("TEST_SIGNATURE")
        if errors:
            raise SystemExit(f"PUBLIC_KEY_INVALID:{tag}:{errors}")
        entries[role] = {
            "role": role,
            "principal": account,
            "os_identity": f"{args.domain}\\{account}",
            "os_sid": sid,
            "key_id": f"{account}-r23-20261227",
            "key_thumbprint": thumb,
            "public_key_pem": pem,
            "key_provider": doc.get("key_provider"),
            "key_name": doc.get("key_name"),
            "algorithm": "ECDSA-P256-SHA256",
            "non_exportable_os_key": True,
            "os_principal_verified": True,
            "revoked": False,
        }
        receipts[tag] = {
            "public_key_ref": p.as_posix(),
            "public_key_sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
            "thumbprint": thumb,
            "test_signature_verified": True,
            "private_export_denied": True,
            "os_sid": sid,
            "key_name": doc.get("key_name"),
        }
    if entries["R1_STRUCTURAL"]["os_sid"] == entries["R2_ADVERSARIAL"]["os_sid"]:
        raise SystemExit("R1_R2_SAME_OS_SID")
    if entries["R1_STRUCTURAL"]["key_thumbprint"] == entries["R2_ADVERSARIAL"]["key_thumbprint"]:
        raise SystemExit("R1_R2_SAME_KEY")
    trust_path = Path(args.trust_out)
    pin_path = Path(args.pin_out)
    if args.verify_only:
        if not trust_path.is_file() or not pin_path.is_file():
            raise SystemExit("TRUST_STORE_OR_PIN_MISSING")
        existing = load(trust_path)
        pin = load(pin_path)
        actual_digest = review_gate.canonical_digest(existing)
        actual_sha = hashlib.sha256(trust_path.read_bytes()).hexdigest()
        errs = []
        if existing.get("kind") != review_gate.TRUST_KIND:
            errs.append("TRUST_STORE_KIND")
        if pin.get("trust_store_digest") != actual_digest:
            errs.append("TRUST_STORE_PIN_DIGEST_MISMATCH")
        if pin.get("trust_store_sha256") != actual_sha:
            errs.append("TRUST_STORE_PIN_SHA_MISMATCH")
        reviews = existing.get("reviewers") or {}
        for role, entry in entries.items():
            got = reviews.get(role) or {}
            for field in ("role", "principal", "os_identity", "os_sid", "key_id",
                          "key_thumbprint", "public_key_pem", "key_provider",
                          "key_name", "non_exportable_os_key",
                          "os_principal_verified", "revoked"):
                if got.get(field) != entry.get(field):
                    errs.append(f"TRUST_ENTRY_MISMATCH:{role}:{field}")
        if errs:
            raise SystemExit("TRUST_STORE_VERIFY_FAILED:" + ",".join(errs))
        receipt = {
            "schema_version": 1,
            "kind": "AES_REVIEWER_TRUST_STORE_BUILD_RECEIPT",
            "created_at": utcnow(),
            "verify_only": True,
            "trust_store_path": str(trust_path),
            "trust_store_digest": actual_digest,
            "trust_store_sha256": actual_sha,
            "pin_path": str(pin_path),
            "reviewers": receipts,
            "keys_are_distinct": True,
            "principals_are_distinct": True,
            "claim_ceiling": "TEST_ENV_ONLY",
            "host_authenticity_verified": False,
        }
        write(Path(args.receipt_out), receipt)
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
        return 0
    trust = {
        "schema_version": 1,
        "kind": review_gate.TRUST_KIND,
        "created_at": utcnow(),
        "reviewers": entries,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(trust_path, trust)
    trust_digest = review_gate.canonical_digest(trust)
    trust_sha = hashlib.sha256(trust_path.read_bytes()).hexdigest()
    pin = {
        "schema_version": 1,
        "kind": "AES_REVIEWER_TRUST_STORE_PIN",
        "created_at": utcnow(),
        "trust_store_path": str(trust_path),
        "trust_store_digest": trust_digest,
        "trust_store_sha256": trust_sha,
        "reviewer_roles": ["R1_STRUCTURAL", "R2_ADVERSARIAL"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(pin_path, pin)
    receipt = {
        "schema_version": 1,
        "kind": "AES_REVIEWER_TRUST_STORE_BUILD_RECEIPT",
        "created_at": utcnow(),
        "verify_only": False,
        "trust_store_path": str(trust_path),
        "trust_store_digest": trust_digest,
        "trust_store_sha256": trust_sha,
        "pin_path": str(Path(args.pin_out)),
        "reviewers": receipts,
        "keys_are_distinct": True,
        "principals_are_distinct": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(Path(args.receipt_out), receipt)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
