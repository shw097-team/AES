#!/usr/bin/env python3
"""Small stdlib-only append-only hash-chain helpers for 卡21.

The helpers use an exclusive lock file and idempotency keys.  They never
rewrite an existing line; a duplicate key returns the existing row.
All local evidence remains TEST_ENV_ONLY.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Callable

CLAIM_CEILING = "TEST_ENV_ONLY"
GENESIS = "0" * 64


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def utcnow() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class FileLock:
    def __init__(self, target: str | Path, timeout: float = 15.0):
        self.path = Path(str(target) + ".lock")
        self.timeout = timeout
        self.fd: int | None = None

    def __enter__(self) -> "FileLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.time() + self.timeout
        while True:
            try:
                self.fd = os.open(str(self.path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, f"pid={os.getpid()} at={utcnow()}\n".encode("ascii"))
                return self
            except FileExistsError:
                if time.time() >= deadline:
                    raise TimeoutError("LOCK_TIMEOUT:" + str(self.path))
                time.sleep(0.05)

    def __exit__(self, *exc: Any) -> bool:
        if self.fd is not None:
            try:
                os.close(self.fd)
            finally:
                self.fd = None
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass
        return False


def read_rows(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return []
    rows: list[dict[str, Any]] = []
    if not p.is_file():
        return rows
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"LEDGER_JSON_INVALID:{p}:{i + 1}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"LEDGER_ROW_NOT_OBJECT:{p}:{i + 1}")
        rows.append(row)
    return rows


def verify_chain(path: str | Path, *, line_hash_field: str = "line_hash",
                 prev_hash_field: str = "prev_hash") -> dict[str, Any]:
    p = Path(path)
    rows = read_rows(p)
    errors: list[str] = []
    prev = GENESIS
    keys: set[str] = set()
    for i, row in enumerate(rows):
        if row.get("seq") != i:
            errors.append(f"SEQ_MISMATCH:{i}")
        if row.get(prev_hash_field) != prev:
            errors.append(f"PREV_HASH_MISMATCH:{i}")
        body = {k: v for k, v in row.items() if k != line_hash_field}
        if row.get(line_hash_field) != canonical_digest(body):
            errors.append(f"LINE_HASH_MISMATCH:{i}")
        key = row.get("idempotency_key")
        if key:
            if key in keys:
                errors.append(f"DUPLICATE_IDEMPOTENCY_KEY:{key}")
            keys.add(str(key))
        prev = str(row.get(line_hash_field) or "")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "count": len(rows),
        "head_hash": prev,
        "keys": sorted(keys),
    }


def append_idempotent(
    path: str | Path,
    payload: dict[str, Any],
    *,
    idempotency_key: str,
    kind: str = "C21_LEDGER_EVENT",
    extra: dict[str, Any] | None = None,
    verify_prev: Callable[[list[dict[str, Any]]], None] | None = None,
) -> dict[str, Any]:
    """Append a hash-chained row once; duplicate key returns the existing row."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(p):
        rows = read_rows(p)
        if verify_prev is not None:
            verify_prev(rows)
        for row in rows:
            if row.get("idempotency_key") == idempotency_key:
                return {"ok": True, "duplicate": True, "row": row, "row_count": len(rows)}
        chain = verify_chain(p)
        if not chain["ok"]:
            raise ValueError("LEDGER_CHAIN_BROKEN:" + ",".join(chain["errors"]))
        prev = str(rows[-1].get("line_hash") or GENESIS) if rows else GENESIS
        body: dict[str, Any] = dict(extra or {})
        body.update({
            "schema_version": 1,
            "kind": kind,
            "seq": len(rows),
            "prev_hash": prev,
            "idempotency_key": idempotency_key,
            "recorded_at": utcnow(),
            "payload": payload,
            "payload_digest": canonical_digest(payload),
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        })
        body["line_hash"] = canonical_digest(body)
        with p.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(canonical_json(body) + "\n")
        return {"ok": True, "duplicate": False, "row": body, "row_count": len(rows) + 1}


def write_json(path: str | Path, obj: Any) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")
    return sha256_file(p)


def write_tsv(path: str | Path, columns: list[str], rows: list[dict[str, Any]]) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    def enc(v: Any) -> str:
        if v is None:
            return ""
        if isinstance(v, (list, dict)):
            return canonical_json(v)
        return str(v).replace("\t", " ").replace("\r", " ").replace("\n", " ")
    lines = ["\t".join(columns)]
    for row in rows:
        lines.append("\t".join(enc(row.get(c)) for c in columns))
    p.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return sha256_file(p)

