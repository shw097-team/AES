import copy

from aes.r21 import convergence as C
from aes.r21 import gate_router as GR
from aes.r21 import replay as R


def _graph(n=6):
    return {
        "graph_digest": "s" * 64,
        "nodes": [{"id": f"case:AC-{i}", "kind": "CASE", "case_id": f"AC-{i}",
                   "status": "MAPPED", "owner_files": [f"src/mod_{i}.py"]}
                  for i in range(n)],
    }


def _sample(i: int, n: int = 6):
    graph = _graph(n)
    proposal = GR.route_change({
        "changed_files": [f"src/mod_{i % n}.py"], "graph": graph, "mode": "shadow",
    })
    full_run = {"failed_checks": [{"id": f"AC-{i % n}", "severity": "high"}]}
    return {"proposal": proposal, "full_run": full_run}


def _calibrated_model():
    return {
        "calibration": {"values_adopted": True,
                        "source_receipt_digest": "c" * 64,
                        "status": "CALIBRATED_BY_G0_RECEIPT"},
        "fixed_safety_invariants": {
            "high_severity_false_allow": 0,
            "high_severity_false_negative": 0,
            "historical_high_risk_replay_percent": 100,
            "unexplained_shadow_disagreement": 0,
        },
        "tunable_thresholds": {
            "sample_count": 30, "release_cycles": 2,
            "unexplained_shadow_disagreements": 0,
        },
    }


def _policy_model():
    return C.read_json(C.r21_artifacts_root() / "policy" / "policy_pack.v1.0.admitted.json")["activation_model"]


def test_wp_wp_01e2():
    samples = [_sample(i) for i in range(35)]
    replay = R.replay_corpus()
    assert replay["high_severity_recall"] == 1.0
    # uncalibrated policy activation_model (null thresholds) keeps shadow/HOLD
    report = GR.calibrate_shadow(samples, activation_model=_policy_model(),
                                 class_id="AFFECTED",
                                 replay_recall=replay["high_severity_recall"])
    assert report["shadow_samples"] == 35
    assert report["high_severity_false_negative"] == 0
    assert report["shadow_full_false_negative_rate"] == 0.0
    assert report["high_severity_replay_recall"] == 1.0
    assert report["force_full"] is False
    assert report["activation"]["decision"] == "HOLD"
    assert report["activation"]["sealed"] is True
    assert report["decision"] == "SHADOW"
    assert report["per_tier_disagreements_by_severity"]
    # calibrated sealed per-class model + enough samples -> ACCEPT/promotable
    cal = GR.calibrate_shadow(samples, activation_model=_calibrated_model(),
                              class_id="AFFECTED",
                              replay_recall=replay["high_severity_recall"])
    assert cal["activation"]["decision"] == "ACCEPT"
    assert cal["decision"] == "PROMOTABLE"
    assert cal["force_full"] is False
    # any high-severity miss auto-forces FULL and opens regression + shadow
    bad_sample = {
        "proposal": GR.route_change({"changed_files": ["src/mod_0.py"],
                                     "graph": _graph(), "mode": "shadow"}),
        "full_run": {"failed_checks": [{"id": "AC-1", "severity": "high"}]},
    }
    bad = GR.calibrate_shadow(samples[:5] + [bad_sample],
                              activation_model=_calibrated_model(),
                              class_id="AFFECTED", replay_recall=1.0)
    assert bad["high_severity_false_negative"] == 1
    assert bad["force_full"] is True and bad["regression_required"] is True
    assert bad["decision"] == "SHADOW"
    assert bad["activation"]["decision"] == "HOLD"
    assert "HIGH_SEVERITY_FALSE_NEGATIVE_NONZERO" in bad["activation"]["reasons"]
    # any unresolved shadow disagreement keeps shadow too
    disagree = {
        "proposal": GR.route_change({"changed_files": ["src/mod_0.py"],
                                     "graph": _graph(), "mode": "shadow"}),
        "full_run": {"failed_checks": [{"id": "AC-2", "severity": "low"}]},
    }
    rep_dis = GR.calibrate_shadow([disagree], activation_model=_calibrated_model(),
                                  class_id="AFFECTED", replay_recall=1.0)
    assert rep_dis["false_negative_total"] == 1
    assert rep_dis["decision"] == "SHADOW"
    assert rep_dis["activation"]["decision"] == "HOLD"
    # shadow always runs FULL; cache hit cannot suppress shadow full
    d = GR.route_change({"changed_files": ["src/mod_0.py"], "graph": _graph(),
                         "mode": "shadow", "cache_hit": True})
    assert d["tier"] == "FULL" and d["shadow_full_executed"] is True
    assert d["cache_hit_ignored_for_shadow"] is True
    assert d["fresh_fsar_required"] is True


def test_ac_aes_337():
    corpus = R.FROZEN_CORPUS
    cats = {c["category"] for c in corpus["cases"]}
    for required in ("FALSE_COMPLETION", "FORGED_DIGEST", "FORGED_QUOTE",
                     "MISSING_FINDING", "SEVERITY_ALLOWLIST", "UNKNOWN_DEPENDENCY",
                     "CRLF_BOM", "CACHE_TAMPER", "DOCS_ONLY_CHORE"):
        assert required in cats, required
    assert 20 <= len(corpus["cases"]) <= 50
    for c in corpus["cases"]:
        assert len(c["source_hash"]) == 64
        assert c["expected_verdict"]
    assert corpus["frozen"] is True and R.verify_frozen_corpus(corpus) == []
    assert any(c["expected_verdict"] != "ACCEPT" for c in corpus["cases"])


def test_ac_aes_338():
    samples = [_sample(i) for i in range(4)]
    report = GR.calibrate_shadow(samples, activation_model=_policy_model(),
                                 class_id="AFFECTED")
    # metrics recomputable from receipts
    receipts = report["sample_receipts"]
    assert report["shadow_samples"] == len(receipts) == 4
    for sr in receipts:
        assert C.verify_sealed_receipt(sr["comparison"])
        assert sr["comparison"]["receipt_digest"] == sr["comparison_digest"]
    assert sum(r["false_negative_count_by_severity"].get("high", 0) for r in receipts) \
        == report["high_severity_false_negative"]
    assert sum(r["unresolved_disagreement"] for r in receipts) \
        == report["false_negative_total"]
    # activation predicate reads policy activation_model; null thresholds -> HOLD
    assert report["activation"]["policy_model_digest"] == C.canonical_digest(_policy_model())
    assert report["activation"]["decision"] == "HOLD"
    assert report["activation"]["pending_g0_params"]
    assert report["decision"] == "SHADOW"
    # any high-severity miss or unresolved disagreement keeps shadow
    miss = {
        "proposal": GR.route_change({"changed_files": ["src/mod_0.py"],
                                     "graph": _graph(), "mode": "shadow"}),
        "full_run": {"failed_checks": [{"id": "AC-4", "severity": "high"}]},
    }
    r_miss = GR.calibrate_shadow([miss], activation_model=_policy_model())
    assert r_miss["force_full"] is True
    assert r_miss["decision"] == "SHADOW"
    assert r_miss["activation"]["decision"] == "HOLD"
    unresolved = {
        "proposal": GR.route_change({"changed_files": ["src/mod_0.py"],
                                     "graph": _graph(), "mode": "shadow"}),
        "full_run": {"failed_checks": [{"id": "AC-5", "severity": "medium"}]},
    }
    r_un = GR.calibrate_shadow([unresolved], activation_model=_policy_model())
    assert r_un["false_negative_total"] == 1
    assert r_un["decision"] == "SHADOW"


def test_ac_aes_339(tmp_path):
    # deleting a case from the frozen corpus must reject
    corpus = copy.deepcopy(R.FROZEN_CORPUS)
    corpus["cases"].pop()
    errs = R.verify_frozen_corpus(corpus)
    assert errs
    bad_replay = R.replay_corpus(corpus)
    assert bad_replay["ok"] is False and bad_replay["status"] == "CORPUS_INTEGRITY_FAILED"
    # filling unmeasured activation_model params with 30/2 hardcoded rejected
    model = copy.deepcopy(_policy_model())
    model["tunable_thresholds"]["sample_count"] = 30
    model["tunable_thresholds"]["release_cycles"] = 2
    v_errors = GR.validate_activation_model(model)
    assert any(e.startswith("UNMEASURED_THRESHOLD_FILLED") for e in v_errors)
    # calibrated=true without source receipt rejected
    model2 = copy.deepcopy(model)
    model2["calibration"] = {"values_adopted": True}
    assert any("CALIBRATION_RECEIPT_MISSING" in e
               for e in GR.validate_activation_model(model2))
    # changing safety invariants rejected
    model3 = copy.deepcopy(_policy_model())
    model3["fixed_safety_invariants"]["high_severity_false_negative"] = 1
    model3["fixed_safety_invariants"]["historical_high_risk_replay_percent"] = 90
    inv_errs = GR.validate_activation_model(model3)
    assert any("SAFETY_INVARIANT_WEAKENED:high_severity_false_negative" in e for e in inv_errs)
    assert any("SAFETY_INVARIANT_WEAKENED:historical_high_risk_replay_percent" in e for e in inv_errs)
    # single shadow flag controlling another shadow class rejected
    flags = {"all": True, "LIGHT": True, "EVIDENCE": False, "AFFECTED": False}
    f_errs = GR.validate_shadow_flags(flags, calibrated_classes=set())
    assert "AGGREGATE_SHADOW_FLAG_REJECTED:all" in f_errs
    assert "PER_CLASS_FLAG_UNSEALED:LIGHT" in f_errs
    good = GR.validate_shadow_flags(
        {"LIGHT": True, "EVIDENCE": False, "AFFECTED": False},
        calibrated_classes={"LIGHT"})
    assert good == []


def test_ac_aes_397():
    samples = [_sample(i) for i in range(35)]
    replay = R.replay_corpus()
    policy_model = _policy_model()
    # fixed safety invariants in policy model
    assert policy_model["fixed_safety_invariants"] == {
        "high_severity_false_allow": 0,
        "high_severity_false_negative": 0,
        "historical_high_risk_replay_percent": 100,
        "unexplained_shadow_disagreement": 0,
    }
    report = GR.calibrate_shadow(samples, activation_model=policy_model,
                                 class_id="AFFECTED",
                                 replay_recall=replay["high_severity_recall"])
    # per-tier disagreements by severity
    assert "AFFECTED" in report["per_tier_disagreements_by_severity"]
    for tier, by_sev in report["per_tier_disagreements_by_severity"].items():
        assert set(("high", "medium", "low")).issubset(by_sev)
    # zero high-severity false negative and 100% historical replay recall
    assert report["high_severity_false_negative"] == 0
    assert report["high_severity_replay_recall"] == 1.0
    assert replay["replay_false_accept"] == 0.0
    assert report["shadow_full_false_negative_rate"] == 0.0
    # promotion requires sealed per-class activation predicate; uncalibrated -> HOLD
    act = report["activation"]
    assert act["sealed"] is True and C.verify_sealed_receipt(act)
    assert act["decision"] == "HOLD"
    assert act["class_id"] == "AFFECTED"
    assert act["pending_g0_params"]
    assert report["decision"] == "SHADOW"
    # with sealed calibrated model predicate -> ACCEPT (promotion path exists)
    cal = GR.calibrate_shadow(samples, activation_model=_calibrated_model(),
                              class_id="AFFECTED",
                              replay_recall=replay["high_severity_recall"])
    assert cal["activation"]["decision"] == "ACCEPT"
    assert cal["activation"]["sealed"] is True
    assert cal["decision"] == "PROMOTABLE"
    # high-severity miss auto-forces FULL and opens regression
    miss = {
        "proposal": GR.route_change({"changed_files": ["src/mod_0.py"],
                                     "graph": _graph(), "mode": "shadow"}),
        "full_run": {"failed_checks": [{"id": "AC-5", "severity": "high"}]},
    }
    bad = GR.calibrate_shadow([miss], activation_model=_calibrated_model(),
                              class_id="AFFECTED", replay_recall=1.0)
    assert bad["force_full"] is True and bad["regression_required"] is True
    assert bad["decision"] == "SHADOW"
    # uncalibrated thresholds stay shadow/HOLD
    assert bad["activation"]["decision"] == "HOLD"
