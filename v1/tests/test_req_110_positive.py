"""REQ-AES-110 positive: real 242-source ledger, AIKD obligations, RRR/EvidenceSpan."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aes import knowledge_v1 as kv


AES_DIR = Path(__file__).resolve().parents[2]
WORKSPACE = AES_DIR.parent
EVIDENCE_DIR = AES_DIR / "evidence" / "v1" / "knowledge"
SOURCE_TUTORIAL_DIR = WORKSPACE / "source" / "AI教程_1208"
AIKD_DIR = WORKSPACE / "source" / "歷史原始意圖／原意／討論／方案／報告／藍圖" / "AIKD"


def _load(name: str) -> dict:
    return json.loads((EVIDENCE_DIR / name).read_text(encoding="utf-8"))


def test_req_110_positive() -> None:
    ledger = _load("semantic-ledger-242.json")
    assert ledger["schema"] == "aes.knowledge.semantic_ledger.v1"
    assert ledger["coverage_status"] == "LIMITED"
    assert ledger["semantic_pass"] is False
    assert "NOT_SEMANTICALLY_ADJUDICATED" in ledger["claim_ceiling"]

    validation = kv.validate_semantic_ledger(ledger)
    assert validation["decision"] == "ALLOW"
    assert validation["semantic_pass"] is False
    assert validation["claim_ceiling"] == kv.CLAIM_CEILING_VALIDATION
    assert validation["preserved_coverage_status"] == "LIMITED"
    assert validation["preserved_limited"] is True
    assert validation["row_count"] == 242
    assert validation["unique_src_ids"] == 242

    rows = ledger["rows"]
    assert len(rows) == 242
    assert len({row["src_id"] for row in rows}) == 242
    assert {row["volume"] for row in rows} == {f"vol-{n:02d}" for n in range(1, 11)}
    assert set(ledger["summary"]["disposition_counts"]) == set(kv.ALLOWED_DISPOSITIONS)
    assert ledger["summary"]["rows_with_negative_applicability"] == 242
    assert ledger["summary"]["rows_with_evidence_span"] == 242
    assert ledger["summary"]["mechanical_index_only"] is True
    assert "semantic PASS" not in ledger["claim_ceiling"]

    volume_cache: dict[str, tuple[str, str]] = {}
    for row in rows:
        for field in kv.LEDGER_REQUIRED_FIELDS:
            assert isinstance(row[field], str) and row[field].strip(), (
                row["src_id"], field
            )
        assert row["disposition"] in kv.ALLOWED_DISPOSITIONS
        assert row["semantic_pass"] is False
        assert row["acl"] == ["public:research"]
        assert row["version"]
        assert row["retrieval_route"]
        assert row["consumer"]
        assert "SEMANTIC_PASS" not in row["claim_ceiling"]
        assert row["claim_ceiling"]
        assert row["locator"].startswith(row["volume"] + ":")
        start_s, end_s = row["locator"].split(":")[1].split("-")
        assert int(start_s) <= int(end_s)
        assert row["sha256"] == kv.sha256_text(row["quote"])
        assert row["evidence_span"]["locator"] == row["locator"]
        assert row["evidence_span"]["quote"] == row["quote"]
        assert row["evidence_span"]["sha256"] == row["sha256"]
        assert len(row["negative_applicability"].strip()) > 0
        assert row["quote_origin"] == "raw_source"
        if row["volume"] not in volume_cache:
            source_path = SOURCE_TUTORIAL_DIR / row["source_file"]
            raw_bytes = source_path.read_bytes()
            volume_cache[row["volume"]] = (
                raw_bytes.decode("utf-8"),
                kv.sha256_text(raw_bytes.decode("utf-8")),
            )
        volume_text, volume_sha = volume_cache[row["volume"]]
        assert row["quote"] in volume_text
        assert row["volume_sha256"] == volume_sha
    assert any(r["classification_basis"] == "curated_extraction" for r in rows)
    assert any(r["classification_basis"] == "mechanical_inventory" for r in rows)
    assert any(r["disposition"] == "ADOPT_CANDIDATE" for r in rows)
    assert any(r["disposition"] == "REJECTED" for r in rows)
    assert any(r["disposition"] == "DEFER" for r in rows)
    assert any(r["disposition"] == "SUPPORT_ONLY" for r in rows)
    assert any(r["disposition"] == "NOT_APPLICABLE" for r in rows)
    assert len(ledger["limitations"]) >= 4

    aikd = _load("aikd-obligations.json")
    assert aikd["semantic_pass"] is False
    actual_zip_sha = hashlib.sha256((AIKD_DIR / "AIKD.zip").read_bytes()).hexdigest()
    assert aikd["raw_sha256"] == actual_zip_sha
    assert aikd["raw_archive"]["sha256"] == actual_zip_sha
    assert len(aikd["raw_archive"]["members"]) == 114
    assert sum(1 for m in aikd["raw_archive"]["members"] if not m["is_dir"]) == 100
    assert len(aikd["requirement_baseline"]["rows"]) == 45
    assert len({r["req_id"] for r in aikd["requirement_baseline"]["rows"]}) == 45
    assert len(aikd["drift_review"]["rows"]) == 32
    assert len({r["drift_id"] for r in aikd["drift_review"]["rows"]}) == 32
    assert all(r["disposition"] for r in aikd["requirement_baseline"]["rows"])
    assert all(r["disposition"] for r in aikd["drift_review"]["rows"])
    assert aikd["nrtv"]["verified"] is False
    assert aikd["external_semantic_qualification"] is False
    assert aikd["replacement_status"] == "NOT_ESTABLISHED"
    aikd_validation = kv.validate_aikd_obligations(aikd)
    assert aikd_validation["decision"] == "ALLOW"
    assert aikd_validation["nrtv_verified"] is False
    assert aikd_validation["external_semantic_qualification"] is False

    subject = kv.sha256_text("aes-v1.0.0-knowledge-research-subject")
    rrr = {
        "rrr_id": "RRR-AES-V1-KNOWLEDGE",
        "subject_digest": subject,
        "status": "LIMITED",
        "independent": True,
        "reviewer_context_id": "fresh-reviewer",
        "maker_context_id": "main-researcher",
        "limitations": [
            "242 SRC are ASR transcript sections, not 242 independent sources",
            "per-source semantic adjudication remains OPEN",
        ],
    }
    rrr_receipt = kv.validate_rrr(rrr, expected_subject_digest=subject)
    assert rrr_receipt["decision"] == "ALLOW"
    assert rrr_receipt["semantic_pass"] is False
    assert rrr_receipt["claim_ceiling"] == kv.CLAIM_CEILING_RRR
    assert rrr_receipt["rrr_status_preserved"] == "LIMITED"
    assert rrr_receipt["preserved_limited"] is True
    assert rrr_receipt["limitations"] == rrr["limitations"]
    retrieval = _load("retrieval-acl.json")
    assert retrieval["semantic_pass"] is False
    assert all(retrieval["assertions"].values())
    assert retrieval["allowed_case"]["decision"] == "ALLOW"
    assert retrieval["allowed_case"]["results"]
    assert retrieval["denied_case"]["results"] == []
    assert retrieval["access_denied_case"]["decision"] == "DENY"


def test_req_110_negative_findings_are_preserved() -> None:
    ledger = _load("semantic-ledger-242.json")
    assert all(row["negative_applicability"].strip() for row in ledger["rows"])
    aikd = _load("aikd-obligations.json")
    assert aikd["nrtv"]["status"] == "NOT_ESTABLISHED"
    assert aikd["nrtv"]["pass"] is False
    assert aikd["drift_review"]["rows"]
    assert all(r["disposition"].startswith("OPEN_") for r in aikd["requirement_baseline"]["rows"])
    assert all(r["disposition"].startswith("OPEN_") for r in aikd["drift_review"]["rows"])
