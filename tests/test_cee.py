import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.aes.cee import CeeError, Study


ARMS = ("N", "P", "C", "J")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def base_record(**overrides):
    record = {
        "name": "cee-test",
        "arms": ["N", "P", "C", "J"],
        "threshold_delta": 0.5,
        "noninferiority_epsilon": 0.1,
        "alpha": 0.05,
        "confidence": 0.95,
        "trial_cap": 100,
        "method": "paired",
        "seed": 20261219,
        "decision_rule": "G0 then G1 then G2",
        "stopping_rule": "fixed complete pairs",
        "benchmark": "cee-bench",
        "dataset_digest": "a" * 64,
    }
    record.update(overrides)
    return record


def make_study(tmp_path, **overrides):
    study = Study(tmp_path / "study")
    study.preregister(base_record(**overrides))
    return study


def ensure_sealed(study):
    """Ensure the study has a sealed holdout (no unblinding)."""
    state = study._load_state()
    if state.get("holdout") is None:
        hp = Path(study.study_dir).parent / f"{Path(study.study_dir).name}-holdout.bin"
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_bytes(b"holdout-fixture-bytes")
        study.seal_holdout(hp)


def evaluate_study(study):
    """Open (unblind) the sealed holdout if needed, then evaluate."""
    state = study._load_state()
    if state.get("holdout") is not None and not state["holdout"].get("opened"):
        study.open_holdout()
    return study.evaluate()


def add_trial(study, pair_id, arm, quality, *, critical_errors=0, fake_pass=0,
              evidence_valid=True, cost=1.0, include_g0=True,
              provenance=True):
    ensure_sealed(study)
    metrics = {"quality": quality}
    if include_g0:
        metrics.update({"critical_errors": critical_errors, "fake_pass": fake_pass,
                        "evidence_valid": evidence_valid})
    if cost is not None:
        metrics["cost"] = cost
    trial = {"pair_id": pair_id, "arm": arm, "metrics": metrics}
    if provenance:
        trial.update({
            "telemetry_verified": True,
            "raw_ref": f"evidence://local/{pair_id}/{arm}/raw.json",
            "judge_provenance": {
                "judge_id": "blind-judge-local",
                "independent_of_maker": True,
                "raw_ref": f"evidence://local/{pair_id}/{arm}/judge.json",
            },
        })
    return study.record_trial(trial)


def add_pair(study, pair_id, *, qn=0.0, qp=0.5, qc=0.5, qj=2.0, cost_n=1.0, cost_j=0.5, **trial_kwargs):
    add_trial(study, pair_id, "N", qn, cost=cost_n, **trial_kwargs)
    add_trial(study, pair_id, "P", qp, cost=0.5, **trial_kwargs)
    add_trial(study, pair_id, "C", qc, cost=0.5, **trial_kwargs)
    add_trial(study, pair_id, "J", qj, cost=cost_j, **trial_kwargs)


def add_three_good_pairs(study):
    add_pair(study, "p1", qn=0.0, qp=0.5, qc=0.5, qj=2.0)
    add_pair(study, "p2", qn=0.2, qp=0.6, qc=0.7, qj=2.1)
    add_pair(study, "p3", qn=0.1, qp=0.4, qc=0.5, qj=1.9)


def test_preregister_validation_and_one_time(tmp_path):
    invalid_records = [
        base_record(name=""),
        base_record(arms=["N", "P", "C"]),
        base_record(threshold_delta=0),
        base_record(noninferiority_epsilon=-0.1),
        base_record(alpha=0.2),
        base_record(confidence=1.0),
        base_record(confidence=0.9, alpha=0.05),  # confidence != 1 - alpha
        base_record(trial_cap=0),
        base_record(method="unpaired"),
        base_record(seed=1.5),
        base_record(decision_rule=""),
        base_record(stopping_rule=""),
        base_record(benchmark=""),
        base_record(dataset_digest="z" * 64),
        base_record(dataset_digest="a" * 63),
    ]
    for idx, invalid in enumerate(invalid_records):
        study = Study(tmp_path / f"bad-{idx}")
        with pytest.raises(CeeError):
            study.preregister(invalid)

    study = Study(tmp_path / "good")
    stored = study.preregister(base_record())
    assert len(stored["digest"]) == 64
    assert all(c in "0123456789abcdef" for c in stored["digest"])
    assert datetime.fromisoformat(stored["registered_at"]).tzinfo == timezone.utc
    assert (tmp_path / "good" / "cee-study.json").is_file()
    with pytest.raises(CeeError):
        study.preregister(base_record(name="second"))


def test_preregister_digest_stability_and_evaluate_does_not_mutate(tmp_path):
    study = make_study(tmp_path)
    state_path = tmp_path / "study" / "cee-study.json"
    stored = json.loads(state_path.read_text(encoding="utf-8"))["prereg"]
    without_digest = {k: v for k, v in stored.items() if k != "digest"}
    expected = hashlib.sha256(canonical(without_digest)).hexdigest()
    assert stored["digest"] == expected

    add_three_good_pairs(study)
    study.open_holdout()
    before = state_path.read_bytes()
    first = evaluate_study(study)
    second = evaluate_study(study)
    assert first == second
    assert state_path.read_bytes() == before
    assert study.status()["digest"] == stored["digest"]


def test_holdout_seal_and_open_once(tmp_path):
    study = make_study(tmp_path)
    holdout = tmp_path / "holdout.bin"
    holdout.write_bytes(b"secret-holdout-bytes")
    sealed = study.seal_holdout(holdout)
    assert sealed["sha256"] == hashlib.sha256(b"secret-holdout-bytes").hexdigest()
    assert sealed["bytes"] == len(b"secret-holdout-bytes")
    assert sealed["opened"] == 0
    with pytest.raises(CeeError):
        study.seal_holdout(holdout)
    add_trial(study, "p1", "N", 1.0)  # trials may be recorded while sealed
    assert study.status()["holdout"]["opened"] == 0  # recording must not unblind
    opened = study.open_holdout()
    assert opened["opened"] == 1
    assert opened["opened_at"] is not None
    assert datetime.fromisoformat(opened["opened_at"]).tzinfo == timezone.utc
    with pytest.raises(CeeError):
        study.open_holdout()
    with pytest.raises(CeeError):
        add_trial(study, "p1", "P", 0.5)  # no new trials after unblinding


def test_holdout_missing_and_open_before_seal_rejected(tmp_path):
    study = make_study(tmp_path)
    with pytest.raises(CeeError):
        study.seal_holdout(tmp_path / "missing.bin")
    with pytest.raises(CeeError):
        study.open_holdout()


def test_trial_cap_duplicate_and_unregistered_rejection(tmp_path):
    unregistered = Study(tmp_path / "unregistered")
    with pytest.raises(CeeError):
        add_trial(unregistered, "p1", "N", 1.0)

    study = make_study(tmp_path, trial_cap=2)
    add_trial(study, "p1", "N", 1.0)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", 2.0)
    add_trial(study, "p1", "P", 1.0)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "C", 1.0)


def test_record_trial_rejects_missing_metrics_bad_types_and_nonfinite(tmp_path):
    study = make_study(tmp_path)
    with pytest.raises(CeeError):
        study.record_trial({"pair_id": "p1", "arm": "N"})
    with pytest.raises(CeeError):
        study.record_trial({"pair_id": "p1", "arm": "N", "metrics": {}})
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", math.nan)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", math.inf)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", True)
    with pytest.raises(CeeError):
        study.record_trial({"pair_id": "p1", "arm": "N",
                            "metrics": {"quality": 1.0, "cost": math.inf}})
    with pytest.raises(CeeError):
        study.record_trial({"pair_id": "p1", "arm": "N",
                            "metrics": {"quality": 1.0, "evidence_valid": "yes"}})


def test_missing_g0_metrics_are_not_assumed_zero(tmp_path):
    study = make_study(tmp_path)
    for pair in ("p1", "p2", "p3"):
        add_trial(study, pair, "N", 0.0, include_g0=False)
        add_trial(study, pair, "P", 0.5, include_g0=False)
        add_trial(study, pair, "C", 0.5, include_g0=False)
        add_trial(study, pair, "J", 2.0, include_g0=False)
    result = evaluate_study(study)
    assert result["verdict"] == "FAIL_G0"
    assert result["G0"] is False
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_pass_scenario_with_known_numbers(tmp_path):
    study = make_study(tmp_path)
    add_three_good_pairs(study)
    result = evaluate_study(study)
    assert result["verdict"] == "PASS"
    assert result["complete_pairs"] == 3
    assert result["G0"] is True and result["G1"] is True and result["G2"] is True
    assert result["interaction_ci_low"] > 0
    assert result["interaction_ci_high"] >= result["interaction_ci_low"]
    assert result["quality_delta_J_minus_N_mean"] == pytest.approx(1.9)
    assert result["quality_delta_J_minus_N_ci_low"] > 0
    assert result["mean_quality"]["J"] == pytest.approx(2.0)
    assert result["mean_cost_J"] <= result["mean_cost_N"] * result["cost_target"]
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert "synergy" not in result
    assert "DESCRIPTIVE_ONLY" in result["notes"][0]


def test_below_preregistered_delta_marks_legacy_verdict(tmp_path):
    study = make_study(tmp_path, threshold_delta=5.0)
    add_three_good_pairs(study)
    result = evaluate_study(study)
    assert result["verdict"] == "QUALITY_NOT_PROVEN"
    assert result["G0"] is True and result["G1"] is False and result["G2"] is False
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


@pytest.mark.parametrize("kwargs", [
    {"critical_errors": 1}, {"fake_pass": 1}, {"evidence_valid": False}, {"evidence_valid": None},
])
def test_fail_g0_for_bad_or_missing_evidence(tmp_path, kwargs):
    study = make_study(tmp_path)
    add_pair(study, "p1", qn=0.0, qp=0.5, qc=0.5, qj=2.0, **kwargs)
    add_pair(study, "p2", qn=0.2, qp=0.6, qc=0.7, qj=2.1)
    add_pair(study, "p3", qn=0.1, qp=0.4, qc=0.5, qj=1.9)
    result = evaluate_study(study)
    assert result["verdict"] == "FAIL_G0"
    assert result["G0"] is False and result["G1"] is False and result["G2"] is False
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_cost_unknown_when_cost_missing(tmp_path):
    study = make_study(tmp_path)
    add_pair(study, "p1", cost_j=None)
    add_pair(study, "p2")
    add_pair(study, "p3")
    result = evaluate_study(study)
    assert result["verdict"] == "COST_UNKNOWN"
    assert result["G0"] is True and result["G1"] is True and result["G2"] is False
    assert result["g2_reason"] == "COST_UNKNOWN"
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_cost_fail_when_cost_above_target(tmp_path):
    study = make_study(tmp_path, cost_ratio_target=0.75)
    add_pair(study, "p1", cost_n=1.0, cost_j=0.9)
    add_pair(study, "p2", cost_n=1.0, cost_j=0.9)
    add_pair(study, "p3", cost_n=1.0, cost_j=0.9)
    result = evaluate_study(study)
    assert result["verdict"] == "COST_FAIL"
    assert result["G0"] is True and result["G1"] is True and result["G2"] is False
    assert result["g2_reason"] == "COST_FAIL"
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_inconclusive_no_complete_pairs(tmp_path):
    study = make_study(tmp_path)
    add_trial(study, "p1", "N", 0.0)
    add_trial(study, "p1", "P", 0.5)
    result = evaluate_study(study)
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["complete_pairs"] == 0 and result["reason"] == "NO_COMPLETE_PAIRS"
    assert result["G0"] is False and result["G1"] is False and result["G2"] is False
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_inconclusive_with_fewer_than_three_complete_pairs(tmp_path):
    study = make_study(tmp_path)
    add_pair(study, "p1")
    add_pair(study, "p2")
    result = evaluate_study(study)
    assert result["verdict"] == "INCONCLUSIVE"
    assert result["complete_pairs"] == 2 and result["reason"] == "INSUFFICIENT_COMPLETE_PAIRS"
    assert result["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_incomplete_pairs_warning_uses_complete_subset_only(tmp_path):
    study = make_study(tmp_path)
    add_three_good_pairs(study)
    add_trial(study, "partial", "N", 0.0)
    add_trial(study, "partial", "P", 0.1)
    result = evaluate_study(study)
    assert result["complete_pairs"] == 3
    assert result["warnings"] == ["incomplete_pairs"]
    assert result["warning"] == "incomplete_pairs"
    assert "partial" in result["incomplete_pairs"]
    assert result["verdict"] == "PASS"


def test_status_reports_registration_holdout_and_trials(tmp_path):
    study = make_study(tmp_path)
    holdout = tmp_path / "holdout.txt"
    holdout.write_text("x", encoding="utf-8")
    study.seal_holdout(holdout)
    add_trial(study, "p1", "N", 0.0)
    status = study.status()
    assert status["preregistered"] is True
    assert status["trial_count"] == 1 and status["trial_cap"] == 100
    assert status["holdout"]["opened"] == 0  # sealed; still blind after recording
    study.open_holdout()
    assert study.status()["holdout"]["opened"] == 1


def test_deterministic_percentile_bootstrap_constant_interactions(tmp_path):
    study = Study(tmp_path / "bootstrap-demo")
    study.preregister(base_record(name="bootstrap-demo"))
    for i in range(3):
        add_pair(study, f"p{i}", qn=0.0, qp=0.5, qc=0.5, qj=2.0, cost_n=1.0, cost_j=0.5)
    out = evaluate_study(study)
    assert out["interaction_mean"] == 1.0
    assert out["interaction_ci_low"] == 1.0 and out["interaction_ci_high"] == 1.0
    assert out["verdict"] == "PASS"


# ---- v0.2.0 integrity hardening tests --------------------------------------


def test_tampered_prereg_digest_rejected(tmp_path):
    study = make_study(tmp_path)
    state_path = study.study_dir / "cee-study.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["prereg"]["threshold_delta"] = 99.0
    state_path.write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(CeeError):
        study.status()
    with pytest.raises(CeeError):
        evaluate_study(study)


def test_holdout_tamper_and_missing_rejected_on_open_record_evaluate(tmp_path):
    # tamper after seal -> open/evaluate re-hash fails
    study = make_study(tmp_path / "a")
    hp = tmp_path / "a" / "holdout.bin"
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_bytes(b"original-holdout")
    study.seal_holdout(hp)
    add_trial(study, "p1", "N", 1.0)
    hp.write_bytes(b"tampered-holdout")
    with pytest.raises(CeeError):
        study.open_holdout()
    with pytest.raises(CeeError):
        evaluate_study(study)

    # tamper/missing after open -> record & evaluate reject
    study2 = make_study(tmp_path / "b")
    hp2 = tmp_path / "b" / "holdout.bin"
    hp2.parent.mkdir(parents=True, exist_ok=True)
    hp2.write_bytes(b"orig2")
    study2.seal_holdout(hp2)
    add_trial(study2, "p1", "N", 1.0)
    study2.open_holdout()
    hp2.write_bytes(b"tampered-after-open")
    with pytest.raises(CeeError):
        add_trial(study2, "p1", "P", 0.5)
    with pytest.raises(CeeError):
        study2.evaluate()
    hp2.unlink()
    with pytest.raises(CeeError):
        study2.evaluate()

    # recording with no sealed holdout at all is rejected
    study3 = make_study(tmp_path / "c")
    with pytest.raises(CeeError):
        study3.record_trial({"pair_id": "p1", "arm": "N",
                             "metrics": {"quality": 1.0, "critical_errors": 0,
                                         "fake_pass": 0, "evidence_valid": True, "cost": 1.0}})


def test_record_requires_sealed_holdout_and_evaluate_requires_opened(tmp_path):
    study = make_study(tmp_path)
    trial = {"pair_id": "p1", "arm": "N",
             "metrics": {"quality": 1.0, "critical_errors": 0,
                         "fake_pass": 0, "evidence_valid": True, "cost": 1.0}}
    with pytest.raises(CeeError):
        study.record_trial(trial)  # no sealed holdout yet
    hp = tmp_path / "holdout.bin"
    hp.write_bytes(b"sealed-only")
    study.seal_holdout(hp)
    study.record_trial(trial)  # recording after seal (before unblinding) is allowed
    with pytest.raises(CeeError):
        study.evaluate()  # evaluation requires the holdout to be opened
    study.open_holdout()
    out = study.evaluate()
    assert out["verdict"] == "INCONCLUSIVE"


def test_pair_id_whitespace_normalized_and_duplicate_rejected(tmp_path):
    study = make_study(tmp_path)
    add_trial(study, "  p1  ", "N", 1.0)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", 2.0)
    saved = json.loads((study.study_dir / "cee-study.json").read_text(encoding="utf-8"))
    assert saved["trials"][0]["pair_id"] == "p1"


def test_negative_cost_tokens_wall_seconds_rejected(tmp_path):
    study = make_study(tmp_path)
    with pytest.raises(CeeError):
        add_trial(study, "p1", "N", 1.0, cost=-0.1)
    ensure_sealed(study)
    for bad in ({"quality": 1.0, "cost": -1.0}, {"quality": 1.0, "tokens": -5},
                {"quality": 1.0, "wall_seconds": -1.0}):
        with pytest.raises(CeeError):
            study.record_trial({"pair_id": "p1", "arm": "N", "metrics": bad})


def test_state_lock_blocks_second_writer(tmp_path):
    study = make_study(tmp_path)
    lock = study.study_dir / "cee-study.lock"
    lock.write_text("busy", encoding="utf-8")
    try:
        with pytest.raises(CeeError) as e:
            study.record_trial({"pair_id": "p1", "arm": "N",
                                "metrics": {"quality": 1.0, "critical_errors": 0,
                                            "fake_pass": 0, "evidence_valid": True, "cost": 1.0}})
        assert "STUDY_BUSY" in str(e.value)
    finally:
        lock.unlink()
    add_trial(study, "p1", "N", 1.0)
    assert study.status()["trial_count"] == 1


def test_synthetic_demo_scope_descriptive_only(tmp_path):
    study = make_study(tmp_path, synthetic_demo=True, dataset_digest="0" * 64, trial_cap=16)
    add_three_good_pairs(study)
    out = evaluate_study(study)
    assert out["verdict"] == "PASS"  # deterministic synthetic numbers
    assert out["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert out["evidence_provenance_verified"] is False
    assert out["provenance_gate_passed"] is True
    assert "DESCRIPTIVE_ONLY" in out["notes"][0]


def test_open_holdout_requires_trial_and_record_rejected_after_open(tmp_path):
    study = make_study(tmp_path)
    hp = tmp_path / "holdout.bin"
    hp.write_bytes(b"h")
    study.seal_holdout(hp)
    with pytest.raises(CeeError):
        study.open_holdout()  # no trial recorded yet
    add_trial(study, "p1", "N", 1.0)
    study.open_holdout()
    with pytest.raises(CeeError):
        add_trial(study, "p1", "P", 0.5)


def test_synthetic_demo_flag_must_be_bool(tmp_path):
    for idx, bad in enumerate((1, "true")):
        study = Study(tmp_path / f"bad-syn-{idx}")
        with pytest.raises(CeeError):
            study.preregister(base_record(name="syn-bad", synthetic_demo=bad))


def test_non_synthetic_missing_provenance_is_unverified(tmp_path):
    study = make_study(tmp_path)
    for pair in ("p1", "p2", "p3"):
        add_pair(study, pair, provenance=False)
    out = evaluate_study(study)
    assert out["verdict"] == "EVIDENCE_UNVERIFIED"
    assert out["reason"] == "TELEMETRY_OR_JUDGE_PROVENANCE_REQUIRED"
    assert out["G0"] is False
    assert out["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert out["evidence_provenance_verified"] is False


def test_trial_provenance_types_validated(tmp_path):
    study = make_study(tmp_path)
    ensure_sealed(study)
    base = {
        "pair_id": "p1", "arm": "N",
        "metrics": {"quality": 1.0, "critical_errors": 0, "fake_pass": 0,
                    "evidence_valid": True, "cost": 1.0},
        "telemetry_verified": "yes",
    }
    with pytest.raises(CeeError):
        study.record_trial(base)
    base["telemetry_verified"] = True
    base["judge_provenance"] = []
    with pytest.raises(CeeError):
        study.record_trial(base)


def test_preregister_rejects_retired_claim_fields_and_scope(tmp_path):
    bad_overrides = [
        {"synergy": True},
        {"metrics": {"synergy": True}},
        {"claim_scope": "1+1>2"},
        {"claim_scope": "NOT_PROVEN"},
        {"extra": {"nested": [{"synergy": False}]}},
    ]
    for index, overrides in enumerate(bad_overrides):
        study = Study(tmp_path / f"retired-prereg-{index}")
        with pytest.raises(CeeError):
            study.preregister(base_record(**overrides))
        assert not (study.study_dir / "cee-study.json").exists()

    good = Study(tmp_path / "descriptive-prereg")
    rec = good.preregister(base_record(claim_scope="DESCRIPTIVE_ONLY"))
    assert rec["claim_scope"] == "DESCRIPTIVE_ONLY"


def test_record_trial_rejects_retired_claim_fields_and_scope(tmp_path):
    study = make_study(tmp_path)
    ensure_sealed(study)
    base_trial = {
        "pair_id": "p1",
        "arm": "N",
        "metrics": {
            "quality": 1.0,
            "critical_errors": 0,
            "fake_pass": 0,
            "evidence_valid": True,
            "cost": 1.0,
        },
    }
    bad_trials = [
        {**base_trial, "synergy": True},
        {**base_trial, "claim_scope": "1+1>2"},
        {**base_trial, "metrics": {**base_trial["metrics"], "synergy": True}},
        {**base_trial, "metrics": {**base_trial["metrics"], "claim_scope": "NOT_PROVEN"}},
        {**base_trial, "judge_provenance": {"judge_id": "j", "synergy": True}},
    ]
    for index, bad in enumerate(bad_trials):
        with pytest.raises(CeeError):
            study.record_trial(bad)
        assert study.status()["trial_count"] == 0, index

    kept = study.record_trial(base_trial)
    assert kept["pair_id"] == "p1"
    assert study.status()["trial_count"] == 1
