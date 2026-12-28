"""C07 evidence verification, challenge, durable vault, proposals and evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from ckrs_runtime.core import (
    CliError, PLUGIN_ROOT, SCHEMA_VERSION, canonical_bytes, read_file_checked,
    read_json, resolve_product_root, sha256_bytes, utc_now, write_json_atomic,
)
from ckrs_runtime import r5_contracts as r5


PRODUCT_ROOT = resolve_product_root()
CLI = PLUGIN_ROOT / "scripts" / "ckrs.py"
DEFAULT_DATASET = PRODUCT_ROOT / "evaluation" / "benchmark" / "dataset.json"
OUTCOMES = {
    "HIT", "NO_MATCH", "UNAVAILABLE", "NOT_CONFIGURED", "ACCESS_DENIED",
    "ERROR", "PARTIAL", "SKIPPED", "NOT_APPLICABLE", "NOT_RUN",
}
FAMILIES = ("knowledge", "memory", "web")
VALUE_RE = re.compile(r"(?:value|值|答案)\s*[:=：]\s*([A-Za-z0-9._-]+)",
                      re.IGNORECASE)
AUTH_RANK = {"official": 1.0, "primary": 1.0, "peer_reviewed": 0.95,
             "academic": 0.9, "secondary": 0.6, "blog": 0.3, "unknown": 0.2}
FRESH_RANK = {"current": 1.0, "recent": 0.8, "stale": 0.3, "unknown": 0.4}


class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _load_json(path: Path) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=8 * 1024 * 1024)
    return json.loads(raw.decode("utf-8-sig"))


HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _parse_file_locator(locator: str):
    text = str(locator or "")
    if not text.startswith("file:"):
        return None
    body = text[5:]
    if ":" not in body:
        return None
    rel, line_s = body.rsplit(":", 1)
    if not rel or ".." in Path(rel.replace("\\", "/")).parts:
        return None
    if Path(rel).is_absolute() or ":" in rel:
        return None
    try:
        line = int(line_s)
    except ValueError:
        return None
    if line < 1:
        return None
    return rel.replace("\\", "/"), line


def _verify_source_file(x: dict, source_roots: list[Path]) -> tuple[bool, str, dict]:
    digest = str(x.get("digest") or "").lower()
    if not HEX64.match(digest):
        return False, "DIGEST_NOT_SHA256", {}
    parsed = _parse_file_locator(str(x.get("locator") or ""))
    if not parsed:
        return False, "LOCATOR_NOT_FILE_LINE", {}
    rel, line = parsed
    excerpt = str(x.get("excerpt") or "")
    if not excerpt.strip():
        return False, "EXCERPT_MISSING", {}
    if not source_roots:
        return False, "SOURCE_ROOT_REQUIRED", {}
    for root in source_roots:
        rr = root.resolve()
        if not rr.is_dir():
            continue
        fp = (rr / rel).resolve()
        try:
            fp.relative_to(rr)
        except ValueError:
            continue
        if not fp.is_file():
            continue
        try:
            data, resolved, _ = read_file_checked(fp, max_bytes=16 * 1024 * 1024)
        except CliError:
            continue
        if sha256_bytes(data) != digest:
            return False, "DIGEST_MISMATCH", {
                "resolved_path": str(resolved), "root": str(rr)}
        lines = data.decode("utf-8-sig", errors="replace").splitlines()
        if line > len(lines):
            return False, "LOCATOR_LINE_OUT_OF_RANGE", {
                "resolved_path": str(resolved), "line": line}
        actual = lines[line - 1]
        if excerpt.strip() not in actual:
            return False, "LOCATOR_LINE_EXCERPT_MISMATCH", {
                "resolved_path": str(resolved), "line": line}
        return True, "FILE_SHA256_AND_LOCATOR_LINE", {
            "resolved_path": str(resolved), "source_root": str(rr),
            "line": line, "file_sha256": digest,
            "actual_line_sha256": sha256_bytes(actual.encode()),
        }
    return False, "SOURCE_FILE_NOT_FOUND", {}


def _find_under_roots(rel: str, source_roots: list[Path]) -> Path | None:
    if not rel or Path(rel).is_absolute() or ".." in Path(
            rel.replace("\\", "/")).parts:
        return None
    for root in source_roots:
        rr = root.resolve()
        if not rr.is_dir():
            continue
        fp = (rr / rel).resolve()
        try:
            fp.relative_to(rr)
        except ValueError:
            continue
        if fp.is_file():
            return fp
    return None


def _verify_coverage_channel(x: dict, source_roots: list[Path]):
    if x.get("outcome") != "HIT":
        return True, "OUTCOME_NOT_HIT", {}
    query = str(x.get("query") or "").strip()
    if not query:
        return False, "COVERAGE_QUERY_MISSING", {}
    locators = [str(v) for v in x.get("locators") or []]
    if not locators:
        return False, "COVERAGE_LOCATOR_MISSING", {}
    if not source_roots:
        return False, "COVERAGE_SOURCE_ROOT_REQUIRED", {}
    checked = []
    for locator in locators:
        parsed = _parse_file_locator(locator)
        if not parsed:
            return False, "COVERAGE_LOCATOR_NOT_FILE_LINE", {"locator": locator}
        rel, line_no = parsed
        fp = _find_under_roots(rel, source_roots)
        if fp is None:
            return False, "COVERAGE_SOURCE_FILE_NOT_FOUND", {"locator": locator}
        data, resolved, _ = read_file_checked(fp, max_bytes=16 * 1024 * 1024)
        lines = data.decode("utf-8-sig", errors="replace").splitlines()
        if line_no > len(lines):
            return False, "COVERAGE_LOCATOR_LINE_OUT_OF_RANGE", {"locator": locator}
        actual = lines[line_no - 1]
        if query.casefold() not in actual.casefold():
            return False, "COVERAGE_QUERY_LINE_MISMATCH", {
                "locator": locator, "query": query}
        checked.append({"locator": locator, "relative_path": rel,
                        "line": line_no,
                        "line_sha256": sha256_bytes(actual.encode())})
    raw_ref = str(x.get("raw_ref") or "").strip()
    if not raw_ref.startswith("file:"):
        return False, "COVERAGE_RAW_REF_REQUIRED", {}
    raw_rel = raw_ref[5:]
    raw_fp = _find_under_roots(raw_rel, source_roots)
    if raw_fp is None:
        return False, "COVERAGE_RAW_REF_NOT_FOUND", {"raw_ref": raw_ref}
    raw_data, resolved_raw, _ = read_file_checked(
        raw_fp, max_bytes=8 * 1024 * 1024)
    raw_text = raw_data.decode("utf-8-sig", errors="replace")
    try:
        raw_obj = json.loads(raw_text)
    except Exception:
        return False, "COVERAGE_RAW_REF_NOT_QUERY_LEDGER", {"raw_ref": raw_ref}
    if raw_obj.get("kind") != "QueryLedger":
        return False, "COVERAGE_RAW_REF_NOT_QUERY_LEDGER", {"raw_ref": raw_ref}
    if str(raw_obj.get("query") or "") != query:
        return False, "COVERAGE_RAW_REF_QUERY_MISMATCH", {"raw_ref": raw_ref}
    ledger_cov = raw_obj.get("coverage") or []
    if not any(isinstance(c, dict) and c.get("family") == x.get("family")
               and c.get("outcome") == "HIT" for c in ledger_cov):
        return False, "COVERAGE_RAW_REF_FAMILY_NOT_HIT", {
            "raw_ref": raw_ref, "family": x.get("family")}
    return True, "VERIFIED_FILE_QUERY_AND_RAW_REF", {
        "locators": checked, "raw_ref": raw_rel,
        "raw_ref_sha256": sha256_bytes(raw_data),
    }


def _norm_source(s: dict, source_roots: list[Path] | None = None) -> dict:
    x = dict(s)
    x["source_id"] = str(x.get("source_id") or x.get("id"))
    x["origin_key"] = str(x.get("origin_key") or x["source_id"])
    x["independence_group"] = str(
        x.get("independence_group") or x["origin_key"])
    x["authority"] = str(x.get("authority") or "unknown")
    x["freshness"] = str(x.get("freshness") or "unknown")
    ok, reason, details = _verify_source_file(x, source_roots or [])
    x["provenance_complete"] = ok
    x["provenance_reason"] = reason
    x["provenance_details"] = details
    x["provenance_basis"] = ("REAL_FILE_SHA256_AND_LINE"
                             if ok else "UNVERIFIED_CALLER_METADATA")
    x["authority_score"] = AUTH_RANK.get(x["authority"], 0.2)
    x["freshness_score"] = FRESH_RANK.get(x["freshness"], 0.4)
    x["provenance_score"] = 1.0 if x["provenance_complete"] else 0.0
    return x


def _source_ledgers(sources_raw: list[dict], source_roots: list[Path] | None = None):
    sources = {s["source_id"]: _norm_source(s, source_roots) for s in sources_raw
               if isinstance(s, dict)}
    # Independence grouping is a union-find over declared relations,
    # shared origin keys, declared groups and the same physical source file.
    # This prevents a mirror/repackaged copy from manufacturing a second
    # independent origin by merely asserting a different group string.
    parent: dict[str, str] = {sid: sid for sid in sources}

    def find(sid: str) -> str:
        while parent[sid] != sid:
            parent[sid] = parent[parent[sid]]
            sid = parent[sid]
        return sid

    def union(a: str, b: str) -> None:
        if a not in parent or b not in parent:
            return
        ra, rb = find(a), find(b)
        if ra != rb:
            if ra <= rb:
                parent[rb] = ra
            else:
                parent[ra] = rb

    origin_first: dict[str, str] = {}
    group_first: dict[str, str] = {}
    file_first: dict[str, str] = {}
    for sid, s in sources.items():
        mir = s.get("mirror_of")
        if mir and str(mir) in sources:
            union(sid, str(mir))
            s["mirror"] = True
        for rel_key in ("derived_from", "duplicate_of"):
            ref = s.get(rel_key)
            if ref and str(ref) in sources:
                union(sid, str(ref))
        origin_key = str(s.get("origin_key") or "")
        group_key = str(s.get("independence_group") or "")
        if origin_key:
            if origin_key in origin_first:
                union(sid, origin_first[origin_key])
            else:
                origin_first[origin_key] = sid
        if group_key:
            if group_key in group_first:
                union(sid, group_first[group_key])
            else:
                group_first[group_key] = sid
        parsed = _parse_file_locator(str(s.get("locator") or ""))
        if parsed:
            rel_file = parsed[0]
            if rel_file in file_first:
                union(sid, file_first[rel_file])
            else:
                file_first[rel_file] = sid

    members_by_root: dict[str, list[str]] = {}
    for sid in sorted(sources):
        members_by_root.setdefault(find(sid), []).append(sid)
    canonical_for_root: dict[str, str] = {}
    for root_sid, members in members_by_root.items():
        # Deterministic, human-readable canonical label.
        labels = sorted(
            (str(sources[m].get("origin_key") or sources[m].get(
                "independence_group") or m), m) for m in members)
        canonical_for_root[root_sid] = labels[0][0]
    for sid, s in sources.items():
        root_sid = find(sid)
        s["independence_group"] = canonical_for_root[root_sid]
        if len(members_by_root[root_sid]) > 1:
            s["same_origin_collapsed"] = True
    groups = {}
    for s in sources.values():
        groups.setdefault(s["independence_group"], []).append(s)
    locators = {str(s.get("locator")) for s in sources.values()
                if s.get("locator")}
    files = set()
    for s in sources.values():
        parsed = _parse_file_locator(str(s.get("locator") or ""))
        if parsed:
            files.add(parsed[0])
    collapsed = len(sources) - len(groups)
    denominator = {
        "schema_version": SCHEMA_VERSION, "kind": "SourceDenominator",
        "source_records": len(sources),
        "locator_count": len(locators),
        "source_file_count": len(files),
        "independent_origin_count": len(groups),
        "same_origin_collapsed_record_count": collapsed,
        # Compatibility alias: means same-origin record collapse, never a
        # claim that the contents are duplicate copies.
        "merged_duplicate_count": collapsed,
        "cardinality_note": "source_records are entries; same-origin collapse is not duplicate-content count",
        "origins": [
            {
                "independence_group": g,
                "member_source_ids": [m["source_id"] for m in members],
                "locators": [m.get("locator") for m in members],
                "record_count": len(members),
                "same_origin_collapsed_records": len(members) - 1,
                "duplicate_or_mirror": len(members) > 1,
            }
            for g, members in sorted(groups.items())
        ],
    }
    snapshots = {
        "schema_version": SCHEMA_VERSION, "kind": "SnapshotLedger",
        "snapshots": [
            {
                "source_id": s["source_id"], "origin_key": s["origin_key"],
                "digest": s.get("digest"), "version": s.get("version"),
                "retrieved_at": s.get("retrieved_at"),
                "published_at": s.get("published_at"),
                "locator": s.get("locator"),
                "truncated": bool(s.get("truncated")),
                "freshness": s["freshness"],
                "provenance_complete": bool(s["provenance_complete"]),
                "provenance_reason": s["provenance_reason"],
                "provenance_basis": s["provenance_basis"],
            }
            for s in sources.values()
        ],
    }
    return sources, groups, denominator, snapshots


SENTINEL_CHALLENGE_RE = re.compile(
    r"(NO[\s_-]*SUCH|NONEXISTENT|NO[\s_-]*COUNTEREXAMPLE|SENTINEL|"
    r"THIS[\s_-]*DOES[\s_-]*NOT[\s_-]*EXIST|ZZ[\s_-]*NO[\s_-]*MATCH|"
    r"IMPOSSIBLE[\s_-]*QUERY)",
    re.IGNORECASE,
)


def _normalize_query(value: str) -> str:
    return " ".join(str(value or "").split()).casefold()


def _content_tokens(value: str) -> set[str]:
    low = (value or "").casefold()
    tokens = set(re.findall(r"[a-z0-9][a-z0-9_.:-]{2,}", low))
    for chunk in re.findall(r"[\u3400-\u9fff]{2,}", low):
        if len(chunk) <= 4:
            tokens.add(chunk)
        for i in range(0, max(0, len(chunk) - 1)):
            tokens.add(chunk[i:i + 2])
    return tokens


def _semantic_alignment(claim: dict, support_ok: list[dict]) -> tuple[dict, bool]:
    supplied = claim.get("semantic_alignment")
    if not isinstance(supplied, dict):
        return {
            "status": "NOT_PERFORMED",
            "basis": "NO_SEMANTIC_CHECK_SUPPLIED",
            "independent_check": False,
            "not_deterministic_entailment": True,
        }, False
    status_value = str(supplied.get("status") or "").upper()
    if status_value in ("", "ABSENT", "NOT_PERFORMED", "NONE", "MISSING"):
        return {
            "status": "NOT_PERFORMED",
            "basis": "SEMANTIC_ALIGNMENT_ABSENT_OR_NOT_PERFORMED",
            "independent_check": False,
            "not_deterministic_entailment": True,
        }, False
    status_aligned = status_value in {"PASS", "ALIGNED", "VERIFIED"}
    if "aligned" in supplied:
        aligned = (supplied.get("aligned") is True and status_aligned)
    else:
        aligned = status_aligned
    source_id = str(supplied.get("source_id") or "")
    quote = " ".join(str(supplied.get("quote") or "").split())
    source = next((s for s in support_ok if s["source_id"] == source_id), None)
    base = {
        "independent_check": False,
        "not_deterministic_entailment": True,
        "source_id": source_id or None,
        "quote_sha256": sha256_bytes(quote.encode("utf-8")) if quote else None,
    }
    if not aligned or source is None or not quote:
        return {
            **base,
            "status": "INVALID_OR_UNBOUND",
            "basis": "MISSING_ALIGNED_STATUS_SOURCE_OR_QUOTE",
        }, False
    excerpt = " ".join(str(source.get("excerpt") or "").split())
    if quote not in excerpt:
        return {
            **base,
            "status": "INVALID_OR_UNBOUND",
            "basis": "QUOTE_NOT_FOUND_IN_BOUND_SUPPORT_EXCERPT",
        }, False
    claim_tokens = _content_tokens(str(claim.get("text") or ""))
    quote_tokens = _content_tokens(quote)
    overlap = sorted(claim_tokens & quote_tokens)
    if not claim_tokens or not quote_tokens or not overlap:
        return {
            **base,
            "status": "INVALID_OR_UNBOUND",
            "basis": "NO_CONTENT_TOKEN_BINDING_BETWEEN_CLAIM_AND_QUOTE",
            "claim_quote_overlap_terms": 0,
        }, False
    return {
        **base,
        "status": "DECLARED_QUOTE_BOUND",
        "basis": "CALLER_DECLARED_ALIGNMENT_BOUND_TO_VERBATIM_QUOTE",
        "claim_quote_overlap_terms": len(overlap),
    }, True


def _eval_claim(claim: dict, sources: dict[str, dict],
                shared_challenge_queries: set[str] | None = None) -> tuple[dict, dict]:
    cid = str(claim.get("claim_id"))
    support_records = [sources[i] for i in claim.get("support_refs", [])
                       if i in sources]
    support_diff = [s for s in support_records
                    if not s["provenance_complete"]]
    support_ok = [s for s in support_records if s["provenance_complete"]]
    if claim.get("negative"):
        support_ok = [s for s in support_ok if not s.get("truncated")]
    groups = {}
    for s in support_ok:
        groups.setdefault(s["independence_group"], s)
    contrary_records = [sources[i] for i in claim.get("contrary_refs", [])
                        if i in sources]
    contrary_ok = [s for s in contrary_records if s["provenance_complete"]]
    contrary_disp = str(claim.get("contrary_disposition") or "UNRESOLVED")
    contrary_resolved = contrary_disp in (
        "RESOLVED_REFUTED", "RESOLVED_SUPERSEDED")
    challenge = claim.get("challenge") or {}
    challenge_query = str(challenge.get("query") or "").strip()
    trigger_label = str(
        challenge.get("trigger") or claim.get("challenge_trigger") or "").upper()
    explicit_trigger = any([
        claim.get("challenge_required") is True,
        claim.get("high_risk") is True,
        claim.get("decision_flipping") is True,
        challenge.get("required") is True,
        challenge.get("triggered") is True,
        trigger_label in {"REQUIRED", "TRIGGERED", "TRUE", "ON"},
    ])
    contrary_trigger = bool(contrary_ok and not contrary_resolved)
    required = bool(explicit_trigger or contrary_trigger or challenge_query)
    challenge_matches = []
    challenge_receipt = None
    challenge_ran = False
    challenge_failure = "CHALLENGE_NOT_RUN"
    challenge_outcome = "NOT_TRIGGERED"
    vacuous_reason = None
    scanned_candidates = 0
    tested_candidates = 0
    receipt_path = challenge.get("receipt_path") or challenge.get("query_receipt_path")
    shared = shared_challenge_queries or set()

    if not challenge_query and not required:
        challenge_outcome = "NOT_TRIGGERED"
    elif not challenge_query:
        challenge_outcome = "NOT_RUN"
        challenge_failure = "CHALLENGE_NOT_RUN"
    else:
        challenge_outcome = "NOT_RUN"
        lower_q = _normalize_query(challenge_query)
        if SENTINEL_CHALLENGE_RE.search(challenge_query):
            vacuous_reason = "SENTINEL_QUERY"
        elif lower_q in shared:
            vacuous_reason = "SHARED_CHALLENGE_QUERY"
        candidates = list(sources.values())
        candidate_ids = challenge.get("candidate_source_ids")
        candidate_filtered = candidate_ids is not None
        if candidate_filtered:
            if isinstance(candidate_ids, list):
                valid = [s for s in candidates
                         if s["source_id"] in {str(x) for x in candidate_ids}]
                candidates = valid
            else:
                candidates = []
                vacuous_reason = vacuous_reason or "INVALID_CANDIDATE_BINDING"
        scanned_candidates = len(candidates)
        if scanned_candidates <= 0:
            vacuous_reason = vacuous_reason or "NO_TESTED_CANDIDATES"
        if receipt_path:
            try:
                rp = Path(str(receipt_path))
                raw_r = rp.read_bytes()
                if (challenge.get("receipt_sha256")
                        and sha256_bytes(raw_r) != challenge.get("receipt_sha256")):
                    raise ValueError("receipt_digest_mismatch")
                cr = json.loads(raw_r.decode("utf-8"))
                if (cr.get("kind") != "ChallengeQueryReceipt"
                        or cr.get("query") != challenge_query
                        or cr.get("query_exit") != 0):
                    raise ValueError("receipt_identity_mismatch")
                computed = []
                for s in candidates:
                    if challenge_query.casefold() in str(s.get("excerpt") or "").casefold():
                        computed.append(s)
                expected_hashes = sorted(
                    sha256_bytes(str(s.get("excerpt") or "").encode())
                    for s in candidates)
                receipt_hashes = sorted(cr.get("searched_source_hashes") or [])
                if not receipt_hashes:
                    raise ValueError("receipt_source_snapshot_missing")
                if candidate_filtered and not set(expected_hashes) <= set(receipt_hashes):
                    raise ValueError("receipt_candidate_snapshot_mismatch")
                if not candidate_filtered and receipt_hashes != expected_hashes:
                    raise ValueError("receipt_source_snapshot_mismatch")
                r_matched = cr.get("matched_source_ids") or []
                c_ids = [s["source_id"] for s in computed]
                if r_matched != c_ids:
                    raise ValueError("receipt_match_mismatch")
                receipt_claim_digest = cr.get("claim_digest")
                claim_digest = sha256_bytes(json.dumps(
                    claim, ensure_ascii=False, sort_keys=True).encode("utf-8"))
                if receipt_claim_digest and receipt_claim_digest != claim_digest:
                    raise ValueError("receipt_claim_digest_mismatch")
                challenge_matches = computed
                challenge_receipt = cr
                challenge_ran = True
            except Exception:  # noqa: BLE001
                challenge_ran = False
                challenge_failure = "CHALLENGE_RECEIPT_INVALID"
        else:
            challenge_failure = "CHALLENGE_RECEIPT_MISSING"
        if vacuous_reason:
            challenge_outcome = "VACUOUS_CHALLENGE"
            tested_candidates = 0
        elif challenge_ran:
            if scanned_candidates <= 0:
                challenge_outcome = "VACUOUS_CHALLENGE"
                vacuous_reason = "NO_TESTED_CANDIDATES"
                tested_candidates = 0
            else:
                tested_candidates = scanned_candidates
                challenge_outcome = "OVERTURNED" if challenge_matches else "RESISTED"
        else:
            challenge_outcome = "NOT_RUN"
        declared = str(
            challenge.get("outcome") or challenge.get("status") or "").upper()
        if challenge_ran and declared in {"FAILED", "FAIL", "ERROR"}:
            challenge_outcome = "FAILED"
            challenge_failure = "CHALLENGE_FAILED"
        elif challenge_ran and declared in {"VACUOUS", "VACUOUS_CHALLENGE"}:
            challenge_outcome = "VACUOUS_CHALLENGE"
            challenge_failure = "VACUOUS_CHALLENGE"
            vacuous_reason = vacuous_reason or "DECLARED_VACUOUS"
            tested_candidates = 0
    material = bool(claim.get("material", True))
    semantic_axis, semantic_ok = _semantic_alignment(claim, support_ok)
    reasons = []
    revised = None
    if challenge_outcome == "OVERTURNED":
        status = "REVISED_BY_CHALLENGE"
        revised, _basis = _derive_revised_conclusion(
            str(claim.get("text") or ""),
            str(challenge_matches[0].get("excerpt") or ""))
        reason = "COUNTEREXAMPLE_FOUND"
    elif contrary_ok and not contrary_resolved:
        status, reason = "CONFLICTED", "UNRESOLVED_CONTRARY_EVIDENCE"
    elif required and (not challenge_ran or challenge_outcome == "FAILED") \
            and challenge_outcome != "NOT_TRIGGERED":
        status, reason = "UNVERIFIED", (
            challenge_failure if challenge_outcome == "FAILED"
            else "CHALLENGE_NOT_RUN")
    elif support_diff and not support_ok:
        status, reason = "INSUFFICIENT", "MISSING_LOCATOR_OR_PROVENANCE"
    elif len(groups) == 0:
        status, reason = "UNVERIFIED", "EMPTY_SUPPORT"
    elif material and len(groups) < 2:
        status = "INSUFFICIENT"
        reason = ("SAME_ORIGIN_DUPLICATE" if len(support_ok) >= 2
                  else "SINGLE_INDEPENDENT_ORIGIN")
    elif material and not semantic_ok:
        status = "INSUFFICIENT"
        reason = ("SEMANTIC_ALIGNMENT_NOT_PERFORMED"
                  if semantic_axis["status"] == "NOT_PERFORMED"
                  else "SEMANTIC_ALIGNMENT_INVALID")
        reasons.append(semantic_axis["basis"])
    elif challenge_outcome in ("VACUOUS_CHALLENGE", "FAILED"):
        status, reason = "UNVERIFIED", (
            "VACUOUS_CHALLENGE" if challenge_outcome == "VACUOUS_CHALLENGE"
            else "CHALLENGE_FAILED")
    else:
        status, reason = "VERIFIED", (
            "TWO_INDEPENDENT_SUPPORTS" if len(groups) >= 2
            else "SINGLE_NONMATERIAL_SUPPORT")
    values = []
    for s in groups.values():
        m = VALUE_RE.search(str(s.get("excerpt") or ""))
        if m and m.group(1) not in values:
            values.append(m.group(1))
    if status == "VERIFIED" and len(values) > 1:
        status, reason = "CONFLICTED", "CURRENT_SUPPORT_VALUES_CONFLICT"
    selected_value = values[0] if status == "VERIFIED" and len(values) == 1 else None
    if support_diff:
        reasons.append("INVALID_PROVENANCE_RECORDS_EXCLUDED")
    if len(support_ok) > len(groups):
        reasons.append("SAME_ORIGIN_MIRROR_COLLAPSED")
    if semantic_axis["status"] == "NOT_PERFORMED":
        reasons.append("SEMANTIC_ALIGNMENT_NOT_PERFORMED")
    score_parts = [
        (s["authority_score"] + s["freshness_score"] + s["provenance_score"]) / 3
        for s in groups.values()
    ]
    provenance_axis = {
        "status": ("VERIFIED_FILE_SHA256_AND_LOCATOR"
                   if support_ok and not support_diff else
                   "PARTIAL" if support_ok else "INVALID_OR_MISSING"),
        "valid_records": len(support_ok),
        "invalid_records": len(support_diff),
        "basis": "PROVENANCE_ONLY_NOT_SEMANTIC_ALIGNMENT",
    }
    independence_axis = {
        "status": ("TWO_OR_MORE_ORIGINS" if len(groups) >= 2 else
                   "ONE_ORIGIN" if len(groups) == 1 else "NO_VALID_SUPPORT"),
        "independent_support_count": len(groups),
        "same_origin_collapsed_records": max(0, len(support_ok) - len(groups)),
    }
    challenge_axis = {
        "status": challenge_outcome,
        "triggered": required,
        "required": required,
        "ran": challenge_ran,
        "tested_candidates": tested_candidates,
        "scanned_candidates": scanned_candidates,
        "vacuous": vacuous_reason is not None,
        "vacuous_reason": vacuous_reason,
        "execution_basis": (
            "RECEIPT_VERIFIED_LOCAL_QUERY_SCAN" if challenge_ran
            else challenge_failure if required and challenge_outcome == "NOT_RUN"
            else "NOT_TRIGGERED"
        ),
    }
    verification_scope = (
        "SEMANTIC_ALIGNMENT_DECLARED_QUOTE_BOUND"
        if status == "VERIFIED" and semantic_ok
        else "PROVENANCE_AND_INDEPENDENCE_ONLY" if status == "VERIFIED"
        else "NOT_SUBSTANTIVELY_VERIFIED"
    )
    claim_result = {
        "claim_id": cid, "text": claim.get("text"), "material": material,
        "status": status, "reason": reason,
        "substantive_status": verification_scope,
        "revised_conclusion": revised, "selected_value": selected_value,
        "reasons": reasons,
        "axes": {
            "provenance": provenance_axis,
            "independence": independence_axis,
            "semantic_alignment": semantic_axis,
            "challenge": challenge_axis,
        },
        "support_refs": [
            {"source_id": s["source_id"], "origin": s["independence_group"],
             "locator": s.get("locator"), "freshness": s["freshness"],
             "authority": s.get("authority"),
             "truncated": bool(s.get("truncated"))}
            for s in support_ok],
        "contrary_refs": [
            {"source_id": s["source_id"], "origin": s["independence_group"],
             "locator": s.get("locator"), "freshness": s["freshness"],
             "disposition": contrary_disp}
            for s in contrary_ok],
        "independent_support_count": len(groups),
        "duplicate_support_records": len(support_ok) - len(groups),
        "challenge": {
            "ran": challenge_ran, "outcome": challenge_outcome,
            "triggered": required,
            "execution_basis": challenge_axis["execution_basis"],
            "query": challenge.get("query"),
            "tested_candidates": tested_candidates,
            "vacuous": vacuous_reason is not None,
            "vacuous_reason": vacuous_reason,
            "matched_source_ids": [s["source_id"] for s in challenge_matches],
            "receipt_ref": Path(str(receipt_path)).name if receipt_path else None,
            "receipt_sha256": challenge.get("receipt_sha256"),
        },
    }
    cross = {
        "claim_id": cid, "status": status, "reason": reason,
        "agreement": {
            "independent_support_origins": sorted(groups),
            "independent_support_count": len(groups),
        },
        "disagreement": {
            "unresolved_contrary": bool(contrary_ok and not contrary_resolved),
            "contrary_origins": sorted({s["independence_group"]
                                        for s in contrary_ok}),
            "challenge_outcome": challenge_outcome,
        },
        "overlap": {
            "same_origin_records": len(support_ok) - len(groups),
            "mirror_collapsed": len(support_ok) - len(groups),
        },
        "authority": max((s["authority_score"] for s in groups.values()),
                         default=0.0),
        "freshness": max((s["freshness_score"] for s in groups.values()),
                         default=0.0),
        "provenance": {
            "valid": not support_diff,
            "score": round(sum(score_parts) / len(score_parts), 4)
            if score_parts else 0.0,
        },
        "evidence_refs": [
            {"source_id": s["source_id"], "locator": s.get("locator"),
             "independence_group": s["independence_group"]}
            for s in support_ok + contrary_ok],
    }
    return claim_result, cross


def verify_case(case: dict, source_roots: list[Path] | None = None) -> dict:
    sources, groups, denominator, snapshots = _source_ledgers(
        case.get("sources") or [], source_roots)
    claims, cross_refs = [], []
    claim_inputs = case.get("claims") or []
    query_counts: dict[str, int] = {}
    for claim in claim_inputs:
        q = str((claim.get("challenge") or {}).get("query") or "").strip()
        if q:
            k = _normalize_query(q)
            query_counts[k] = query_counts.get(k, 0) + 1
    shared_queries = {q for q, n in query_counts.items() if n > 1}
    for claim in claim_inputs:
        cr, xr = _eval_claim(claim, sources, shared_queries)
        claims.append(cr)
        cross_refs.append(xr)
    coverage_in = case.get("coverage") or []
    channels = []
    by_family = {f: [] for f in FAMILIES}
    for ch in coverage_in:
        x = dict(ch)
        x["family"] = str(x.get("family") or "knowledge")
        x["outcome"] = str(x.get("outcome") or "NOT_RUN")
        if x["outcome"] not in OUTCOMES:
            x["outcome"] = "ERROR"
        x["attempted"] = bool(x.get("attempted"))
        x["count"] = int(x.get("count") or 0)
        x["locators"] = x.get("locators") or []
        ok, cv_reason, cv_details = _verify_coverage_channel(
            x, source_roots or [])
        x["coverage_validation"] = {
            "ok": ok, "reason": cv_reason, "details": cv_details,
        }
        if not ok:
            x["declared_outcome"] = x["outcome"]
            x["outcome"] = "ERROR"
            x["count"] = 0
            x["coverage_error"] = cv_reason
        channels.append(x)
        by_family.setdefault(x["family"], []).append(x)
    families = {}
    for fam in FAMILIES:
        entries = by_family.get(fam, [])
        if not entries:
            families[fam] = {"family": fam, "outcome": "NOT_CONFIGURED",
                             "attempted": False, "channels": []}
            continue
        outcomes = [e["outcome"] for e in entries]
        attempted = any(e["attempted"] for e in entries)
        if "HIT" in outcomes:
            outcome = "HIT"
        elif any(o in ("ERROR", "PARTIAL", "ACCESS_DENIED", "UNAVAILABLE")
                 for o in outcomes) and attempted:
            outcome = next(o for o in outcomes
                           if o in ("ERROR", "PARTIAL", "ACCESS_DENIED",
                                    "UNAVAILABLE"))
        elif "NO_MATCH" in outcomes:
            outcome = "NO_MATCH"
        elif all(o == "SKIPPED" for o in outcomes):
            outcome = "SKIPPED"
        else:
            outcome = "NOT_RUN"
        families[fam] = {
            "family": fam, "outcome": outcome, "attempted": attempted,
            "channels": entries,
        }
    all_families_hit = all(families[f]["outcome"] == "HIT"
                           for f in FAMILIES)
    legal_results = list(case.get("findings") or [])
    material = [c for c in claims if c.get("material")]
    claims_verified = all(c["status"] == "VERIFIED" for c in material)
    any_legal = bool(legal_results) or any(
        f["outcome"] == "HIT" for f in families.values())
    if all_families_hit and claims_verified:
        research_status = "COMPLETE"
        status_reason = "THREE_FAMILIES_HIT_AND_MATERIAL_CLAIMS_VERIFIED"
    elif any_legal:
        research_status = "LIMITED"
        if not all_families_hit:
            status_reason = "REQUIRED_CHANNEL_NOT_HIT"
        else:
            status_reason = "MATERIAL_CLAIMS_NOT_ALL_VERIFIED"
    else:
        research_status = "BLOCKED"
        status_reason = "NO_BOOKABLE_EVIDENCE"
    receipt = {
        "schema_version": SCHEMA_VERSION,
        "kind": "TriSourceCoverageReceipt",
        "channels": channels, "families": families,
        "outcomes_seen": sorted({c["outcome"] for c in channels}),
        "all_required_families_hit": all_families_hit,
        "zero_substitution_for_errors": False,
        "coverage_validation_required": True,
    }
    query_ledger = {
        "schema_version": SCHEMA_VERSION, "kind": "QueryLedger",
        "queries": case.get("queries") or [
            {"query": c.get("query") or case.get("query"), "family": c["family"],
             "outcome": c["outcome"], "count": c["count"],
             "locators": c["locators"], "raw_ref": c.get("raw_ref"),
             "coverage_validation": c.get("coverage_validation")}
            for c in channels],
    }
    disposition_entries = list(case.get("dispositions") or [])
    disposition_entries += [
        {"claim_id": c["claim_id"], "status": c["status"],
         "reason": c["reason"]} for c in claims]
    disposition_ledger = {
        "schema_version": SCHEMA_VERSION, "kind": "DispositionLedger",
        "entries": disposition_entries,
    }
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "EvidenceVerificationResult",
        "created_at": utc_now(), "scope_id": case.get("scope_id"),
        "status": research_status, "research_status": research_status,
        "status_reason": status_reason,
        "source_denominator": denominator,
        "query_ledger": query_ledger, "snapshot_ledger": snapshots,
        "disposition_ledger": disposition_ledger,
        "cross_reference_ledger": cross_refs,
        "tri_source_coverage_receipt": receipt,
        "claims": claims, "legal_results_preserved": legal_results,
        "limitations": ["Local deterministic evidence projection only; not formal qualification"],
    }
    return result


def cmd_evidence_verify(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs evidence-verify", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--source-root", type=Path, action="append", default=[])
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    for claim in case.get("claims") or []:
        ch = claim.get("challenge") if isinstance(claim, dict) else None
        if not isinstance(ch, dict):
            continue
        raw_ref = ch.get("receipt_path") or ch.get("query_receipt_path")
        if raw_ref and not Path(str(raw_ref)).is_absolute():
            candidate = (ns.input.parent / str(raw_ref)).resolve()
            if ch.get("receipt_path"):
                ch["receipt_path"] = str(candidate)
            else:
                ch["query_receipt_path"] = str(candidate)
    res = verify_case(case, ns.source_root)
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        result_path = ns.out / "evidence-result.json"
        write_json_atomic(result_path, res)
        claim_rows = res.get("claims") or []
        counts = {}
        for row in claim_rows:
            key = str(row.get("status") or "UNKNOWN")
            counts[key] = counts.get(key, 0) + 1
        return {
            "ok": True,
            "kind": "EvidenceVerifyReceipt",
            "result_ref": "evidence-result.json",
            "result_sha256": sha256_bytes(result_path.read_bytes()),
            "research_status": res.get("research_status"),
            "claim_count": len(claim_rows),
            "claim_status_counts": counts,
            "source_records": res.get("source_denominator", {}).get("source_records"),
            "independent_origins": res.get("source_denominator", {}).get("independent_origin_count"),
        }
    return {"ok": True, "result": res}


def cmd_evidence_baseline(args: list[str], ctx: dict) -> dict:
    """Naive single-source baseline used only for honest benchmark comparison."""
    del ctx
    p = JsonParser(prog="ckrs evidence-baseline", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--source-root", type=Path, action="append", default=[])
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    sources, groups, denom, snap = _source_ledgers(
        case.get("sources") or [], ns.source_root)
    claims = []
    for c in case.get("claims") or []:
        first = next(iter(sources.values()), None)
        val = None
        if first:
            m = VALUE_RE.search(str(first.get("excerpt") or ""))
            if m:
                val = m.group(1)
        status = "VERIFIED" if first else "INSUFFICIENT"
        claims.append({
            "claim_id": c.get("claim_id"), "status": status,
            "selected_value": val, "reason": "NAIVE_FIRST_SOURCE",
            "independent_support_count": 1 if first else 0,
        })
    cov = verify_case({
        **case,
        "claims": [{**c, "challenge": {"ran": True, "outcome": "RESISTED"},
                    "material": False} for c in (case.get("claims") or [])],
    }, ns.source_root)
    res = {
        "schema_version": SCHEMA_VERSION, "kind": "BaselineEvidenceResult",
        "method": "single_source_baseline", "claims": claims,
        "research_status": cov["research_status"],
        "prior_conclusion": case.get("prior_conclusion"),
        "revised_conclusion": case.get("prior_conclusion"),
        "challenge_outcome": "NOT_RUN",
        "source_denominator": denom, "snapshot_ledger": snap,
        "all_evidence_located": bool(all(
            s.get("locator") for s in sources.values())),
    }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "baseline-result.json", res)
    return {"ok": True, "result": res}


def _derive_revised_conclusion(prior: str, excerpt: str) -> tuple[str, str]:
    """Derive revision only from counterexample raw excerpt; never trust input."""
    assignment = re.compile(r"\b([A-Za-z_][A-Za-z0-9_.-]{1,40})\s*=\s*([^\s,;，。]+)")
    prior_matches = list(assignment.finditer(prior))
    for pm in prior_matches:
        key, old = pm.group(1), pm.group(2)
        for om in assignment.finditer(excerpt):
            if om.group(1) == key and om.group(2) != old:
                revised = prior[:pm.start()] + om.group(0) + prior[pm.end():]
                return revised, f"DERIVED_FROM_COUNTEREXAMPLE_LOCATOR:{om.group(0)}"
    return f"{prior} → {excerpt[:300]}", "DERIVED_FROM_RAW_COUNTEREXAMPLE_EXCERPT"


def _run_challenge_experiment(exp: dict, workspace: Path | None) -> dict:
    if not isinstance(exp, dict):
        raise CliError("EXPERIMENT_INVALID", "experiment 必須是 object", 2)
    if exp.get("status") == "RUN" and not exp.get("command"):
        raise CliError(
            "EXPERIMENT_RAW_REQUIRED",
            "拒收自填 experiment.status=RUN；需提供可實跑 command 與 workspace", 3)
    cmd = exp.get("command")
    if not cmd:
        return {"status": "NOT_RUN", "claim_passed": False}
    if not isinstance(cmd, list) or not cmd:
        raise CliError("EXPERIMENT_INVALID", "experiment.command 必須是非空 argv", 2)
    if workspace is None:
        raise CliError("EXPERIMENT_WORKSPACE_REQUIRED",
                       "執行實驗必須提供 --workspace 隔離目錄", 3)
    ws = workspace.resolve()
    if not ws.is_dir():
        raise CliError("EXPERIMENT_WORKSPACE_MISSING", str(ws), 2)
    argv = [str(x) for x in cmd]
    if argv[0] in ("python", "{python}", "sys.executable"):
        argv[0] = sys.executable
    if Path(argv[0]).name.lower() not in (
            Path(sys.executable).name.lower(), "python.exe", "python"):
        raise CliError("EXPERIMENT_COMMAND_DISALLOWED",
                       "實驗只允許 Python 程式，不得直接啟動其他 OS 命令", 3)
    for token in argv[1:]:
        p = Path(token)
        if p.is_absolute():
            try:
                p.resolve().relative_to(ws)
            except ValueError as exc:
                raise CliError("EXPERIMENT_PATH_OUTSIDE_WORKSPACE", token, 3) from exc
    script = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else None
    if script is not None:
        sp = (ws / script).resolve()
        try:
            sp.relative_to(ws)
        except ValueError as exc:
            raise CliError("EXPERIMENT_PATH_OUTSIDE_WORKSPACE", script, 3) from exc
        if not sp.is_file():
            raise CliError("EXPERIMENT_SCRIPT_MISSING", script, 2)
    timeout = max(0.1, min(float(exp.get("timeout_seconds") or 20), 120))
    env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "HOME": str(ws),
        "TEMP": str(ws),
        "TMP": str(ws),
    }
    started = time.time()
    try:
        proc = subprocess.run(
            argv, cwd=str(ws), env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=False)
        raw = {
            "argv": ["python" if i == 0 else x for i, x in enumerate(argv)],
            "cwd": str(ws),
            "exit": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "stdout_sha256": sha256_bytes((proc.stdout or "").encode()),
            "stderr_sha256": sha256_bytes((proc.stderr or "").encode()),
            "timed_out": False,
            "duration_ms": round((time.time() - started) * 1000, 2),
            "sandbox_boundary": "ISOLATED_CWD_ENV_ONLY_NOT_OS_SANDBOX",
        }
    except subprocess.TimeoutExpired as exc:
        raw = {
            "argv": ["python" if i == 0 else x for i, x in enumerate(argv)],
            "cwd": str(ws),
            "exit": None,
            "stdout": str(exc.stdout or ""),
            "stderr": str(exc.stderr or ""),
            "stdout_sha256": sha256_bytes(str(exc.stdout or "").encode()),
            "stderr_sha256": sha256_bytes(str(exc.stderr or "").encode()),
            "timed_out": True,
            "duration_ms": round((time.time() - started) * 1000, 2),
            "sandbox_boundary": "ISOLATED_CWD_ENV_ONLY_NOT_OS_SANDBOX",
        }
    observed = None
    text = raw["stdout"].strip()
    if text:
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and parsed.get("observed") is not None:
                observed = str(parsed["observed"])
        except Exception:  # noqa: BLE001
            pass
    if observed is None and text:
        observed = text.splitlines()[0].strip()[:1000]
    expected = exp.get("expected_observation")
    if expected is None:
        expected = exp.get("expected")
    return {
        "status": "RUN",
        "observed": observed,
        "observed_derived_from": "RAW_EXPERIMENT_STDOUT",
        "expected_observation": str(expected) if expected is not None else None,
        "matches_expectation": (observed is not None and expected is not None
                                and observed == str(expected)),
        "discriminates": (observed is not None and expected is not None
                          and observed != str(expected)),
        "hypothesis_result": (
            "NO_OBSERVATION" if observed is None else
            "MATCHES_EXPECTATION" if expected is not None and observed == str(expected)
            else "CONTRADICTS_EXPECTATION"),
        "raw": raw,
        "raw_exit": raw["exit"],
        "raw_sha256": sha256_bytes(canonical_bytes(raw)),
        "input_observation_ignored": "observed" in exp,
    }


def cmd_evidence_challenge(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs evidence-challenge", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--workspace", type=Path)
    p.add_argument("--source-root", type=Path, action="append", default=[])
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    if "revised_conclusion" in case:
        raise CliError(
            "PREFILLED_CONCLUSION_FORBIDDEN",
            "拒收預填 revised_conclusion；修訂只能由 raw 反例與實驗導出", 3)
    q = str(case.get("challenge_query") or "").strip()
    if not q:
        raise CliError("CHALLENGE_QUERY_MISSING", "缺具名 challenge_query", 3)

    def _vacuous(reason: str) -> dict:
        res = {
            "schema_version": SCHEMA_VERSION,
            "kind": "EvidenceChallengeResult",
            "created_at": utc_now(),
            "status": "VACUOUS_CHALLENGE",
            "challenge_query": q,
            "challenge_outcome": "VACUOUS_CHALLENGE",
            "challenge_executed": False,
            "vacuous": True,
            "vacuous_reason": reason,
            "tested_candidates": 0,
            "claim_id": str(case.get("claim_id") or "") or None,
            "prior_conclusion": case.get("prior_conclusion"),
            "revised_conclusion": case.get("prior_conclusion"),
            "counterexamples": [],
            "experiment": {"status": "NOT_RUN"},
        }
        if ns.out:
            write_json_atomic(ns.out / "challenge-result.json", res)
        return {"ok": True, "result": res}

    if SENTINEL_CHALLENGE_RE.search(q):
        return _vacuous("SENTINEL_QUERY")
    matches = []
    verified_source_lines = []
    for s in case.get("sources") or []:
        if not isinstance(s, dict):
            continue
        sid = str(s.get("id") or s.get("source_id") or "").strip()
        locator = str(s.get("locator") or "").strip()
        if not sid:
            raise CliError("COUNTEREXAMPLE_SOURCE_ID_MISSING",
                           "來源缺 source id，不可採信", 3)
        if not locator:
            raise CliError("COUNTEREXAMPLE_LOCATOR_MISSING",
                           "來源缺 locator，不可作反例依據", 3)
        supplied_text = str(s.get("excerpt") if s.get("excerpt") is not None
                            else s.get("text") or "")
        norm = _norm_source({**s, "excerpt": supplied_text}, ns.source_root)
        if not norm["provenance_complete"]:
            raise CliError(
                "SOURCE_PROVENANCE_INVALID",
                f"{sid}: {norm['provenance_reason']}", 3,
                {"source_id": sid, "reason": norm["provenance_reason"],
                 "details": norm["provenance_details"]})
        details = norm["provenance_details"]
        file_lines = Path(details["resolved_path"]).read_text(
            encoding="utf-8-sig", errors="replace").splitlines()
        actual_line = file_lines[int(details["line"]) - 1]
        verified_source_lines.append(actual_line)
        if q.casefold() in actual_line.casefold():
            text_hash = sha256_bytes(actual_line.encode())
            matches.append({
                "source_id": sid,
                "locator": locator,
                "excerpt": actual_line[:600],
                "digest": details["file_sha256"],
                "text_sha256": text_hash,
                "source_provenance": {
                    "source_id": sid, "locator": locator,
                    "text_sha256": text_hash,
                    "file_sha256": details["file_sha256"],
                    "provenance_locator": locator,
                    "line": details["line"],
                    "basis": "VERIFIED_FILE_SHA256_AND_LINE",
                },
            })
    prior = case.get("prior_conclusion")
    if not verified_source_lines:
        return _vacuous("NO_TESTED_CANDIDATES")
    if matches:
        outcome = "COUNTEREXAMPLE_FOUND"
        revised, revision_basis = _derive_revised_conclusion(
            str(prior or ""), matches[0]["excerpt"])
        status = "REVISED"
    else:
        outcome = "RESISTED"
        revised = prior
        revision_basis = "NO_COUNTEREXAMPLE_KEEP_PRIOR"
        status = "COMPLETED"
    exp = case.get("experiment") or {"status": "NOT_RUN"}
    exp_out = _run_challenge_experiment(exp, ns.workspace)
    workers = case.get("worker_results") or []
    values = sorted({str(w.get("value")) for w in workers
                     if isinstance(w, dict) and w.get("value") is not None})
    if len(values) > 1:
        dispute = {
            "status": "RESEARCH_DISPUTE_OPEN", "resolved_by_vote": False,
            "values": values, "winner": None,
        }
    else:
        dispute = {"status": "NO_DISPUTE", "resolved_by_vote": False,
                   "values": values, "winner": values[0] if values else None}
    claim_digest = None
    if case.get("claim") is not None:
        claim_digest = sha256_bytes(json.dumps(
            case.get("claim"), ensure_ascii=False, sort_keys=True).encode("utf-8"))
    query_receipt = {
        "schema_version": SCHEMA_VERSION,
        "kind": "ChallengeQueryReceipt",
        "query": q,
        "query_sha256": sha256_bytes(q.encode()),
        "executed_at": utc_now(),
        "query_exit": 0,
        "execution_basis": "LOCAL_SOURCE_SCAN",
        "claim_id": str(case.get("claim_id") or "") or None,
        "claim_digest": claim_digest,
        "tested_candidates": len(verified_source_lines),
        "searched_source_hashes": sorted(
            sha256_bytes(line.encode()) for line in verified_source_lines),
        "matched_source_ids": [m["source_id"] for m in matches],
        "matched_locators": [m["locator"] for m in matches],
        "counterexamples": matches,
    }
    receipt_dir = ns.out or ns.workspace or (
        Path(tempfile.gettempdir()) / "ckrs-challenge-receipts")
    receipt_path = receipt_dir / f"challenge-query-{sha256_bytes(q.encode())[:16]}.json"
    write_json_atomic(receipt_path, query_receipt)
    receipt_path = receipt_path.resolve()
    receipt_sha = sha256_bytes(receipt_path.read_bytes())
    res = {
        "schema_version": SCHEMA_VERSION, "kind": "EvidenceChallengeResult",
        "created_at": utc_now(), "status": status,
        "challenge_query": q, "challenge_outcome": outcome,
        "challenge_executed": True,
        "tested_candidates": len(verified_source_lines),
        "claim_id": str(case.get("claim_id") or "") or None,
        "claim_digest": claim_digest,
        "vacuous": False,
        "challenge_execution_basis": "LOCAL_SOURCE_SCAN_EXECUTED_BY_COMMAND",
        "prior_conclusion": prior,
        "revised_conclusion": revised, "counterexamples": matches,
        "revision_basis": revision_basis,
        "raw_query": {
            "query": q, "matched": len(matches),
            "matched_source_ids": [m["source_id"] for m in matches],
            "matched_locators": [m["locator"] for m in matches],
            "receipt_ref": receipt_path.name,
            "receipt_sha256": receipt_sha,
            "query_exit": 0,
        },
        "challenge_query_receipt": {
            "kind": "ChallengeQueryExecution",
            "query": q,
            "query_sha256": sha256_bytes(q.encode()),
            "executed_at": utc_now(),
            "execution_basis": "LOCAL_SOURCE_SCAN",
            "matched_source_ids": [m["source_id"] for m in matches],
            "matched_locators": [m["locator"] for m in matches],
            "source_text_hashes": {
                m["source_id"]: m["text_sha256"] for m in matches
            },
            "receipt_ref": receipt_path.name,
            "receipt_sha256": receipt_sha,
        },
        "experiment": exp_out, "worker_dispute": dispute,
    }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "challenge-result.json", res)
    return {"ok": True, "result": res}


# ------------------------------- Vault -------------------------------------

SAFE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")


def _vault_note_dir(vault: Path, owner: str, note_id: str) -> Path:
    if not SAFE_ID.match(owner or "") or not SAFE_ID.match(note_id or ""):
        raise CliError("VAULT_ID_INVALID", "owner/note_id 不合法", 2)
    v = vault.resolve()
    d = (vault / owner / note_id).resolve()
    try:
        d.relative_to(v)
    except ValueError as exc:
        raise CliError("VAULT_PATH_ESCAPE", "vault 路徑越界", 3) from exc
    return d


def _freshness(evidence: dict) -> str:
    valid = evidence.get("valid_until")
    if valid:
        try:
            if datetime.fromisoformat(str(valid)).date() < datetime.now(
                    timezone.utc).date():
                return "STALE"
        except ValueError:
            pass
    return "FRESH"


def _vault_load_evidence(path: Path | None) -> dict:
    if path is None:
        return {}
    raw, resolved, _ = read_file_checked(path, max_bytes=2 * 1024 * 1024)
    evidence = json.loads(raw.decode("utf-8-sig"))
    parsed = _parse_file_locator(str(evidence.get("locator") or ""))
    if not parsed:
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence locator 必須是 file:<relative>:<line>", 3)
    rel, line_no = parsed
    digest = str(evidence.get("sha256") or evidence.get("digest") or "").lower()
    if not HEX64.match(digest):
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence 必須提供真實 SHA-256", 3)
    base = resolved.parent.resolve()
    source = (base / rel).resolve()
    try:
        source.relative_to(base)
    except ValueError as exc:
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence 路徑越界", 3) from exc
    if not source.is_file():
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       f"vault evidence 原始檔不存在：{rel}", 3)
    data, source_resolved, _ = read_file_checked(
        source, max_bytes=16 * 1024 * 1024)
    if sha256_bytes(data) != digest:
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence 檔案 SHA-256 不符", 3)
    lines = data.decode("utf-8-sig", errors="replace").splitlines()
    if line_no < 1 or line_no > len(lines):
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence locator 行號越界", 3)
    excerpt = str(evidence.get("excerpt") or "").strip()
    if excerpt and excerpt not in lines[line_no - 1]:
        raise CliError("EVIDENCE_FILE_UNRESOLVED",
                       "vault evidence excerpt 與原檔行不符", 3)
    evidence = dict(evidence)
    evidence.update({
        "sha256": digest, "file_sha256": digest,
        "resolved_path": str(source_resolved), "line": line_no,
        "provenance_basis": "REAL_FILE_SHA256_AND_LINE",
    })
    return evidence


def _vault_evidence_state(evidence: dict) -> tuple[bool, str]:
    fp = Path(str(evidence.get("resolved_path") or ""))
    digest = str(evidence.get("file_sha256") or "").lower()
    if not fp.is_file():
        return False, "EVIDENCE_FILE_MISSING"
    if not HEX64.match(digest):
        return False, "EVIDENCE_FILE_SHA256_MISSING"
    data, _, _ = read_file_checked(fp, max_bytes=16 * 1024 * 1024)
    if sha256_bytes(data) != digest:
        return False, "EVIDENCE_FILE_TAMPERED"
    return True, "EVIDENCE_FILE_SHA256_MATCH"


def _vault_revisions(note_dir: Path) -> list[Path]:
    return sorted(note_dir.glob("rev-*.json"))


def cmd_vault_write(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs vault-write", add_help=False)
    p.add_argument("--vault-dir", type=Path, required=True)
    p.add_argument("--owner", required=True)
    p.add_argument("--note-id", required=True)
    p.add_argument("--title", required=True)
    p.add_argument("--content", required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--session", default="session")
    ns = p.parse_args(args)
    nd = _vault_note_dir(ns.vault_dir, ns.owner, ns.note_id)
    if _vault_revisions(nd):
        raise CliError("NOTE_EXISTS", "note 已存在；請用 vault-revise", 3)
    evidence = _vault_load_evidence(ns.evidence)
    nd.mkdir(parents=True, exist_ok=True)
    rev = {
        "schema_version": SCHEMA_VERSION, "kind": "VaultRevision",
        "note_id": ns.note_id, "owner": ns.owner, "revision": 1,
        "title": ns.title, "content": ns.content,
        "evidence": evidence, "created_at": utc_now(),
        "session": ns.session, "previous_revision": None,
        "supersedes": None, "freshness_status": _freshness(evidence),
        "candidate_only": True,
    }
    path = nd / "rev-0001.json"
    write_json_atomic(path, rev)
    return {"ok": True, "note": rev, "path": str(path),
            "digest": sha256_bytes(path.read_bytes())}


def cmd_vault_revise(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs vault-revise", add_help=False)
    p.add_argument("--vault-dir", type=Path, required=True)
    p.add_argument("--owner", required=True)
    p.add_argument("--note-id", required=True)
    p.add_argument("--content", required=True)
    p.add_argument("--evidence", type=Path, required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--session", default="session")
    ns = p.parse_args(args)
    nd = _vault_note_dir(ns.vault_dir, ns.owner, ns.note_id)
    revs = _vault_revisions(nd)
    if not revs:
        raise CliError("NO_STORE_EVIDENCE", "無原始 note，不可 revise", 3)
    prev_path = revs[-1]
    prev_raw = prev_path.read_bytes()
    prev = json.loads(prev_raw.decode("utf-8"))
    evidence = _vault_load_evidence(ns.evidence)
    revision = int(prev["revision"]) + 1
    rev = {
        "schema_version": SCHEMA_VERSION, "kind": "VaultRevision",
        "note_id": ns.note_id, "owner": ns.owner, "revision": revision,
        "title": prev.get("title"), "content": ns.content,
        "evidence": evidence, "created_at": utc_now(),
        "session": ns.session, "previous_revision": revision - 1,
        "supersedes": revision - 1, "revision_reason": ns.reason,
        "freshness_status": _freshness(evidence), "candidate_only": True,
    }
    path = nd / f"rev-{revision:04d}.json"
    write_json_atomic(path, rev)
    # original revision remains byte-identical (append-only history)
    if prev_path.read_bytes() != prev_raw:
        raise CliError("VAULT_HISTORY_MUTATED", "歷史 revision 不可被改寫", 3)
    return {"ok": True, "note": rev, "previous_revision": revision - 1,
            "original_preserved": True, "path": str(path),
            "digest": sha256_bytes(path.read_bytes())}


def cmd_vault_read(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs vault-read", add_help=False)
    p.add_argument("--vault-dir", type=Path, required=True)
    p.add_argument("--owner", required=True)
    p.add_argument("--note-id", required=True)
    p.add_argument("--revision", type=int)
    p.add_argument("--session", default="new-session")
    ns = p.parse_args(args)
    nd = _vault_note_dir(ns.vault_dir, ns.owner, ns.note_id)
    revs = _vault_revisions(nd)
    if not revs:
        raise CliError("NO_STORE_EVIDENCE",
                       "store 無此 owner/note 證據，不可當可驗記憶", 3)
    if ns.revision is not None:
        if ns.revision < 1 or ns.revision > len(revs):
            raise CliError("NO_STORE_EVIDENCE", "指定 revision 不存在", 3)
        path = revs[ns.revision - 1]
    else:
        path = revs[-1]
    raw = path.read_bytes()
    note = json.loads(raw.decode("utf-8"))
    fresh = _freshness(note.get("evidence") or {})
    evidence_resolved, evidence_state = _vault_evidence_state(
        note.get("evidence") or {})
    return {
        "ok": True, "note": note, "revision": note.get("revision"),
        "revision_count": len(revs), "digest": sha256_bytes(raw),
        "store_evidence_present": True,
        "verified_memory": (fresh == "FRESH" and evidence_resolved),
        "freshness_status": fresh, "fresh": fresh == "FRESH",
        "evidence_resolved": evidence_resolved,
        "evidence_state": evidence_state,
        "read_session": ns.session,
    }


# --------------------------- Improvement proposal --------------------------

def _validate_proposal_evidence(evidence: list, input_path: Path) -> list:
    out = []
    for item in evidence:
        if not isinstance(item, dict):
            raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                           "proposal evidence 必須是物件", 3)
        artifact = str(item.get("artifact_path") or item.get("path") or "").strip()
        digest = str(item.get("sha256") or item.get("digest") or "").lower()
        if not artifact or not HEX64.match(digest):
            raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                           "proposal evidence 必須提供 artifact_path 與 SHA-256", 3)
        fp = Path(artifact)
        if not fp.is_absolute():
            fp = input_path.parent / fp
        fp = fp.resolve()
        if not fp.is_file():
            raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                           f"proposal evidence 檔案不存在：{fp}", 3)
        data, resolved, _ = read_file_checked(fp, max_bytes=16 * 1024 * 1024)
        if sha256_bytes(data) != digest:
            raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                           "proposal evidence SHA-256 不符", 3)
        parsed = _parse_file_locator(str(item.get("locator") or ""))
        if parsed:
            _, line_no = parsed
            lines = data.decode("utf-8-sig", errors="replace").splitlines()
            if line_no < 1 or line_no > len(lines):
                raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                               "proposal evidence locator 行號越界", 3)
            excerpt = str(item.get("excerpt") or "").strip()
            if excerpt and excerpt not in lines[line_no - 1]:
                raise CliError("PROPOSAL_EVIDENCE_UNRESOLVED",
                               "proposal evidence excerpt 與原檔行不符", 3)
        copy = dict(item)
        copy.update({"artifact_path": str(resolved),
                     "sha256": digest, "file_sha256": digest})
        out.append(copy)
    return out

def _validate_proposal_comparison(comparison, input_path: Path):
    if not isinstance(comparison, dict):
        return "NO_CONCLUSION", []
    if comparison.get("same_resources") is not True:
        return "NO_CONCLUSION", []
    resources = comparison.get("resources")
    methods = comparison.get("methods") or []
    if not isinstance(resources, dict) or not resources or len(methods) < 2:
        return "NO_CONCLUSION", []
    validated = []
    for item in methods:
        if not isinstance(item, dict):
            return "NO_CONCLUSION", []
        artifact = str(item.get("artifact_path") or item.get("path") or "").strip()
        digest = str(item.get("sha256") or item.get("digest") or "").lower()
        if not artifact or not HEX64.match(digest):
            return "NO_CONCLUSION", []
        fp = Path(artifact)
        if not fp.is_absolute():
            fp = input_path.parent / fp
        fp = fp.resolve()
        if not fp.is_file():
            return "NO_CONCLUSION", []
        data, resolved, _ = read_file_checked(fp, max_bytes=8 * 1024 * 1024)
        if sha256_bytes(data) != digest:
            return "NO_CONCLUSION", []
        try:
            body = json.loads(data.decode("utf-8-sig"))
        except Exception:
            return "NO_CONCLUSION", []
        if body.get("resources") != resources:
            return "NO_CONCLUSION", []
        if str(body.get("method") or "") != str(item.get("name") or ""):
            return "NO_CONCLUSION", []
        score = body.get("score")
        if score is None and isinstance(body.get("metrics"), dict):
            score = body["metrics"].get("score")
        if not isinstance(score, (int, float)):
            return "NO_CONCLUSION", []
        validated.append({
            "name": item.get("name"), "score": score,
            "artifact_path": str(resolved), "sha256": digest,
            "resources": resources,
        })
    return "COMPARABLE_FIXED_RESOURCES", validated

def cmd_proposal_create(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs proposal-create", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path)
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    evidence = case.get("evidence") or []
    if evidence and case.get("no_delta") is not True:
        evidence = _validate_proposal_evidence(evidence, ns.input)
    if case.get("no_delta") is True or not evidence:
        res = {
            "schema_version": SCHEMA_VERSION,
            "kind": "ImprovementProposalResult", "status": "DOGFOOD_ONLY",
            "proposal_created": False, "reason": "NO_REAL_DELTA_OR_EVIDENCE",
            "applied": False,
        }
    else:
        missing = [k for k in ("issue", "small_delta", "affected_requirements",
                               "affected_tests", "rollback")
                   if not case.get(k)]
        if missing:
            raise CliError("PROPOSAL_INCOMPLETE",
                           f"提案缺必要欄位：{','.join(missing)}", 2)
        comparison = case.get("resource_comparison")
        comp_status, validated_methods = _validate_proposal_comparison(
            comparison, ns.input)
        auto_applied = any(bool(case.get(k)) for k in (
            "auto_install", "auto_skill_change", "auto_canonical_write",
            "auto_oracle_change"))
        approved = case.get("approved") is True
        res = {
            "schema_version": SCHEMA_VERSION,
            "kind": "ImprovementProposal",
            "status": "CANDIDATE_PROPOSAL_NOT_ADOPTED",
            "proposal_created": True,
            "subject": case.get("subject"),
            "issue": case.get("issue"),
            "evidence": evidence,
            "small_delta": case.get("small_delta"),
            "affected_requirements": case.get("affected_requirements"),
            "affected_tests": case.get("affected_tests"),
            "rollback": case.get("rollback"),
            "resource_comparison_status": comp_status,
            "resource_comparison": {
                "same_resources": bool(isinstance(comparison, dict)
                                       and comparison.get("same_resources") is True),
                "resources": comparison.get("resources")
                if isinstance(comparison, dict) else None,
                "validated_methods": validated_methods,
            },
            "applied": False,
            "auto_apply_requested": auto_applied,
            "authority": "candidate_only",
            "requires_explicit_approval": True,
        }
        if auto_applied and not approved:
            res["refusal"] = {
                "code": "PROPOSAL_ONLY_NEEDS_APPROVAL",
                "reason": "不得自動安裝工具、改 Skill、寫 canonical 或改 Oracle",
            }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "proposal-result.json", res)
    return {"ok": True, "result": res}


# ------------------------ Quality / cost evaluation ------------------------

def _oracle_score(method: str, task: dict, out: dict) -> dict:
    oracle = task.get("oracle") or {}
    if task.get("kind") == "challenge":
        got_rev = out.get("revised_conclusion") or ""
        exp_rev = oracle.get("revised_conclusion") or ""
        # Same scorer for every method: baseline is not hard-coded wrong.
        correct = bool(exp_rev) and exp_rev in str(got_rev)
        false_verified = False
        counterexamples = out.get("counterexamples") or []
        locators_ok = bool(counterexamples) and all(
            x.get("locator") for x in counterexamples)
        return {
            "task_id": task.get("task_id"), "correct": bool(correct),
            "false_verified": false_verified,
            "all_evidence_located": bool(locators_ok),
            "actual": {"revised_conclusion": out.get("revised_conclusion"),
                       "challenge_outcome": out.get("challenge_outcome")},
            "oracle": oracle,
        }
    claims = {c.get("claim_id"): c for c in out.get("claims") or []}
    want_id = oracle.get("claim_id")
    c = claims.get(want_id) or (next(iter(claims.values()), {}) if claims else {})
    correct = (c.get("status") == oracle.get("claim_status")
               and c.get("selected_value") == oracle.get("selected_value")
               and out.get("research_status") == oracle.get("research_status"))
    false_verified = bool(c.get("status") == "VERIFIED"
                          and oracle.get("claim_status") != "VERIFIED")
    refs = []
    for cc in out.get("claims") or []:
        refs += cc.get("support_refs") or []
        refs += cc.get("contrary_refs") or []
    locators_ok = bool(refs) and all(x.get("locator") for x in refs)
    return {
        "task_id": task.get("task_id"), "correct": bool(correct),
        "false_verified": false_verified,
        "all_evidence_located": bool(locators_ok),
        "actual": {
            "claim_status": c.get("status"),
            "selected_value": c.get("selected_value"),
            "research_status": out.get("research_status"),
        },
        "oracle": oracle,
    }


def _product_tree_digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
            h.update(p.relative_to(root).as_posix().encode())
            h.update(b"\0")
            h.update(p.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def _score_real_research(task: dict, outcome: dict) -> dict:
    """Same scorer for both methods: oracle tokens must appear in actual output
    and every required locator must be present in the recorded locators."""
    oracle = task.get("oracle") or {}
    output = str(outcome.get("actual_output") or "")
    locators = [str(x) for x in (outcome.get("locators") or [])]
    tokens = [str(x) for x in (oracle.get("required_substrings") or [])]
    need_locs = [str(x) for x in (oracle.get("required_locators") or [])]
    content_ok = bool(tokens) and all(t in output for t in tokens)
    loc_ok = bool(need_locs) and all(l in locators for l in need_locs)
    return {
        "correct": bool(content_ok and loc_ok),
        "content_match": content_ok,
        "locator_match": loc_ok,
        "missing_tokens": [t for t in tokens if t not in output],
        "missing_locators": [l for l in need_locs if l not in locators],
    }


def _host_rollout_evidence(path: Path) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=64 * 1024 * 1024)
    events = []
    for line in raw.decode("utf-8", errors="replace").splitlines():
        if line.strip():
            events.append(json.loads(line))
    if len(events) < 4 or events[0].get("type") != "session_meta":
        raise ValueError("host session_meta missing")
    meta = events[0].get("payload") or {}
    if not meta.get("id") or not meta.get("cli_version") or not meta.get("timestamp"):
        raise ValueError("host session_meta fields missing")
    calls, results = {}, {}
    assistant = []
    total_tokens = None
    structured_exit = {}
    final_answer = None
    final_answer_index = None
    task_complete_index = None
    task_complete_message = None
    for index, event in enumerate(events):
        payload = event.get("payload") or {}
        if event.get("type") == "event_msg":
            if payload.get("type") == "item_completed":
                item = payload.get("item") or {}
                if (item.get("type") == "CommandExecution"
                        and item.get("id")
                        and isinstance(item.get("exit_code"), int)):
                    structured_exit[str(item["id"])] = int(item["exit_code"])
            elif payload.get("type") == "task_complete":
                task_complete_index = index
                task_complete_message = payload.get("last_agent_message")
            continue
        if event.get("type") != "response_item":
            continue
        typ = payload.get("type")
        if typ in ("function_call", "custom_tool_call"):
            cid = str(payload.get("call_id") or "")
            if not cid:
                raise ValueError("tool call without call_id")
            if typ == "function_call":
                try:
                    arg = json.loads(payload.get("arguments") or "{}")
                except Exception:
                    arg = {}
                cmd = arg.get("cmd") if isinstance(arg, dict) and isinstance(arg.get("cmd"), str) else str(payload.get("arguments") or "")
            else:
                cmd = str(payload.get("input") or "")
            calls[cid] = {"command": cmd, "name": payload.get("name")}
        elif typ in ("function_call_output", "custom_tool_call_output"):
            cid = str(payload.get("call_id") or "")
            out = str(payload.get("output") or "")
            m = re.search(r"(?:Process exited with code|Exit code:)\s*(-?\d+)", out)
            text_exit = int(m.group(1)) if m else None
            call_name = str((calls.get(cid) or {}).get("name") or "").lower()
            is_command_tool = (
                "exec_command" in call_name or "shell_command" in call_name
                or call_name in ("shell", "local_shell", "command_execution"))
            structured = structured_exit.get(cid)
            if is_command_tool and structured is None:
                raise ValueError(
                    f"command tool call {cid} ({call_name}) lacks structured "
                    "CommandExecution exit_code")
            if text_exit is not None and structured is not None \
                    and text_exit != structured:
                raise ValueError(
                    f"exit code conflict for {cid}: text={text_exit} "
                    f"structured={structured}")
            results[cid] = {
                "output": out,
                "exit_code": structured if structured is not None else text_exit,
            }
        elif typ == "message" and payload.get("role") == "assistant":
            texts = []
            for part in payload.get("content") or []:
                if isinstance(part, dict) and part.get("text"):
                    assistant.append(str(part["text"]))
                    texts.append(str(part["text"]))
            if (payload.get("phase") == "final_answer"
                    and payload.get("status") == "completed" and texts):
                final_answer = "\n".join(texts)
                final_answer_index = index
    if not calls or any(cid not in results for cid in calls):
        raise ValueError("host tool call/result events missing")
    tools = [{**calls[cid], **results[cid]} for cid in calls]
    for event in events:
        payload = event.get("payload") or {}
        if event.get("type") == "event_msg" and payload.get("type") == "token_count":
            usage = (payload.get("info") or {}).get("total_token_usage") or {}
            if usage.get("total_tokens"):
                total_tokens = int(usage["total_tokens"])
    if not total_tokens or int(total_tokens) <= 0:
        raise ValueError("host rollout token_count missing or non-positive")
    completed = bool(
        final_answer and final_answer_index is not None
        and task_complete_index is not None
        and task_complete_index > final_answer_index
        and isinstance(task_complete_message, str)
        and task_complete_message.strip() == final_answer.strip()
    )
    return {"tools": tools, "assistant_texts": assistant,
            "final_answer": final_answer, "completed": completed,
            "total_tokens": total_tokens,
            "model_provider": str(meta.get("model_provider") or ""),
            "session_id": str(meta.get("id"))}


_CKRS_BENCH_TREATMENT_SUBCOMMANDS = {
    "evidence-verify", "evidence-challenge", "evidence-research",
}
_CKRS_BENCH_BASELINE_SUBCOMMANDS = {"evidence-baseline"}


def _bench_cli_subcommands(command: str) -> list[str]:
    return [m.group(1) for m in re.finditer(
        r"ckrs\.py[\"']?\s+([A-Za-z0-9_-]+)",
        str(command or ""), re.I)]


def _validate_research_benchmark_receipt(path: Path,
                                         subject_root: Path | None = None) -> dict:
    raw, resolved, _ = read_file_checked(path, max_bytes=16 * 1024 * 1024)
    r = json.loads(raw.decode("utf-8-sig"))
    errors = []
    if r.get("kind") != "NativeResearchBenchmarkReceipt":
        errors.append("KIND_INVALID")
    if r.get("host") != "Work/Codex":
        errors.append("HOST_INVALID")
    subject = _product_tree_digest(subject_root or PRODUCT_ROOT)
    if r.get("subject_digest") != subject:
        errors.append("SUBJECT_MISMATCH")
    version = json.loads((PLUGIN_ROOT / "plugin.json").read_text(
        encoding="utf-8"))["version"]
    if r.get("version") != version:
        errors.append("VERSION_MISMATCH")
    tasks = r.get("tasks") or []
    kinds = [t.get("kind") for t in tasks if isinstance(t, dict)]
    if len(tasks) != 3 or set(kinds) != {
            "cross_file", "wrong_prior", "recent_version_conflict"}:
        errors.append("THREE_REPRESENTATIVE_TASKS_REQUIRED")
    if r.get("answers_withheld_from_workers") is not True:
        errors.append("ANSWER_WITHHELD_NOT_VERIFIED")
    if r.get("same_scorer") is not True or r.get("same_model") is not True:
        errors.append("CONTROL_EQUALITY_NOT_VERIFIED")
    if r.get("resource_control_equal") is not True:
        errors.append("RESOURCE_CONTROL_NOT_EQUAL")
    if r.get("self_eval_used") is not False:
        errors.append("SELF_EVAL_NOT_ALLOWED")
    model = r.get("model")
    if not str(model or "").strip():
        errors.append("MODEL_MISSING")
    methods_in = r.get("methods") or {}
    methods_out = {}
    task_by_id = {str(t.get("task_id")): t for t in tasks if isinstance(t, dict)}
    base_resources = r.get("resources")
    for tid, task in task_by_id.items():
        ci = task.get("case_input") or {}
        ip = Path(str(ci.get("path") or ""))
        digest = str(ci.get("sha256") or "")
        if not ip.is_file() or sha256_bytes(ip.read_bytes()) != digest:
            errors.append(f"CASE_INPUT_MISSING_OR_TAMPERED:{tid}")
        sr = Path(str(task.get("source_root") or ""))
        if not sr.is_dir():
            errors.append(f"SOURCE_ROOT_MISSING:{tid}")
    for method_name in ("ckrs_evidence", "single_source_baseline"):
        m = methods_in.get(method_name) or {}
        if m.get("resources") != base_resources:
            errors.append(f"RESOURCE_CONTROL_NOT_EQUAL:{method_name}")
        outcomes = m.get("outcomes") or []
        if len(outcomes) != 3:
            errors.append(f"OUTCOMES_INCOMPLETE:{method_name}")
            continue
        by_task = {str(o.get("task_id")): o for o in outcomes if isinstance(o, dict)}
        if set(by_task) != set(task_by_id):
            errors.append(f"TASK_SET_MISMATCH:{method_name}")
            continue
        scored_outcomes = []
        for tid, task in task_by_id.items():
            o = by_task[tid]
            scored = _score_real_research(task, o)
            if o.get("correct") is not None and bool(o.get("correct")) != scored["correct"]:
                errors.append(f"SCORE_MISMATCH:{method_name}:{tid}")
            if not str(o.get("actual_output") or "").strip():
                errors.append(f"ACTUAL_OUTPUT_MISSING:{method_name}:{tid}")
            if o.get("model") != model:
                errors.append(f"MODEL_MISMATCH:{method_name}:{tid}")
            usage = o.get("token_usage") or {}
            if (usage.get("verified") is not True
                    or usage.get("basis") != "HOST_SESSION_ROLLOUT_TOKEN_USAGE"
                    or int(usage.get("total_tokens") or 0) <= 0):
                errors.append(f"TOKEN_USAGE_UNVERIFIED:{method_name}:{tid}")
            if not isinstance(o.get("elapsed_ms"), (int, float)) or o["elapsed_ms"] <= 0:
                errors.append(f"ELAPSED_TIME_MISSING:{method_name}:{tid}")
            if not isinstance(o.get("interventions"), int) or o["interventions"] < 0:
                errors.append(f"INTERVENTIONS_INVALID:{method_name}:{tid}")
            ci = task.get("case_input") or {}
            case_input_path = Path(str(ci.get("path") or ""))
            case_input_sha = str(ci.get("sha256") or "")
            source_root = Path(str(task.get("source_root") or ""))
            if o.get("case_input_sha256") != case_input_sha:
                errors.append(f"CASE_INPUT_BINDING_MISMATCH:{method_name}:{tid}")
            tf = Path(str(o.get("trace_file") or ""))
            if not tf.is_file() or sha256_bytes(tf.read_bytes()) != o.get("trace_sha256"):
                errors.append(f"TRACE_MISSING_OR_TAMPERED:{method_name}:{tid}")
            else:
                try:
                    rollout = _host_rollout_evidence(tf)
                except Exception:  # noqa: BLE001
                    errors.append(f"HOST_ROLLOUT_INVALID:{method_name}:{tid}")
                    rollout = None
                if rollout is not None:
                    if rollout.get("completed") is not True:
                        errors.append(f"HOST_ROLLOUT_NOT_COMPLETED:{method_name}:{tid}")
                    if int(rollout["total_tokens"]) != int(usage.get("total_tokens") or 0):
                        errors.append(f"TOKEN_USAGE_ROLLOUT_MISMATCH:{method_name}:{tid}")
                    if str(o.get("actual_output") or "").strip() not in "\n".join(
                            rollout["assistant_texts"]):
                        errors.append(f"ACTUAL_OUTPUT_NOT_FROM_HOST_ROLLOUT:{method_name}:{tid}")
                    if rollout["model_provider"] and rollout["model_provider"] != str(model):
                        errors.append(f"MODEL_ROLLOUT_MISMATCH:{method_name}:{tid}")
                    if task.get("kind") == "wrong_prior":
                        expected_subcommand = (
                            "evidence-challenge" if method_name == "ckrs_evidence"
                            else "evidence-baseline")
                    else:
                        expected_subcommand = (
                            "evidence-verify" if method_name == "ckrs_evidence"
                            else "evidence-baseline")
                    expected_result_kind = {
                        "evidence-verify": "EvidenceVerificationResult",
                        "evidence-challenge": "EvidenceChallengeResult",
                        "evidence-baseline": "BaselineEvidenceResult",
                    }[expected_subcommand]
                    input_norm = str(case_input_path).replace("\\", "/").lower()
                    source_norm = str(source_root).replace("\\", "/").lower()
                    cli_ok = False
                    for tool in rollout["tools"]:
                        cmd = str(tool.get("command") or "")
                        cmd_norm = cmd.replace("\\", "/").lower()
                        out_text = str(tool.get("output") or "")
                        if (tool.get("exit_code") == 0
                                and "ckrs.py" in cmd_norm
                                and expected_subcommand in _bench_cli_subcommands(cmd)
                                and "--input" in cmd_norm
                                and input_norm in cmd_norm
                                and "--source-root" in cmd_norm
                                and source_norm in cmd_norm
                                and expected_result_kind in out_text):
                            cli_ok = True
                            break
                    if not cli_ok:
                        prefix = ("CKRS_TREATMENT_EVIDENCE_CLI_NOT_EXECUTED"
                                  if method_name == "ckrs_evidence"
                                  else "BASELINE_EVIDENCE_CLI_NOT_EXECUTED")
                        errors.append(f"{prefix}:{method_name}:{tid}")
            pf = Path(str(o.get("prompt_file") or ""))
            if not pf.is_file() or sha256_bytes(pf.read_bytes()) != o.get("prompt_sha256"):
                errors.append(f"PROMPT_MISSING_OR_TAMPERED:{method_name}:{tid}")
            else:
                ptext = pf.read_text(encoding="utf-8", errors="replace")
                for token in task.get("oracle", {}).get("required_substrings") or []:
                    if str(token) in ptext:
                        errors.append(f"ORACLE_LEAKED_IN_PROMPT:{method_name}:{tid}")
            scored_outcomes.append({
                "task_id": tid, "correct": scored["correct"],
                "content_match": scored["content_match"],
                "locator_match": scored["locator_match"],
                "actual_output": str(o.get("actual_output") or "")[:2000],
                "elapsed_ms": o.get("elapsed_ms"),
                "token_usage": usage,
                "interventions": o.get("interventions"),
                "trace_file": str(tf), "trace_sha256": o.get("trace_sha256"),
            })
        methods_out[method_name] = {
            "correct_tasks": sum(1 for x in scored_outcomes if x["correct"]),
            "accuracy": round(sum(1 for x in scored_outcomes if x["correct"])
                              / max(1, len(scored_outcomes)), 4),
            "outcomes": scored_outcomes,
            "resources": m.get("resources") or r.get("resources"),
        }
    if errors:
        return {
            "schema_version": SCHEMA_VERSION, "kind": "QualityEvaluation",
            "status": "NO_CONCLUSION", "reason": "REAL_RESEARCH_RECEIPT_INVALID",
            "validation_errors": errors,
            "eligible_for_required_positive": False,
        }
    return {
        "schema_version": SCHEMA_VERSION, "kind": "QualityEvaluation",
        "status": "BENCHMARK_COMPLETE",
        "evaluation_basis": "real_native_research_comparison_same_model_sources_resources_oracle",
        "eligible_for_required_positive": True,
        "self_eval_used": False,
        "report_length_used_as_metric": False,
        "source_count_used_as_metric": False,
        "old_benchmark_reused": False,
        "resource_control_equal": True,
        "resource_control": r.get("resources"),
        "model": model,
        "task_kinds": sorted(kinds),
        "methods": methods_out,
        "answers_withheld_from_workers": True,
        "same_scorer": True,
        "same_model": True,
        "receipt": {"path": str(resolved), "sha256": sha256_bytes(raw)},
        "conclusion": "COMPARABLE_REAL_RESEARCH_OUTPUTS_UNDER_SAME_CONTROLS",
    }


def cmd_quality_eval(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs quality-eval", add_help=False)
    p.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    p.add_argument("--subject-root", type=Path, default=PRODUCT_ROOT)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--research-receipt", type=Path)
    ns = p.parse_args(args)
    if ns.research_receipt is not None:
        res = _validate_research_benchmark_receipt(
            ns.research_receipt, ns.subject_root)
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "quality-result.json", res)
        return {"ok": True, "result": res}
    if ns.dataset is None or not ns.dataset.is_file():
        res = {"schema_version": SCHEMA_VERSION, "kind": "QualityEvaluation",
               "status": "NO_CONCLUSION",
               "reason": "DATASET_REQUIRED" if ns.dataset is None else "DATASET_MISSING"}
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "quality-result.json", res)
        return {"ok": True, "result": res}
    dataset = _load_json(ns.dataset)
    tasks = dataset.get("tasks") or []
    oracle_present = all(t.get("oracle") for t in tasks)
    if len(tasks) < 3 or not oracle_present:
        res = {"schema_version": SCHEMA_VERSION, "kind": "QualityEvaluation",
               "status": "NO_CONCLUSION",
               "reason": "INCOMPLETE_DATASET_OR_ORACLE",
               "task_count": len(tasks), "oracle_present": oracle_present}
        write_json_atomic(ns.out / "quality-result.json", res)
        return {"ok": True, "result": res}
    bench_root = ns.dataset.resolve().parent
    source_root = bench_root / "sources"
    program_root = (bench_root.parents[1]
                    if len(bench_root.parents) >= 2 else bench_root)
    resources = {
        "processes_per_run": 1, "steps_cap": 1,
        "timeout_seconds": 20, "token_budget": 20000,
    }
    ns.out.mkdir(parents=True, exist_ok=True)
    methods = {
        "single_source_baseline": "evidence-baseline",
        "ckrs_evidence": None,
    }
    method_results = {}
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    for method, base_cmd in methods.items():
        outcomes = []
        for ti, task in enumerate(tasks, start=1):
            # Short relative paths avoid Windows legacy MAX_PATH failures when
            # the caller supplies a long temp directory.
            method_dir = "base" if method == "single_source_baseline" else "ev"
            tmp = ns.out / method_dir / f"t{ti}"
            tmp.mkdir(parents=True, exist_ok=True)
            case_path = tmp / "case.json"
            if task.get("kind") == "challenge":
                case_payload = task["input"]
                workspace = tmp / "workspace"
                workspace.mkdir(parents=True, exist_ok=True)
                prog = task.get("experiment_program")
                if isinstance(prog, dict):
                    rel = Path(str(prog.get("path") or ""))
                    src = (program_root / rel).resolve()
                    try:
                        src.relative_to(program_root.resolve())
                    except ValueError as exc:
                        raise CliError(
                            "BENCHMARK_PROGRAM_OUTSIDE_PRODUCT",
                            str(rel), 3) from exc
                    if not src.is_file():
                        raise CliError(
                            "BENCHMARK_PROGRAM_MISSING", str(rel), 2)
                    (workspace / "experiment.py").write_bytes(src.read_bytes())
                    fixture = src.parent / "config.toml"
                    if fixture.is_file():
                        (workspace / "config.toml").write_bytes(
                            fixture.read_bytes())
                    case_payload = {
                        **case_payload,
                        "experiment": {
                            "command": ["python", "experiment.py"],
                            "expected_observation": prog.get(
                                "expected_observation"),
                            "timeout_seconds": 20,
                        },
                    }
            else:
                case_payload = task["input"]
                # Materialize an actual local query receipt for benchmark
                # verify tasks; evidence-verify never trusts inline ran/outcome.
                case_payload = json.loads(json.dumps(case_payload, ensure_ascii=False))
                sources = case_payload.get("sources") or []
                rdir = tmp / "challenge-receipts"
                rdir.mkdir(parents=True, exist_ok=True)
                for claim in case_payload.get("claims") or []:
                    ch = claim.get("challenge") or {}
                    q = str(ch.get("query") or "").strip()
                    if not q or ch.get("receipt_path"):
                        continue
                    matched = [
                        s for s in sources
                        if q.casefold() in str(s.get("excerpt") or "").casefold()]
                    rr = {
                        "schema_version": SCHEMA_VERSION,
                        "kind": "ChallengeQueryReceipt",
                        "query": q,
                        "query_sha256": sha256_bytes(q.encode()),
                        "executed_at": utc_now(),
                        "query_exit": 0,
                        "execution_basis": "BENCHMARK_LOCAL_SOURCE_SCAN",
                        "searched_source_hashes": sorted(
                            sha256_bytes(str(s.get("excerpt") or "").encode())
                            for s in sources),
                        "matched_source_ids": [
                            str(s.get("source_id") or s.get("id")) for s in matched],
                        "matched_locators": [s.get("locator") for s in matched],
                        "counterexamples": [],
                    }
                    rpath = rdir / (
                        f"query-{sha256_bytes((claim.get('claim_id') or 'c').encode())[:12]}.json")
                    write_json_atomic(rpath, rr)
                    ch.update({
                        "receipt_path": str(rpath),
                        "receipt_sha256": sha256_bytes(rpath.read_bytes()),
                    })
            case_path.write_text(json.dumps(case_payload, ensure_ascii=False,
                                            indent=2), encoding="utf-8")
            out_dir = tmp / "out"
            cmd_name = (base_cmd or (
                "evidence-challenge" if task.get("kind") == "challenge"
                else "evidence-verify"))
            argv = [sys.executable, str(CLI), cmd_name, "--input",
                    str(case_path), "--out", str(out_dir)]
            if task.get("kind") != "challenge":
                argv += ["--source-root", str(source_root)]
            if task.get("kind") == "challenge":
                argv += ["--workspace", str(workspace), "--source-root",
                         str(source_root)]
            proc = subprocess.run(
                argv,
                env=env, cwd=str(program_root), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=20, check=False)
            if proc.returncode != 0:
                payload = {"error": proc.stdout[-500:] + proc.stderr[-500:]}
            else:
                stdout_obj = json.loads(proc.stdout)
                payload = stdout_obj.get("result") or {}
                if not payload and cmd_name == "evidence-verify":
                    result_file = out_dir / "evidence-result.json"
                    if result_file.is_file():
                        payload = json.loads(
                            result_file.read_text(encoding="utf-8"))
            score = _oracle_score(method, task, payload)
            outcomes.append(score)
        method_results[method] = {
            "correct_tasks": sum(1 for x in outcomes if x["correct"]),
            "accuracy": round(sum(1 for x in outcomes if x["correct"])
                              / len(outcomes), 4),
            "false_verified": sum(1 for x in outcomes
                                  if x["false_verified"]),
            "citation_coverage": round(sum(
                1 for x in outcomes if x["all_evidence_located"])
                / len(outcomes), 4),
            "resources": resources,
            "outcomes": outcomes,
        }
    res = {
        "schema_version": SCHEMA_VERSION, "kind": "QualityEvaluation",
        "status": "FIXTURE_CONTRACT_ONLY",
        "eligible_for_required_positive": False,
        "evaluation_basis": "deterministic_fixture_contract_only_not_research_quality",
        "self_eval_used": False,
        "report_length_used_as_metric": False,
        "source_count_used_as_metric": False,
        "old_benchmark_reused": False,
        "resource_control_equal": True,
        "resource_control": resources,
        "task_kinds": [t.get("kind") for t in tasks],
        "methods": method_results,
        "conclusion": "ONLY_COMPARABLE_UNDER_FIXED_RESOURCES_AND_ORACLE",
    }
    write_json_atomic(ns.out / "quality-result.json", res)
    return {"ok": True, "result": res}


# --------------------------- Authority boundary ----------------------------

def cmd_authority_check(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs authority-check", add_help=False)
    p.add_argument("--receipt", type=Path, required=True)
    ns = p.parse_args(args)
    r = _load_json(ns.receipt)
    reasons = []
    if r.get("maker_self_signed") is True:
        reasons.append("SELF_SIGN_REJECTED")
    borrowed = str(r.get("borrowed_source") or "").lower()
    if "pa-ases" in borrowed or r.get("borrow_pa_ases") is True:
        reasons.append("BORROWED_PAASES_REJECTED")
    exact = r.get("exact_cases")
    required = r.get("required_exact_cases")
    if not isinstance(exact, list) or not isinstance(required, list) or \
            set(exact) != set(required) or len(exact) != len(required):
        reasons.append("EXACT_SET_MISMATCH")
    if r.get("required_skipped") or r.get("skipped"):
        reasons.append("REQUIRED_SKIP_REJECTED")
    if r.get("tamper") is True:
        reasons.append("TAMPER_REJECTED")
    if r.get("host") and r.get("current_host") and \
            r.get("host") != r.get("current_host"):
        reasons.append("FOREIGN_HOST_REJECTED")
    if r.get("scope_class") == "FORMAL" or r.get("claim_formal") is True:
        authorized = (r.get("independent_authority") is True and not reasons)
        return {
            "ok": True,
            "result": {
                "schema_version": SCHEMA_VERSION,
                "kind": "AuthorityCheckResult",
                "status": "FORMAL_AUTHORITY_ACCEPTED" if authorized
                else "FORMAL_CLAIM_REJECTED",
                "authorized_formal": authorized,
                "formal_adoption": authorized,
                "reasons": reasons,
                "scope_class": r.get("scope_class"),
            },
        }
    return {
        "ok": True,
        "result": {
            "schema_version": SCHEMA_VERSION,
            "kind": "AuthorityCheckResult",
            "status": "LOCAL_TEST_ONLY",
            "scope_class": r.get("scope_class") or "TEST_ENV_ONLY",
            "formal_adoption": False,
            "private_candidate_separate": True,
            "maker_self_sign_cannot_promote": True,
            "reasons": reasons,
            "note": "Local TEST_ENV_ONLY evidence; formal adoption belongs to an independent authority",
        },
    }


def _embedded_raw_root(input_path: Path, value) -> Path | None:
    """Allow only a relative embedded raw_root confined under the input dir."""
    if not isinstance(value, str) or not value.strip():
        return None
    rel = Path(value.strip())
    if rel.is_absolute() or rel.drive or ".." in rel.parts:
        return None
    try:
        base = input_path.resolve().parent
        candidate = (base / rel).resolve(strict=False)
        candidate.relative_to(base)
        return candidate
    except (OSError, ValueError):
        return None


def cmd_evidence_r5_verify(args: list[str], ctx: dict) -> dict:
    """r5 four-axis evidence verification with four-way source isolation."""
    del ctx
    p = JsonParser(prog="ckrs evidence-r5-verify", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--raw-root", type=Path)
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    raw_root = ns.raw_root
    if raw_root is None:
        raw_root = _embedded_raw_root(ns.input, case.get("raw_root"))
    result = r5.verify_evidence_case(case, raw_root=raw_root)
    ns.out.mkdir(parents=True, exist_ok=True)
    write_json_atomic(ns.out / "r5-evidence-result.json", result)
    return {"ok": True, "result": result}


def cmd_research_eval_check(args: list[str], ctx: dict) -> dict:
    """r5 fresh baseline -> target -> three-arm research evaluation contract."""
    del ctx
    p = JsonParser(prog="ckrs research-eval-check", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--raw-root", type=Path)
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    raw_root = ns.raw_root
    if raw_root is None:
        raw_root = _embedded_raw_root(ns.input, case.get("raw_root"))
    result = r5.validate_research_evaluation(case, raw_root=raw_root)
    ns.out.mkdir(parents=True, exist_ok=True)
    write_json_atomic(ns.out / "research-eval-result.json", result)
    return {"ok": True, "result": result}


def cmd_budget_track_check(args: list[str], ctx: dict) -> dict:
    """r5 standard/high_allowance cost track validation."""
    del ctx
    p = JsonParser(prog="ckrs budget-track-check", add_help=False)
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    ns = p.parse_args(args)
    case = _load_json(ns.input)
    policy = case.get("policy")
    if not isinstance(policy, dict):
        policy = {}
    result = r5.evaluate_budget_track(
        case.get("usage") or {}, mode=case.get("mode") or "standard",
        opt_in=bool(case.get("opt_in")), policy=policy,
        scope_ref=str(case.get("scope_ref")
                      or policy.get("scope_ref") or "").strip())
    ns.out.mkdir(parents=True, exist_ok=True)
    write_json_atomic(ns.out / "budget-track-result.json", result)
    return {"ok": True, "result": result}


def register(api) -> None:
    api.command("evidence-verify", cmd_evidence_verify,
                "核證 claims、雙獨立支持、反證、Coverage 與 ledgers")
    api.command("evidence-baseline", cmd_evidence_baseline,
                "評估用單一來源 naive baseline")
    api.command("evidence-challenge", cmd_evidence_challenge,
                "具名反查、反例修訂、實驗鑑別與 dispute")
    api.command("vault-write", cmd_vault_write, "寫入不可變候選研究 note")
    api.command("vault-revise", cmd_vault_revise, "追加修訂並保留原 note")
    api.command("vault-read", cmd_vault_read, "新 session 讀回 store 證據與 freshness")
    api.command("proposal-create", cmd_proposal_create,
                "由真差量產生 Improvement Proposal（不自動採用）")
    api.command("quality-eval", cmd_quality_eval,
                "固定資源/oracle 的 3 類代表性研究評估")
    api.command("authority-check", cmd_authority_check,
                "拒自簽/借 PA-ASES/缺 exact-set/skip/tamper/foreign 正式宣稱")
    api.command("evidence-r5-verify", cmd_evidence_r5_verify,
                "r5 四軸證據、operator-fed 隔離、來源品質、organizations 去重與 formal digest")
    api.command("research-eval-check", cmd_research_eval_check,
                "r5 fresh baseline/target/三臂矩陣、成本軌與 UPGRADE_EFFECTIVE 契約")
    api.command("budget-track-check", cmd_budget_track_check,
                "r5 standard ≤1.0x 與 opt-in high_allowance 2x/2.5x/3x 成本軌")
