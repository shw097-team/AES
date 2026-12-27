"""WP-PP-03 ticket/grant binding + verify_grant tri-state acceptance tests."""
from __future__ import annotations

import copy
import json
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


def _issue(doc, digest, facts, *, mission="M-GRANT", phase="TASK", now=0.0):
    ticket = pr.issue_ticket(
        doc,
        facts,
        policy_digest=digest,
        mission_id=mission,
        task_id="T-1",
        lane_id="L-1",
        step_id="step-0",
        seq=0,
    )
    grant = pr.issue_grant(ticket, policy=doc, policy_digest=digest, phase=phase, now=now)
    return ticket, grant


def test_wp_wp_pp_03(policy):
    doc, digest = policy
    facts = pe.make_facts(action_kind="RESEARCH_READ")
    ticket, grant = _issue(doc, digest, facts)
    assert ticket["kind"] == "AES_POLICY_TICKET_V1"
    assert ticket["decision_id"] == ticket["decision_receipt"]["decision_id"]
    assert pr.validate_ticket(ticket) == ticket
    assert grant["kind"] == "AES_POLICY_EXECUTION_GRANT_V1"
    assert grant["decision_id"] == ticket["decision_id"]
    assert grant["policy_pack_digest"] == digest
    assert grant["inputs_digest"] == pe.digest_obj(
        {
            "policy_pack_digest": digest,
            "facts_digest": ticket["input_digest"],
            "decision_id": ticket["decision_id"],
            "action_digest": grant["action_digest"],
        }
    )
    verify = pr.verify_grant(
        grant,
        policy=doc,
        policy_digest=digest,
        phase="TASK",
        mission_id="M-GRANT",
        task_id="T-1",
        lane_id="L-1",
        action_digest=grant["action_digest"],
        now=1.0,
    )
    assert verify["decision"] == "ALLOW"
    assert verify["ok"] is True
    assert pr.verify_receipt_digest(verify, kind="AES_POLICY_GRANT_VERIFICATION_V1")
    assert pr.GRANT_VERDICTS == ("ALLOW", "ESCALATE_HOLD", "DENY_FORBID")

    # tri-state: owner escalation -> ESCALATE_HOLD, forbid -> DENY_FORBID
    rel = pe.make_facts(
        action_kind="RELEASE_PUBLISH",
        reversibility="IRREVERSIBLE",
        externality="OUTBOUND_COMMITMENT",
    )
    _, g_esc = _issue(doc, digest, rel, mission="M-GRANT")
    assert pr.verify_grant(g_esc, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "ESCALATE_HOLD"
    _, g_forbid = _issue(doc, digest, pe.make_facts(action_kind="GIT_FORCE_PUSH"), mission="M-GRANT")
    assert pr.verify_grant(g_forbid, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "DENY_FORBID"

    # negative: stale policy_digest grant -> DENY
    stale = pr.verify_grant(grant, policy_digest="f" * 64, phase="TASK", now=1.0)
    assert stale["decision"] == "DENY_FORBID"
    assert "POLICY_DIGEST_STALE" in stale["reasons"]
    drifted = copy.deepcopy(doc)
    drifted["provenance"]["source_doc"] = "drifted"
    drift_verify = pr.verify_grant(grant, policy=drifted, phase="TASK", now=1.0)
    assert drift_verify["decision"] == "DENY_FORBID"
    assert "POLICY_DIGEST_STALE" in drift_verify["reasons"]

    # negative: ticket without decision_id -> reject
    no_id = copy.deepcopy(ticket)
    no_id.pop("decision_id")
    no_id["ticket_digest"] = pe.digest_obj({k: v for k, v in no_id.items() if k != "ticket_digest"})
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.validate_ticket(no_id)
    assert exc.value.code == "TICKET_DECISION_ID_REQUIRED"
    blank = copy.deepcopy(ticket)
    blank["decision_id"] = "  "
    blank["ticket_digest"] = pe.digest_obj({k: v for k, v in blank.items() if k != "ticket_digest"})
    with pytest.raises(pr.PolicyRuntimeError):
        pr.validate_ticket(blank)
    tampered_ticket = copy.deepcopy(ticket)
    tampered_ticket["verdict"] = "FORBID"
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.validate_ticket(tampered_ticket)
    assert exc.value.code == "TICKET_TAMPERED"
    with pytest.raises(pr.PolicyRuntimeError):
        pr.issue_grant(no_id, policy=doc, policy_digest=digest)

    # negative: grant without decision_id / tampered grant / missing receipt -> DENY
    for mutate, expected_reason in (
        (lambda g: g.__setitem__("decision_id", ""), "DECISION_ID_MISSING"),
        (lambda g: g.__setitem__("task_id", "OTHER"), None),
        (lambda g: g.__setitem__("state", "REVOKED"), "GRANT_NOT_ACTIVE"),
    ):
        bad = copy.deepcopy(grant)
        mutate(bad)
        bad["grant_digest"] = pe.digest_obj({k: v for k, v in bad.items() if k != "grant_digest"})
        res = pr.verify_grant(
            bad,
            policy=doc,
            policy_digest=digest,
            phase="TASK",
            task_id="T-1",
            lane_id="L-1",
            now=1.0,
        )
        assert res["decision"] == "DENY_FORBID"
        if expected_reason:
            assert expected_reason in res["reasons"]
    tampered = copy.deepcopy(grant)
    tampered["phase"] = "EFFECT"
    assert pr.verify_grant(tampered, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "DENY_FORBID"
    assert "GRANT_TAMPERED" in pr.verify_grant(tampered, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["reasons"]

    # expired grant
    _, short = _issue(doc, digest, facts, now=0.0)
    expired = pr.verify_grant(short, policy=doc, policy_digest=digest, phase="TASK", now=short["expires_at"] + 1)
    assert expired["decision"] == "DENY_FORBID"
    assert "GRANT_EXPIRED" in expired["reasons"]

    # wrong scope / action / phase
    assert "GRANT_SCOPE_MISMATCH" in pr.verify_grant(
        grant, policy=doc, policy_digest=digest, phase="TASK", mission_id="OTHER", now=1.0
    )["reasons"]
    assert "GRANT_ACTION_MISMATCH" in pr.verify_grant(
        grant, policy=doc, policy_digest=digest, phase="TASK", action_digest="b" * 64, now=1.0
    )["reasons"]
    assert "GRANT_PHASE_MISMATCH" in pr.verify_grant(
        grant, policy=doc, policy_digest=digest, phase="EFFECT", now=1.0
    )["reasons"]
    assert "GRANT_PHASE_INVALID" in pr.verify_grant(
        grant, policy=doc, policy_digest=digest, phase="NOPE", now=1.0
    )["reasons"]

    # obligations missing -> ESCALATE_HOLD
    hold = pr.verify_grant(
        grant,
        policy=doc,
        policy_digest=digest,
        phase="TASK",
        obligations_satisfied={},
        now=1.0,
    )
    assert hold["decision"] == "ESCALATE_HOLD"
    assert any("OBLIGATION_EVIDENCE_MISSING" in r for r in hold["reasons"])

    # ledger mismatch -> deny
    ledger = pr.PolicyDecisionLedger()
    try:
        missing = pr.verify_grant(grant, policy=doc, policy_digest=digest, phase="TASK", ledger=ledger, now=1.0)
        assert missing["decision"] == "DENY_FORBID"
        assert "DECISION_NOT_IN_LEDGER" in missing["reasons"]
        ledger.append(ticket["decision_receipt"])
        ok = pr.verify_grant(grant, policy=doc, policy_digest=digest, phase="TASK", ledger=ledger, now=1.0)
        assert ok["decision"] == "ALLOW"
    finally:
        ledger.close()

    # PA gate digest recomputation preserves fields and digest
    roundtrip = json.loads(json.dumps(grant))
    recompute = pr.pa_gate_recompute_receipt(roundtrip["decision_receipt"])
    assert recompute["match"] is True
    assert recompute["fields_preserved"] is True
    assert recompute["missing_fields"] == []
    assert recompute["recomputed_digest"] == ticket["decision_receipt"]["receipt_digest"]
    assert pe.verify_chain([roundtrip["decision_receipt"]], digest)["ok"] is True
    assert pr.verify_grant(roundtrip, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"] == "ALLOW"


def test_ac_aes_420(policy):
    doc, digest = policy
    ticket, grant = _issue(doc, digest, pe.make_facts(action_kind="RESEARCH_READ"), mission="M-420")
    # ticket without decision_id -> reject
    without = copy.deepcopy(ticket)
    without["decision_id"] = ""
    without["ticket_digest"] = pe.digest_obj({k: v for k, v in without.items() if k != "ticket_digest"})
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.validate_ticket(without)
    assert exc.value.code == "TICKET_DECISION_ID_REQUIRED"
    # stale policy_digest grant -> DENY
    stale = copy.deepcopy(grant)
    stale["policy_pack_digest"] = "0" * 64
    stale["grant_digest"] = pe.digest_obj({k: v for k, v in stale.items() if k != "grant_digest"})
    res = pr.verify_grant(stale, policy=doc, policy_digest=digest, phase="TASK", now=1.0)
    assert res["decision"] == "DENY_FORBID"
    assert "POLICY_DIGEST_STALE" in res["reasons"]
    # receipt fields survive PA gate digest recomputation
    receipt = grant["decision_receipt"]
    recomputed = pe.digest_obj({k: v for k, v in receipt.items() if k != "receipt_digest"})
    assert recomputed == receipt["receipt_digest"]
    assert set(receipt) == set(pe.RECEIPT_REQUIRED_FIELDS)
    assert pr.pa_gate_recompute_receipt(receipt)["match"] is True
    # malformed/tampered receipt fails closed
    bad_receipt = copy.deepcopy(receipt)
    bad_receipt["verdict"] = "FORBID"
    assert pr.verify_grant(
        {**grant, "decision_receipt": bad_receipt},
        policy=doc,
        policy_digest=digest,
        phase="TASK",
        now=1.0,
    )["decision"] == "DENY_FORBID"
    # ALLOW / ESCALATE_HOLD / DENY_FORBID all reachable through verify_grant
    states = set()
    for facts in (
        pe.make_facts(action_kind="RESEARCH_READ"),
        pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
        pe.make_facts(action_kind="SANDBOX_ESCAPE"),
    ):
        _, g = _issue(doc, digest, facts, mission="M-420")
        states.add(pr.verify_grant(g, policy=doc, policy_digest=digest, phase="TASK", now=1.0)["decision"])
    assert states == set(pr.GRANT_VERDICTS)
    # inputs_digest includes policy + facts digest
    assert grant["inputs_digest"] == pe.digest_obj(
        {
            "policy_pack_digest": digest,
            "facts_digest": receipt["input_digest"],
            "decision_id": receipt["decision_id"],
            "action_digest": grant["action_digest"],
        }
    )
    assert receipt["input_digest"] == pe.digest_obj(pe.make_facts(action_kind="RESEARCH_READ"))
