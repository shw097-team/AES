"""CKRS r5 contract validators (TEST_ENV_ONLY, pure deterministic helpers).

These helpers implement the thin r5 deltas over the existing v0.2.2 research
stack: operator-fed intake isolation, source-quality declarations, upstream
de-duplication, four-axis claim dispositions, formal digest binding, budget
tracks and the fresh research-evaluation contract.  They never execute
retrieved content and never upgrade an acquisition class.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


SCHEMA_VERSION = 1
ACQUISITION_CLASSES = (
    "DIRECT_U1_GET", "OPERATOR_FED_NOT_DIRECT_FETCH", "LOCAL_SOURCE",
)
SOURCE_QUALITY_CLASSES = (
    "CURRENT_PRIMARY", "LEGACY", "THIRD_PARTY_SUMMARY",
    "INDEPENDENT_MEASUREMENT", "COMPETITOR",
)
PRIMARY_OR_INDEPENDENT = ("CURRENT_PRIMARY", "INDEPENDENT_MEASUREMENT")
COVERAGE_OUTCOMES = (
    "HIT", "NO_MATCH", "UNAVAILABLE", "NOT_CONFIGURED", "ACCESS_DENIED",
    "ERROR", "PARTIAL", "SKIPPED", "NOT_APPLICABLE", "NOT_RUN",
)
TELEMETRY_PROVENANCES = ("HOST_TELEMETRY", "SELF_REPORTED", "ABSENT", "UNKNOWN")
TRACK_POLICY_KEYS = ("standard", "high_allowance")
SECOND_LEVEL_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au",
    "co.jp", "ne.jp", "or.jp", "com.tw", "org.tw", "edu.tw", "gov.tw",
    "com.cn", "net.cn", "org.cn", "com.hk", "org.hk",
}


def canonical_json(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_obj(obj) -> str:
    return sha256_bytes(canonical_json(obj))


def _lower(value) -> str:
    return str(value or "").strip().lower()


def _int_or_zero(value) -> int:
    if isinstance(value, bool) or value is None:
        return 0
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return 0


def _finite_float(value, default=None):
    """Return a finite float or default, without leaking OverflowError."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _ttl_seconds(value) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().upper()
    match = re.fullmatch(
        r"P(?:(\d+(?:\.\d+)?)D)?"
        r"(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?",
        text)
    if not match or not any(match.groups()):
        return None
    if "T" in text and not any(match.groups()[1:]):
        return None
    days, hours, minutes, seconds = (
        float(x) if x is not None else 0.0 for x in match.groups())
    total = days * 86400 + hours * 3600 + minutes * 60 + seconds
    return total if math.isfinite(total) and total > 0 else None


def _parse_utc(value) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _valid_extension_auth(ext, scope_ref: str = "") -> bool:
    if not isinstance(ext, dict):
        return False
    if ext.get("approval_provenance") != "OWNER_APPROVAL":
        return False
    if not all(isinstance(ext.get(k), str) and ext.get(k).strip()
               for k in ("approved_by", "scope_ref", "approval_ref",
                         "approval_id")):
        return False
    if not re.fullmatch(r"[0-9a-f]{64}",
                        ext.get("approval_ref").strip().lower()):
        return False
    if scope_ref and ext.get("scope_ref") != scope_ref:
        return False
    ttl_seconds = _ttl_seconds(ext.get("ttl"))
    if ttl_seconds is None:
        return False
    now = datetime.now(timezone.utc)
    if ext.get("expires_at") is not None:
        expires = _parse_utc(ext.get("expires_at"))
        return expires is not None and expires > now
    approved = _parse_utc(ext.get("approved_at") or ext.get("at"))
    if approved is None:
        return False
    return approved.timestamp() + ttl_seconds > now.timestamp()


def canonical_url(url: str) -> str:
    text = str(url or "").strip()
    if not text:
        return ""
    parts = urlsplit(text)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower().rstrip(".")
    port = parts.port
    netloc = host
    if port and not ((scheme == "http" and port == 80)
                     or (scheme == "https" and port == 443)):
        netloc = f"{host}:{port}"
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    path = path.rstrip("/") or "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def registrable_org(host_or_url: str) -> str:
    value = str(host_or_url or "").strip().lower()
    if "://" in value:
        value = (urlsplit(value).hostname or "").lower()
    value = value.rstrip(".")
    if not value:
        return ""
    labels = [x for x in value.split(".") if x]
    if len(labels) <= 2:
        return ".".join(labels)
    last2 = ".".join(labels[-2:])
    if last2 in SECOND_LEVEL_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return last2


def make_direct_receipt(original_url: str, content_sha256: str,
                        receipt_id: str, raw_ref: str, *,
                        pinned_ip: bool = True) -> dict:
    """Create a canonical DirectU1GetReceipt generated by the real U1 client."""
    if (not raw_ref or raw_ref.startswith(("/", "\\")) or ":" in raw_ref
            or ".." in Path(raw_ref).parts):
        raise ValueError("raw_ref must be a confined relative path")
    receipt = {
        "kind": "DirectU1GetReceipt",
        "issuer": "ckrs_u1_client",
        "receipt_id": str(receipt_id),
        "method": "GET",
        "credentials_sent": False,
        "write_allowed": False,
        "allowlist_verified": True,
        "public_ip_pinned": bool(pinned_ip),
        "redirect_private_blocked": True,
        "origin_verified": True,
        "original_url": str(original_url),
        "content_sha256": str(content_sha256).lower(),
        "raw_ref": raw_ref,
        "raw_sha256": str(content_sha256).lower(),
    }
    receipt["receipt_sha256"] = digest_obj(receipt)
    return receipt


def _direct_receipt_valid(receipt, src: dict, raw_root: Path | None = None) -> bool:
    if not isinstance(receipt, dict):
        return False
    if receipt.get("kind") != "DirectU1GetReceipt":
        return False
    if receipt.get("issuer") != "ckrs_u1_client":
        return False
    if not (isinstance(receipt.get("receipt_id"), str)
            and receipt.get("receipt_id")):
        return False
    if not (receipt.get("method") == "GET"
            and receipt.get("credentials_sent") is False
            and receipt.get("write_allowed") is False
            and receipt.get("allowlist_verified") is True
            and receipt.get("public_ip_pinned") is True
            and receipt.get("redirect_private_blocked") is True
            and receipt.get("origin_verified") is True):
        return False
    # Integrity binding: receipt digest must be the canonical digest of the
    # receipt body excluding receipt_sha256, and the receipt must bind the
    # original URL and fetched content hash actually present on the source.
    claimed = str(receipt.get("receipt_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", claimed):
        return False
    body = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    if digest_obj(body) != claimed:
        return False
    content_sha = str(src.get("content_sha256") or src.get("digest") or "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", content_sha):
        return False
    if str(receipt.get("content_sha256") or "").lower() != content_sha:
        return False
    raw_ref = str(receipt.get("raw_ref") or "")
    if (not raw_ref or raw_ref.startswith(("/", "\\")) or ":" in raw_ref
            or ".." in Path(raw_ref).parts):
        return False
    if str(receipt.get("raw_sha256") or "").lower() != content_sha:
        return False
    # The receipt must bind an actual captured raw file under the caller's
    # explicit raw root; the raw file's bytes must hash to content_sha256.
    target = _safe_raw_file(raw_root, raw_ref)
    if target is None:
        return False
    try:
        if sha256_bytes(target.read_bytes()) != content_sha:
            return False
    except OSError:
        return False
    src_urls = {
        str(src.get("url") or ""), str(src.get("final_url") or ""),
        str(src.get("original_url") or ""),
        canonical_url(str(src.get("url") or src.get("final_url") or "")),
    } - {""}
    rurl = str(receipt.get("original_url") or "")
    if not rurl or not ({rurl, canonical_url(rurl)} & src_urls):
        return False
    return True


def _quality_of(src: dict) -> tuple[str | None, bool, list[str]]:
    """Return (class or None, valid_declaration, reason codes)."""
    reasons: list[str] = []
    raw = src.get("source_quality")
    if isinstance(raw, dict):
        klass = str(raw.get("class") or raw.get("declared") or "").strip()
        partial = bool(raw.get("partial") or raw.get("missing"))
        suspicious = bool(raw.get("suspicious"))
    else:
        klass = str(raw or "").strip()
        partial = bool(src.get("source_quality_partial")
                       or src.get("source_quality_missing"))
        suspicious = bool(src.get("source_quality_suspicious"))
    if suspicious:
        reasons.append("SOURCE_QUALITY_SUSPICIOUS_EXPOSED_ONLY")
    if not klass:
        reasons.append("SOURCE_QUALITY_UNDECLARED_PARTIAL")
        return None, False, reasons
    if klass not in SOURCE_QUALITY_CLASSES:
        reasons.append("SOURCE_QUALITY_INVALID")
        return None, False, reasons
    if partial:
        reasons.append("SOURCE_QUALITY_PARTIAL")
        return klass, False, reasons
    return klass, True, reasons


def _is_reparse_on_path(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    attrs = getattr(st, "st_file_attributes", 0)
    return stat.S_ISLNK(st.st_mode) or bool(attrs & 0x400)


def _has_reparse_chain(path: Path) -> bool:
    """Reject symlink/junction reparse points at the path or any ancestor."""
    cur = Path(os.path.abspath(path))
    while True:
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            pass
        except OSError:
            return True
        else:
            attrs = getattr(st, "st_file_attributes", 0)
            if stat.S_ISLNK(st.st_mode) or bool(attrs & 0x400):
                return True
        if cur.parent == cur:
            return False
        cur = cur.parent


def _safe_raw_file(raw_root: Path | None, rel: str) -> Path | None:
    """Resolve a confined raw ref only when neither root nor ref reparse."""
    if raw_root is None:
        return None
    rel_text = str(rel or "")
    if (not rel_text or rel_text.startswith(("/", "\\"))
            or ":" in rel_text or ".." in Path(rel_text).parts):
        return None
    try:
        root_abs = Path(os.path.abspath(raw_root))
        if _has_reparse_chain(root_abs):
            return None
        root_res = root_abs.resolve(strict=True)
        if not root_res.is_dir():
            return None
        cur = root_res
        for part in Path(rel_text).parts:
            cur = cur / part
            if _is_reparse_on_path(cur):
                return None
        full = cur.resolve(strict=True)
        full.relative_to(root_res)
        if not full.is_file():
            return None
        return full
    except (OSError, ValueError):
        return None


def normalize_source(src: dict, raw_root: Path | None = None) -> tuple[dict, list[str]]:
    if not isinstance(src, dict):
        raise ValueError("source must be object")
    out = dict(src)
    reasons: list[str] = []
    sid = str(out.get("source_id") or out.get("id") or "")
    if not sid:
        reasons.append("SOURCE_ID_MISSING")
    out["source_id"] = sid
    raw_acq = out.get("acquisition_class")
    operator_fed_flag = out.get("operator_fed") is True
    if operator_fed_flag and raw_acq not in (None, "OPERATOR_FED_NOT_DIRECT_FETCH"):
        reasons.append("UNVERIFIED_BAD_ACQUISITION")
        raw_acq = "OPERATOR_FED_NOT_DIRECT_FETCH"
    acq = raw_acq or ("DIRECT_U1_GET" if out.get("direct_transport_receipt")
                      else "LOCAL_SOURCE")
    if acq not in ACQUISITION_CLASSES:
        reasons.append("ACQUISITION_CLASS_INVALID")
        acq = "LOCAL_SOURCE"
    out["acquisition_class"] = acq
    receipt = out.get("direct_transport_receipt")
    if acq == "OPERATOR_FED_NOT_DIRECT_FETCH":
        if out.get("origin_verified") is True:
            reasons.append("UNVERIFIED_BAD_ACQUISITION:ORIGIN_VERIFIED_UPGRADE")
        out.update({
            "transport_state": "NOT_APPLIED_OPERATOR_FED",
            "capture_hash_basis": "PLATFORM_EXTRACTED_TEXT",
            "origin_verified": False,
            "direct_transport_receipt": "ABSENT",
            "counts_as_independent": False,
            "supplementary_only": True,
            "evidence_class": "OPERATOR_FED_UNVERIFIED_SUPPLEMENT",
        })
    elif acq == "DIRECT_U1_GET":
        if not _direct_receipt_valid(receipt, out, raw_root):
            reasons.append("UNVERIFIED_BAD_ACQUISITION:DIRECT_RECEIPT_REQUIRED")
            out["origin_verified"] = False
            out["direct_transport_receipt"] = "INVALID"
            out["evidence_class"] = "DIRECT_UNVERIFIED"
        else:
            out["origin_verified"] = True
            out["transport_state"] = "DIRECT_GET_ONLY"
            out["capture_hash_basis"] = (
                out.get("capture_hash_basis") or "ORIGINAL_HTTP_BODY_SHA256")
            out["evidence_class"] = out.get("evidence_class") or "DIRECT_U1_GET"
        out["counts_as_independent"] = bool(out.get("origin_verified") is True)
        out["supplementary_only"] = False
    else:
        out["origin_verified"] = bool(out.get("origin_verified", False))
        out["transport_state"] = out.get("transport_state") or "LOCAL_SOURCE"
        out["evidence_class"] = out.get("evidence_class") or "LOCAL_SOURCE"
        out["counts_as_independent"] = bool(out.get("origin_verified", True))
        out["supplementary_only"] = False
    qclass, qvalid, qreasons = _quality_of(out)
    # A direct/operator-fed source may also declare quality; undeclared is
    # preserved as null/unverified and fails closed at the material gate.
    out["source_quality_class"] = qclass
    out["source_quality_valid"] = qvalid
    out["source_quality_reasons"] = qreasons
    reasons.extend(qreasons)
    url = out.get("url") or out.get("final_url") or out.get("locator")
    out["canonical_url"] = canonical_url(str(url or ""))
    explicit_org = _lower(out.get("org_domain")
                          or out.get("organization_domain"))
    pub = _lower(out.get("publisher") or out.get("organization"))
    org = explicit_org or pub
    if org and "." in org:
        org = registrable_org(org)
    elif not org:
        org = registrable_org(out["canonical_url"]
                              or str(out.get("locator") or ""))
    out["org_domain"] = org
    return out, sorted(set(reasons))


def build_source_ledger(sources: list[dict], raw_root: Path | None = None) -> dict:
    normalized: list[dict] = []
    reasons: list[str] = []
    for s in sources or []:
        n, r = normalize_source(s, raw_root)
        normalized.append(n)
        reasons.extend(r)
    # A direct receipt and its raw capture are single-use bindings.  Reusing
    # any receipt identity, receipt digest, raw path or raw capture digest for
    # multiple sources never gives two independent upstreams.
    seen_bindings: dict[tuple[str, str], str] = {}
    for src in normalized:
        if (src.get("acquisition_class") != "DIRECT_U1_GET"
                or src.get("origin_verified") is not True):
            continue
        receipt = src.get("direct_transport_receipt")
        if not isinstance(receipt, dict):
            continue
        tokens = {
            "receipt_id": str(receipt.get("receipt_id") or ""),
            "receipt_sha256": str(receipt.get("receipt_sha256") or ""),
            "raw_ref": str(receipt.get("raw_ref") or ""),
            "raw_sha256": str(receipt.get("raw_sha256") or "").lower(),
        }
        reused = False
        duplicate_fields: list[str] = []
        for field, value in tokens.items():
            if not value:
                continue
            key = (field, value)
            if key in seen_bindings:
                reused = True
                duplicate_fields.append(field)
                reasons.append(f"REUSED_DIRECT_RECEIPT_RAW:{field}")
        # A reused binding cannot claim a fresh upstream identity.  The first
        # compliant source keeps its claim; later duplicates are excluded.
        if reused:
            src["reused_binding"] = True
            src["reused_binding_fields"] = sorted(set(duplicate_fields))
            src["origin_verified"] = False
            src["counts_as_independent"] = False
            src["evidence_class"] = "DIRECT_REUSED_BINDING_UNVERIFIED"
        for field, value in tokens.items():
            if value:
                seen_bindings.setdefault((field, value), src["source_id"])
    by_id = {s["source_id"]: s for s in normalized}
    # Resolve mirror/derivative/duplicate chains to one canonical upstream
    # group independent of input array order.  Chains are collapsed to their
    # root's org/url identity; cycles use a canonical member-id key.
    root_memo: dict[str, str] = {}

    def root_key(sid: str) -> str:
        if sid in root_memo:
            return root_memo[sid]
        path: list[str] = []
        positions: dict[str, int] = {}
        cur = sid
        while True:
            if cur in root_memo:
                key = root_memo[cur]
                for node in path:
                    root_memo[node] = key
                return key
            if cur in positions:
                cycle = path[positions[cur]:]
                key = "cycle:" + ",".join(sorted(cycle))
                for node in path:
                    root_memo[node] = key
                return key
            positions[cur] = len(path)
            path.append(cur)
            node_src = by_id[cur]
            base = str(node_src.get("mirror_of")
                       or node_src.get("derived_from")
                       or node_src.get("duplicate_of") or "")
            if base and base in by_id and base != cur:
                cur = base
                continue
            key = (f"org:{node_src['org_domain']}"
                   if node_src["org_domain"]
                   else f"url:{node_src['canonical_url'] or node_src['source_id']}")
            for node in path:
                root_memo[node] = key
            return key

    for src in normalized:
        key = root_key(src["source_id"])
        src["upstream_key"] = key
        src["independence_group"] = key
    # Same normalized URL multiple versions: latest wins, older superseded.
    url_groups: dict[str, list[dict]] = {}
    for src in normalized:
        if src["canonical_url"]:
            url_groups.setdefault(src["canonical_url"], []).append(src)
    for url, items in url_groups.items():
        if len(items) <= 1:
            continue
        def version_key(x):
            return (str(x.get("retrieved_at") or ""),
                    str(x.get("version") or ""), x.get("source_id") or "")
        ordered = sorted(items, key=version_key)
        # Prefer a non-reused binding when deduplicating same-URL versions so
        # a rejected duplicate cannot shadow the legitimate source capture.
        preferred = [x for x in ordered if not x.get("reused_binding")]
        winner = (preferred or ordered)[-1]
        for item in ordered:
            if item is winner:
                item["superseded"] = False
            else:
                item["superseded"] = True
                item["counts_as_independent"] = False
    counts: dict[str, int] = {}
    for src in normalized:
        counts[src["evidence_class"]] = counts.get(src["evidence_class"], 0) + 1
    quality_summary: dict[str, int] = {
        "undeclared_or_invalid": 0, "partial": 0, "suspicious": 0,
    }
    for src in normalized:
        if src["source_quality_class"] is None:
            quality_summary["undeclared_or_invalid"] += 1
        else:
            quality_summary[src["source_quality_class"]] = (
                quality_summary.get(src["source_quality_class"], 0) + 1)
        if not src["source_quality_valid"]:
            quality_summary["partial"] += 1
        if "SOURCE_QUALITY_SUSPICIOUS_EXPOSED_ONLY" in src["source_quality_reasons"]:
            quality_summary["suspicious"] += 1
    return {
        "sources": normalized, "by_id": by_id, "errors": sorted(set(reasons)),
        "evidence_class_counts": counts, "source_quality_summary": quality_summary,
        "unique_upstreams": sorted({s["upstream_key"] for s in normalized}),
    }


def _claim_triggered(claim: dict) -> bool:
    if claim.get("jit_triggered") is True:
        return True
    if claim.get("jit_triggered") is False:
        return False
    return (claim.get("claim_type") in ("numeric", "normative", "high_risk")
            or claim.get("risk_level") in ("L2", "L3")
            or bool(claim.get("gate")))


def _claim_digest(claim: dict) -> str:
    return digest_obj({
        "claim_id": claim.get("claim_id"),
        "text": claim.get("text"),
        "claim_type": claim.get("claim_type"),
    })


_SENTINEL_CHALLENGE_RE = re.compile(
    r"(NO[\s_-]*SUCH|NONEXISTENT|NO[\s_-]*COUNTEREXAMPLE|SENTINEL|"
    r"THIS[\s_-]*DOES[\s_-]*NOT[\s_-]*EXIST|ZZ[\s_-]*NO[\s_-]*MATCH|"
    r"IMPOSSIBLE[\s_-]*QUERY)",
    re.IGNORECASE,
)


def _semantic_axis_r5(claim: dict, eligible: list[dict],
                      raw_root: Path | None = None):
    """Structural quote-bound semantic-alignment gate.

    Never forces ``semantic_pass`` true from structure or a caller flag.  A
    caller-declared ``semantic_pass=true`` is rejected; a real excerpt/sha256
    binding is verified when supplied; otherwise the axis stays at the
    structural ``DECLARED_QUOTE_BOUND`` ceiling with review NOT_PERFORMED.
    """
    supplied = claim.get("semantic_alignment")
    base = {
        "independent_check": False,
        "not_deterministic_entailment": True,
        "basis": None,
        "source_id": None,
        "quote_sha256": None,
        "semantic_pass": False,
        "semantic_truth": False,
        "review_status": "NOT_PERFORMED",
        "verification_scope": (
            "STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH"),
    }
    if not isinstance(supplied, dict):
        return ({
            **base, "status": "NOT_PERFORMED",
            "basis": "NO_SEMANTIC_CHECK_SUPPLIED",
        }, "NOT_PERFORMED", False)
    if claim.get("semantic_pass") is True or supplied.get("semantic_pass") is True:
        excerpt = (supplied.get("excerpt")
                   or supplied.get("evidence_excerpt"))
        if not isinstance(excerpt, str) or not excerpt.strip():
            return ({
                **base, "status": "INSUFFICIENT",
                "basis": "SEMANTIC_PASS_WITHOUT_EXCERPT",
                "review_status": "INSUFFICIENT",
            }, "INSUFFICIENT", False)
        return ({
            **base, "status": "INVALID_OR_UNBOUND",
            "basis": "CALLER_SEMANTIC_PASS_FLAG_FORBIDDEN",
            "review_status": "INSUFFICIENT",
        }, "INVALID", False)
    raw_status = str(supplied.get("status") or "").strip().upper()
    if raw_status in ("", "ABSENT", "NOT_PERFORMED", "NONE", "MISSING"):
        return ({
            **base, "status": "NOT_PERFORMED",
            "basis": "SEMANTIC_ALIGNMENT_ABSENT_OR_NOT_PERFORMED",
        }, "NOT_PERFORMED", False)
    if raw_status in ("INSUFFICIENT", "INCOMPLETE", "PARTIAL", "LIMITED"):
        return ({
            **base, "status": "INSUFFICIENT",
            "basis": (str(supplied.get("basis") or "").strip()
                      or "SEMANTIC_ALIGNMENT_INSUFFICIENT"),
            "review_status": "INSUFFICIENT",
        }, "NOT_PERFORMED", False)
    status_aligned = raw_status in {"PASS", "ALIGNED", "VERIFIED", "OK"}
    if "aligned" in supplied:
        aligned = supplied.get("aligned") is True and status_aligned
    else:
        aligned = status_aligned
    source_id = str(supplied.get("source_id") or "")
    quote_raw = str(supplied.get("quote") or "")
    quote = quote_raw if quote_raw.strip() else ""
    source = next(
        (s for s in eligible if str(s.get("source_id")) == source_id), None)
    quote_sha = sha256_bytes(quote.encode("utf-8")) if quote else None
    base.update({
        "source_id": source_id or None,
        "quote_sha256": quote_sha,
        "declared_status": raw_status,
    })
    if not aligned or source is None or not quote:
        return ({
            **base, "status": "INVALID_OR_UNBOUND",
            "basis": "MISSING_ALIGNED_STATUS_SOURCE_OR_QUOTE",
        }, "INVALID", False)
    declared_quote_sha = (supplied.get("sha256")
                          or supplied.get("quote_sha256"))
    if declared_quote_sha is not None:
        declared_text = str(declared_quote_sha).strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", declared_text) \
                or declared_text != quote_sha:
            return ({
                **base, "status": "INVALID_OR_UNBOUND",
                "basis": "SEMANTIC_ALIGNMENT_QUOTE_DIGEST_MISMATCH",
            }, "INVALID", False)
    excerpt = supplied.get("excerpt") or supplied.get("evidence_excerpt")
    excerpt = excerpt if isinstance(excerpt, str) else ""
    if not excerpt:
        excerpt = str(source.get("excerpt") or source.get("text") or "")
    if excerpt:
        if quote not in excerpt:
            return ({
                **base, "status": "INVALID_OR_UNBOUND",
                "basis": "QUOTE_NOT_FOUND_IN_BOUND_SOURCE_EXCERPT",
            }, "INVALID", False)
        start = supplied.get("start_line")
        end = supplied.get("end_line")
        if start is not None or end is not None:
            try:
                start_i = int(start)
                end_i = int(end)
            except (TypeError, ValueError):
                return ({
                    **base, "status": "INVALID_OR_UNBOUND",
                    "basis": "SEMANTIC_ALIGNMENT_SPAN_RANGE_INVALID",
                }, "INVALID", False)
            lines = excerpt.splitlines()
            if (start_i < 1 or end_i < start_i or end_i > len(lines)
                    or quote not in "\n".join(lines[start_i - 1:end_i])):
                return ({
                    **base, "status": "INVALID_OR_UNBOUND",
                    "basis": "SEMANTIC_ALIGNMENT_SPAN_RANGE_MISMATCH",
                }, "INVALID", False)
        raw_path = (supplied.get("source_path") or supplied.get("raw_path")
                    or supplied.get("path"))
        if isinstance(raw_path, str) and raw_path.strip() and raw_root is not None:
            try:
                root = Path(raw_root).resolve()
                candidate = (root / raw_path).resolve()
                candidate.relative_to(root)
                if not candidate.is_file():
                    raise FileNotFoundError(raw_path)
                raw_text = candidate.read_text(encoding="utf-8")
            except Exception:  # noqa: BLE001
                return ({
                    **base, "status": "INVALID_OR_UNBOUND",
                    "basis": "SEMANTIC_ALIGNMENT_RAW_SOURCE_UNVERIFIED",
                }, "INVALID", False)
            if quote not in raw_text:
                return ({
                    **base, "status": "INVALID_OR_UNBOUND",
                    "basis": "QUOTE_NOT_FOUND_IN_RAW_SOURCE_BYTES",
                }, "INVALID", False)
        return ({
            **base, "status": "DECLARED_QUOTE_BOUND",
            "basis": "CALLER_DECLARED_ALIGNMENT_BOUND_TO_VERBATIM_QUOTE",
            "review_status": "NOT_PERFORMED",
        }, "OK", True)
    return ({
        **base, "status": "DECLARED_QUOTE_BOUND",
        "basis": ("CALLER_DECLARED_ALIGNMENT_BOUND_TO_SOURCE_ID_QUOTE"
                  "_NO_EXCERPT"),
        "review_status": "NOT_PERFORMED",
    }, "OK", True)


def _challenge_axis_r5(claim: dict, ledger: dict,
                       raw_root: Path | None = None,
                       shared_queries: set[str] | None = None):
    """Require an actually-ran, non-vacuous challenge when required."""
    by_id = ledger["by_id"]
    challenge = claim.get("challenge")
    if not isinstance(challenge, dict):
        challenge = {}
    query = str(challenge.get("query") or "").strip()
    trigger_label = str(
        challenge.get("trigger") or claim.get("challenge_trigger")
        or "").upper()
    contrary_ids = list(claim.get("contrary_refs") or [])
    contrary_disp = str(claim.get("contrary_disposition") or "UNRESOLVED")
    contrary_resolved = contrary_disp in (
        "RESOLVED_REFUTED", "RESOLVED_SUPERSEDED")
    contrary_unresolved = (
        any(i in by_id for i in contrary_ids) and not contrary_resolved)
    explicit = any([
        claim.get("challenge_required") is True,
        claim.get("high_risk") is True,
        claim.get("decision_flipping") is True,
        challenge.get("required") is True,
        challenge.get("triggered") is True,
        trigger_label in {"REQUIRED", "TRIGGERED", "TRUE", "ON"},
        contrary_unresolved,
    ])
    required = bool(explicit or query)
    axis = {
        "status": "NOT_TRIGGERED",
        "required": required,
        "triggered": required,
        "ran": False,
        "tested_candidates": 0,
        "vacuous": False,
        "vacuous_reason": None,
        "outcome": None,
        "execution_basis": "NOT_REQUIRED",
    }
    if not required:
        return axis, True, None
    if not query:
        axis.update({"status": "NOT_RUN", "outcome": "NOT_RUN",
                     "execution_basis": "CHALLENGE_QUERY_MISSING"})
        return axis, False, "CHALLENGE_NOT_RUN"
    q_norm = " ".join(query.split()).casefold()
    declared_outcome = str(
        challenge.get("outcome") or challenge.get("status") or "").strip().upper()
    vacuous_reason = None
    if _SENTINEL_CHALLENGE_RE.search(query):
        vacuous_reason = "SENTINEL_QUERY"
    elif shared_queries is not None and q_norm in shared_queries:
        vacuous_reason = "SHARED_CHALLENGE_QUERY"
    if challenge.get("vacuous") is True or declared_outcome in {
            "VACUOUS", "VACUOUS_CHALLENGE"}:
        vacuous_reason = vacuous_reason or "DECLARED_VACUOUS"
    if vacuous_reason:
        axis.update({
            "status": "VACUOUS_CHALLENGE", "outcome": "VACUOUS_CHALLENGE",
            "vacuous": True, "vacuous_reason": vacuous_reason,
            "execution_basis": vacuous_reason,
        })
        return axis, False, "VACUOUS_CHALLENGE"
    if declared_outcome in {"FAILED", "FAIL", "ERROR"}:
        axis.update({
            "status": "FAILED", "outcome": "FAILED",
            "execution_basis": "DECLARED_CHALLENGE_FAILED",
        })
        return axis, False, "CHALLENGE_FAILED"

    receipt_ok = False
    receipt_path = (challenge.get("receipt_path")
                    or challenge.get("query_receipt_path"))
    receipt_tested = 0
    if receipt_path is not None:
        if raw_root is None:
            axis.update({
                "status": "FAILED", "outcome": "FAILED",
                "execution_basis": "CHALLENGE_RECEIPT_UNVERIFIED_NO_RAW_ROOT",
            })
            return axis, False, "CHALLENGE_FAILED"
        full = _safe_raw_file(raw_root, str(receipt_path))
        if full is None:
            axis.update({
                "status": "FAILED", "outcome": "FAILED",
                "execution_basis": "CHALLENGE_RECEIPT_UNSAFE",
            })
            return axis, False, "CHALLENGE_FAILED"
        try:
            raw_r = full.read_bytes()
            if (challenge.get("receipt_sha256")
                    and sha256_bytes(raw_r)
                    != str(challenge.get("receipt_sha256")).lower()):
                raise ValueError("receipt_digest_mismatch")
            cr = json.loads(raw_r.decode("utf-8"))
            if (not isinstance(cr, dict)
                    or cr.get("kind") != "ChallengeQueryReceipt"
                    or cr.get("query") != query
                    or cr.get("query_exit") != 0):
                raise ValueError("receipt_identity_mismatch")
            candidate_ids = cr.get("candidate_source_ids")
            if candidate_ids is not None:
                if (not isinstance(candidate_ids, list)
                        or not candidate_ids
                        or any(str(x) not in by_id for x in candidate_ids)):
                    raise ValueError("receipt_candidate_binding_invalid")
                receipt_tested = len(candidate_ids)
            else:
                receipt_tested = len(cr.get("matched_source_ids") or []) or 1
            receipt_ok = True
        except Exception:  # noqa: BLE001
            axis.update({
                "status": "FAILED", "outcome": "FAILED",
                "execution_basis": "CHALLENGE_RECEIPT_INVALID",
            })
            return axis, False, "CHALLENGE_FAILED"

    tested = challenge.get("tested_candidates")
    tested_valid = type(tested) is int and tested >= 1
    candidate_binding = challenge.get("candidate_source_ids")
    candidates_ok = True
    if candidate_binding is not None:
        candidates_ok = (
            isinstance(candidate_binding, list) and bool(candidate_binding)
            and all(str(x) in by_id for x in candidate_binding))
    ran_declared = challenge.get("ran") is True
    ran = bool(ran_declared or receipt_ok)
    tested_count = (receipt_tested if receipt_ok and not tested_valid
                    else tested if tested_valid else receipt_tested)
    outcome_ok = declared_outcome in {
        "RESISTED", "PASSED", "SURVIVED", "OVERTURNED"}
    if (not ran or not tested_valid and not (receipt_ok and receipt_tested > 0)
            or not candidates_ok or not outcome_ok):
        axis.update({
            "status": "NOT_RUN" if not ran else "FAILED",
            "outcome": declared_outcome or "NOT_RUN",
            "ran": ran,
            "tested_candidates": int(tested_count) if isinstance(
                tested_count, int) and not isinstance(tested_count, bool)
            else 0,
            "execution_basis": (
                "CHALLENGE_NOT_RUN" if not ran
                else "INVALID_CHALLENGE_EXECUTION_RECORD"),
        })
        return axis, False, ("CHALLENGE_NOT_RUN" if not ran
                             else "CHALLENGE_INVALID_EXECUTION_RECORD")
    axis.update({
        "status": ("OVERTURNED" if declared_outcome == "OVERTURNED"
                   else "RESISTED"),
        "outcome": declared_outcome,
        "ran": True,
        "tested_candidates": int(tested_count),
        "execution_basis": (
            "RECEIPT_VERIFIED" if receipt_ok
            else "CALLER_DECLARED_EXECUTION_RECORD"),
    })
    if declared_outcome == "OVERTURNED":
        return axis, False, "CHALLENGE_OVERTURNED"
    return axis, True, None


def verify_claim(claim: dict, ledger: dict, policy_version: str,
                 gate: bool = False, raw_root: Path | None = None,
                 shared_challenge_queries: set[str] | None = None
                 ) -> tuple[dict, list[str]]:
    cid = str(claim.get("claim_id") or "UNKNOWN")
    reasons: list[str] = []
    triggered = _claim_triggered(claim)
    material = bool(claim.get("material", True))
    support_ids = list(claim.get("support_refs") or claim.get("evidence_refs") or [])
    contrary_ids = list(claim.get("contrary_refs") or [])
    contrary_disp = str(claim.get("contrary_disposition") or "UNRESOLVED")
    contrary_resolved = contrary_disp in ("RESOLVED_REFUTED", "RESOLVED_SUPERSEDED")
    by_id = ledger["by_id"]
    supports = [by_id[i] for i in support_ids if i in by_id]
    missing_support = [i for i in support_ids if i not in by_id]
    if missing_support:
        reasons.append("SUPPORT_REF_UNKNOWN")
    # Operator-fed and origin-unverified records are never counted.
    eligible = []
    for src in supports:
        if src["acquisition_class"] == "OPERATOR_FED_NOT_DIRECT_FETCH":
            reasons.append("OPERATOR_FED_EXCLUDED_FROM_INDEPENDENT")
            continue
        if not src.get("origin_verified") or src.get("superseded"):
            reasons.append("ORIGIN_UNVERIFIED_EXCLUDED")
            continue
        if not src.get("counts_as_independent", True):
            reasons.append("NON_INDEPENDENT_EXCLUDED")
            continue
        eligible.append(src)
    independent_upstreams: dict[str, dict] = {}
    for src in eligible:
        independent_upstreams.setdefault(src["upstream_key"], src)
    contrary = [by_id[i] for i in contrary_ids if i in by_id]
    if triggered and contrary and not contrary_resolved:
        disposition, reason = "CONFLICTED", "UNRESOLVED_CONTRARY_EVIDENCE"
    elif not triggered:
        disposition, reason = "DEFERRED", "JIT_NOT_TRIGGERED_DEEP_VERIFICATION"
    elif not eligible:
        if any(s["acquisition_class"] == "OPERATOR_FED_NOT_DIRECT_FETCH" for s in supports):
            disposition, reason = "UNVERIFIED", "ONLY_OPERATOR_FED_OR_UNVERIFIED"
        else:
            disposition, reason = "UNVERIFIED", "NO_ELIGIBLE_SUPPORT"
    elif len(independent_upstreams) < 2:
        disposition, reason = "INSUFFICIENT", "LESS_THAN_TWO_INDEPENDENT_UPSTREAMS"
    else:
        # L2 VERIFIED requires two compliant direct receipts from distinct orgs.
        direct_orgs = set()
        for src in independent_upstreams.values():
            if (src["acquisition_class"] == "DIRECT_U1_GET"
                    and src.get("origin_verified") is True):
                direct_orgs.add(src["org_domain"] or src["upstream_key"])
        if material and len(direct_orgs) < 2:
            disposition, reason = "INSUFFICIENT", "L2_DIRECT_INDEPENDENT_ORGS_MISSING"
        else:
            # Source-quality gate: web material needs at least one valid
            # CURRENT_PRIMARY or INDEPENDENT_MEASUREMENT; undeclared/partial
            # declarations fail closed at formal gate.
            has_primary = any(
                s["source_quality_class"] in PRIMARY_OR_INDEPENDENT
                and s["source_quality_valid"] for s in independent_upstreams.values())
            web_like = any(
                s["acquisition_class"] in ("DIRECT_U1_GET", "OPERATOR_FED_NOT_DIRECT_FETCH")
                for s in supports)
            if material and web_like and not has_primary:
                disposition, reason = "INSUFFICIENT", "SOURCE_QUALITY_PRIMARY_REQUIRED"
            elif gate and any(not s["source_quality_valid"] for s in independent_upstreams.values()):
                disposition, reason = "UNVERIFIED", "GATE_SOURCE_QUALITY_INVALID"
            else:
                disposition, reason = "VERIFIED", "TWO_INDEPENDENT_UPSTREAMS_VERIFIED"
    # Cache reuse with composite key. Expired/new counterexample invalidates.
    cache_fields = {
        "claim_digest": _claim_digest(claim),
        "policy_version": policy_version,
        "independence_pair": sorted(independent_upstreams),
        "source_hashes": sorted(
            str(s.get("content_sha256") or s.get("digest") or s.get("capture_hash_basis") or "")
            for s in eligible),
        "locator": sorted(str(s.get("locator") or "") for s in eligible),
    }
    cached = claim.get("cached_verification")
    cache_hit = False
    if isinstance(cached, dict):
        try:
            expired = int(cached.get("age_seconds", 0)) > int(cached.get("ttl_seconds", 0))
        except Exception:  # noqa: BLE001
            expired = True
        key_ok = (
            cached.get("status") == "VERIFIED"
            and all(cached.get(k) == cache_fields[k] for k in cache_fields)
        )
        invalidated = bool(cached.get("invalidated_by_new_counterexample")
                           or claim.get("new_counterexample"))
        if disposition == "VERIFIED" and key_ok and not expired and not invalidated:
            disposition, reason, cache_hit = "VERIFIED", "CACHE_HIT_VALID", True
        elif disposition != "VERIFIED":
            # A cache entry can never overwrite DEFERRED/UNVERIFIED/INSUFFICIENT/
            # CONFLICTED computed from the actual claim and sources.
            reasons.append("CACHE_IGNORED_NON_VERIFIED_PATH")
        elif not key_ok:
            reasons.append("CACHE_KEY_MISMATCH")
        elif expired or invalidated:
            reasons.append("CACHE_EXPIRED_OR_INVALIDATED_RECHECK")
    result = {
        "claim_id": cid,
        "material": material,
        "jit_triggered": triggered,
        "disposition": disposition,
        "reason": reason,
        "reasons": sorted(set(reasons)),
        "independent_support_count": len(independent_upstreams),
        "independent_upstreams": sorted(independent_upstreams),
        "eligible_support_ids": sorted(s["source_id"] for s in eligible),
        "supplementary_unverified_refs": sorted(
            s["source_id"] for s in supports
            if s["acquisition_class"] == "OPERATOR_FED_NOT_DIRECT_FETCH"
            or not s.get("origin_verified")),
        "cache_key_fields": cache_fields,
        "cache_hit": cache_hit,
        "contrary_disposition": contrary_disp if contrary_ids else None,
    }
    if contrary:
        result["contrary_refs"] = [s["source_id"] for s in contrary]
    semantic_axis, semantic_code, semantic_ok = _semantic_axis_r5(
        claim, eligible, raw_root=raw_root)
    challenge_axis, challenge_ok, challenge_failure = _challenge_axis_r5(
        claim, ledger, raw_root=raw_root,
        shared_queries=shared_challenge_queries)
    gate_reasons = list(reasons)
    if disposition == "VERIFIED":
        if material and not semantic_ok:
            disposition = "UNVERIFIED"
            if semantic_code == "NOT_PERFORMED":
                reason = "SEMANTIC_ALIGNMENT_NOT_PERFORMED"
            else:
                reason = "SEMANTIC_ALIGNMENT_INVALID"
            reasons.append(reason)
        elif not challenge_ok:
            disposition = "UNVERIFIED"
            reason = challenge_failure or "CHALLENGE_NOT_RUN"
            reasons.append(reason)
    result.update({
        "disposition": disposition,
        "reason": reason,
        "reasons": sorted(set(reasons)),
        "axes": {
            "provenance": {
                "eligible_support_ids": sorted(
                    s["source_id"] for s in eligible),
                "supplementary_unverified_ids": result[
                    "supplementary_unverified_refs"],
                "basis": "STRUCTURAL_PROVENANCE_ONLY_NOT_SEMANTIC_TRUTH",
            },
            "independence": {
                "status": ("TWO_OR_MORE_INDEPENDENT_ORIGINS"
                           if len(independent_upstreams) >= 2
                           else "LESS_THAN_TWO_INDEPENDENT_ORIGINS"),
                "independent_support_count": len(independent_upstreams),
                "independent_origins": sorted(independent_upstreams),
                "mirror_and_duplicate_collapsed": sorted({
                    s["source_id"] for s in supports
                    if s.get("upstream_key") in independent_upstreams
                    and s["source_id"] not in {
                        x["source_id"] for x in independent_upstreams.values()}
                }),
            },
            "semantic_alignment": semantic_axis,
            "challenge": challenge_axis,
        },
        "verification_scope": (
            "STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH"
            if disposition == "VERIFIED" and material and semantic_ok
            else "NOT_VERIFIED_OR_NONMATERIAL"),
    })
    return result, sorted(set(reasons))


def verify_evidence_case(case: dict, raw_root: Path | None = None) -> dict:
    """Validate one r5 evidence case (sources + claims + coverage + digest)."""
    ledger = build_source_ledger(case.get("sources") or [], raw_root=raw_root)
    policy_version = str(case.get("policy_version") or "r5")
    gate = bool(case.get("gate") or case.get("formal_gate"))
    errors = list(ledger["errors"])
    coverage = case.get("coverage")
    coverage_errors: list[str] = []
    if coverage is not None:
        if not isinstance(coverage, list):
            coverage_errors.append("COVERAGE_NOT_LIST")
        else:
            for item in coverage:
                outcome = str((item or {}).get("outcome") or "")
                if outcome == "DEFERRED" or outcome not in COVERAGE_OUTCOMES:
                    coverage_errors.append(f"COVERAGE_STATUS_INVALID:{outcome}")
    errors.extend(coverage_errors)
    raw_claims = [claim for claim in (case.get("claims") or [])
                  if isinstance(claim, dict)]
    query_counts: dict[str, int] = {}
    for claim in raw_claims:
        ch = claim.get("challenge")
        if isinstance(ch, dict):
            q = " ".join(str(ch.get("query") or "").split()).casefold()
            if q:
                query_counts[q] = query_counts.get(q, 0) + 1
    shared_queries = {q for q, n in query_counts.items() if n > 1}
    claims = []
    for claim in raw_claims:
        c, cr = verify_claim(
            claim, ledger, policy_version, gate=gate, raw_root=raw_root,
            shared_challenge_queries=shared_queries)
        claims.append(c)
        errors.extend(cr)
    # Contradictory/suspicious declarations are only exposed, never reclassified.
    telemetry = case.get("telemetry")
    self_reported = bool(case.get("self_reported"))
    if isinstance(telemetry, dict):
        tel_prov = str(telemetry.get("provenance") or "")
        if telemetry.get("self_reported") is True:
            tel_prov = "SELF_REPORTED"
        tel_metrics = {k: v for k, v in telemetry.items()
                       if k not in ("provenance", "self_reported")}
        if tel_prov in ("OPERATOR_SELF_REPORT", "SELF_REPORTED") or self_reported:
            tel_prov = "SELF_REPORTED"
        elif tel_prov not in TELEMETRY_PROVENANCES:
            tel_prov = "UNKNOWN"
    else:
        tel_prov = "SELF_REPORTED" if self_reported else "ABSENT"
        tel_metrics = {}
    anchor = case.get("ledger_anchor") or {}
    if isinstance(anchor, dict) and anchor.get("external_anchor") is True \
            and str(anchor.get("anchor_proof") or "").strip():
        anchor_state = "ANCHORED"
    else:
        anchor_state = "UNANCHORED"
    if gate:
        if anchor_state != "ANCHORED":
            errors.append("GATE_EXTERNAL_ANCHOR_REQUIRED")
        if tel_prov != "HOST_TELEMETRY":
            errors.append("GATE_HOST_TELEMETRY_REQUIRED")
        if any(c["disposition"] not in ("VERIFIED", "CONFLICTED", "DEFERRED")
               for c in claims if c.get("material")):
            errors.append("GATE_MATERIAL_CLAIM_NOT_SUPPORTED")
    if self_reported and tel_prov != "SELF_REPORTED":
        errors.append("SELF_REPORTED_PROVENANCE_INVALID")
    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": "R5FormalEvidenceDigestPayload",
        "policy_version": policy_version,
        "evidence_class_counts": ledger["evidence_class_counts"],
        "source_quality_summary": ledger["source_quality_summary"],
        "telemetry_provenance": tel_prov,
        "telemetry_metrics": tel_metrics,
        "unknown_fields": sorted(case.get("unknown_fields") or []),
        "ledger_anchor_state": anchor_state,
        "claim_dispositions": {
            c["claim_id"]: {"disposition": c["disposition"], "reason": c["reason"]}
            for c in claims
        },
    }
    formal_digest = digest_obj(payload)
    explicit = case.get("formal_digest")
    digest_matches = None if explicit is None else (str(explicit) == formal_digest)
    if digest_matches is False:
        errors.append("FORMAL_DIGEST_MISMATCH_AFTER_RELABEL")
    reasons = sorted(set(errors))
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "R5EvidenceVerification",
        "policy_version": policy_version,
        "status": "PASS" if not reasons else "HOLD",
        "compliant": not reasons,
        "reasons": reasons,
        "claims": claims,
        "claim_dispositions": payload["claim_dispositions"],
        "evidence_class_counts": ledger["evidence_class_counts"],
        "source_quality_summary": ledger["source_quality_summary"],
        "telemetry_provenance": tel_prov,
        "ledger_anchor_state": anchor_state,
        "formal_digest": formal_digest,
        "formal_digest_payload": payload,
        "digest_matches_declared": digest_matches,
        "sources": ledger["sources"],
        "unique_upstreams": ledger["unique_upstreams"],
    }


def evaluate_budget_track(usage: dict, mode: str = "standard",
                          opt_in: bool = False, policy: dict | None = None,
                          scope_ref: str = "") -> dict:
    """Validate cost track ratios (standard <=1.0x; opt-in high 2/2.5/3x)."""
    policy = policy or {}
    mode = str(mode or "standard")
    if not isinstance(usage, dict):
        usage = {}
    missing = []
    for key in ("mean", "p90", "max"):
        value = _finite_float(usage.get(key))
        if value is None or value < 0:
            missing.append(key)
    if missing:
        return {
            "status": "HOLD", "track": mode,
            "reasons": [f"COST_USAGE_MISSING_OR_NONPOSITIVE:{k}" for k in missing],
            "missing_fields": missing,
        }
    if mode == "standard":
        limit = 1.0
        if opt_in:
            return {"status": "HOLD", "reasons": ["STANDARD_TRACK_OPT_IN_INVALID"],
                    "track": mode, "effective_limit": limit}
        over = [k for k in ("mean", "p90", "max")
                if _finite_float(usage.get(k), 0.0) > 1.0 + 1e-12]
        reasons = ["STANDARD_EXCEEDS_1_0X"] if over else []
        return {
            "status": "PASS" if not reasons else "HOLD",
            "track": mode, "effective_limit": limit, "over_limit": over,
            "soft_limit": 1.0, "target": 1.0, "hard_limit": 1.0,
            "extension_required": False, "reasons": reasons,
        }
    if mode in ("high", "high_allowance"):
        if not opt_in or str(policy.get("budget_mode") or "") != "high":
            return {"status": "HOLD", "track": mode,
                    "reasons": ["HIGH_ALLOWANCE_REQUIRES_PRE_EXEC_OPT_IN"]}
        if policy.get("cross_track_claim") is True or policy.get("claim_standard") is True:
            return {"status": "HOLD", "track": mode,
                    "reasons": ["CROSS_TRACK_CLAIM_FORBIDDEN"]}
        mean = _finite_float(usage.get("mean"), 0.0)
        p90 = _finite_float(usage.get("p90"), 0.0)
        mx = _finite_float(usage.get("max"), 0.0)
        reasons: list[str] = []
        if min(mean, p90, mx) <= 0:
            reasons.append("COST_USAGE_MISSING_OR_NONPOSITIVE")
        extension = policy.get("extension_authorization")
        ext_ok = _valid_extension_auth(extension, str(scope_ref or "").strip())
        if any(v > 2.0 + 1e-12 for v in (mean, p90, mx)) and not ext_ok:
            reasons.append("EXTENSION_AUTHORIZATION_REQUIRED_OVER_2_0X")
        if any(v > 3.0 + 1e-12 for v in (mean, p90, mx)):
            reasons.append("HARD_LIMIT_3_0X_EXCEEDED")
        if policy.get("waive") is True and any(v > 3.0 for v in (mean, p90, mx)):
            reasons.append("WAIVE_CANNOT_BYPASS_HARD_LIMIT")
        return {
            "status": "PASS" if not reasons else "HOLD",
            "track": "high_allowance", "soft_limit": 2.0, "target": 2.5,
            "hard_limit": 3.0, "extension_required": any(v > 2.0 for v in (mean, p90, mx)),
            "extension_authorization_valid": ext_ok, "reasons": sorted(set(reasons)),
            "note": "target 2.5x is planning target, not an extra gate",
        }
    return {"status": "HOLD", "track": mode, "reasons": ["TRACK_UNKNOWN"]}


def _check_raw_refs(refs, raw_root: Path | None) -> list[str]:
    errors: list[str] = []
    if not isinstance(refs, list) or not refs:
        return ["RAW_REFS_MISSING"]
    for ref in refs:
        if not isinstance(ref, dict):
            errors.append("RAW_REF_INVALID")
            continue
        rel = str(ref.get("path") or ref.get("relpath") or "")
        digest = str(ref.get("sha256") or "")
        if (not rel or rel.startswith(("/", "\\")) or ":" in rel
                or ".." in Path(rel).parts or not re.fullmatch(r"[0-9a-f]{64}", digest)):
            errors.append(f"RAW_REF_PATH_OR_SHA_INVALID:{rel}")
            continue
        if raw_root is not None:
            full = _safe_raw_file(raw_root, rel)
            if full is None:
                errors.append(f"RAW_REF_ESCAPE:{rel}")
                continue
            try:
                actual = sha256_bytes(full.read_bytes())
            except OSError:
                errors.append(f"RAW_REF_DIGEST_MISMATCH:{rel}")
                continue
            if actual != digest:
                errors.append(f"RAW_REF_DIGEST_MISMATCH:{rel}")
    return errors


def validate_research_evaluation(case: dict, raw_root: Path | None = None) -> dict:
    """Validate the r5 fresh baseline -> target -> three-arm matrix contract."""
    if not isinstance(case, dict):
        return {"kind": "R5ResearchEvaluation", "status": "HOLD_INCOMPLETE",
                "reasons": ["CASE_NOT_OBJECT"]}
    reasons: list[str] = []
    raw_sections = {
        "baseline": case.get("baseline"),
        "target": case.get("target"),
        "protocol": case.get("protocol"),
        "observations": case.get("observations"),
    }
    sections: dict[str, dict] = {}
    for name, raw in raw_sections.items():
        if isinstance(raw, dict):
            sections[name] = raw
        else:
            sections[name] = {}
            if raw is not None:
                reasons.append(f"SCHEMA_OBJECT_INVALID:{name}")
    baseline = sections["baseline"]
    target = sections["target"]
    protocol = sections["protocol"]
    observations = sections["observations"]
    # 1) Baseline before upgrade target with frozen digests.
    if not isinstance(baseline, dict) or not baseline.get("frozen") is True:
        reasons.append("BASELINE_NOT_FROZEN")
    baseline_digest = digest_obj({
        k: baseline.get(k) for k in ("metrics", "tasks", "version", "frozen")
    })
    if target.get("baseline_digest") != baseline_digest:
        reasons.append("BASELINE_DIGEST_MISMATCH")
    if target.get("baseline_before_target") is not True:
        reasons.append("UPGRADE_TARGET_NOT_AFTER_BASELINE")
    target_core = {
        "baseline_digest": target.get("baseline_digest"),
        "deficits": target.get("deficits"),
        "required_improvements": target.get("required_improvements"),
        "track_policy": target.get("track_policy"),
        "criteria": target.get("criteria"),
    }
    target_integrity = digest_obj(target_core)
    if not isinstance(target.get("target_digest"), str) \
            or not re.fullmatch(r"[0-9a-f]{64}", str(target.get("target_digest"))) \
            or target.get("target_digest") != target_integrity:
        reasons.append("TARGET_DIGEST_MISMATCH")
    raw_metrics = case.get("evaluator_metrics")
    if raw_metrics is not None and not isinstance(raw_metrics, list):
        reasons.append("EVALUATOR_METRICS_INVALID")
    metrics = raw_metrics if isinstance(raw_metrics, list) else []
    metric_names = {str(m) for m in metrics}
    reqs = target.get("required_improvements") or []
    if not isinstance(reqs, list) or not reqs:
        reasons.append("REQUIRED_IMPROVEMENTS_MISSING")
    else:
        for item in reqs:
            if not isinstance(item, dict):
                reasons.append("REQUIRED_IMPROVEMENT_INVALID")
                continue
            metric = str(item.get("metric") or "")
            if metric not in metric_names:
                reasons.append(f"REQUIRED_IMPROVEMENT_NOT_MEASURABLE:{metric}")
            if item.get("min_gain") is None or isinstance(item.get("min_gain"), bool):
                reasons.append(f"REQUIRED_IMPROVEMENT_MIN_GAIN_MISSING:{metric}")
            elif _finite_float(item.get("min_gain")) is None:
                reasons.append(f"REQUIRED_IMPROVEMENT_MIN_GAIN_INVALID:{metric}")
    # 2) Matrix formal dimensions.
    arms = protocol.get("arms") if isinstance(protocol.get("arms"), list) else []
    arm_set = {a for a in arms if isinstance(a, str)}
    if arm_set != {"native", "current", "upgrade"}:
        reasons.append("THREE_ARMS_REQUIRED")
    if protocol.get("same_task_set") is not True:
        reasons.append("ARMS_NOT_SAME_TASK_SET")
    if protocol.get("upgrade_copied_current") is True \
            or protocol.get("upgrade_alias_of_current") is True:
        reasons.append("UPGRADE_ARM_NOT_INDEPENDENT")
    upgrade_version = str(protocol.get("upgrade_version") or "").strip()
    current_version = str(protocol.get("current_version") or "").strip()
    if not upgrade_version or not current_version:
        reasons.append("VERSION_BINDING_MISSING")
    elif upgrade_version == current_version:
        reasons.append("UPGRADE_VERSION_NOT_DISTINCT")
    tasks = _int_or_zero(protocol.get("tasks"))
    if (protocol.get("tasks") is not None
            and (isinstance(protocol.get("tasks"), bool)
                 or not isinstance(protocol.get("tasks"), (int, float)))):
        reasons.append("PROTOCOL_FIELD_INVALID:tasks")
    raw_strata = protocol.get("strata")
    if (raw_strata is not None and not isinstance(raw_strata, list)):
        reasons.append("PROTOCOL_FIELD_INVALID:strata")
    strata = ({s for s in raw_strata if isinstance(s, str)}
              if isinstance(raw_strata, list) else set())
    repeats = _int_or_zero(protocol.get("repeats"))
    if (protocol.get("repeats") is not None
            and (isinstance(protocol.get("repeats"), bool)
                 or not isinstance(protocol.get("repeats"), (int, float)))):
        reasons.append("PROTOCOL_FIELD_INVALID:repeats")
    if (observations.get("matrix") is not None
            and not isinstance(observations.get("matrix"), dict)):
        reasons.append("MATRIX_INVALID")
    matrix = (observations.get("matrix")
              if isinstance(observations.get("matrix"), dict) else {})
    cells_expected = _int_or_zero(matrix.get("cells_expected"))
    cells_executed = _int_or_zero(matrix.get("cells_executed"))
    formal = (tasks >= 48 and strata == {"S1", "S2", "S3", "S4"}
              and repeats >= 2
              and matrix.get("cells_complete") is True
              and cells_expected == tasks * 3 * repeats
              and cells_executed == cells_expected)
    fixture_or_limited = bool(case.get("fixture") or case.get("test_env_only")
                              or protocol.get("fixture")
                              or tasks < 48 or repeats < 2
                              or strata != {"S1", "S2", "S3", "S4"}
                              or matrix.get("cells_complete") is not True)
    if not formal:
        reasons.append("FORMAL_MATRIX_INCOMPLETE")
    # 3) Raw provenance, telemetry, cost no-zero-fill.
    raw_errors = _check_raw_refs(observations.get("raw_refs"), raw_root)
    reasons.extend(raw_errors)
    telemetry = (observations.get("telemetry")
                 if isinstance(observations.get("telemetry"), dict) else {})
    if telemetry.get("provenance") != "HOST_TELEMETRY" \
            or telemetry.get("self_reported") is True:
        reasons.append("HOST_TELEMETRY_REQUIRED_OR_SELF_REPORTED")
    cost = observations.get("cost") or {}
    if not isinstance(cost, dict):
        cost = {}
        reasons.append("COST_FIELD_MISSING_OR_NONPOSITIVE:cost_bundle")
    for k in ("native_mean_cost", "current_mean_cost", "upgrade_mean_cost"):
        v = _finite_float(cost.get(k))
        if v is None or v <= 0:
            reasons.append(f"COST_FIELD_MISSING_OR_NONPOSITIVE:{k}")
    for k in ("wall_seconds", "tokens", "usd", "searches", "opens"):
        v = _finite_float(cost.get(k))
        if v is None:
            reasons.append(f"COST_FIELD_MISSING_OR_NONPOSITIVE:{k}")
        elif k in ("wall_seconds", "tokens", "usd") and v <= 0:
            reasons.append(f"COST_FIELD_MISSING_OR_NONPOSITIVE:{k}")
        elif v < 0:
            reasons.append(f"COST_FIELD_MISSING_OR_NONPOSITIVE:{k}")
    usage = observations.get("usage_ratios") or {}
    if not isinstance(usage, dict):
        usage = {}
    for k in ("mean", "p90", "max"):
        v = _finite_float(usage.get(k))
        if v is None:
            reasons.append(f"COST_RATIO_FIELD_MISSING_OR_INVALID:{k}")
        elif v <= 0:
            reasons.append(f"COST_RATIO_FIELD_NONPOSITIVE:{k}")
    # Material snapshots must bind a verified raw_ref (and its SHA-256).
    if not fixture_or_limited:
        verified_refs: dict[str, str] = {}
        raw_refs_list = observations.get("raw_refs")
        for ref in raw_refs_list if isinstance(raw_refs_list, list) else []:
            if not isinstance(ref, dict):
                continue
            rel = str(ref.get("path") or ref.get("relpath") or "")
            dg = str(ref.get("sha256") or "")
            if raw_root is not None:
                full = _safe_raw_file(raw_root, rel)
                if full is None:
                    continue
                try:
                    if sha256_bytes(full.read_bytes()) == dg:
                        verified_refs[rel] = dg
                except OSError:
                    continue
        snaps = observations.get("material_snapshots")
        if not isinstance(snaps, list) or not snaps:
            reasons.append("MATERIAL_SNAPSHOT_MISSING")
        else:
            for snap in snaps:
                if not isinstance(snap, dict):
                    reasons.append("MATERIAL_SNAPSHOT_INVALID")
                    continue
                ref = str(snap.get("raw_ref") or snap.get("path") or "")
                if ref not in verified_refs:
                    reasons.append("MATERIAL_SNAPSHOT_NOT_BOUND_TO_VERIFIED_RAW_REF")
                elif snap.get("sha256") not in (None, verified_refs[ref]):
                    reasons.append("MATERIAL_SNAPSHOT_HASH_MISMATCH")
    # 4) Quality and track selection: track_policy precedence over legacy.
    track_policy = target.get("track_policy") or "standard"
    if not isinstance(track_policy, str) or track_policy not in TRACK_POLICY_KEYS:
        reasons.append("TRACK_POLICY_INVALID")
        selected_track = None
    else:
        selected_track = track_policy
    criteria = target.get("criteria")
    if criteria is None:
        criteria = {}
    elif not isinstance(criteria, dict):
        reasons.append("TARGET_CRITERIA_INVALID")
        criteria = {}
    legacy_ratio = criteria.get("max_cost_ratio")
    legacy_ratio_value = (_finite_float(legacy_ratio)
                          if legacy_ratio is not None else None)
    if legacy_ratio is not None and legacy_ratio_value is None:
        reasons.append("TARGET_CRITERIA_MAX_COST_RATIO_INVALID")
        legacy_ratio = None
    budget_policy = case.get("budget_policy")
    if not isinstance(budget_policy, dict):
        budget_policy = {}
    track_result = (
        evaluate_budget_track(
            {k: (usage.get(k) if isinstance(usage.get(k), (int, float))
                 and not isinstance(usage.get(k), bool) else None)
             for k in ("mean", "p90", "max")},
            mode=selected_track,
            opt_in=bool(case.get("high_allowance_opt_in")),
            policy=budget_policy,
            scope_ref=str(case.get("scope_ref")
                          or budget_policy.get("scope_ref") or "").strip())
        if selected_track is not None else
        {"status": "HOLD", "reasons": ["TRACK_POLICY_INVALID"]})
    if track_result.get("status") != "PASS":
        if (selected_track == "standard" and legacy_ratio is not None
                and float(legacy_ratio) > 1.0):
            reasons.append("LEGACY_MAX_COST_RATIO_MAY_NOT_OVERRIDE_TRACK_POLICY")
        reasons.extend(track_result.get("reasons") or [])
    # 5) Quality/success conditions and blind judging.
    quality = (observations.get("quality")
               if isinstance(observations.get("quality"), dict) else {})
    if quality.get("quality_not_degraded") is not True:
        reasons.append("QUALITY_DEGRADED_OR_UNKNOWN")
    if quality.get("correctness_non_inferior") is not True:
        reasons.append("CORRECTNESS_INFERIOR")
    raw_critical = quality.get("critical_errors", 0)
    critical_value = _finite_float(raw_critical)
    if critical_value is None or critical_value < 0:
        reasons.append("CRITICAL_ERRORS_INVALID")
    elif critical_value != 0:
        reasons.append("CRITICAL_ERRORS_NONZERO")
    if quality.get("traceability_ok") is not True:
        reasons.append("TRACEABILITY_GATE_FAILED")
    req_results = (observations.get("required_improvement_results")
                   if isinstance(observations.get("required_improvement_results"), dict)
                   else {})
    for item in reqs if isinstance(reqs, list) else []:
        if not isinstance(item, dict):
            continue
        if req_results.get(item.get("metric")) is not True:
            reasons.append(f"REQUIRED_IMPROVEMENT_NOT_MET:{item.get('metric')}")
    judges = observations.get("judges")
    if isinstance(judges, list) and judges:
        if observations.get("averaged_disagreement") is True:
            reasons.append("BLIND_JUDGE_DISAGREEMENT_AVERAGED_AWAY")
        if any(not isinstance(j, dict) or "raw_decision" not in j for j in judges):
            reasons.append("BLIND_JUDGE_RAW_DECISION_MISSING")
    elif not fixture_or_limited:
        reasons.append("BLIND_JUDGE_MISSING")
    if observations.get("quote_in_range_as_entailment") is True:
        reasons.append("QUOTE_IN_RANGE_IS_NOT_ENTAILMENT")
    reasons = sorted(set(reasons))
    schema_invalid = any(
        r == "SCHEMA_OBJECT_INVALID:baseline"
        or r == "SCHEMA_OBJECT_INVALID:target"
        or r == "SCHEMA_OBJECT_INVALID:protocol"
        or r == "SCHEMA_OBJECT_INVALID:observations"
        or r.startswith(("EVALUATOR_METRICS_INVALID", "PROTOCOL_FIELD_INVALID",
                         "MATRIX_INVALID", "TARGET_CRITERIA",
                         "CRITICAL_ERRORS_INVALID"))
        for r in reasons)
    if schema_invalid and not any(
            r in reasons for r in ("BASELINE_DIGEST_MISMATCH",
                                   "TARGET_DIGEST_MISMATCH")):
        status = "HOLD_INCOMPLETE"
    elif fixture_or_limited or case.get("test_env_only"):
        tampered = any(
            r in reasons for r in ("BASELINE_DIGEST_MISMATCH", "TARGET_DIGEST_MISMATCH",
                                   "UPGRADE_ARM_NOT_INDEPENDENT", "ARMS_NOT_SAME_TASK_SET"))
        status = ("HOLD_TAMPERED" if tampered
                  else "ITERATION_TARGET_LIMITED_BASELINE")
        if fixture_or_limited:
            reasons.append("NOT_FORMAL_48_TASK_MATRIX")
    elif any(r.startswith(("BASELINE_", "TARGET_", "RAW_REF", "HOST_TELEMETRY",
                           "COST_FIELD", "COST_RATIO", "LEGACY_", "BLIND_",
                           "QUOTE_")) for r in reasons):
        status = "HOLD_TAMPERED"
    elif reasons:
        status = "HOLD_INCOMPLETE"
    else:
        status = "UPGRADE_EFFECTIVE"
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "R5ResearchEvaluation",
        "status": status,
        "compliant": not reasons,
        "reasons": reasons,
        "baseline_digest": baseline_digest,
        "target_digest": target_integrity,
        "track_policy": selected_track,
        "track_result": track_result,
        "formal_matrix": formal,
        "fixture_or_limited": fixture_or_limited,
        "note": "TEST_ENV_ONLY local contract validation; never a formal qualification/UPGRADE_EFFECTIVE claim for limited samples.",
    }


def operator_intake_record(record: dict) -> dict:
    """Normalize platform/operator-fed public text without upgrading class."""
    item = dict(record or {})
    required_errors: list[str] = []
    for field in ("source_tool", "declared_url", "retrieved_at",
                  "operator_statement", "text_sha256"):
        if not str(item.get(field) or "").strip():
            required_errors.append(f"OPERATOR_FED_FIELD_MISSING:{field}")
    text_sha = str(item.get("text_sha256") or "").strip().lower()
    if text_sha and not re.fullmatch(r"[0-9a-f]{64}", text_sha):
        required_errors.append("OPERATOR_FED_TEXT_SHA256_INVALID")
    if item.get("text") is not None and text_sha:
        if sha256_bytes(str(item.get("text")).encode("utf-8")) != text_sha:
            required_errors.append("OPERATOR_FED_TEXT_SHA256_MISMATCH")
    item["acquisition_class"] = "OPERATOR_FED_NOT_DIRECT_FETCH"
    item["transport_state"] = "NOT_APPLIED_OPERATOR_FED"
    item["capture_hash_basis"] = "PLATFORM_EXTRACTED_TEXT"
    item["origin_verified"] = False
    item["direct_transport_receipt"] = "ABSENT"
    item["supplementary_only"] = True
    item["counts_as_independent"] = False
    item["evidence_class"] = "OPERATOR_FED_UNVERIFIED_SUPPLEMENT"
    item["unverified_source_quality"] = True
    normalized, reasons = normalize_source(item)
    errors = sorted(set(required_errors + reasons))
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "OperatorFedIntakeRecord",
        "record": normalized,
        "errors": errors,
        "status": "PASS" if not required_errors and not any(
            r.startswith("UNVERIFIED_BAD_ACQUISITION") for r in reasons) else "HOLD",
        "note": "Never upgradeable to DIRECT_U1_GET or counted as independent/VERIFIED support.",
    }
