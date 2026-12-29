#!/usr/bin/env python3
"""Additive superseded pointer beside the frozen census originals (no original edits)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
CENSUS = WS / "research/aes-half-census-2026-12-29"


def main() -> int:
    freeze = json.loads((CARD / "INPUT-FREEZE.json").read_text(encoding="utf-8"))
    unchanged = {}
    for k, meta in freeze["files"].items():
        p = WS / meta["path"]
        unchanged[k] = bool(p.is_file() and sha256_file(p) == meta["sha256"])
    if not all(unchanged.values()):
        raise SystemExit("CENSUS_ORIGINAL_MODIFIED:" + json.dumps(unchanged))
    doc = {
        "schema_version": 1,
        "kind": "AES_HALF_CENSUS_SUPERSEDED_POINTER",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "entry_status": "ENTERED_AND_SUPERSEDED_BY_CARD21_LEDGER",
        "original_originals_modified": False,
        "original_files_unchanged": unchanged,
        "census_row_count": freeze["census_row_count"],
        "row_id_set_sha256": freeze["row_id_set_sha256"],
        "ledger_pointer": {
            "row_map_ref": "CARD21-B-LEDGER-2026-12-29/211-ROW-MAP.tsv",
            "row_map_sha256": sha256_file(CARD / "211-ROW-MAP.tsv"),
            "row_map_jsonl_ref": "CARD21-B-LEDGER-2026-12-29/211-ROW-MAP.jsonl",
            "row_map_jsonl_sha256": sha256_file(CARD / "211-ROW-MAP.jsonl"),
            "residual_ledger_ref": "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl",
            "residual_ledger_sha256": sha256_file(
                WS / "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl"),
            "closeout_ref": "CARD21-B-LEDGER-2026-12-29/CLOSEOUT-REPORT.md",
            "handoff_ref": "CARD21-B-LEDGER-2026-12-29/HANDOFF.md",
            "exact_compare_ref": "CARD21-B-LEDGER-2026-12-29/211-EXACT-COMPARE-INTERNAL.json",
        },
        "superseded_by": "CARD21-B-LEDGER-2026-12-29",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    doc["pointer_digest"] = canonical_digest(doc)
    out = CENSUS / "SUPERSEDED-BY-CARD21.json"
    write_json(out, doc)
    print(json.dumps({
        "ok": True, "pointer": out.relative_to(WS).as_posix(),
        "originals_unchanged": all(unchanged.values()),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
