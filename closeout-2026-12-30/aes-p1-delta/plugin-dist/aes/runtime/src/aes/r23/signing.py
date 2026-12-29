"""Local Ed25519 signing helpers (TEST_ENV_ONLY; not host attestation).

Used to prove possession of a pinned key for Owner release grants, signed
remote readbacks, Owner acceptance decisions, residual S-level acceptance and
downgrade countersigns.  Public keys are pinned in trust configuration; the
absence of a pinned key fails closed.
"""
from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

try:  # pragma: no cover - import availability checked at runtime
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey, Ed25519PublicKey,
    )
    _CRYPTO_OK = True
except Exception:  # noqa: BLE001
    _CRYPTO_OK = False


class SigningError(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _canonical_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def signing_payload(obj: dict[str, Any]) -> dict[str, Any]:
    """Payload covered by a signature: everything except signature metadata."""
    return {k: v for k, v in obj.items()
            if k not in ("signature", "signature_algorithm", "signature_key_id")}


def generate_keypair_pem() -> tuple[str, str]:
    if not _CRYPTO_OK:
        raise SigningError("CRYPTOGRAPHY_UNAVAILABLE")
    priv = Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode("ascii")
    pub_pem = priv.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")
    return priv_pem, pub_pem


def public_key_fingerprint(public_pem: str | bytes) -> str:
    pem = public_pem.encode("ascii") if isinstance(public_pem, str) else public_pem
    return hashlib.sha256(pem.strip()).hexdigest()


def _load_private(pem: str | bytes) -> "Ed25519PrivateKey":
    if not _CRYPTO_OK:
        raise SigningError("CRYPTOGRAPHY_UNAVAILABLE")
    data = pem.encode("ascii") if isinstance(pem, str) else pem
    key = serialization.load_pem_private_key(data, password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise SigningError("PRIVATE_KEY_NOT_ED25519")
    return key


def _load_public(pem: str | bytes) -> "Ed25519PublicKey":
    if not _CRYPTO_OK:
        raise SigningError("CRYPTOGRAPHY_UNAVAILABLE")
    data = pem.encode("ascii") if isinstance(pem, str) else pem
    key = serialization.load_pem_public_key(data)
    if not isinstance(key, Ed25519PublicKey):
        raise SigningError("PUBLIC_KEY_NOT_ED25519")
    return key


def sign_object(obj: dict[str, Any], *, private_key_pem: str,
                key_id: str | None = None) -> dict[str, Any]:
    """Return a signed copy with Ed25519 signature over signing_payload(obj)."""
    priv = _load_private(private_key_pem)
    out = dict(obj)
    sig = priv.sign(_canonical_bytes(signing_payload(out)))
    out["signature_algorithm"] = "ed25519"
    out["signature"] = base64.b64encode(sig).decode("ascii")
    if key_id is not None:
        out["signature_key_id"] = key_id
    return out


def verify_object_signature(obj: dict[str, Any], *, public_key_pem: str) -> bool:
    """Verify Ed25519 signature; missing/invalid/unsupported always False."""
    try:
        if obj.get("signature_algorithm") != "ed25519":
            return False
        sig_b64 = obj.get("signature")
        if not isinstance(sig_b64, str) or not sig_b64:
            return False
        sig = base64.b64decode(sig_b64, validate=True)
        pub = _load_public(public_key_pem)
        pub.verify(sig, _canonical_bytes(signing_payload(obj)))
        return True
    except Exception:  # noqa: BLE001
        return False


__all__ = [
    "SigningError", "generate_keypair_pem", "public_key_fingerprint",
    "sign_object", "signing_payload", "verify_object_signature",
]
