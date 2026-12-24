"""REQ-AES-128 negative: reject wiki-as-raw, missing ACL/span/consumer, fake fallback."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from aes import knowledge_v1 as kv


AES_DIR = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = AES_DIR / "evidence" / "v1" / "knowledge"


def _load(name: str) -> dict:
    return json.loads((EVIDENCE_DIR / name).read_text(encoding="utf-8"))


def test_req_128_negative() -> None:
    store = kv.KnowledgeStore("negative-req128")
    raw_content = "ORIGINAL RAW CONTENT: canonical evidence text. KEEP-RAW-MARKER"
    added = store.add_raw(
        "kb:orig", raw_content, locator="kb://orig:1-1", version="1.0.0",
        acl=["group:private"], consumer="aes.knowledge_v1",
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    assert added["decision"] == "ALLOW"
    original_sha = added["raw_sha256"]
    span = kv.make_span(raw_content, "kb://orig:1-1", 1, 1)

    # 1. Wiki / AIKD / summary cannot replace raw (by kind, flag or marker).
    for kind in ("wiki", "aikd", "summary", "derived", "semantic"):
        rejected = store.add_raw(
            "kb:orig", "WIKI SUMMARY REPLACEMENT", locator="kb://orig:1-1",
            version="9.9.9", acl=["group:private"], consumer="aes.knowledge_v1",
            source_kind=kind,
        )
        assert rejected["decision"] == "DENY"
        assert rejected["error_code"] == "RAW_REPLACEMENT_FORBIDDEN"
        assert rejected["semantic_pass"] is False

    replace_raw = store.add_semantic(
        "kb:orig", content="wiki summary replacing raw", evidence_spans=[span],
        consumer="ckrs.aikd.summary_view", derived_kind="wiki", replace_raw=True,
    )
    assert replace_raw["decision"] == "DENY"
    assert replace_raw["error_code"] == "RAW_REPLACEMENT_FORBIDDEN"

    raw_as_derived = store.add_semantic(
        "kb:orig", content="pretending to be raw", evidence_spans=[span],
        consumer="ckrs.aikd.summary_view", derived_kind="raw",
    )
    assert raw_as_derived["decision"] == "DENY"
    assert raw_as_derived["error_code"] == "RAW_REPLACEMENT_FORBIDDEN"

    inspected = store.inspect_record("kb:orig")
    assert inspected["raw"]["content"] == raw_content
    assert inspected["raw"]["sha256"] == original_sha
    assert inspected["semantics"] == []
    assert inspected["raw_replaced"] is False

    # 2. Missing ACL / consumer / span / route is rejected.
    missing_acl = store.add_raw(
        "kb:noacl", "content without acl", locator="kb://noacl:1-1",
        version="1.0.0", acl=[], consumer="aes.knowledge_v1",
    )
    assert missing_acl["decision"] == "DENY"
    assert missing_acl["error_code"] == "MISSING_ACL"

    missing_consumer = store.add_raw(
        "kb:noconsumer", "content without consumer", locator="kb://noconsumer:1-1",
        version="1.0.0", acl=["*"], consumer="",
    )
    assert missing_consumer["decision"] == "DENY"
    assert missing_consumer["error_code"] == "MISSING_CONSUMER"

    missing_semantic_consumer = store.add_semantic(
        "kb:orig", content="derived summary", evidence_spans=[span], consumer="",
    )
    assert missing_semantic_consumer["decision"] == "DENY"
    assert missing_semantic_consumer["error_code"] == "MISSING_CONSUMER"

    missing_span = store.add_semantic(
        "kb:orig", content="derived summary without span", evidence_spans=None,
        consumer="ckrs.aikd.summary_view",
    )
    assert missing_span["decision"] == "DENY"
    assert missing_span["error_code"] == "MISSING_EVIDENCE_SPAN"

    missing_acl_semantic = store.add_semantic(
        "kb:orig", content="derived summary with empty acl", evidence_spans=[span],
        consumer="ckrs.aikd.summary_view", acl=[],
    )
    assert missing_acl_semantic["decision"] == "DENY"
    assert missing_acl_semantic["error_code"] == "MISSING_ACL"

    acl_escalation = store.add_semantic(
        "kb:orig", content="derived summary wider acl", evidence_spans=[span],
        consumer="ckrs.aikd.summary_view", acl=["group:public"],
    )
    assert acl_escalation["decision"] == "DENY"
    assert acl_escalation["error_code"] == "ACL_ESCALATION_FORBIDDEN"

    missing_locator = store.add_raw(
        "kb:nolocator", "content without locator", locator="", version="1.0.0",
        acl=["*"], consumer="aes.knowledge_v1",
    )
    assert missing_locator["decision"] == "DENY"
    assert missing_locator["error_code"] == "MISSING_LOCATOR"

    missing_version = store.add_raw(
        "kb:noversion", "content without version", locator="kb://noversion:1-1",
        version="", acl=["*"], consumer="aes.knowledge_v1",
    )
    assert missing_version["decision"] == "DENY"
    assert missing_version["error_code"] == "MISSING_VERSION"

    missing_principal = store.retrieve("ORIGINAL RAW", principal=None)
    assert missing_principal["decision"] == "DENY"
    assert missing_principal["error_code"] == "MISSING_PRINCIPAL"
    assert missing_principal["semantic_pass"] is False

    # Nothing from rejected operations leaked into the store.
    listing = store.list_records()
    assert [r["source_id"] for r in listing["records"]] == ["kb:orig"]
    assert store.inspect_record("kb:orig")["semantics"] == []

    # 3. False semantic 242 / AIKD labels are rejected.
    ledger = _load("semantic-ledger-242.json")
    assert ledger["semantic_pass"] is False
    fake = copy.deepcopy(ledger)
    fake["coverage_status"] = "SEMANTIC_PASS"
    fake["semantic_pass"] = True
    fake_receipt = kv.validate_semantic_ledger(fake)
    assert fake_receipt["decision"] == "DENY"
    assert "MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS" in fake_receipt["errors"]
    assert fake_receipt["semantic_pass"] is False

    row_fake = copy.deepcopy(ledger)
    row_fake["rows"][10]["claim_ceiling"] = "SEMANTIC_PASS"
    row_fake_receipt = kv.validate_semantic_ledger(row_fake)
    assert row_fake_receipt["decision"] == "DENY"
    assert "ROW_CLAIMS_SEMANTIC_PASS" in row_fake_receipt["errors"]

    missing_acl_row = copy.deepcopy(ledger)
    del missing_acl_row["rows"][0]["acl"]
    missing_acl_receipt = kv.validate_semantic_ledger(missing_acl_row)
    assert missing_acl_receipt["decision"] == "DENY"
    assert "MISSING_ACL" in missing_acl_receipt["errors"]

    missing_span_row = copy.deepcopy(ledger)
    del missing_span_row["rows"][0]["evidence_span"]
    missing_span_receipt = kv.validate_semantic_ledger(missing_span_row)
    assert missing_span_receipt["decision"] == "DENY"
    assert "MISSING_EVIDENCE_SPAN" in missing_span_receipt["errors"]

    aikd = _load("aikd-obligations.json")
    assert aikd["semantic_pass"] is False
    nrtv_fake = copy.deepcopy(aikd)
    nrtv_fake["nrtv"]["verified"] = True
    nrtv_fake_receipt = kv.validate_aikd_obligations(nrtv_fake)
    assert nrtv_fake_receipt["decision"] == "DENY"
    assert "AIKD_NRTV_PASS_CLAIM_FORBIDDEN" in nrtv_fake_receipt["errors"]
    semantic_fake = copy.deepcopy(aikd)
    semantic_fake["semantic_pass"] = True
    semantic_fake_receipt = kv.validate_aikd_obligations(semantic_fake)
    assert semantic_fake_receipt["decision"] == "DENY"
    assert "AIKD_SEMANTIC_PASS_CLAIM_FORBIDDEN" in semantic_fake_receipt["errors"]

    # 4. Unverified offline fallback claims are rejected.
    fake_claim = {"fallback_used": True, "route": "LOCAL_IN_PROCESS_FALLBACK",
                  "results_count": 1}
    no_receipt = store.verify_fallback_claim(fake_claim, None)
    assert no_receipt["decision"] == "DENY"
    assert no_receipt["error_code"] == "UNVERIFIED_FALLBACK_CLAIM"

    fabricated_receipt = {
        "operation": "retrieve", "decision": "ALLOW",
        "route": "LOCAL_IN_PROCESS_FALLBACK", "fallback_used": True,
        "fallback_verified": True, "local_execution_verified": True,
        "results": [{"quote": "fabricated"}], "semantic_pass": False,
    }
    fabricated = store.verify_fallback_claim(fake_claim, fabricated_receipt)
    assert fabricated["decision"] == "DENY"
    assert fabricated["error_code"] == "UNVERIFIED_FALLBACK_CLAIM"

    def offline_retriever(*_args, **_kwargs):
        raise ConnectionError("offline")

    real_fallback = store.retrieve(
        "ORIGINAL RAW CONTENT", principal="user:alice",
        groups=["private"], online_retriever=offline_retriever,
        allow_fallback=True,
    )
    assert real_fallback["decision"] == "ALLOW"
    assert real_fallback["route"] == "LOCAL_IN_PROCESS_FALLBACK"
    tampered = copy.deepcopy(real_fallback)
    tampered["results"] = []
    tampered_receipt = store.verify_fallback_claim(
        {"fallback_used": True, "route": "LOCAL_IN_PROCESS_FALLBACK"}, tampered
    )
    assert tampered_receipt["decision"] == "DENY"
    assert tampered_receipt["error_code"] == "UNVERIFIED_FALLBACK_CLAIM"

    no_fallback = store.retrieve(
        "ORIGINAL RAW CONTENT", principal="user:alice",
        groups=["private"], online_retriever=offline_retriever,
        allow_fallback=False,
    )
    assert no_fallback["decision"] == "DENY"
    assert no_fallback["error_code"] == "ONLINE_RETRIEVER_FAILED_NO_FALLBACK"
    assert no_fallback["fallback_used"] is False
    assert no_fallback["results"] == []
    assert no_fallback["semantic_pass"] is False


def test_req_128_negative_wiki_content_cannot_be_marked_raw_by_digest() -> None:
    store = kv.KnowledgeStore("negative-req128-digest")
    added = store.add_raw(
        "kb:r", "real raw", locator="kb://r:1-1", version="1.0.0",
        acl=["*"], consumer="aes.knowledge_v1",
        sha256=kv.sha256_text("real raw"),
    )
    assert added["decision"] == "ALLOW"
    forged_digest = store.add_raw(
        "kb:r2", "wiki summary", locator="kb://r2:1-1", version="1.0.0",
        acl=["*"], consumer="aes.knowledge_v1",
        sha256=kv.sha256_text("real raw"),
    )
    assert forged_digest["decision"] == "DENY"
    assert forged_digest["error_code"] == "RAW_DIGEST_MISMATCH"
