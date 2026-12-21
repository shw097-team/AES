"""Strict handoff guards for CKRS v0.5 AES handoff (R2-P8 candidate reference).

Pure stdlib helpers; not auto-registered as a CLI command. The existing
`aes-handoff` exporter remains the canonical producer.
"""
from __future__ import annotations

import json
from pathlib import PurePosixPath


def safe_rel(rel) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or rel.startswith("/"):
        return False
    p = PurePosixPath(rel)
    return p.as_posix() == rel and ".." not in p.parts and "." not in p.parts


def verify_exact_ledger_rows(manifest_files, ledger_rows):
    """Reject missing/extra/duplicate ledger rows against the delivery manifest."""
    if not isinstance(manifest_files, list) or not isinstance(ledger_rows, list):
        raise ValueError("manifest_files/ledger_rows must be lists")
    declared = [f.get("path") for f in manifest_files if isinstance(f, dict)]
    if any(not safe_rel(x) for x in declared):
        raise ValueError("unsafe manifest path")
    if len(set(declared)) != len(declared):
        raise ValueError("duplicate manifest path")
    actual = []
    for r in ledger_rows:
        if not isinstance(r, dict) or not safe_rel(r.get("ref")):
            raise ValueError("unsafe ledger ref")
        actual.append(r["ref"])
    if len(set(actual)) != len(actual):
        raise ValueError("duplicate ledger row")
    ledger_declared = [x for x in declared if x.endswith("query-ledger.json")]
    if sorted(actual) != sorted(ledger_declared):
        raise ValueError("ledger rows do not exactly match manifest")
    return {"ok": True, "ledger_count": len(actual)}


def verify_manifest_no_duplicate_json(manifest_bytes_pairs):
    """Reject duplicate JSON object keys (including nested objects)."""
    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen:
                raise ValueError(f"duplicate json key: {k}")
            seen[k] = v
        return seen
    for name, data in manifest_bytes_pairs:
        if not safe_rel(name):
            raise ValueError(f"unsafe path: {name}")
        json.loads(data.decode("utf-8-sig") if isinstance(data, (bytes, bytearray)) else data,
                   object_pairs_hook=hook)
    return {"ok": True, "checked": len(manifest_bytes_pairs)}
