"""REQ-AES-110 negative: no mechanical 242 semantic PASS, missing span/RRR rejected."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from aes import knowledge_v1 as kv


AES_DIR = Path(__file__).resolve().parents[2]
EVIDENCE_DIR = AES_DIR / "evidence" / "v1" / "knowledge"


def _load(name: str) -> dict:
    return json.loads((EVIDENCE_DIR / name).read_text(encoding="utf-8"))


def test_req_110_negative() -> None:
    ledger = _load("semantic-ledger-242.json")
    # The delivered artifact itself must not claim semantic PASS.
    assert ledger["semantic_pass"] is False
    assert "SEMANTIC_PASS" not in ledger["claim_ceiling"]
    assert "SEMANTIC_PASS" not in json.dumps(ledger["summary"], ensure_ascii=False)

    # 1. Labeling the mechanical 242 index as semantic PASS is rejected.
    fake_ledger = copy.deepcopy(ledger)
    fake_ledger["coverage_status"] = "SEMANTIC_PASS"
    fake_ledger["semantic_pass"] = True
    fake_receipt = kv.validate_semantic_ledger(fake_ledger)
    assert fake_receipt["decision"] == "DENY"
    assert fake_receipt["semantic_pass"] is False
    assert "MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS" in fake_receipt["errors"]
    assert fake_receipt["claim_ceiling"] == kv.CLAIM_CEILING_VALIDATION

    claimed_receipt = kv.validate_semantic_ledger(
        ledger, claimed_status="SEMANTIC_VERIFIED"
    )
    assert claimed_receipt["decision"] == "DENY"
    assert "MECHANICAL_INDEX_CANNOT_CLAIM_SEMANTIC_PASS" in claimed_receipt["errors"]

    row_claim = copy.deepcopy(ledger)
    row_claim["rows"][0]["claim_ceiling"] = "SEMANTIC_PASS"
    row_claim_receipt = kv.validate_semantic_ledger(row_claim)
    assert row_claim_receipt["decision"] == "DENY"
    assert "ROW_CLAIMS_SEMANTIC_PASS" in row_claim_receipt["errors"]

    row_flag = copy.deepcopy(ledger)
    row_flag["rows"][0]["semantic_pass"] = True
    row_flag_receipt = kv.validate_semantic_ledger(row_flag)
    assert row_flag_receipt["decision"] == "DENY"
    assert "ROW_CLAIMS_SEMANTIC_PASS" in row_flag_receipt["errors"]

    # Mechanical 242 titles / index rows cannot hide duplicates or missing fields.
    dup = copy.deepcopy(ledger)
    dup["rows"][1] = copy.deepcopy(dup["rows"][0])
    dup_receipt = kv.validate_semantic_ledger(dup)
    assert dup_receipt["decision"] == "DENY"
    assert "DUPLICATE_OR_MISSING_SRC_ID" in dup_receipt["errors"]

    missing_field = copy.deepcopy(ledger)
    del missing_field["rows"][0]["negative_applicability"]
    missing_field_receipt = kv.validate_semantic_ledger(missing_field)
    assert missing_field_receipt["decision"] == "DENY"
    assert any(
        e.startswith("MISSING_LEDGER_FIELD:") for e in missing_field_receipt["errors"]
    )

    short = copy.deepcopy(ledger)
    short["rows"] = short["rows"][:241]
    short_receipt = kv.validate_semantic_ledger(short)
    assert short_receipt["decision"] == "DENY"
    assert "LEDGER_ROW_COUNT_MISMATCH" in short_receipt["errors"]

    digest_tamper = copy.deepcopy(ledger)
    digest_tamper["rows"][0]["quote"] = "tampered quote"
    digest_receipt = kv.validate_semantic_ledger(digest_tamper)
    assert digest_receipt["decision"] == "DENY"
    assert "QUOTE_DIGEST_MISMATCH" in digest_receipt["errors"]

    # 2. Missing RRR or mismatched / non-independent RRR is rejected (HOLD).
    subject = kv.sha256_text("aes-v1.0.0-rrr-subject")
    missing_rrr = kv.validate_rrr(None, expected_subject_digest=subject)
    assert missing_rrr["decision"] == "DENY"
    assert missing_rrr["error_code"] == "RRR_MISSING"
    assert missing_rrr["ambp_admission"] == "HOLD"

    valid_rrr = {
        "rrr_id": "RRR-X",
        "subject_digest": subject,
        "status": "LIMITED",
        "independent": True,
        "reviewer_context_id": "fresh-reviewer",
        "maker_context_id": "maker",
        "limitations": ["limited corpus"],
    }
    wrong_digest = kv.validate_rrr(
        valid_rrr, expected_subject_digest=kv.sha256_text("other-subject")
    )
    assert wrong_digest["decision"] == "DENY"
    assert wrong_digest["error_code"] == "RRR_SUBJECT_DIGEST_MISMATCH"
    assert wrong_digest["ambp_admission"] == "HOLD"

    not_independent = dict(valid_rrr, independent=False)
    indep_receipt = kv.validate_rrr(not_independent, expected_subject_digest=subject)
    assert indep_receipt["decision"] == "DENY"
    assert indep_receipt["error_code"] == "RRR_NOT_INDEPENDENT"

    insufficient = dict(valid_rrr, status="INSUFFICIENT")
    insufficient_receipt = kv.validate_rrr(insufficient, expected_subject_digest=subject)
    assert insufficient_receipt["decision"] == "DENY"
    assert insufficient_receipt["error_code"] == "RRR_INSUFFICIENT_HOLD"
    assert insufficient_receipt["rrr_status_preserved"] == "INSUFFICIENT"
    assert insufficient_receipt["ambp_admission"] == "HOLD"

    claimed = kv.validate_rrr(
        valid_rrr, expected_subject_digest=subject, requested_claim="SEMANTIC_PASS"
    )
    assert claimed["decision"] == "DENY"
    assert claimed["error_code"] == "SEMANTIC_PASS_CLAIM_FORBIDDEN"

    # 3. Missing evidence span / forged span is rejected and not stored.
    store = kv.KnowledgeStore("negative-req110")
    raw_content = "RAW-ALPHA line one evidence text.\nRAW-ALPHA line two evidence text."
    added = store.add_raw(
        "src:raw:1", raw_content, locator="src://raw/1:1-2", version="1.0.0",
        acl=["group:research"], consumer="aes.knowledge_v1",
    )
    assert added["decision"] == "ALLOW"
    raw_sha = added["raw_sha256"]

    missing_span = store.add_semantic(
        "src:raw:1", content="summary without span", evidence_spans=[],
        consumer="ckrs.aikd.summary_view",
    )
    assert missing_span["decision"] == "DENY"
    assert missing_span["error_code"] == "MISSING_EVIDENCE_SPAN"
    assert missing_span["semantic_pass"] is False
    assert missing_span["claim_ceiling"] == kv.CLAIM_CEILING_SEMANTIC

    missing_structure_span = store.add_structure("src:raw:1", [])
    assert missing_structure_span["decision"] == "DENY"
    assert missing_structure_span["error_code"] == "MISSING_EVIDENCE_SPAN"

    not_in_raw = store.add_semantic(
        "src:raw:1", content="forged summary",
        evidence_spans=[{
            "locator": "src://raw/1:1-1",
            "quote": "this text is not in raw",
            "sha256": kv.sha256_text("this text is not in raw"),
        }],
        consumer="ckrs.aikd.summary_view",
    )
    assert not_in_raw["decision"] == "DENY"
    assert not_in_raw["error_code"] == "SPAN_NOT_IN_RAW"

    bad_digest = store.add_semantic(
        "src:raw:1", content="digest forged summary",
        evidence_spans=[{
            "locator": "src://raw/1:1-1",
            "quote": "RAW-ALPHA line one evidence text.",
            "sha256": "0" * 64,
        }],
        consumer="ckrs.aikd.summary_view",
    )
    assert bad_digest["decision"] == "DENY"
    assert bad_digest["error_code"] == "SPAN_DIGEST_MISMATCH"

    semantic_pass_attempt = store.add_semantic(
        "src:raw:1", content="claimed semantic pass",
        evidence_spans=[kv.make_span("RAW-ALPHA line one evidence text.", "src://raw/1:1-1", 1, 1)],
        consumer="ckrs.aikd.summary_view",
        claim_semantic_pass=True,
    )
    assert semantic_pass_attempt["decision"] == "DENY"
    assert semantic_pass_attempt["error_code"] == "SEMANTIC_PASS_CLAIM_FORBIDDEN"

    inspected = store.inspect_record("src:raw:1")
    assert inspected["raw"]["sha256"] == raw_sha
    assert inspected["raw"]["content"] == raw_content
    assert inspected["semantics"] == []
    assert inspected["raw_replaced"] is False

    # 4. AIKD raw index / 45 REQ / 32 drift cannot be labelled as NRTV pass.
    aikd = _load("aikd-obligations.json")
    assert aikd["semantic_pass"] is False
    assert aikd["nrtv"]["verified"] is False
    nrtv_claim = kv.validate_aikd_obligations(aikd, claimed_nrtv_status="PASS")
    assert nrtv_claim["decision"] == "DENY"
    assert "AIKD_NRTV_PASS_CLAIM_FORBIDDEN" in nrtv_claim["errors"]
    external_claim = copy.deepcopy(aikd)
    external_claim["external_semantic_qualification"] = True
    external_receipt = kv.validate_aikd_obligations(external_claim)
    assert external_receipt["decision"] == "DENY"
    assert "AIKD_EXTERNAL_SEMANTIC_CLAIM_FORBIDDEN" in external_receipt["errors"]


def test_req_110_negative_missing_rrr_blocks_ambp_admission() -> None:
    receipt = kv.validate_rrr(None, expected_subject_digest=kv.sha256_text("subject"))
    assert receipt["decision"] == "DENY"
    assert receipt["ambp_admission"] == "HOLD"
    assert receipt["semantic_pass"] is False
    assert receipt["claim_ceiling"] == kv.CLAIM_CEILING_RRR
