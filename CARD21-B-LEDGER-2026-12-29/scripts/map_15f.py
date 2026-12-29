#!/usr/bin/env python3
"""Map the 15 F marks in the census full-rerun stdout to baseline test node IDs."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json, write_tsv

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
CENSUS = WS / "research/aes-half-census-2026-12-29"


def main() -> int:
    log = (CENSUS / "receipts/pytest-aes-full.stdout.txt").read_text(encoding="utf-8")
    clean = re.sub(r"\s*\[\s*\d+%\]", "", log)
    chars = "".join(ch for ch in clean if ch in ".FsxE")
    f_positions = [i for i, ch in enumerate(chars) if ch == "F"]
    nodes = [line.strip() for line in (CARD / "verification/BASELINE-COLLECT-NODEIDS.txt")
             .read_text(encoding="utf-8-sig").splitlines() if "::" in line]
    rows = []
    for p in f_positions:
        rows.append({
            "outcome_index": p,
            "node_id": nodes[p] if p < len(nodes) else "OUT_OF_RANGE",
            "baseline_outcome": "F",
            "final_disposition": "PENDING_FINAL_FULL_RUN",
        })
    write_json(CARD / "verification/15F-BASELINE-MAP.json", {
        "schema_version": 1,
        "kind": "CARD21_15F_BASELINE_FAILURE_MAP",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "source_log_ref": "research/aes-half-census-2026-12-29/receipts/pytest-aes-full.stdout.txt",
        "source_log_sha256": sha256_file(CENSUS / "receipts/pytest-aes-full.stdout.txt"),
        "baseline_nodeids_ref": "CARD21-B-LEDGER-2026-12-29/verification/BASELINE-COLLECT-NODEIDS.txt",
        "baseline_nodeids_sha256": sha256_file(CARD / "verification/BASELINE-COLLECT-NODEIDS.txt"),
        "outcome_chars_seen": len(chars),
        "F_count": len(rows),
        "rows": rows,
        "note": "F positions mapped deterministically by pytest progress order against the 974 baseline node IDs.",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    write_tsv(CARD / "verification/15F-BASELINE-MAP.tsv",
              ["outcome_index", "node_id", "baseline_outcome", "final_disposition"], rows)
    print(json.dumps({"ok": len(rows) == 15, "rows": rows}, ensure_ascii=False, indent=2))
    return 0 if len(rows) == 15 else 2


if __name__ == "__main__":
    raise SystemExit(main())
