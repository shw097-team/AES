"""REQ-AES-128 positive: single-source RAW->STRUCTURE->SEMANTICS->JIT + ACL/fallback."""

from __future__ import annotations

import json
from pathlib import Path

from aes import knowledge_v1 as kv


AES_DIR = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = AES_DIR / "evidence" / "v1" / "knowledge"


def _load(name: str) -> dict:
    return json.loads((EVIDENCE_DIR / name).read_text(encoding="utf-8"))


def test_req_128_positive() -> None:
    # 1. Generated knowledge artifacts carry full provenance/claim fields.
    ledger = _load("semantic-ledger-242.json")
    assert ledger["semantic_pass"] is False
    assert kv.validate_semantic_ledger(ledger)["decision"] == "ALLOW"
    for row in ledger["rows"]:
        assert row["src_id"] and row["volume"] and row["locator"]
        assert row["version"] and row["acl"] and row["retrieval_route"]
        assert row["consumer"] and row["evidence_span"]["locator"]
        assert row["evidence_span"]["quote"] == row["quote"]
        assert row["sha256"] == kv.sha256_text(row["quote"])

    retrieval = _load("retrieval-acl.json")
    assert all(retrieval["assertions"].values())
    assert retrieval["allowed_case"]["decision"] == "ALLOW"
    assert retrieval["denied_case"]["denied_count"] >= 1
    assert retrieval["denied_case"]["results"] == []
    assert retrieval["access_denied_case"]["decision"] == "DENY"
    assert retrieval["offline_fallback_case"]["route"] == "LOCAL_IN_PROCESS_FALLBACK"
    assert retrieval["offline_fallback_case"]["fallback_verified"] is True
    assert retrieval["fallback_claim_verification"]["decision"] == "ALLOW"
    assert retrieval["assertions"]["source_digest_change_invalidated_only_changed_source_semantics"]

    # 2. Executable store: single source of truth across all four layers.
    store = kv.KnowledgeStore("req128-positive")
    raw_a = "RAW-A: alpha evidence span for deterministic local retrieval.\nSecond raw line remains canonical."
    raw_b = "RAW-B: beta record for incremental invalidation isolation."
    a = store.add_raw(
        "kb:a", raw_a, locator="kb://a:1-2", version="1.0.0",
        acl=["group:knowledge"], consumer="aes.knowledge_v1",
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    assert a["decision"] == "ALLOW"
    assert a["semantic_pass"] is False
    assert a["claim_ceiling"] == kv.CLAIM_CEILING_INDEX
    assert a["raw_sha256"] == kv.sha256_text(raw_a)
    b = store.add_raw(
        "kb:b", raw_b, locator="kb://b:1-1", version="1.0.0",
        acl=["group:knowledge"], consumer="aes.knowledge_v1",
    )
    assert b["decision"] == "ALLOW"
    b_semantic = store.add_semantic(
        "kb:b", content="Derived B summary.",
        evidence_spans=[kv.span_from_lines(raw_b, 1, 1)],
        consumer="ckrs.aikd.summary_view",
    )
    assert b_semantic["decision"] == "ALLOW"
    b_structure = store.add_structure(
        "kb:b", [kv.span_from_lines(raw_b, 1, 1, locator="kb://b:1-1")]
    )
    assert b_structure["decision"] == "ALLOW"

    span_a = kv.span_from_lines(raw_a, 1, 1, locator="kb://a:1-1")
    struct_a = store.add_structure("kb:a", [span_a])
    assert struct_a["decision"] == "ALLOW"
    assert struct_a["span_count"] == 1
    assert struct_a["source_sha256"] == a["raw_sha256"]

    derived = store.add_semantic(
        "kb:a",
        content="Derived wiki/AIKD-style summary view; raw remains canonical.",
        evidence_spans=[span_a],
        consumer="ckrs.aikd.summary_view",
        derived_kind="wiki_summary",
    )
    assert derived["decision"] == "ALLOW"
    assert derived["semantic_pass"] is False
    assert derived["raw_replaced"] is False
    assert derived["raw_unchanged"] is True
    assert derived["claim_ceiling"] == kv.CLAIM_CEILING_SEMANTIC
    assert derived["derived_claim_ceiling"] == kv.CLAIM_CEILING_SEMANTIC

    inspected = store.inspect_record("kb:a")
    assert inspected["decision"] == "ALLOW"
    assert inspected["raw"]["content"] == raw_a
    assert inspected["raw"]["sha256"] == a["raw_sha256"]
    assert inspected["raw"]["locator"] == "kb://a:1-2"
    assert inspected["raw"]["version"] == "1.0.0"
    assert inspected["raw"]["acl"] == ["group:knowledge"]
    assert inspected["raw"]["consumer"] == "aes.knowledge_v1"
    assert inspected["raw"]["retrieval_route"] == "LOCAL_IN_PROCESS_LEXICAL"
    assert inspected["structure"]["spans"][0]["quote"] == span_a.quote
    assert inspected["semantics"][0]["status"] == "DERIVED_UNVERIFIED"
    assert inspected["semantics"][0]["raw_replaced"] is False
    assert inspected["single_source_of_truth_sha256"] == a["raw_sha256"]

    listing = store.list_records()
    assert listing["decision"] == "ALLOW"
    assert listing["record_fields"] == [
        "locator", "sha256", "version", "acl",
        "evidence_span", "retrieval_route", "consumer",
    ]
    assert len(listing["records"]) == 2
    assert listing["records"][0]["evidence_span"]["locator"] == "kb://a:1-1"

    # JIT retrieval: deterministic, ACL-prefiltered, raw-span grounded.
    first = store.retrieve(
        "alpha evidence span", principal="user:alice", groups=["knowledge"], top_k=2
    )
    assert first["decision"] == "ALLOW"
    assert first["status"] == "MATCH"
    assert first["semantic_pass"] is False
    assert first["acl_prefilter"] == "BEFORE_SCORING"
    assert first["claim_ceiling"] == kv.CLAIM_CEILING_RETRIEVAL
    assert first["results"]
    result = first["results"][0]
    assert result["source_id"] == "kb:a"
    assert result["raw_sha256"] == a["raw_sha256"]
    assert result["consumer"] == "aes.knowledge_v1"
    assert result["retrieval_route"] == "LOCAL_IN_PROCESS_LEXICAL"
    assert result["span"]["origin"] == "STRUCTURE_SPAN"
    assert result["span"]["quote"] == span_a.quote
    assert result["span"]["sha256"] == kv.sha256_text(span_a.quote)

    second = store.retrieve(
        "alpha evidence span", principal="user:alice", groups=["knowledge"], top_k=2
    )
    assert second["cache_hit"] is True
    assert second["results"] == first["results"]

    denied = store.retrieve(
        "alpha evidence span", principal="user:mallory", groups=[], top_k=2
    )
    assert denied["decision"] == "DENY"
    assert denied["error_code"] == "ACCESS_DENIED"
    assert denied["results"] == []
    assert denied["denied_count"] == 2
    assert span_a.quote not in json.dumps(denied["results"], ensure_ascii=False)

    # ACL prefilter with a visible non-matching record: NO_MATCH, never leaks.
    denied_match = store.retrieve(
        "alpha evidence span", principal="user:bob", groups=[], top_k=2
    )
    assert denied_match["decision"] == "DENY"
    assert denied_match["denied_count"] == 2

    # 3. Incremental invalidation on raw digest change (only affected source).
    updated_raw_a = raw_a + "\nUPDATED-A third line after source digest change."
    change = store.add_raw(
        "kb:a", updated_raw_a, locator="kb://a:1-3", version="1.0.1",
        acl=["group:knowledge"], consumer="aes.knowledge_v1",
    )
    assert change["decision"] == "ALLOW"
    assert change["status"] == "SOURCE_DIGEST_CHANGED"
    assert change["changed"] is True
    assert change["raw_sha256"] == kv.sha256_text(updated_raw_a)
    invalidation = change["invalidation"]
    assert invalidation["event"] == "SOURCE_DIGEST_CHANGED"
    assert invalidation["old_sha256"] == a["raw_sha256"]
    assert invalidation["new_sha256"] == change["raw_sha256"]
    assert invalidation["structure_invalidated"] is True
    assert invalidation["semantics_invalidated_count"] == 1
    assert invalidation["cache_entries_invalidated"] >= 1

    inspect_a = store.inspect_record("kb:a")
    assert inspect_a["raw"]["content"] == updated_raw_a
    assert inspect_a["structure"] is None
    assert inspect_a["semantics"][0]["status"] == "INVALIDATED_STALE"
    assert inspect_a["semantic_valid_count"] == 0
    inspect_b = store.inspect_record("kb:b")
    assert inspect_b["raw"]["content"] == raw_b
    assert inspect_b["structure"]["source_sha256"] == b["raw_sha256"]
    assert inspect_b["semantics"][0]["status"] == "DERIVED_UNVERIFIED"
    assert inspect_b["semantic_valid_count"] == 1

    after = store.retrieve(
        "UPDATED-A source digest change", principal="user:alice",
        groups=["knowledge"], top_k=2,
    )
    assert after["decision"] == "ALLOW"
    assert after["cache_hit"] is False
    assert after["results"][0]["raw_sha256"] == change["raw_sha256"]
    assert "UPDATED-A" in after["results"][0]["span"]["quote"]

    # 4. Offline / online-failure fallback: deterministic local in-process route.
    def offline_retriever(*_args, **_kwargs):
        raise ConnectionError("network offline")

    fallback = store.retrieve(
        "UPDATED-A source digest change", principal="user:alice",
        groups=["knowledge"], top_k=2, online_retriever=offline_retriever,
        allow_fallback=True,
    )
    assert fallback["decision"] == "ALLOW"
    assert fallback["route"] == "LOCAL_IN_PROCESS_FALLBACK"
    assert fallback["fallback_used"] is True
    assert fallback["fallback_verified"] is True
    assert fallback["local_execution_verified"] is True
    assert "ConnectionError" in fallback["fallback_reason"]
    assert fallback["results"][0]["span"]["quote"] in updated_raw_a
    assert fallback["semantic_pass"] is False
    assert kv.receipt_digest_valid(fallback)

    verified = store.verify_fallback_claim(
        {
            "fallback_used": True,
            "route": "LOCAL_IN_PROCESS_FALLBACK",
            "results_count": len(fallback["results"]),
        },
        fallback,
    )
    assert verified["decision"] == "ALLOW"
    assert verified["verified_fallback"] is True
    assert verified["semantic_pass"] is False
    assert verified["claim_ceiling"] == kv.CLAIM_CEILING_VALIDATION


def test_req_128_positive_single_source_layers_and_receipt_digests() -> None:
    store = kv.KnowledgeStore("req128-layers")
    raw = "single-source-of-truth raw text for evidence span"
    added = store.add_raw(
        "kb:s", raw, locator="kb://s:1-1", version="1.0.0",
        acl=["*"], consumer="aes.knowledge_v1",
    )
    assert added["decision"] == "ALLOW"
    assert added["claim_ceiling"] == kv.CLAIM_CEILING_INDEX
    structure = store.add_structure("kb:s", [kv.make_span(raw, "kb://s:1-1", 1, 1)])
    assert structure["decision"] == "ALLOW"
    semantic = store.add_semantic(
        "kb:s", content="wiki view", evidence_spans=[kv.make_span(raw, "kb://s:1-1", 1, 1)],
        consumer="ckrs.aikd.summary_view",
    )
    assert semantic["decision"] == "ALLOW"
    retrieved = store.retrieve("evidence span", principal="anyone")
    assert retrieved["decision"] == "ALLOW"
    assert retrieved["results"][0]["span"]["quote"] == raw
    for receipt in (added, structure, semantic, retrieved):
        assert receipt["semantic_pass"] is False
        assert kv.receipt_digest_valid(receipt)
        assert receipt["claim_ceiling"]
