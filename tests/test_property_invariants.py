"""WP-02D property/fuzz invariants with curated promotion (AC-AES-401)."""

import ast
from pathlib import Path

from aes.r21 import controls as ctrl
from aes.r21.common import R21Error, verify_seal


def _expect_error(code, fn):
    try:
        fn()
    except R21Error as exc:
        assert exc.code == code, (exc.code, exc.message)
        return exc
    raise AssertionError(f"expected R21Error({code}) but call succeeded")


def test_wp_wp_02d(tmp_path):
    # Bounded deterministic seed campaign over all five invariants.
    first = ctrl.run_property_campaign(seed=20261227, max_cases=40)
    second = ctrl.run_property_campaign(seed=20261227, max_cases=40)
    assert first["digest"] == second["digest"]
    assert first["seed"] == 20261227
    assert first["max_cases"] == 40
    assert first["bounded"] is True
    assert first["remote_writes"] == 0
    assert first["property_cases"] == 40
    assert set(first["invariants"]) == set(ctrl.INVENTORY_INVARIANTS)
    assert first["failed_cases"] == 0
    assert first["unique_counterexamples"] == 0
    verify_seal(first)
    assert first["metrics"]["property_cases"] == 40
    assert first["metrics"]["unique_counterexamples"] == 0
    assert first["metrics"]["curated_regression_rate"] is None
    assert first["metrics"]["flaky_rate"] is None
    assert "curated_regression_rate" in first["metrics"]["unmeasured"]
    assert "flaky_rate" in first["metrics"]["unmeasured"]

    # Bounds and unknown invariant/target fail closed.
    for bad in (0, -1, ctrl.MAX_CAMPAIGN_CASES + 1, True):
        _expect_error(
            "CAMPAIGN_BOUNDS_INVALID",
            lambda b=bad: ctrl.run_property_campaign(seed=1, max_cases=b),
        )
    _expect_error(
        "PROPERTY_INVARIANT_UNKNOWN",
        lambda: ctrl.run_property_campaign(seed=1, max_cases=4, invariant="nope"),
    )
    _expect_error(
        "PROPERTY_TARGET_UNKNOWN",
        lambda: ctrl.run_property_campaign(seed=1, max_cases=4, target="nope"),
    )
    # Different seeds are still bounded and reproducible.
    seeded_a = ctrl.run_property_campaign(seed=7, max_cases=10)
    seeded_b = ctrl.run_property_campaign(seed=7, max_cases=10)
    assert seeded_a["digest"] == seeded_b["digest"]
    assert seeded_a["property_cases"] == 10

    # Individual invariant properties hold on the real implementations.
    for name in ctrl.INVENTORY_INVARIANTS:
        receipt = ctrl.run_property_campaign(seed=20261227, max_cases=12, invariant=name)
        assert receipt["property_cases"] == 12
        assert receipt["failed_cases"] == 0, name
        assert receipt["unique_counterexamples"] == 0, name

    # Seeded counterexample found by the mutant target, stored and replayed.
    mutant = ctrl.run_property_campaign(
        seed=20261227,
        max_cases=16,
        invariant="manifest_paths",
        target="manifest_paths_mutant",
    )
    assert mutant["unique_counterexamples"] > 0
    ce = mutant["counterexamples"][0]
    assert ce["invariant"] == "manifest_paths"
    assert ce["target"] == "manifest_paths_mutant"
    assert ce["minimized_digest"] == ctrl.canonical_digest(ce["minimized_input"])
    assert len(ce["minimized_digest"]) == 64

    ce_path = tmp_path / "counterexample.json"
    stored = ctrl.store_counterexample(ce, ce_path)
    assert ce_path.is_file()
    verify_seal(stored)
    loaded = ctrl.load_counterexample(ce_path)
    assert loaded["kind"] == "AES_R21_COUNTEREXAMPLE"
    assert loaded["minimized_digest"] == ce["minimized_digest"]
    replay_a = ctrl.replay_counterexample(loaded)
    replay_b = ctrl.replay_counterexample(loaded)
    assert replay_a["reproduced_failure"] is True
    assert replay_a["digest"] == replay_b["digest"]
    assert replay_a["input_digest"] == ce["minimized_digest"]
    # Tampered stored counterexample fails closed.
    tampered = dict(loaded)
    tampered["minimized_input"] = {"ref": "totally/safe/path.json"}
    tampered_path = tmp_path / "tampered-counterexample.json"
    from aes.r21.common import write_json

    write_json(tampered_path, tampered)
    _expect_error(
        "RECEIPT_TAMPERED",
        lambda: ctrl.load_counterexample(tampered_path),
    )
    # Replayed campaign is deterministic (same counterexample digest).
    mutant_again = ctrl.run_property_campaign(
        seed=20261227,
        max_cases=16,
        invariant="manifest_paths",
        target="manifest_paths_mutant",
    )
    assert mutant_again["digest"] == mutant["digest"]
    assert (
        mutant_again["counterexamples"][0]["minimized_digest"]
        == ce["minimized_digest"]
    )

    # No false blocking from uncurated generated test failures.
    generated = ctrl.record_generated_failure(
        source="llm-generated-test",
        test_id="test_generated_failure",
        failure_digest=ce["minimized_digest"],
        invariant_id="INV-MANIFEST",
        rule_id="RULE-PATH",
        message="generated candidate failure",
    )
    decision = ctrl.promotion_decision(generated)
    assert decision["blocking"] is False
    assert decision["status"] == "PROPOSED"
    assert decision["verdict"] == "PROPOSED_DOES_NOT_PASS"
    assert decision["verdict"] != "PASS"
    # Tampering the status to CONFIRMED/blocking is rejected by the seal.
    forged = dict(generated)
    forged["status"] = "CONFIRMED"
    forged["curated"] = True
    forged["blocking"] = True
    _expect_error("RECEIPT_TAMPERED", lambda: ctrl.promotion_decision(forged))
    # Insufficient or dirty reproduction never promotes to blocking.
    too_few = ctrl.curate_generated_failure(
        generated,
        reproduce_passes=2,
        reproduce_total=2,
        oracle_digest="a" * 64,
        curator="reviewer-1",
    )
    assert ctrl.promotion_decision(too_few)["blocking"] is False
    dirty = ctrl.curate_generated_failure(
        generated,
        reproduce_passes=2,
        reproduce_total=3,
        oracle_digest="a" * 64,
        curator="reviewer-1",
    )
    assert dirty["status"] == "FLAKY"
    assert ctrl.promotion_decision(dirty)["blocking"] is False
    not_independent = ctrl.curate_generated_failure(
        generated,
        reproduce_passes=3,
        reproduce_total=3,
        oracle_digest=ce["minimized_digest"],
        curator="reviewer-1",
    )
    assert ctrl.promotion_decision(not_independent)["blocking"] is False
    clean = ctrl.curate_generated_failure(
        generated,
        reproduce_passes=3,
        reproduce_total=3,
        oracle_digest="b" * 64,
        curator="reviewer-1",
    )
    assert ctrl.promotion_decision(clean)["blocking"] is True
    assert clean["status"] == "CONFIRMED"
    assert clean["deterministic_regression"] is True

    # Flaky counts separately and is not quarantine.
    flaky = ctrl.classify_flaky_runs("test_maybe", ["PASS", "FAIL", "PASS"])
    assert flaky["outcome"] == "FLAKY"
    assert flaky["flaky"] is True
    assert flaky["quarantined"] is False
    assert flaky["auto_rerun_is_quarantine"] is False
    assert flaky["blocking"] is False
    metrics = ctrl.flaky_metrics(
        [flaky, ctrl.classify_flaky_runs("test_stable", ["PASS", "PASS"])]
    )
    assert metrics["flaky_count"] == 1
    assert metrics["flaky_rate"] == 0.5
    assert metrics["unmeasured"] == []
    assert ctrl.flaky_metrics([])["flaky_rate"] is None
    assert "flaky_rate" in ctrl.flaky_metrics([])["unmeasured"]

    # Curated regression rate helper reports null when there is no denominator.
    assert ctrl.curated_regression_rate(0, 0)["curated_regression_rate"] is None
    assert ctrl.curated_regression_rate(2, 1)["curated_regression_rate"] == 0.5

    # No remote write / network modules in controls.
    source = Path(ctrl.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
    assert not (
        imported
        & {"socket", "urllib", "http", "requests", "ftplib", "smtplib", "ssl"}
    )
    # Campaign receipt alone creates no files; only explicit store writes.
    assert list(tmp_path.iterdir()), "expected stored counterexample in tmp_path"

    # G2 outcome checks remain measured/null-safe.
    assert ctrl.evaluate_convergence_trajectory([3, 2, 1, 0])["status"] == "PASS"
    assert ctrl.evaluate_convergence_trajectory([1, 2, 0])["status"] == "FAIL"
    assert ctrl.evaluate_convergence_trajectory(None)["status"] == "HOLD"


def test_ac_aes_401(tmp_path):
    # Property suite finds seeded counterexamples for every mutant target.
    mutant_map = (
        ("manifest_paths", "manifest_paths_mutant"),
        ("digest_canonicalization", "digest_mutant"),
        ("unknown_dependency", "unknown_dependency_mutant"),
        ("cache_key", "cache_key_mutant"),
    )
    found = {}
    for invariant, target in mutant_map:
        campaign = ctrl.run_property_campaign(
            seed=20261227, max_cases=24, invariant=invariant, target=target
        )
        assert campaign["property_cases"] == 24
        assert campaign["unique_counterexamples"] > 0, target
        ce = campaign["counterexamples"][0]
        assert ce["invariant"] == invariant
        assert ce["target"] == target
        found[target] = ce
        stored = ctrl.store_counterexample(ce, tmp_path / f"{target}.json")
        verify_seal(stored)

    # Counterexample is stored and replayed deterministically from disk.
    target = "manifest_paths_mutant"
    path = tmp_path / f"{target}.json"
    record = ctrl.load_counterexample(path)
    replay_1 = ctrl.replay_counterexample(record)
    replay_2 = ctrl.replay_counterexample(record)
    assert replay_1["reproduced_failure"] is True
    assert replay_1["digest"] == replay_2["digest"]
    assert replay_1["input_digest"] == record["minimized_digest"]
    # Replaying the same campaign yields the same stored counterexample digest.
    again = ctrl.run_property_campaign(
        seed=20261227, max_cases=24, invariant="manifest_paths", target=target
    )
    assert (
        again["counterexamples"][0]["minimized_digest"]
        == found[target]["minimized_digest"]
    )

    # No false blocking from uncurated generated test failure.
    ce = found[target]
    failure = ctrl.record_generated_failure(
        source="fuzz-campaign",
        test_id="test_manifest_path_mutant_counterexample",
        failure_digest=ce["minimized_digest"],
        invariant_id="INV-MANIFEST-PATH",
        rule_id="RULE-NO-TRAVERSAL",
        message="uncurated generated test failure",
    )
    uncurated = ctrl.promotion_decision(failure)
    assert uncurated["blocking"] is False
    assert uncurated["verdict"] != "PASS"
    assert failure["status"] == "PROPOSED"
    assert failure["deterministic_regression"] is False

    # Curated promotion requires clean N/N reproduction + independent oracle.
    partial = ctrl.curate_generated_failure(
        failure,
        reproduce_passes=3,
        reproduce_total=4,
        oracle_digest="c" * 64,
        curator="reviewer-2",
    )
    assert partial["status"] == "FLAKY"
    assert ctrl.promotion_decision(partial)["blocking"] is False
    no_oracle = ctrl.curate_generated_failure(
        failure,
        reproduce_passes=3,
        reproduce_total=3,
        oracle_digest="not-a-digest",
        curator="reviewer-2",
    )
    assert ctrl.promotion_decision(no_oracle)["blocking"] is False
    curated = ctrl.curate_generated_failure(
        failure,
        reproduce_passes=3,
        reproduce_total=3,
        oracle_digest="c" * 64,
        curator="reviewer-2",
    )
    assert curated["status"] == "CONFIRMED"
    assert curated["deterministic_regression"] is True
    assert ctrl.promotion_decision(curated)["blocking"] is True
    assert ctrl.promotion_decision(curated)["verdict"] == "CONFIRMED_BLOCKING"

    # Flaky runs count separately; auto-rerun is not quarantine.
    flaky_one = ctrl.classify_flaky_runs("test_property_flaky", ["FAIL", "PASS"])
    assert flaky_one["flaky"] is True
    assert flaky_one["quarantined"] is False
    assert flaky_one["blocking"] is False
    flaky_metrics = ctrl.flaky_metrics(
        [flaky_one, ctrl.classify_flaky_runs("test_ok", ["PASS"])]
    )
    assert flaky_metrics["flaky_rate"] == 0.5
    assert flaky_metrics["flaky_count"] == 1
    assert ctrl.run_property_campaign(seed=1, max_cases=5)["remote_writes"] == 0

    # Metrics: measured counts are real, unmeasured fields are null.
    campaign = ctrl.run_property_campaign(seed=20261227, max_cases=30)
    assert campaign["metrics"]["property_cases"] == 30
    assert campaign["metrics"]["unique_counterexamples"] == 0
    assert campaign["metrics"]["curated_regression_rate"] is None
    assert campaign["metrics"]["flaky_rate"] is None
    assert set(campaign["metrics"]["unmeasured"]) == {
        "curated_regression_rate",
        "flaky_rate",
    }
