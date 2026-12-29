#!/usr/bin/env python3
"""Bind 15F baseline failures to the final full regression log, no inference."""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json, write_tsv  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
VER = CARD / "verification"


def main() -> int:
    round3_log = VER / "PYTEST-FULL-ROUND3.log"
    round3_exit = VER / "PYTEST-FULL-ROUND3.exit.txt"
    if round3_log.is_file() and round3_exit.is_file():
        log_path, exit_path = round3_log, round3_exit
        round_label = "ROUND3"
    else:
        log_path, exit_path = VER / "PYTEST-FULL-ROUND2.log", VER / "PYTEST-FULL-ROUND2.exit.txt"
        round_label = "ROUND2"
    text = log_path.read_text(encoding="utf-8", errors="replace")
    exit_code = int(exit_path.read_text(encoding="ascii").strip())
    outcomes: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^(\S+::\S+)\s+(PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)", line)
        if m:
            outcomes[m.group(1)] = m.group(2)
    summary_match = re.search(
        r"=+\s+(\d+)\s+passed(?:,\s+(\d+)\s+failed)?(?:,\s+(\d+)\s+skipped)?", text)
    passed = int(summary_match.group(1)) if summary_match else None
    failed = int(summary_match.group(2) or 0) if summary_match else None
    skipped = int(summary_match.group(3) or 0) if summary_match else None
    failed_nodes = sorted(n for n, o in outcomes.items() if o == "FAILED")
    skipped_nodes = sorted(n for n, o in outcomes.items() if o == "SKIPPED")

    map_path = VER / "15F-BASELINE-MAP.tsv"
    with map_path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    unresolved = []
    for row in rows:
        node = row["node_id"]
        obs = outcomes.get(node)
        if obs == "PASSED":
            row["final_disposition"] = f"PASS_FINAL_FULL_RUN_{round_label}"
        elif obs == "SKIPPED":
            row["final_disposition"] = f"SKIPPED_FINAL_FULL_RUN_{round_label}_NOT_GREEN"
            unresolved.append(node)
        elif obs == "FAILED":
            row["final_disposition"] = f"FAILED_FINAL_FULL_RUN_{round_label}_NOT_GREEN"
            unresolved.append(node)
        else:
            row["final_disposition"] = "NOT_OBSERVED_IN_FINAL_LOG"
            unresolved.append(node)
    write_tsv(map_path, ["outcome_index", "node_id", "baseline_outcome",
                         "final_disposition"], rows)
    summary = {
        "schema_version": 1,
        "kind": "CARD21_FULL_PYTEST_FINAL_SUMMARY",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "log_ref": log_path.relative_to(WS).as_posix(),
        "log_sha256": sha256_file(log_path),
        "round_label": round_label,
        "exit_file_ref": exit_path.relative_to(WS).as_posix(),
        "exit_code": exit_code,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "failed_nodes": failed_nodes,
        "skipped_nodes": skipped_nodes,
        "observed_node_count": len(outcomes),
        "fifteen_f_rows": len(rows),
        "fifteen_f_unresolved": unresolved,
        "all_fifteen_f_green": not unresolved,
        "green": exit_code == 0 and failed == 0 and not unresolved,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    summary["receipt_digest"] = canonical_digest(summary)
    write_json(VER / "FULL-PYTEST-SUMMARY.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["green"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
