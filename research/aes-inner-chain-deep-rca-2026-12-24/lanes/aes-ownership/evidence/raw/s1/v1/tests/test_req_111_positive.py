"""REQ-AES-111 positive (AC-AES-186): shared SBB decision dual-consumer."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

AES_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = AES_ROOT.parent
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import full_scope, sbb_v1  # noqa: E402

AS_OF = "2026-12-23T00:00:00Z"
EVID = AES_ROOT / "evidence" / "v1" / "sbb"


def _load_receipts():
    out = []
    for name in (
        "SBB-RCPT-COMPILER-PACK03.json",
        "SBB-RCPT-COMPILER-PACK04.json",
        "SBB-RCPT-FDE-TRC.json",
    ):
        path = EVID / "consumer-receipts" / name
        assert path.is_file(), f"missing consumer receipt {path}"
        out.append(json.loads(path.read_text(encoding="utf-8")))
    return out


def test_req_111_positive():
    reg_path = EVID / "SBB-DECISION-REGISTRY.v1.json"
    assert reg_path.is_file()
    registry = sbb_v1.load_registry(reg_path)

    # One shared decision-record registry.
    assert registry["kind"] == sbb_v1.REGISTRY_KIND
    assert registry["registry_id"] == sbb_v1.REGISTRY_ID
    assert sbb_v1.validate_registry_collection([registry]) == []
    assert sbb_v1.validate_registry(registry, now=AS_OF, root=REPO_ROOT) == []
    assert len(registry["decisions"]) == 1
    record = registry["decisions"][0]

    # decision_id / output_digest / reuse validity / freshness / expiry.
    assert record["decision_id"] == "DSBB-V1-111"
    assert record["kind"] == sbb_v1.DECISION_KIND
    assert record["schema_version"] == 1
    assert record["output_digest"] == sbb_v1.digest_without(record, "output_digest")
    assert sbb_v1.validate_decision(
        record, now=AS_OF, root=REPO_ROOT, registry=registry) == []

    reuse = record["reuse_validity"]
    assert reuse["reusable"] is True
    assert reuse["scope"] and all(s.startswith("REQ-AES-") for s in reuse["scope"])
    assert reuse["source_version"] == "AMBP-2026.12.23-r14"
    assert reuse["revalidate_on"]
    assert sbb_v1.parse_dt(reuse["valid_from"]) < sbb_v1.parse_dt(reuse["expires_at"])
    assert record["expires_at"] == reuse["expires_at"]
    assert record["freshness"]["source_digest"] == sbb_v1.source_fingerprint(record)
    assert record["freshness"]["max_age_days"] == 7

    # Selection ladder.
    assert record["selection_ladder"] == [
        "NAMED", "SELECTED", "QUALIFIED", "ACTIVE", "CONSUMED"]
    assert record["current_stage"] == "SELECTED"
    assert record["current_stage"] in record["selection_ladder"]

    # Candidate name + disposition + fit_gap + why_or_reject for every candidate.
    candidates = record["candidates"]
    assert len(candidates) >= 2
    for cand in candidates:
        assert isinstance(cand["name"], str) and cand["name"].strip()
        assert cand["disposition"] in sbb_v1.CANDIDATE_DISPOSITIONS
        assert cand["fit_gap"].strip()
        assert cand["why_or_reject"].strip()
    dispositions = [c["disposition"] for c in candidates]
    assert record["decision"] == "REUSE_WITH_ADAPTER"
    assert dispositions.count("REUSE_WITH_ADAPTER") == 1
    assert "REJECT" in dispositions

    # Owner / consumer / rollback.
    assert record["owner"] == "Main"
    assert set(record["consumers"]) == {"PACK03", "PACK04", "FDE_TRC"}
    assert record["consumer_phase"] == "DESIGN_COMPILE"
    assert record["rollback"].strip()
    assert record["install_authorized"] is False

    # Legacy r12 SBB validator accepts the same record (additive compatibility).
    assert full_scope.validate_sbb_decision(
        record, tasks={record["consumer_task_id"]: True}, root=REPO_ROOT) == []

    # Same decision_id + output_digest consumed by PACK03, PACK04 and FDE TRC.
    receipts = _load_receipts()
    for receipt in receipts:
        assert receipt["kind"] == sbb_v1.RECEIPT_KIND
        assert receipt["decision_id"] == record["decision_id"]
        assert receipt["output_digest"] == record["output_digest"]
        assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
        assert receipt["host_authenticity_verified"] is False
    by_consumer = {r["consumer"]: r for r in receipts}
    assert set(by_consumer) == {"PACK03", "PACK04", "FDE_TRC"}
    assert by_consumer["PACK03"]["consumer_stage"] == "DESIGN_COMPILE"
    assert by_consumer["PACK04"]["consumer_stage"] == "DESIGN_COMPILE"
    assert by_consumer["FDE_TRC"]["consumer_stage"] == "EXECUTE_TRC"
    assert sbb_v1.verify_dual_consumption(
        record, receipts, now=AS_OF, root=REPO_ROOT) == []

    # Compiler receipts bind real r14 bundle packs (PACK03 / PACK04).
    for consumer, pack_name in (
        ("PACK03", "03-architecture-contracts.md"),
        ("PACK04", "04-implementation-verification.md"),
    ):
        receipt = by_consumer[consumer]
        pack = REPO_ROOT / receipt["pack_ref"]
        assert pack.is_file() and pack.name == pack_name
        assert receipt["pack_sha256"] == hashlib.sha256(pack.read_bytes()).hexdigest()
        assert receipt["synthetic"] is False

    # TRC receipt is synthetic-but-valid local TEST_ENV_ONLY, no install.
    trc = by_consumer["FDE_TRC"]
    assert trc["synthetic"] is True
    assert trc["receipt_origin"] == "SYNTHETIC_LOCAL_TEST_ENV_ONLY"
    assert trc["claim_ceiling"] == "TEST_ENV_ONLY"
    assert trc["installed"] is False
    assert trc["install_attempted"] is False
    assert "TEST_ENV_ONLY" in trc["effect"]
    assert "Synthetic local TRC consumer receipt" in trc["effect"]
    assert "no host install" in trc["effect"]

    # Grant-bound TRC consumer gate; no installation is authorized/performed.
    grant_path = EVID / "grants" / "GRANT-V1-TRC-TEST-ENV-ONLY.json"
    assert grant_path.is_file()
    grant = json.loads(grant_path.read_text(encoding="utf-8"))
    assert grant["kind"] == sbb_v1.GRANT_KIND
    assert grant["decision_id"] == record["decision_id"]
    assert grant["output_digest"] == record["output_digest"]
    assert "INSTALL" not in grant["authorized_actions"]
    assert sbb_v1.validate_install_grant(record, grant, now=AS_OF) == []
    assert sbb_v1.validate_trc_install(
        record, grant=grant, receipt=trc, now=AS_OF, root=REPO_ROOT) == []

    # Generated dual-consumer readback artifact.
    readback = json.loads(
        (EVID / "dual-consumption-readback.json").read_text(encoding="utf-8"))
    assert readback["verified"] is True
    assert readback["errors"] == []
    assert readback["decision_id"] == record["decision_id"]
    assert readback["output_digest"] == record["output_digest"]
    assert readback["same_decision_id"] is True
    assert readback["same_output_digest"] is True
    assert set(readback["compiler_consumers"]) == {"PACK03", "PACK04"}
    assert readback["fde_trc_consumer"] == "FDE_TRC"
    assert readback["trc_receipt_origin"] == "SYNTHETIC_LOCAL_TEST_ENV_ONLY"
    assert readback["claim_ceiling"] == "TEST_ENV_ONLY"
    assert readback["host_authenticity_verified"] is False

    # Generated negative-results artifact: all rejected.
    neg = json.loads((EVID / "negative-results.json").read_text(encoding="utf-8"))
    assert neg["all_rejected"] is True
    assert neg["case_count"] == neg["passed_count"]
    assert neg["case_count"] >= 10
