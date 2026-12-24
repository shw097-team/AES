"""CKRS canonical knowledge/research single-source layer (AES v1 REQ-AES-110/128 consumer contract).

This module is pure Python standard library.  It provides a local, deterministic
RAW -> STRUCTURE -> SEMANTICS -> JIT single-source store with:

* immutable raw-source records carrying locator, sha256, version, ACL, consumer
  and retrieval route;
* derived structural evidence spans and derived semantic views that never
  replace raw content;
* ACL prefiltering before retrieval scoring;
* deterministic in-process lexical retrieval with an explicit offline fallback;
* incremental invalidation of derived records when a raw source digest changes;
* RRR boundary validation and artifact validators for the 242-source semantic
  ledger and the AIKD obligation index.

Every operation returns a receipt carrying a claim ceiling and
``semantic_pass=False``.  Mechanical indexing / lexical retrieval can never
produce a semantic PASS claim.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Callable, Iterable, Mapping, Sequence


SCHEMA = "aes.knowledge.v1"
RECEIPT_SCHEMA = "aes.knowledge.receipt.v1"
STORE_LAYERS = ("RAW", "STRUCTURE", "SEMANTICS", "JIT")
ALLOWED_DISPOSITIONS = (
    "ADOPT_CANDIDATE",
    "SUPPORT_ONLY",
    "REJECTED",
    "DEFER",
    "NOT_APPLICABLE",
)
LEDGER_REQUIRED_FIELDS = (
    "src_id",
    "volume",
    "locator",
    "quote",
    "sha256",
    "family",
    "disposition",
    "applicability_reason",
    "negative_applicability",
    "consumer",
    "claim_ceiling",
)

CLAIM_CEILING_INDEX = (
    "MECHANICAL_INDEX_AND_STRUCTURE_ONLY_NOT_SEMANTICALLY_ADJUDICATED"
)
CLAIM_CEILING_RETRIEVAL = (
    "DETERMINISTIC_LOCAL_SPAN_RETRIEVAL_ONLY_NOT_SEMANTICALLY_ADJUDICATED"
)
CLAIM_CEILING_SEMANTIC = (
    "DERIVED_VIEW_UNVERIFIED_SEMANTICS_NOT_SEMANTICALLY_ADJUDICATED"
)
CLAIM_CEILING_RRR = (
    "RRR_STRUCTURAL_BOUNDARY_CHECK_ONLY_NOT_SEMANTIC_APPROVAL"
)
CLAIM_CEILING_VALIDATION = (
    "STRUCTURAL_ARTIFACT_VALIDATION_ONLY_NOT_SEMANTICALLY_ADJUDICATED"
)
ROW_CLAIM_CEILING_RETRIEVED = (
    "RETRIEVED_RAW_SPAN_ONLY_NOT_SEMANTICALLY_ADJUDICATED"
)

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_LOCATOR_RE = re.compile(r"^(vol-\d{2}):(\d+)-(\d+)$")
_SEMANTIC_PASS_RE = re.compile(
    r"(?i)(?:^|[^A-Z0-9_])(?:SEMANTIC[_ -]?PASS|SEMANTIC[_ -]?VERIFIED|"
    r"SEMANTICALLY[_ -]?VERIFIED|FULL[_ -]?SEMANTIC[_ -]?PASS|"
    r"SEMANTIC_QUALIFIED)(?:$|[^A-Z0-9_])"
)
_WORD_RE = re.compile(r"[a-z0-9_]+")
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
_FORBIDDEN_RAW_KINDS = {
    "wiki",
    "aikd",
    "summary",
    "derived",
    "semantic",
    "semantics",
    "structure",
    "nrtv",
}
_KNOWN_FAMILIES = {
    "fde_workflow_delivery",
    "sdd_fde_review_workflow",
    "knowledge_rag_ontology",
    "agent_orchestration_tooling",
}


def sha256_text(text: str) -> str:
    """Return the SHA-256 hex digest of UTF-8 encoded text."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(value: Any) -> str:
    """Deterministic compact JSON used for digesting receipts and rows."""

    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def canonical_sha256(value: Any) -> str:
    return sha256_text(canonical_json(value))


def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and bool(_HEX64_RE.match(value.strip().lower()))


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _norm_acl(acl: Any) -> list[str]:
    if acl is None:
        return []
    if isinstance(acl, str):
        items: Iterable[Any] = [acl]
    elif isinstance(acl, Iterable):
        items = acl
    else:
        return []
    out = []
    for item in items:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
    return sorted(set(out))


def acl_allows(
    acl: Sequence[str] | str | None,
    principal: str | None,
    groups: Iterable[str] | None = None,
) -> bool:
    """Evaluate one record ACL against a principal / group set.

    Entries may be ``*``, a literal principal, ``user:<principal>``,
    ``group:<group>`` or a literal group name.
    """

    if not _nonempty_str(principal):
        return False
    principal = str(principal)
    group_set = {str(g) for g in (groups or []) if isinstance(g, str) and g.strip()}
    for entry in _norm_acl(acl):
        if entry == "*" or entry == principal:
            return True
        if entry.startswith("user:") and entry[5:] == principal:
            return True
        if entry.startswith("group:") and entry[6:] in group_set:
            return True
        if not entry.startswith(("user:", "group:")) and entry in group_set:
            return True
    return False


def make_receipt(operation: str, decision: str, *, claim_ceiling: str, **fields: Any) -> dict:
    """Build a receipt.  ``semantic_pass`` is forced to ``False``."""

    decision = "ALLOW" if str(decision).upper() == "ALLOW" else "DENY"
    payload: dict[str, Any] = {
        "schema": RECEIPT_SCHEMA,
        "operation": operation,
        "decision": decision,
        "claim_ceiling": claim_ceiling,
        "semantic_pass": False,
    }
    payload.update(fields)
    payload["semantic_pass"] = False
    payload.pop("receipt_digest", None)
    payload["receipt_digest"] = canonical_sha256(payload)
    return payload


def receipt_digest_valid(receipt: Any) -> bool:
    if not isinstance(receipt, dict):
        return False
    digest = receipt.get("receipt_digest")
    if not is_hex64(digest):
        return False
    payload = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    return canonical_sha256(payload) == str(digest).lower()


@dataclass(frozen=True)
class EvidenceSpan:
    """Exact excerpt binding a locator / line range to a quote digest."""

    locator: str
    start_line: int
    end_line: int
    quote: str
    sha256: str

    def to_dict(self) -> dict:
        return {
            "locator": self.locator,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "quote": self.quote,
            "sha256": self.sha256,
        }


def make_span(
    quote: str,
    locator: str,
    start_line: int = 0,
    end_line: int = 0,
    *,
    sha256: str | None = None,
) -> EvidenceSpan:
    return EvidenceSpan(
        locator=str(locator),
        start_line=int(start_line or 0),
        end_line=int(end_line or 0),
        quote=str(quote),
        sha256=(sha256 or sha256_text(str(quote))).strip().lower(),
    )


def span_from_lines(
    text: str, start_line: int, end_line: int, *, locator: str | None = None
) -> EvidenceSpan:
    lines = text.splitlines()
    if start_line < 1 or end_line < start_line or end_line > len(lines):
        raise ValueError("invalid line range")
    quote = "\n".join(lines[start_line - 1 : end_line])
    loc = locator or f"lines:{start_line}-{end_line}"
    return make_span(quote, loc, start_line, end_line)


def _coerce_span(span: Any) -> tuple[EvidenceSpan | None, str | None]:
    if isinstance(span, EvidenceSpan):
        data = span.to_dict()
    elif isinstance(span, Mapping):
        data = dict(span)
    else:
        return None, "MISSING_EVIDENCE_SPAN"
    locator = data.get("locator")
    quote = data.get("quote")
    if not _nonempty_str(locator) or not isinstance(quote, str) or not quote:
        return None, "MISSING_EVIDENCE_SPAN"
    try:
        start = int(data.get("start_line") or 0)
        end = int(data.get("end_line") or 0)
    except (TypeError, ValueError):
        return None, "INVALID_SPAN_RANGE"
    if start < 0 or end < 0 or (end and start > end):
        return None, "INVALID_SPAN_RANGE"
    expected = sha256_text(quote)
    declared = str(data.get("sha256") or "").strip().lower()
    if declared and declared != expected:
        return None, "SPAN_DIGEST_MISMATCH"
    return (
        EvidenceSpan(
            locator=str(locator).strip(),
            start_line=start,
            end_line=end,
            quote=quote,
            sha256=expected,
        ),
        None,
    )


def _validate_span_against_raw(
    raw: Mapping[str, Any], span: Any
) -> tuple[EvidenceSpan | None, str | None]:
    if isinstance(span, Mapping) and span.get("source_id") is not None:
        if str(span.get("source_id")) != raw["source_id"]:
            return None, "SPAN_SOURCE_MISMATCH"
    parsed, err = _coerce_span(span)
    if err:
        return None, err
    assert parsed is not None
    if parsed.quote not in raw["content"]:
        return None, "SPAN_NOT_IN_RAW"
    return parsed, None


def tokenize(text: str) -> list[str]:
    """Deterministic lexical tokens: ASCII words + CJK char bigrams."""

    lowered = (text or "").lower()
    tokens = _WORD_RE.findall(lowered)
    for run in _CJK_RE.findall(lowered):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i : i + 2] for i in range(len(run) - 1))
    return tokens


class KnowledgeStore:
    """Single-source RAW->STRUCTURE->SEMANTICS->JIT knowledge store."""

    def __init__(self, store_id: str = "aes-kb-local") -> None:
        self.store_id = store_id
        self._raw: dict[str, dict[str, Any]] = {}
        self._structure: dict[str, dict[str, Any]] = {}
        self._semantics: dict[str, dict[str, Any]] = {}
        self._semantic_seq = 0
        self._generation = 0
        self._cache: dict[tuple, dict[str, Any]] = {}
        self._cache_invalidations = 0
        self._invalidation_log: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ RAW
    def add_raw(
        self,
        source_id: str,
        content: str | bytes,
        *,
        locator: str,
        version: str,
        acl: Sequence[str] | str | None,
        consumer: str,
        retrieval_route: str = "LOCAL_IN_PROCESS_LEXICAL",
        source_kind: str = "raw",
        sha256: str | None = None,
        media_type: str = "text/plain",
    ) -> dict:
        op = "add_raw"
        if not _nonempty_str(source_id):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="INVALID_SOURCE_ID")
        kind = str(source_kind or "").strip().lower()
        if kind in _FORBIDDEN_RAW_KINDS or kind not in ("raw", "source", "source_document"):
            return make_receipt(
                op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                error_code="RAW_REPLACEMENT_FORBIDDEN",
                detail="raw layer accepts original source only; wiki/AIKD/summary/derived content cannot replace raw",
                source_kind=kind,
            )
        if not _nonempty_str(locator):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_LOCATOR")
        if not _nonempty_str(version):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_VERSION")
        if not _nonempty_str(consumer):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_CONSUMER")
        acl_norm = _norm_acl(acl)
        if not acl_norm:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_ACL")
        if not _nonempty_str(retrieval_route):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_RETRIEVAL_ROUTE")
        if isinstance(content, bytes):
            try:
                text = content.decode("utf-8")
            except UnicodeDecodeError:
                return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                    error_code="INVALID_RAW_ENCODING")
        elif isinstance(content, str):
            text = content
        else:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="INVALID_RAW_CONTENT")
        if not text.strip():
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="EMPTY_RAW_CONTENT")
        computed = sha256_text(text)
        if sha256 is not None and str(sha256).strip().lower() != computed:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="RAW_DIGEST_MISMATCH")

        existing = self._raw.get(source_id)
        invalidation: dict[str, Any] | None = None
        if existing is not None and existing["sha256"] == computed:
            return make_receipt(
                op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
                status="UNCHANGED", changed=False, source_id=source_id,
                raw_sha256=computed, version=existing["version"],
                invalidation=None, semantic_pass=False,
            )
        if existing is not None:
            old_sha = existing["sha256"]
            stale_ids = []
            for sid, entry in self._semantics.items():
                if entry["source_id"] == source_id and entry["status"] != "INVALIDATED_STALE":
                    entry["status"] = "INVALIDATED_STALE"
                    entry["stale_reason"] = "SOURCE_DIGEST_CHANGED"
                    stale_ids.append(sid)
            stale_ids.sort()
            had_structure = source_id in self._structure
            self._structure.pop(source_id, None)
            cache_before = len(self._cache)
            self._cache.clear()
            self._cache_invalidations += cache_before
            self._generation += 1
            invalidation = {
                "event": "SOURCE_DIGEST_CHANGED",
                "source_id": source_id,
                "old_sha256": old_sha,
                "new_sha256": computed,
                "structure_invalidated": had_structure,
                "semantics_invalidated": stale_ids,
                "semantics_invalidated_count": len(stale_ids),
                "cache_entries_invalidated": cache_before,
                "generation": self._generation,
            }
            self._invalidation_log.append(dict(invalidation))
        elif self._cache:
            # New source may change any cached query result; drop cache.
            cache_before = len(self._cache)
            self._cache.clear()
            self._cache_invalidations += cache_before

        if existing is None:
            self._generation += 1
        record = {
            "layer": "RAW",
            "source_id": source_id,
            "content": text,
            "sha256": computed,
            "version": str(version).strip(),
            "locator": str(locator).strip(),
            "acl": acl_norm,
            "consumer": str(consumer).strip(),
            "retrieval_route": str(retrieval_route).strip(),
            "source_kind": "raw",
            "media_type": str(media_type),
            "size_bytes": len(text.encode("utf-8")),
            "semantic_pass": False,
            "claim_ceiling": CLAIM_CEILING_INDEX,
        }
        self._raw[source_id] = record
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
            status="SOURCE_DIGEST_CHANGED" if existing is not None else "ADDED",
            changed=True, source_id=source_id, raw_sha256=computed,
            version=record["version"], locator=record["locator"],
            acl=record["acl"], consumer=record["consumer"],
            retrieval_route=record["retrieval_route"],
            invalidation=invalidation, generation=self._generation,
            raw_replaced=False, semantic_pass=False,
        )

    # ------------------------------------------------------------ STRUCTURE
    def add_structure(self, source_id: str, spans: Sequence[Any]) -> dict:
        op = "add_structure"
        raw = self._raw.get(source_id)
        if raw is None:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="RAW_NOT_FOUND", source_id=source_id)
        if not spans:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="MISSING_EVIDENCE_SPAN", source_id=source_id)
        parsed_spans: list[EvidenceSpan] = []
        for span in spans:
            parsed, err = _validate_span_against_raw(raw, span)
            if err:
                return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                    error_code=err, source_id=source_id)
            assert parsed is not None
            parsed_spans.append(parsed)
        entry = {
            "layer": "STRUCTURE",
            "source_id": source_id,
            "source_sha256": raw["sha256"],
            "version": raw["version"],
            "locator": raw["locator"],
            "acl": list(raw["acl"]),
            "consumer": raw["consumer"],
            "retrieval_route": raw["retrieval_route"],
            "spans": [s.to_dict() for s in parsed_spans],
            "span_count": len(parsed_spans),
            "raw_replaced": False,
            "semantic_pass": False,
            "claim_ceiling": CLAIM_CEILING_INDEX,
        }
        self._structure[source_id] = entry
        if self._cache:
            self._cache_invalidations += len(self._cache)
            self._cache.clear()
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
            source_id=source_id, source_sha256=raw["sha256"],
            span_count=len(parsed_spans), spans=[s.to_dict() for s in parsed_spans],
            version=raw["version"], acl=list(raw["acl"]),
            consumer=raw["consumer"], retrieval_route=raw["retrieval_route"],
            semantic_pass=False,
        )

    # ------------------------------------------------------------ SEMANTICS
    def add_semantic(
        self,
        source_id: str,
        *,
        content: str = "",
        evidence_spans: Sequence[Any] | None = None,
        consumer: str | None = None,
        derived_kind: str = "summary",
        acl: Sequence[str] | str | None = None,
        replace_raw: bool = False,
        claim_semantic_pass: bool = False,
    ) -> dict:
        op = "add_semantic"
        if claim_semantic_pass:
            return make_receipt(
                op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                error_code="SEMANTIC_PASS_CLAIM_FORBIDDEN",
                detail="mechanical/derived views cannot claim semantic PASS",
            )
        kind = str(derived_kind or "").strip().lower()
        if replace_raw or kind in ("raw", "source", "source_document"):
            return make_receipt(
                op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                error_code="RAW_REPLACEMENT_FORBIDDEN",
                detail="wiki/AIKD/summary/derived views may not replace raw records",
            )
        raw = self._raw.get(source_id)
        if raw is None:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                error_code="RAW_NOT_FOUND", source_id=source_id)
        if not _nonempty_str(consumer):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                error_code="MISSING_CONSUMER", source_id=source_id)
        if not _nonempty_str(content):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                error_code="EMPTY_DERIVED_CONTENT", source_id=source_id)
        if not evidence_spans:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                error_code="MISSING_EVIDENCE_SPAN", source_id=source_id)
        parsed_spans: list[EvidenceSpan] = []
        for span in evidence_spans:
            parsed, err = _validate_span_against_raw(raw, span)
            if err:
                return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                    error_code=err, source_id=source_id)
            assert parsed is not None
            parsed_spans.append(parsed)

        if acl is None:
            effective_acl = list(raw["acl"])
        else:
            effective_acl = _norm_acl(acl)
            if not effective_acl:
                return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                                    error_code="MISSING_ACL", source_id=source_id)
            if "*" not in raw["acl"]:
                if any(entry not in raw["acl"] for entry in effective_acl):
                    return make_receipt(
                        op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                        error_code="ACL_ESCALATION_FORBIDDEN",
                        detail="derived view ACL cannot be wider than raw source ACL",
                    )

        self._semantic_seq += 1
        derived_id = f"{source_id}#{kind}#{self._semantic_seq:03d}"
        entry = {
            "layer": "SEMANTICS",
            "derived_id": derived_id,
            "source_id": source_id,
            "derived_kind": kind,
            "content": str(content),
            "content_sha256": sha256_text(str(content)),
            "source_sha256": raw["sha256"],
            "derived_from_raw_sha256": raw["sha256"],
            "evidence_spans": [s.to_dict() for s in parsed_spans],
            "version": raw["version"],
            "acl": effective_acl,
            "consumer": str(consumer).strip(),
            "retrieval_route": raw["retrieval_route"],
            "status": "DERIVED_UNVERIFIED",
            "raw_replaced": False,
            "semantic_pass": False,
            "claim_ceiling": CLAIM_CEILING_SEMANTIC,
        }
        self._semantics[derived_id] = entry
        if self._cache:
            self._cache_invalidations += len(self._cache)
            self._cache.clear()
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_SEMANTIC,
            derived_id=derived_id, source_id=source_id,
            source_sha256=raw["sha256"], derived_status="DERIVED_UNVERIFIED",
            evidence_spans=[s.to_dict() for s in parsed_spans],
            consumer=entry["consumer"], acl=effective_acl,
            version=entry["version"], retrieval_route=entry["retrieval_route"],
            raw_unchanged=True, raw_replaced=False,
            semantic_pass=False, derived_claim_ceiling=CLAIM_CEILING_SEMANTIC,
        )

    # --------------------------------------------------------------- INSPECT
    def inspect_record(self, source_id: str) -> dict:
        op = "inspect_record"
        raw = self._raw.get(source_id)
        if raw is None:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                                error_code="RECORD_NOT_FOUND", source_id=source_id)
        structure = self._structure.get(source_id)
        semantics = sorted(
            (e for e in self._semantics.values() if e["source_id"] == source_id),
            key=lambda e: e["derived_id"],
        )
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
            source_id=source_id,
            raw={
                "source_id": source_id,
                "content": raw["content"],
                "sha256": raw["sha256"],
                "version": raw["version"],
                "locator": raw["locator"],
                "acl": list(raw["acl"]),
                "consumer": raw["consumer"],
                "retrieval_route": raw["retrieval_route"],
                "source_kind": raw["source_kind"],
                "size_bytes": raw["size_bytes"],
                "layer": "RAW",
                "claim_ceiling": raw["claim_ceiling"],
                "semantic_pass": False,
            },
            structure=structure,
            semantics=[dict(e) for e in semantics],
            semantic_valid_count=sum(
                1 for e in semantics if e["status"] != "INVALIDATED_STALE"
            ),
            single_source_of_truth_sha256=raw["sha256"],
            raw_replaced=False,
            semantic_pass=False,
        )

    def list_records(self) -> dict:
        op = "list_records"
        records = []
        for source_id in sorted(self._raw):
            raw = self._raw[source_id]
            sem = [e for e in self._semantics.values() if e["source_id"] == source_id]
            structure = self._structure.get(source_id)
            first_span = structure["spans"][0] if structure and structure.get("spans") else None
            records.append({
                "layer": "RAW",
                "source_id": source_id,
                "sha256": raw["sha256"],
                "version": raw["version"],
                "locator": raw["locator"],
                "acl": list(raw["acl"]),
                "consumer": raw["consumer"],
                "retrieval_route": raw["retrieval_route"],
                "evidence_span": first_span,
                "claim_ceiling": raw["claim_ceiling"],
                "semantic_pass": False,
                "structure_present": source_id in self._structure,
                "semantic_total": len(sem),
                "semantic_valid": sum(1 for e in sem if e["status"] != "INVALIDATED_STALE"),
                "semantic_stale": sum(1 for e in sem if e["status"] == "INVALIDATED_STALE"),
            })
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
            store_id=self.store_id, record_count=len(records),
            record_fields=["locator", "sha256", "version", "acl",
                           "evidence_span", "retrieval_route", "consumer"],
            records=records, layers=list(STORE_LAYERS),
            semantic_pass=False,
        )

    # -------------------------------------------------------------- RETRIEVE
    def _select_span(
        self, raw: Mapping[str, Any], query_tokens: Sequence[str]
    ) -> dict[str, Any]:
        structure = self._structure.get(raw["source_id"])
        if structure and structure.get("spans"):
            best = None
            best_score = -1
            for span in structure["spans"]:
                qlower = span["quote"].lower()
                score = sum(1 for t in set(query_tokens) if t in qlower)
                if score > best_score:
                    best = span
                    best_score = score
            if best is not None:
                return {
                    "locator": best["locator"],
                    "start_line": best["start_line"],
                    "end_line": best["end_line"],
                    "quote": best["quote"],
                    "sha256": best["sha256"],
                    "origin": "STRUCTURE_SPAN",
                }
        content = raw["content"]
        lower = content.lower()
        idx = -1
        for token in query_tokens:
            pos = lower.find(token)
            if pos >= 0 and (idx < 0 or pos < idx):
                idx = pos
        start = max(0, idx - 40) if idx >= 0 else 0
        end = min(len(content), (idx + 180) if idx >= 0 else 180)
        quote = content[start:end]
        if start > 0:
            # keep the snippet an exact substring
            quote = quote.lstrip()
        start_line = content.count("\n", 0, start) + 1
        end_line = content.count("\n", 0, min(len(content), end)) + 1
        return {
            "locator": f"{raw['locator']}:{start_line}-{end_line}",
            "start_line": start_line,
            "end_line": end_line,
            "quote": quote,
            "sha256": sha256_text(quote),
            "origin": "RAW_SNIPPET",
        }

    def retrieve(
        self,
        query: str,
        *,
        principal: str | None = None,
        groups: Iterable[str] | None = None,
        top_k: int = 3,
        include_derived: bool = False,
        allow_fallback: bool = True,
        online_retriever: Callable[..., Any] | None = None,
    ) -> dict:
        op = "retrieve"
        if not _nonempty_str(query):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                                error_code="EMPTY_QUERY")
        if not _nonempty_str(principal):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                                error_code="MISSING_PRINCIPAL")
        try:
            top_k_int = max(1, int(top_k))
        except (TypeError, ValueError):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                                error_code="INVALID_TOP_K")
        groups_sorted = sorted(
            {str(g).strip() for g in (groups or []) if isinstance(g, str) and g.strip()}
        )
        query_tokens = tokenize(query)
        if not query_tokens:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                                error_code="EMPTY_QUERY")

        # ACL prefilter happens BEFORE any scoring or candidate selection.
        visible: list[dict[str, Any]] = []
        denied_count = 0
        for sid in sorted(self._raw):
            raw = self._raw[sid]
            if acl_allows(raw["acl"], principal, groups_sorted):
                visible.append(raw)
            else:
                denied_count += 1

        route = "LOCAL_IN_PROCESS_LEXICAL"
        fallback_used = False
        fallback_verified = False
        fallback_reason = None
        if online_retriever is not None:
            try:
                online_result = online_retriever(
                    query, principal=principal, groups=list(groups_sorted)
                )
                online_ok = bool(online_result)
                if not online_ok:
                    raise RuntimeError("online retriever returned no result")
                route = "LOCAL_IN_PROCESS_PRIMARY_VERIFIED"
            except Exception as exc:  # noqa: BLE001 - deterministic fallback boundary
                if not allow_fallback:
                    return make_receipt(
                        op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                        error_code="ONLINE_RETRIEVER_FAILED_NO_FALLBACK",
                        route="ONLINE_RETRIEVER",
                        fallback_used=False,
                        failure=f"{type(exc).__name__}: {str(exc)[:160]}",
                        results=[], semantic_pass=False,
                    )
                route = "LOCAL_IN_PROCESS_FALLBACK"
                fallback_used = True
                fallback_verified = True
                fallback_reason = f"{type(exc).__name__}: {str(exc)[:160]}"

        common = {
            "query": query,
            "principal": str(principal),
            "groups": groups_sorted,
            "route": route,
            "fallback_used": fallback_used,
            "fallback_verified": fallback_verified,
            "fallback_reason": fallback_reason,
            "acl_prefilter": "BEFORE_SCORING",
            "allowed_count": len(visible),
            "denied_count": denied_count,
            "top_k": top_k_int,
            "include_derived": bool(include_derived),
        }
        if not visible:
            return make_receipt(
                op, "DENY", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                status="ACCESS_DENIED", error_code="ACCESS_DENIED",
                results=[], cache_hit=False, cache_eligible=False,
                local_execution_verified=bool(fallback_used), **common,
            )

        cache_key = (
            query,
            str(principal),
            tuple(groups_sorted),
            top_k_int,
            bool(include_derived),
        )
        cache_eligible = online_retriever is None
        if cache_eligible and cache_key in self._cache:
            cached = self._cache[cache_key]
            return make_receipt(
                op, "ALLOW", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
                status=cached["status"], results=json.loads(canonical_json(cached["results"])),
                cache_hit=True, cache_eligible=True,
                local_execution_verified=False, **common,
            )

        query_lower = " ".join(str(query).lower().split())
        scored: list[tuple[int, str, dict[str, Any]]] = []
        for raw in visible:
            content_lower = raw["content"].lower()
            score = 0
            for token in query_tokens:
                count = content_lower.count(token)
                if count:
                    score += min(count, 5)
            if query_lower and query_lower in content_lower:
                score += 10
            if score > 0:
                scored.append((score, raw["source_id"], raw))
        scored.sort(key=lambda item: (-item[0], item[1]))

        results: list[dict[str, Any]] = []
        for score, _sid, raw in scored[:top_k_int]:
            span = self._select_span(raw, query_tokens)
            entry: dict[str, Any] = {
                "source_id": raw["source_id"],
                "raw_sha256": raw["sha256"],
                "version": raw["version"],
                "acl": list(raw["acl"]),
                "consumer": raw["consumer"],
                "retrieval_route": route,
                "span": span,
                "score": score,
                "claim_ceiling": ROW_CLAIM_CEILING_RETRIEVED,
                "semantic_pass": False,
            }
            if include_derived:
                entry["derived_views"] = [
                    {
                        "derived_id": e["derived_id"],
                        "derived_kind": e["derived_kind"],
                        "status": e["status"],
                        "consumer": e["consumer"],
                        "acl": list(e["acl"]),
                        "source_sha256": e["source_sha256"],
                        "semantic_pass": False,
                    }
                    for e in sorted(self._semantics.values(), key=lambda x: x["derived_id"])
                    if e["source_id"] == raw["source_id"]
                    and e["status"] != "INVALIDATED_STALE"
                ]
            results.append(entry)

        status = "MATCH" if results else "NO_MATCH"
        if cache_eligible:
            self._cache[cache_key] = {
                "status": status,
                "results": json.loads(canonical_json(results)),
                "source_ids": sorted(r["source_id"] for r in results),
            }
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_RETRIEVAL,
            status=status, results=results, cache_hit=False,
            cache_eligible=cache_eligible,
            local_execution_verified=bool(fallback_used), **common,
        )

    def verify_fallback_claim(
        self, claim: Any, receipt: Any = None
    ) -> dict:
        """Verify a fallback claim against a genuine local retrieval receipt."""

        op = "verify_fallback_claim"
        if not isinstance(claim, Mapping):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="INVALID_CLAIM")
        if not isinstance(receipt, Mapping):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="missing retrieval receipt")
        if not receipt_digest_valid(dict(receipt)):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="receipt digest invalid or tampered")
        if receipt.get("operation") != "retrieve" or receipt.get("decision") != "ALLOW":
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="receipt is not an allowed retrieval receipt")
        if (
            receipt.get("route") != "LOCAL_IN_PROCESS_FALLBACK"
            or receipt.get("fallback_used") is not True
            or receipt.get("fallback_verified") is not True
            or receipt.get("local_execution_verified") is not True
        ):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="receipt does not prove local in-process fallback execution")
        if claim.get("route") not in (None, receipt.get("route")):
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="claim route does not match receipt")
        if claim.get("fallback_used") is False:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="claim contradicts receipt fallback_used")
        if receipt.get("semantic_pass") is not False:
            return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                error_code="UNVERIFIED_FALLBACK_CLAIM",
                                reason="retrieval receipt may not carry semantic pass")
        if claim.get("results_count") is not None:
            try:
                if int(claim["results_count"]) != len(receipt.get("results") or []):
                    return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                        error_code="UNVERIFIED_FALLBACK_CLAIM",
                                        reason="claim results_count mismatch")
            except (TypeError, ValueError):
                return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
                                    error_code="UNVERIFIED_FALLBACK_CLAIM",
                                    reason="invalid results_count")
        return make_receipt(
            op, "ALLOW", claim_ceiling=CLAIM_CEILING_VALIDATION,
            verified_fallback=True, verified_route=receipt.get("route"),
            receipt_digest=receipt.get("receipt_digest"),
            results_count=len(receipt.get("results") or []),
            semantic_pass=False,
        )


def validate_rrr(
    rrr: Mapping[str, Any] | None,
    *,
    expected_subject_digest: str | None,
    requested_claim: str | None = None,
) -> dict:
    """Fail-closed RRR boundary check; preserves LIMITED / INSUFFICIENT honestly."""

    op = "validate_rrr"
    if requested_claim and _SEMANTIC_PASS_RE.search(str(requested_claim)):
        return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
                            error_code="SEMANTIC_PASS_CLAIM_FORBIDDEN",
                            requested_claim=requested_claim)
    if rrr is None or not isinstance(rrr, Mapping) or not rrr:
        return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
                            error_code="RRR_MISSING",
                            rrr_status="MISSING", ambp_admission="HOLD")
    if not is_hex64(expected_subject_digest):
        return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
                            error_code="RRR_EXPECTED_SUBJECT_DIGEST_REQUIRED",
                            ambp_admission="HOLD")
    rrr_id = rrr.get("rrr_id")
    subject_digest = rrr.get("subject_digest")
    status = str(rrr.get("status") or "").strip().upper()
    limitations = rrr.get("limitations") or []
    if not _nonempty_str(rrr_id) or not is_hex64(subject_digest):
        return make_receipt(op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
                            error_code="RRR_INVALID",
                            ambp_admission="HOLD")
    if str(subject_digest).strip().lower() != str(expected_subject_digest).strip().lower():
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
            error_code="RRR_SUBJECT_DIGEST_MISMATCH",
            rrr_id=str(rrr_id), rrr_subject_digest=str(subject_digest).lower(),
            expected_subject_digest=str(expected_subject_digest).lower(),
            ambp_admission="HOLD",
        )
    if rrr.get("independent") is not True:
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
            error_code="RRR_NOT_INDEPENDENT", rrr_id=str(rrr_id),
            ambp_admission="HOLD",
        )
    reviewer = rrr.get("reviewer_context_id")
    maker = rrr.get("maker_context_id")
    if _nonempty_str(reviewer) and _nonempty_str(maker) and str(reviewer) == str(maker):
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
            error_code="RRR_NOT_INDEPENDENT", rrr_id=str(rrr_id),
            ambp_admission="HOLD",
        )
    if status == "INSUFFICIENT":
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
            error_code="RRR_INSUFFICIENT_HOLD", rrr_id=str(rrr_id),
            rrr_status="INSUFFICIENT", rrr_status_preserved="INSUFFICIENT",
            limitations=list(limitations) if isinstance(limitations, list) else [str(limitations)],
            ambp_admission="HOLD", semantic_pass=False,
        )
    if status not in ("READY", "LIMITED"):
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_RRR,
            error_code="RRR_INVALID_STATUS", rrr_id=str(rrr_id),
            rrr_status=status or "MISSING", ambp_admission="HOLD",
        )
    return make_receipt(
        op, "ALLOW", claim_ceiling=CLAIM_CEILING_RRR,
        rrr_id=str(rrr_id), subject_digest=str(subject_digest).lower(),
        expected_subject_digest=str(expected_subject_digest).lower(),
        rrr_status=status, rrr_status_preserved=status,
        preserved_limited=(status == "LIMITED"),
        limitations=list(limitations) if isinstance(limitations, list) else [str(limitations)],
        ambp_admission="ALLOW_WITH_PRESERVED_LIMITATIONS" if status == "LIMITED" else "ALLOW",
        semantic_pass=False,
    )


def _claims_semantic_pass(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    return bool(_SEMANTIC_PASS_RE.search(value.strip()))


def validate_semantic_ledger(
    ledger: Any,
    *,
    expected_count: int = 242,
    claimed_status: str | None = None,
) -> dict:
    """Structurally validate the 242-row ledger and reject false semantic claims."""

    op = "validate_semantic_ledger"
    errors: list[str] = []
    if isinstance(ledger, Mapping):
        rows = ledger.get("rows")
        top_status = claimed_status
        if top_status is None:
            for key in ("status", "coverage_status", "claim_status", "semantic_status"):
                if key in ledger and ledger.get(key) is not None:
                    top_status = ledger.get(key)
                    break
        if ledger.get("semantic_pass") is True:
            errors.append("MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS")
        if _claims_semantic_pass(top_status):
            errors.append("MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS")
        for key in ("claim_ceiling", "coverage_claim", "semantic_status"):
            if key in ledger and _claims_semantic_pass(ledger.get(key)):
                errors.append("MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS")
        preserved_status = top_status if isinstance(top_status, str) else None
    elif isinstance(ledger, list):
        rows = ledger
        preserved_status = claimed_status
        if claimed_status is not None and _claims_semantic_pass(claimed_status):
            errors.append("MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS")
    else:
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
            error_code="INVALID_LEDGER_SHAPE", errors=["INVALID_LEDGER_SHAPE"],
            semantic_pass=False,
        )
    if not isinstance(rows, list):
        errors.append("INVALID_LEDGER_SHAPE")
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
            error_code="INVALID_LEDGER_SHAPE", errors=sorted(set(errors)),
            semantic_pass=False,
        )
    if len(rows) != expected_count:
        errors.append("LEDGER_ROW_COUNT_MISMATCH")
    src_ids: list[str] = []
    disposition_counts: dict[str, int] = {}
    for idx, row in enumerate(rows):
        if not isinstance(row, Mapping):
            errors.append("INVALID_LEDGER_ROW")
            continue
        for field in LEDGER_REQUIRED_FIELDS:
            value = row.get(field)
            if not _nonempty_str(value):
                errors.append(f"MISSING_LEDGER_FIELD:{field}")
        if row.get("semantic_pass") is True:
            errors.append("ROW_CLAIMS_SEMANTIC_PASS")
        if _claims_semantic_pass(row.get("claim_ceiling")):
            errors.append("ROW_CLAIMS_SEMANTIC_PASS")
        src_id = row.get("src_id")
        if _nonempty_str(src_id):
            src_ids.append(str(src_id))
        volume = row.get("volume")
        locator = row.get("locator")
        if _nonempty_str(locator):
            match = _LOCATOR_RE.match(str(locator))
            if not match:
                errors.append("INVALID_LOCATOR")
            else:
                if _nonempty_str(volume) and match.group(1) != volume:
                    errors.append("LOCATOR_VOLUME_MISMATCH")
                if int(match.group(2)) > int(match.group(3)):
                    errors.append("INVALID_LOCATOR_RANGE")
        else:
            errors.append("INVALID_LOCATOR")
        quote = row.get("quote")
        digest = row.get("sha256")
        if _nonempty_str(quote):
            if not is_hex64(digest):
                errors.append("INVALID_SHA256")
            elif str(digest).strip().lower() != sha256_text(str(quote)):
                errors.append("QUOTE_DIGEST_MISMATCH")
        else:
            errors.append("MISSING_QUOTE")
        disposition = row.get("disposition")
        if _nonempty_str(disposition) and str(disposition) in ALLOWED_DISPOSITIONS:
            disposition_counts[str(disposition)] = disposition_counts.get(str(disposition), 0) + 1
        elif _nonempty_str(disposition):
            errors.append("INVALID_DISPOSITION")
        family = row.get("family")
        if _nonempty_str(family) and str(family) not in _KNOWN_FAMILIES:
            errors.append("INVALID_FAMILY")
        if not _norm_acl(row.get("acl")):
            errors.append("MISSING_ACL")
        if not _nonempty_str(row.get("version")):
            errors.append("MISSING_VERSION")
        if not _nonempty_str(row.get("retrieval_route")):
            errors.append("MISSING_RETRIEVAL_ROUTE")
        evidence_span = row.get("evidence_span")
        if (
            not isinstance(evidence_span, Mapping)
            or not _nonempty_str(evidence_span.get("locator"))
            or not _nonempty_str(evidence_span.get("quote"))
            or not is_hex64(evidence_span.get("sha256"))
            or str(evidence_span.get("sha256")).strip().lower() != sha256_text(str(evidence_span.get("quote")))
        ):
            errors.append("MISSING_EVIDENCE_SPAN")
        elif _nonempty_str(row.get("locator")) and evidence_span.get("locator") != row.get("locator"):
            errors.append("EVIDENCE_SPAN_LOCATOR_MISMATCH")
        elif _nonempty_str(row.get("quote")) and evidence_span.get("quote") != row.get("quote"):
            errors.append("EVIDENCE_SPAN_QUOTE_MISMATCH")
    if len(src_ids) != len(set(src_ids)) or len(set(src_ids)) != expected_count:
        errors.append("DUPLICATE_OR_MISSING_SRC_ID")
    if errors:
        unique_errors = sorted(set(errors))
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
            error_code=unique_errors[0], errors=unique_errors,
            row_count=len(rows), unique_src_ids=len(set(src_ids)),
            preserved_coverage_status=preserved_status,
            mechanical_only=True, semantic_pass=False,
        )
    return make_receipt(
        op, "ALLOW", claim_ceiling=CLAIM_CEILING_VALIDATION,
        row_count=len(rows), unique_src_ids=len(set(src_ids)),
        disposition_counts=dict(sorted(disposition_counts.items())),
        preserved_coverage_status=preserved_status,
        preserved_limited=(preserved_status == "LIMITED"),
        mechanical_only=True, semantic_pass=False,
    )


def validate_aikd_obligations(
    artifact: Any,
    *,
    expected_req: int = 45,
    expected_drifts: int = 32,
    expected_members: int | None = 114,
    claimed_nrtv_status: str | None = None,
) -> dict:
    """Validate AIKD obligation artifact and reject NRTV/external semantic claims."""

    op = "validate_aikd_obligations"
    errors: list[str] = []
    if not isinstance(artifact, Mapping):
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
            error_code="INVALID_AIKD_ARTIFACT", errors=["INVALID_AIKD_ARTIFACT"],
            semantic_pass=False,
        )
    if artifact.get("semantic_pass") is True:
        errors.append("AIKD_SEMANTIC_PASS_CLAIM_FORBIDDEN")
    if artifact.get("external_semantic_qualification") is True:
        errors.append("AIKD_EXTERNAL_SEMANTIC_CLAIM_FORBIDDEN")
    if _claims_semantic_pass(artifact.get("claim_ceiling")):
        errors.append("AIKD_SEMANTIC_PASS_CLAIM_FORBIDDEN")
    if claimed_nrtv_status is not None:
        if _claims_semantic_pass(claimed_nrtv_status) or re.search(
            r"(?i)\bPASS(?:ED)?\b|\bVERIFIED\b", str(claimed_nrtv_status)
        ):
            errors.append("AIKD_NRTV_PASS_CLAIM_FORBIDDEN")
    nrtv = artifact.get("nrtv")
    if isinstance(nrtv, Mapping):
        if nrtv.get("verified") is True or nrtv.get("pass") is True:
            errors.append("AIKD_NRTV_PASS_CLAIM_FORBIDDEN")
        if _claims_semantic_pass(nrtv.get("status")):
            errors.append("AIKD_NRTV_PASS_CLAIM_FORBIDDEN")
        nrtv_status = str(nrtv.get("status") or "").upper()
        if nrtv_status in ("PASS", "VERIFIED", "PASS_VERIFIED"):
            errors.append("AIKD_NRTV_PASS_CLAIM_FORBIDDEN")
    elif nrtv is not None:
        errors.append("INVALID_AIKD_NRTV_BLOCK")
    replacement = str(artifact.get("replacement_status") or "").upper()
    if replacement in ("PASS", "VERIFIED", "REPLACEMENT_ESTABLISHED"):
        errors.append("AIKD_NRTV_PASS_CLAIM_FORBIDDEN")

    archive = artifact.get("raw_archive")
    members: list[Any] = []
    if not isinstance(archive, Mapping):
        errors.append("MISSING_RAW_ARCHIVE")
    else:
        if not is_hex64(archive.get("sha256")):
            errors.append("INVALID_RAW_ARCHIVE_SHA256")
        members = archive.get("members") if isinstance(archive.get("members"), list) else []
        if expected_members is not None and len(members) != expected_members:
            errors.append("AIKD_MEMBER_COUNT_MISMATCH")
        if not members:
            errors.append("EMPTY_AIKD_MEMBER_LIST")

    req_block = artifact.get("requirement_baseline")
    req_rows: list[Any] = []
    if not isinstance(req_block, Mapping):
        errors.append("MISSING_REQUIREMENT_BASELINE")
    else:
        if not is_hex64(req_block.get("sha256")):
            errors.append("INVALID_REQUIREMENT_BASELINE_SHA256")
        req_rows = req_block.get("rows") if isinstance(req_block.get("rows"), list) else []
        if len(req_rows) != expected_req:
            errors.append("AIKD_REQ_COUNT_MISMATCH")
        req_ids = [
            str(r.get("req_id")) for r in req_rows
            if isinstance(r, Mapping) and _nonempty_str(r.get("req_id"))
        ]
        if len(req_ids) != len(set(req_ids)) or len(set(req_ids)) != expected_req:
            errors.append("AIKD_REQ_ID_DUPLICATE_OR_MISSING")
        for row in req_rows:
            if not isinstance(row, Mapping) or not _nonempty_str(row.get("disposition")):
                errors.append("AIKD_REQ_MISSING_DISPOSITION")
            elif row.get("semantic_pass") is True:
                errors.append("AIKD_SEMANTIC_PASS_CLAIM_FORBIDDEN")

    drift_block = artifact.get("drift_review")
    drift_rows: list[Any] = []
    if not isinstance(drift_block, Mapping):
        errors.append("MISSING_DRIFT_REVIEW")
    else:
        if not is_hex64(drift_block.get("sha256")):
            errors.append("INVALID_DRIFT_REVIEW_SHA256")
        drift_rows = drift_block.get("rows") if isinstance(drift_block.get("rows"), list) else []
        if len(drift_rows) != expected_drifts:
            errors.append("AIKD_DRIFT_COUNT_MISMATCH")
        drift_ids = [
            str(r.get("drift_id")) for r in drift_rows
            if isinstance(r, Mapping) and _nonempty_str(r.get("drift_id"))
        ]
        if len(drift_ids) != len(set(drift_ids)) or len(set(drift_ids)) != expected_drifts:
            errors.append("AIKD_DRIFT_ID_DUPLICATE_OR_MISSING")
        for row in drift_rows:
            if not isinstance(row, Mapping) or not _nonempty_str(row.get("disposition")):
                errors.append("AIKD_DRIFT_MISSING_DISPOSITION")
            elif row.get("semantic_pass") is True:
                errors.append("AIKD_SEMANTIC_PASS_CLAIM_FORBIDDEN")

    if errors:
        unique_errors = sorted(set(errors))
        return make_receipt(
            op, "DENY", claim_ceiling=CLAIM_CEILING_VALIDATION,
            error_code=unique_errors[0], errors=unique_errors,
            req_count=len(req_rows), drift_count=len(drift_rows),
            member_count=len(members), nrtv_verified=False,
            external_semantic_qualification=False, semantic_pass=False,
        )
    return make_receipt(
        op, "ALLOW", claim_ceiling=CLAIM_CEILING_VALIDATION,
        req_count=len(req_rows), drift_count=len(drift_rows),
        member_count=len(members), nrtv_verified=False,
        external_semantic_qualification=False,
        replacement_status="NOT_ESTABLISHED", semantic_pass=False,
    )
