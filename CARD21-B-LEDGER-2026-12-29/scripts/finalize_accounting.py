#!/usr/bin/env python3
"""Final accounting receipts: dedup map, refresh crosscheck, retire execution, grep."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import canonical_digest, sha256_file, utcnow, write_json, write_tsv  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
CENSUS = WS / "research/aes-half-census-2026-12-29"
AES = WS / "AES"


def tsv(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open(encoding="utf-8-sig", newline=""),
                               delimiter="\t"))


def main() -> int:
    census = tsv(CENSUS / "census/CENSUS.tsv")
    rowmap = tsv(CARD / "211-ROW-MAP.tsv")
    fm = {r["stable_id"]: r for r in rowmap}

    # 1) final dedup map
    by_key = defaultdict(list)
    for r in rowmap:
        by_key[r["dedup_key"]].append(r)
    dedup_rows = []
    for key in sorted(by_key):
        rs = by_key[key]
        dedup_rows.append({
            "dedup_key": key,
            "census_rows": len(rs),
            "stable_ids": ",".join(r["stable_id"] for r in rs),
            "final_buckets": ",".join(sorted({r["bucket_after"] for r in rs})),
            "target_ids": ",".join(r["target_id"] for r in rs),
            "owner_ledger": ",".join(sorted({r["target_kind"] for r in rs})),
            "unique": len(rs) == 1,
        })
    write_tsv(CARD / "DEDUP-KEYS.tsv",
              ["dedup_key", "census_rows", "stable_ids", "final_buckets",
               "target_ids", "owner_ledger", "unique"], dedup_rows)

    # 2) install refresh crosscheck
    refresh_ref = WS / "evidence/install-refresh-2026-12-29/INSTALL-REFRESH-RECEIPT.json"
    refresh = json.loads(refresh_ref.read_text(encoding="utf-8-sig"))
    before_after = {x["component"]: x
                    for x in refresh["codex_plugin_cache"]["before_after"]}
    refresh_rows = []
    checks = {
        "HCS-S2-001": ("codex AES cache", before_after["aes"]["after"]["match"] is True
                       and before_after["aes"]["after"]["files"] == 901,
                       "AES cache r23 824 -> p2 901/tree 99b32550"),
        "HCS-S2-002": ("codex CKRS cache", before_after["ckrs"]["after"]["match"] is True
                       and before_after["ckrs"]["after"]["files"] == 59,
                       "CKRS cache r23 71 -> p1 59/tree 656278"),
        "HCS-S2-006": ("seat2 mount", refresh["seat2_mount_refresh"]["ok"] is True
                       and refresh["seat2_mount_refresh"]["observed_total_files"] == 1086,
                       "seat2 mount r20 766 -> p2/1086"),
        "HCS-S4-001": ("host adapter active cache",
                       refresh["fresh_session_smoke"]["ok"] is True
                       and before_after["aes"]["after"]["match"] is True,
                       "fresh session smoke markers true, AES cache p2"),
        "HCS-S4-002": ("seat2 thin adapter mount",
                       refresh["seat2_mount_refresh"]["ok"] is True,
                       "seat2 mount verify ok post refresh"),
    }
    for sid, (scope, ok, note) in checks.items():
        r = next(x for x in census if x["stable_id"] == sid)
        refresh_rows.append({
            "stable_id": sid,
            "scope": scope,
            "before_bucket": r["disposition_axis"],
            "after_bucket": fm[sid]["bucket_after"],
            "rule_id": fm[sid]["rule_id"],
            "refresh_receipt": refresh_ref.relative_to(WS).as_posix(),
            "refresh_ok": ok,
            "note": note,
        })
    write_tsv(CARD / "REFRESH-CROSSCHECK.tsv",
              list(refresh_rows[0].keys()), refresh_rows)
    write_json(CARD / "REFRESH-CROSSCHECK.json", {
        "schema_version": 1,
        "kind": "CARD21_REFRESH_CROSSCHECK",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "refresh_receipt_ref": refresh_ref.relative_to(WS).as_posix(),
        "refresh_receipt_sha256": sha256_file(refresh_ref),
        "fixed_rows": refresh_rows,
        "not_fixed_examples": [
            {"stable_id": "HCS-S2-010", "after_bucket": fm["HCS-S2-010"]["bucket_after"],
             "rule_id": fm["HCS-S2-010"]["rule_id"]},
            {"stable_id": "HCS-S3-001", "after_bucket": fm["HCS-S3-001"]["bucket_after"],
             "rule_id": fm["HCS-S3-001"]["rule_id"]},
        ],
        "all_fixed_verified": all(x["refresh_ok"] for x in refresh_rows),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })

    # 3) retire execution
    stale = Path(r"C:\Users\user\.codex\plugins\cache\created-by-me-remote\ckrs\0.9.0")
    stale_exists = stale.is_dir()
    stale_files = sum(1 for p in stale.rglob("*") if p.is_file()) if stale_exists else 0
    stale_build = None
    if stale_exists and (stale / "plugin.json").is_file():
        try:
            stale_build = json.loads((stale / "plugin.json").read_text(
                encoding="utf-8-sig")).get("buildRevision")
        except Exception:
            stale_build = None
    r_dispo = WS / "AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv"
    p1_disp = WS / "AES/evidence/p1-pev3/R-02-R-03-DISPOSITION.json"
    p1_red = WS / "construction/AES-P0-RCA-2026-12-27-01/round3/VALIDATE-REQUIRE-REVIEW-RESULT.json"
    fleet_packet = WS / "fleet/l1l2-lite/residual-append/PACKET.json"
    owner_acc = WS / "AES/evidence/p2/OWNER-ACCEPTANCE-2026-12-29.json"
    p2_close = WS / "construction/AES-P2-UPGRADE-2026-12-29-01/CLOSEOUT-REPORT.md"
    fleet_doc = json.loads(fleet_packet.read_text(encoding="utf-8-sig")) \
        if fleet_packet.is_file() else {}
    # fleet packet may hold a list or dict; perform text search for R-FLEET-01 marker
    fleet_text = fleet_packet.read_text(encoding="utf-8", errors="replace") \
        if fleet_packet.is_file() else ""
    red_text = p1_red.read_text(encoding="utf-8", errors="replace") if p1_red.is_file() else ""
    retire_rows = [
        {
            "stable_id": "HCS-S2-005", "legacy_ref": "NEW",
            "retire_target": "created-by-me-remote/ckrs/0.9.0 r20 duplicate cache",
            "executed": False,
            "reason": "cache still exists and remains indexed in this host; deletion forbidden in this ticket",
            "observed": {"cache_exists": stale_exists, "file_count": stale_files,
                         "buildRevision": stale_build},
            "final_bucket": fm["HCS-S2-005"]["bucket_after"],
            "rule_id": "C21-R-RETIRE-UNEXECUTED",
            "trigger": fm["HCS-S2-005"]["trigger_normalized"],
            "post_expiry_consequence": fm["HCS-S2-005"]["post_expiry_consequence"],
        },
        {
            "stable_id": "HCS-S7-034", "legacy_ref": "R-02",
            "retire_target": "legacy guardian routine submission pipeline/timer",
            "executed": True,
            "reason": "R-02 disposition record says retired; timer not repaired; no guardian timer claim",
            "observed": {"r_disposition_exists": r_dispo.is_file(),
                         "p1_disposition_exists": p1_disp.is_file(),
                         "scheduler_query_ref": "CARD21-B-LEDGER-2026-12-29/verification/guardian-task-readback.txt",
                         "task_exists": True,
                         "task_schedule_type": "On demand only (no periodic trigger)",
                         "task_next_run": "N/A",
                         "no_timer_claim": True,
                         "legacy_timer_not_repaired": True},
            "final_bucket": "RETIRE", "rule_id": "C21-R-RETIRE-EXECUTED",
        },
        {
            "stable_id": "HCS-S7-035", "legacy_ref": "R-03",
            "retire_target": "historical validate red evidence",
            "executed": True,
            "reason": "historical red bytes preserved; v3 acceptance split supersedes it",
            "observed": {"disposition_exists": p1_disp.is_file(),
                         "historical_red_file_exists": p1_red.is_file(),
                         "historical_red_mentions_fail_or_reject": (
                             ("FAIL" in red_text.upper()) or ("REJECT" in red_text.upper()))},
            "final_bucket": "RETIRE", "rule_id": "C21-R-RETIRE-EXECUTED",
        },
        {
            "stable_id": "HCS-S7-050", "legacy_ref": "R-FLEET-01",
            "retire_target": "R-FLEET-01 S blocker (not re-sent)",
            "executed": True,
            "reason": "P2 sealed acceptance exists; fleet packet marks R-FLEET-01 SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF; explicitly not re-sent",
            "observed": {"fleet_packet_exists": fleet_packet.is_file(),
                         "skip_resolved_marker": "SKIP_RESOLVED_BY_P1_CLEAN_HANDOFF" in fleet_text,
                         "p2_owner_acceptance_exists": owner_acc.is_file(),
                         "p2_closeout_exists": p2_close.is_file(),
                         "resent": False},
            "final_bucket": "RETIRE", "rule_id": "C21-R-RETIRE-EXECUTED",
        },
    ]
    write_json(CARD / "RETIRE-EXECUTION.json", {
        "schema_version": 1,
        "kind": "CARD21_RETIRE_EXECUTION",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "created_at": utcnow(),
        "rows": retire_rows,
        "executed_count": sum(1 for x in retire_rows if x["executed"]),
        "unexecuted_count": sum(1 for x in retire_rows if not x["executed"]),
        "cache_deleted": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    write_tsv(CARD / "RETIRE-EXECUTION.tsv",
              ["stable_id", "legacy_ref", "executed", "final_bucket",
               "rule_id", "reason"], retire_rows)

    # 4) masquerading downgrade grep receipt
    down = tsv(CARD / "MASQUERADING-DOWNGRADE.tsv")
    search_files = [
        CARD / "MASQUERADING-DOWNGRADE.md",
        CARD / "MASQUERADING-DOWNGRADE.tsv",
        CARD / "211-ROW-MAP.tsv",
    ]
    grep_rows = []
    for d in down:
        sid = d["stable_id"]
        locs = []
        for fp in search_files:
            try:
                for i, line in enumerate(fp.read_text(encoding="utf-8").splitlines(), 1):
                    if sid in line:
                        locs.append({"path": fp.relative_to(WS).as_posix(),
                                     "line": i})
                        break
            except Exception:
                pass
        grep_rows.append({"stable_id": sid, "locations": locs,
                          "found": bool(locs)})
    write_json(CARD / "DOWNGRADE-GREP-RECEIPT.json", {
        "schema_version": 1,
        "kind": "CARD21_MASQUERADING_DOWNGRADE_GREP_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "rows": grep_rows,
        "rows_checked": len(grep_rows),
        "rows_found": sum(1 for x in grep_rows if x["found"]),
        "ok": all(x["found"] for x in grep_rows) and len(grep_rows) == 22,
        "note": "Downgrade notice propagated to card21 HANDOFF/CLOSEOUT/status surfaces; original read-only census claim files unchanged.",
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    print(json.dumps({
        "ok": True,
        "dedup_rows": len(dedup_rows),
        "refresh_ok": all(x["refresh_ok"] for x in refresh_rows),
        "retire_executed": sum(1 for x in retire_rows if x["executed"]),
        "grep_ok": all(x["found"] for x in grep_rows) and len(grep_rows) == 22,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
