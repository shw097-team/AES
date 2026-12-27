from aes.r21 import convergence as C
from aes.r21 import gate_router as GR
from aes.r21 import replay as R


def _graph(n=10):
    nodes = []
    for i in range(n):
        nodes.append({
            "id": f"case:AC-{i}", "kind": "CASE", "case_id": f"AC-{i}",
            "status": "MAPPED", "owner_files": [f"src/mod_{i}.py"],
        })
    return {"graph_digest": "g" * 64, "nodes": nodes}


def _accepted_activation():
    model = {
        "calibration": {"values_adopted": True},
        "fixed_safety_invariants": {
            "high_severity_false_allow": 0, "high_severity_false_negative": 0,
            "historical_high_risk_replay_percent": 100,
            "unexplained_shadow_disagreement": 0,
        },
        "tunable_thresholds": {"sample_count": 30, "release_cycles": 2,
                               "unexplained_shadow_disagreements": 0},
    }
    evidence = {"sealed": True, "samples": 35, "release_cycles": 3,
                "high_severity_false_negative": 0, "high_severity_false_allow": 0,
                "historical_high_risk_replay_percent": 100,
                "unexplained_shadow_disagreement": 0}
    return GR.activation_predicate(model, evidence, class_id="AFFECTED")


def test_wp_wp_01c():
    graph = _graph()
    # docs governed -> LIGHT proposed but shadow always FULL and fresh FSAR required
    d_docs = GR.route_change({"changed_files": ["README.md"], "graph": graph, "mode": "shadow"})
    assert d_docs["proposed_tier"] == "LIGHT"
    assert d_docs["tier"] == "FULL" and d_docs["shadow_full_executed"] is True
    assert d_docs["fresh_fsar_required"] is True
    assert d_docs["reason"] and d_docs["reason_codes"]
    assert len(d_docs["selected_checks"]) == 10
    assert "GOVERNED_DOC_FRESH_FSAR_STILL_REQUIRED" in d_docs["reason_codes"]
    # derived evidence -> EVIDENCE proposed
    d_ev = GR.route_change({"changed_files": ["evidence/run/new.json"], "graph": graph,
                            "mode": "shadow"})
    assert d_ev["proposed_tier"] == "EVIDENCE"
    assert d_ev["tier"] == "FULL"
    # mapped code -> AFFECTED proposed with subset
    d_code = GR.route_change({"changed_files": ["src/mod_3.py"], "graph": graph,
                              "mode": "shadow"})
    assert d_code["proposed_tier"] == "AFFECTED"
    assert d_code["proposed_subset"] == ["AC-3"]
    assert d_code["tier"] == "FULL"
    assert d_code["shadow_full_executed"] is True
    assert [x["id"] for x in d_code["excluded_checks"]] == [f"AC-{i}" for i in range(10) if i != 3]
    # negative: unknown graph -> FULL
    d_unknown = GR.route_change({"changed_files": ["src/mod_3.py"], "mode": "shadow"})
    assert d_unknown["proposed_tier"] == "FULL"
    assert "UNKNOWN_GRAPH" in d_unknown["forced_full_reasons"]
    # negative: critical path -> FULL
    d_crit = GR.route_change({"changed_files": ["src/aes/full_scope.py"], "graph": graph,
                              "mode": "shadow"})
    assert d_crit["proposed_tier"] == "FULL"
    assert "CRITICAL_PATH" in d_crit["forced_full_reasons"]
    # negative: shipped doc inside release ZIP is a product change, never LIGHT
    d_shipped = GR.route_change({"changed_files": ["release/aes-1.1.2-plugin.zip"],
                                 "graph": graph, "mode": "shadow"})
    assert d_shipped["proposed_tier"] == "FULL"
    assert "SHIPPED_ARTIFACT_PRODUCT_CHANGE" in d_shipped["forced_full_reasons"]
    d_shipped2 = GR.route_change({"changed_files": ["README.md"], "graph": graph,
                                  "shipped_paths": ["README.md"], "mode": "shadow"})
    assert d_shipped2["proposed_tier"] == "FULL"
    assert "SHIPPED_ARTIFACT_PRODUCT_CHANGE" in d_shipped2["forced_full_reasons"]
    # wide closure -> FULL
    d_wide = GR.route_change({"changed_files": [f"src/mod_{i}.py" for i in range(9)],
                              "graph": graph, "mode": "shadow"})
    assert d_wide["proposed_tier"] == "FULL"
    assert "WIDE_CLOSURE" in d_wide["forced_full_reasons"]
    # oracle changed -> FULL
    assert GR.route_change({"changed_files": ["src/mod_1.py"], "graph": graph,
                            "oracle_changed": True, "mode": "shadow"})["proposed_tier"] == "FULL"
    # enforce without sealed activation stays FULL
    d_enforce = GR.route_change({"changed_files": ["src/mod_3.py"], "graph": graph,
                                 "mode": "enforce"})
    assert d_enforce["tier"] == "FULL"
    assert "ACTIVATION_PREDICATE_REQUIRED" in d_enforce["reason_codes"]
    act = _accepted_activation()
    assert act["decision"] == "ACCEPT"
    d_ok = GR.route_change({"changed_files": ["src/mod_3.py"], "graph": graph,
                            "mode": "enforce", "activation_receipt": act})
    assert d_ok["tier"] == "AFFECTED"
    assert d_ok["selected_checks"] == ["AC-3"]
    # uncalibrated thresholds null/PENDING_G0 -> HOLD
    null_model = {
        "calibration": {"values_adopted": False},
        "fixed_safety_invariants": {"high_severity_false_allow": 0,
                                    "high_severity_false_negative": 0,
                                    "historical_high_risk_replay_percent": 100,
                                    "unexplained_shadow_disagreement": 0},
        "tunable_thresholds": {"sample_count": None, "release_cycles": None,
                               "unexplained_shadow_disagreements": None},
    }
    ev = {"sealed": True, "samples": 100, "release_cycles": 5,
          "high_severity_false_negative": 0, "high_severity_false_allow": 0,
          "historical_high_risk_replay_percent": 100,
          "unexplained_shadow_disagreement": 0}
    held = GR.activation_predicate(null_model, ev, class_id="AFFECTED")
    assert held["decision"] == "HOLD"
    assert "THRESHOLDS_NULL_PENDING_G0" in held["reasons"]
    ev_bad = dict(ev, high_severity_false_negative=1)
    bad = GR.activation_predicate(
        {**null_model, "calibration": {"values_adopted": True},
         "tunable_thresholds": {"sample_count": 30, "release_cycles": 2,
                                "unexplained_shadow_disagreements": 0}},
        ev_bad, class_id="AFFECTED")
    assert bad["decision"] == "HOLD"
    assert "HIGH_SEVERITY_FALSE_NEGATIVE_NONZERO" in bad["reasons"]


def test_ac_aes_394():
    # shadow comparisons show false-negative rate per severity
    graph = _graph(4)
    proposal = GR.route_change({"changed_files": ["src/mod_0.py"], "graph": graph,
                               "mode": "shadow"})
    cmp = GR.shadow_compare(proposal, {"failed_checks": [
        {"id": "AC-0", "severity": "low"},
        {"id": "AC-2", "severity": "high"},
    ]})
    assert cmp["false_negative_rate_by_severity"]["high"] == 1.0
    assert cmp["false_negative_rate_by_severity"]["low"] == 0.0
    assert cmp["high_severity_false_negative"] is True
    assert cmp["regression_required"] is True and cmp["force_full"] is True
    clean = GR.shadow_compare(proposal, {"failed_checks": [{"id": "AC-0", "severity": "low"}]})
    assert clean["false_negative_rate_by_severity"]["low"] == 0.0
    assert clean["high_severity_false_negative"] is False
    # all historical high-severity cases replayed before enable
    rep = R.replay_corpus()
    assert rep["high_severity_recall"] == 1.0
    assert rep["replay_false_accept"] == 0.0
    policy = C.read_json(C.r21_artifacts_root() / "policy" / "policy_pack.v1.0.admitted.json")
    activation = GR.activation_predicate(
        policy["activation_model"],
        {"sealed": True, "samples": 40, "release_cycles": 3,
         "high_severity_false_negative": 0, "high_severity_false_allow": 0,
         "historical_high_risk_replay_percent": rep["high_severity_recall"] * 100.0,
         "unexplained_shadow_disagreement": 0},
        class_id="AFFECTED")
    # activation_model tunable thresholds remain null/PENDING_G0 -> shadow/HOLD
    assert activation["decision"] == "HOLD"
    assert activation["sealed"] is True
    assert activation["pending_g0_params"]
    assert "THRESHOLDS_NULL_PENDING_G0" in activation["reasons"]
    # tier & reason visible in every gate receipt
    for req, expect in [
        ({"changed_files": ["README.md"], "graph": graph}, "LIGHT"),
        ({"changed_files": ["src/mod_1.py"], "graph": graph}, "AFFECTED"),
        ({"changed_files": ["evidence/x.json"], "graph": graph}, "EVIDENCE"),
    ]:
        d = GR.route_change({**req, "mode": "shadow"})
        assert d["tier"] and d["reason"] and d["reason_codes"]
        assert d["proposed_tier"] == expect
        assert d["fresh_fsar_required"] is True
    # per-tier negative: unknown graph / critical path / shipped artifact
    neg_unknown = GR.route_change({"changed_files": ["src/mod_1.py"], "mode": "shadow"})
    assert neg_unknown["proposed_tier"] == "FULL" and "UNKNOWN_GRAPH" in neg_unknown["reason_codes"]
    neg_critical = GR.route_change({"changed_files": ["src/aes/trust_anchors.py"],
                                    "graph": graph, "mode": "shadow"})
    assert neg_critical["proposed_tier"] == "FULL"
    neg_shipped = GR.route_change({"changed_files": ["plugin-dist/aes/README.md"],
                                   "graph": graph, "mode": "shadow"})
    assert neg_shipped["proposed_tier"] == "FULL"
    assert "SHIPPED_ARTIFACT_PRODUCT_CHANGE" in neg_shipped["forced_full_reasons"]
    # shadow always FULL even with cache hit; cache cannot suppress shadow full
    cached = GR.route_change({"changed_files": ["src/mod_1.py"], "graph": graph,
                              "mode": "shadow", "cache_hit": True})
    assert cached["tier"] == "FULL" and cached["shadow_full_executed"] is True
    assert cached["cache_hit_ignored_for_shadow"] is True
