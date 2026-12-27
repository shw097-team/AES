"""Shared stdlib-only helpers for the AES r21 construction modules.

All values in this package are local ``TEST_ENV_ONLY`` receipts.  No helper
creates a runtime, scheduler, daemon, or network authority.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False
HEX_CHARS = frozenset("0123456789abcdef")


class R21Error(ValueError):
    """Fail-closed error with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj) -> str:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def canonical_bytes(obj) -> bytes:
    return canonical_json(obj).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def canonical_digest(obj) -> str:
    return sha256_bytes(canonical_bytes(obj))


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_hex64(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in HEX_CHARS for c in value)


def require_hex64(value, name: str, code: str = "DIGEST_INVALID") -> str:
    if not is_hex64(value):
        raise R21Error(code, f"{name} must be 64 lowercase hex")
    return value


def require_text(value, name: str, code: str = "FIELD_INVALID") -> str:
    if not isinstance(value, str) or not value.strip():
        raise R21Error(code, f"{name} must be a non-empty string")
    return value.strip()


def seal(obj: dict, *, digest_key: str = "digest") -> dict:
    """Return a copy of *obj* with ``digest_key`` set to the canonical digest."""
    out = json.loads(canonical_json(obj))
    out.pop(digest_key, None)
    out[digest_key] = canonical_digest(out)
    return out


def verify_seal(obj, *, digest_key: str = "digest", code: str = "RECEIPT_TAMPERED") -> str:
    if not isinstance(obj, dict):
        raise R21Error(code, "receipt must be a JSON object")
    claimed = obj.get(digest_key)
    if not is_hex64(claimed):
        raise R21Error(code, f"missing or malformed {digest_key}")
    body = {k: v for k, v in obj.items() if k != digest_key}
    actual = canonical_digest(body)
    if actual != claimed:
        raise R21Error(code, f"{digest_key} does not match receipt body")
    return claimed


def write_json(path: str | Path, payload) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=p.name + ".", suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp_name, p)
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    return p


def read_json(path: str | Path):
    p = Path(path)
    if not p.is_file():
        raise R21Error("FILE_MISSING", f"file missing: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise R21Error("JSON_INVALID", f"{p}: {exc}") from exc


def safe_relative(ref, name: str = "path", code: str = "UNSAFE_PATH") -> str:
    if not isinstance(ref, str) or not ref.strip():
        raise R21Error(code, f"{name} must be a non-empty relative path")
    normalized = ref.replace("\\", "/")
    if ":" in normalized or normalized.startswith("/") or normalized.startswith("//"):
        raise R21Error(code, f"{name} must be relative: {ref!r}")
    parts = [p for p in normalized.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        raise R21Error(code, f"{name} traversal is refused: {ref!r}")
    return "/".join(parts)


def resolve_under(root: str | Path, ref: str, *, name: str = "path") -> Path:
    """Resolve a relative locator under *root*, refusing escapes/symlinks."""
    rel = safe_relative(ref, name)
    base = Path(root).resolve()
    target = (base / rel).resolve()
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise R21Error("UNSAFE_PATH", f"{name} escapes root: {ref!r}") from exc
    return target


def file_locator(root: str | Path, path: str | Path, *, alg: str = "sha256") -> dict:
    base = Path(root).resolve()
    target = Path(path).resolve()
    rel = target.relative_to(base).as_posix()
    return {
        "path": rel,
        alg: sha256_file(target),
        "bytes": target.stat().st_size,
    }


def measured_ms(start_ns: int) -> float:
    return round((time.perf_counter_ns() - start_ns) / 1_000_000.0, 4)


def percentile(values: list[float], pct: float):
    """Deterministic linear-interpolated percentile (returns None when empty)."""
    if not values:
        return None
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] + (ordered[high] - ordered[low]) * frac
