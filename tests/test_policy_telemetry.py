"""WP-PP-11 policy telemetry recomputation tests (missing = null, never 0)."""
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


def _receipts(doc, digest):
    out, prev = [], pe.GENESIS_HASH
    factsets = [
        pe.make_facts(action_kind="RESEARCH_READ"),
        pe.make_facts(action_kind="DOC_WRITE"),
        pe.make_facts(action_kind="GIT_FORCE_PUSH"),
        pe.make_facts(action_kind="RELEASE_PUBLISH", reversibility="IRREVERSIBLE", externality="OUTBOUND_COMMITMENT"),
        pe.make_facts(action_kind="UNKNOWN_X"),
    ]
    for i, facts in enumerate(factsets):
        r = pe.evaluate(
            doc,
            facts,
            policy_digest=digest,
            mission_id="M-TEL",
            task_id="T-1",
            lane_id="L-1",
            step_id=f"step-{i}",
            seq=i,
            prev_receipt_hash=prev,
        )
        out.append(r)
        prev = r["receipt_digest"]
    return out


def test_wp_wp_pp_11(policy):
    doc, digest = policy
    receipts = _receipts(doc, digest)
    telemetry = pr.compute_policy_telemetry(receipts)
    assert telemetry["kind"] == "AES_POLICY_TELEMETRY_RECEIPT_V1"
    assert pr.verify_receipt_digest(telemetry, kind="AES_POLICY_TELEMETRY_RECEIPT_V1")
    assert telemetry["decisions_total"] == 5
    assert telemetry["verdict_histogram"] == {"AUTO": 2, "FORBID": 1, "ESCALATE": 2}
    assert telemetry["rule_histogram"]["R-020-RESEARCH-READ"] == 1
    assert telemetry["escalation_by_exception_class"] == {
        "INTENT_CONFLICT": 0,
        "IRREVERSIBLE_ACTION": 1,
        "BUDGET_OVERRUN": 0,
        "POLICY_NOT_COVERED": 1,
    }
    # unmeasured fields are null, never zero
    assert telemetry["false_escalate_rate"] is None
    assert telemetry["pdp_wall_ns"] == {"p50": None, "p95": None, "count": None, "status": "NOT_MEASURED"}
    assert telemetry["pdp_wall_ns_p50"] is None
    assert telemetry["pdp_wall_ns_p95"] is None
    assert telemetry["governance_execution_rate"] is None
    assert telemetry["missing_is_null"] is True
    assert telemetry["feeds_g0_calibration"] is True
    # recomputable from receipts: identical input -> identical receipt
    again = pr.compute_policy_telemetry(receipts)
    assert again == telemetry
    # recompute independently from receipts
    verdicts: dict[str, int] = {}
    rules: dict[str, int] = {}
    for r in receipts:
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
        rules[r["rule_id"]] = rules.get(r["rule_id"], 0) + 1
    assert telemetry["verdict_histogram"] == verdicts
    assert telemetry["rule_histogram"] == rules

    # measured samples produce p50 / p95 deterministically
    samples = [10, 20, 30, 40, 100]
    tel2 = pr.compute_policy_telemetry(
        receipts,
        pdp_wall_ns_samples=samples,
        governance_mounted=["policy_pdp", "budget_ledger", "host_pep"],
        governance_exercised=["policy_pdp", "budget_ledger"],
    )
    assert tel2["pdp_wall_ns"]["status"] == "MEASURED"
    assert tel2["pdp_wall_ns"]["p50"] == 30
    assert tel2["pdp_wall_ns"]["p95"] == 100
    assert tel2["pdp_wall_ns"]["count"] == 5
    assert tel2["pdp_wall_ns_p50"] == 30 and tel2["pdp_wall_ns_p95"] == 100
    assert tel2["governance_execution_rate"] == 2 / 3
    assert tel2["governance_mounted"] == ["policy_pdp", "budget_ledger", "host_pep"]
    assert tel2["governance_exercised"] == ["policy_pdp", "budget_ledger"]
    assert pr.compute_policy_telemetry(
        receipts,
        pdp_wall_ns_samples=samples,
        governance_mounted=["policy_pdp", "budget_ledger", "host_pep"],
        governance_exercised=["policy_pdp", "budget_ledger"],
    ) == tel2

    # escalation outcomes
    owner_ids = [r["decision_id"] for r in receipts if r["verdict"] == "ESCALATE" and r["owner_facing"]]
    assert len(owner_ids) == 2
    all_true = pr.compute_policy_telemetry(receipts, escalation_outcomes={i: True for i in owner_ids})
    assert all_true["false_escalate_rate"] == 0.0
    one_false = pr.compute_policy_telemetry(
        receipts, escalation_outcomes={owner_ids[0]: False, owner_ids[1]: True}
    )
    assert one_false["false_escalate_rate"] == 0.5
    # missing outcome for one escalation => unmeasured null, not 0
    partial = pr.compute_policy_telemetry(receipts, escalation_outcomes={owner_ids[0]: True})
    assert partial["false_escalate_rate"] is None
    # no receipts / missing input => all metrics null
    empty = pr.compute_policy_telemetry(None)
    assert empty["decisions_total"] is None
    assert empty["verdict_histogram"] is None
    assert empty["rule_histogram"] is None
    assert empty["escalation_by_exception_class"] is None
    assert empty["false_escalate_rate"] is None
    assert empty["pdp_wall_ns"]["p50"] is None and empty["pdp_wall_ns"]["p95"] is None
    assert empty["governance_execution_rate"] is None


def test_ac_aes_428(policy):
    doc, digest = policy
    receipts = _receipts(doc, digest)
    tel = pr.compute_policy_telemetry(
        receipts,
        pdp_wall_ns_samples=[5, 15, 25],
        governance_mounted=["m1", "m2"],
        governance_exercised=["m1"],
    )
    for key in (
        "decisions_total",
        "verdict_histogram",
        "rule_histogram",
        "escalation_by_exception_class",
        "false_escalate_rate",
        "pdp_wall_ns",
        "governance_execution_rate",
    ):
        assert key in tel
    assert tel["decisions_total"] == 5
    assert tel["pdp_wall_ns"]["p50"] == 15
    assert tel["pdp_wall_ns"]["p95"] == 25
    assert tel["governance_execution_rate"] == 0.5
    # unmeasured stays null not 0
    no_extras = pr.compute_policy_telemetry(receipts)
    assert no_extras["false_escalate_rate"] is None
    assert no_extras["pdp_wall_ns"]["p50"] is None
    assert no_extras["governance_execution_rate"] is None
    # recomputable from receipts (deterministic digest)
    assert pr.compute_policy_telemetry(receipts)["receipt_digest"] == no_extras["receipt_digest"]
    # feeds G0 calibration of caps/thresholds
    assert tel["feeds_g0_calibration"] is True
    # tampered receipt fails closed
    tampered = copy.deepcopy(receipts)
    tampered[0]["verdict"] = "FORBID"
    with pytest.raises(pr.PolicyRuntimeError) as exc:
        pr.compute_policy_telemetry(tampered)
    assert exc.value.code == "TELEMETRY_RECEIPT_TAMPERED"
    # malformed samples fail closed
    with pytest.raises(pr.PolicyRuntimeError):
        pr.compute_policy_telemetry(receipts, pdp_wall_ns_samples=[-1])
    with pytest.raises(pr.PolicyRuntimeError):
        pr.compute_policy_telemetry(receipts, pdp_wall_ns_samples="not-a-list")
    # malformed receipt missing required fields fails closed
    with pytest.raises(pr.PolicyRuntimeError):
        pr.compute_policy_telemetry([{"kind": "AES_POLICY_DECISION_V1"}])
