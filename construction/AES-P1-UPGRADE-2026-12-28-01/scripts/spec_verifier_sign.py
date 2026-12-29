"""Second-seat independent spec verifier receipt signer (TEST_ENV_ONLY).

Run BY the read-only second seat (Claude Code via OpenCode Go ->
deepseek-v4.1-flash).  It turns the verifier's own ACCEPT/REJECT decision into
a signed receipt bound to the current AMBP r23 subject digests + v3 standard
fingerprint, and writes it directly under AMBP/r23/review/.

The ephemeral Ed25519 private key is generated in memory, used once, and is
never written or printed.  The public key + digest pin are written next to the
receipt so the local Gate A validator (ambp_r23.validate_package) can load the
pinned key fail-closed.  This is an unsigned external/different-harness
attestation (label: 未簽章外審/異 harness 複核), not host attestation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
sys.path.insert(0, str(AES / "src"))

from aes.r23 import ambp_r23, signing, trust_anchors  # noqa: E402

CHECK_IDS = (
    "INTENT_VERBATIM", "DENOMINATOR_FROZEN", "PLACEMENT_COMPLETE",
    "AC_EXECUTABLE", "POLICY_RULES_DEDICATED", "NEGATIVE_FIXTURES_KILLED",
    "BOOTSTRAP_MANDATORY_OK", "TRANSITIONS_SAFE",
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verdict", required=True, choices=["ACCEPT", "REJECT"])
    ap.add_argument("--principal", default="seat2-claude-code-deepseek-v4.1-flash")
    ap.add_argument("--key-id", default="seat2-ephemeral-ed25519-1")
    ap.add_argument("--all-checks-ok", action="store_true")
    ap.add_argument("--checks", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--verifier-role", default="INDEPENDENT_SPEC_VERIFIER")
    args = ap.parse_args()

    structural = ambp_r23.validate_package(AES)
    if not structural.get("structural_ok"):
        print(json.dumps({"ok": False, "error": "STRUCTURAL_NOT_OK",
                          "structural_errors": structural.get("structural_errors")},
                         ensure_ascii=False))
        return 2
    pkg = ambp_r23.load_package(AES)
    manifest = pkg["manifest"]
    denom = pkg["denominator"]
    std = manifest.get("standard") or {}

    parsed = {}
    for item in (args.checks.split(",") if args.checks else []):
        if "=" in item:
            k, v = item.split("=", 1)
            parsed[k.strip()] = v.strip().lower() in ("ok", "true", "1", "pass")
    if args.all_checks_ok:
        parsed.update({cid: True for cid in CHECK_IDS})
    checks = []
    for cid in CHECK_IDS:
        ok = bool(parsed.get(cid, False))
        checks.append({"check_id": cid, "ok": ok,
                       "errors": [] if ok else ["NOT_VERIFIED_OK"]})
    if args.verdict == "ACCEPT" and not all(c["ok"] for c in checks):
        print(json.dumps({"ok": False,
                          "error": "ACCEPT_REQUIRES_ALL_EIGHT_CHECKS_OK"},
                         ensure_ascii=False))
        return 3

    priv, pub = signing.generate_keypair_pem()
    body = {
        "schema_version": 1,
        "kind": "AES_AMBP_R23_SPEC_VERIFIER_RECEIPT",
        "label": "未簽章外審/異 harness 複核",
        "verdict": args.verdict,
        "standard_ref": std.get("ref"),
        "standard_sha256": std.get("sha256"),
        "subject": {
            "payload_subject_digest": manifest.get("payload_subject_digest"),
            "manifest_digest": manifest.get("manifest_digest"),
            "denominator_digest": denom.get("denominator_digest"),
        },
        "verifiers": [{
            "principal": args.principal,
            "role": args.verifier_role,
            "read_only": True,
            "fresh_for_subject": True,
            "key_id": args.key_id,
            "nonce": secrets.token_hex(16),
            "harness": "Claude Code 2.1.314 (second seat, isolated config)",
            "provider": "OpenCode Go anthropic endpoint",
            "model": "deepseek-v4.1-flash",
            "canonical_model": "deepseek/deepseek-v4.1-flash-1214",
            "tool_mode": "Read/Glob/Grep + Bash read-only CLI (no edits to code)",
        }],
        "authors": ["AES-main"],
        "self_evaluation_forbidden": True,
        "checks": checks,
        "note": args.note,
        "decided_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "signed_external": False,
        "attestation_kind": "UNSIGNED_EXTERNAL_DIFFERENT_HARNESS_REVIEW",
    }
    signed = signing.sign_object(body, private_key_pem=priv, key_id=args.key_id)
    signed["receipt_digest"] = ambp_r23.cdigest(signed)
    out_dir = AES / "AMBP/r23/review"
    out_dir.mkdir(parents=True, exist_ok=True)
    receipt_p = out_dir / "independent-spec-verifier.json"
    receipt_p.write_bytes(
        (json.dumps(signed, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    # Pin the verifier public key in the external workspace trust-anchors
    # store (outside the AES repo), not inside the repo manifest tree.
    pub_p = trust_anchors.write_pinned_text("ambp-r23-verifier.pub", pub)
    pin_p = pub_p.with_name(pub_p.name + ".pin")
    trust_anchors.write_pinned_json("ambp-r23-verifier-identity.json", {
        "schema_version": 1,
        "kind": "AES_PEV3_AMBP_VERIFIER_IDENTITY",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "principal": args.principal,
        "key_id": args.key_id,
        "role": args.verifier_role,
    })
    print(json.dumps({
        "ok": True, "verdict": args.verdict,
        "receipt_path": str(receipt_p),
        "pubkey_pin_path": str(pin_p),
        "manifest_digest": manifest.get("manifest_digest"),
        "payload_subject_digest": manifest.get("payload_subject_digest"),
        "denominator_digest": denom.get("denominator_digest"),
        "standard_sha256": std.get("sha256"),
        "receipt_digest": signed["receipt_digest"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
