"""Temporary external guardian trust-anchor fixture for tests only.

The private key is generated at test time in a temporary trust-anchors
directory; no production key is embedded in the repository.  Production with
no pinned guardian anchor fails closed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aes.r21.policy_runtime import digest_obj
from aes.r23 import signing, trust_anchors

ANCHOR_NAME = "guardian-policy-verifier.json"
SIGNER_NAME = "guardian-policy-verifier-signing.pem"


def write_test_guardian_anchor(anchor_dir: str | Path) -> dict:
    root = Path(anchor_dir)
    root.mkdir(parents=True, exist_ok=True)
    priv, pub = signing.generate_keypair_pem()
    doc = {
        "schema_version": 1,
        "kind": "AES_GUARDIAN_TRUST_ANCHOR",
        "verifier_principal": "guardian-external-1",
        "verifier_key_id": "guardian-key-1",
        "public_key_pem": pub,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    trust_anchors.write_pinned_json(ANCHOR_NAME, doc, anchor_dir=root)
    (root / SIGNER_NAME).write_text(priv, encoding="ascii")
    return doc


def signed_guardian_review(
    subject_digest: str,
    *,
    anchor_dir: str | Path | None = None,
    decision: str = "PASS",
    reviewer_context_id: str = "guardian-fresh-context-1",
    fresh_context: bool = True,
    reviewer_principal: str = "guardian-external-1",
    author_principal: str = "aes-main",
    issued_at_epoch: float = 0.0,
    expires_at_epoch: float = 4102444800.0,
    review_text: str = "external guardian review PASS",
    candidate_policy_version: str | None = None,
    key_id: str | None = None,
    self_approval: bool = False,
) -> dict:
    root = Path(anchor_dir) if anchor_dir is not None else trust_anchors.anchors_dir()
    anchor = json.loads((root / ANCHOR_NAME).read_text(encoding="utf-8"))
    _ = anchor  # loaded to mirror production anchor presence
    priv = (root / SIGNER_NAME).read_text(encoding="ascii")
    body = {
        "schema_version": 1,
        "kind": "AES_INDEPENDENT_GUARDIAN_REVIEW_V1",
        "reviewer_context_id": reviewer_context_id,
        "reviewer_principal": reviewer_principal,
        "author_principal": author_principal,
        "fresh_context": bool(fresh_context),
        "subject_digest": subject_digest,
        "decision": decision,
        "self_approval": bool(self_approval),
        "review_digest": hashlib.sha256(review_text.encode("utf-8")).hexdigest(),
        "issued_at_epoch": float(issued_at_epoch),
        "expires_at_epoch": float(expires_at_epoch),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    if candidate_policy_version is not None:
        body["candidate_policy_version"] = candidate_policy_version
    body["receipt_digest"] = digest_obj(body)
    return signing.sign_object(
        body, private_key_pem=priv, key_id=key_id or "guardian-key-1")
