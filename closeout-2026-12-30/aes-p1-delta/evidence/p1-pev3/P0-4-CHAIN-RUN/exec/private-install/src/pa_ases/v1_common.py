"""Shared canonical-JSON digest helper for PA-ASES v1 owner modules."""
from __future__ import annotations

from .util import canonical_json, sha256_bytes


def canonical_digest(obj) -> str:
    return sha256_bytes(canonical_json(obj).encode("utf-8"))
