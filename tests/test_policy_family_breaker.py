"""WP-PP-07 family breaker, protected severity floor and settled-loop tests."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr

AES_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = AES_ROOT / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


def test_wp_wp_pp_07(policy):
    doc, digest = policy
    breaker = pr.FamilyBreaker(doc, digest)
    first = breaker.record("FAMILY-AUTH", True, mission_id="M-FB", finding_id="F-1", now=1.0)
    assert first["status"] == "OBSERVED_FIRST_BLOCKING"
    assert first["consecutive_blocking"] == 1
    assert first["patch_allowed"] is True
    assert first["escalation_action"] == "NONE"
    assert pr.verify_receipt_digest(first, kind="AES_FAMILY_BREAKER_RECEIPT_V1")
    second = breaker.record("FAMILY-AUTH", True, mission_id="M-FB", finding_id="F-2", now=2.0)
    assert second["status"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert second["escalation_action"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert second["consecutive_blocking"] == 2
    assert second["patch_allowed"] is False
    assert breaker.patch_allowed("FAMILY-AUTH", mission_id="M-FB") is False
    assert pr.verify_receipt_digest(second, kind="AES_FAMILY_BREAKER_RECEIPT_V1")

    # unrelated family is independent
    other = breaker.record("FAMILY-STYLE", True, mission_id="M-FB", finding_id="F-3", now=3.0)
    assert other["status"] == "OBSERVED_FIRST_BLOCKING"
    assert other["patch_allowed"] is True
    # non-blocking observation does not silently clear an escalated family
    nb = breaker.record("FAMILY-AUTH", False, mission_id="M-FB", finding_id="F-4", now=4.0)
    assert nb["patch_allowed"] is False
    assert nb["status"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"

    # clear only with valid regression receipt
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        breaker.clear("FAMILY-AUTH", None, mission_id="M-FB")
    assert exc.value.code == "FAMILY_CLEAR_REQUIRES_REGRESSION_RECEIPT"
    wrong = pr.FamilyBreaker.make_regression_receipt("FAMILY-OTHER", mission_id="M-FB")
    with pytest.raises(pr.PolicyRuntimeError):
        breaker.clear("FAMILY-AUTH", wrong, mission_id="M-FB")
    failed = pr.FamilyBreaker.make_regression_receipt("FAMILY-AUTH", mission_id="M-FB", replay_ok=False)
    with pytest.raises(pr.PolicyRuntimeError):
        breaker.clear("FAMILY-AUTH", failed, mission_id="M-FB")
    tampered = pr.FamilyBreaker.make_regression_receipt("FAMILY-AUTH", mission_id="M-FB")
    tampered["replay_ok"] = False
    with pytest.raises(pr.PolicyRuntimeError):
        breaker.clear("FAMILY-AUTH", tampered, mission_id="M-FB")
    good = pr.FamilyBreaker.make_regression_receipt("FAMILY-AUTH", mission_id="M-FB", cases_passed=3)
    cleared = breaker.clear("FAMILY-AUTH", good, mission_id="M-FB", now=5.0)
    assert cleared["status"] == "CLEARED_WITH_REGRESSION_RECEIPT"
    assert cleared["patch_allowed"] is True
    assert breaker.state("FAMILY-AUTH", mission_id="M-FB")["consecutive_blocking"] == 0
    # after clear, a first blocking is allowed again
    again = breaker.record("FAMILY-AUTH", True, mission_id="M-FB", finding_id="F-5", now=6.0)
    assert again["patch_allowed"] is True and again["consecutive_blocking"] == 1

    # protected severity floor refuses downgrade
    sev = pr.SeverityPolicy(doc, digest)
    protected = {"finding_id": "P-1", "class": "SECURITY", "severity": "HIGH"}
    rejected = sev.attempt_downgrade(protected, new_severity="STYLE", reason="looks cosmetic", now=7.0)
    assert rejected["verdict"] == "KEEP_BLOCKING"
    assert rejected["action"] == "REJECTED_PROTECTED_FLOOR"
    assert rejected["downgrade_allowed"] is False
    assert rejected["protected"] is True
    assert pr.verify_receipt_digest(rejected, kind="AES_SEVERITY_RECEIPT_V1")
    assert sev.advisory_records == []
    protected_by_sev = {"finding_id": "P-2", "class": "STYLE", "severity": "BLOCKING"}
    rejected2 = sev.attempt_downgrade(protected_by_sev, new_severity="ADVISORY", reason="noise")
    assert rejected2["verdict"] == "KEEP_BLOCKING"
    assert rejected2["downgrade_allowed"] is False
    # non-protected style finding may downgrade to advisory with full record
    style = {"finding_id": "S-1", "class": "STYLE", "severity": "MEDIUM"}
    allowed = sev.attempt_downgrade(style, new_severity="ADVISORY", reason="formatting only", now=8.0)
    assert allowed["verdict"] == "DOWNGRADED_ADVISORY"
    assert allowed["downgrade_allowed"] is True
    assert len(sev.advisory_records) == 1
    rec = sev.advisory_records[0]
    assert rec["policy_id"] == "aes-owner-policy-pack"
    assert rec["policy_version"] == "1.0.0"
    assert rec["policy_digest"] == digest
    assert rec["reason"] == "formatting only"
    assert allowed["advisory_record_digest"] == pe.digest_obj(rec)

    # fixed round cap is not the only stop signal
    detector = pr.SettledLoopDetector()
    o1 = detector.observe(1, "artifact-A", "REJECTED", loop_id="LOOP-1")
    assert o1["status"] == "CONTINUE" and o1["stop"] is False
    o2 = detector.observe(2, "artifact-A", "REJECTED", loop_id="LOOP-1")
    assert o2["status"] == "STOP_SETTLED_LOOP"
    assert o2["stop"] is True
    assert o2["fixed_round_cap_only"] is False
    assert pr.verify_receipt_digest(o2, kind="AES_SETTLED_LOOP_RECEIPT_V1")
    changed = detector.observe(3, "artifact-B", "REJECTED", loop_id="LOOP-2")
    assert changed["status"] == "CONTINUE"
    acc = detector.observe(2, "artifact-B", "ACCEPTED", loop_id="LOOP-2")
    assert acc["status"] == "STOP_ACCEPTED" and acc["stop"] is True


def test_ac_aes_424(policy):
    doc, digest = policy
    breaker = pr.FamilyBreaker(doc, digest)
    r1 = breaker.record("TEST-FAMILY", True, mission_id="M-424", finding_id="f1")
    r2 = breaker.record("TEST-FAMILY", True, mission_id="M-424", finding_id="f2")
    assert r1["patch_allowed"] is True
    assert r2["status"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert r2["escalation_action"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert r2["patch_allowed"] is False
    # unrelated family does not inherit count
    r_other = breaker.record("OTHER-FAMILY", True, mission_id="M-424", finding_id="f3")
    assert r_other["consecutive_blocking"] == 1
    assert r_other["patch_allowed"] is True
    # protected downgrade rejected
    sev = pr.SeverityPolicy(doc, digest)
    rej = sev.attempt_downgrade(
        {"finding_id": "sec-1", "class": "SECURITY", "severity": "CRITICAL"},
        new_severity="ADVISORY",
        reason="attempt",
    )
    assert rej["verdict"] == "KEEP_BLOCKING"
    assert rej["action"] == "REJECTED_PROTECTED_FLOOR"
    assert rej["downgrade_allowed"] is False
    assert sev.advisory_records == []
    # settled detector stops before fixed round cap (round 2 of 3)
    det = pr.SettledLoopDetector()
    assert det.observe(1, "same-artifact", "REJECTED")["stop"] is False
    early = det.observe(2, "same-artifact", "REJECTED")
    assert early["stop"] is True
    assert early["status"] == "STOP_SETTLED_LOOP"
    assert early["round_no"] == 2
    # family clear requires regression receipt
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        breaker.clear("TEST-FAMILY", {"kind": "FAKE"}, mission_id="M-424")
    assert exc.value.code == "FAMILY_CLEAR_REQUIRES_REGRESSION_RECEIPT"
    good = pr.FamilyBreaker.make_regression_receipt("TEST-FAMILY", mission_id="M-424", cases_passed=2)
    assert breaker.clear("TEST-FAMILY", good, mission_id="M-424")["patch_allowed"] is True


def test_breach_receipts_are_independent_and_deterministic(policy):
    doc, digest = policy
    a = pr.FamilyBreaker(doc, digest)
    b = pr.FamilyBreaker(doc, digest)
    for breaker in (a, b):
        breaker.record("F", True, mission_id="M", finding_id="1", now=0.0)
        breaker.record("F", True, mission_id="M", finding_id="2", now=0.0)
    assert a.events[1]["receipt_digest"] == b.events[1]["receipt_digest"]
    # malformed type fails closed
    with pytest.raises(pr.PolicyRuntimeError):
        a.record("F", "yes", mission_id="M")
    with pytest.raises(pr.PolicyRuntimeError):
        a.record("", True, mission_id="M")
