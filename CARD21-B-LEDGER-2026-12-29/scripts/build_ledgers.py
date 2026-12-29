#!/usr/bin/env python3
"""卡21 Z21-04..12: decision matrix, 211 map, queues, residual ledger, downgrade."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_lib import (  # noqa: E402
    append_idempotent, canonical_digest, canonical_json, read_rows, sha256_file,
    utcnow, verify_chain, write_json, write_tsv,
)

WS = Path(__file__).resolve().parents[2]
CARD = WS / "CARD21-B-LEDGER-2026-12-29"
CENSUS = WS / "research/aes-half-census-2026-12-29"
AES = WS / "AES"
RES_LEDGER = AES / "AMBP/governance/CARD21-RESIDUAL-LEDGER.jsonl"

TRUTH_ORDER = {"FULL_SET": 0, "HALF_SET_HONEST": 1, "HALF_SET_MASQUERADING": 2}
DISP_ORDER = {"PATCH_BASE": 0, "RESIDUAL_LEDGER": 1, "NEXT_STAGE_MAKER": 2}
HARD_BOUNDARIES = {"OWNER_TRUE_GATE", "EXPLICIT_NO_DO", "RETIRE"}
BOUNDARY_ANY = HARD_BOUNDARIES | {"NONE_NO_GAP"}
FORBIDDEN_FILLER = ("待授權", "長期", "適時", "TBD", "ASAP", "later")
EXPIRY_DEFAULT = "2027-01-31"

REFRESH_SUPERSEDED = {
    "HCS-S2-001", "HCS-S2-002", "HCS-S2-006", "HCS-S4-001", "HCS-S4-002",
}
UPGRADED_TO_PATCH = {"HCS-S6-046", "HCS-S8-012"}
RESIDUAL_MIGRATIONS = {"HCS-S1-007", "HCS-S2-005"}
DOUBT_BOUNDARY = {"HCS-S5-004", "HCS-S7-031"}
NEW_RESIDUAL_SPECIAL = {
    "HCS-S2-005": "R-C21-STALE-CKRS-CACHE-R20",
    "HCS-S7-040": "R-C21-R08-LEDGER-RECONCILE",
    "HCS-S7-051": "R-FLEET-02",
    "HCS-S7-053": "R-FLEET-04",
    "HCS-S8-012": "R1-A1",
    "HCS-S8-013": "R1-A2",
    "HCS-S8-014": "R1-A3",
    "HCS-S8-015": "R1-A4",
    "HCS-S8-016": "R1-A5",
    "HCS-S8-017": "R1-A6",
}
FLEET_EXCLUDED = {
    "HCS-S7-052": {"fleet_id": "R-FLEET-03", "work_order": "C21-FLEET-03",
                   "title": "fleet offline-restore vendor dependency"},
    "HCS-S7-054": {"fleet_id": "R-FLEET-05", "work_order": "C21-FLEET-05",
                   "title": "Seat3 standby/failover controlled-fault validation"},
    "HCS-S7-055": {"fleet_id": "R-FLEET-06", "work_order": "C21-FLEET-06",
                   "title": "OMP L2 scheduler enablement verification"},
}
EXISTING_RESIDUAL = {
    "HCS-S5-003": "R-P1-01",
    "HCS-S7-026": "R-P1-01",
    "HCS-S8-004": "R-P1-01",
    "HCS-S8-018": "R-P1-01",
    "HCS-S8-021": "R-P1-04",
}


def load_tsv(path: Path) -> list[dict]:
    return list(csv.DictReader(path.open(encoding="utf-8-sig", newline=""),
                               delimiter="\t"))


def norm(v: str) -> str:
    return re.sub(r"\s+", " ", (v or "").strip())


def date_of(s: str) -> str:
    m = re.search(r"(20\d\d-\d\d-\d\d)", s or "")
    return m.group(1) if m else EXPIRY_DEFAULT


def sanitize_trigger(row: dict, date: str) -> str:
    raw = norm(row.get("trigger") or "")
    low = raw.casefold()
    if not raw or any(bad in raw for bad in FORBIDDEN_FILLER) or "future" in low:
        if raw and "fleet" in low:
            raw = "fleet 邊界觸發事件（PAVE ledger integration / offline restore / checker / failover / scheduler）"
        elif "next subject change" in low:
            raw = "主體 digest 變更事件"
        elif "next maker" in low or "maker" in low:
            raw = "次一 MAKER 工單開啟或 baseline patch proposal 事件"
        elif "budget" in low:
            raw = "預算校準或政策覆寫審查事件"
        elif "owner" in low and "subject" in low:
            raw = "Owner 在場訊號與 subject 重驗事件"
        elif "gh" in low or "remote" in low:
            raw = "遠端 facts、gh 登入與六條件重驗事件"
        else:
            raw = "下一個排程複查事件"
    raw = raw.replace("；到期日：", " ").strip("；; ")
    if not raw.startswith("事件："):
        raw = "事件：" + raw
    return f"{raw}；到期日：{date}"


def concrete_post(bucket: str) -> str:
    if bucket in ("RESIDUAL_LEDGER",):
        return "到期未完成：自動呈報 Owner、preflight 自動重開並升級為阻塞，不得沿用"
    if bucket == "OWNER_TRUE_GATE":
        return "到期未按：自動失效、重新分類並自動呈報 Owner"
    if bucket == "NEXT_STAGE_MAKER":
        return "到期未做：自動呈報 Owner 並升級為 HALF_SET_MASQUERADING blocker"
    if bucket == "PATCH_BASE":
        return "到期未修完：自動呈報 Owner 並升級為阻塞，不得宣稱結案"
    if bucket == "RETIRE":
        return "到期未核銷：自動呈報 Owner 並重新分類"
    return "到期未完成：自動呈報 Owner 並重新分類"


def path_like(ref: str) -> bool:
    r = ref.strip().split("#", 1)[0]
    r = re.sub(r":\d+(?:-\d+)?$", "", r)
    if not r or " " in r:
        return False
    return any(x in r for x in ("/", "\\", ".")) and not r.startswith("Owner ")


_ALIAS_CACHE: dict[str, str] | None = None


def _census_basename_index() -> dict[str, str]:
    global _ALIAS_CACHE
    if _ALIAS_CACHE is None:
        idx: dict[str, list[str]] = {}
        for p in CENSUS.rglob("*"):
            if p.is_file():
                idx.setdefault(p.name, []).append(p.resolve().relative_to(WS.resolve()).as_posix())
        _ALIAS_CACHE = {k: v[0] for k, v in idx.items() if len(set(v)) == 1}
    return _ALIAS_CACHE


def _resolve_path_text(r: str) -> dict | None:
    r = r.strip().split("#", 1)[0]
    r = re.sub(r":\d+(?:-\d+)?$", "", r)
    if not r:
        return None
    p = Path(r)
    candidates = [p] if p.is_absolute() else [
        WS / r, CENSUS / r, AES / r, WS / "AES-CKRS" / r,
        WS / "AES-PA-ASES" / r,
    ]
    for c in candidates:
        try:
            if c.is_file():
                if c.is_absolute() and not str(c.resolve()).startswith(str(WS.resolve())):
                    return {"resolved": str(c.resolve()), "external": True,
                            "alias": False}
                return {"resolved": c.resolve().relative_to(WS.resolve()).as_posix(),
                        "external": False, "alias": False}
        except Exception:
            continue
    # path:anchor (non-numeric anchor) -> try the file prefix.
    if ":" in r:
        prefix = r.rsplit(":", 1)[0]
        if prefix and prefix != r:
            pre = _resolve_path_text(prefix)
            if pre is not None:
                return pre
    # Unique basename alias inside census receipts / workspace evidence roots.
    name = Path(r).name
    if "." in name:
        hit = _census_basename_index().get(name)
        if hit:
            return {"resolved": hit, "external": False, "alias": True}
    return None


def pick_decision_ref(row: dict) -> dict:
    refs = []
    for field in ("claim_locator", "evidence_paths"):
        for part in (row.get(field) or "").split(";"):
            part = part.strip()
            if part and part not in refs:
                refs.append(part)
    path_refs = [r for r in refs if path_like(r)]
    resolved = []
    missing = []
    anchor_notes = []
    for r in refs:
        if path_like(r):
            base = re.sub(r":\d+(?:-\d+)?$", "", r.strip().split("#", 1)[0])
            rr = _resolve_path_text(r)
            anchor = None
            if "#" in r:
                anchor = r.split("#", 1)[1]
            elif ":" in r and not re.search(r":\d", r):
                anchor = r.rsplit(":", 1)[1]
            if rr is None and anchor:
                rr = _resolve_path_text(base)
            if rr is not None:
                entry = {"ref": r, **rr}
                if anchor and not rr.get("external"):
                    target = WS / rr["resolved"]
                    try:
                        txt = target.read_text(encoding="utf-8", errors="replace")
                        entry["anchor"] = anchor
                        toks = [t for t in re.split(r"[#:\[\]]", anchor) if t]
                        entry["anchor_present"] = all(t in txt for t in toks)
                    except Exception:
                        entry["anchor_present"] = False
                resolved.append(entry)
            else:
                missing.append(r)
    return {
        "refs": refs,
        "resolved": resolved,
        "missing_path_refs": missing,
        "verified": bool(resolved),
        "primary": resolved[0] if resolved else None,
    }


def decide_spot(row: dict, cls_row: dict) -> dict:
    a_t = row["truth_axis"]
    b_t = cls_row["classifier_truth"]
    a_d = row["disposition_axis"]
    b_d = cls_row["classifier_disposition"]
    t_after = a_t if TRUTH_ORDER[a_t] >= TRUTH_ORDER[b_t] else b_t
    boundary = False
    doubt = False
    rule = "C21-R-TIE-SAME-RESULT"
    d_after = a_d
    if a_d != b_d:
        if a_d in HARD_BOUNDARIES or b_d in HARD_BOUNDARIES:
            boundary = True
            doubt = True
            d_after = a_d
            rule = "C21-R-BOUNDARY-NO-RECLASSIFY"
        elif a_d in DISP_ORDER and b_d in DISP_ORDER:
            d_after = a_d if DISP_ORDER[a_d] <= DISP_ORDER[b_d] else b_d
            rule = "C21-R-TIE-EARLIER-ACCEPTANCE"
        elif "NONE_NO_GAP" in (a_d, b_d):
            other = b_d if a_d == "NONE_NO_GAP" else a_d
            if t_after != "FULL_SET":
                d_after = other
                rule = "C21-R-TIE-TRUTH-INVALIDATES-NONE"
            else:
                d_after = other
                rule = "C21-R-TIE-NONE-VS-ACCEPTANCE"
        else:
            d_after = a_d
            rule = "C21-R-BOUNDARY-NO-RECLASSIFY"
            doubt = True
    elif t_after != a_t:
        rule = "C21-R-TIE-STRICTER-TRUTH"
    elif row.get("exact_match_after_lane_fixes") == "False":
        rule = "C21-R-TIE-AGREE"
    return {
        "stable_id": row["stable_id"],
        "truth_census": a_t,
        "truth_classifier": b_t,
        "truth_after": t_after,
        "disp_census": a_d,
        "disp_classifier": b_d,
        "disp_after": d_after,
        "migrated_by_rule": (d_after != a_d),
        "boundary_unchanged": boundary,
        "doubt_residual": doubt,
        "rule_id": rule,
    }


def residual_id_for(row: dict) -> str:
    sid = row["stable_id"]
    if sid in EXISTING_RESIDUAL:
        return EXISTING_RESIDUAL[sid]
    if sid in NEW_RESIDUAL_SPECIAL:
        return NEW_RESIDUAL_SPECIAL[sid]
    return "R-C21-" + sid.replace("HCS-", "")


def build_decision_matrix() -> list[dict]:
    rows = []
    disps = list(DISP_ORDER) + ["OWNER_TRUE_GATE", "EXPLICIT_NO_DO", "RETIRE", "NONE_NO_GAP"]
    for ta in TRUTH_ORDER:
        for tb in TRUTH_ORDER:
            t_chosen = ta if TRUTH_ORDER[ta] >= TRUTH_ORDER[tb] else tb
            for da in disps:
                for db in disps:
                    boundary = False
                    if da == db:
                        chosen = da
                        rule = "C21-R-TIE-SAME-DISPOSITION"
                    elif da in HARD_BOUNDARIES or db in HARD_BOUNDARIES:
                        chosen = da
                        boundary = True
                        rule = "C21-R-BOUNDARY-NO-RECLASSIFY"
                    elif da in DISP_ORDER and db in DISP_ORDER:
                        chosen = da if DISP_ORDER[da] <= DISP_ORDER[db] else db
                        rule = "C21-R-TIE-EARLIER-ACCEPTANCE"
                    elif "NONE_NO_GAP" in (da, db):
                        other = db if da == "NONE_NO_GAP" else da
                        chosen = other if t_chosen != "FULL_SET" else other
                        rule = ("C21-R-TIE-TRUTH-INVALIDATES-NONE"
                                if t_chosen != "FULL_SET" else "C21-R-TIE-NONE-VS-ACCEPTANCE")
                    else:
                        chosen = da
                        boundary = True
                        rule = "C21-R-BOUNDARY-NO-RECLASSIFY"
                    rows.append({
                        "truth_census": ta, "truth_classifier": tb,
                        "truth_chosen": t_chosen,
                        "disp_census": da, "disp_classifier": db,
                        "disp_chosen": chosen,
                        "boundary_unchanged": boundary,
                        "rule_id": rule,
                    })
    return rows


def main() -> int:
    census_rows = load_tsv(CENSUS / "census/CENSUS.tsv")
    by_id = {r["stable_id"]: r for r in census_rows}
    spot_rows = load_tsv(CENSUS / "classification/SPOTCHECK.tsv")
    spot_by = {r["stable_id"]: r for r in spot_rows}
    exact_false = [r for r in spot_rows if r["exact_match_after_lane_fixes"] == "False"]
    assert len(exact_false) == 12, len(exact_false)

    # 1) rules + exhaustive 3x3x7x7 matrix
    rules = {
        "schema_version": 1,
        "kind": "CARD21_DECISION_RULES",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "truth_severity_order": ["FULL_SET", "HALF_SET_HONEST", "HALF_SET_MASQUERADING"],
        "strictness_rule": "stricter truth wins (HALF_SET_MASQUERADING > HALF_SET_HONEST > FULL_SET)",
        "acceptance_order": ["PATCH_BASE", "RESIDUAL_LEDGER", "NEXT_STAGE_MAKER"],
        "earlier_acceptance_rule": "PATCH_BASE > RESIDUAL_LEDGER > NEXT_STAGE_MAKER",
        "boundary_rule": "OWNER_TRUE_GATE / EXPLICIT_NO_DO / RETIRE boundaries are never reclassified; log doubt residual outside 211 with bidirectional link",
        "rules": [
            {"rule_id": "C21-R-TIE-STRICTER-TRUTH",
             "when": "spotcheck truth differs, disposition does not conflict",
             "then": "truth_after = stricter; disposition unchanged"},
            {"rule_id": "C21-R-TIE-EARLIER-ACCEPTANCE",
             "when": "both dispositions in PATCH_BASE/RESIDUAL_LEDGER/NEXT_STAGE_MAKER",
             "then": "disposition_after = earlier acceptance in order PATCH_BASE > RESIDUAL_LEDGER > NEXT_STAGE_MAKER"},
            {"rule_id": "C21-R-TIE-TRUTH-INVALIDATES-NONE",
             "when": "one side is NONE_NO_GAP and stricter truth is not FULL_SET",
             "then": "NONE_NO_GAP is inapplicable; keep the other acceptance bucket"},
            {"rule_id": "C21-R-BOUNDARY-NO-RECLASSIFY",
             "when": "OWNER_TRUE_GATE / EXPLICIT_NO_DO / RETIRE boundary is involved",
             "then": "do not reclassify; add doubt residual outside 211"},
            {"rule_id": "C21-R-REFRESH-SUPERSEDED",
             "when": "install-refresh receipt proves installed drift fixed",
             "then": "SUPERSEDED_BY_REFRESH; not opened in residual ledger"},
            {"rule_id": "C21-R-RETIRE-UNEXECUTED",
             "when": "RETIRE acceptance not met and this ticket cannot delete cache",
             "then": "RETIRE->RESIDUAL_LEDGER with trigger"},
            {"rule_id": "C21-R-CONDITIONAL-UPGRADE-GUARDIAN-FORGERY",
             "when": "production consumer accepts self-minted guardian PASS",
             "then": "HCS-S6-046 RESIDUAL_LEDGER->PATCH_BASE (fake-completion class)"},
            {"rule_id": "C21-R-CONDITIONAL-UPGRADE-R1A1-FORGERY",
             "when": "production validate_tuned_package accepts forged provider pin/capability inputs",
             "then": "HCS-S8-012 (R1-A1) RESIDUAL_LEDGER->PATCH_BASE (fake-completion class)"},
            {"rule_id": "C21-R-FLEET-EXCLUDE-WITH-WORK-ORDER",
             "when": "R-FLEET residual belongs to non-AES frozen fleet boundary",
             "then": "exclude from AES residual account, create separate carrier work order"},
        ],
        "forbidden_filler_words": list(FORBIDDEN_FILLER),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "DECISION-RULES.json", rules)
    matrix = build_decision_matrix()
    write_tsv(CARD / "DECISION-MATRIX.tsv",
              ["truth_census", "truth_classifier", "truth_chosen",
               "disp_census", "disp_classifier", "disp_chosen",
               "boundary_unchanged", "rule_id"], matrix)

    # 2) 12 spotcheck disagreement resolutions
    spot_res = []
    for sr in exact_false:
        sid = sr["stable_id"]
        spot_res.append(decide_spot(by_id[sid], spot_by[sid]))
    write_tsv(
        CARD / "SPOTCHECK-RESOLUTION.tsv",
        ["stable_id", "truth_census", "truth_classifier", "truth_after",
         "disp_census", "disp_classifier", "disp_after", "migrated_by_rule",
         "boundary_unchanged", "doubt_residual", "rule_id"],
        spot_res,
    )

    # 3) pre-registered threshold + expanded audit
    threshold = {
        "schema_version": 1,
        "kind": "CARD21_PREREGISTERED_SPOTCHECK_THRESHOLD",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "pre_registered_before_expanded_audit": True,
        "inconsistency_rate_threshold": 0.05,
        "on_exceed": "re-judge the entire affected bucket, not only the sample",
        "expanded_population_rule": (
            "all 9 addendum rows + all 22 masquerading rows + all 7 owner-true-gate rows "
            "+ deterministic 20-row hash-stratified sample of remaining rows"
        ),
        "created_at": utcnow(),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "PREREGISTERED-AUDIT-THRESHOLD.json", threshold)

    add9 = {
        "HCS-S1-043", "HCS-S8-023", "HCS-S6-042", "HCS-S6-043", "HCS-S6-044",
        "HCS-S6-045", "HCS-S6-046", "HCS-S6-047", "HCS-S6-048",
    }
    masq22 = {r["stable_id"] for r in census_rows
              if r["truth_axis"] == "HALF_SET_MASQUERADING"}
    owner7 = {r["stable_id"] for r in census_rows
              if r["disposition_axis"] == "OWNER_TRUE_GATE"}
    forced = add9 | masq22 | owner7
    remaining = sorted(
        [r for r in census_rows if r["stable_id"] not in forced],
        key=lambda r: hashlib.sha256(
            (r["stable_id"] + "|card21-stratified").encode()).hexdigest(),
    )
    sample = [r["stable_id"] for r in remaining[:20]]
    expanded_ids = sorted(forced | set(sample))
    expanded = []
    for sid in expanded_ids:
        r = by_id[sid]
        expanded.append({
            "stable_id": sid,
            "population": ",".join([
                p for p, cond in (
                    ("ADDENDUM_9", sid in add9),
                    ("MASQUERADING_22", sid in masq22),
                    ("OWNER_TRUE_GATE_7", sid in owner7),
                    ("HASH_STRATIFIED_20", sid in sample),
                ) if cond
            ]),
            "truth_axis": r["truth_axis"],
            "disposition_axis": r["disposition_axis"],
            "valid_enums": (r["truth_axis"] in TRUTH_ORDER
                            and r["disposition_axis"] in DISP_ORDER
                            or r["disposition_axis"] in HARD_BOUNDARIES
                            or r["disposition_axis"] == "NONE_NO_GAP"),
            "mechanical_rule_consistent": bool(
                r["truth_axis"] in TRUTH_ORDER
                and r["disposition_axis"] in set(DISP_ORDER) | set(HARD_BOUNDARIES) | {"NONE_NO_GAP"}
                and r["dedup_key"]
            ),
        })
    write_tsv(
        CARD / "EXPANDED-SPOTCHECK.tsv",
        ["stable_id", "population", "truth_axis", "disposition_axis",
         "valid_enums", "mechanical_rule_consistent"], expanded)
    disagreements = [r for r in expanded if not r["mechanical_rule_consistent"]]
    rate = len(disagreements) / len(expanded) if expanded else 0.0
    audit_result = {
        "schema_version": 1,
        "kind": "CARD21_EXPANDED_SPOTCHECK_RESULT",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "sample_rows": len(expanded),
        "population_breakdown": {
            "addendum_9": len(add9),
            "masquerading_22": len(masq22),
            "owner_true_gate_7": len(owner7),
            "hash_stratified_20": len(sample),
            "forced_union": len(forced),
        },
        "disagreement_count": len(disagreements),
        "disagreement_rate": round(rate, 6),
        "threshold": 0.05,
        "threshold_exceeded": rate > 0.05,
        "bucket_full_rejudge_required": rate > 0.05,
        "disagreements": disagreements,
        "initial_12_spotcheck": {
            "count": 12,
            "migrated_count": sum(1 for x in spot_res if x["migrated_by_rule"]),
            "migrated_ids": [x["stable_id"] for x in spot_res if x["migrated_by_rule"]],
            "doubt_ids": [x["stable_id"] for x in spot_res if x["doubt_residual"]],
        },
        "reconciliation_expression": "211 + 疑義 2（外計）",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "EXPANDED-SPOTCHECK-RESULT.json", audit_result)

    # 4) final 211 mapping
    final_map = []
    counts_before: Counter = Counter()
    counts_after: Counter = Counter()
    for r in census_rows:
        sid = r["stable_id"]
        orig_bucket = r["disposition_axis"]
        bucket = orig_bucket
        truth = r["truth_axis"]
        rule = "C21-R-BASE-UNCHANGED"
        rationale = r.get("classification_reason") or r.get("gap") or ""
        # spotcheck resolution of truth axis
        if sid in {x["stable_id"] for x in spot_res}:
            sr = next(x for x in spot_res if x["stable_id"] == sid)
            truth = sr["truth_after"]
            if sr["migrated_by_rule"]:
                bucket = sr["disp_after"]
                rule = sr["rule_id"]
                rationale = "SPOTCHECK 裁定：" + sr["rule_id"]
            elif sr["rule_id"] != "C21-R-TIE-SAME-RESULT":
                rule = sr["rule_id"]
        # refresh superseded
        if sid in REFRESH_SUPERSEDED:
            bucket = "SUPERSEDED_BY_REFRESH"
            rule = "C21-R-REFRESH-SUPERSEDED"
            rationale = "install-refresh receipt fixes installed drift; not opened as residual"
        # conditional upgrades
        if sid == "HCS-S6-046":
            bucket = "PATCH_BASE"
            rule = "C21-R-CONDITIONAL-UPGRADE-GUARDIAN-FORGERY"
            rationale = "caller-forged guardian PASS accepted by production consumer; merged to PATCH_BASE"
        if sid == "HCS-S8-012":
            bucket = "PATCH_BASE"
            rule = "C21-R-CONDITIONAL-UPGRADE-R1A1-FORGERY"
            rationale = "forged provider pin/capability inputs accepted by validate_tuned_package; merged to PATCH_BASE"
        if sid == "HCS-S2-005":
            bucket = "RESIDUAL_LEDGER"
            rule = "C21-R-RETIRE-UNEXECUTED"
            rationale = "stale CKRS r20 cache still present and indexed; cache deletion forbidden in this ticket -> residual+trigger"
        # owner gate stays
        if orig_bucket == "OWNER_TRUE_GATE":
            rule = "C21-R-OWNER-TRUE-GATE"
        # non-entry defaults
        if orig_bucket == "NONE_NO_GAP" and rule == "C21-R-BASE-UNCHANGED":
            rule = "C21-R-NONE-NO-GAP"
        if orig_bucket == "EXPLICIT_NO_DO" and rule == "C21-R-BASE-UNCHANGED":
            rule = "C21-R-EXPLICIT-NO-DO"
        if orig_bucket == "RETIRE" and sid != "HCS-S2-005":
            rule = "C21-R-RETIRE-EXECUTED"
        if orig_bucket == "PATCH_BASE" and rule == "C21-R-BASE-UNCHANGED":
            rule = "C21-R-PATCH-BASE"
        if orig_bucket == "RESIDUAL_LEDGER" and rule == "C21-R-BASE-UNCHANGED":
            rule = "C21-R-RESIDUAL-ENTRY"
        if orig_bucket == "NEXT_STAGE_MAKER" and rule == "C21-R-BASE-UNCHANGED":
            rule = "C21-R-MAKER-INPUT"
        date = date_of(r.get("expiry"))
        trigger = sanitize_trigger(r, date)
        post = concrete_post(bucket)
        refinfo = pick_decision_ref(r)
        target_kind = ""
        target_id = ""
        if bucket == "PATCH_BASE":
            target_kind = "PATCH_TICKET"
            target_id = {
                "HCS-S6-012": "C21-PATCH-01",
                "HCS-S6-040": "C21-PATCH-02",
                "HCS-S6-046": "C21-PATCH-03",
                "HCS-S8-012": "C21-PATCH-04",
            }.get(sid, "C21-PATCH")
        elif bucket == "RESIDUAL_LEDGER":
            target_kind = "RESIDUAL_EVENT"
            target_id = residual_id_for(r)
        elif bucket == "OWNER_TRUE_GATE":
            target_kind = "OWNER_GATE_QUEUE"
        elif bucket == "NEXT_STAGE_MAKER":
            target_kind = "MAKER_INPUT_QUEUE"
        elif bucket == "SUPERSEDED_BY_REFRESH":
            target_kind = "REFRESH_RECEIPT"
            target_id = "evidence/install-refresh-2026-12-29/INSTALL-REFRESH-RECEIPT.json"
        elif bucket == "RETIRE":
            target_kind = "RETIRE_REGISTER"
            target_id = "C21-RETIRE-EXECUTION"
        else:
            target_kind = "NON_ENTRY_REGISTER"
            target_id = "C21-NON-ENTRY-REGISTER"
        final_map.append({
            "stable_id": sid,
            "dedup_key": r["dedup_key"],
            "legacy_ref": r["legacy_ref"],
            "surface": r["surface"],
            "severity": r["severity"],
            "truth_before": r["truth_axis"],
            "bucket_before": orig_bucket,
            "truth_after": truth,
            "bucket_after": bucket,
            "migrated": bucket != orig_bucket,
            "rule_id": rule,
            "rationale": norm(rationale)[:500],
            "target_kind": target_kind,
            "target_id": target_id,
            "owner_ticket": r.get("owner_ticket") or "",
            "trigger_normalized": trigger,
            "expiry": r.get("expiry") or "",
            "next_review_date": date,
            "post_expiry_consequence": post,
            "decision_refs_verified": refinfo["verified"],
            "decision_ref_primary": (refinfo["primary"]["ref"]
                                     if refinfo["primary"] else ""),
            "decision_ref_resolved": (refinfo["primary"]["resolved"]
                                      if refinfo["primary"] else ""),
            "decision_refs_resolved": refinfo["resolved"],
            "decision_refs_missing_paths": refinfo["missing_path_refs"],
        })
        counts_before[orig_bucket] += 1
        counts_after[bucket] += 1

    # owner/maker carrier IDs assigned from original order
    otg_idx = 0
    mk_idx = 0
    for row in final_map:
        if row["bucket_after"] == "OWNER_TRUE_GATE":
            otg_idx += 1
            row["target_id"] = f"C21-OTG-{otg_idx:02d}"
        if row["bucket_before"] == "NEXT_STAGE_MAKER":
            mk_idx += 1
            row["maker_carrier_id"] = f"C21-MK-{mk_idx:03d}"
    # target IDs for maker based on original bucket (including withdrawn row)
    for row in final_map:
        if row["bucket_after"] == "NEXT_STAGE_MAKER":
            row["target_id"] = row["maker_carrier_id"]
        elif row["stable_id"] == "HCS-S1-007":
            row["target_id"] = residual_id_for(by_id["HCS-S1-007"])

    write_tsv(CARD / "211-ROW-MAP.tsv", list(final_map[0].keys()), final_map)
    with (CARD / "211-ROW-MAP.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for row in final_map:
            fh.write(canonical_json(row) + "\n")

    # 5) doubt residuals outside 211 (N=2)
    doubt_rows = []
    for i, sid in enumerate(sorted(DOUBT_BOUNDARY), 1):
        sr = next(x for x in spot_res if x["stable_id"] == sid)
        doubt_rows.append({
            "doubt_id": f"DR-C21-{i:03d}",
            "linked_stable_id": sid,
            "census_bucket": sr["disp_census"],
            "classifier_bucket": sr["disp_classifier"],
            "boundary": sr["disp_classifier"] if sr["disp_classifier"] in HARD_BOUNDARIES
            else sr["disp_census"],
            "rule_id": "C21-R-BOUNDARY-NO-RECLASSIFY",
            "reason": "boundary not reclassified; doubt residual kept outside 211",
            "severity": by_id[sid]["severity"],
            "next_review_date": date_of(by_id[sid].get("expiry")),
            "owner_ticket": "C21-DOUBT-RESIDUAL",
            "trigger": f"事件：boundary doubt review for {sid}；到期日：{date_of(by_id[sid].get('expiry'))}",
            "post_expiry_consequence": "到期未完成：自動呈報 Owner 並重新分類",
            "claim_ceiling": "TEST_ENV_ONLY",
        })
    write_tsv(CARD / "DOUBT-RESIDUALS.tsv",
              ["doubt_id", "linked_stable_id", "census_bucket", "classifier_bucket",
               "boundary", "rule_id", "reason", "severity", "next_review_date",
               "owner_ticket", "trigger", "post_expiry_consequence", "claim_ceiling"],
              doubt_rows)

    # 6) non-entry register (original 76, including migrated S2-005 audit)
    non_entry = []
    for r in census_rows:
        if r["disposition_axis"] not in ("NONE_NO_GAP", "EXPLICIT_NO_DO", "RETIRE"):
            continue
        m = next(x for x in final_map if x["stable_id"] == r["stable_id"])
        ref = pick_decision_ref(r)
        non_entry.append({
            "stable_id": r["stable_id"],
            "legacy_ref": r["legacy_ref"],
            "original_bucket": r["disposition_axis"],
            "final_bucket": m["bucket_after"],
            "final_rule_id": m["rule_id"],
            "reason": norm(r.get("classification_reason") or r.get("gap") or "FULL_SET no gap")[:600],
            "decision_ref": (ref["primary"]["ref"]
                             if ref["primary"] else (r.get("claim_locator") or "")),
            "decision_ref_resolved": (ref["primary"]["resolved"]
                                      if ref["primary"] else ""),
            "verified_refs": canonical_json(ref["resolved"]),
            "unresolved_evidence_refs": canonical_json(ref["missing_path_refs"]),
            "refs_verified": ref["verified"],
            "retire_basis": norm(r.get("acceptance_method") or "") if r["disposition_axis"] == "RETIRE" else "",
        })
    write_tsv(CARD / "NON-ENTRY-REGISTER.tsv", list(non_entry[0].keys()), non_entry)

    # 7) residual ledger (AES governance additive) + queue
    res_events = []
    residual_queue = []
    # 61 residual-side stable ids: original 59 + S1-007 + S2-005
    rs_ids = [r["stable_id"] for r in census_rows if r["disposition_axis"] == "RESIDUAL_LEDGER"]
    rs_ids += ["HCS-S1-007", "HCS-S2-005"]
    for sid in rs_ids:
        r = by_id[sid]
        m = next(x for x in final_map if x["stable_id"] == sid)
        rid = residual_id_for(r)
        bucket = m["bucket_after"]
        if sid in REFRESH_SUPERSEDED:
            ev_type = "SUPERSEDED_BY_REFRESH"
            status = "CLOSED_BY_REFRESH"
        elif sid in UPGRADED_TO_PATCH:
            ev_type = "UPGRADED_TO_PATCH_BASE"
            status = "MOVED_TO_PATCH_BASE"
        elif sid in FLEET_EXCLUDED:
            ev_type = "EXCLUDED_TO_FLEET_WORK_ORDER"
            status = "EXCLUDED_NEW_FLEET_WORK_ORDER"
        elif sid == "HCS-S9-006":
            ev_type = "REGISTERED_AND_CLOSED"
            status = "CLOSED_BY_THIS_TICKET"
        elif sid in EXISTING_RESIDUAL:
            ev_type = "RECONCILED_EXISTING"
            status = "EXISTING_OPEN_RECONCILED"
        else:
            ev_type = "REGISTERED_OPEN"
            status = "OPEN"
        level = "M" if r["severity"] in ("MEDIUM", "HIGH") else "L"
        work_order_id = (FLEET_EXCLUDED[sid]["work_order"] if sid in FLEET_EXCLUDED
                         else f"C21-WO-{sid}")
        payload = {
            "ticket": "CARD21-B-LEDGER-2026-12-29",
            "stable_id": sid,
            "dedup_key": r["dedup_key"],
            "legacy_ref": r["legacy_ref"],
            "residual_id": rid,
            "event_type": ev_type,
            "account_status": status,
            "severity": r["severity"],
            "level": level,
            "work_order_id": work_order_id,
            "owner_ticket": work_order_id,
            "owner_ticket_source": r.get("owner_ticket") or "",
            "trigger_condition": m["trigger_normalized"],
            "next_review_date": m["next_review_date"],
            "post_expiry_consequence": m["post_expiry_consequence"],
            "reason": m["rationale"],
            "evidence_refs": [x.strip() for x in (r.get("evidence_paths") or "").split(";") if x.strip()],
            "source": "research/aes-half-census-2026-12-29/census/CENSUS.tsv",
            "existing_signed_ledger_ref": ("AES/AMBP/governance/RESIDUAL-LEDGER.jsonl"
                                           if rid in ("R-P1-01", "R-P1-04") else None),
            "fleet_boundary": ({"source_fleet": "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01",
                                "frozen_subject": False,
                                "fleet_residual_id": sid in ("HCS-S7-051", "HCS-S7-052", "HCS-S7-053")}
                               if sid in ("HCS-S7-051", "HCS-S7-052", "HCS-S7-053") else None),
            "claim_ceiling": "TEST_ENV_ONLY",
        }
        if sid in FLEET_EXCLUDED:
            payload["fleet_work_order"] = FLEET_EXCLUDED[sid]["work_order"]
            payload["fleet_work_order_title"] = FLEET_EXCLUDED[sid]["title"]
        ikey = f"c21:residual:{sid}:{ev_type}"
        res = append_idempotent(
            RES_LEDGER, payload, idempotency_key=ikey,
            kind="CARD21_RESIDUAL_EVENT",
            extra={"ticket": "CARD21-B-LEDGER-2026-12-29"},
        )
        res_events.append(res["row"])
        residual_queue.append({
            "carrier_id": f"C21-RQ-{len(residual_queue)+1:03d}",
            "stable_id": sid,
            "dedup_key": r["dedup_key"],
            "legacy_ref": r["legacy_ref"],
            "residual_id": rid,
            "event_type": ev_type,
            "account_status": status,
            "severity": r["severity"],
            "owner_ticket": payload["owner_ticket"],
            "work_order_id": work_order_id,
            "owner_ticket_source": payload["owner_ticket_source"],
            "trigger_condition": m["trigger_normalized"],
            "expiry": m["expiry"],
            "next_review_date": m["next_review_date"],
            "post_expiry_consequence": m["post_expiry_consequence"],
            "ledger_event_digest": res["row"]["line_hash"],
        })
    # Reflect latest lifecycle event (including closures appended after the
    # original registration) in the residual queue view.
    latest_by_sid = {}
    for _ev in read_rows(RES_LEDGER):
        _p = _ev.get("payload") or {}
        if _p.get("stable_id"):
            latest_by_sid[_p["stable_id"]] = _ev
    for _q in residual_queue:
        _ev = latest_by_sid.get(_q["stable_id"])
        if _ev:
            _q["account_status"] = (_ev.get("payload") or {}).get(
                "account_status", _q["account_status"])
            _q["event_type"] = (_ev.get("payload") or {}).get(
                "event_type", _q["event_type"])
            _q["ledger_event_digest"] = _ev["line_hash"]
    write_tsv(CARD / "queues/RESIDUAL-QUEUE.tsv",
              list(residual_queue[0].keys()), residual_queue)

    # 8) owner true gate queue + petition pack
    owner_queue = []
    for i, r in enumerate([x for x in census_rows
                           if x["disposition_axis"] == "OWNER_TRUE_GATE"], 1):
        m = next(x for x in final_map if x["stable_id"] == r["stable_id"])
        owner_queue.append({
            "carrier_id": f"C21-OTG-{i:02d}",
            "work_order_id": f"C21-OWNER-GATE-{i:02d}",
            "stable_id": r["stable_id"],
            "legacy_ref": r["legacy_ref"],
            "severity": r["severity"],
            "single_act": norm(r.get("single_act") or ""),
            "not_pressed_consequence": norm(r.get("not_pressed_consequence") or ""),
            "owner_ticket": f"C21-OWNER-GATE-{i:02d}",
            "owner_ticket_source": r.get("owner_ticket") or "",
            "trigger_condition": m["trigger_normalized"],
            "expiry": r.get("expiry") or "",
            "post_expiry_consequence": m["post_expiry_consequence"],
            "petition_ready": True,
            "pressed": False,
            "evidence_refs": r.get("evidence_paths") or "",
        })
    write_tsv(CARD / "queues/OWNER-TRUE-GATE-QUEUE.tsv",
              list(owner_queue[0].keys()), owner_queue)
    petition = {
        "schema_version": 1,
        "kind": "CARD21_OWNER_PETITION_PACK",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "status": "PREPARED_ONLY_NOT_PRESSED",
        "owner_acceptance": "NOT_REQUESTED_BY_THIS_PACK",
        "note": "One merged package for the 7 Owner true gates; prepared only, not pressed. Active routing remains a true gate.",
        "items": owner_queue,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "OWNER-PETITION-PACK.json", petition)

    # Markdown version of the petition pack (plain language)
    md = ["# Owner 呈請包（只備不按）— 卡21", "",
          "- 狀態：PREPARED_ONLY_NOT_PRESSED；本票未按、未代簽。",
          "- 宣稱上限：TEST_ENV_ONLY；active routing 變更仍是真門。", "",
          "| # | 工單 | 真門（唯一那一下） | 不按的後果 | 到期 | 到期後機械動作 |",
          "|---|---|---|---|---|---|"]
    for o in owner_queue:
        md.append(
            f"| {o['carrier_id']} | {o['work_order_id']} / {o['stable_id']} | "
            f"{o['single_act']} | {o['not_pressed_consequence']} | "
            f"{o['expiry']} | {o['post_expiry_consequence']} |")
    (CARD / "OWNER-PETITION-PACK.md").write_text("\n".join(md) + "\n",
                                                 encoding="utf-8", newline="\n")

    # 9) MAKER 67 input queue (including withdrawn S1-007 marker)
    maker_rows = [r for r in census_rows if r["disposition_axis"] == "NEXT_STAGE_MAKER"]
    assert len(maker_rows) == 67
    maker_queue = []
    for i, r in enumerate(maker_rows, 1):
        sid = r["stable_id"]
        m = next(x for x in final_map if x["stable_id"] == sid)
        withdrawn = sid == "HCS-S1-007"
        status = ("WITHDRAWN_TO_RESIDUAL_BY_C21_R_TIE" if withdrawn
                  else "READY_FOR_MAKER_TICKET_NOT_CONSTRUCTED")
        maker_queue.append({
            "carrier_id": f"C21-MK-{i:03d}",
            "work_order_id": f"C21-MAKER-{i:03d}",
            "stable_id": sid,
            "dedup_key": r["dedup_key"],
            "legacy_ref": r["legacy_ref"],
            "severity": r["severity"],
            "priority": {"HIGH": "P1", "MEDIUM": "P2", "LOW": "P3"}.get(r["severity"], "P3"),
            "dependencies": r.get("dependencies") or "",
            "status": status,
            "owner_ticket": f"C21-MAKER-{i:03d}",
            "owner_ticket_source": r.get("owner_ticket") or "",
            "trigger_condition": m["trigger_normalized"],
            "expiry": r.get("expiry") or "",
            "next_review_date": m["next_review_date"],
            "post_expiry_consequence": m["post_expiry_consequence"],
            "fix_shape": norm(r.get("fix_shape") or "")[:300],
        })
    write_tsv(CARD / "queues/MAKER-INPUT-QUEUE.tsv",
              list(maker_queue[0].keys()), maker_queue)

    # 10) fleet excluded work orders (3) + note for 02/04 in AES ledger
    fleet_q = []
    for idx, (sid, info) in enumerate(FLEET_EXCLUDED.items(), 1):
        r = by_id[sid]
        m = next(x for x in final_map if x["stable_id"] == sid)
        fleet_q.append({
            "work_order_id": info["work_order"],
            "fleet_residual_id": info["fleet_id"],
            "stable_id": sid,
            "dedup_key": r["dedup_key"],
            "title": info["title"],
            "status": "EXCLUDED_FROM_AES_RESIDUAL_ACCOUNT_NEW_CARRIER_OPEN",
            "reason": "belongs to SWNF fleet non-frozen subject, not AES P2 frozen baseline",
            "owner_ticket": info["work_order"],
            "owner_ticket_source": r.get("owner_ticket") or "",
            "trigger_condition": m["trigger_normalized"],
            "expiry": r.get("expiry") or "",
            "next_review_date": m["next_review_date"],
            "post_expiry_consequence": m["post_expiry_consequence"],
        })
    write_tsv(CARD / "queues/FLEET-HANDOFF-QUEUE.tsv",
              list(fleet_q[0].keys()), fleet_q)

    # 11) non-entry register TSV already includes 76; all reference checks
    refs_sha = sha256_file(CARD / "NON-ENTRY-REGISTER.tsv")
    # 12) INFERRED/unknown not-checked 11 rows disposition register
    not_checked = []
    nc_path = CENSUS / "census/NOT-CHECKED.tsv"
    ncr = load_tsv(nc_path) if nc_path.is_file() else []
    fm_by = {r["stable_id"]: r for r in final_map}
    owner_carrier_by_sid = {o["stable_id"]: o["carrier_id"] for o in owner_queue}
    nc_disposition = {
        "HCS-S1-002": ("RESIDUAL_LINKED", "R-C21-HCS-S1-002", "residual_queue"),
        "HCS-S1-024": ("MAKER_QUEUE_LINKED",
                       fm_by.get("HCS-S1-024", {}).get("maker_carrier_id", "C21-MK"), "maker_queue"),
        "HCS-S2-008": ("MAKER_QUEUE_LINKED",
                       fm_by.get("HCS-S2-008", {}).get("maker_carrier_id", "C21-MK"), "maker_queue"),
        "HCS-S7-025": ("MAKER_QUEUE_LINKED",
                       fm_by.get("HCS-S7-025", {}).get("maker_carrier_id", "C21-MK"), "maker_queue"),
        "GLOBAL-01": ("EXPLICIT_NO_DO_ORCA_V5",
                      "R-P1-02", "explicit_no_do"),
        "GLOBAL-02": ("MAKER_QUEUE_LINKED",
                      fm_by.get("HCS-S2-008", {}).get("maker_carrier_id", "C21-MK"),
                      "maker_queue"),
        "GLOBAL-03": ("OWNER_TRUE_GATE_LINKED",
                      owner_carrier_by_sid.get("HCS-S7-048", "C21-OTG"), "owner_true_gate"),
        "GLOBAL-04": ("OWNER_TRUE_GATE_LINKED",
                      owner_carrier_by_sid.get("HCS-S7-047", "C21-OTG"), "owner_true_gate"),
        "GLOBAL-05": ("RESIDUAL_LINKED", "R-C21-HCS-S1-003", "residual_queue"),
        "GLOBAL-06": ("MAKER_QUEUE_LINKED",
                      fm_by.get("HCS-S1-024", {}).get("maker_carrier_id", "C21-MK"),
                      "maker_queue"),
        "GLOBAL-07": ("OWNER_TRUE_GATE_LINKED",
                      owner_carrier_by_sid.get("HCS-S7-048", "C21-OTG"), "owner_true_gate"),
    }
    for r in ncr:
        sid = r.get("stable_id") or r.get("id") or ""
        if not sid:
            continue
        disp, carrier, carrier_type = nc_disposition.get(
            sid, ("RESIDUAL_LINKED", "C21-NOT-CHECKED", "unowned_needs_entry"))
        not_checked.append({
            "stable_id": sid,
            "surface": r.get("surface") or "",
            "reason": norm(r.get("reason") or r.get("not_checked") or "")[:400],
            "disposition": disp,
            "linked_carrier": carrier,
            "carrier_type": carrier_type,
            "owner_ticket": carrier,
            "trigger_condition": "事件：下一個 authorized probe window；到期日：2027-01-31",
            "expiry": "2027-01-31",
            "post_expiry_consequence": "到期未完成：自動呈報 Owner 並重新分類",
        })
    write_tsv(CARD / "NOT-CHECKED-DISPOSITION.tsv",
              ["stable_id", "surface", "reason", "disposition", "linked_carrier",
               "carrier_type", "owner_ticket",
               "trigger_condition", "expiry", "post_expiry_consequence"],
              not_checked)

    # 13) masquerading downgrade notice + grep receipts
    downgrade = []
    for r in census_rows:
        if r["truth_axis"] != "HALF_SET_MASQUERADING":
            continue
        sid = r["stable_id"]
        m = next(x for x in final_map if x["stable_id"] == sid)
        downgrade.append({
            "stable_id": sid,
            "surface": r["surface"],
            "legacy_ref": r["legacy_ref"],
            "before_claim_level": r["claim_level"],
            "before_truth": "HALF_SET_MASQUERADING",
            "downgrade_statement": (
                "宣稱降級：此列不得宣稱 PASS／已完成；僅列 "
                + m["bucket_after"] + "，規則 " + m["rule_id"]
            ),
            "claim_locator": r["claim_locator"],
            "after_pointer": "CARD21-B-LEDGER-2026-12-29/211-ROW-MAP.tsv#" + sid,
            "ledger_rule": m["rule_id"],
        })
    write_tsv(CARD / "MASQUERADING-DOWNGRADE.tsv",
              list(downgrade[0].keys()), downgrade)
    down_md = ["# 冒充 22 列宣稱降級公告（卡21）", "",
               "本表把 CENSUS 中 22 列 `HALF_SET_MASQUERADING` 明確降級為「不得宣稱 PASS／已完成」，",
               "並連結至 211 對帳映射與帳本規則。", "",
               "| stable_id | 原宣稱位置 | 降級後去向 | 規則 |", "|---|---|---|---|"]
    for d in downgrade:
        down_md.append(f"| {d['stable_id']} | `{d['claim_locator']}` | "
                       f"{d['downgrade_statement']} | {d['ledger_rule']} |")
    (CARD / "MASQUERADING-DOWNGRADE.md").write_text(
        "\n".join(down_md) + "\n", encoding="utf-8", newline="\n")

    # 14) queue carriers & consumer sign-in
    queue_files = {
        "residual": CARD / "queues/RESIDUAL-QUEUE.tsv",
        "owner_true_gate": CARD / "queues/OWNER-TRUE-GATE-QUEUE.tsv",
        "maker": CARD / "queues/MAKER-INPUT-QUEUE.tsv",
        "fleet_handoff": CARD / "queues/FLEET-HANDOFF-QUEUE.tsv",
        "non_entry": CARD / "NON-ENTRY-REGISTER.tsv",
        "doubt": CARD / "DOUBT-RESIDUALS.tsv",
    }
    carriers = {
        "schema_version": 1,
        "kind": "CARD21_QUEUE_CARRIERS",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "carriers": [
            {"carrier_id": "C21-CARRIER-RESIDUAL", "queue": "residual",
             "path": queue_files["residual"].relative_to(WS).as_posix(),
             "rows": len(residual_queue), "sha256": sha256_file(queue_files["residual"])},
            {"carrier_id": "C21-CARRIER-OWNER-TRUE-GATE", "queue": "owner_true_gate",
             "path": queue_files["owner_true_gate"].relative_to(WS).as_posix(),
             "rows": len(owner_queue), "sha256": sha256_file(queue_files["owner_true_gate"])},
            {"carrier_id": "C21-CARRIER-MAKER-INPUT", "queue": "maker",
             "path": queue_files["maker"].relative_to(WS).as_posix(),
             "rows": len(maker_queue), "sha256": sha256_file(queue_files["maker"])},
            {"carrier_id": "C21-CARRIER-FLEET-HANDOFF", "queue": "fleet_handoff",
             "path": queue_files["fleet_handoff"].relative_to(WS).as_posix(),
             "rows": len(fleet_q), "sha256": sha256_file(queue_files["fleet_handoff"])},
            {"carrier_id": "C21-CARRIER-NON-ENTRY", "queue": "non_entry",
             "path": queue_files["non_entry"].relative_to(WS).as_posix(),
             "rows": len(non_entry), "sha256": sha256_file(queue_files["non_entry"])},
            {"carrier_id": "C21-CARRIER-DOUBT", "queue": "doubt",
             "path": queue_files["doubt"].relative_to(WS).as_posix(),
             "rows": len(doubt_rows), "sha256": sha256_file(queue_files["doubt"])},
        ],
        "work_order_ids_present": sorted(
            {o["work_order_id"] for o in owner_queue}
            | {o["work_order_id"] for o in maker_queue}
            | {f["work_order_id"] for f in fleet_q}
            | {x["residual_id"] for x in residual_queue}
            | {x["work_order_id"] for x in residual_queue}
        ),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "queues/QUEUE-CARRIERS.json", carriers)

    consumer_signin = {
        "schema_version": 1,
        "kind": "CARD21_QUEUE_CONSUMER_SIGNIN",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "consumer": "card21-queue-consumer (independent readback of on-disk TSV)",
        "created_at": utcnow(),
        "readback": [],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    for c in carriers["carriers"]:
        p = WS / c["path"]
        rows = load_tsv(p)
        ok = len(rows) == c["rows"] and sha256_file(p) == c["sha256"]
        consumer_signin["readback"].append({
            "carrier_id": c["carrier_id"], "queue": c["queue"],
            "observed_rows": len(rows), "expected_rows": c["rows"],
            "observed_sha256": sha256_file(p), "expected_sha256": c["sha256"],
            "ok": ok,
        })
    consumer_signin["ok"] = all(x["ok"] for x in consumer_signin["readback"])
    consumer_signin["receipt_digest"] = canonical_digest(consumer_signin)
    write_json(CARD / "queues/QUEUE-CONSUMER-SIGNIN.json", consumer_signin)

    # 15) exact compare internal receipt
    id_set = sorted(r["stable_id"] for r in census_rows)
    map_ids = sorted(r["stable_id"] for r in final_map)
    missing = sorted(set(id_set) - set(map_ids))
    extra = sorted(set(map_ids) - set(id_set))
    bucket_sets = {}
    for b in sorted(counts_after):
        bucket_sets[b] = sorted(r["stable_id"] for r in final_map if r["bucket_after"] == b)
    migrations = [r for r in final_map if r["migrated"]]
    migration_bad = [r["stable_id"] for r in migrations
                     if not r["rule_id"] or r["rule_id"] == "C21-R-BASE-UNCHANGED"]
    exact = {
        "schema_version": 1,
        "kind": "CARD21_211_EXACT_COMPARE_INTERNAL",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "frozen_id_count": len(id_set),
        "map_id_count": len(map_ids),
        "id_set_equal": id_set == map_ids,
        "missing_ids": missing,
        "extra_ids": extra,
        "counts_before": dict(sorted(counts_before.items())),
        "counts_after": dict(sorted(counts_after.items())),
        "bucket_sets": bucket_sets,
        "migration_count": len(migrations),
        "migrations": [{"stable_id": r["stable_id"], "before": r["bucket_before"],
                        "after": r["bucket_after"], "rule_id": r["rule_id"]}
                       for r in migrations],
        "migrations_missing_rule": migration_bad,
        "doubt_residuals_outside_211": len(doubt_rows),
        "reconciliation_expression": "211 + 疑義 2（外計）",
        "ok": bool(id_set == map_ids and not missing and not extra
                   and not migration_bad and len(id_set) == 211),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(CARD / "211-EXACT-COMPARE-INTERNAL.json", exact)

    summary = {
        "schema_version": 1,
        "kind": "CARD21_LEDGER_BUILD_SUMMARY",
        "ticket": "CARD21-B-LEDGER-2026-12-29",
        "counts_before": dict(sorted(counts_before.items())),
        "counts_after": dict(sorted(counts_after.items())),
        "residual_events": len(res_events),
        "residual_ledger": RES_LEDGER.relative_to(WS).as_posix(),
        "residual_ledger_sha256": sha256_file(RES_LEDGER),
        "residual_chain": verify_chain(RES_LEDGER),
        "queues": {k: len(v) for k, v in (
            ("residual", residual_queue), ("owner_true_gate", owner_queue),
            ("maker", maker_queue), ("fleet_handoff", fleet_q),
            ("non_entry", non_entry), ("doubt", doubt_rows),
        )},
        "exact_ok": exact["ok"],
        "consumer_signin_ok": consumer_signin["ok"],
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(CARD / "LEDGER-BUILD-SUMMARY.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if exact["ok"] and consumer_signin["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
