"""WP-02C severity policy with protected floor (AC-AES-400)."""

import copy

from aes.r21 import controls as ctrl
from aes.r21.common import R21Error, canonical_digest, verify_seal, write_json


def _expect_error(code, fn):
    try:
        fn()
    except R21Error as exc:
        assert exc.code == code, (exc.code, exc.message)
        return exc
    raise AssertionError(f"expected R21Error({code}) but call succeeded")


def _finding(
    finding_id,
    cls,
    severity,
    *,
    validity="VERIFIED",
    evidence_ref="evidence/finding.json",
    invariant_id="INV-1",
    rule_id="RULE-1",
    downgrade_to=None,
    reason_code=None,
    reviewer=None,
):
    item = {
        "id": finding_id,
        "class": cls,
        "severity": severity,
        "validity": validity,
        "evidence_ref": evidence_ref,
        "invariant_id": invariant_id,
        "rule_id": rule_id,
        "family_id": ctrl.derive_family_id(
            invariant_id=invariant_id, rule_id=rule_id
        ),
        "message": f"{cls} finding {finding_id}",
    }
    if downgrade_to is not None:
        item["downgrade_to"] = downgrade_to
    if reason_code is not None:
        item["reason_code"] = reason_code
    if reviewer is not None:
        item["reviewer"] = reviewer
    return item


def _fsar(findings, *, blocking_findings, verdict="PASS"):
    return {
        "schema": "aes.fsar.v1",
        "mission_id": "mission-r21-controls",
        "round_no": 2,
        "findings": findings,
        "blocking_findings": blocking_findings,
        "verdict": verdict,
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def test_wp_wp_02c(tmp_path):
    # Severity policy is versioned and sealed.
    policy = ctrl.severity_policy()
    assert policy["policy_id"] == "aes.severity_policy"
    assert policy["version"] == "1.0.0"
    assert policy["protected_floor"] == "BLOCKING"
    verify_seal(policy, digest_key="policy_digest")
    assert policy["policy_digest"] == canonical_digest(ctrl.SEVERITY_POLICY_BODY)

    # Protected classes always stay BLOCKING; downgrade attempts rejected.
    evaluator = ctrl.SeverityEvaluator()
    for idx, cls in enumerate(ctrl.PROTECTED_CLASSES):
        result = evaluator.evaluate(
            _finding(
                f"P-{idx}",
                cls,
                "BLOCKING",
                downgrade_to="ADVISORY",
                reason_code="LOW_RISK",
                reviewer="reviewer-a",
            )
        )
        assert result["protected"] is True
        assert result["severity"] == "BLOCKING"
        assert result["disposition"] == "BLOCKING"
        assert result["blocking"] is True
        assert result["downgrade_rejected"] is True
        assert result["downgrade"] is None
    assert evaluator.metrics()["protected_downgrade_attempts_blocked"] == len(
        ctrl.PROTECTED_CLASSES
    )

    # Style/docs-only may be advisory when policy/version/reason/reviewer exist.
    style = ctrl.SeverityEvaluator().evaluate(
        _finding(
            "S-1",
            "style",
            "ERROR",
            downgrade_to="ADVISORY",
            reason_code="WORDING_ONLY",
            reviewer="reviewer-b",
        )
    )
    assert style["severity"] == "ADVISORY"
    assert style["disposition"] == "ADVISORY"
    assert style["blocking"] is False
    assert style["downgrade"] is not None
    record = style["downgrade"]
    assert record["policy_id"] == "aes.severity_policy"
    assert record["policy_version"] == "1.0.0"
    assert record["reason_code"] == "WORDING_ONLY"
    assert record["reviewer"] == "reviewer-b"
    assert record["from_severity"] == "ERROR"
    assert record["to_severity"] == "ADVISORY"

    # Downgrade without reason or reviewer is rejected (record incomplete).
    incomplete = ctrl.SeverityEvaluator().evaluate(
        _finding("S-2", "docs", "ERROR", downgrade_to="ADVISORY")
    )
    assert incomplete["severity"] == "ERROR"
    assert incomplete["downgrade_rejected"] is True
    assert "DOWNGRADE_RECORD_INCOMPLETE" in incomplete["downgrade_reason_codes"]
    assert incomplete["downgrade"] is None
    # Non-style classes cannot be downgraded even with a reason.
    non_style = ctrl.SeverityEvaluator().evaluate(
        _finding(
            "N-1",
            "correctness",
            "BLOCKING",
            downgrade_to="ADVISORY",
            reason_code="TRY",
            reviewer="reviewer-c",
        )
    )
    assert non_style["severity"] == "BLOCKING"
    assert non_style["downgrade_rejected"] is True
    assert "DOWNGRADE_CLASS_NOT_ALLOWED" in non_style["downgrade_reason_codes"]

    # Severity is distinct from validity: unresolved evidence stays ERROR/HOLD.
    unresolved = ctrl.SeverityEvaluator().evaluate(
        _finding(
            "U-1",
            "style",
            "ADVISORY",
            validity="UNRESOLVED",
            evidence_ref="",
        )
    )
    assert unresolved["disposition"] == "HOLD"
    assert unresolved["blocking"] is True
    invalid = ctrl.SeverityEvaluator().evaluate(
        _finding(
            "U-2",
            "style",
            "ADVISORY",
            validity="INVALID",
            evidence_ref="evidence/missing.json",
        )
    )
    assert invalid["disposition"] == "ERROR"
    assert invalid["blocking"] is True
    # Missing validity + missing evidence_ref is inferred UNRESOLVED -> HOLD.
    inferred = ctrl.SeverityEvaluator().evaluate(
        {"id": "U-3", "class": "docs", "severity": "ADVISORY", "evidence_ref": ""}
    )
    assert inferred["validity"] == "UNRESOLVED"
    assert inferred["disposition"] == "HOLD"
    assert inferred["blocking"] is True

    # Policy override of protected floor is rejected.
    bad_policy = copy.deepcopy(ctrl.SEVERITY_POLICY_BODY)
    bad_policy["protected_classes"] = ["security"]
    _expect_error(
        "PROTECTED_FLOOR_OVERRIDE_BLOCKED",
        lambda: ctrl.SeverityEvaluator(bad_policy),
    )
    bad_policy2 = copy.deepcopy(ctrl.SEVERITY_POLICY_BODY)
    bad_policy2["downgrade_requires"] = ["reason_code"]
    _expect_error(
        "SEVERITY_POLICY_INVALID",
        lambda: ctrl.SeverityEvaluator(bad_policy2),
    )

    # FSAR closed schema validates qualifying findings, not a boolean flag.
    advisory_fsar = _fsar(
        [
            _finding(
                "A-1",
                "style",
                "ERROR",
                downgrade_to="ADVISORY",
                reason_code="WORDING_ONLY",
                reviewer="reviewer-d",
            )
        ],
        blocking_findings=0,
        verdict="PASS",
    )
    ok_report = ctrl.validate_fsar(advisory_fsar)
    assert ok_report["ok"] is True, ok_report["issues"]
    assert ok_report["blocking_findings"] == 0
    assert ok_report["advisory_findings"] == 1
    assert ok_report["evaluations"][0]["disposition"] == "ADVISORY"

    # Boolean-only FSAR (no structured findings) is rejected by closed schema.
    boolean_only = {"blocking": False, "verdict": "PASS"}
    bool_report = ctrl.validate_fsar(boolean_only)
    assert bool_report["ok"] is False
    bool_codes = {issue["code"] for issue in bool_report["issues"]}
    assert "MISSING_FIELD" in bool_codes
    assert "EXTRA_FIELD" in bool_codes

    # Finding missing evidence_ref/validity fails closed at the schema layer.
    incomplete_finding = _finding("B-1", "correctness", "BLOCKING")
    incomplete_finding.pop("evidence_ref")
    missing_report = ctrl.validate_fsar(
        _fsar([incomplete_finding], blocking_findings=1, verdict="FAIL")
    )
    assert missing_report["ok"] is False
    assert any(
        issue["code"] == "MISSING_FIELD" and issue["path"].endswith("evidence_ref")
        for issue in missing_report["issues"]
    )

    # Blocking finding with declared count 0 / PASS verdict is rejected.
    blocking_fsar = _fsar(
        [_finding("BLK-1", "correctness", "BLOCKING")],
        blocking_findings=0,
        verdict="PASS",
    )
    blocking_report = ctrl.validate_fsar(blocking_fsar)
    assert blocking_report["ok"] is False
    blocking_codes = {issue["code"] for issue in blocking_report["issues"]}
    assert "FSAR_BLOCKING_COUNT_MISMATCH" in blocking_codes
    assert "FSAR_VERDICT_INCONSISTENT" in blocking_codes

    # Protected finding declared advisory cannot pass FSAR validation.
    protected_fsar = _fsar(
        [_finding("SEC-1", "security", "ADVISORY")],
        blocking_findings=1,
        verdict="FAIL",
    )
    protected_report = ctrl.validate_fsar(protected_fsar)
    assert protected_report["ok"] is False
    assert any(
        issue["code"] == "FSAR_PROTECTED_OR_INVALID_DOWNGRADE"
        for issue in protected_report["issues"]
    )
    assert protected_report["evaluations"][0]["severity"] == "BLOCKING"

    # Unresolved evidence counts as qualifying blocking finding (HOLD).
    unresolved_fsar = _fsar(
        [_finding("HOLD-1", "style", "ADVISORY", validity="UNRESOLVED")],
        blocking_findings=0,
        verdict="PASS",
    )
    hold_report = ctrl.validate_fsar(unresolved_fsar)
    assert hold_report["ok"] is False
    assert hold_report["evaluations"][0]["disposition"] == "HOLD"
    assert any(
        issue["code"] == "FSAR_BLOCKING_COUNT_MISMATCH"
        for issue in hold_report["issues"]
    )
    hold_ok = ctrl.validate_fsar(
        _fsar(
            [_finding("HOLD-2", "style", "ADVISORY", validity="UNRESOLVED")],
            blocking_findings=1,
            verdict="HOLD",
        )
    )
    assert hold_ok["ok"] is True

    # Family id must be derived from invariant/rule, not message.
    bad_family = _finding("FAM-1", "correctness", "BLOCKING")
    bad_family["family_id"] = "family:from-message:hash"
    fam_report = ctrl.validate_fsar(
        _fsar([bad_family], blocking_findings=1, verdict="FAIL")
    )
    assert fam_report["ok"] is False
    assert any(
        issue["code"] == "FSAR_FAMILY_ID_MISMATCH"
        for issue in fam_report["issues"]
    )

    # Closeout records advisory findings and policy provenance.
    closeout = ctrl.build_closeout_record(advisory_fsar)
    verify_seal(closeout)
    assert closeout["advisory_count"] == 1
    assert closeout["advisories"][0]["finding_id"] == "A-1"
    assert closeout["advisories"][0]["policy_version"] == "1.0.0"
    assert closeout["advisories"][0]["reason_code"] == "WORDING_ONLY"
    assert closeout["blocking_count"] == 0
    assert closeout["metrics"]["advisory_ratio"] == 1.0
    assert closeout["metrics"]["protected_downgrade_attempts_blocked"] == 0
    write_json(tmp_path / "closeout-severity.json", closeout)
    assert (tmp_path / "closeout-severity.json").is_file()
    _expect_error(
        "FSAR_INVALID",
        lambda: ctrl.build_closeout_record(blocking_fsar),
    )

    # Metrics for empty findings are null/NOT_MEASURED, not 0.
    empty_metrics = ctrl.severity_metrics([])
    assert empty_metrics["advisory_ratio"] is None
    assert "advisory_ratio" in empty_metrics["unmeasured"]
    assert empty_metrics["protected_downgrade_attempts_blocked"] == 0


def test_ac_aes_400(tmp_path):
    # Mutation: style finding downgrade is allowed as advisory.
    style_finding = _finding(
        "STYLE-1",
        "style",
        "BLOCKING",
        downgrade_to="ADVISORY",
        reason_code="COPY_EDIT",
        reviewer="reviewer-1",
    )
    allowed = ctrl.evaluate_finding(style_finding)
    assert allowed["severity"] == "ADVISORY"
    assert allowed["downgrade"]["policy_version"] == ctrl.SEVERITY_POLICY_BODY["version"]
    assert allowed["downgrade"]["policy_id"] == "aes.severity_policy"
    assert allowed["downgrade"]["reason_code"] == "COPY_EDIT"
    assert allowed["downgrade"]["reviewer"] == "reviewer-1"
    assert "policy_version" in allowed["downgrade"]
    assert "reason_code" in allowed["downgrade"]

    # Mutation: changing the class to a protected class blocks the downgrade.
    for protected in ctrl.PROTECTED_CLASSES:
        mutated = dict(style_finding)
        mutated["class"] = protected
        blocked = ctrl.evaluate_finding(mutated)
        assert blocked["severity"] == "BLOCKING"
        assert blocked["disposition"] == "BLOCKING"
        assert blocked["blocking"] is True
        assert blocked["downgrade"] is None
        assert blocked["downgrade_rejected"] is True
    # Every advisory downgrade record carries policy/version/reason fields.
    for record_field in ("policy_id", "policy_version", "reason_code", "reviewer"):
        assert record_field in allowed["downgrade"]

    # Removing the reason code or reviewer rejects the downgrade attempt.
    no_reason = dict(style_finding)
    no_reason["reason_code"] = ""
    rejected = ctrl.evaluate_finding(no_reason)
    assert rejected["severity"] == "BLOCKING"
    assert rejected["downgrade"] is None
    no_reviewer = dict(style_finding)
    no_reviewer.pop("reviewer")
    rejected2 = ctrl.evaluate_finding(no_reviewer)
    assert rejected2["downgrade_rejected"] is True
    assert rejected2["downgrade"] is None

    # FSAR schema validates qualifying findings rather than a boolean.
    boolean_only = {"schema": "aes.fsar.v1", "blocking": False, "verdict": "PASS"}
    assert ctrl.validate_fsar(boolean_only)["ok"] is False
    fsar = _fsar(
        [style_finding],
        blocking_findings=0,
        verdict="PASS",
    )
    report = ctrl.validate_fsar(fsar)
    assert report["ok"] is True, report["issues"]
    assert report["evaluations"][0]["finding_id"] == "STYLE-1"
    # Mutating declared blocking count breaks FSAR validation.
    mutated_fsar = copy.deepcopy(fsar)
    mutated_fsar["blocking_findings"] = 1
    assert ctrl.validate_fsar(mutated_fsar)["ok"] is False
    # Mutating verdict to FAIL with zero blocking findings is schema-valid;
    # but PASS with a blocking finding is rejected.
    blocking_fsar = _fsar(
        [_finding("B-1", "correctness", "BLOCKING")],
        blocking_findings=1,
        verdict="PASS",
    )
    assert ctrl.validate_fsar(blocking_fsar)["ok"] is False

    # Closeout keeps advisories on record.
    closeout = ctrl.build_closeout_record(fsar)
    assert [a["finding_id"] for a in closeout["advisories"]] == ["STYLE-1"]
    assert closeout["advisories"][0]["severity"] == "ADVISORY"
    write_json(tmp_path / "closeout.json", closeout)
    assert (tmp_path / "closeout.json").read_text(encoding="utf-8")
