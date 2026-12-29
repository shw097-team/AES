#!/usr/bin/env python3
"""Z21-02/03: pre-write rollback snapshot, write-set declaration, idempotency drill."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "AES/src"))
from ledger_lib import (  # noqa: E402
    append_idempotent, sha256_file, utcnow, verify_chain, write_json, write_tsv,
)
from freeze_inputs import write_set  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
SNAP = CARD / "snapshots/pre-write"

SNAPSHOT_TARGETS = [
    "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl",
    "AES/AMBP/governance/RESIDUAL-ACTIVE-TRIGGERS.json",
    "AES/AMBP/governance/RESIDUAL-PREAUTH.json",
    "AES/AMBP/governance/P1-BACKLOG.tsv",
    "AES/AMBP/governance/P1-BACKLOG.json",
    "AES/AMBP/governance/P1-P2-THREE-AXIS.tsv",
    "AES/AMBP/governance/P1-RESIDUAL-LEDGER-SUMMARY.json",
    "AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl",
    "AES/evidence/p2/MODEL-CHAIN-DECISION.json",
    "AES/evidence/p2/P2-CLOSURE.json",
    "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json",
    "AES/core/OWNER_POLICY.lock.json",
    "AES/core/policies/aes-owner-policy-pack.v1.0.json",
    "AES/core/p2-delivery-pin.json",
    "AES/core/r23-delivery-pin.json",
    "AES/core/p2-verifier-policy.json",
    "AES/src/aes/r21/policy_engine.py",
    "AES/src/aes/r21/policy_runtime.py",
    "AES/src/aes/r23/release_gate_pev3.py",
    "AES/src/aes/cli.py",
    "AES/scripts/build_p2_release.py",
    "AES/tests/test_policy_pin.py",
    "AES/tests/test_policy_decision_chain.py",
    "AES/tests/test_policy_amendment.py",
    "AES/tests/test_p2_p1_residuals.py",
    "research/aes-half-census-2026-12-29/ENTRY-INPUT.json",
    "research/aes-half-census-2026-12-29/census/CENSUS.tsv",
    "research/aes-half-census-2026-12-29/census/CENSUS.jsonl",
    "research/aes-half-census-2026-12-29/classification/SPOTCHECK.tsv",
    "research/aes-half-census-2026-12-29/VERIFICATION-RECEIPTS.json",
]


def subject_fingerprint(root: Path) -> dict:
    if not root.exists():
        return {"exists": False, "tree_sha256": None, "file_count": 0, "files": {}}
    files = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in (".git", "__pycache__", ".pytest_cache") for part in p.parts):
            continue
        rel = p.relative_to(root).as_posix()
        files[rel] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    body = {"files": files}
    return {
        "exists": True,
        "tree_sha256": hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "file_count": len(files),
        "files": files,
    }


def find_card_dirs(name_patterns: list[str]) -> list[Path]:
    hits: list[Path] = []
    for base in (WS, WS / "construction", WS / "research", WS / "AES", WS / "evidence"):
        if not base.is_dir():
            continue
        try:
            children = list(base.iterdir())
        except OSError:
            continue
        for p in children:
            if not p.is_dir():
                continue
            low = p.name.casefold()
            if any(pat in low for pat in name_patterns):
                if p.resolve() not in [h.resolve() for h in hits]:
                    hits.append(p)
    return sorted(hits, key=lambda p: p.as_posix())


def main() -> int:
    SNAP.mkdir(parents=True, exist_ok=True)
    snap_entries = []
    errors = []
    for rel in SNAPSHOT_TARGETS:
        src = WS / rel
        dst = SNAP / rel
        if not src.is_file():
            snap_entries.append({"path": rel, "exists": False})
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        src_sha = sha256_file(src)
        dst_sha = sha256_file(dst)
        if src_sha != dst_sha:
            errors.append("SNAPSHOT_COPY_MISMATCH:" + rel)
        snap_entries.append({
            "path": rel, "exists": True, "sha256": src_sha,
            "bytes": src.stat().st_size,
            "backup_path": dst.relative_to(WS).as_posix(),
        })

    card_dirs = {
        "card30": find_card_dirs(["card30", "card-30", "卡30"]),
        "card31": find_card_dirs(["card31", "card-31", "卡31"]),
    }
    card_snapshot = {}
    for key, paths in card_dirs.items():
        card_snapshot[key] = [
            {"path": p.relative_to(WS).as_posix(), **subject_fingerprint(p)}
            for p in paths
        ]

    # AES subject digest before any change.
    try:
        from aes import full_scope
        subj, count = full_scope._subject_from_root(WS / "AES")
    except Exception as exc:  # noqa: BLE001
        subj, count, errors = None, 0, errors + [f"SUBJECT_RECALC_FAILED:{type(exc).__name__}:{exc}"]
    rollback = {
        "schema_version": 1,
        "kind": "CARD21_PRE_WRITE_ROLLBACK_SNAPSHOT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "snapshot_root": SNAP.relative_to(WS).as_posix(),
        "restore_command": "python -B CARD21-B-LEDGER-2026-12-29/scripts/restore_rollback.py --confirm",
        "files": snap_entries,
        "start_subject_digest": subj,
        "start_subject_file_count": count,
        "card30_card31_start": card_snapshot,
        "errors": sorted(set(errors)),
        "ok": not errors,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "ROLLBACK-SNAPSHOT.json", rollback)
    write_json(CARD / "WRITE-SET-DECLARATION.json", write_set())

    # Idempotency rules and a real duplicate-append drill.
    drill_path = CARD / "receipts/IDEMPOTENCY-DRILL.jsonl"
    if drill_path.exists():
        drill_path.unlink()
    payload = {
        "summary": "【卡21】idempotency drill",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    key = "c21:drill:static-001"
    a1 = append_idempotent(drill_path, payload, idempotency_key=key, kind="C21_DRILL_EVENT")
    a2 = append_idempotent(drill_path, payload, idempotency_key=key, kind="C21_DRILL_EVENT")
    a3 = append_idempotent(
        drill_path, {**payload, "n": 2}, idempotency_key="c21:drill:static-002",
        kind="C21_DRILL_EVENT")
    chain = verify_chain(drill_path)
    drill = {
        "schema_version": 1,
        "kind": "CARD21_IDEMPOTENCY_RERUN_DRILL",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "ledger": drill_path.relative_to(WS).as_posix(),
        "ledger_sha256": sha256_file(drill_path),
        "first_append": {"duplicate": a1["duplicate"], "seq": a1["row"]["seq"]},
        "second_same_key": {"duplicate": a2["duplicate"], "seq": a2["row"]["seq"]},
        "new_key_append": {"duplicate": a3["duplicate"], "seq": a3["row"]["seq"]},
        "row_count": chain["count"],
        "chain": chain,
        "ok": bool(
            a1["duplicate"] is False and a2["duplicate"] is True
            and a3["duplicate"] is False and chain["count"] == 2 and chain["ok"]
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "IDEMPOTENCY-DRILL-RECEIPT.json", drill)

    idem_rules = {
        "schema_version": 1,
        "kind": "CARD21_IDEMPOTENCY_RULES",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "rules": [
            {
                "scope": "card21 residual / receipt / queue ledger",
                "key": "idempotency_key",
                "formula": "c21:<kind>:<sha256(canonical(payload without recorded_at))[:24]>",
                "behavior": "exclusive file lock + verify existing chain + if key exists return existing row (duplicate=true), else append one hash-chained row",
                "interrupted_rerun": "same key returns existing row; no second account is created",
            },
            {
                "scope": "shared U1 receipt ledger append",
                "key": "receipt.idempotency_key",
                "formula": "card21:<ticket>:<sha256(canonical(summary payload))[:24]>",
                "behavior": "lock, verify prefix chain, scan existing receipt.idempotency_key, append at most once",
            },
            {
                "scope": "residual queue",
                "key": "dedup_key / residual_id",
                "behavior": "NEW only if residual_id absent from all accounts; existing id -> RECONCILED event, never new record",
            },
            {
                "scope": "owner true gate queue",
                "key": "stable_id",
                "behavior": "one petition line per stable_id; rerun deduplicated",
            },
            {
                "scope": "maker input queue",
                "key": "dedup_key",
                "behavior": "one row per dedup_key; existing row preserved; dependency/priority update appends revision, never mutates history",
            },
        ],
        "drill_receipt": "CARD21-B-LEDGER-2026-12-29/IDEMPOTENCY-DRILL-RECEIPT.json",
        "drill_ok": drill["ok"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "IDEMPOTENCY-RULES.json", idem_rules)

    rows = list(csv.DictReader(
        (WS / "research/aes-half-census-2026-12-29/census/CENSUS.tsv").open(
            encoding="utf-8-sig", newline=""), delimiter="\t"))
    write_tsv(
        CARD / "DEDUP-KEYS.tsv",
        ["dedup_key", "census_rows", "first_stable_id", "owner_ledger"],
        [
            {
                "dedup_key": k,
                "census_rows": sum(1 for r in rows if r["dedup_key"] == k),
                "first_stable_id": next(r["stable_id"] for r in rows if r["dedup_key"] == k),
                "owner_ledger": "PENDING_ENTRY_MAP",
            }
            for k in sorted({r["dedup_key"] for r in rows})
        ],
    )
    print(json.dumps({
        "ok": rollback["ok"] and drill["ok"],
        "snapshot_count": sum(1 for x in snap_entries if x.get("exists")),
        "missing_snapshot_targets": [x["path"] for x in snap_entries if not x.get("exists")],
        "card30_count": len(card_dirs["card30"]),
        "card31_count": len(card_dirs["card31"]),
        "start_subject_digest": subj,
        "start_subject_file_count": count,
        "drill_ok": drill["ok"],
        "errors": rollback["errors"],
    }, ensure_ascii=False, indent=2))
    return 0 if rollback["ok"] and drill["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
