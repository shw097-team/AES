"""REQ-AES-121 positive (AC-AES-206): single CR namespace, CEE, nonblocking."""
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


def _req_ids():
    sources = tools_v1.load_json(tools_v1.resolve_sources_path(REPO_ROOT))
    return [r["id"] for r in sources["requirements"]]


def test_req_121_positive():
    req_ids = _req_ids()

    # Single CR namespace/crosswalk parser over the real r14 register (20 CRs).
    cr_path = governance_v1.resolve_cr_register_path(REPO_ROOT)
    assert cr_path.is_file()
    crs = governance_v1.load_cr_register(cr_path)
    assert len(crs) == 20
    assert [c["cr_id"] for c in crs] == governance_v1.expected_cr_ids()
    assert all(c["namespace"] == "CR-V1" for c in crs)
    assert governance_v1.validate_cr_register(crs, known_req_ids=req_ids) == []
    assert governance_v1.validate_single_cr_namespace(
        [{"namespace": "CR-V1", "entries": crs}]) == []

    crosswalk = json.loads(
        (EVID / "cr-crosswalk.v1.json").read_text(encoding="utf-8"))
    assert crosswalk["kind"] == "AES_V1_CR_CROSSWALK"
    assert crosswalk["namespace"] == "CR-V1"
    assert crosswalk["cr_count"] == 20
    assert crosswalk["cr_ids"] == governance_v1.expected_cr_ids()
    assert crosswalk["obligations_preserved"] is True
    assert crosswalk["legacy_namespaces"] == []
    assert crosswalk["claim_ceiling"] == "TEST_ENV_ONLY"
    assert set(crosswalk["linked_req_ids"]) <= set(req_ids)
    assert len(crosswalk["crosswalk"]) == 20
    for row in crosswalk["crosswalk"]:
        assert row["namespace"] == "CR-V1"
        assert row["linked_reqs"] and row["closure_gates"]
        assert row["owner"] and row["closure_required"] and row["status"]

    # Owner decision / impact fields + ABAR/Grant inputs.
    owner_inputs = json.loads(
        (EVID / "owner-decision-inputs.json").read_text(encoding="utf-8"))
    assert owner_inputs["cr_count"] == 20
    assert len(owner_inputs["decisions"]) == 20
    owner_ref = AES_ROOT / "AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md"
    assert owner_ref.is_file()
    for item in owner_inputs["decisions"]:
        assert item["owner"]
        assert item["decision_required"] is True
        assert item["decision_value"] == "CLOSED"
        assert item["decision_status"] == "OWNER_DECISION_RECORDED"
        assert item["owner_decision_ref"] == "AMBP/OWNER-AUTHORIZATION-2026-12-23-v1-loop.md"
        assert item["closure_evidence"] and all((AES_ROOT / r).is_file() for r in item["closure_evidence"])
        assert item["required_decision_fields"] == [
            "cr_id", "owner", "decision", "rationale"]
        assert item["required_impact_fields"] == [
            "affected_reqs", "affected_gates", "affected_workstreams", "summary"]
        assert item["abar_input"] is True and item["grant_input"] is True
    assert all(row["status"] == "CLOSED_V1_LOCAL_TESTED"
               for row in crosswalk["crosswalk"])

    valid_decision = {
        "cr_id": "CR-V1-01",
        "owner": "Main",
        "decision": "ADDRESSED_BY_V1_SCOPE",
        "rationale": "synthetic TEST_ENV_ONLY schema probe; not an Owner approval",
        "impact_analysis": {
            "affected_reqs": ["REQ-AES-107", "REQ-AES-110"],
            "affected_gates": ["G00", "G02", "ABAR"],
            "affected_workstreams": ["CORE", "BC"],
            "summary": "synthetic impact analysis probe",
        },
        "abar_input": "ABAR-INPUT-PROBE",
        "grant_input": "GRANT-INPUT-PROBE",
    }
    assert governance_v1.validate_owner_decision(
        valid_decision, cr_ids=[c["cr_id"] for c in crs]) == []

    abar_grant = json.loads(
        (EVID / "abar-grant-inputs.json").read_text(encoding="utf-8"))
    assert abar_grant["kind"] == "AES_V1_ABAR_GRANT_INPUTS"
    assert abar_grant["cr_count"] == 20
    assert abar_grant["grant_input"]["must_reference_cr"] is True
    assert set(abar_grant["grant_input"]["cr_ids"]) == set(crosswalk["cr_ids"])
    assert abar_grant["grant_input"]["closure_required_all"] is True
    flattened = sorted({cid for ids in abar_grant["gate_index"].values() for cid in ids})
    assert flattened == sorted(crosswalk["cr_ids"])
    assert len(abar_grant["p0_cr_ids"]) == 17

    # CEE fixed DESCRIPTIVE_ONLY; no relative advantage / superiority gate.
    profile = json.loads(
        (AES_ROOT / "core" / "profiles" / "aes-joint.json").read_text(encoding="utf-8"))
    assert profile["cee_claim"] == "DESCRIPTIVE_ONLY"
    assert governance_v1.validate_cee_policy(profile) == []
    cee_check = json.loads(
        (EVID / "cee-policy-check.json").read_text(encoding="utf-8"))
    assert cee_check["enforced"] is True
    assert cee_check["observed_mode"] == "DESCRIPTIVE_ONLY"
    assert cee_check["required_mode"] == "DESCRIPTIVE_ONLY"
    assert cee_check["relative_advantage_gate"] is False
    assert cee_check["superiority_gate"] is False
    assert cee_check["missing_telemetry_value"] is None
    assert cee_check["errors"] == []

    # Owner work license, external evaluation and J5 are nonblocking optional-only.
    assert profile["nonblocking"] == list(governance_v1.NONBLOCKING_OPTIONAL_ITEMS)
    assert governance_v1.validate_nonblocking_optional(profile) == []
    optional_check = json.loads(
        (EVID / "nonblocking-optional-check.json").read_text(encoding="utf-8"))
    assert optional_check["enforced"] is True
    assert optional_check["errors"] == []
    assert {i["id"] for i in optional_check["items"]} == set(
        governance_v1.NONBLOCKING_OPTIONAL_ITEMS)
    assert all(i["optional"] is True and i["blocking"] is False
               for i in optional_check["items"])

    # Governance overhead metric is computable and within threshold.
    weight = json.loads(
        (EVID / "governance-weight.json").read_text(encoding="utf-8"))
    metrics = weight["metrics"]
    assert metrics["requirements"] == 130
    assert metrics["cr_count"] == 20
    assert metrics["named_workstreams"] == 78
    assert metrics["gates"] == 11
    assert metrics["tools"] == 229
    assert metrics["overhead_ratio"] == 1.923
    assert metrics["threshold"] == 3.0
    assert metrics["new_runtime_active_tools"] == 0
    assert metrics["new_scheduler"] == 0
    assert metrics["new_planner"] == 0
    assert metrics["new_daemon"] == 0
    assert metrics["shared_reviewer_capability"] == 1
    assert metrics["alias_disposition_conflicts"] == 0
    assert metrics["tools_missing_adr"] == 0
    assert weight["within_threshold"] is True
    assert weight["governance_bloat_flags"] == []
    assert weight["claim_ceiling"] == "TEST_ENV_ONLY"
    recomputed = governance_v1.compute_governance_overhead(
        requirement_count=130, cr_count=20, named_workstreams=78,
        tool_count=229, gate_count=11)
    assert recomputed["metrics"] == metrics
    assert recomputed["within_threshold"] is True

    # No second SSOT / plan / scheduler / ruleset modification claims.
    claims = json.loads(
        (EVID / "governance-claims.json").read_text(encoding="utf-8"))
    assert governance_v1.validate_governance_claims(claims) == []
    assert claims["ruleset"]["modified"] is False
    ruleset_a = {"required_checks": ["validate"], "protection": "main"}
    ruleset_b = copy.deepcopy(ruleset_a)
    assert governance_v1.guard_ruleset_unchanged(ruleset_a, ruleset_b) == []
    assert governance_v1.guard_ruleset_unchanged("a" * 64, "a" * 64) == []

    # Valid bounded exception (named CR + scope + expiry + rollback).
    valid_exception = {
        "cr_id": "CR-V1-01",
        "scope": "TEST_ENV_ONLY bounded probe",
        "expires_at": "2026-12-30T00:00:00Z",
        "rollback": "remove probe; no runtime change",
    }
    assert governance_v1.validate_exceptions(
        [valid_exception], cr_ids=[c["cr_id"] for c in crs], now=AS_OF) == []

    # Generated negative artifact all rejected.
    neg = json.loads(
        (EVID / "negative-results.json").read_text(encoding="utf-8"))
    assert neg["all_rejected"] is True
    assert neg["case_count"] == neg["passed_count"]
    assert neg["case_count"] >= 24
