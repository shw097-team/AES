"""WP-PP-08 amendment pipeline (RELAX/TIGHTEN/CLARIFY, conditions, revert)."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

from aes.r21 import policy_engine as pe
from aes.r21 import policy_runtime as pr
from aes.r23 import trust_anchors

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _guardian_fixture as gf  # noqa: E402

AES_ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = AES_ROOT / "evidence/r21/AMBP/r21/policy/policy_pack.v1.0.admitted.json"


@pytest.fixture(scope="module")
def policy():
    doc, digest = pe.load_policy(POLICY_PATH)
    return doc, digest


@pytest.fixture(autouse=True)
def _guardian_anchor(tmp_path, monkeypatch):
    d = tmp_path / "guardian-anchors"
    d.mkdir(parents=True)
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    gf.write_test_guardian_anchor(d)
    return d


def _candidate(doc, version):
    out = copy.deepcopy(doc)
    out["policy_version"] = version
    return out


def _valid_inputs(candidate):
    digest = pe.policy_digest_of(candidate)
    return {
        "guardian_review": gf.signed_guardian_review(digest),
        "replay": pr.make_replay_receipt(digest),
        "schema_tests_pass": True,
        "conflict_analysis_clean": True,
        "shadow_no_unexplained_disagreement": True,
    }


def test_wp_wp_pp_08(policy):
    doc, digest = policy
    # RELAX without guardian + replay + notice rejected
    pipeline = pr.AmendPipeline(doc, digest)
    relax = _candidate(doc, "2.0.0")
    rdig = pe.policy_digest_of(relax)
    guardian = gf.signed_guardian_review(rdig)
    replay = pr.make_replay_receipt(rdig)
    base_conditions = dict(
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    no_guardian = pipeline.propose(
        "RELAX", relax, guardian_review=None, replay=replay, notice="批次通知", **base_conditions
    )
    assert no_guardian["adopted"] is False
    assert "GUARDIAN_REVIEW_MISSING" in no_guardian["reasons"]
    no_replay = pipeline.propose(
        "RELAX", relax, guardian_review=guardian, replay=None, notice="批次通知", **base_conditions
    )
    assert no_replay["adopted"] is False
    assert "REPLAY_RECEIPT_MISSING" in no_replay["reasons"]
    no_notice = pipeline.propose(
        "RELAX", relax, guardian_review=guardian, replay=replay, notice=None, **base_conditions
    )
    assert no_notice["adopted"] is False
    assert "PLAIN_LANGUAGE_NOTICE_REQUIRED" in no_notice["reasons"]
    tampered_guardian = copy.deepcopy(guardian)
    tampered_guardian["decision"] = "REJECT"
    tampered = pipeline.propose(
        "RELAX", relax, guardian_review=tampered_guardian, replay=replay, notice="批次通知", **base_conditions
    )
    assert tampered["adopted"] is False
    assert "GUARDIAN_RECEIPT_INVALID" in tampered["reasons"]
    wrong_subject = gf.signed_guardian_review("a" * 64)
    wrong = pipeline.propose(
        "RELAX", relax, guardian_review=wrong_subject, replay=replay, notice="批次通知", **base_conditions
    )
    assert wrong["adopted"] is False and "GUARDIAN_SUBJECT_MISMATCH" in wrong["reasons"]
    replay_regressed = pr.make_replay_receipt(rdig, regressions=1)
    reg = pipeline.propose(
        "RELAX", relax, guardian_review=guardian, replay=replay_regressed, notice="批次通知", **base_conditions
    )
    assert reg["adopted"] is False and "REPLAY_REGRESSION" in reg["reasons"]
    missing_condition = pipeline.propose(
        "RELAX",
        relax,
        guardian_review=guardian,
        replay=replay,
        notice="批次通知",
        schema_tests_pass=True,
        conflict_analysis_clean=False,
        shadow_no_unexplained_disagreement=True,
    )
    assert missing_condition["adopted"] is False
    assert any(r.startswith("EFFECTIVE_CONDITIONS_NOT_MET") for r in missing_condition["reasons"])
    # high-impact RELAX needs one explicit owner confirmation; silence is not consent
    high = pipeline.propose(
        "RELAX",
        relax,
        guardian_review=guardian,
        replay=replay,
        notice="批次通知",
        raises_hard_cap=True,
        owner_confirmation=None,
        **base_conditions,
    )
    assert high["adopted"] is False and "OWNER_CONFIRMATION_REQUIRED" in high["reasons"]
    silence = pipeline.propose(
        "RELAX",
        relax,
        guardian_review=guardian,
        replay=replay,
        notice="批次通知",
        raises_hard_cap=True,
        owner_confirmation={"explicit": False},
        **base_conditions,
    )
    assert silence["adopted"] is False and "OWNER_CONFIRMATION_REQUIRED" in silence["reasons"]
    confirmed = pipeline.propose(
        "RELAX",
        relax,
        guardian_review=guardian,
        replay=replay,
        notice="批次通知：同意一次調高上限。",
        raises_hard_cap=True,
        owner_confirmation={"explicit": True, "statement": "我同意這一次"},
        **base_conditions,
    )
    assert confirmed["adopted"] is True
    assert confirmed["status"] == "OWNER_CONFIRMED_ADOPTED"
    assert confirmed["effective_conditions"]["SCHEMA_AND_TESTS_PASS"] is True
    assert confirmed["prior_policy_digest"] == digest
    assert pipeline.active_policy_digest == rdig
    assert pipeline.grant_epoch == 1

    # safe limited pre-delegation relax auto adopts with batch notice
    pipe2 = pr.AmendPipeline(doc, digest)
    safe_relax = _candidate(doc, "2.0.0")
    sdig = pe.policy_digest_of(safe_relax)
    safe = pipe2.propose(
        "RELAX",
        safe_relax,
        guardian_review=gf.signed_guardian_review(sdig),
        replay=pr.make_replay_receipt(sdig),
        notice="批次通知：既有範圍內新增內部安全自動處理，可撤回。",
        **base_conditions,
    )
    assert safe["adopted"] is True and safe["status"] == "AUTO_ADOPTED"
    # version bump mismatch rejected (authority-monotonic semver)
    wrong_version = _candidate(doc, "1.1.0")
    wdig = pe.policy_digest_of(wrong_version)
    bad_version = pipe2.propose(
        "TIGHTEN",
        wrong_version,
        guardian_review=gf.signed_guardian_review(wdig),
        replay=pr.make_replay_receipt(wdig),
        **base_conditions,
    )
    assert bad_version["adopted"] is False and "VERSION_BUMP_MISMATCH" in bad_version["reasons"]

    # TIGHTEN and CLARIFY auto after guardian + replay + five conditions
    pipe3 = pr.AmendPipeline(doc, digest)
    tighten = _candidate(doc, "1.1.0")
    tdig = pe.policy_digest_of(tighten)
    tight = pipe3.propose(
        "TIGHTEN",
        tighten,
        guardian_review=gf.signed_guardian_review(tdig),
        replay=pr.make_replay_receipt(tdig),
        **base_conditions,
    )
    assert tight["adopted"] is True and tight["status"] == "AUTO_ADOPTED"
    assert tight["version_bump"] == "minor"
    clarify = _candidate(tighten, "1.1.1")
    cdig = pe.policy_digest_of(clarify)
    clar = pipe3.propose(
        "CLARIFY",
        clarify,
        guardian_review=gf.signed_guardian_review(cdig),
        replay=pr.make_replay_receipt(cdig),
        **base_conditions,
    )
    assert clar["adopted"] is True and clar["status"] == "AUTO_ADOPTED"
    assert clar["version_bump"] == "patch"

    # revert restores previous signed digest and invalidates old grants
    pipe4 = pr.AmendPipeline(doc, digest)
    facts = pe.make_facts(action_kind="RESEARCH_READ")
    ticket = pr.issue_ticket(doc, facts, policy_digest=digest, mission_id="M-AMEND")
    grant = pipe4.issue_grant(ticket, phase="TASK", now=0.0)
    assert pipe4.verify_grant(grant, phase="TASK", now=1.0)["decision"] == "ALLOW"
    tighten2 = _candidate(doc, "1.1.0")
    t2dig = pe.policy_digest_of(tighten2)
    assert pipe4.propose(
        "TIGHTEN",
        tighten2,
        guardian_review=gf.signed_guardian_review(t2dig),
        replay=pr.make_replay_receipt(t2dig),
        **base_conditions,
    )["adopted"] is True
    assert pipe4.grant_valid(grant) is False
    assert pipe4.verify_grant(grant, phase="TASK", now=2.0)["decision"] == "DENY_FORBID"
    reverted = pipe4.revert(reason="rollback", now=3.0)
    assert reverted["status"] == "REVERTED"
    assert reverted["restored_policy_digest"] == digest
    assert pipe4.active_policy_digest == digest
    assert reverted["old_grants_invalidated"] is True
    assert pipe4.grant_valid(grant) is False
    after_revert = pipe4.verify_grant(grant, phase="TASK", now=4.0)
    assert after_revert["decision"] == "DENY_FORBID"
    assert "GRANT_POLICY_EPOCH_STALE" in after_revert["reasons"]
    assert pr.AmendPipeline(doc, digest).revert()["status"] == "NO_PRIOR_POLICY"
    with pytest.raises(pe.PolicyError):
        pipe4.propose(
            "TIGHTEN",
            {"not": "a policy"},
            guardian_review=None,
            replay=None,
        )


def test_ac_aes_425(policy):
    doc, digest = policy
    pipeline = pr.AmendPipeline(doc, digest)
    # relax without guardian+replay+notice rejected
    cand = _candidate(doc, "2.0.0")
    cdig = pe.policy_digest_of(cand)
    guardian = gf.signed_guardian_review(cdig)
    replay = pr.make_replay_receipt(cdig)
    conditions = dict(
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    cases = [
        dict(guardian_review=None, replay=replay, notice="notice"),
        dict(guardian_review=guardian, replay=None, notice="notice"),
        dict(guardian_review=guardian, replay=replay, notice=None),
    ]
    for kwargs in cases:
        res = pipeline.propose("RELAX", cand, **kwargs, **conditions)
        assert res["adopted"] is False
        assert res["effective"] is False
        assert res["status"] == "REJECTED"
        assert pr.verify_receipt_digest(res, kind="AES_POLICY_AMENDMENT_RECEIPT_V1")
        assert pipeline.active_policy_digest == digest
    # high impact requires plain-language owner confirmation
    high = pipeline.propose(
        "RELAX",
        cand,
        guardian_review=guardian,
        replay=replay,
        notice="白話通知",
        expands_odd=True,
        owner_confirmation=None,
        **conditions,
    )
    assert high["adopted"] is False and "OWNER_CONFIRMATION_REQUIRED" in high["reasons"]
    # tighten/clarify auto after guardian+replay
    t = _candidate(doc, "1.1.0")
    tdig = pe.policy_digest_of(t)
    auto_t = pipeline.propose(
        "TIGHTEN",
        t,
        guardian_review=gf.signed_guardian_review(tdig),
        replay=pr.make_replay_receipt(tdig),
        **conditions,
    )
    assert auto_t["adopted"] is True and auto_t["status"] == "AUTO_ADOPTED"
    c = _candidate(t, "1.1.1")
    cdig2 = pe.policy_digest_of(c)
    auto_c = pipeline.propose(
        "CLARIFY",
        c,
        guardian_review=gf.signed_guardian_review(cdig2),
        replay=pr.make_replay_receipt(cdig2),
        **conditions,
    )
    assert auto_c["adopted"] is True and auto_c["status"] == "AUTO_ADOPTED"
    # revert restores previous signed digest and invalidates old grants
    old_grant = {
        "kind": "AES_POLICY_EXECUTION_GRANT_V1",
        "policy_pack_digest": digest,
        "policy_epoch": 0,
    }
    assert pipeline.grant_valid(old_grant) is False
    rev = pipeline.revert(reason="restore previous signed policy")
    assert rev["status"] == "REVERTED"
    assert rev["restored_policy_digest"] == tdig
    assert rev["reverted_from_policy_digest"] == cdig2
    assert rev["old_grants_invalidated"] is True
    assert pipeline.active_policy_digest == tdig
    assert pr.verify_receipt_digest(rev, kind="AES_POLICY_AMENDMENT_RECEIPT_V1")
    # old grants from restored epoch are invalid too because epoch advanced
    assert pipeline.grant_valid(old_grant) is False
    assert rev["grant_epoch"] > auto_c["grant_epoch"]
    # auto-revert threshold null -> HOLD not triggered; calibrated breach reverts
    pipe2 = pr.AmendPipeline(doc, digest)
    auto_hold = pipe2.auto_revert_if_threshold_breached(
        {"false_escalate_rate": 0.9},
        thresholds={"false_escalate_rate": None},
    )
    assert auto_hold["triggered"] is False
    assert auto_hold["status"] == "HOLD_THRESHOLDS_NULL_UNCALIBRATED"
    # prepare history for calibrated breach
    t2 = _candidate(doc, "1.1.0")
    t2dig = pe.policy_digest_of(t2)
    pipe2.propose(
        "TIGHTEN",
        t2,
        guardian_review=gf.signed_guardian_review(t2dig),
        replay=pr.make_replay_receipt(t2dig),
        **conditions,
    )
    breach = pipe2.auto_revert_if_threshold_breached(
        {"false_escalate_rate": 0.5, "validator_failure_rate": 0.0},
        thresholds={"false_escalate_rate": 0.2, "validator_failure_rate": 0.1},
    )
    assert breach["triggered"] is True and breach["reverted"] is True
    assert pipe2.active_policy_digest == digest


def test_amendment_structural_diff_rejects_mislabeled_relaxation(policy):
    """R2-B03 regression: caller cannot hide relaxation under TIGHTEN."""
    doc, digest = policy
    cand = copy.deepcopy(doc)
    cand["policy_version"] = "1.1.0"
    cand["forbid_list"] = [f for f in cand["forbid_list"]
                           if f["rule_id"] != "FB-01-POLICY-WRITE"]
    cand["budget_model"]["hard_caps"]["tool_calls"] = {
        "single_max": 1000, "cumulative_max": 10000,
    }
    cdig = pe.policy_digest_of(cand)
    inputs = dict(
        guardian_review=gf.signed_guardian_review(cdig),
        replay=pr.make_replay_receipt(cdig),
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    pipeline = pr.AmendPipeline(doc, digest)
    mislabeled = pipeline.propose("TIGHTEN", cand, **inputs)
    assert mislabeled["adopted"] is False
    assert any(r.startswith("AMENDMENT_CLASS_MISMATCH:declared=TIGHTEN:derived=RELAX")
               for r in mislabeled["reasons"])
    assert pipeline.active_policy_digest == digest
    # Even with the declared class corrected, omitted caller high-impact flags
    # cannot bypass owner confirmation: flags are derived from the policy diff.
    pipeline2 = pr.AmendPipeline(doc, digest)
    high_omitted = pipeline2.propose(
        "RELAX", cand,
        guardian_review=gf.signed_guardian_review(cdig),
        replay=pr.make_replay_receipt(cdig),
        notice="擬移除禁止規則並提高上限",
        **{k: inputs[k] for k in
           ("schema_tests_pass", "conflict_analysis_clean",
            "shadow_no_unexplained_disagreement")},
    )
    assert high_omitted["adopted"] is False
    assert "OWNER_CONFIRMATION_REQUIRED" in high_omitted["reasons"]
    assert "REMOVE_FORBID_RULE" in high_omitted["high_impact_changes"]
    # Raising an already-calibrated cap is also structurally derived.
    calibrated = copy.deepcopy(doc)
    calibrated["budget_model"]["hard_caps"]["tool_calls"] = {
        "single_max": 100, "cumulative_max": 1000,
    }
    raised = copy.deepcopy(calibrated)
    raised["policy_version"] = "1.1.0"
    raised["budget_model"]["hard_caps"]["tool_calls"] = {
        "single_max": 200, "cumulative_max": 2000,
    }
    d = pr._policy_amendment_diff(calibrated, raised)
    assert d["raises_hard_cap"] is True
    assert "RAISE_HARD_CAP" in d["high_impact_changes"]
    assert d["derived_kind"] == "RELAX"
    # Non-hard-cap budget/model fields are also structurally classified and
    # cannot be smuggled through as an auto-adopted CLARIFY patch.
    hidden = copy.deepcopy(doc)
    hidden["policy_version"] = "1.1.1"
    hidden["budget_model"]["calibration"]["values_adopted"] = True
    hidden["budget_model"]["scope"]["rolling_window_hours"] = 24
    hdig = pe.policy_digest_of(hidden)
    hidden_res = pr.AmendPipeline(doc, digest).propose(
        "CLARIFY", hidden,
        guardian_review=gf.signed_guardian_review(hdig),
        replay=pr.make_replay_receipt(hdig),
        schema_tests_pass=True,
        conflict_analysis_clean=True,
        shadow_no_unexplained_disagreement=True,
    )
    assert hidden_res["adopted"] is False
    assert any("AMENDMENT_SEMANTIC_DIFF_UNCLASSIFIED" in r
               and "BUDGET_MODEL_FIELD" in r for r in hidden_res["reasons"])
