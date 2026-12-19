"""JIT governance gates for the web-muse profile.

Exploration is free; governance is applied just-in-time at three gates:
fetch (host approval at first fetch), claim (post-draft claim binding with
append-only NEEDS_EVIDENCE markers), and delivery (evidence-verify +
independence + adversarial challenge, fail-closed). Every gate event is
recorded in a hash-chained append-only ledger (jit-ledger.jsonl); tampering
is detected and gates fail closed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .util import WebMuseError, canonical_sha256, sha256_bytes, utc_now

LEDGER_NAME = "jit-ledger.jsonl"
CLAIMS_NAME = "jit-claims.json"
DRAFT_NAME = "jit-draft.md"

_NUMERIC = re.compile(r"\d")
_SENTENCE_SPLIT = re.compile(r"(?<=[。！？.!?])\s+|\n+")


def ledger_append(task_dir: Path, event: str, **fields) -> dict:
    """Append one hash-chained event; verifies the existing chain first."""
    entries = ledger_read(task_dir)
    prev = entries[-1]["hash"] if entries else "GENESIS"
    entry = {"seq": len(entries) + 1, "at": utc_now(), "event": event,
             "prev_hash": prev, **fields}
    entry["hash"] = canonical_sha256(entry)
    path = Path(task_dir) / LEDGER_NAME
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    return entry


def ledger_read(task_dir: Path) -> list[dict]:
    """Read and verify the hash chain; raise JIT_LEDGER_TAMPERED on mismatch."""
    path = Path(task_dir) / LEDGER_NAME
    if not path.is_file():
        return []
    entries = []
    prev = "GENESIS"
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            raise WebMuseError("JIT_LEDGER_TAMPERED",
                               f"ledger line {i} is not valid JSON", 409) from exc
        claimed = entry.get("hash")
        body = {k: v for k, v in entry.items() if k != "hash"}
        if (entry.get("seq") != i or entry.get("prev_hash") != prev
                or claimed != canonical_sha256(body)):
            raise WebMuseError("JIT_LEDGER_TAMPERED",
                               f"ledger chain broken at line {i}", 409)
        prev = claimed
        entries.append(entry)
    return entries


def extract_claims(draft_md: str) -> list[dict]:
    """Deterministic extraction: sentences carrying a numeric token.

    This is a floor, not semantic entailment: operators may register
    additional claims explicitly. Extracted claims start unsupported and
    therefore open NEEDS_EVIDENCE markers until bound to snapshots.
    """
    claims = []
    seen = set()
    in_sources = False
    for raw_line in (draft_md or "").splitlines():
        if raw_line.lstrip().startswith("#"):
            in_sources = any(k in raw_line for k in
                             ("來源清單", "來源列表", "References",
                              "Bibliography"))
            continue
        if in_sources:
            continue
        for raw in _SENTENCE_SPLIT.split(raw_line):
            text = raw.strip().lstrip("#>-* ").strip()
            if text.startswith(("http://", "https://")):
                continue  # bare source-list URL, not a claim
            if len(text) < 8 or not _NUMERIC.search(text) or text in seen:
                continue
            seen.add(text)
            claims.append({
                "claim_id": f"J{len(claims) + 1}",
                "text": text,
                "material": True,
                "quantitative": True,
                "support": [],
                "extracted": "numeric_sentence",
            })
    return claims


def reconcile_markers(existing: list[dict], claims: list[dict],
                      supported_ids: set[str],
                      downgrade_ids: set[str]) -> list[dict]:
    """Append-only marker lifecycle: OPEN -> RESOLVED | DOWNGRADED.

    Markers are never deleted. A claim that disappears keeps its marker
    (flagged claim_removed); a supported claim resolves its marker; an
    explicitly downgraded claim keeps its marker as DOWNGRADED.
    """
    markers = [dict(m) for m in existing]
    by_id = {m["claim_id"]: m for m in markers}
    present = {c["claim_id"] for c in claims}
    for claim in claims:
        cid = claim["claim_id"]
        marker = by_id.get(cid)
        if marker and marker["status"] in ("RESOLVED", "DOWNGRADED"):
            changed = marker.get("text") not in (None, claim.get("text", ""))
            lost_support = marker["status"] == "RESOLVED" and cid not in supported_ids
            unreaffirmed = (marker["status"] == "DOWNGRADED"
                            and cid not in downgrade_ids)
            if changed or lost_support or unreaffirmed:
                marker["status"] = "OPEN"
                marker["reopened_at"] = utc_now()
                marker["reopen_reason"] = (
                    "claim_text_changed" if changed else
                    "support_removed" if lost_support else
                    "downgrade_not_reaffirmed")
                marker["text"] = claim.get("text", "")
        if cid in supported_ids:
            if marker and marker["status"] == "OPEN":
                marker["status"] = "RESOLVED"
                marker["resolved_at"] = utc_now()
                marker.pop("claim_removed", None)
            continue
        if cid in downgrade_ids:
            if marker is None:
                marker = {"claim_id": cid, "kind": "NEEDS_EVIDENCE",
                          "text": claim.get("text", ""), "status": "OPEN",
                          "created_at": utc_now()}
                markers.append(marker)
                by_id[cid] = marker
            if marker["status"] == "OPEN":
                marker["status"] = "DOWNGRADED"
                marker["downgraded_at"] = utc_now()
            continue
        if marker is None:
            marker = {"claim_id": cid, "kind": "NEEDS_EVIDENCE",
                      "text": claim.get("text", ""), "status": "OPEN",
                      "created_at": utc_now()}
            markers.append(marker)
            by_id[cid] = marker
        elif marker["status"] == "OPEN":
            marker.pop("claim_removed", None)
    for marker in markers:
        if marker["status"] == "OPEN" and marker["claim_id"] in downgrade_ids:
            marker["status"] = "DOWNGRADED"
            marker["downgraded_at"] = utc_now()
        if marker["status"] == "OPEN" and marker["claim_id"] not in present:
            marker["claim_removed"] = True
    return markers


def draft_digest(draft_md: str) -> str:
    return sha256_bytes((draft_md or "").encode("utf-8"))


# --- Evidence classes (intake leg, blueprint v2 R8) ---
DIRECT_FETCH = "DIRECT_FETCH"
OPERATOR_FED = "OPERATOR_FED_NOT_DIRECT_FETCH"
LOCAL_SOURCE_CLASS = "LOCAL_SOURCE"


def evidence_class_of_record(rec: dict) -> str:
    """Evidence class is derived from retrieval provenance, never caller-set.

    Intake records must carry the operator-fed label in every field; any
    inconsistency is treated as tampering by the caller of this helper
    when cross-checking against the ledger.
    """
    if rec.get("source") == "operator_fed_intake":
        return OPERATOR_FED
    if rec.get("source") == "local":
        return LOCAL_SOURCE_CLASS
    return DIRECT_FETCH


def evidence_class_counts(classes) -> dict:
    counts = {DIRECT_FETCH: 0, OPERATOR_FED: 0, LOCAL_SOURCE_CLASS: 0}
    for cls in classes:
        counts[cls] = counts.get(cls, 0) + 1
    return counts


# --- JIT+ program gate (blueprint v3): floors/chapters/URLs/budget ---
# Controlled high allowance = 2-3x native single-research cost.
# Native baseline (measured): ~25-30 searches, 15-20 opens, 2-5 min.
# Caps = 3x baseline; floors = 2x投入 target for searches/opens.
JIT_PLUS_BUDGET = {"wall_seconds": 900, "searches": 90, "opens": 60,
                   "intake_sources": 60, "parallel_lanes": 4,
                   "adversarial_rounds": 1, "gap_rounds": 2}
JIT_PLUS_FLOORS = {"searches": 50, "opens": 30, "intake_sources": 15,
                   "primary_sources": 8, "independent_measurements": 2}
# Mode-calibrated floors (2026-12-19 measured: native selection task
# ~6 searches/2 opens; r5 arm 16/16 tied native quality; flat 50/30
# unreachable and not quality-linked). No-plan legacy keeps flat floors.
MODE_FLOORS = {
    "thin": {"searches": 0, "opens": 0, "intake_sources": 6,
             "primary_sources": 0, "independent_measurements": 0},
    "quick": {"searches": 8, "opens": 5, "intake_sources": 6,
              "primary_sources": 2, "independent_measurements": 0},
    "adaptive": {"searches": 16, "opens": 12, "intake_sources": 12,
                 "primary_sources": 4, "independent_measurements": 1},
    "standard": {"searches": 24, "opens": 16, "intake_sources": 15,
                 "primary_sources": 6, "independent_measurements": 2},
    "exhaustive": {"searches": 50, "opens": 30, "intake_sources": 20,
                   "primary_sources": 8, "independent_measurements": 2},
}
MODE_LOW_QUALITY_CAP = {"thin": 1.0, "quick": 0.5, "adaptive": 0.4,
                        "standard": 0.35, "exhaustive": 0.25}
# Mode cost caps: keep total within ~4x native (~6 searches baseline).
MODE_REPORT_MIN_BYTES = {"thin": 0, "quick": 4000, "adaptive": 9000,
                         "standard": 11000, "exhaustive": 14000}
MODE_BUDGET = {
    "thin": {"searches": 30, "opens": 20},
    "quick": {"searches": 16, "opens": 10},
    "adaptive": {"searches": 28, "opens": 24},
    "standard": {"searches": 40, "opens": 32},
    "exhaustive": {"searches": 90, "opens": 60},
}
JIT_PLUS_CHAPTERS = {
    "chapter_architecture": ("架構", "機制"),
    "chapter_claims_grading": ("宣稱", "分級"),
    "chapter_contradictions": ("矛盾", "爭議"),
    "chapter_operations_risk": ("維運", "風險"),
    "chapter_scenarios": ("適用場景", "場景矩陣"),
    "chapter_reference": ("參考架構", "決策樹"),
    "chapter_verification": ("驗證協定", "POC", "bake-off", "切換門檻"),
    "chapter_evidence_gaps": ("證據缺口", "缺口清單"),
}
NON_WAIVABLE = {"intake_count_mismatch", "primary_exceeds_sources",
                "meta_invalid", "floor_intake_sources",
                "source_urls_missing", "source_quality_undeclared",
                "material_support_quality", "primary_exceeds_quality",
                "independent_exceeds_quality", "claim_gate_stale"}
WAIVE_CAP = 2

# --- Source quality (blueprint v4) ---
# Operator declares at intake; heuristics only flag suspicious
# declarations for disclosure, never auto-reclassify or fully verify.
SOURCE_QUALITIES = ("CURRENT_PRIMARY", "LEGACY", "THIRD_PARTY_SUMMARY",
                    "INDEPENDENT_MEASUREMENT", "COMPETITOR")
LOW_QUALITY = ("LEGACY", "THIRD_PARTY_SUMMARY")
LOW_QUALITY_RATIO_CAP = 0.25
UNDECLARED = "UNDECLARED"
_LEGACY_HINT = re.compile(
    r"legacy|deprecated|old[-_/ ]?version|/v0\.\d|/0\.\d+\.x?/|"
    r"/v[12](\.\d+)?/|docs?[-_/]?(1|2)\.x\b|end[- ]of[- ]life|\beol\b", re.I)
_THIRD_PARTY_HINT = re.compile(
    r"medium\.com|dev\.to|hashnode|substack|blogspot|wordpress\.com|"
    r"top[- ]?\d+|best[- ]\w+[- ]tools|ultimate guide|"
    r"comparison guide|alternatives?\b.*\b20\d\d\b|最佳|彙整|懶人包", re.I)


def normalize_url_key(url: str) -> str:
    """Dedup key: strip fragment/tracking/default-port/trailing slash."""
    from urllib.parse import parse_qsl, urlencode, urlsplit
    try:
        p = urlsplit(url or "")
    except ValueError:
        return (url or "").strip().lower()
    host = (p.hostname or "").lower()
    port = p.port
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    path = p.path.rstrip("/") or "/"
    query = urlencode([(k, v) for k, v in parse_qsl(p.query)
                       if not k.lower().startswith(("utm_", "fbclid",
                                                    "gclid"))])
    return f"{p.scheme.lower()}://{netloc}{path}" + (
        f"?{query}" if query else "")


def suspicious_quality(url: str, title: str, declared: str):
    """Heuristic cross-check: returns reason or None. Disclosure only."""
    blob = f"{url or ''} {title or ''}"
    if declared == "CURRENT_PRIMARY" and _LEGACY_HINT.search(blob):
        return "declared CURRENT_PRIMARY but URL/title looks legacy"
    if declared == "CURRENT_PRIMARY" and _THIRD_PARTY_HINT.search(blob):
        return ("declared CURRENT_PRIMARY but URL/title looks like "
                "third-party summary/SEO")
    if declared == "INDEPENDENT_MEASUREMENT" and _THIRD_PARTY_HINT.search(blob):
        return ("declared INDEPENDENT_MEASUREMENT but URL/title looks "
                "like third-party summary")
    return None


def source_quality_summary(records: list[dict]) -> dict:
    """records: [{url,title,source_quality}] deduped by caller."""
    counts = {q: 0 for q in SOURCE_QUALITIES}
    counts[UNDECLARED] = 0
    suspicious = []
    for r in records:
        q = r.get("source_quality")
        if q not in SOURCE_QUALITIES:
            q = UNDECLARED
        counts[q] += 1
        reason = suspicious_quality(r.get("url"), r.get("title"), q)
        if reason:
            suspicious.append({"url": r.get("url"), "declared": q,
                               "reason": reason})
    total = len(records)
    low = sum(counts[q] for q in LOW_QUALITY)
    declared = total - counts[UNDECLARED]
    return {"counts": counts, "total": total, "declared": declared,
            "gate_applied": declared > 0,
            "low_quality": low,
            "low_quality_ratio": (low / total) if total else 0.0,
            "ratio_cap": LOW_QUALITY_RATIO_CAP,
            "suspicious": suspicious}


def _meta_int(meta: dict, *keys):
    for k in keys:
        v = meta.get(k)
        if isinstance(v, bool):
            continue
        if isinstance(v, int):
            return v
        if isinstance(v, list):
            return len(v)
    return None


def jit_plus_check(draft_md: str, meta, intake_urls: list[str],
                   local_records: int = 0, waive=None,
                   intake_records: list[dict] | None = None,
                   claim_supports: list[dict] | None = None,
                   claim_gate_stale: bool = False, mode: str | None = None) -> dict:
    """Controlled high-allowance gate. Operator declares META counts;
    intake count/URLs are cross-checked against the ledger records.
    Failures are listed; --waive items are disclosed, integrity items
    cannot be waived."""
    failures, waived = [], []
    waive_set = set(waive or [])

    def fail(item, detail):
        if (item in waive_set and item not in NON_WAIVABLE
                and not item.startswith("budget_")
                and len(waived) < WAIVE_CAP):
            waived.append(item)
        else:
            failures.append({"item": item, "detail": detail})

    if not isinstance(meta, dict):
        return {"ok": False, "waived": [],
                "failures": [{"item": "meta_invalid",
                              "detail": "META must be a JSON object"}],
                "counts": {}}
    counts = {
        "searches": _meta_int(meta, "searches", "search_count"),
        "opens": _meta_int(meta, "opens", "open_count"),
        "primary_sources": _meta_int(meta, "primary_sources",
                                     "primary_source_count"),
        "independent_measurements": _meta_int(
            meta, "independent_measurements"),
        "parallel_lanes": _meta_int(meta, "parallel_lanes") or 1,
        "adversarial_rounds": _meta_int(meta, "adversarial_rounds") or 0,
        "gap_rounds": _meta_int(meta, "gap_rounds") or 0,
        "wall_seconds": _meta_int(meta, "wall_seconds",
                                  "duration_seconds"),
        "intake_sources": len(set(intake_urls)),
    }
    declared_intake = _meta_int(meta, "intake_sources",
                                "intake_source_count")
    if declared_intake is not None and declared_intake != len(set(intake_urls)):
        fail("intake_count_mismatch",
             f"declared {declared_intake} != ledger {len(set(intake_urls))}")
    if (counts["primary_sources"] is not None
            and counts["primary_sources"] > len(set(intake_urls)) + local_records):
        fail("primary_exceeds_sources",
             "primary_sources exceeds registered sources")
    floors = MODE_FLOORS.get(mode, JIT_PLUS_FLOORS)
    for key, floor in floors.items():
        if counts.get(key) is None or counts[key] < floor:
            fail(f"floor_{key}", f"{key}={counts.get(key)} < floor {floor}")
    budget = dict(JIT_PLUS_BUDGET)
    budget.update(MODE_BUDGET.get(mode, {}))
    for key, cap in budget.items():
        if counts.get(key) is not None and counts[key] > cap:
            fail(f"budget_{key}", f"{key}={counts[key]} > cap {cap}; "
                                   "stop and disclose overrun")
    if (counts["independent_measurements"] is not None
            and counts["independent_measurements"]
            > len(set(intake_urls)) + local_records):
        fail("independent_exceeds_sources",
             "independent_measurements exceeds registered sources")
    if counts["wall_seconds"] is None or counts["wall_seconds"] <= 0:
        fail("budget_wall_seconds", "wall_seconds required positive int")
    if mode in ("adaptive", "standard", "exhaustive"):
        if not ("VERIFIED" in draft_md and "INSUFFICIENT" in draft_md):
            fail("grading_table_missing",
                 "report must embed claim grading results "
                 "(VERIFIED/INSUFFICIENT table), not method only")
        if "導入" not in draft_md and "決策順序" not in draft_md:
            fail("decision_path_missing",
                 "report must include decision narrative / adoption path")
        if not (("工作負載" in draft_md or "假設" in draft_md)
                and ("$" in draft_md or "NT$" in draft_md
                     or "美元" in draft_md)):
            fail("cost_model_missing",
                 "report must include same-workload cost model "
                 "with stated assumptions and currency figures")
    if mode in MODE_REPORT_MIN_BYTES:
        rb = len(draft_md.encode("utf-8"))
        if rb < MODE_REPORT_MIN_BYTES[mode]:
            fail("report_too_thin",
                 f"report {rb} bytes < {MODE_REPORT_MIN_BYTES[mode]}; "
                 "lane findings must reflux into report body")
        import re as _re
        nums = 999 if mode == "thin" else len(_re.findall(r"\d+(?:\.\d+)?\s*(?:%|x|倍|美元|\$|k|M|萬|億)", draft_md))
        if nums < 25:
            fail("numeric_density_low",
                 f"quantitative anchors {nums} < 25; reflux lane numbers")
    if mode != "thin" and counts["adversarial_rounds"] < 1:
        fail("adversarial_round", "one adversarial round required")
    if mode != "thin" and counts["gap_rounds"] < 1:
        fail("gap_round", "at least one gap-fill round required")
    local = meta.get("local_leg") if isinstance(meta.get("local_leg"),
                                                dict) else {}
    if mode != "thin" and not (_meta_int(local, "qmd_vsearch_rounds") or 0) >= 1:
        fail("local_qmd", "QMD vsearch local leg >=1 round required")
    if mode != "thin" and not (_meta_int(local, "ckrs_local_search_rounds") or 0) >= 1:
        fail("local_ckrs", "CKRS local/memory search >=1 round required")
    local_hits = _meta_int(local, "local_hits") or 0
    if local_hits == 0 and local.get("no_hit_disclosed") is not True:
        fail("local_disclosure",
             "local leg no-hit must be disclosed explicitly")
    if local_hits > 0 and local_records == 0 and local.get("hits_in_intake_disclosed") is not True:
        fail("local_evidence_missing",
             "declared local hits but no LOCAL_SOURCE records; feed hits "
             "as local evidence or disclose hits_in_intake_disclosed")
    sections, current = [], None
    for line in (draft_md or "").splitlines():
        if line.lstrip().startswith("#"):
            current = [line, 0]
            sections.append(current)
        elif current is not None:
            current[1] += len(line.strip())
    used = set()
    for item, keywords in JIT_PLUS_CHAPTERS.items():
        hit = next((i for i, (h, body) in enumerate(sections)
                    if i not in used and body >= 20
                    and any(k in h for k in keywords)), None)
        if hit is None:
            fail(item, f"missing distinct chapter heading with body "
                       f"({'/'.join(keywords)})")
        else:
            used.add(hit)
    missing_urls = [u for u in intake_urls if u not in (draft_md or "")]
    if missing_urls:
        fail("source_urls_missing",
             f"{len(missing_urls)} intake source URLs absent from draft "
             "source list (report must be traceable by itself)")
    # Source-quality gate (v4). Fully undeclared = legacy compat, gate
    # not applied but disclosed; partial declaration fails closed.
    quality = source_quality_summary(intake_records or [])
    if meta.get("source_quality_gate") is True and not quality["gate_applied"]:
        fail("source_quality_undeclared",
             "META declares source_quality_gate but no intake source "
             "declares source_quality (JIT+ must declare all)")
        quality["gate_applied"] = True
    if quality["gate_applied"]:
        if quality["counts"][UNDECLARED]:
            fail("source_quality_undeclared",
                 f"{quality['counts'][UNDECLARED]} intake sources lack "
                 "source_quality declaration (partial declaration "
                 "not allowed)")
        cap = MODE_LOW_QUALITY_CAP.get(mode, LOW_QUALITY_RATIO_CAP)
        if quality["low_quality_ratio"] > cap:
            fail("source_quality_ratio",
                 f"LEGACY+THIRD_PARTY_SUMMARY "
                 f"{quality['low_quality']}/{quality['total']}="
                 f"{quality['low_quality_ratio']:.0%} > cap {cap:.0%}")
        if quality["suspicious"]:
            fail("source_quality_suspicious",
                 f"{len(quality['suspicious'])} suspicious source_quality "
                 "declarations (heuristic; waive to disclose-accept): "
                 + "; ".join(s["url"] or "?" for s in quality["suspicious"]))
        if claim_gate_stale:
            fail("claim_gate_stale",
                 "claim gate draft_sha256 does not match current draft; "
                 "rerun jit-claims")
        if claim_supports is None:
            fail("material_support_quality",
                 "no claim gate registered; material support quality "
                 "cannot be verified (run jit-claims first)")
        bad_claims = []
        for cs in claim_supports or []:
            if not cs.get("material") or cs.get("downgraded"):
                continue
            quals = cs.get("support_qualities") or []
            if not any(q in ("CURRENT_PRIMARY",
                             "INDEPENDENT_MEASUREMENT") for q in quals):
                bad_claims.append(str(cs.get("claim_id")))
        if bad_claims:
            fail("material_support_quality",
                 "material claims lacking CURRENT_PRIMARY/"
                 "INDEPENDENT_MEASUREMENT support: "
                 + ", ".join(bad_claims))
        if (counts["primary_sources"] is not None
                and counts["primary_sources"]
                > quality["counts"]["CURRENT_PRIMARY"] + local_records):
            fail("primary_exceeds_quality",
                 "META primary_sources exceeds CURRENT_PRIMARY count")
        if (counts["independent_measurements"] is not None
                and counts["independent_measurements"]
                > quality["counts"]["INDEPENDENT_MEASUREMENT"]):
            fail("independent_exceeds_quality",
                 "META independent_measurements exceeds "
                 "INDEPENDENT_MEASUREMENT count")
    return {"ok": not failures, "failures": failures, "waived": waived,
            "counts": counts, "source_quality": quality,
            "budget": budget, "floors": floors, "mode": mode}
