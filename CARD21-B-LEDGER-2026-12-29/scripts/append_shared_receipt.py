#!/usr/bin/env python3
"""Locked idempotent append to the shared U1 receipt ledger.

Preserves the existing prefix bytes exactly, verifies the hash chain, adds
an explicit sequence number, and writes a receipt whose summary begins with
【卡21】.  Re-running with the same idempotency_key is a no-op.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import (  # noqa: E402
    CLAIM_CEILING, FileLock, canonical_digest, read_rows, sha256_file,
    utcnow, write_json,
)

WS = Path(__file__).resolve().parents[2]
DEFAULT_LEDGER = WS / "AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl"


def verify_u1_chain(path: Path) -> dict:
    rows = read_rows(path)
    errors = []
    prev = "0" * 64
    count = 0
    for i, row in enumerate(rows):
        count += 1
        if row.get("prev_hash") != prev:
            errors.append(f"LINE_{i}_PREV_HASH_MISMATCH")
        body = {k: v for k, v in row.items() if k != "line_hash"}
        if row.get("line_hash") != canonical_digest(body):
            errors.append(f"LINE_{i}_HASH_MISMATCH")
        if row.get("receipt_sha256") != canonical_digest(row.get("receipt") or {}):
            errors.append(f"LINE_{i}_RECEIPT_HASH_MISMATCH")
        prev = row.get("line_hash") or prev
    return {"ok": not errors, "errors": errors, "count": count, "head_hash": prev}


def append_summary(ledger_path: Path, receipt: dict) -> dict:
    summary = str(receipt.get("summary") or "")
    if not summary.startswith("【卡21】"):
        raise ValueError("SUMMARY_MUST_START_WITH_CARD21_PREFIX")
    ikey = str(receipt.get("idempotency_key") or "")
    if not ikey:
        raise ValueError("IDEMPOTENCY_KEY_REQUIRED")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(ledger_path):
        existing_bytes = ledger_path.read_bytes() if ledger_path.exists() else b""
        prefix_sha = sha256_file(ledger_path) if ledger_path.is_file() else None
        chain = verify_u1_chain(ledger_path)
        if not chain["ok"]:
            raise ValueError("SHARED_LEDGER_CHAIN_BROKEN:" + ",".join(chain["errors"]))
        rows = read_rows(ledger_path)
        prev = rows[-1]["line_hash"] if rows else "0" * 64
        for row in rows:
            r = row.get("receipt") or {}
            if r.get("idempotency_key") == ikey:
                return {
                    "ok": True, "duplicate": True, "ledger": str(ledger_path),
                    "seq": row.get("seq"), "line_hash": row.get("line_hash"),
                    "prefix_unchanged": True,
                }
        seq = len(rows)
        rec = dict(receipt)
        rec.setdefault("recorded_at", utcnow())
        rec["seq"] = seq
        rec["claim_ceiling"] = CLAIM_CEILING
        rec["host_authenticity_verified"] = False
        rec["receipt_digest"] = canonical_digest(rec)
        line = {
            "schema_version": 1,
            "seq": seq,
            "prev_hash": prev,
            "receipt": rec,
            "receipt_sha256": canonical_digest(rec),
            "claim_ceiling": CLAIM_CEILING,
        }
        line["line_hash"] = canonical_digest(line)
        with ledger_path.open("ab") as fh:
            fh.write((json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        after = ledger_path.read_bytes()
        if not after.startswith(existing_bytes):
            raise ValueError("PREFIX_CHANGED_DURING_APPEND")
        chain2 = verify_u1_chain(ledger_path)
        return {
            "ok": chain2["ok"],
            "duplicate": False,
            "ledger": str(ledger_path),
            "seq": seq,
            "line_hash": line["line_hash"],
            "receipt_digest": rec["receipt_digest"],
            "prefix_unchanged": True,
            "prefix_sha256_before": prefix_sha,
            "ledger_sha256_after": sha256_file(ledger_path),
            "chain_after": chain2,
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--receipt-out", default=None)
    args = ap.parse_args()
    receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8-sig"))
    out = append_summary(Path(args.ledger), receipt)
    if args.receipt_out:
        write_json(args.receipt_out, out)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
