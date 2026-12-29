#!/usr/bin/env python3
"""Mechanical schema/trigger/queue/forbidden-filler validator for 卡21."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import read_rows, utcnow, verify_chain, write_json  # noqa: E402

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
RES_LEDGER = WS / "AES/AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl"
FORBIDDEN = ("待授權", "長期", "適時", "TBD", "ASAP", "later", "whenever")
ALLOWED_BUCKETS = {
    "NONE_NO_GAP", "EXPLICIT_NO_DO", "RETIRE", "PATCH_BASE", "RESIDUAL_LEDGER",
    "OWNER_TRUE_GATE", "NEXT_STAGE_MAKER", "SUPERSEDED_BY_REFRESH",
}


def tsv(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open(encoding="utf-8-sig", newline=""),
                               delimiter="\t"))


def bad_filler(text: str) -> list[str]:
    return [w for w in FORBIDDEN if w.casefold() in (text or "").casefold()]


def main() -> int:
    errors: list[str] = []
    carrier_doc = json.loads((CARD / "queues/QUEUE-CARRIERS.json").read_text(
        encoding="utf-8"))
    carriers = carrier_doc["carriers"]
    carrier_ids = set(carrier_doc["work_order_ids_present"])
    queue_rows = {}
    for c in carriers:
        rows = tsv(WS / c["path"])
        queue_rows[c["queue"]] = rows

    # 1) residual ledger chain/schema/trigger semantics
    chain = verify_chain(RES_LEDGER)
    if not chain["ok"]:
        errors.extend("RESIDUAL_CHAIN:" + e for e in chain["errors"])
    ledger_rows = read_rows(RES_LEDGER)
    for row in ledger_rows:
        p = row.get("payload") or {}
        sid = p.get("stable_id")
        for key in ("ticket", "stable_id", "dedup_key", "residual_id",
                    "event_type", "account_status", "severity", "level",
                    "owner_ticket", "trigger_condition", "next_review_date",
                    "post_expiry_consequence", "claim_ceiling"):
            if not p.get(key):
                errors.append(f"RESIDUAL_FIELD_MISSING:{sid}:{key}")
        if p.get("owner_ticket") != "C21-FLEET-05":
            if p.get("owner_ticket") not in carrier_ids:
                errors.append(f"RESIDUAL_OWNER_TICKET_UNKNOWN:{sid}:{p.get('owner_ticket')}")
        trig = p.get("trigger_condition") or ""
        if not re.search(r"20\d\d-\d\d-\d\d", trig):
            errors.append(f"RESIDUAL_TRIGGER_NO_DATE:{sid}")
        if not any(w in trig for w in ("事件", "觸發", "deadline", "subject", "fleet")):
            errors.append(f"RESIDUAL_TRIGGER_NOT_EVENT:{sid}")
        post = p.get("post_expiry_consequence") or ""
        if not any(w in post for w in ("自動呈報", "失效", "升級")):
            errors.append(f"RESIDUAL_POST_NOT_ACTION:{sid}")
        for w in bad_filler(trig + " " + post):
            errors.append(f"RESIDUAL_FORBIDDEN_FILLER:{sid}:{w}")
        if p.get("severity") == "HIGH" and p.get("level") == "L":
            errors.append(f"RESIDUAL_MAJOR_DOWNGRADED:{sid}")

    # 2) queues: forbidden filler, date, action, unique IDs, counts
    for qname, rows in queue_rows.items():
        if not rows and qname not in ("doubt", "fleet_handoff"):
            errors.append("QUEUE_EMPTY:" + qname)
        for i, row in enumerate(rows, 1):
            text_fields = (
                "trigger_condition", "post_expiry_consequence", "reason",
                "fix_shape", "single_act", "not_pressed_consequence",
                "title", "owner_ticket",
            )
            text = " ".join(str(row.get(k) or "") for k in text_fields)
            for w in bad_filler(text):
                errors.append(f"QUEUE_FORBIDDEN_FILLER:{qname}:{i}:{w}")
            if qname in ("residual", "owner_true_gate", "maker", "fleet_handoff"):
                trig = row.get("trigger_condition") or ""
                post = row.get("post_expiry_consequence") or ""
                if not re.search(r"20\d\d-\d\d-\d\d", trig):
                    errors.append(f"QUEUE_TRIGGER_NO_DATE:{qname}:{i}")
                if not any(w in post for w in ("自動呈報", "失效", "升級")):
                    errors.append(f"QUEUE_POST_NOT_ACTION:{qname}:{i}")
                oid = row.get("owner_ticket") or row.get("work_order_id") or row.get("residual_id")
                if oid not in carrier_ids and not str(oid).startswith("C21-FLEET-"):
                    errors.append(f"QUEUE_OWNER_NOT_CARRIER:{qname}:{i}:{oid}")
        # unique row IDs per queue
        id_fields = ("carrier_id", "stable_id", "work_order_id")
        for f in id_fields:
            vals = [r.get(f) for r in rows if r.get(f)]
            if vals and len(vals) != len(set(vals)):
                errors.append(f"QUEUE_DUPLICATE_{f.upper()}:{qname}")

    # 3) 211 map exact + counts + migration rules
    rowmap = tsv(CARD / "211-ROW-MAP.tsv")
    if len(rowmap) != 211:
        errors.append(f"MAP_COUNT_INVALID:{len(rowmap)}")
    ids = [r["stable_id"] for r in rowmap]
    if len(ids) != len(set(ids)):
        errors.append("MAP_DUPLICATE_STABLE_ID")
    for r in rowmap:
        if r["bucket_after"] not in ALLOWED_BUCKETS:
            errors.append("MAP_BAD_BUCKET:" + r["stable_id"])
        if r["migrated"] == "True":
            if not r["rule_id"] or r["rule_id"] == "C21-R-BASE-UNCHANGED":
                errors.append("MAP_MIGRATION_WITHOUT_RULE:" + r["stable_id"])
        for w in bad_filler(r["trigger_normalized"] + " " + r["post_expiry_consequence"]):
            errors.append(f"MAP_FORBIDDEN_FILLER:{r['stable_id']}:{w}")
        if r["severity"] == "HIGH" and r["bucket_after"] == "NEXT_STAGE_MAKER":
            # not prohibited, but HIGH should not be silently downgraded
            pass
    # dedup_key uniqueness
    keys = [r["dedup_key"] for r in rowmap]
    if len(keys) != len(set(keys)):
        errors.append("MAP_DEDUP_KEY_DUPLICATE")

    # 4) non-entry decision refs exist
    ne = tsv(CARD / "NON-ENTRY-REGISTER.tsv")
    if len(ne) != 76:
        errors.append(f"NON_ENTRY_COUNT_INVALID:{len(ne)}")
    for r in ne:
        if r["refs_verified"] != "True" or not r["decision_ref_resolved"]:
            errors.append("NON_ENTRY_DECISION_REF_NOT_VERIFIED:" + r["stable_id"])
        p = WS / r["decision_ref_resolved"]
        if not p.exists():
            errors.append("NON_ENTRY_DECISION_REF_PATH_MISSING:" + r["stable_id"])

    # 5) ledger summary vs final bucket sets
    counts = Counter(r["bucket_after"] for r in rowmap)
    exact = json.loads((CARD / "211-EXACT-COMPARE-INTERNAL.json").read_text(
        encoding="utf-8"))
    if not exact.get("ok"):
        errors.append("EXACT_COMPARE_NOT_OK")
    if sum(counts.values()) != 211:
        errors.append("BUCKET_SUM_NOT_211")

    out = {
        "schema_version": 1,
        "kind": "CARD21_LEDGER_VALIDATION_RECEIPT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "validated_at": utcnow(),
        "errors": sorted(set(errors)),
        "ok": not errors,
        "residual_chain": chain,
        "residual_event_count": len(ledger_rows),
        "queue_counts": {k: len(v) for k, v in queue_rows.items()},
        "bucket_counts": dict(sorted(counts.items())),
        "non_entry_count": len(ne),
        "forbidden_filler_words": list(FORBIDDEN),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    out["receipt_digest"] = __import__("hashlib").sha256(
        json.dumps(out, sort_keys=True, separators=(",", ":"),
                   ensure_ascii=False).encode("utf-8")).hexdigest()
    write_json(CARD / "LEDGER-VALIDATION-RECEIPT.json", out)
    print(json.dumps({
        "ok": out["ok"], "errors": out["errors"][:20],
        "bucket_counts": out["bucket_counts"],
        "queue_counts": out["queue_counts"],
    }, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
