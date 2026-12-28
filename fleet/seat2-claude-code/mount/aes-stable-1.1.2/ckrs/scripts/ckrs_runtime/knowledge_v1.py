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
import os
import re
from pathlib import Path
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
        "host_authenticity_verified": False,
        "semantic_pass": False,
    }
    payload.update(fields)
    payload["semantic_pass"] = False
    payload["host_authenticity_verified"] = False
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
    raw_lines = text.splitlines(keepends=True)
    quote = "".join(raw_lines[start_line - 1 : end_line])
    if quote.endswith("\r\n"):
        quote = quote[:-2]
    elif quote.endswith(("\n", "\r")):
        quote = quote[:-1]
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
    raw_content = str(raw["content"])
    if parsed.quote not in raw_content:
        return None, "SPAN_NOT_IN_RAW"
    if parsed.start_line or parsed.end_line:
        if parsed.start_line < 1 or parsed.end_line < parsed.start_line:
            return None, "INVALID_SPAN_RANGE"
        lines = raw_content.splitlines()
        if parsed.end_line > len(lines):
            return None, "SPAN_RANGE_OUT_OF_BOUNDS"
        line_range_text = "\n".join(
            lines[parsed.start_line - 1 : parsed.end_line])
        normalized_quote = (
            parsed.quote.replace("\r\n", "\n").replace("\r", "\n"))
        if (parsed.quote not in line_range_text
                and normalized_quote not in line_range_text):
            return None, "SPAN_QUOTE_RANGE_MISMATCH"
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


class KnowledgeStoreError(ValueError):
    """Fail-closed append-only knowledge store error."""

    def __init__(self, code: str, message: str = ""):
        self.code = code
        self.message = message
        super().__init__(code if not message else f"{code}: {message}")


class KnowledgeStore:
    """Single-source RAW->STRUCTURE->SEMANTICS->JIT knowledge store.

    When ``store_dir`` is supplied the store is backed by an append-only
    journal (``knowledge-journal.jsonl``) with per-event canonical digests.
    Replays are verified on open; same source_id with different bytes or
    conflicting payload metadata is refused instead of overwriting history.
    """

    JOURNAL_NAME = "knowledge-journal.jsonl"
    GENESIS_DIGEST = "0" * 64

    def __init__(self, store_id: str = "aes-kb-local", store_dir: Any = None) -> None:
        self.store_id = str(store_id)
        self._raw: dict[str, dict[str, Any]] = {}
        self._structure: dict[str, dict[str, Any]] = {}
        self._semantics: dict[str, dict[str, Any]] = {}
        self._semantic_seq = 0
        self._generation = 0
        self._cache: dict[tuple, dict[str, Any]] = {}
        self._cache_invalidations = 0
        self._invalidation_log: list[dict[str, Any]] = []
        self.store_dir: Path | None = (
            Path(store_dir).resolve() if store_dir is not None else None)
        self.append_only = self.store_dir is not None
        self._journal_path: Path | None = (
            self.store_dir / self.JOURNAL_NAME if self.store_dir is not None else None)
        self._journal_head = self.GENESIS_DIGEST
        self._journal_events = 0
        if self.store_dir is not None:
            try:
                self.store_dir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise KnowledgeStoreError("STORE_DIR_UNAVAILABLE", str(exc)) from exc
            self._load_journal()

    # ------------------------------------------------------- APPEND-ONLY JOURNAL
    def journal_info(self) -> dict:
        return {
            "kind": "KnowledgeStoreJournalInfo",
            "store_id": self.store_id,
            "append_only": self.append_only,
            "journal_path": (str(self._journal_path)
                             if self._journal_path is not None else None),
            "events": self._journal_events,
            "head_digest": self._journal_head,
            "raw_count": len(self._raw),
            "structure_count": len(self._structure),
            "semantic_count": len(self._semantics),
        }

    def _append_journal(self, event: str, payload: Mapping[str, Any]) -> dict:
        if not self.append_only:
            return {}
        assert self._journal_path is not None
        record = {
            "seq": self._journal_events + 1,
            "event": str(event),
            "store_id": self.store_id,
            "payload": dict(payload),
            "prev_digest": self._journal_head,
        }
        record["event_digest"] = canonical_sha256(record)
        data = (canonical_json(record) + "\n").encode("utf-8")
        try:
            fd = os.open(
                str(self._journal_path),
                os.O_WRONLY | os.O_CREAT | os.O_APPEND,
                0o644,
            )
            try:
                view = memoryview(data)
                while view:
                    written = os.write(fd, view)
                    view = view[written:]
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError as exc:
            raise KnowledgeStoreError("JOURNAL_WRITE_FAILED", str(exc)) from exc
        self._journal_events += 1
        self._journal_head = record["event_digest"]
        return record

    def _load_journal(self) -> None:
        assert self._journal_path is not None
        if not self._journal_path.is_file():
            return
        try:
            text = self._journal_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise KnowledgeStoreError("JOURNAL_READ_FAILED", str(exc)) from exc
        expected_seq = 0
        prev = self.GENESIS_DIGEST
        for lineno, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except Exception as exc:  # noqa: BLE001
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: invalid JSON") from exc
            if not isinstance(record, dict):
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: not an object")
            digest = record.get("event_digest")
            body = {k: v for k, v in record.items() if k != "event_digest"}
            if not is_hex64(digest) or canonical_sha256(body) != str(digest).lower():
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: event digest mismatch")
            if record.get("seq") != expected_seq + 1:
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: sequence mismatch")
            if record.get("prev_digest") != prev:
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: hash-chain mismatch")
            if record.get("store_id") != self.store_id:
                raise KnowledgeStoreError(
                    "JOURNAL_STORE_MISMATCH", f"line {lineno}: store_id mismatch")
            payload = record.get("payload")
            if not isinstance(payload, dict):
                raise KnowledgeStoreError(
                    "JOURNAL_CORRUPT", f"line {lineno}: payload invalid")
            self._replay_event(str(record.get("event") or ""), payload, lineno)
            expected_seq += 1
            prev = str(digest).lower()
        self._journal_events = expected_seq
        self._journal_head = prev

    def _replay_event(self, event: str, payload: Mapping[str, Any],
                      lineno: int) -> None:
        def corrupt(detail: str) -> KnowledgeStoreError:
            return KnowledgeStoreError(
                "JOURNAL_CORRUPT", f"line {lineno}: {detail}")

        if event == "RAW_ADDED":
            source_id = str(payload.get("source_id") or "")
            if not _nonempty_str(source_id) or source_id in self._raw:
                raise corrupt(f"duplicate or invalid raw source_id {source_id!r}")
            content = payload.get("content")
            if not isinstance(content, str) or not content.strip():
                raise corrupt("invalid raw content")
            computed = sha256_text(content)
            if str(payload.get("sha256") or "").lower() != computed:
                raise corrupt("raw sha256 mismatch")
            acl_norm = _norm_acl(payload.get("acl"))
            if not acl_norm:
                raise corrupt("missing raw acl")
            locator = payload.get("locator")
            version = payload.get("version")
            consumer = payload.get("consumer")
            retrieval_route = payload.get("retrieval_route")
            kind = str(payload.get("source_kind") or "raw").strip().lower()
            if (not _nonempty_str(locator) or not _nonempty_str(version)
                    or not _nonempty_str(consumer)
                    or not _nonempty_str(retrieval_route)
                    or kind in _FORBIDDEN_RAW_KINDS):
                raise corrupt("invalid raw metadata")
            record = {
                "layer": "RAW",
                "source_id": source_id,
                "content": content,
                "sha256": computed,
                "version": str(version).strip(),
                "locator": str(locator).strip(),
                "acl": acl_norm,
                "consumer": str(consumer).strip(),
                "retrieval_route": str(retrieval_route).strip(),
                "source_kind": "raw",
                "media_type": str(payload.get("media_type") or "text/plain"),
                "size_bytes": len(content.encode("utf-8")),
                "semantic_pass": False,
                "claim_ceiling": CLAIM_CEILING_INDEX,
            }
            self._raw[source_id] = record
            self._generation += 1
            return
        if event == "STRUCTURE_ADDED":
            source_id = str(payload.get("source_id") or "")
            raw = self._raw.get(source_id)
            if raw is None:
                raise corrupt(f"structure references missing raw {source_id!r}")
            spans_payload = payload.get("spans")
            if not isinstance(spans_payload, list) or not spans_payload:
                raise corrupt("structure without spans")
            parsed_spans: list[EvidenceSpan] = []
            for span in spans_payload:
                parsed, err = _validate_span_against_raw(raw, span)
                if err or parsed is None:
                    raise corrupt(f"structure span invalid: {err}")
                parsed_spans.append(parsed)
            self._structure[source_id] = self._structure_entry(raw, parsed_spans)
            return
        if event == "SEMANTIC_ADDED":
            entry = payload.get("entry")
            if not isinstance(entry, dict):
                raise corrupt("semantic entry not object")
            derived_id = str(entry.get("derived_id") or "")
            if not derived_id or derived_id in self._semantics:
                raise corrupt(f"duplicate or invalid derived_id {derived_id!r}")
            source_id = str(entry.get("source_id") or "")
            raw = self._raw.get(source_id)
            if raw is None or raw["sha256"] != entry.get("source_sha256") \
                    or raw["sha256"] != entry.get("derived_from_raw_sha256"):
                raise corrupt("semantic raw binding mismatch")
            content = entry.get("content")
            if not isinstance(content, str) or not content.strip() \
                    or sha256_text(content) != entry.get("content_sha256"):
                raise corrupt("semantic content digest mismatch")
            spans_payload = entry.get("evidence_spans")
            if not isinstance(spans_payload, list) or not spans_payload:
                raise corrupt("semantic spans missing")
            for span in spans_payload:
                _, err = _validate_span_against_raw(raw, span)
                if err:
                    raise corrupt(f"semantic span invalid: {err}")
            acl_norm = _norm_acl(entry.get("acl"))
            if not acl_norm or not _nonempty_str(entry.get("consumer")):
                raise corrupt("semantic ACL/consumer invalid")
            if entry.get("semantic_pass") is True or entry.get("raw_replaced") is True:
                raise corrupt("forbidden semantic claim")
            self._semantics[derived_id] = dict(entry)
            try:
                seq = int(payload.get("semantic_seq") or 0)
            except (TypeError, ValueError):
                seq = 0
            self._semantic_seq = max(self._semantic_seq, seq)
            return
        raise corrupt(f"unknown event {event!r}")

    @staticmethod
    def _structure_entry(raw: Mapping[str, Any],
                         parsed_spans: Sequence[EvidenceSpan]) -> dict:
        return {
            "layer": "STRUCTURE",
            "source_id": raw["source_id"],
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

        if self.append_only:
            existing = self._raw.get(source_id)
            if existing is not None:
                if existing["sha256"] != computed:
                    return make_receipt(
                        op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                        error_code="APPEND_ONLY_SOURCE_CONFLICT",
                        detail=("同 source_id 不同 bytes 不得覆寫 append-only store；"
                                "舊版本保留"),
                        source_id=source_id, old_sha256=existing["sha256"],
                        new_sha256=computed, append_only=True,
                    )
                new_meta = (
                    str(locator).strip(), str(version).strip(), tuple(acl_norm),
                    str(consumer).strip(), str(retrieval_route).strip(),
                    str(media_type),
                )
                old_meta = (
                    existing["locator"], existing["version"],
                    tuple(existing["acl"]), existing["consumer"],
                    existing["retrieval_route"], existing["media_type"],
                )
                if new_meta != old_meta:
                    return make_receipt(
                        op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                        error_code="APPEND_ONLY_PAYLOAD_CONFLICT",
                        detail=("同 source_id/bytes 重播時 metadata/locator/version/acl "
                                "不一致，不得靜默覆寫"),
                        source_id=source_id, raw_sha256=computed,
                        append_only=True,
                    )
                return make_receipt(
                    op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
                    status="UNCHANGED", changed=False, source_id=source_id,
                    raw_sha256=computed, version=existing["version"],
                    invalidation=None, semantic_pass=False,
                    append_only=True, append_only_replay=True,
                    journal_events=self._journal_events,
                    journal_head_digest=self._journal_head,
                )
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
            try:
                journal = self._append_journal("RAW_ADDED", {
                    "source_id": source_id,
                    "content": text,
                    "sha256": computed,
                    "version": record["version"],
                    "locator": record["locator"],
                    "acl": record["acl"],
                    "consumer": record["consumer"],
                    "retrieval_route": record["retrieval_route"],
                    "source_kind": "raw",
                    "media_type": record["media_type"],
                })
            except KnowledgeStoreError as exc:
                return make_receipt(
                    op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                    error_code=exc.code, detail=exc.message,
                    source_id=source_id, append_only=True)
            self._raw[source_id] = record
            self._generation += 1
            if self._cache:
                cache_before = len(self._cache)
                self._cache.clear()
                self._cache_invalidations += cache_before
            return make_receipt(
                op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
                status="ADDED", changed=True, source_id=source_id,
                raw_sha256=computed, version=record["version"],
                locator=record["locator"], acl=record["acl"],
                consumer=record["consumer"],
                retrieval_route=record["retrieval_route"],
                invalidation=None, generation=self._generation,
                raw_replaced=False, semantic_pass=False,
                append_only=True, append_only_replay=False,
                journal_seq=journal.get("seq"),
                journal_event_digest=journal.get("event_digest"),
                journal_events=self._journal_events,
                journal_head_digest=self._journal_head,
            )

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
        entry = self._structure_entry(raw, parsed_spans)
        journal: dict = {}
        if self.append_only:
            existing_entry = self._structure.get(source_id)
            if existing_entry == entry:
                return make_receipt(
                    op, "ALLOW", claim_ceiling=CLAIM_CEILING_INDEX,
                    status="UNCHANGED", changed=False,
                    source_id=source_id, source_sha256=raw["sha256"],
                    span_count=len(parsed_spans),
                    spans=[s.to_dict() for s in parsed_spans],
                    version=raw["version"], acl=list(raw["acl"]),
                    consumer=raw["consumer"],
                    retrieval_route=raw["retrieval_route"],
                    semantic_pass=False, append_only=True,
                    append_only_replay=True,
                    journal_events=self._journal_events,
                    journal_head_digest=self._journal_head,
                )
            try:
                journal = self._append_journal("STRUCTURE_ADDED", {
                    "source_id": source_id,
                    "spans": [s.to_dict() for s in parsed_spans],
                })
            except KnowledgeStoreError as exc:
                return make_receipt(
                    op, "DENY", claim_ceiling=CLAIM_CEILING_INDEX,
                    error_code=exc.code, detail=exc.message,
                    source_id=source_id, append_only=True)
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
            semantic_pass=False, append_only=self.append_only,
            journal_seq=journal.get("seq"),
            journal_events=self._journal_events,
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

        next_seq = self._semantic_seq + 1
        derived_id = f"{source_id}#{kind}#{next_seq:03d}"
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
        journal: dict = {}
        if self.append_only:
            try:
                journal = self._append_journal("SEMANTIC_ADDED", {
                    "semantic_seq": next_seq,
                    "entry": entry,
                })
            except KnowledgeStoreError as exc:
                return make_receipt(
                    op, "DENY", claim_ceiling=CLAIM_CEILING_SEMANTIC,
                    error_code=exc.code, detail=exc.message,
                    source_id=source_id, append_only=True)
        self._semantic_seq = next_seq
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
            append_only=self.append_only,
            journal_seq=journal.get("seq"),
            journal_events=self._journal_events,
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


# ======================================================================
# PA intent-ledger evidence contract (T230 / REQ-AES-152)
# ======================================================================

INTENT_CLAIM_CEILING = "STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH"
INTENT_CONTRACT_FAMILY = "ckrs-intent-evidence-v1"

_SEMANTIC_REVIEW_OK = {"OK", "PASS", "PASSED", "VERIFIED", "ALIGNED", "ACCEPTED"}
_SEMANTIC_REVIEW_NOT_PERFORMED = {"", "NOT_PERFORMED", "NONE", "MISSING", "ABSENT"}
_SEMANTIC_REVIEW_INSUFFICIENT = {"INSUFFICIENT", "INCOMPLETE", "PARTIAL", "LIMITED"}
_PATH_KEYS = (
    "source_path", "raw_path", "path", "evidence_path", "file",
    "raw_file", "source_file",
)
_RAW_SHA_KEYS = ("raw_sha256", "source_sha256", "raw_digest", "content_sha256")
_QUOTE_SHA_KEYS = ("sha256", "quote_sha256", "text_sha256", "digest")


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        try:
            return int(value.strip())
        except ValueError:
            return None
    return None


def _declared_quote_sha(item: Mapping[str, Any]) -> str | None:
    for key in _QUOTE_SHA_KEYS:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return None


def _declared_raw_sha(item: Mapping[str, Any]) -> str | None:
    for key in _RAW_SHA_KEYS:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return None


def _resolve_raw_candidate(raw_root: Path, rel: Any) -> Path:
    rel_s = str(rel).strip()
    if not rel_s:
        raise ValueError("EMPTY_RAW_PATH")
    if "\x00" in rel_s:
        raise ValueError("UNSAFE_RAW_PATH")
    p = Path(rel_s)
    if p.is_absolute() or p.drive or rel_s.startswith(("\\\\", "//")):
        raise ValueError("UNSAFE_RAW_PATH")
    if any(part == ".." for part in p.parts):
        raise ValueError("UNSAFE_RAW_PATH")
    root = raw_root.resolve()
    candidate = (root / p).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError("UNSAFE_RAW_PATH") from exc
    if not candidate.is_file():
        raise FileNotFoundError(rel_s)
    return candidate


def _source_index(ledger: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    index: dict[str, Mapping[str, Any]] = {}
    sources = ledger.get("sources")
    if isinstance(sources, Mapping):
        for key, value in sources.items():
            if isinstance(value, Mapping):
                entry = dict(value)
                entry.setdefault("source_id", key)
                index[str(key)] = entry
            elif isinstance(value, str) and value.strip():
                index[str(key)] = {"source_id": key, "path": value}
    elif isinstance(sources, list):
        for entry in sources:
            if isinstance(entry, Mapping) and _nonempty_str(entry.get("source_id")):
                index[str(entry["source_id"])] = entry
    return index


def _find_forbidden_semantic_claims(value: Any, path: str,
                                    hits: list[str]) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            if str(key) in ("semantic_pass", "semantic_truth",
                            "claimed_semantic_pass") and item is True:
                hits.append(child)
            else:
                _find_forbidden_semantic_claims(item, child, hits)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _find_forbidden_semantic_claims(item, f"{path}[{index}]", hits)


def _semantic_review_evaluation(ledger: Mapping[str, Any],
                                verified_raw_texts: Sequence[str],
                                errors: list[str],
                                details: list[str],
                                semantic_pass_paths: Sequence[str]) -> dict:
    """Return explicit semantic-review status; never forces semantic_pass."""
    if semantic_pass_paths:
        errors.append("SEMANTIC_PASS_CLAIM_FORBIDDEN")
        for path in semantic_pass_paths:
            details.append(f"SEMANTIC_PASS_CLAIM_FORBIDDEN:{path}")

    candidates: list[Any] = []
    review = ledger.get("semantic_review")
    if review is None:
        review = ledger.get("intent_semantic_review")
    if isinstance(review, list):
        candidates.extend(item for item in review if isinstance(item, Mapping))
    elif isinstance(review, Mapping):
        candidates.append(review)

    # An alignment/nested semantic review may also be carried by a span.
    for key in ("evidence_spans", "spans", "rows", "evidence"):
        rows = ledger.get(key)
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, Mapping) and isinstance(
                        row.get("semantic_review"), Mapping):
                    candidates.append(row["semantic_review"])

    def result(status: str, basis: str, **extra: Any) -> dict:
        payload = {
            "status": status,
            "basis": basis,
            "semantic_pass": False,
            "semantic_truth": False,
            "independent_check": status == "OK",
            "not_deterministic_entailment": True,
            "verification_scope": INTENT_CLAIM_CEILING,
        }
        payload.update(extra)
        return payload

    if not candidates:
        return result(
            "NOT_PERFORMED",
            "NO_INDEPENDENT_SEMANTIC_REVIEW_SUPPLIED",
            review_performed=False,
        )

    review_item = candidates[0]
    raw_status = str(review_item.get("status") or "").strip().upper()
    basis_text = review_item.get("basis")
    basis_text = str(basis_text).strip() if isinstance(basis_text, str) else ""
    if raw_status in _SEMANTIC_REVIEW_NOT_PERFORMED:
        return result(
            "NOT_PERFORMED",
            basis_text or "SEMANTIC_REVIEW_NOT_PERFORMED",
            review_performed=False,
        )
    if raw_status in _SEMANTIC_REVIEW_INSUFFICIENT:
        return result(
            "INSUFFICIENT",
            basis_text or "SEMANTIC_REVIEW_INSUFFICIENT",
            review_performed=False,
        )
    if raw_status not in _SEMANTIC_REVIEW_OK:
        return result(
            "INSUFFICIENT",
            f"SEMANTIC_REVIEW_STATUS_UNRECOGNIZED:{raw_status or 'EMPTY'}",
            review_performed=False,
        )

    missing: list[str] = []
    if not basis_text:
        missing.append("basis")
    reviewer = (review_item.get("reviewer_id") or review_item.get("reviewer")
                or review_item.get("independent_reviewer_id")
                or review_item.get("reviewer_context_id"))
    if not _nonempty_str(reviewer):
        missing.append("reviewer_id")
    if review_item.get("self_review") is True or review_item.get("independent") is False:
        missing.append("independent")
    maker_ctx = review_item.get("maker_context_id")
    if _nonempty_str(maker_ctx) and _nonempty_str(reviewer) and str(maker_ctx) == str(reviewer):
        missing.append("independent")
    excerpt = review_item.get("excerpt")
    if not isinstance(excerpt, str) or not excerpt.strip():
        excerpt = review_item.get("evidence_excerpt")
    if not isinstance(excerpt, str) or not excerpt.strip():
        missing.append("excerpt")
        excerpt = ""
    else:
        if not any(excerpt in raw_text for raw_text in verified_raw_texts):
            errors.append("SEMANTIC_REVIEW_EXCERPT_NOT_IN_RAW")
            details.append("SEMANTIC_REVIEW_EXCERPT_NOT_IN_RAW")
            missing.append("excerpt_in_raw")
    if missing:
        if not excerpt and any(
                p.endswith("semantic_pass") for p in semantic_pass_paths):
            errors.append("SEMANTIC_PASS_WITHOUT_EXCERPT")
            details.append("SEMANTIC_PASS_WITHOUT_EXCERPT")
        return result(
            "INSUFFICIENT",
            "SEMANTIC_REVIEW_INCOMPLETE:" + ",".join(sorted(set(missing))),
            review_performed=False,
            reviewer_id=str(reviewer) if _nonempty_str(reviewer) else None,
        )

    receipt_digest = (review_item.get("review_receipt_digest")
                      or review_item.get("receipt_digest"))
    declared_independent = bool(is_hex64(receipt_digest))
    return result(
        "OK",
        basis_text,
        review_performed=True,
        reviewer_id=str(reviewer),
        excerpt_sha256=sha256_text(excerpt),
        independent_check=declared_independent,
        self_declared=not declared_independent,
        independence_basis=("VERIFIED_RECEIPT_DIGEST"
                            if declared_independent else "DECLARED_ONLY_NOT_ATTESTED"),
    )


def _verify_one_span(
    item: Any,
    label: str,
    *,
    raw_root: Path | None,
    raw_bytes_map: Mapping[str, Any],
    source_index: Mapping[str, Mapping[str, Any]],
    errors: list[str],
    details: list[str],
    verified: list[dict],
    verified_raw_texts: list[str],
    raw_bytes_override: Any = None,
) -> None:
    def fail(code: str) -> None:
        errors.append(code)
        details.append(f"{code}:{label}")

    if not isinstance(item, Mapping):
        fail("INVALID_SPAN_ITEM")
        return
    quote = item.get("quote")
    if not isinstance(quote, str) or not quote.strip():
        fail("MISSING_QUOTE")
        return
    computed = sha256_text(quote)
    declared_sha = _declared_quote_sha(item)
    ok = True
    if declared_sha is None:
        fail("MISSING_QUOTE_SHA256")
        ok = False
    elif not is_hex64(declared_sha) or declared_sha != computed:
        fail("QUOTE_DIGEST_MISMATCH")
        ok = False

    # Resolve raw source bytes.
    raw_bytes: bytes | None = None
    raw_label: str | None = None
    if raw_bytes_override is not None:
        raw_bytes = (raw_bytes_override if isinstance(raw_bytes_override, bytes)
                     else str(raw_bytes_override).encode("utf-8"))
        raw_label = f"override:{label}"
    else:
        source_ref: Any = None
        used_volume = False
        for key in _PATH_KEYS:
            if _nonempty_str(item.get(key)):
                source_ref = item.get(key)
                break
        if source_ref is None and _nonempty_str(item.get("source_id")):
            sid = str(item.get("source_id"))
            src_entry = source_index.get(sid)
            if isinstance(src_entry, Mapping):
                for key in _PATH_KEYS:
                    if _nonempty_str(src_entry.get(key)):
                        source_ref = src_entry.get(key)
                        break
                if source_ref is None and _nonempty_str(src_entry.get("volume")):
                    source_ref = src_entry.get("volume")
                    used_volume = True
        if source_ref is None and _nonempty_str(item.get("volume")):
            source_ref = item.get("volume")
            used_volume = True
        if source_ref is None:
            key = str(item.get("source_id") or "")
            if key and key in raw_bytes_map:
                raw_bytes = (raw_bytes_map[key] if isinstance(raw_bytes_map[key], bytes)
                             else str(raw_bytes_map[key]).encode("utf-8"))
                raw_label = f"map:{key}"
            else:
                fail("SOURCE_VOLUME_MISSING" if "volume" in item
                     else "SOURCE_REFERENCE_MISSING")
                ok = False
        if source_ref is not None:
            key = str(source_ref)
            if key in raw_bytes_map:
                raw_bytes = (raw_bytes_map[key] if isinstance(raw_bytes_map[key], bytes)
                             else str(raw_bytes_map[key]).encode("utf-8"))
                raw_label = f"map:{key}"
            elif raw_root is None:
                fail("RAW_ROOT_MISSING")
                ok = False
            else:
                try:
                    candidate = _resolve_raw_candidate(raw_root, source_ref)
                except ValueError as exc:
                    fail(str(exc))
                    ok = False
                except FileNotFoundError:
                    fail("SOURCE_VOLUME_MISSING" if used_volume
                         else "RAW_SOURCE_MISSING")
                    ok = False
                else:
                    raw_bytes = candidate.read_bytes()
                    raw_label = str(candidate)

    if raw_bytes is not None:
        raw_sha = hashlib.sha256(raw_bytes).hexdigest()
        declared_raw_sha = _declared_raw_sha(item)
        if (declared_raw_sha is not None
                and (not is_hex64(declared_raw_sha)
                     or declared_raw_sha != raw_sha)):
            fail("RAW_BYTES_DIGEST_MISMATCH")
            ok = False
        if _nonempty_str(item.get("source_id")):
            src_entry = source_index.get(str(item.get("source_id")))
            if isinstance(src_entry, Mapping):
                expected = (src_entry.get("content_sha256")
                            or src_entry.get("raw_sha256")
                            or src_entry.get("sha256"))
                if isinstance(expected, str) and expected.strip() \
                        and expected.strip().lower() != raw_sha:
                    fail("RAW_BYTES_DIGEST_MISMATCH")
                    ok = False
                expected_quote = src_entry.get("quote_sha256")
                if isinstance(expected_quote, str) and expected_quote.strip() \
                        and expected_quote.strip().lower() != computed:
                    fail("QUOTE_DIGEST_MISMATCH")
                    ok = False
        try:
            raw_text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            fail("INVALID_RAW_ENCODING")
            ok = False
            raw_text = ""
        if raw_text:
            if quote not in raw_text:
                fail("QUOTE_NOT_IN_RAW")
                ok = False
            start = _as_int(item.get("start_line", item.get(
                "line_start", item.get("span_start"))))
            end = _as_int(item.get("end_line", item.get(
                "line_end", item.get("span_end"))))
            has_start = any(k in item for k in
                            ("start_line", "line_start", "span_start"))
            has_end = any(k in item for k in
                          ("end_line", "line_end", "span_end"))
            if has_start or has_end:
                if (start is None or end is None or start < 1
                        or end < start):
                    fail("INVALID_SPAN_RANGE")
                    ok = False
                else:
                    lines = raw_text.splitlines()
                    if end > len(lines):
                        fail("SPAN_RANGE_OUT_OF_BOUNDS")
                        ok = False
                    else:
                        line_text = "\n".join(lines[start - 1:end])
                        normalized_quote = (
                            quote.replace("\r\n", "\n").replace("\r", "\n"))
                        if (quote not in line_text
                                and normalized_quote not in line_text):
                            fail("SPAN_RANGE_MISMATCH")
                            ok = False
            if ok or raw_text:
                verified_raw_texts.append(raw_text)

    if ok:
        entry = {
            "label": label,
            "verified": True,
            "basis": ("QUOTE_EXACT_SUBSTRING_IN_RAW_BYTES_WITH_SPAN_AND_SHA256"),
            "quote_sha256": computed,
            "raw_sha256": (hashlib.sha256(raw_bytes).hexdigest()
                           if raw_bytes is not None else None),
            "raw_path": raw_label,
            "locator": item.get("locator"),
            "start_line": _as_int(item.get("start_line", item.get(
                "line_start", item.get("span_start")))),
            "end_line": _as_int(item.get("end_line", item.get(
                "line_end", item.get("span_end")))),
            "atom_id": item.get("atom_id"),
            "projection_id": item.get("projection_id"),
        }
        verified.append(entry)


def _collect_declared_spans(ledger: Mapping[str, Any]) -> list[tuple[str, Any]]:
    collected: list[tuple[str, Any]] = []
    seen: set[int] = set()

    def add(label: str, item: Any) -> None:
        if isinstance(item, Mapping):
            marker = id(item)
            if marker in seen:
                return
            seen.add(marker)
        collected.append((label, item))

    for key in ("evidence_spans", "spans", "rows", "evidence",
                "quote_spans", "intent_spans"):
        value = ledger.get(key)
        if isinstance(value, list):
            for idx, item in enumerate(value):
                add(f"{key}[{idx}]", item)
        elif isinstance(value, Mapping):
            for idx, (sub, item) in enumerate(sorted(value.items())):
                add(f"{key}.{sub}", item)
    for coll_name in ("anchors", "owner_intent_anchors", "intent_anchors",
                      "atoms", "intent_atoms", "projections", "intent_projections"):
        coll = ledger.get(coll_name)
        if not isinstance(coll, list):
            continue
        for idx, obj in enumerate(coll):
            if not isinstance(obj, Mapping):
                continue
            ident = (obj.get("anchor_id") or obj.get("atom_id")
                     or obj.get("projection_id") or idx)
            base = f"{coll_name[:-1]}:{ident}"
            for skey in ("evidence_span", "evidence_spans", "span", "spans"):
                value = obj.get(skey)
                if isinstance(value, Mapping):
                    add(f"{base}.{skey}", value)
                elif isinstance(value, list):
                    for j, sub in enumerate(value):
                        add(f"{base}.{skey}[{j}]", sub)
    return collected


def verify_evidence_span(raw_bytes: bytes | str, span: Mapping[str, Any],
                         *, label: str = "span") -> dict:
    """Verify one EvidenceSpan-compatible object against raw bytes."""
    errors: list[str] = []
    details: list[str] = []
    verified: list[dict] = []
    raw_texts: list[str] = []
    _verify_one_span(
        span, label, raw_root=None, raw_bytes_map={}, source_index={},
        errors=errors, details=details, verified=verified,
        verified_raw_texts=raw_texts, raw_bytes_override=raw_bytes,
    )
    unique_errors = sorted(set(errors))
    return make_receipt(
        "verify_evidence_span", "DENY" if unique_errors else "ALLOW",
        claim_ceiling="TEST_ENV_ONLY",
        kind="CKRSEvidenceSpanReceipt",
        ok=not unique_errors,
        schema_version=1,
        error_code=(unique_errors[0] if unique_errors else None),
        errors=unique_errors,
        details=sorted(set(details)),
        verified_spans=verified,
        semantic_pass=False,
        semantic_truth=False,
        verification_scope=INTENT_CLAIM_CEILING,
        structural_claim_ceiling=INTENT_CLAIM_CEILING,
    )


def validate_intent_ledger(ledger: Any, *, raw_root: Any = None) -> dict:
    """Consume a PA intent-ledger JSON contract against raw source bytes.

    The validator is fail-closed:
    * quote must be a verbatim exact substring of raw source bytes;
    * declared quote sha256 must equal the quote bytes digest;
    * start/end line spans (when present) must contain the quote;
    * ledger self-consistent hashes never replace raw-byte verification;
    * ``semantic_pass`` is never forced true by structure or caller flags;
    * semantic review is OK only with an explicit independent review basis
      and raw-verified excerpt, otherwise NOT_PERFORMED/INSUFFICIENT.
    """
    errors: list[str] = []
    details: list[str] = []
    verified_spans: list[dict] = []
    verified_anchors: list[dict] = []
    verified_atoms: list[dict] = []
    verified_raw_texts: list[str] = []

    def fail(code: str, label: str = "ledger") -> None:
        errors.append(code)
        details.append(f"{code}:{label}")

    if not isinstance(ledger, Mapping):
        fail("INVALID_INTENT_LEDGER_SHAPE")
        semantic_review = {
            "status": "NOT_PERFORMED",
            "basis": "INVALID_LEDGER",
            "semantic_pass": False,
            "verification_scope": INTENT_CLAIM_CEILING,
        }
        return make_receipt(
            "validate_intent_ledger", "DENY", claim_ceiling="TEST_ENV_ONLY",
            kind="CKRSIntentEvidenceReceipt", ok=False, schema_version=1,
            errors=sorted(set(errors)), error_code=errors[0],
            details=sorted(set(details)), semantic_review=semantic_review,
            semantic_pass=False, semantic_truth=False,
            verification_scope=INTENT_CLAIM_CEILING,
            structural_claim_ceiling=INTENT_CLAIM_CEILING,
            contract_family=INTENT_CONTRACT_FAMILY,
        )

    raw_root_path: Path | None = None
    if raw_root is not None:
        try:
            candidate_root = Path(raw_root)
            if not candidate_root.is_dir():
                fail("RAW_ROOT_MISSING")
            else:
                raw_root_path = candidate_root.resolve()
        except (TypeError, OSError):
            fail("RAW_ROOT_MISSING")

    semantic_pass_paths: list[str] = []
    _find_forbidden_semantic_claims(ledger, "", semantic_pass_paths)
    if ledger.get("semantic_pass") is True:
        errors.append("SEMANTIC_PASS_CLAIM_FORBIDDEN")
        details.append("SEMANTIC_PASS_CLAIM_FORBIDDEN:ledger.semantic_pass")

    source_index = _source_index(ledger)
    anchors = None
    for key in ("owner_intent_anchors", "anchors", "intent_anchors"):
        if key in ledger:
            anchors = ledger.get(key)
            break
    if anchors is not None and not isinstance(anchors, list):
        fail("INVALID_ANCHORS_SHAPE")
        anchors = []
    atoms = None
    for key in ("atoms", "intent_atoms"):
        if key in ledger:
            atoms = ledger.get(key)
            break
    if atoms is not None and not isinstance(atoms, list):
        fail("INVALID_ATOMS_SHAPE")
        atoms = []
    projections = None
    for key in ("projections", "intent_projections"):
        if key in ledger:
            projections = ledger.get(key)
            break
    if projections is not None and not isinstance(projections, list):
        fail("INVALID_PROJECTIONS_SHAPE")
        projections = []

    anchor_texts: dict[str, str] = {}
    anchor_raw_texts: dict[str, list[str]] = {}
    projection_ids: set[str] = set()
    for idx, projection in enumerate(projections or []):
        if isinstance(projection, Mapping):
            pid = projection.get("projection_id")
            if _nonempty_str(pid):
                projection_ids.add(str(pid))

    for idx, anchor in enumerate(anchors or []):
        if not isinstance(anchor, Mapping):
            fail("INVALID_ANCHOR_ITEM", f"anchor[{idx}]")
            continue
        aid = str(anchor.get("anchor_id") or f"anchor[{idx}]")
        label = f"anchor:{aid}"
        text = anchor.get("verbatim_text")
        if not isinstance(text, str) or not text.strip():
            text = anchor.get("quote")
        if not isinstance(text, str) or not text.strip():
            text = anchor.get("text")
        if not isinstance(text, str) or not text.strip():
            fail("MISSING_ANCHOR_TEXT", label)
            continue
        anchor_texts[aid] = text
        declared_text_sha = None
        for key in ("text_sha256", "sha256", "quote_sha256", "digest"):
            value = anchor.get(key)
            if isinstance(value, str) and value.strip():
                declared_text_sha = value.strip().lower()
                break
        computed_text_sha = sha256_text(text)
        if declared_text_sha is None:
            fail("MISSING_ANCHOR_TEXT_SHA256", label)
        elif not is_hex64(declared_text_sha) or declared_text_sha != computed_text_sha:
            fail("ANCHOR_TEXT_DIGEST_MISMATCH", label)
        evidence = anchor.get("evidence")
        if evidence is None:
            continue
        evidence_items = evidence if isinstance(evidence, list) else [evidence]
        if not evidence_items:
            continue
        for ev_idx, ev in enumerate(evidence_items):
            ev_label = f"{label}.evidence[{ev_idx}]"
            if not isinstance(ev, Mapping):
                fail("INVALID_ANCHOR_EVIDENCE", ev_label)
                continue
            ev_path = None
            for key in _PATH_KEYS:
                if _nonempty_str(ev.get(key)):
                    ev_path = ev.get(key)
                    break
            if ev_path is None and _nonempty_str(ev.get("volume")):
                ev_path = ev.get("volume")
            if ev_path is None:
                fail("SOURCE_VOLUME_MISSING", ev_label)
                continue
            if raw_root_path is None:
                fail("RAW_ROOT_MISSING", ev_label)
                continue
            try:
                candidate = _resolve_raw_candidate(raw_root_path, ev_path)
            except ValueError as exc:
                fail(str(exc), ev_label)
                continue
            except FileNotFoundError:
                fail("SOURCE_VOLUME_MISSING" if "volume" in ev else "RAW_SOURCE_MISSING",
                     ev_label)
                continue
            raw_bytes = candidate.read_bytes()
            raw_sha = hashlib.sha256(raw_bytes).hexdigest()
            ev_sha = ev.get("sha256") or ev.get("raw_sha256") or ev.get("file_sha256")
            ev_ok = True
            if not _nonempty_str(ev_sha):
                fail("MISSING_ANCHOR_EVIDENCE_SHA256", ev_label)
                ev_ok = False
            elif not is_hex64(str(ev_sha)) or str(ev_sha).strip().lower() != raw_sha:
                fail("EVIDENCE_FILE_DIGEST_MISMATCH", ev_label)
                ev_ok = False
            try:
                raw_text = raw_bytes.decode("utf-8-sig")
            except UnicodeDecodeError:
                fail("INVALID_RAW_ENCODING", ev_label)
                continue
            if text not in raw_text:
                fail("EVIDENCE_QUOTE_MISMATCH", ev_label)
                ev_ok = False
            if ev_ok:
                anchor_raw_texts.setdefault(aid, []).append(raw_text)
                verified_raw_texts.append(raw_text)
                verified_anchors.append({
                    "anchor_id": aid,
                    "verified": True,
                    "raw_path": str(candidate),
                    "raw_sha256": raw_sha,
                    "text_sha256": computed_text_sha,
                    "basis": "ANCHOR_VERBATIM_TEXT_IN_RAW_FILE_WITH_SHA256",
                })

    for idx, atom in enumerate(atoms or []):
        if not isinstance(atom, Mapping):
            fail("INVALID_ATOM_ITEM", f"atom[{idx}]")
            continue
        atom_id = str(atom.get("atom_id") or f"atom[{idx}]")
        label = f"atom:{atom_id}"
        quote = atom.get("quote")
        if not isinstance(quote, str) or not quote.strip():
            fail("MISSING_QUOTE", label)
            continue
        atom_ok = True
        declared_quote_sha = _declared_quote_sha(atom)
        if declared_quote_sha is not None:
            if (not is_hex64(declared_quote_sha)
                    or declared_quote_sha != sha256_text(quote)):
                fail("QUOTE_DIGEST_MISMATCH", label)
                atom_ok = False
        anchor_id = atom.get("anchor_id")
        if _nonempty_str(anchor_id):
            anchor_id_text = str(anchor_id)
            if anchor_id_text not in anchor_texts:
                fail("ATOM_ANCHOR_UNKNOWN", label)
                atom_ok = False
            elif quote not in anchor_texts[anchor_id_text]:
                fail("ATOM_QUOTE_NOT_IN_ANCHOR", label)
                atom_ok = False
            else:
                raw_texts_for_anchor = anchor_raw_texts.get(anchor_id_text) or []
                if raw_texts_for_anchor:
                    if not any(quote in raw_text for raw_text in raw_texts_for_anchor):
                        fail("QUOTE_NOT_IN_RAW", label)
                        atom_ok = False
                elif not any(
                        k in atom for k in (
                            "source_path", "raw_path", "path", "volume",
                            "evidence_span", "evidence_spans", "span")):
                    fail("RAW_SOURCE_MISSING", label)
                    atom_ok = False
        else:
            fail("ATOM_ANCHOR_MISSING", label)
            atom_ok = False
        if atom_ok:
            verified_atoms.append({
                "atom_id": atom_id,
                "anchor_id": str(anchor_id) if _nonempty_str(anchor_id) else None,
                "verified": True,
                "quote_sha256": sha256_text(quote),
                "basis": "ATOM_QUOTE_SUBSTRING_OF_VERIFIED_ANCHOR_TEXT",
            })

    for label, item in _collect_declared_spans(ledger):
        _verify_one_span(
            item, label, raw_root=raw_root_path, raw_bytes_map={},
            source_index=source_index, errors=errors, details=details,
            verified=verified_spans, verified_raw_texts=verified_raw_texts,
        )
        if isinstance(item, Mapping):
            atom_ref = item.get("atom_id")
            if _nonempty_str(atom_ref):
                known_atom_ids = {a.get("atom_id") for a in (atoms or [])
                                  if isinstance(a, Mapping)}
                if str(atom_ref) not in known_atom_ids and atoms:
                    fail("ATOM_REF_UNKNOWN", label)
            proj_ref = item.get("projection_id")
            if _nonempty_str(proj_ref) and projection_ids \
                    and str(proj_ref) not in projection_ids:
                fail("PROJECTION_REF_UNKNOWN", label)

    semantic_review = _semantic_review_evaluation(
        ledger, verified_raw_texts, errors, details, semantic_pass_paths)

    if not verified_spans and not verified_anchors and not verified_atoms:
        fail("NO_EVIDENCE_VERIFIED")

    unique_errors = sorted(set(errors))
    decision = "DENY" if unique_errors else "ALLOW"
    return make_receipt(
        "validate_intent_ledger", decision, claim_ceiling="TEST_ENV_ONLY",
        kind="CKRSIntentEvidenceReceipt",
        ok=not unique_errors,
        schema_version=1,
        errors=unique_errors,
        error_code=(unique_errors[0] if unique_errors else None),
        details=sorted(set(details)),
        verified_span_count=len(verified_spans),
        verified_anchor_count=len(verified_anchors),
        verified_atom_count=len(verified_atoms),
        spans=verified_spans,
        anchors=verified_anchors,
        atoms=verified_atoms,
        semantic_review=semantic_review,
        semantic_pass=False,
        semantic_truth=False,
        verification_scope=INTENT_CLAIM_CEILING,
        structural_claim_ceiling=INTENT_CLAIM_CEILING,
        contract_family=INTENT_CONTRACT_FAMILY,
        raw_root=(str(raw_root_path) if raw_root_path is not None else None),
    )


verify_intent_ledger = validate_intent_ledger
