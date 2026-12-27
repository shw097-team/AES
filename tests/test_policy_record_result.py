"""WP-PP-05 record_result / verify_accept / closeout governance tests."""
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


def _append_chain(ledger, doc, digest, mission_id, factsets):
    out, prev = [], pe.GENESIS_HASH
    for i, facts in enumerate(factsets):
        receipt = pe.evaluate(
            doc,
            facts,
            policy_digest=digest,
            mission_id=mission_id,
            task_id="T-1",
            lane_id="L-1",
            step_id=f"step-{i}",
            seq=i,
            prev_receipt_hash=prev,
        )
        ledger.append(receipt)
        out.append(receipt)
        prev = receipt["receipt_digest"]
    return out


def _obligation_evidence(receipt):
    return {ob: True for ob in receipt["obligations"]}


def test_wp_wp_pp_05(policy):
    doc, digest = policy
    ledger = pr.PolicyDecisionLedger()
    try:
        receipts = _append_chain(
            ledger,
            doc,
            digest,
            "M-PP05",
            [
                pe.make_facts(action_kind="RESEARCH_READ"),
                pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
                pe.make_facts(action_kind="GIT_FORCE_PUSH"),
            ],
        )
        auto, owner_esc, forbid = receipts
        # happy path record_result with valid decision_id + obligations
        result = {
            "decision_id": auto["decision_id"],
            "result": "ok",
            "obligation_evidence": _obligation_evidence(auto),
        }
        result_receipt = pr.record_result(result, policy=doc, ledger=ledger)
        assert result_receipt["kind"] == "AES_POLICY_RESULT_RECEIPT_V1"
        assert result_receipt["recorded"] is True
        assert result_receipt["decision_id"] == auto["decision_id"]
        assert pr.verify_receipt_digest(result_receipt, kind="AES_POLICY_RESULT_RECEIPT_V1")
        # JSON string form accepted when valid
        json_result = json.dumps(
            {
                "decision_id": auto["decision_id"],
                "obligation_evidence": _obligation_evidence(auto),
            }
        )
        assert pr.record_result(json_result, policy=doc, ledger=ledger)["recorded"] is True
        # negative: pure JSON result without decision_id -> reject
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result(json.dumps({"ok": True}), policy=doc, ledger=ledger)
        assert exc.value.code == "RESULT_DECISION_ID_REQUIRED"
        with pytest.raises(pr.PolicyRuntimeError):
            pr.record_result({"ok": True}, policy=doc)
        # negative: missing decision receipt
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result({"decision_id": auto["decision_id"], "obligation_evidence": _obligation_evidence(auto)})
        assert exc.value.code == "RESULT_DECISION_RECEIPT_REQUIRED"
        # negative: tampered receipt
        bad = copy.deepcopy(auto)
        bad["verdict"] = "FORBID"
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result(
                {"decision_id": auto["decision_id"], "obligation_evidence": _obligation_evidence(auto)},
                decision_receipt=bad,
            )
        assert exc.value.code == "RESULT_DECISION_RECEIPT_INVALID"
        # negative: missing obligation evidence
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result({"decision_id": auto["decision_id"], "obligation_evidence": {}}, policy=doc, ledger=ledger)
        assert exc.value.code == "RESULT_OBLIGATION_EVIDENCE_MISSING"
        # negative: decision_id does not match receipt
        with pytest.raises(pr.PolicyRuntimeError):
            pr.record_result(
                {"decision_id": forbid["decision_id"], "obligation_evidence": _obligation_evidence(forbid)},
                decision_receipt=auto,
            )
        # claim without gate receipt -> FB-09
        claim = pe.evaluate(
            doc,
            pe.make_facts(action_kind="EMIT_CLAIM"),
            policy_digest=digest,
            mission_id="M-PP05",
        )
        assert claim["verdict"] == "FORBID"
        assert claim["rule_id"] == "FB-09-CLAIM-BEFORE-EVIDENCE"
        with_gate = pe.evaluate(
            doc,
            pe.make_facts(action_kind="EMIT_CLAIM", evidence={"gate_receipt": True}),
            policy_digest=digest,
            mission_id="M-PP05",
        )
        assert with_gate["rule_id"] != "FB-09-CLAIM-BEFORE-EVIDENCE"

        # acceptance requires policy_decision_refs + decision_chain_head + obligation evidence
        head = auto["receipt_digest"] if False else ledger.head("M-PP05")["chain_head"]
        good_accept = {
            "mission_id": "M-PP05",
            "acceptance_digest": "a" * 64,
            "evidence_ref": "evidence/acceptance.json",
            "policy_decision_refs": [r["decision_id"] for r in receipts],
            "decision_chain_head": head,
            "obligation_evidence": {
                ob: True for r in receipts for ob in r["obligations"]
            },
        }
        acceptance = pr.verify_accept(good_accept, ledger=ledger, policy=doc)
        assert acceptance["kind"] == "AES_POLICY_ACCEPTANCE_RECEIPT_V1"
        assert acceptance["verified"] is True
        assert acceptance["policy_decision_refs"] == good_accept["policy_decision_refs"]
        assert acceptance["decision_chain_head"] == head
        assert pr.verify_receipt_digest(acceptance, kind="AES_POLICY_ACCEPTANCE_RECEIPT_V1")
        for mutate, code in (
            (lambda a: a.pop("policy_decision_refs"), "ACCEPTANCE_POLICY_DECISION_REFS_REQUIRED"),
            (lambda a: a.__setitem__("decision_chain_head", "0" * 64), "ACCEPTANCE_CHAIN_HEAD_MISMATCH"),
            (lambda a: a.__setitem__("obligation_evidence", {}), "ACCEPTANCE_OBLIGATION_EVIDENCE_MISSING"),
            (lambda a: a.__setitem__("policy_decision_refs", ["dec-" + "9" * 24]), "ACCEPTANCE_DECISION_REF_UNKNOWN"),
            (lambda a: a.pop("decision_chain_head"), "ACCEPTANCE_DECISION_CHAIN_HEAD_REQUIRED"),
        ):
            bad_accept = copy.deepcopy(good_accept)
            mutate(bad_accept)
            with pytest.raises(pr.PolicyRuntimeError) as exc:
                pr.verify_accept(bad_accept, ledger=ledger, policy=doc)
            assert exc.value.code == code

        # closeout shows exercised vs mounted governance
        closeout = pr.closeout_governance(
            ledger,
            "M-PP05",
            policy=doc,
            mounted=["policy_pdp", "budget_ledger", "host_pep", "family_breaker"],
            exercised=["policy_pdp", "budget_ledger"],
            escalation_outcomes={owner_esc["decision_id"]: True},
        )
        assert closeout["kind"] == "AES_POLICY_CLOSEOUT_RECEIPT_V1"
        assert closeout["decisions_total"] == 3
        assert closeout["mounted_governance"] == ["policy_pdp", "budget_ledger", "host_pep", "family_breaker"]
        assert closeout["exercised_governance"] == ["policy_pdp", "budget_ledger"]
        assert closeout["governance_execution_rate"] == 0.5
        assert closeout["escalations_by_exception_class"]["IRREVERSIBLE_ACTION"] == 1
        assert closeout["escalations_total"] == 1
        assert closeout["false_escalate_rate"] == 0.0
        assert pr.verify_receipt_digest(closeout, kind="AES_POLICY_CLOSEOUT_RECEIPT_V1")
        closeout_missing = pr.closeout_governance(ledger, "M-PP05", policy=doc, mounted=None)
        assert closeout_missing["governance_execution_rate"] is None
        assert closeout_missing["false_escalate_rate"] is None
    finally:
        ledger.close()


def test_ac_aes_422(policy):
    doc, digest = policy
    ledger = pr.PolicyDecisionLedger()
    try:
        receipts = _append_chain(
            ledger,
            doc,
            digest,
            "M-422",
            [
                pe.make_facts(action_kind="RESEARCH_READ"),
                pe.make_facts(action_kind="DOC_WRITE"),
            ],
        )
        auto = receipts[0]
        # pure JSON result without decision_id -> reject
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result(json.dumps({"ok": True, "value": 1}), policy=doc, ledger=ledger)
        assert exc.value.code == "RESULT_DECISION_ID_REQUIRED"
        # missing obligation evidence -> reject
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.record_result(
                {"decision_id": auto["decision_id"], "obligation_evidence": {}},
                policy=doc,
                ledger=ledger,
            )
        assert exc.value.code == "RESULT_OBLIGATION_EVIDENCE_MISSING"
        # claim without gate receipt -> FB-09
        claim = pe.evaluate(
            doc,
            pe.make_facts(action_kind="EMIT_CLAIM"),
            policy_digest=digest,
            mission_id="M-422",
        )
        assert claim["rule_id"] == "FB-09-CLAIM-BEFORE-EVIDENCE"
        # closeout exercised vs mounted
        closeout = pr.closeout_governance(
            ledger,
            "M-422",
            policy=doc,
            mounted=["policy_pdp", "budget_ledger", "family_breaker"],
            exercised=["policy_pdp", "family_breaker"],
        )
        assert closeout["mounted_governance"] == ["policy_pdp", "budget_ledger", "family_breaker"]
        assert closeout["exercised_governance"] == ["policy_pdp", "family_breaker"]
        assert closeout["governance_execution_rate"] == 2 / 3
        assert "verdict_histogram" in closeout and "rule_histogram" in closeout
        assert closeout["false_escalate_rate"] is None
        # tampered ledger receipt fails closeout closed
        tampered = copy.deepcopy(auto)
        tampered["verdict"] = "FORBID"
        ledger.con.execute(
            "UPDATE policy_decisions SET receipt_json=? WHERE decision_id=?",
            (json.dumps(tampered), auto["decision_id"]),
        )
        ledger.con.commit()
        with pytest.raises(pr.PolicyRuntimeError) as exc:
            pr.closeout_governance(ledger, "M-422", policy=doc, mounted=["policy_pdp"])
        assert exc.value.code == "CLOSEOUT_CHAIN_INVALID"
    finally:
        ledger.close()
