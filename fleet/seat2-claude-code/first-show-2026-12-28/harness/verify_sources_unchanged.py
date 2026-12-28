#!/usr/bin/env python3
"""Re-hash the captured source snapshot and record unchanged/evidence boundary."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
FIRST = WS / "fleet" / "seat2-claude-code" / "first-show-2026-12-28"
OUT = FIRST / "tests" / "construction-unchanged"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    snap = json.loads((FIRST / "inputs" / "SOURCE-SNAPSHOT.json").read_text(encoding="utf-8"))
    rows = []
    all_ok = True
    for item in snap["files"]:
        p = WS / item["path"]
        exists = p.is_file()
        observed_sha = sha(p) if exists else None
        observed_bytes = p.stat().st_size if exists else None
        ok = exists and observed_sha == item["sha256"] and observed_bytes == item["bytes"]
        all_ok = all_ok and ok
        rows.append(
            {
                "path": item["path"],
                "expected_sha256": item["sha256"],
                "observed_sha256": observed_sha,
                "expected_bytes": item["bytes"],
                "observed_bytes": observed_bytes,
                "unchanged": ok,
            }
        )
    receipt = {
        "schema_version": 1,
        "kind": "SEAT2_SOURCE_UNCHANGED_RECEIPT",
        "created_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "snapshot_captured_at_utc": snap.get("captured_at_utc"),
        "files_checked": len(rows),
        "all_unchanged": all_ok,
        "scope": "all source files captured before the first-show run; not a claim over unlisted construction files",
        "files": rows,
        "claim_ceiling": "LOCAL_TRIAL_EVIDENCE_ONLY",
        "host_authenticity_verified": False,
    }
    out = OUT / "SOURCE-UNCHANGED-RECEIPT.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"all_unchanged": all_ok, "files_checked": len(rows), "out": str(out)}, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
