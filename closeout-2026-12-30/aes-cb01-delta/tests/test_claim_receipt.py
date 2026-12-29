"""WP-03B claim receipts and finding-registry/claim contract controls."""
import sys
from pathlib import Path

import pytest

from aes.r21 import governance as gov
from aes.r21 import runtime_loops as rl
from aes.r21.common import R21Error, canonical_digest, seal, sha256_file
from aes.r23 import trust_anchors

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _guardian_fixture as gf  # noqa: E402


SUBJECT = "a" * 64
GATE = "b" * 64
ACCEPT = "c" * 64
SCOPE = "d" * 64
ORACLE = "e" * 64
PLAN = "f" * 64


@pytest.fixture(autouse=True)
def _guardian_anchor(tmp_path, monkeypatch):
    d = tmp_path / "guardian-anchors"
    d.mkdir(parents=True)
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    gf.write_test_guardian_anchor(d)
    return d


def _acceptance(**over):
    base = {
        "verdict": "PASS",
        "subject_digest": SUBJECT,
        "receipt_digest": GATE,
        "acceptance_digest": ACCEPT,
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    base.update(over)
    return base


def _claim(**over):
    kwargs = dict(
        claim_id="CLM-1",
        subject_digest=SUBJECT,
        scope_digest=SCOPE,
        oracle_digest=ORACLE,
        plan_digest=PLAN,
        claim_ceiling="TEST_ENV_ONLY",
    )
    kwargs.update(over)
    return gov.emit_claim_receipt(_acceptance(), **kwargs)


def test_wp_wp_03b(tmp_path):
    # claim generator only runs after the acceptance predicate passes
    with pytest.raises(R21Error) as exc:
        gov.emit_claim_receipt(
            _acceptance(verdict="FAIL"), claim_id="CLM-X", subject_digest=SUBJECT,
            scope_digest=SCOPE, oracle_digest=ORACLE, plan_digest=PLAN)
    assert exc.value.code == "ACCEPTANCE_NOT_PASSED"

    claim = _claim()
    assert claim["kind"] == "CLAIM_RECEIPT_V1"
    assert claim["verdict"] == "PASS"
    assert claim["subject_digest"] == SUBJECT
    assert claim["receipt_digest"] == GATE
    assert claim["claim_ceiling"] == "TEST_ENV_ONLY"
    assert gov.verify_claim_receipt(claim) == claim["digest"]

    # ceiling cannot be promoted
    with pytest.raises(R21Error) as exc:
        _claim(claim_id="CLM-PROMO", claim_ceiling="RELEASED_PROD")
    assert exc.value.code in ("CLAIM_CEILING_INVALID", "CLAIM_CEILING_PROMOTION")

    # documentation marker resolves to receipt id + digest
    marker = gov.render_claim_marker(claim)
    doc = "# Report\n\nThis narrative mentions release and completion in prose.\n\n" + marker + "\n"
    good = gov.verify_claim_document(doc, {claim["claim_id"]: claim}, subject_digest=SUBJECT)
    assert good["ok"] is True
    assert good["markers_found"] == 1
    assert good["unbacked_claim_count"] == 0
    assert good["metrics"]["unbacked_claim_count"] == 0
    assert good["metrics"]["claim_receipt_validation_time"] is not None
    gov.validate_claim_validation_receipt(good)

    # narrative word 'release' without any structured claim is not blocked
    prose = "We discuss release readiness and nothing structured here.\n"
    prose_result = gov.verify_claim_document(prose, {})
    assert prose_result["ok"] is True
    assert prose_result["markers_found"] == 0

    # unbacked / mismatched / subject-mismatch structured claims fail
    unbacked = gov.verify_claim_document(doc, {})
    assert unbacked["ok"] is False and unbacked["unbacked_claim_count"] == 1
    wrong_digest = doc.replace(claim["digest"], "9" * 64)
    mismatched = gov.verify_claim_document(wrong_digest, {claim["claim_id"]: claim})
    assert mismatched["ok"] is False and mismatched["mismatched_claim_count"] == 1
    subject_mismatch = gov.verify_claim_document(
        doc, {claim["claim_id"]: claim}, subject_digest="1" * 64)
    assert subject_mismatch["ok"] is False and subject_mismatch["subject_mismatch_count"] == 1

    # tampered receipt fails validation
    tampered = dict(claim)
    tampered["verdict"] = "FAIL"
    tv = gov.verify_claim_document(doc, {claim["claim_id"]: tampered})
    assert tv["ok"] is False

    # after seal, a changed receipt requires a new revision
    new_accept = _acceptance(receipt_digest="7" * 64, acceptance_digest="8" * 64)
    v2 = gov.supersede_claim_receipt(claim, new_accept)
    assert v2["sealed_revision"] == 2
    assert v2["previous_receipt_digest"] == claim["digest"]
    assert gov.verify_claim_chain(claim, v2) == v2["digest"]
    same_revision_changed = dict(claim)
    same_revision_changed["scope_digest"] = "2" * 64
    same_revision_changed = seal(same_revision_changed)
    with pytest.raises(R21Error) as exc:
        gov.verify_claim_chain(claim, same_revision_changed)
    assert exc.value.code in ("CLAIM_REVISION_REQUIRED", "CLAIM_TAMPERED")

    # validation receipt tamper fails closed
    bad = dict(good)
    bad["unbacked_claim_count"] = 99
    with pytest.raises(R21Error):
        gov.validate_claim_validation_receipt(bad)


def test_ac_aes_355(tmp_path):
    claim = _claim()
    marker = gov.render_claim_marker(claim)
    text = (
        "Status summary: RELEASED / ACCEPTED / COMPLETE discussion in prose.\n"
        + marker + "\n"
    )
    ok = gov.verify_claim_document(text, {claim["claim_id"]: claim}, subject_digest=SUBJECT)
    assert ok["ok"] is True
    assert ok["markers_found"] == 1
    # Reverse resolution yields the gate receipt digest and acceptance digest.
    receipt = gov.verify_claim_receipt(claim)
    assert claim["gate_receipt_digest"] == GATE
    assert claim["acceptance_digest"] == ACCEPT

    # Missing receipt for a structured claim: the doc's status words are unclaimed
    # and the gate fails.
    missing = gov.verify_claim_document(text, {})
    assert missing["ok"] is False
    assert missing["unbacked_claim_count"] == 1
    assert missing["reason_code"] == "CLAIM_UNBACKED"
    assert missing["markers_found"] == 1
    # Tampered receipt that would back it also fails the gate.
    bad = dict(claim)
    bad["claim_ceiling"] = "PRODUCTION"
    bad_res = gov.verify_claim_document(text, {claim["claim_id"]: bad})
    assert bad_res["ok"] is False
    # A document with no structured marker is not a claim at all.
    prose_only = "RELEASED ACCEPTED COMPLETE in narrative only."
    res = gov.verify_claim_document(prose_only, {})
    assert res["markers_found"] == 0 and res["ok"] is True


def test_ac_aes_356():
    rows = [
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64},
        {"id": "F2", "disposition": "DEFERRED_OWNER", "owner_decision": "OWNER-1"},
    ]
    eligible = gov.reconcile_finding_sets({"lane-a": ["F1", "F2"]}, rows)
    assert eligible["ok"] is True
    assert eligible["metrics"]["disposition_proof_coverage"] == 1.0

    # missing ID fails even if a count-only/manual alignment looks equal
    missing = gov.reconcile_finding_sets({"lane-a": ["F1", "F2", "F3"]}, rows)
    assert missing["ok"] is False
    assert missing["missing_findings"] == ["F3"]
    assert missing["metrics"]["missing_findings"] == 1

    # unknown disposition / missing proof fails
    bad_rows = [
        {"id": "F1", "disposition": "MAYBE_LATER", "evidence_digest": "1" * 64},
        {"id": "F2", "disposition": "FIXED"},
    ]
    bad = gov.reconcile_finding_sets({"lane-a": ["F1", "F2"]}, bad_rows)
    assert bad["ok"] is False
    assert set(bad["unknown_dispositions"]) == {"F1"}
    assert bad["metrics"]["unresolved_findings"] == 2
    # count compensation cannot hide a set swap
    swapped_rows = [
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64},
        {"id": "F9", "disposition": "FIXED", "evidence_digest": "2" * 64},
    ]
    swapped = gov.reconcile_finding_sets({"lane-a": ["F1", "F2"]}, swapped_rows)
    assert swapped["counts_match"] is True
    assert swapped["ok"] is False
    assert swapped["missing_findings"] == ["F2"]
    assert swapped["extra_findings"] == ["F9"]
    # duplicate register IDs fail
    dup_rows = [
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64},
        {"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64},
    ]
    dup = gov.reconcile_finding_sets({"lane-a": ["F1"]}, dup_rows)
    assert dup["ok"] is False
    assert dup["duplicate_register_ids"] == ["F1"]


def test_ac_aes_357():
    # claim-before-evidence: no PASS predicate -> no claim receipt and closeout refused
    with pytest.raises(R21Error):
        gov.emit_claim_receipt(
            _acceptance(verdict="FAIL", acceptance_digest=None),
            claim_id="CLM-EARLY", subject_digest=SUBJECT, scope_digest=SCOPE,
            oracle_digest=ORACLE, plan_digest=PLAN)
    with pytest.raises(R21Error):
        gov.emit_claim_receipt(
            _acceptance(acceptance_digest=""), claim_id="CLM-EARLY2",
            subject_digest=SUBJECT, scope_digest=SCOPE,
            oracle_digest=ORACLE, plan_digest=PLAN)

    # missing finding or duplicate ID refuses closeout reconciliation
    rows = [{"id": "F1", "disposition": "FIXED", "evidence_digest": "1" * 64}]
    missing = gov.reconcile_finding_sets({"lane-a": ["F1"], "lane-b": ["F2"]}, rows)
    assert missing["ok"] is False
    dup_lanes = gov.reconcile_finding_sets(
        {"lane-a": ["F1"], "lane-b": ["F1"]}, rows)
    assert dup_lanes["ok"] is False
    assert "F1" in dup_lanes["duplicate_lane_ids"]
    # explicit provenance resolves a cross-lane duplicate
    proven = gov.reconcile_finding_sets(
        {"lane-a": [{"id": "F1", "provenance": ["lane-a", "lane-b"]}],
         "lane-b": [{"id": "F1", "provenance": ["lane-a", "lane-b"]}]},
        [{"id": "F1", "disposition": "DUPLICATE", "owner_decision": "OWNER-DUP"}])
    assert proven["ok"] is True


def test_ac_aes_403():
    claim = _claim()
    assert claim["claim_ceiling"] == "TEST_ENV_ONLY"
    # ceiling promotion rejected
    with pytest.raises(R21Error):
        _claim(claim_id="CLM-PROMOTE", claim_ceiling="PROD")
    # receipt fields cannot be manufactured by a document alone
    fabricated = "<!-- AES:CLAIM id=CLM-FAKE digest=" + "0" * 64 + " -->"
    res = gov.verify_claim_document(fabricated, {})
    assert res["ok"] is False and res["unbacked_claim_count"] == 1
    assert res["metrics"]["unbacked_claim_count"] == 1
    assert res["metrics"]["claim_receipt_validation_time"] >= 0
    # narrative 'release' not falsely blocked
    assert gov.verify_claim_document("neutral release prose", {})["ok"] is True
    # post-seal change requires new revision
    v2 = gov.supersede_claim_receipt(
        claim, _acceptance(receipt_digest="6" * 64, acceptance_digest="5" * 64))
    assert v2["sealed_revision"] == 2
    bad_chain = dict(v2)
    bad_chain["previous_receipt_digest"] = "4" * 64
    bad_chain = seal(bad_chain)
    with pytest.raises(R21Error):
        gov.verify_claim_chain(claim, bad_chain)
    # receipt validator rejects tamper and wrong subject
    tampered = dict(claim)
    tampered["claim_id"] = "CLM-HACK"
    with pytest.raises(R21Error):
        gov.verify_claim_receipt(tampered)
    with pytest.raises(R21Error) as exc:
        gov.verify_claim_receipt(claim, expected_subject_digest="3" * 64)
    assert exc.value.code == "CLAIM_SUBJECT_MISMATCH"


def test_ac_aes_436():
    contract = gov.receipt_family_contract()
    assert contract["distinct"] is True
    assert set(contract["families"]) == {
        "AES_POLICY_DECISION_V1", "CLAIM_RECEIPT_V1", "AES_GATE_DECISION_V1",
        "AES_STOP_DECISION_V1", "RuntimeFeedbackEnvelopeV1", "CONVERGENCE_RECEIPT_V1",
    }

    # Build real receipts from the production mechanisms where available.
    claim = _claim()
    obs = {
        "execution_digest": "1" * 64, "stdout_digest": "2" * 64,
        "stderr_digest": "3" * 64, "artifact_manifest_digest": "4" * 64,
    }
    feedback = rl.build_feedback_envelope(
        obs, [{"id": "c1", "kind": "schema", "required": ["execution_digest"],
               "allowed": set(obs)}])
    policy = rl.seal_loop_policy({
        "outcome_predicate_digest": "a" * 64,
        "allowed_verifiers": ["pytest"],
        "budgets": {"steps": 3, "rounds": 3, "tool_calls": 5, "tokens": 500,
                    "wall_s": 60, "cost": 1.0},
        "wrap_up_reserve": {"steps": 1, "tokens": 50, "wall_s": 5, "cost": 0.1},
        "progress_max_repeats": 2,
        "family_limit": 2,
    })
    controller = rl.StopController(policy)
    stop = controller.stop("BLOCKED", reason="CONTRACT_TEST", details={
        "feedback_digest": feedback["digest"]})
    # Policy decision and gate decision receipts (sealed family objects).
    policy_decision = seal({
        "kind": "AES_POLICY_DECISION_V1",
        "schema_version": 1,
        "policy_pack_digest": policy["digest"],
        "decision": "ALLOW",
        "rule_id": "R-1",
    })
    gate_decision = seal({
        "kind": "AES_GATE_DECISION_V1",
        "schema_version": 1,
        "policy_decision_digest": policy_decision["digest"],
        "claim_receipt_digest": claim["digest"],
        "decision": "ALLOW",
    })
    convergence = seal({
        "kind": "CONVERGENCE_RECEIPT_V1",
        "schema_version": 1,
        "claim_receipt_digest": claim["digest"],
        "gate_receipt_digest": gate_decision["digest"],
    })
    receipts = [policy_decision, claim, gate_decision, stop, feedback, convergence]
    checked = gov.verify_receipt_family_set(receipts)
    assert checked["ok"] is True
    assert len(checked["families_present"]) == 6
    assert checked["distinct_digests"] == 6
    # Tampering or duplicate families fail separation.
    bad = [dict(r) for r in receipts]
    bad[1]["verdict"] = "FAIL"
    assert gov.verify_receipt_family_set(bad)["ok"] is False
    dup = receipts + [claim]
    assert gov.verify_receipt_family_set(dup)["ok"] is False
    # Cross-reference must resolve to a present family digest.
    broken_ref = seal({
        "kind": "CONVERGENCE_RECEIPT_V1",
        "claim_receipt_digest": "f" * 64,
        "gate_receipt_digest": gate_decision["digest"],
    })
    res = gov.verify_receipt_family_set([claim, gate_decision, broken_ref])
    assert res["ok"] is False
    assert any(i["issue"] == "XREF_UNRESOLVED" for i in res["issues"])


test_control_436 = test_ac_aes_436


def test_ac_aes_439():
    # A task-flow write to a policy path produces an FB-01 FORBID receipt.
    forbid = gov.policy_task_write_receipt("T-9", "policy/owner-policy.json")
    assert forbid["ok"] is False
    assert forbid["code"] == "FB-01"
    assert forbid["verdict"] == "FORBID"
    non_policy = gov.policy_task_write_receipt("T-10", "evidence/out.json")
    assert non_policy["policy_path"] is False

    # RELAX needs an externally signed guardian + replay + plain-language notice.
    def guardian_for(kind, rules):
        nd = canonical_digest({
            "previous": "a" * 64, "kind": kind, "rules": rules,
        })
        return gf.signed_guardian_review(nd)

    replay_pass = {"verdict": "PASS", "digest": "1" * 64}
    raise_rules = {"budget": "raise"}
    raise_guardian = guardian_for("RELAX", raise_rules)
    with pytest.raises(R21Error):
        gov.policy_amendment(
            amendment_kind="RELAX", current_digest="a" * 64,
            proposed_rules=raise_rules, guardian_review=raise_guardian,
            replay_receipt=replay_pass, plain_language_notice=None)
    with pytest.raises(R21Error):
        gov.policy_amendment(
            amendment_kind="RELAX", current_digest="a" * 64,
            proposed_rules=raise_rules,
            guardian_review={"verdict": "FAIL"}, replay_receipt=replay_pass,
            plain_language_notice="We will raise the budget.", owner_notice=True)
    relax = gov.policy_amendment(
        amendment_kind="RELAX", current_digest="a" * 64,
        proposed_rules=raise_rules, guardian_review=raise_guardian,
        replay_receipt=replay_pass, plain_language_notice="We will raise the budget.",
        owner_notice=True)
    assert relax["ok"] is True
    assert relax["cr_subtype"] == "POLICY_AMENDMENT"
    assert relax["change_class"] == "PRODUCT_CHANGE"
    assert relax["reversible"] is True

    # TIGHTEN/CLARIFY auto-effective after guardian+replay.
    lower_rules = {"budget": "lower"}
    tighten = gov.policy_amendment(
        amendment_kind="TIGHTEN", current_digest="a" * 64,
        proposed_rules=lower_rules,
        guardian_review=guardian_for("TIGHTEN", lower_rules),
        replay_receipt=replay_pass)
    assert tighten["auto_effective"] is True

    # Revert restores the previous signed digest and invalidates old grants.
    grants = [
        {"grant_id": "G1", "policy_digest": relax["new_policy_digest"], "state": "ACTIVE"},
        {"grant_id": "G2", "policy_digest": relax["previous_policy_digest"], "state": "ACTIVE"},
    ]
    revert = gov.revert_policy_amendment(relax, grants)
    assert revert["restored_policy_digest"] == "a" * 64
    assert revert["active_policy_digest"] == "a" * 64
    invalidated = {g["grant_id"] for g in revert["invalidated_grants"]}
    assert invalidated == {"G1"}
    assert revert["invalidated_grants"][0]["state"] == "INVALIDATED_BY_REVERT"


test_control_439 = test_ac_aes_439
