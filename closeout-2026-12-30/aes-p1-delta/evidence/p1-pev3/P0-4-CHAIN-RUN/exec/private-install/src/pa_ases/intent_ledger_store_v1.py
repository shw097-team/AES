"""Append-only persisted intent ledger store owned by PA-ASES (REQ-AES-147).

The store is a hash-chained JSONL journal (append-only; existing lines are
never rewritten) plus a derived head receipt. Replaying the same ledger is
idempotent; conflicting payload for an existing ledger_digest is rejected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from .v1_common import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
GENESIS = "GENESIS"
HEAD_KIND = "AES_INTENT_LEDGER_STORE_HEAD"

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))


def _recompute_ledger_digest(ledger: dict) -> str:
    return canonical_digest({k: v for k, v in ledger.items()
                             if k not in ("ledger_digest", "created_at", "persistence")})


def _jsonl_path(store_dir: Path) -> Path:
    return store_dir / "ledger.jsonl"


def _head_path(store_dir: Path) -> Path:
    return store_dir / "head.json"


def _write_head(store_dir: Path, head: dict) -> None:
    store_dir.mkdir(parents=True, exist_ok=True)
    tmp = store_dir / "head.json.tmp"
    tmp.write_text(json.dumps(head, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    os.replace(tmp, _head_path(store_dir))


def verify_ledger_store(store_dir: str | Path) -> dict:
    store = Path(store_dir)
    jl = _jsonl_path(store)
    hp = _head_path(store)
    errors: list[str] = []
    lines: list[dict] = []
    if not jl.is_file():
        if hp.is_file():
            errors.append("INTENT_LEDGER_STORE_HEAD_WITHOUT_LOG")
        return {"schema_version": 1, "kind": "AES_INTENT_LEDGER_STORE_VERIFY",
                "ok": not errors, "count": 0, "ledger_digests": [],
                "head_line_digest": None, "errors": errors,
                "claim_ceiling": CLAIM_CEILING, "host_authenticity_verified": False}
    raw_lines = jl.read_text(encoding="utf-8").splitlines()
    prev = GENESIS
    for idx, raw in enumerate(raw_lines, 1):
        if not raw.strip():
            errors.append(f"INTENT_LEDGER_STORE_LINE_INVALID:{idx}:EMPTY")
            continue
        try:
            doc = json.loads(raw)
        except Exception:  # noqa: BLE001
            errors.append(f"INTENT_LEDGER_STORE_LINE_INVALID:{idx}:JSON")
            continue
        if not isinstance(doc, dict):
            errors.append(f"INTENT_LEDGER_STORE_LINE_INVALID:{idx}:NOT_OBJECT")
            continue
        line_digest = doc.get("line_digest")
        body = {k: v for k, v in doc.items() if k != "line_digest"}
        if line_digest != canonical_digest(body):
            errors.append(f"INTENT_LEDGER_STORE_TAMPER:{idx}:LINE_DIGEST_MISMATCH")
        if doc.get("seq") != idx:
            errors.append(f"INTENT_LEDGER_STORE_CHAIN_MISMATCH:{idx}:SEQ")
        if doc.get("prev_line_digest") != prev:
            errors.append(f"INTENT_LEDGER_STORE_CHAIN_MISMATCH:{idx}:PREV")
        ledger = doc.get("ledger")
        if not isinstance(ledger, dict):
            errors.append(f"INTENT_LEDGER_STORE_LINE_INVALID:{idx}:LEDGER")
        else:
            want = _recompute_ledger_digest(ledger)
            if ledger.get("ledger_digest") != want or doc.get("ledger_digest") != want:
                errors.append(f"INTENT_LEDGER_STORE_LINE_INVALID:{idx}:LEDGER_DIGEST")
        prev = line_digest
        lines.append(doc)
    if not hp.is_file():
        errors.append("INTENT_LEDGER_STORE_HEAD_MISSING")
        head = None
    else:
        try:
            head = json.loads(hp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            head = None
            errors.append("INTENT_LEDGER_STORE_HEAD_INVALID")
    if isinstance(head, dict):
        if head.get("kind") != HEAD_KIND:
            errors.append("INTENT_LEDGER_STORE_HEAD_INVALID:KIND")
        if head.get("count") != len(lines):
            errors.append("INTENT_LEDGER_STORE_TRUNCATED_OR_EXTRA_LINES")
        if lines:
            last = lines[-1]
            if head.get("head_line_digest") != last.get("line_digest"):
                errors.append("INTENT_LEDGER_STORE_HEAD_MISMATCH")
            if head.get("head_ledger_digest") != last.get("ledger_digest"):
                errors.append("INTENT_LEDGER_STORE_HEAD_MISMATCH:LEDGER")
            if head.get("head_prev_line_digest") != last.get("prev_line_digest"):
                errors.append("INTENT_LEDGER_STORE_HEAD_MISMATCH:PREV")
        elif head.get("count") != 0:
            errors.append("INTENT_LEDGER_STORE_HEAD_MISMATCH:EMPTY")
    return {
        "schema_version": 1,
        "kind": "AES_INTENT_LEDGER_STORE_VERIFY",
        "ok": not errors,
        "count": len(lines),
        "ledger_digests": [d.get("ledger_digest") for d in lines],
        "head_line_digest": lines[-1].get("line_digest") if lines else None,
        "errors": sorted(set(errors)),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def append_ledger(store_dir: str | Path, ledger: dict, *,
                  expect_head_digest: str | None = None) -> dict:
    """Append one ledger to the append-only store (idempotent for replay)."""
    if not isinstance(ledger, dict):
        return {"ok": False, "appended": False, "error": "INTENT_LEDGER_INVALID"}
    want = _recompute_ledger_digest(ledger)
    if ledger.get("ledger_digest") != want:
        return {"ok": False, "appended": False, "error": "INTENT_LEDGER_DIGEST_INVALID"}
    store = Path(store_dir)
    store.mkdir(parents=True, exist_ok=True)
    jl = _jsonl_path(store)
    if jl.is_file():
        state = verify_ledger_store(store)
        if not state["ok"]:
            return {"ok": False, "appended": False, "error": "INTENT_LEDGER_STORE_CORRUPT",
                    "errors": state["errors"]}
        existing = [json.loads(x) for x in jl.read_text(encoding="utf-8").splitlines() if x.strip()]
    else:
        existing = []
    # idempotent replay vs conflicting payload for same ledger_digest
    for doc in existing:
        if doc.get("ledger_digest") == want:
            view = lambda x: {k: v for k, v in x.items()
                              if k not in ("created_at", "persistence")}
            same = canonical_digest(view(doc["ledger"])) == canonical_digest(view(ledger))
            if same:
                return {"ok": True, "appended": False, "reused": True,
                        "seq": doc.get("seq"), "line_digest": doc.get("line_digest"),
                        "ledger_digest": want, "claim_ceiling": CLAIM_CEILING}
            return {"ok": False, "appended": False, "error": "INTENT_LEDGER_CONFLICT",
                    "ledger_digest": want}
    current_head = existing[-1]["line_digest"] if existing else None
    if expect_head_digest is not None and expect_head_digest != current_head:
        return {"ok": False, "appended": False, "error": "INTENT_LEDGER_HEAD_MISMATCH",
                "expected": expect_head_digest, "actual": current_head}
    seq = len(existing) + 1
    prev = existing[-1]["line_digest"] if existing else GENESIS
    body = {
        "schema_version": 1,
        "seq": seq,
        "prev_line_digest": prev,
        "ledger_digest": want,
        "ledger": ledger,
    }
    line = {**body, "line_digest": canonical_digest(body)}
    jl.parent.mkdir(parents=True, exist_ok=True)
    with jl.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(line, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":")) + "\n")
    _write_head(store, {
        "schema_version": 1, "kind": HEAD_KIND, "count": seq,
        "head_line_digest": line["line_digest"],
        "head_ledger_digest": want,
        "head_prev_line_digest": prev,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    })
    return {"ok": True, "appended": True, "reused": False, "seq": seq,
            "line_digest": line["line_digest"], "ledger_digest": want,
            "claim_ceiling": CLAIM_CEILING}


def read_store(store_dir: str | Path) -> list[dict]:
    jl = _jsonl_path(Path(store_dir))
    if not jl.is_file():
        return []
    out = []
    for raw in jl.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            out.append(json.loads(raw)["ledger"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="pa_ases.intent_ledger_store_v1")
    sub = ap.add_subparsers(dest="cmd", required=True)
    va = sub.add_parser("verify")
    va.add_argument("--store", required=True)
    aa = sub.add_parser("append")
    aa.add_argument("--store", required=True)
    aa.add_argument("--ledger", required=True)
    aa.add_argument("--expect-head", default=None)
    args = ap.parse_args(argv)
    if args.cmd == "verify":
        res = verify_ledger_store(args.store)
    else:
        ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8-sig"))
        res = append_ledger(args.store, ledger, expect_head_digest=args.expect_head)
    print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if res.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
