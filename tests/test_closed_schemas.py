"""WP-02A closed schemas and typed validator generation (AC-AES-340/341/342/398)."""

import ast
import copy
import sys
from pathlib import Path

from aes.r21 import controls as ctrl
from aes.r21.common import R21Error, canonical_digest

ROOT = Path(__file__).resolve().parents[1]


FINANCE_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Closed local machine contract fixture",
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "owner", "amount", "status"],
    "properties": {
        "id": {"type": "string", "minLength": 1, "pattern": "^[A-Z]{2}-[0-9]{4}$"},
        "owner": {"type": "string", "minLength": 1, "x-aes-foreign-key": "owners"},
        "amount": {"type": "integer", "minimum": 0},
        "status": {"enum": ["OPEN", "CLOSED"]},
        "tags": {
            "type": "array",
            "items": {"type": "string", "minLength": 1},
            "uniqueItems": True,
        },
        "note": {"type": ["string", "null"]},
    },
}


def _expect_error(code, fn):
    try:
        fn()
    except R21Error as exc:
        assert exc.code == code, (exc.code, exc.message)
        return exc
    raise AssertionError(f"expected R21Error({code}) but call succeeded")


def _finance_contract():
    compiled = ctrl.compile_contract(FINANCE_SCHEMA)
    fixture = compiled.generate_fixture(foreign_key_values={"owners": ["alice"]})
    return compiled, fixture, {"owners": {"alice"}}


def test_wp_wp_02a(tmp_path):
    compiled, fixture, fk = _finance_contract()
    # Positive fixture generated from the single schema passes.
    assert fixture["id"] == "AA-0000"
    assert fixture["owner"] == "alice"
    ok = compiled.validate(fixture, foreign_keys=fk)
    assert ok["ok"] is True and ok["issues"] == []
    assert ok["schema_digest"] == canonical_digest(FINANCE_SCHEMA)

    # Missing / extra / wrong-type / enum / foreign-key all fail deterministically.
    missing = dict(fixture)
    missing.pop("amount")
    r_missing = compiled.validate(missing, foreign_keys=fk)
    assert r_missing["ok"] is False
    assert [i["code"] for i in r_missing["issues"]] == ["MISSING_FIELD"]
    assert r_missing["issues"][0]["path"] == "$.amount"

    extra = dict(fixture, unexpected=1)
    r_extra = compiled.validate(extra, foreign_keys=fk)
    assert r_extra["ok"] is False
    assert [i["code"] for i in r_extra["issues"]] == ["EXTRA_FIELD"]

    wrong = dict(fixture, amount="ten")
    r_wrong = compiled.validate(wrong, foreign_keys=fk)
    assert [i["code"] for i in r_wrong["issues"]] == ["WRONG_TYPE"]

    enum_bad = dict(fixture, status="UNKNOWN")
    r_enum = compiled.validate(enum_bad, foreign_keys=fk)
    assert [i["code"] for i in r_enum["issues"]] == ["ENUM_MISMATCH"]

    fk_bad = dict(fixture, owner="mallory")
    r_fk = compiled.validate(fk_bad, foreign_keys=fk)
    assert [i["code"] for i in r_fk["issues"]] == ["FOREIGN_KEY_UNRESOLVED"]
    r_fk_missing = compiled.validate(fk_bad)
    assert r_fk_missing["issues"][0]["code"] == "FOREIGN_KEY_COLLECTION_MISSING"

    # Repeated validation yields the exact same rejection report/digest.
    again = compiled.validate(fk_bad, foreign_keys=fk)
    assert again["rejection_digest"] == r_fk["rejection_digest"]
    assert again["issues"] == r_fk["issues"]

    # Schema mutation produces a deterministic rejection diff.
    mutated = copy.deepcopy(FINANCE_SCHEMA)
    mutated["properties"]["amount"]["minimum"] = 10
    mutated["properties"]["status"]["enum"] = ["CLOSED"]
    instance = {"id": "AA-0000", "owner": "alice", "amount": 5, "status": "OPEN"}
    diff1 = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated, instance, foreign_keys=fk
    )
    diff2 = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated, instance, foreign_keys=fk
    )
    assert diff1["base_ok"] is True
    assert diff1["mutated_ok"] is False
    assert diff1["diff_digest"] == diff2["diff_digest"]
    added_codes = {item["code"] for item in diff1["diff"]["added"]}
    assert {"MINIMUM", "ENUM_MISMATCH"} <= added_codes
    mutated2 = copy.deepcopy(FINANCE_SCHEMA)
    mutated2["required"] = ["owner", "amount", "status"]
    del mutated2["properties"]["id"]
    diff3 = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated2, instance, foreign_keys=fk
    )
    assert diff3["diff_digest"] != diff1["diff_digest"]
    assert any(item["code"] == "EXTRA_FIELD" for item in diff3["diff"]["added"])

    # Round-trip over every existing AES contract fixture (single schema source).
    round_trip = ctrl.round_trip_existing_contracts(ROOT)
    assert round_trip["ok"] is True
    assert round_trip["contract_case_count"] >= 20
    assert round_trip["contract_cases_ok"] == round_trip["contract_case_count"]
    files = {case["file"] for case in round_trip["cases"]}
    assert any(name.endswith("aes-vnext.schema.json") for name in files)
    assert any(name.endswith("aes-orchestration.schema.json") for name in files)
    assert any(name.endswith("task.v2.schema.json") for name in files)
    for case in round_trip["cases"]:
        assert case["round_trip_equal"] is True, case
        assert case["runtime_positive_ok"] is True, case
        assert case["generated_positive_ok"] is True, case
        assert case["negative_agree"] is True, case
    metrics = ctrl.schema_validator_metrics(round_trip)
    assert metrics["schema_validator_coverage"] == 1.0
    assert metrics["blacklist_rules_remaining"] == 0

    # Typed validator generated from the single schema agrees on verdicts.
    namespace = {"__name__": "generated_validator_under_test"}
    source = compiled.validator_source(name="FinanceContractValidator")
    exec(compile(source, "<generated-validator>", "exec"), namespace)
    assert namespace["SCHEMA_DIGEST"] == compiled.digest
    assert namespace["validate"](fixture, foreign_keys=fk)["ok"] is True
    gen_bad = namespace["validate"](extra, foreign_keys=fk)
    assert gen_bad["ok"] is False
    assert [i["code"] for i in gen_bad["issues"]] == [
        i["code"] for i in r_extra["issues"]
    ]
    gen_source = compiled.validator_source()
    assert "from aes.r21.controls import compile_contract" in gen_source
    assert "PA-ASES" not in gen_source and "CKRS_Workspace" not in gen_source

    # No duplicate PA compiler logic inside AES controls module.
    source_text = Path(ctrl.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source_text)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    assert imported <= (set(sys.stdlib_module_names) | {"__future__"}), imported
    assert "PA-ASES_Workspace" not in source_text
    assert "CKRS_Workspace" not in source_text
    assert "from aes.pa" not in source_text

    # Protected categories cannot be downgraded by schema defaults.
    ctrl.assert_no_protected_downgrade(FINANCE_SCHEMA)
    for cls in ctrl.PROTECTED_CLASSES:
        protected_schema = {
            "type": "object",
            "x-aes-class": cls,
            "x-aes-default-severity": "ADVISORY",
        }
        _expect_error(
            "PROTECTED_DOWNGRADE_BLOCKED",
            lambda s=protected_schema: ctrl.assert_no_protected_downgrade(s),
        )
        safe_schema = {
            "type": "object",
            "x-aes-class": cls.replace("_", " "),
            "x-aes-default-severity": "BLOCKING",
        }
        assert ctrl.assert_no_protected_downgrade(safe_schema) is True
        assert ctrl.schema_default_severity(safe_schema) == "BLOCKING"
    style_schema = {
        "type": "object",
        "x-aes-class": "style",
        "x-aes-default-severity": "ADVISORY",
    }
    assert ctrl.assert_no_protected_downgrade(style_schema) is True
    assert ctrl.schema_default_severity(style_schema) == "ADVISORY"

    # Unknown schema keywords fail closed at compile time.
    _expect_error(
        "SCHEMA_KEYWORD_UNSUPPORTED",
        lambda: ctrl.compile_contract({"type": "object", "frobnicate": True}),
    )
    _expect_error(
        "REF_UNRESOLVED",
        lambda: ctrl.compile_contract({"$ref": "#/$defs/Missing"}),
    )
    from aes.r21.common import write_json

    write_json(tmp_path / "round-trip-receipt.json", round_trip)
    assert (tmp_path / "round-trip-receipt.json").is_file()


def test_ac_aes_340():
    # Positive fixtures pass; missing/extra/wrong-type/foreign-key fail.
    compiled, fixture, fk = _finance_contract()
    assert compiled.validate(fixture, foreign_keys=fk)["ok"] is True
    cases = [
        ({k: v for k, v in fixture.items() if k != "id"}, "MISSING_FIELD"),
        ({**fixture, "rogue": True}, "EXTRA_FIELD"),
        ({**fixture, "amount": "zero"}, "WRONG_TYPE"),
        ({**fixture, "owner": "not-in-index"}, "FOREIGN_KEY_UNRESOLVED"),
    ]
    for instance, expected_code in cases:
        report = compiled.validate(instance, foreign_keys=fk)
        assert report["ok"] is False, expected_code
        assert expected_code in [i["code"] for i in report["issues"]]

    # Validator is generated from the single schema and remains in agreement.
    namespace = {}
    exec(
        compile(
            compiled.validator_source(name="SingleSchemaValidator"),
            "<single-schema-validator>",
            "exec",
        ),
        namespace,
    )
    assert namespace["validate"](fixture, foreign_keys=fk)["ok"] is True
    for instance, expected_code in cases:
        report = namespace["validate"](instance, foreign_keys=fk)
        assert report["ok"] is False
        assert expected_code in [i["code"] for i in report["issues"]]

    # The schema is the single source: fixture and validator derive from it.
    assert namespace["SCHEMA"] == FINANCE_SCHEMA
    assert namespace["SCHEMA_DIGEST"] == canonical_digest(FINANCE_SCHEMA)
    assert canonical_digest(namespace["generate_fixture"](foreign_key_values={"owners": ["alice"]})) == canonical_digest(fixture)
    # No PA/CKRS field logic is copied into the AES controls module.
    module_text = Path(ctrl.__file__).read_text(encoding="utf-8")
    assert "PA-ASES_Workspace" not in module_text
    assert "CKRS_Workspace" not in module_text
    assert "pa_ases_compiler" not in module_text


def test_ac_aes_341(tmp_path):
    registry = ctrl.FailureFamilyRegistry()
    family_a = ctrl.derive_family_id(invariant_id="INV-A", rule_id="R-1")

    def observation(inv, rule, blocking=True, message="msg"):
        return {
            "invariant_id": inv,
            "rule_id": rule,
            "blocking": blocking,
            "message": message,
        }

    first_a = registry.observe(observation("INV-A", "R-1"))
    assert first_a["consecutive_blocking"] == 1
    assert first_a["escalated"] is False
    assert first_a["action"] == "BLOCKING_OBSERVED"

    # Unrelated family does not inherit count/escalation.
    family_b = ctrl.derive_family_id(invariant_id="INV-B", rule_id="R-2")
    first_b = registry.observe(observation("INV-B", "R-2"))
    assert first_b["family_id"] == family_b != family_a
    assert first_b["consecutive_blocking"] == 1
    assert first_b["escalated"] is False

    # Second blocking observation for the same family escalates.
    second_a = registry.observe(observation("INV-A", "R-1", message="different message"))
    assert second_a["family_id"] == family_a
    assert second_a["consecutive_blocking"] == 2
    assert second_a["escalated"] is True
    assert second_a["action"] == "ESCALATE_REQUIRE_RCA_AND_CLASS_FIX"
    assert registry.family_state(family_b)["escalated"] is False

    # Third patch attempt on the same instance is blocked (before escalation too).
    patch_registry = ctrl.FailureFamilyRegistry()
    patch_family = ctrl.derive_family_id(rule_id="RULE-PATCH")
    patch_registry.observe(observation(None, "RULE-PATCH"))
    p1 = patch_registry.request_patch(patch_family, "instance-1")
    p2 = patch_registry.request_patch(patch_family, "instance-1")
    p3 = patch_registry.request_patch(patch_family, "instance-1")
    assert (p1["allowed"], p2["allowed"]) == (True, True)
    assert p3["allowed"] is False
    assert p3["code"] == "THIRD_PATCH_BLOCKED"
    assert patch_registry.metrics()["third_patch_attempts_blocked"] == 1
    # Escalated family blocks any further patch attempt.
    blocked = registry.request_patch(family_a, "fresh-instance")
    assert blocked["allowed"] is False
    assert blocked["code"] == "ESCALATED_REQUIRE_RCA_AND_CLASS_FIX"

    # G2 outcome metrics: monotonic trajectory and convergence rounds <= 6.
    good = ctrl.evaluate_convergence_trajectory([5, 3, 2, 0])
    assert good["status"] == "PASS"
    assert good["monotonic"] is True
    assert good["rounds_to_close"] == 3
    assert good["metrics"]["m_blocking_trajectory_monotonic"] == 1
    assert good["metrics"]["m_convergence_rounds_max"] == 3
    non_monotonic = ctrl.evaluate_convergence_trajectory([2, 4, 0])
    assert non_monotonic["status"] == "FAIL"
    assert non_monotonic["monotonic"] is False
    too_long = ctrl.evaluate_convergence_trajectory([7, 6, 5, 4, 3, 2, 1, 0])
    assert too_long["status"] == "FAIL"
    assert too_long["rounds_to_close"] == 7 > 6
    unmeasured = ctrl.evaluate_convergence_trajectory(None)
    assert unmeasured["status"] == "HOLD"
    assert unmeasured["metrics"]["m_blocking_trajectory_monotonic"] is None
    assert unmeasured["metrics"]["m_convergence_rounds_max"] is None
    assert "m_convergence_rounds_max" in unmeasured["unmeasured"]
    registry.save(tmp_path / "family-state.json")
    assert (tmp_path / "family-state.json").is_file()


def test_ac_aes_342(tmp_path):
    # All protected classes reject downgrade attempts and stay BLOCKING.
    classes = (
        "security",
        "evidence forgery",
        "scope bypass",
        "credential exposure",
        "historical rewrite",
        "claim before evidence",
    )
    assert len(classes) == len(ctrl.PROTECTED_CLASSES)
    evaluator = ctrl.SeverityEvaluator()
    for idx, cls in enumerate(classes):
        result = evaluator.evaluate(
            {
                "id": f"F-{idx}",
                "class": cls,
                "severity": "ADVISORY",
                "validity": "VERIFIED",
                "evidence_ref": "evidence/ref.json",
                "downgrade_to": "ADVISORY",
                "reason_code": "STYLE",
                "reviewer": "reviewer-1",
            }
        )
        assert result["protected"] is True
        assert result["severity"] == "BLOCKING"
        assert result["disposition"] == "BLOCKING"
        assert result["blocking"] is True
        assert result["downgrade"] is None
        assert result["downgrade_rejected"] is True
        assert "PROTECTED_CLASS_ALWAYS_BLOCKING" in result["downgrade_reason_codes"]
    assert evaluator.metrics()["protected_downgrade_attempts_blocked"] == len(classes)

    # Schema defaults and policy overrides cannot lower the protected floor.
    for cls in ctrl.PROTECTED_CLASSES:
        _expect_error(
            "PROTECTED_DOWNGRADE_BLOCKED",
            lambda c=cls: ctrl.assert_no_protected_downgrade(
                {"type": "object", "x-aes-class": c, "x-aes-default-severity": "INFO"}
            ),
        )
    bad_policy = copy.deepcopy(ctrl.SEVERITY_POLICY_BODY)
    bad_policy["protected_floor"] = "ADVISORY"
    _expect_error(
        "PROTECTED_FLOOR_OVERRIDE_BLOCKED",
        lambda: ctrl.SeverityEvaluator(bad_policy),
    )

    # Uncurated fuzz findings can never be blocking or PASS.
    campaign = ctrl.run_property_campaign(
        seed=20261227,
        max_cases=16,
        invariant="manifest_paths",
        target="manifest_paths_mutant",
    )
    assert campaign["unique_counterexamples"] > 0
    ce = campaign["counterexamples"][0]
    stored = ctrl.store_counterexample(ce, tmp_path / "fuzz-counterexample.json")
    failure = ctrl.record_generated_failure(
        source="property-campaign",
        test_id="fuzz:manifest_paths",
        failure_digest=ce["minimized_digest"],
        invariant_id="INV-FUZZ",
        rule_id="RULE-MANIFEST-PATH",
        message="generated failure",
    )
    decision = ctrl.promotion_decision(failure)
    assert decision["blocking"] is False
    assert decision["status"] == "PROPOSED"
    assert decision["verdict"] == "PROPOSED_DOES_NOT_PASS"
    assert decision["verdict"] != "PASS"

    # Forging CONFIRMED without re-seal is detected.
    forged = dict(failure)
    forged["status"] = "CONFIRMED"
    forged["curated"] = True
    forged["blocking"] = True
    _expect_error(
        "RECEIPT_TAMPERED",
        lambda: ctrl.promotion_decision(forged),
    )
    # Uncurated record stays non-blocking after replay of the stored counterexample.
    loaded = ctrl.load_counterexample(tmp_path / "fuzz-counterexample.json")
    replay = ctrl.replay_counterexample(loaded)
    assert replay["reproduced_failure"] is True
    assert stored["minimized_digest"] == ce["minimized_digest"]
    assert ctrl.promotion_decision(failure)["blocking"] is False


def test_ac_aes_398(tmp_path):
    # Positive fixtures pass on the single-schema contract.
    compiled, fixture, fk = _finance_contract()
    positive = compiled.validate(fixture, foreign_keys=fk)
    assert positive["ok"] is True, positive["issues"]
    assert positive["issue_count"] == 0
    assert positive["rejection_digest"] == canonical_digest([])

    # Missing / extra / wrong-type / foreign-key inputs fail closed.
    negatives = [
        ({k: v for k, v in fixture.items() if k != "owner"}, "MISSING_FIELD"),
        ({**fixture, "unknown_contract_field": "x"}, "EXTRA_FIELD"),
        ({**fixture, "amount": [1, 2, 3]}, "WRONG_TYPE"),
        ({**fixture, "owner": "mallory"}, "FOREIGN_KEY_UNRESOLVED"),
    ]
    for instance, expected in negatives:
        report = compiled.validate(instance, foreign_keys=fk)
        assert report["ok"] is False, expected
        assert expected in [issue["code"] for issue in report["issues"]]
        assert report["rejection_digest"] == ctrl.compile_contract(
            FINANCE_SCHEMA
        ).validate(instance, foreign_keys=fk)["rejection_digest"]

    # Round-trip generated tests agree on all existing contract fixtures.
    round_trip = ctrl.round_trip_existing_contracts(ROOT)
    assert round_trip["ok"] is True
    assert round_trip["contract_case_count"] >= 20
    for case in round_trip["cases"]:
        assert case["round_trip_equal"] is True, case
        assert case["runtime_positive_ok"] is True, case
        assert case["generated_positive_ok"] is True, case
        assert case["negative_agree"] is True, case
        assert case["ok"] is True, case
    metrics = ctrl.schema_validator_metrics(round_trip)
    assert metrics["schema_validator_coverage"] == 1.0
    assert metrics["blacklist_rules_remaining"] == 0
    assert metrics["unmeasured"] == []

    # Mutation of the schema produces a deterministic rejection diff.
    mutated = copy.deepcopy(FINANCE_SCHEMA)
    mutated["required"] = [name for name in mutated["required"] if name != "status"]
    mutated["properties"]["amount"]["maximum"] = 100
    mutated["properties"]["status"]["enum"] = ["CLOSED"]
    instance = {
        "id": "AA-0000",
        "owner": "alice",
        "amount": 500,
        "status": "OPEN",
    }
    diff_a = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated, instance, foreign_keys=fk
    )
    diff_b = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated, instance, foreign_keys=fk
    )
    assert diff_a["base_ok"] is True
    assert diff_a["mutated_ok"] is False
    assert diff_a["diff_digest"] == diff_b["diff_digest"]
    assert any(issue["code"] == "MAXIMUM" for issue in diff_a["diff"]["added"])
    # Mutating the mutation changes the diff deterministically.
    mutated_other = copy.deepcopy(FINANCE_SCHEMA)
    mutated_other["properties"]["id"]["pattern"] = "^ZZ-[0-9]{4}$"
    diff_c = ctrl.schema_mutation_diff(
        FINANCE_SCHEMA, mutated_other, instance, foreign_keys=fk
    )
    assert diff_c["diff_digest"] != diff_a["diff_digest"]
    assert any(issue["code"] == "PATTERN_MISMATCH" for issue in diff_c["diff"]["added"])

    # Typed validator generated from the single schema agrees with runtime.
    namespace = {}
    exec(
        compile(
            compiled.validator_source(name="Ac398Validator"),
            "<ac398-validator>",
            "exec",
        ),
        namespace,
    )
    assert namespace["validate"](fixture, foreign_keys=fk) == positive
    gen_negative = namespace["validate"](
        {**fixture, "unknown_contract_field": "x"}, foreign_keys=fk
    )
    runtime_negative = compiled.validate(
        {**fixture, "unknown_contract_field": "x"}, foreign_keys=fk
    )
    assert gen_negative["issues"] == runtime_negative["issues"]
    assert gen_negative["ok"] is False

    # Protected categories cannot be downgraded by schema default.
    for cls in ctrl.PROTECTED_CLASSES:
        _expect_error(
            "PROTECTED_DOWNGRADE_BLOCKED",
            lambda c=cls: ctrl.assert_no_protected_downgrade(
                {
                    "type": "object",
                    "x-aes-class": c,
                    "x-aes-default-severity": "ADVISORY",
                }
            ),
        )
    assert ctrl.assert_no_protected_downgrade(
        {
            "type": "object",
            "properties": {
                "style_note": {
                    "type": "string",
                    "x-aes-class": "style",
                    "x-aes-default-severity": "ADVISORY",
                }
            },
        }
    ) is True

    # Outcome metrics must be measured; unmeasured => HOLD with nulls.
    trajectory = ctrl.evaluate_convergence_trajectory([6, 4, 2, 1, 0])
    assert trajectory["status"] == "PASS"
    assert trajectory["metrics"]["m_blocking_trajectory_monotonic"] == 1
    assert trajectory["metrics"]["m_convergence_rounds_max"] == 4
    assert ctrl.evaluate_convergence_trajectory([2, 3, 0])["status"] == "FAIL"
    assert ctrl.evaluate_convergence_trajectory([8, 7, 6, 5, 4, 3, 2, 0])["status"] == "FAIL"
    unmeasured = ctrl.evaluate_convergence_trajectory(None)
    assert unmeasured["status"] == "HOLD"
    assert unmeasured["metrics"]["m_convergence_rounds_max"] is None

    from aes.r21.common import write_json

    write_json(tmp_path / "ac398-round-trip.json", round_trip)
    assert (tmp_path / "ac398-round-trip.json").is_file()
