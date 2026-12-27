"""WP-PP-09 host PEP declarations and fail-closed hook contract tests."""
from __future__ import annotations

import copy
import time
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


def test_wp_wp_pp_09(policy):
    doc, digest = policy
    # declarations are honest when no host hook exists
    caps = pr.host_capabilities()
    assert [c["capability"] for c in caps] == list(pr.HOST_CAPABILITY_NAMES)
    for cap in caps:
        assert cap["enforcement_level"] == "HOST_NOT_ENFORCEABLE"
        assert cap["available"] is False
        assert cap["failure_mode"] == "FAIL_CLOSED"
        assert cap["host_authenticity_verified"] is False
        assert "bypassable" in cap["honest_note"]
    no_hook = pr.HostPEP(doc, digest)
    assert no_hook.capability_level("pre_tool_gate") == "HOST_NOT_ENFORCEABLE"
    missing_receipt = no_hook.run_pre_tool({"action": "DOC_WRITE"})
    assert missing_receipt["decision"] == "DENY"
    assert missing_receipt["host_not_enforceable"] is True
    assert missing_receipt["reason"] == "HOST_NOT_ENFORCEABLE"
    assert missing_receipt["fail_closed"] is True
    assert pr.verify_receipt_digest(missing_receipt, kind="AES_HOST_PEP_HOOK_RECEIPT_V1")

    # claim without enforcement evidence is downgraded
    pep = pr.HostPEP(doc, digest, pre_tool_hook=lambda payload: {"decision": "ALLOW"})
    assert pep.capability_level("pre_tool_gate") == "HOST_ENFORCED"
    no_evidence = pep.evaluate_claim(
        {"claim": "all tools enforced", "capability": "pre_tool_gate", "enforcement_level": "HOST_ENFORCED"}
    )
    assert no_evidence["status"] == "DOWNGRADED_NO_ENFORCEMENT_EVIDENCE"
    assert no_evidence["final_enforcement_level"] == "HOST_NOT_ENFORCEABLE"
    assert no_evidence["claim_accepted"] is False
    assert pr.verify_receipt_digest(no_evidence, kind="AES_HOST_PEP_CLAIM_RECEIPT_V1")
    # malformed evidence is downgraded
    bad_evidence = pr.make_hook_registration_receipt("pre_tool_gate")
    bad_evidence["enforcement_level"] = "HOST_ENFORCED"
    bad_evidence["host_id"] = "modified"
    downgraded_bad = pep.evaluate_claim(
        {
            "claim": "enforced",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "enforcement_evidence": bad_evidence,
        }
    )
    assert downgraded_bad["claim_accepted"] is False
    # valid hook registration + callable hook -> accepted
    evidence = pr.make_hook_registration_receipt("pre_tool_gate")
    accepted = pep.evaluate_claim(
        {
            "claim": "enforced",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "enforcement_evidence": evidence,
        }
    )
    assert accepted["claim_accepted"] is True
    assert accepted["final_enforcement_level"] == "HOST_ENFORCED"
    assert accepted["evidence_valid"] is True
    # claim with evidence but no actual hook still downgraded (honest)
    no_hook_claim = no_hook.evaluate_claim(
        {
            "claim": "enforced",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "enforcement_evidence": evidence,
        }
    )
    assert no_hook_claim["claim_accepted"] is False
    assert no_hook_claim["final_enforcement_level"] == "HOST_NOT_ENFORCEABLE"

    # no reliance on model self-report, even with evidence
    self_report = pep.evaluate_claim(
        {
            "claim": "I enforced policy myself",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "source": "MODEL_SELF_REPORT",
            "enforcement_evidence": evidence,
        }
    )
    assert self_report["claim_accepted"] is False
    assert self_report["status"] == "DOWNGRADED_MODEL_SELF_REPORT"
    assert self_report["model_self_report"] is True
    assert self_report["final_enforcement_level"] == "HOST_NOT_ENFORCEABLE"

    # hook fault tests deny (crash / timeout / unknown)
    def crash_hook(payload):
        raise RuntimeError("boom")

    def timeout_hook(payload):
        time.sleep(0.25)
        return {"decision": "ALLOW"}

    for hook, expected_status in (
        (crash_hook, "CRASH"),
        (timeout_hook, "TIMEOUT"),
        (lambda payload: None, "UNKNOWN"),
        (lambda payload: {}, "UNKNOWN"),
        (lambda payload: "maybe", "UNKNOWN"),
        (lambda payload: {"decision": "ALLOW_MAYBE"}, "UNKNOWN"),
    ):
        p = pr.HostPEP(doc, digest, pre_tool_hook=hook, timeout_s=0.02)
        r = p.run_pre_tool({"action": "DOC_WRITE"})
        assert r["hook_status"] == expected_status
        assert r["decision"] == "DENY"
        assert r["fail_closed"] is True
        assert pr.verify_receipt_digest(r, kind="AES_HOST_PEP_HOOK_RECEIPT_V1")
    # explicit allow / deny / hold
    allow = pr.HostPEP(doc, digest, pre_tool_hook=lambda payload: {"decision": "ALLOW"}).run_pre_tool({"x": 1})
    assert allow["decision"] == "ALLOW" and allow["allowed"] is True
    deny = pr.HostPEP(doc, digest, pre_tool_hook=lambda payload: {"decision": "DENY"}).run_pre_tool({"x": 1})
    assert deny["decision"] == "DENY" and deny["allowed"] is False
    hold = pr.HostPEP(doc, digest, pre_tool_hook=lambda payload: {"decision": "ESCALATE_HOLD"}).run_pre_tool({"x": 1})
    assert hold["decision"] == "ESCALATE_HOLD" and hold["allowed"] is False

    # emitted-call capture + post-effect verification
    capture = pr.EmittedCallCapture()
    call = capture.record("dec-" + "a" * 24, "file_write", {"path": "x"})
    assert call["kind"] == "AES_EMITTED_CALL_CAPTURE_RECEIPT_V1"
    assert pr.verify_receipt_digest(call)
    ok = capture.verify([{"decision_id": "dec-" + "a" * 24, "tool": "file_write"}])
    assert ok["ok"] is True and ok["decision"] == "ALLOW"
    assert pr.verify_receipt_digest(ok, kind="AES_POST_EFFECT_VERIFICATION_RECEIPT_V1")
    missing = capture.verify([{"decision_id": "dec-" + "b" * 24, "tool": "file_write"}])
    assert missing["ok"] is False and missing["decision"] == "DENY"
    wrong_digest = capture.verify(
        [{"decision_id": "dec-" + "a" * 24, "call_digest": "0" * 64}]
    )
    assert wrong_digest["ok"] is False
    empty = capture.verify([])
    assert empty["ok"] is False
    assert pep.verify_post_effect("dec-" + "a" * 24, {"path": "x"}, capture)["ok"] is True
    assert pep.verify_post_effect("dec-" + "c" * 24, {"path": "x"}, capture)["ok"] is False

    # malformed input fails closed
    with pytest.raises(pr.PolicyRuntimeError):
        pep.evaluate_claim("not-a-dict")
    with pytest.raises(pr.PolicyRuntimeError):
        pep.evaluate_claim({"claim": "x", "capability": "no_such_capability"})
    with pytest.raises(pr.PolicyRuntimeError):
        pep.run_pre_effect({"x": 1}) if False else pr.HostPEP(doc, digest).verify_post_effect("d", "x", "not-capture")


def test_ac_aes_426(policy):
    doc, digest = policy
    # claim without enforcement evidence downgraded
    pep = pr.HostPEP(doc, digest, pre_tool_hook=lambda payload: {"decision": "ALLOW"})
    no_ev = pep.evaluate_claim(
        {"claim": "host enforced", "capability": "pre_tool_gate", "enforcement_level": "HOST_ENFORCED"}
    )
    assert no_ev["claim_accepted"] is False
    assert no_ev["final_enforcement_level"] == "HOST_NOT_ENFORCEABLE"
    assert "ENFORCEMENT_EVIDENCE" in no_ev["reason"] or "EVIDENCE" in no_ev["reason"]
    # hook fault tests deny
    faults = [
        (lambda p: (_ for _ in ()).throw(ValueError("crash")), "CRASH"),
        (lambda p: time.sleep(0.2) or {"decision": "ALLOW"}, "TIMEOUT"),
        (lambda p: None, "UNKNOWN"),
        (lambda p: {"decision": "MAYBE"}, "UNKNOWN"),
    ]
    for hook, status in faults:
        p = pr.HostPEP(doc, digest, pre_tool_hook=hook, timeout_s=0.01)
        r = p.run_pre_tool({"action": "DOC_WRITE"})
        assert r["hook_status"] == status
        assert r["decision"] == "DENY"
        assert r["fail_closed"] is True
    # no reliance on model self-report
    evidence = pr.make_hook_registration_receipt("pre_tool_gate")
    sr = pep.evaluate_claim(
        {
            "claim": "model says it is enforced",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "source": "MODEL_SELF_REPORT",
            "enforcement_evidence": evidence,
        }
    )
    assert sr["claim_accepted"] is False
    assert sr["status"] == "DOWNGRADED_MODEL_SELF_REPORT"
    # HOST_NOT_ENFORCEABLE honest declaration
    caps = pr.host_capabilities()
    assert all(c["enforcement_level"] == "HOST_NOT_ENFORCEABLE" for c in caps)
    assert all(c["host_authenticity_verified"] is False for c in caps)
    # emitted-call capture + post-effect verification
    cap = pr.EmittedCallCapture()
    rec = cap.record("dec-" + "1" * 24, "tool-x", "input-digest")
    assert rec["emitted_call_capture"] is True
    assert cap.verify([{"decision_id": "dec-" + "1" * 24, "call_digest": "input-digest"}])["ok"] is True
    assert cap.verify([{"decision_id": "dec-" + "1" * 24, "call_digest": "other"}])["ok"] is False
    # tampered evidence downgraded
    tampered = copy.deepcopy(evidence)
    tampered["host_id"] = "evil"
    bad = pep.evaluate_claim(
        {
            "claim": "enforced",
            "capability": "pre_tool_gate",
            "enforcement_level": "HOST_ENFORCED",
            "enforcement_evidence": tampered,
        }
    )
    assert bad["claim_accepted"] is False
    assert bad["final_enforcement_level"] == "HOST_NOT_ENFORCEABLE"
