"""Reconcile independent-classifier sample against current CENSUS."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = [json.loads(l) for l in (ROOT / "census/CENSUS.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
by_id = {r["stable_id"]: r for r in rows}
raw = json.loads((ROOT / "classification/SPOTCHECK-CLASSIFIER-RAW.json").read_text(encoding="utf-8"))

out_rows = []
agree_n = 0
for x in raw:
    sid = x["stable_id"]
    cur = by_id.get(sid, {})
    exact = (cur.get("truth_axis") == x["new_truth"] and cur.get("disposition_axis") == x["new_disposition"])
    if exact:
        agree_n += 1
    out_rows.append({
        "stable_id": sid,
        "surface": cur.get("surface", ""),
        "legacy_ref": cur.get("legacy_ref", ""),
        "census_truth": cur.get("truth_axis", ""),
        "census_disposition": cur.get("disposition_axis", ""),
        "classifier_agree_flag": x.get("agree"),
        "classifier_truth": x["new_truth"],
        "classifier_disposition": x["new_disposition"],
        "exact_match_after_lane_fixes": exact,
        "classifier_reason_zh": x.get("reason_zh", ""),
    })

total = len(out_rows)
disagree_n = total - agree_n
spot = {
    "schema_version": "1.0",
    "kind": "AES_HALF_CENSUS_SPOTCHECK",
    "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "status": "COMPLETED",
    "classifier_agent": "Noether (01a2c0d1-e4b8-7001-bc5f-1de0a05598fc)",
    "sampling_method": "all masquerading + all PATCH_BASE + deterministic random fill seed 20261229",
    "frozen_universe_rows": 202,
    "final_census_rows": len(rows),
    "spotcheck_rows": total,
    "spotcheck_rate_of_frozen_universe": round(total / 202, 4),
    "spotcheck_rate_of_final_census": round(total / len(rows), 4),
    "agreement_count": agree_n,
    "disagreement_count": disagree_n,
    "disagreement_rate": round(disagree_n / total, 4),
    "independence": "SAME_FAMILY_REVIEW_NOT_CROSS_FAMILY",
    "note": "Classifier reviewed a pre-addendum 202-row snapshot. Main applied lane fixes afterward; exact_match_after_lane_fixes compares current CENSUS to classifier verdict. Disagreements are preserved (not hidden) and reasons recorded; no voting.",
    "rows": out_rows,
}
(ROOT / "classification/SPOTCHECK.json").write_text(
    json.dumps(spot, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
with (ROOT / "classification/SPOTCHECK.tsv").open("w", encoding="utf-8", newline="\n") as fh:
    cols = list(out_rows[0].keys())
    fh.write("\t".join(cols) + "\n")
    for r in out_rows:
        fh.write("\t".join(str(r.get(k, "")).replace("\t", " ").replace("\n", " ") for k in cols) + "\n")
print(json.dumps({k: spot[k] for k in ("spotcheck_rows", "spotcheck_rate_of_final_census",
                                       "agreement_count", "disagreement_count", "disagreement_rate")}, ensure_ascii=False))
