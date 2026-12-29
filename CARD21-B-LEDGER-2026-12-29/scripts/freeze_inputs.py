#!/usr/bin/env python3
"""Z21-01/02/03: freeze inputs, snapshot rollback targets, declare writes."""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import (  # noqa: E402
    canonical_digest, canonical_json, sha256_file, utcnow, write_json, write_tsv,
)

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
CENSUS_DIR = WS / "research/aes-half-census-2026-12-29"
SNAP = CARD / "snapshots/pre-write"


def write_set() -> dict:
    return {
        "schema_version": 1,
        "kind": "CARD21_WRITE_SET_DECLARATION",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "principle": "Only own directory, AES residual ledger, policy patch, shared receipt-ledger append, and census superseded-pointer addition.",
        "allowed_write_prefixes": [
            "CARD21-B-LEDGER-2026-12-29/",
            "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl",
            "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER-SUMMARY.json",
            "AES/AMBP/governance/CARD21-WATCHER-REGISTRY.json",
            "AES/AMBP/governance/RESIDUAL-ACTIVE-TRIGGERS.json",
            "AES/AMBP/governance/P1-BACKLOG.tsv",
            "AES/AMBP/governance/P1-BACKLOG.json",
            "AES/AMBP/governance/P1-P2-THREE-AXIS.tsv",
            "AES/core/OWNER_POLICY.lock.json",
            "AES/core/policies/aes-owner-policy-pack.v1.1.json",
            "AES/core/policies/policy_pack.schema.v1.1.json",
            "AES/core/p2-delivery-pin.json",
            "AES/core/r23-delivery-pin.json",
            "AES/src/aes/r21/policy_engine.py",
            "AES/src/aes/r21/policy_runtime.py",
            "AES/src/aes/r23/release_gate_pev3.py",
            "AES/src/aes/r23/baseline_patch_gate.py",
            "AES/src/aes/cli.py",
            "AES/scripts/build_p2_release.py",
            "AES/AMBP/governance/BASELINE-PATCH-RULE.md",
            "AES/AMBP/governance/WATCHER-REGISTRY.json",
            "AES/evidence/p2/U1-FETCH-RECEIPTS.jsonl",
            "AES/evidence/p2/MODEL-CHAIN-DECISION.json",
            "AES/evidence/p2/CARD21-*.json",
            "AES/evidence/p2/CARD21-*.md",
            "AES/tests/test_c21_*.py",
            "AES/tests/test_policy_pin.py",
            "AES/tests/test_policy_decision_chain.py",
            "AES/tests/test_policy_amendment.py",
            "AES/tests/test_p2_p1_residuals.py",
            "research/aes-half-census-2026-12-29/SUPERSEDED-BY-CARD21.json",
        ],
        "read_only_snapshots": [
            "research/aes-half-census-2026-12-29/census/CENSUS.tsv",
            "research/aes-half-census-2026-12-29/census/CENSUS.jsonl",
            "research/aes-half-census-2026-12-29/classification/SPOTCHECK.tsv",
            "research/aes-half-census-2026-12-29/ENTRY-INPUT.json",
            "research/aes-half-census-2026-12-29/VERIFICATION-RECEIPTS.json",
            "AES/AMBP/governance/RESIDUAL-LEDGER.jsonl (signed P1 bytes; read-only, additive card21 ledger instead)",
            "card30/* (read-only fingerprint only)",
            "card31/* (read-only fingerprint only)",
        ],
        "forbidden_actions": [
            "census original mutation (except additive superseded pointer file)",
            "cache deletion",
            "canary guard/criteria/denominator mutation",
            "card30/card31 own-directory writes",
            "T11 push / T12 UAC elevation / active routing / public release / spend",
            "owner_acceptance signing",
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }


def main() -> int:
    files = {
        "census_tsv": CENSUS_DIR / "census/CENSUS.tsv",
        "census_jsonl": CENSUS_DIR / "census/CENSUS.jsonl",
        "census_schema": CENSUS_DIR / "census/SCHEMA.json",
        "entry_input": CENSUS_DIR / "ENTRY-INPUT.json",
        "spotcheck_tsv": CENSUS_DIR / "classification/SPOTCHECK.tsv",
        "spotcheck_json": CENSUS_DIR / "classification/SPOTCHECK.json",
        "verification_receipts": CENSUS_DIR / "VERIFICATION-RECEIPTS.json",
        "research_report": CENSUS_DIR / "research-report.md",
    }
    hashes = {}
    for key, p in files.items():
        if not p.is_file():
            raise FileNotFoundError(p)
        hashes[key] = {
            "path": p.relative_to(WS).as_posix(),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
        }
    rows = list(csv.DictReader(
        files["census_tsv"].open(encoding="utf-8-sig", newline=""), delimiter="\t"))
    ids = sorted(str(r["stable_id"]) for r in rows)
    id_set_hash = hashlib.sha256(("\n".join(ids) + "\n").encode("utf-8")).hexdigest()
    dedup_keys = [str(r["dedup_key"]) for r in rows]
    duplicate_dedup = sorted({k for k in dedup_keys if dedup_keys.count(k) > 1})
    freeze = {
        "schema_version": 1,
        "kind": "CARD21_INPUT_FREEZE",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "census_row_count": len(rows),
        "row_id_count": len(ids),
        "row_id_set_hash_method": "sha256(concat(sorted(stable_id)+'\\n'))",
        "row_id_set_sha256": id_set_hash,
        "duplicate_stable_ids": sorted({i for i in ids if ids.count(i) > 1}),
        "duplicate_dedup_keys": duplicate_dedup,
        "files": hashes,
        "entry_input_snapshot": json.loads(files["entry_input"].read_text(encoding="utf-8")),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "INPUT-FREEZE.json", freeze)
    write_tsv(
        CARD / "INPUT-FREEZE-ROWS.tsv",
        ["stable_id", "dedup_key", "legacy_ref", "surface", "truth_axis",
         "disposition_axis", "severity", "verification_level", "evidence_paths"],
        [{k: r.get(k) for k in ("stable_id", "dedup_key", "legacy_ref", "surface",
                                "truth_axis", "disposition_axis", "severity",
                                "verification_level", "evidence_paths")} for r in rows],
    )
    print(json.dumps({
        "ok": True,
        "rows": len(rows),
        "row_id_set_sha256": id_set_hash,
        "files": {k: v["sha256"] for k, v in hashes.items()},
        "duplicate_dedup_keys": duplicate_dedup,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
