"""REQ-AES-111 negative (AC-AES-187): SBB second registry / stale / no grant."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

AES_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = AES_ROOT.parent
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import sbb_v1  # noqa: E402

AS_OF = "2026-12-23T00:00:00Z"
EVID = AES_ROOT / "evidence" / "v1" / "sbb"


def _fixtures():
    registry = json.loads(
        (EVID / "SBB-DECISION-REGISTRY.v1.json").read_text(encoding="utf-8"))
    record = registry["decisions"][0]
    receipts = {}
    for name in (
        "SBB-RCPT-COMPILER-PACK03.json",
        "SBB-RCPT-COMPILER-PACK04.json",
        "SBB-RCPT-FDE-TRC.json",
    ):
        r = json.loads(
            (EVID / "consumer-receipts" / name).read_text(encoding="utf-8"))
        receipts[r["consumer"]] = r
    grant = json.loads(
        (EVID / "grants" / "GRANT-V1-TRC-TEST-ENV-ONLY.json").read_text(encoding="utf-8"))
    return registry, record, receipts, grant


def _has(errors, prefix):
    return any(e == prefix or e.startswith(prefix) for e in errors)


def test_req_111_negative(tmp_path):
    registry, record, receipts, grant = _fixtures()
    p3, p4, trc = receipts["PACK03"], receipts["PACK04"], receipts["FDE_TRC"]

    # 1. second SBB registry rejected (collection + directory discovery).
    assert "SBB_SECOND_REGISTRY" in sbb_v1.validate_registry_collection(
        [registry, copy.deepcopy(registry)])
    for sub in ("a", "b"):
        target = tmp_path / sub / "registry.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8")
    assert "SBB_SECOND_REGISTRY" in sbb_v1.validate_registry_directory(
        tmp_path, now=AS_OF)

    # 2. same concept with two different digests/selections rejected.
    dup = copy.deepcopy(record)
    dup["decision_id"] = "DSBB-V1-112"
    dup["decision"] = "REUSE_AS_IS"
    dup = sbb_v1.seal_record(dup)
    reg_conflict = copy.deepcopy(registry)
    reg_conflict["decisions"].append(dup)
    errors = sbb_v1.validate_registry(reg_conflict, now=AS_OF, root=REPO_ROOT)
    assert "SBB_CONCEPT_CONFLICT:OUT-REQ-AES-111" in errors

    same_id = copy.deepcopy(record)
    same_id["fit_gap"] = "different content with the same decision id"
    same_id = sbb_v1.seal_record(same_id)
    reg_dup_id = copy.deepcopy(registry)
    reg_dup_id["decisions"].append(same_id)
    errors = sbb_v1.validate_registry(reg_dup_id, now=AS_OF, root=REPO_ROOT)
    assert "SBB_DECISION_ID_DUPLICATE:DSBB-V1-111" in errors

    # 3. missing consumer receipt (FDE TRC or Compiler pack).
    assert "SBB_CONSUMER_RECEIPT_MISSING:FDE_TRC" in sbb_v1.verify_dual_consumption(
        record, [p3, p4], now=AS_OF, root=REPO_ROOT)
    assert "SBB_CONSUMER_RECEIPT_MISSING:PACK03" in sbb_v1.verify_dual_consumption(
        record, [p4, trc], now=AS_OF, root=REPO_ROOT)
    assert "SBB_CONSUMER_RECEIPT_MISSING:PACK04" in sbb_v1.verify_dual_consumption(
        record, [p3, trc], now=AS_OF, root=REPO_ROOT)

    # 4. digest mismatch / tampered record digest.
    bad_p4 = copy.deepcopy(p4)
    bad_p4["output_digest"] = "0" * 64
    errors = sbb_v1.verify_dual_consumption(
        record, [p3, bad_p4, trc], now=AS_OF, root=REPO_ROOT)
    assert "SBB_CONSUMER_DIGEST_MISMATCH:PACK04" in errors
    assert "SBB_DUAL_CONSUMER_DIGEST_MISMATCH" in errors
    tampered = copy.deepcopy(record)
    tampered["fit_gap"] = "tampered after digest"
    assert "SBB_DIGEST_MISMATCH" in sbb_v1.validate_decision(
        tampered, now=AS_OF, root=REPO_ROOT)

    # 5. install without grant / install action not granted.
    assert "SBB_INSTALL_WITHOUT_GRANT" in sbb_v1.validate_trc_install(
        record, grant=None, receipt=trc, now=AS_OF, root=REPO_ROOT)
    assert "SBB_INSTALL_WITHOUT_GRANT" in sbb_v1.validate_install_grant(record, None)
    wanting_install = copy.deepcopy(trc)
    wanting_install["installed"] = True
    errors = sbb_v1.validate_trc_install(
        record, grant=grant, receipt=wanting_install, now=AS_OF, root=REPO_ROOT)
    assert "SBB_INSTALL_WITHOUT_GRANT:ACTION_NOT_GRANTED" in errors
    errors = sbb_v1.validate_trc_install(
        record, grant=None, receipt=wanting_install, now=AS_OF, root=REPO_ROOT)
    assert "SBB_INSTALL_WITHOUT_GRANT" in errors

    # 6. stale decision (expiry) + freshness max age + reuse validity false.
    errors = sbb_v1.verify_dual_consumption(
        record, [p3, p4, trc], now="2026-12-31T00:00:00Z", root=REPO_ROOT)
    assert "SBB_STALE_DECISION:EXPIRED" in errors
    old_fresh = copy.deepcopy(record)
    old_fresh["freshness"]["max_age_days"] = 1
    old_fresh = sbb_v1.seal_record(old_fresh)
    assert "SBB_STALE_DECISION:FRESHNESS_MAX_AGE" in sbb_v1.validate_decision(
        old_fresh, now="2026-12-25T00:00:00Z", root=REPO_ROOT)
    not_reusable = copy.deepcopy(record)
    not_reusable["reuse_validity"]["reusable"] = False
    not_reusable = sbb_v1.seal_record(not_reusable)
    assert "SBB_DECISION_NOT_REUSABLE" in sbb_v1.verify_dual_consumption(
        not_reusable, [p3, p4, trc], now=AS_OF, root=REPO_ROOT)
    bad_fresh = copy.deepcopy(record)
    bad_fresh["freshness"]["source_digest"] = "f" * 64
    bad_fresh = sbb_v1.seal_record(bad_fresh)
    assert "SBB_FRESHNESS_SOURCE_MISMATCH" in sbb_v1.validate_decision(
        bad_fresh, now=AS_OF)

    # 7. candidate name / fit_gap / why_or_reject required.
    for key, expected in (
        ("fit_gap", "SBB_CANDIDATE_FIT_GAP_MISSING:0"),
        ("why_or_reject", "SBB_CANDIDATE_WHY_REJECT_MISSING:0"),
        ("name", "SBB_CANDIDATE_FIELD_MISSING:0:name"),
        ("disposition", "SBB_CANDIDATE_FIELD_MISSING:0:disposition"),
    ):
        bad = copy.deepcopy(record)
        bad["candidates"][0].pop(key)
        bad = sbb_v1.seal_record(bad)
        errors = sbb_v1.validate_decision(bad, now=AS_OF)
        assert _has(errors, expected), (key, errors)
    bad = copy.deepcopy(record)
    bad["candidates"][0]["disposition"] = "MAGIC"
    bad = sbb_v1.seal_record(bad)
    assert _has(sbb_v1.validate_decision(bad, now=AS_OF),
                "SBB_CANDIDATE_DISPOSITION_INVALID:0:MAGIC")

    # 8. selection ladder order / missing selection / current stage.
    bad = copy.deepcopy(record)
    bad["selection_ladder"] = ["SELECTED", "NAMED"]
    bad = sbb_v1.seal_record(bad)
    errors = sbb_v1.validate_decision(bad, now=AS_OF)
    assert "SBB_LADDER_ORDER_INVALID" in errors
    assert "SBB_LADDER_START_INVALID" in errors
    bad = copy.deepcopy(record)
    bad["selection_ladder"] = ["NAMED", "QUALIFIED"]
    bad = sbb_v1.seal_record(bad)
    errors = sbb_v1.validate_decision(bad, now=AS_OF)
    assert "SBB_LADDER_SELECTION_MISSING" in errors
    assert "SBB_CURRENT_STAGE_NOT_IN_LADDER" in errors

    # 9. rollback missing + design record claiming install authority.
    no_rollback = copy.deepcopy(record)
    no_rollback.pop("rollback")
    no_rollback = sbb_v1.seal_record(no_rollback)
    assert "SBB_ROLLBACK_MISSING" in sbb_v1.validate_decision(no_rollback, now=AS_OF)
    claims_install = copy.deepcopy(record)
    claims_install["install_authorized"] = True
    claims_install = sbb_v1.seal_record(claims_install)
    assert "SBB_DESIGN_RECORD_CLAIMS_INSTALL" in sbb_v1.validate_decision(
        claims_install, now=AS_OF)

    # 10. synthetic receipt overclaim / host authenticity overclaim / pending.
    overclaim = copy.deepcopy(trc)
    overclaim["claim_ceiling"] = "HOST_ATTESTED"
    errors = sbb_v1.validate_consumer_receipt(overclaim, record, now=AS_OF)
    assert "SBB_CLAIM_CEILING_INVALID:FDE_TRC" in errors
    host_claim = copy.deepcopy(p3)
    host_claim["host_authenticity_verified"] = True
    assert "SBB_HOST_AUTHENTICITY_OVERCLAIM:PACK03" in \
        sbb_v1.validate_consumer_receipt(host_claim, record, now=AS_OF)
    pending = copy.deepcopy(p4)
    pending["pending"] = True
    errors = sbb_v1.verify_dual_consumption(
        record, [p3, pending, trc], now=AS_OF, root=REPO_ROOT)
    assert "SBB_CONSUMER_RECEIPT_PENDING:PACK04" in errors

    # 11. grant mismatches and expiry.
    bad_grant = copy.deepcopy(grant)
    bad_grant["decision_id"] = "DSBB-V1-999"
    assert "SBB_GRANT_DECISION_MISMATCH" in sbb_v1.validate_install_grant(
        record, bad_grant, now=AS_OF)
    bad_grant = copy.deepcopy(grant)
    bad_grant["output_digest"] = "0" * 64
    assert "SBB_GRANT_DIGEST_MISMATCH" in sbb_v1.validate_install_grant(
        record, bad_grant, now=AS_OF)
    assert "SBB_GRANT_EXPIRED" in sbb_v1.validate_install_grant(
        record, grant, now="2026-12-31T00:00:00Z")

    # 12. consumer phase / stage mismatch.
    wrong_stage = copy.deepcopy(p3)
    wrong_stage["consumer_stage"] = "EXECUTE_TRC"
    assert "SBB_CONSUMER_STAGE_MISMATCH:PACK03" in \
        sbb_v1.validate_consumer_receipt(wrong_stage, record, now=AS_OF)
    wrong_id = copy.deepcopy(p3)
    wrong_id["decision_id"] = "DSBB-V1-999"
    assert "SBB_CONSUMER_DECISION_MISMATCH:PACK03" in \
        sbb_v1.validate_consumer_receipt(wrong_id, record, now=AS_OF)

    # Generated negative artifact is complete and all passed.
    neg = json.loads((EVID / "negative-results.json").read_text(encoding="utf-8"))
    assert neg["all_rejected"] is True
    assert neg["case_count"] == neg["passed_count"]
