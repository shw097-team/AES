"""REQ-AES-121 negative (AC-AES-207): governance/SSOT/ruleset fail-closed."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

AES_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = AES_ROOT.parent
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import governance_v1, tools_v1  # noqa: E402

AS_OF = "2026-12-23T00:00:00Z"
EVID = AES_ROOT / "evidence" / "v1" / "governance"
R14 = (REPO_ROOT / "research" / "aes-v1.0.0-ambp-r14-review-2026-12-23"
       / "deliverable" / "AMBP")


def _has(errors, prefix):
    return any(e == prefix or e.startswith(prefix) for e in errors)


def _valid_decision():
    return {
        "cr_id": "CR-V1-01",
        "owner": "Main",
        "decision": "ADDRESSED_BY_V1_SCOPE",
        "rationale": "synthetic TEST_ENV_ONLY schema probe",
        "impact_analysis": {
            "affected_reqs": ["REQ-AES-107"],
            "affected_gates": ["G00"],
            "affected_workstreams": ["CORE"],
            "summary": "synthetic impact",
        },
        "abar_input": "ABAR-INPUT-PROBE",
        "grant_input": "GRANT-INPUT-PROBE",
    }


def test_req_121_negative():
    crs = governance_v1.load_cr_register(
        governance_v1.resolve_cr_register_path(REPO_ROOT))
    sources = tools_v1.load_json(tools_v1.resolve_sources_path(REPO_ROOT))
    req_ids = [r["id"] for r in sources["requirements"]]
    cr_ids = [c["cr_id"] for c in crs]
    profile = json.loads(
        (AES_ROOT / "core" / "profiles" / "aes-joint.json").read_text(encoding="utf-8"))

    # 1. Duplicate / foreign CR namespace rejected.
    errors = governance_v1.validate_single_cr_namespace([
        {"namespace": "CR-V1", "entries": crs},
        {"namespace": "CR-V1", "entries": copy.deepcopy(crs)},
    ])
    assert "CR_NAMESPACE_DUPLICATE:CR-V1" in errors
    foreign = copy.deepcopy(crs[0])
    foreign["cr_id"] = "CR-V2-01"
    errors = governance_v1.validate_single_cr_namespace([
        {"namespace": "CR-V1", "entries": crs},
        {"namespace": "CR-V2", "entries": [foreign]},
    ])
    assert "CR_NAMESPACE_FOREIGN:CR-V2" in errors
    assert _has(errors, "CR_NAMESPACE_OBLIGATION_DUPLICATE")

    # 2. CR register structural negatives.
    dup = copy.deepcopy(crs) + [copy.deepcopy(crs[0])]
    assert "CR_ID_DUPLICATE:CR-V1-01" in governance_v1.validate_cr_register(
        dup, known_req_ids=req_ids, strict_count=False)
    short = copy.deepcopy(crs[:-1])
    assert "CR_COUNT_MISMATCH:19" in governance_v1.validate_cr_register(
        short, known_req_ids=req_ids)
    bad_row = copy.deepcopy(crs)
    bad_row[0]["severity"] = "P9"
    assert "CR_SEVERITY_INVALID:CR-V1-01:P9" in governance_v1.validate_cr_register(
        bad_row, known_req_ids=req_ids)
    bad_row = copy.deepcopy(crs)
    bad_row[0]["linked_reqs"] = [999]
    assert "CR_LINKED_REQ_UNKNOWN:CR-V1-01:REQ-AES-999" in \
        governance_v1.validate_cr_register(bad_row, known_req_ids=req_ids)
    foreign_row = copy.deepcopy(crs)
    foreign_row[0]["cr_id"] = "CR-V2-01"
    assert "CR_NAMESPACE_FOREIGN:CR-V2" in governance_v1.validate_cr_register(
        foreign_row, known_req_ids=req_ids)

    # 3. Owner decision / impact / ABAR-Grant fields required.
    base = _valid_decision()
    assert governance_v1.validate_owner_decision(base, cr_ids=cr_ids) == []
    for mutate, expected in (
        (lambda d: d.pop("impact_analysis"), "OWNER_IMPACT_MISSING"),
        (lambda d: d["impact_analysis"].pop("affected_reqs"),
         "OWNER_IMPACT_FIELD_MISSING:affected_reqs"),
        (lambda d: d["impact_analysis"].pop("affected_gates"),
         "OWNER_IMPACT_FIELD_MISSING:affected_gates"),
        (lambda d: d["impact_analysis"].pop("affected_workstreams"),
         "OWNER_IMPACT_FIELD_MISSING:affected_workstreams"),
        (lambda d: d["impact_analysis"].pop("summary"),
         "OWNER_IMPACT_SUMMARY_MISSING"),
        (lambda d: d.pop("owner"), "OWNER_DECISION_FIELD_MISSING:owner"),
        (lambda d: d.pop("rationale"), "OWNER_DECISION_FIELD_MISSING:rationale"),
        (lambda d: d.pop("abar_input"), "OWNER_DECISION_FIELD_MISSING:abar_input"),
        (lambda d: d.pop("grant_input"), "OWNER_DECISION_FIELD_MISSING:grant_input"),
        (lambda d: d.update({"decision": "FORCE_CLOSE"}), "OWNER_DECISION_INVALID"),
        (lambda d: d.update({"cr_id": "CR-V1-99"}),
         "OWNER_DECISION_CR_UNKNOWN:CR-V1-99"),
    ):
        mutated = copy.deepcopy(base)
        mutate(mutated)
        errors = governance_v1.validate_owner_decision(mutated, cr_ids=cr_ids)
        assert _has(errors, expected), (expected, errors)

    # 4. CEE fixed DESCRIPTIVE_ONLY; no relative-advantage / superiority gate.
    assert _has(
        governance_v1.validate_cee_policy(
            {"cee_claim": "RELATIVE_ADVANTAGE"}),
        "CEE_MODE_INVALID")
    assert _has(
        governance_v1.validate_cee_policy(profile | {"cee_claim": "BENCHMARK_GATE"}),
        "CEE_MODE_INVALID")
    for key in ("superiority_gate", "relative_advantage_gate",
                "comparative_gate", "release_gate_on_cee"):
        errors = governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY", key: True})
        assert _has(errors, f"CEE_SUPERIORITY_GATE_FORBIDDEN:{key}"), (key, errors)
    assert "CEE_SUPERIORITY_GATE_FORBIDDEN:relative_advantage_gate" in \
        governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY", "cee": {"relative_advantage_gate": True}})
    assert "CEE_MISSING_TELEMETRY_MUST_BE_NULL" in \
        governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY", "missing_telemetry_value": 0})
    assert "CEE_MISSING_TELEMETRY_MUST_BE_NULL" in \
        governance_v1.validate_cee_policy(
            {"cee_claim": "DESCRIPTIVE_ONLY",
             "budget": {"missing_telemetry_value": 0}})

    # 5. Optional items cannot become blocking or be removed.
    assert governance_v1.validate_nonblocking_optional(profile) == []
    blocking = copy.deepcopy(profile)
    blocking["blocking_gates"] = ["EXTERNAL_INDEPENDENT_EVALUATION"]
    assert "OPTIONAL_ITEM_BLOCKING:EXTERNAL_INDEPENDENT_EVALUATION" in \
        governance_v1.validate_nonblocking_optional(blocking)
    missing = copy.deepcopy(profile)
    missing["nonblocking"] = ["OWNER_WORK_LICENSE_SELECTION"]
    errors = governance_v1.validate_nonblocking_optional(missing)
    assert "NONBLOCKING_ITEM_MISSING:EXTERNAL_INDEPENDENT_EVALUATION" in errors
    assert "NONBLOCKING_ITEM_MISSING:J5_HOST_SIGNATURE" in errors
    nested = copy.deepcopy(profile)
    nested["optional_items"] = {
        "J5_HOST_SIGNATURE": {"blocking": True, "required": True}}
    assert "OPTIONAL_ITEM_BLOCKING:J5_HOST_SIGNATURE" in \
        governance_v1.validate_nonblocking_optional(nested)
    assert "OPTIONAL_ITEM_BLOCKING:J5_HOST_SIGNATURE" in \
        governance_v1.validate_nonblocking_optional(
            profile, classifications={"J5_HOST_SIGNATURE": True})

    # 6. Second SSOT / plan / scheduler / ruleset modification claims rejected.
    for claim, expected in (
        ({"second_ssot": True}, "SECOND_SSOT_CLAIM"),
        ({"claims": {"second_ssot": True}}, "SECOND_SSOT_CLAIM"),
        ({"second_sbb_registry": True}, "SECOND_SBB_REGISTRY_CLAIM"),
        ({"second_plan_registry": True}, "SECOND_PLAN_REGISTRY_CLAIM"),
        ({"second_requirement_ssot": True}, "SECOND_REQUIREMENTS_SSOT_CLAIM"),
        ({"new_scheduler": True}, "SECOND_SCHEDULER_CLAIM"),
        ({"second_scheduler": True}, "SECOND_SCHEDULER_CLAIM"),
        ({"new_planner": True}, "SECOND_PLANNER_CLAIM"),
        ({"new_runtime": True}, "FOURTH_RUNTIME_CLAIM"),
        ({"new_daemon": True}, "NEW_DAEMON_CLAIM"),
        ({"new_resident_role": True}, "NEW_RESIDENT_ROLE_CLAIM"),
        ({"ruleset_modified": True}, "RULESET_MODIFICATION_CLAIM"),
        ({"second_ruleset": True}, "SECOND_RULESET_CLAIM"),
        ({"required_check_identity_changed": True},
         "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM"),
        ({"required_check_renamed": True},
         "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM"),
        ({"ruleset": {"before_sha256": "a" * 64, "after_sha256": "b" * 64}},
         "RULESET_MODIFICATION_CLAIM"),
        ({"ruleset": {"required_checks_before": ["validate"],
                      "required_checks_after": ["validate-v2"]}},
         "REQUIRED_CHECK_IDENTITY_CHANGE_CLAIM"),
    ):
        errors = governance_v1.validate_governance_claims(claim)
        assert _has(errors, expected), (claim, expected, errors)

    assert governance_v1.guard_ruleset_unchanged("a" * 64, "b" * 64) == [
        "RULESET_MODIFICATION_CLAIM"]
    assert governance_v1.guard_ruleset_unchanged(
        {"required_checks": ["validate"]},
        {"required_checks": ["validate-v2"]}) == ["RULESET_MODIFICATION_CLAIM"]

    # 7. Exceptions need named CR + scope + expiry + rollback and cannot be expired.
    for entry, expected in (
        ({"scope": "local", "expires_at": "2026-12-30T00:00:00Z",
          "rollback": "revert"}, "EXCEPTION_FIELD_MISSING"),
        ({"cr_id": "CR-V1-99", "scope": "local",
          "expires_at": "2026-12-30T00:00:00Z", "rollback": "revert"},
         "EXCEPTION_CR_UNKNOWN:CR-V1-99"),
        ({"cr_id": "CR-V1-01", "expires_at": "2026-12-30T00:00:00Z",
          "rollback": "revert"}, "EXCEPTION_FIELD_MISSING:CR-V1-01:scope"),
        ({"cr_id": "CR-V1-01", "scope": "local", "rollback": "revert"},
         "EXCEPTION_EXPIRY_INVALID:CR-V1-01"),
        ({"cr_id": "CR-V1-01", "scope": "local", "expires_at": "not-a-date",
          "rollback": "revert"}, "EXCEPTION_EXPIRY_INVALID:CR-V1-01"),
        ({"cr_id": "CR-V1-01", "scope": "local",
          "expires_at": "2026-12-20T00:00:00Z", "rollback": "revert"},
         "EXCEPTION_EXPIRED:CR-V1-01"),
        ({"cr_id": "CR-V1-01", "scope": "local",
          "expires_at": "2026-12-30T00:00:00Z"},
         "EXCEPTION_FIELD_MISSING:CR-V1-01:rollback"),
    ):
        errors = governance_v1.validate_exception(
            entry, cr_ids=cr_ids, now=AS_OF)
        assert _has(errors, expected), (expected, errors)
    assert governance_v1.validate_exceptions(
        [{"cr_id": "CR-V1-01", "scope": "local", "rollback": "revert",
          "expires_at": "2026-12-30T00:00:00Z"}],
        cr_ids=cr_ids, now="2026-12-31T00:00:00Z") == [
            "EXCEPTION_EXPIRED:CR-V1-01"]

    # 8. Governance bloat is flagged and threshold breach is detected.
    bloated = governance_v1.compute_governance_overhead(
        requirement_count=130, cr_count=20, named_workstreams=78,
        new_daemon=1, new_scheduler=1, new_planner=1,
        new_runtime_active_tools=2, shared_reviewer_capability=2,
        alias_disposition_conflicts=1, tools_missing_adr=1)
    flags = set(bloated["governance_bloat_flags"])
    assert {"NEW_DAEMON", "NEW_SCHEDULER", "NEW_PLANNER",
            "NEW_RUNTIME_ACTIVE_TOOL", "SHARED_REVIEWER_CAPABILITY_NOT_SINGLE",
            "ALIAS_DISPOSITION_CONFLICT", "TOOLS_MISSING_ADR"} <= flags
    heavy = governance_v1.compute_governance_overhead(
        requirement_count=130, cr_count=20, named_workstreams=10)
    assert heavy["within_threshold"] is False
    assert "OVERHEAD_THRESHOLD_EXCEEDED" in heavy["governance_bloat_flags"]

    # 9. Generated negative artifact.
    neg = json.loads(
        (EVID / "negative-results.json").read_text(encoding="utf-8"))
    assert neg["all_rejected"] is True
    assert neg["case_count"] == neg["passed_count"]
