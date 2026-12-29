"""P1 seat-2 readiness + routine external-review shape (T11)."""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WS = REPO.parent
FLEET = WS / "fleet" / "seat2-claude-code"
EXT_REVIEW = REPO / "evidence" / "p1-pev3" / "EXTERNAL-REVIEW-DELTA.json"


def test_seat2_trial_receipt_and_six_items():
    receipt_p = FLEET / "receipts" / "TRIAL-RECEIPT.json"
    assert receipt_p.is_file()
    rec = json.loads(receipt_p.read_text(encoding="utf-8"))
    assert rec["overall_status"] == "SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN"
    results = {i["id"]: i["result"] for i in rec["items"]}
    for k in ("V1_TOOLCHAIN", "V2_GO_ENDPOINT_1214", "V3_CLAUDE_CONFIG",
              "V4_AES_MOUNT", "V6_ISOLATED_TRIAL"):
        assert results[k] == "PASS", (k, results[k])
    # Orca live apply honestly remains owner-blocked (static validation passes).
    assert results["V5_ORCA_PROFILE"] == "BLOCKED_OWNER_MUST_OPEN"
    # Mount receipt pins stable AES 1.1.2 and all four component hashes.
    mount = json.loads((FLEET / "receipts" / "MOUNT-RECEIPT.json").read_text(encoding="utf-8"))
    assert mount["overall_status"] == "STABLE_THIN_ADAPTER_MOUNT_VERIFIED"
    # Independent seat review verdict exists.
    verdict = json.loads((FLEET / "review" / "verdict.json").read_text(encoding="utf-8"))
    assert verdict.get("ok") is True
    assert (FLEET / "MANIFEST.sha256").is_file()


def test_external_review_delta_record_is_unsigned_cross_harness():
    assert EXT_REVIEW.is_file(), "external delta review record missing"
    doc = json.loads(EXT_REVIEW.read_text(encoding="utf-8"))
    assert doc["kind"] == "AES_P1_EXTERNAL_REVIEW_DELTA"
    assert doc["label"] == "未簽章外審/異 harness 複核"
    assert doc["signed"] is False
    assert doc["host_authenticity_verified"] is False
    assert doc["claim_ceiling"] == "TEST_ENV_ONLY"
    assert doc["reviewer"]["model"] == "deepseek-v4.1-flash"
    assert doc["verdict"]["decision"] in ("PASS", "REJECT")
    assert doc["subject_digest"]
    assert doc["raw_stdout_sha256"]
    assert doc["raw_stderr_sha256"]


def test_routine_review_pipeline_shape_documented():
    p = REPO / "AMBP" / "governance" / "EXTERNAL-REVIEW-PIPELINE-V3.md"
    txt = p.read_text(encoding="utf-8")
    for token in ("Orca", "未簽章外審/異 harness 複核", "AES-ReviewGate-Guardian",
                  "frozen on standby", "Thin signing", "TEST_ENV_ONLY"):
        assert token in txt
