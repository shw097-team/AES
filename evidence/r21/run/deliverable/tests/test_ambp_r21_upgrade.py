"""AMBP r21 admitted construction-baseline tests (TEST_ENV_ONLY)."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
R21 = ROOT / "evidence/r21/AMBP/r21"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


_CACHE: dict[str, object] = {}


def _validation():
    if "result" not in _CACHE:
        val = _load("validate_r21_for_pytest", R21 / "validation/validate_r21.py")
        _CACHE["result"] = val.validate(ROOT)
        _CACHE["validator"] = val
    return _CACHE["result"]  # type: ignore[return-value]


def test_r21_self_check_pass_and_counts():
    res = _validation()
    assert res["ok"] is True, res["errors"]
    assert res["status"] == "PASS"
    assert res["claim_ceiling"] == "TEST_ENV_ONLY"
    assert res["host_authenticity_verified"] is False
    assert res["runtime_version_carried"] == "1.1.2"
    assert res["runtime_version_bumped"] is False
    assert res["runtime_scope_validation"]["disposition"].startswith("AUTHORITY_PATH_NOT_APPROVED_SCHEDULED_IN_WP-00D")
    assert res["counts"] == {
        "acceptance": 441, "convergence_wps": 29, "dag": 288,
        "new_acceptance": 126, "new_dag": 50, "new_requirements": 24,
        "policy_wps": 14, "requirements": 183, "source_wps": 43,
        "tools": 234, "trace": 183, "oracle_cases": 126,
    }


def test_r21_r20_immutable_and_validator_still_pass():
    v20 = _load("validate_r20_for_r21_pytest", ROOT / "AMBP/r20/validation/validate_r20.py")
    res20 = v20.validate(ROOT)
    assert res20["ok"] is True, res20["errors"]
    assert res20["counts"] == {"requirements": 159, "dag": 238, "acceptance": 315, "trace": 159}
    mirror = _json(R21 / "MIRROR-SYNC.json")
    assert mirror["r20_tree_digest"] == "988ba7e40ba3a9d359763beaa1c21c3f71498945f89e5f665888bdfd28f0a053"
    assert mirror["r20_sources_sha256"] == "2cba42baae6034b10ed6c1d4b30266b963f9ba7d6bcba6a7fd1d784ea1d10e2a"


def test_r21_all_43_wps_and_policy_crosswalk_complete_no_owner_pending():
    crs = _tsv(R21 / "governance/CR-REGISTER.tsv")
    wps = _tsv(R21 / "governance/WP-COVERAGE.tsv")
    gates = _tsv(R21 / "governance/GATE-TASKS.tsv")
    policy = _tsv(R21 / "policy/POLICY-CROSSWALK.tsv")
    assert len(crs) == len(wps) == 43
    assert len(gates) == 7
    assert len(policy) == 14
    assert sum(1 for r in wps if r["source_research"] == "convergence") == 29
    assert sum(1 for r in wps if r["source_research"] == "policy_pack") == 14
    assert all(r["status"] == "ADMITTED_FOR_CONSTRUCTION" for r in crs)
    assert all(r["implementation_status"] == "NOT_STARTED" for r in crs)
    assert all(r["owner_decision_required"] == "false" for r in crs)
    contract = _json(R21 / "full_scope/FULL-IMPLEMENTATION-CONTRACT.json")
    assert contract["full_quantity_required"] is True
    assert contract["scope_reduction_allowed"] is False
    assert contract["partial_acceptance_allowed"] is False
    assert contract["pending_owner_decisions"] == []
    assert len(contract["required_wp_ids"]) == 43
    assert contract["required_r21_task_count"] == 50
    assert contract["completion_predicate"]["all_126_new_acceptance_cases_pass"] is True
    assert contract["runtime_scope_obligation"]["wp_id"] == "WP-00D"
    phase = _json(R21 / "governance/WP-PHASE-PROJECTION.json")
    assert phase["mapping_count"] == 43
    assert len(_tsv(R21 / "governance/WP-ACCEPTANCE-MATRIX.tsv")) == 43
    assert len(_json(R21 / "policy/GATE-POLICY-BINDINGS.json")["gate_bindings"]) == 7


def test_r21_policy_pack_admitted_schema_closed_and_digest_bound():
    import hashlib
    import jsonschema
    pack = _json(R21 / "policy/policy_pack.v1.0.admitted.json")
    schema = _json(R21 / "policy/policy_pack.schema.json")
    jsonschema.validate(pack, schema)
    digest = hashlib.sha256(
        json.dumps(pack, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    adm = _json(R21 / "evidence/R21-POLICY-ADMISSION.json")
    assert pack["status"] == "ADMITTED_PRIMARY_POLICY_PACK_R21"
    assert pack["effective"] is True
    assert pack["policy_version"] == "1.0.0"
    assert len(pack["decision_classes"]) == 14
    assert len(pack["forbid_list"]) == 14
    assert len(pack["escalation"]["exception_classes"]) == 4
    assert len(pack["terminology_map"]) == 18
    assert all(r["category"] in {"ACTION", "SEVERITY", "AMENDMENT", "CLAIM"}
               for r in pack["forbid_list"])
    assert {"egress_class", "audit_core_bypass"}.issubset(
        set(pack["facts_model"]["required_fields"]))
    assert pack["activation_model"]["tunable_thresholds"] == {
        "sample_count": None, "release_cycles": None,
        "unexplained_shadow_disagreements": None,
    }
    assert pack["budget_model"]["scope"]["rolling_window_hours"] is None
    assert pack["escalation"]["package"]["approval_ttl_seconds_max"] is None
    assert pack["escalation"]["package"]["anti_bombing"]["max_pending_per_mission"] is None
    assert adm["policy_pack_digest"] == digest
    assert adm["pending_owner_decisions"] == []
    assert all(v is None for row in pack["budget_model"]["hard_caps"].values()
               for v in row.values())


def test_r21_tool_registry_preserves_r20_and_names_policy_boundaries():
    old = _json(ROOT / "AMBP/r20/TOOLCHAIN-REGISTRY.json")
    new = _json(R21 / "TOOLCHAIN-REGISTRY.json")
    old_by = {t["id"]: t for t in old["tools"]}
    new_by = {t["id"]: t for t in new["tools"]}
    assert len(old_by) == 229
    assert len(new_by) == 234 == new["tool_count"]
    for tid, row in old_by.items():
        assert tid in new_by
        assert new_by[tid]["disposition"] == row["disposition"]
        for key, value in row.items():
            assert new_by[tid].get(key) == value
    assert all(str(t.get("owner") or "").strip() for t in new["tools"])
    assert all(str(t.get("acceptance") or "").strip() for t in new["tools"])
    assert new["r21_added_governance_fields"] == ["owner", "acceptance"]
    assert new_by["policy-opa"]["disposition"] == "SUPPORT_ONLY"
    assert new_by["policy-cedar"]["disposition"] == "SUPPORT_ONLY"
    assert new_by["policy-cedarpy"]["disposition"] == "SUPPORT_ONLY"
    assert new_by["policy-openfga"]["disposition"] == "REJECTED"
    assert new_by["policy-gatekeeper"]["disposition"] == "REJECTED"
    assert all(str(t.get("anti_degradation_rule") or "").strip() for t in new["tools"])


def test_r21_negative_harness_catalog_is_comprehensive_and_temp_only():
    neg = _load("validate_r21_negative_catalog", R21 / "validation/validate_r21_negative.py")
    assert len(neg.MUTATIONS) >= 80
    names = [x[0] for x in neg.MUTATIONS]
    assert len(names) == len(set(names))
    for name, fn, expected in neg.MUTATIONS:
        assert name and callable(fn) and expected


def test_r21_source_obligations_and_convergence_outcome_metrics_are_explicit():
    ob = _json(R21 / "evidence/R21-SOURCE-OBLIGATIONS.json")
    assert ob["work_package_count"] == 43 and len(ob["work_packages"]) == 43
    cases = {c["id"]: c for c in _json(R21 / "sources.json")["acceptance_cases"]}
    wp05a = cases[ob["work_packages"]["WP-05A"]["dedicated_acceptance_case"]]["expected"]
    for token in ("scope 大小寫", "route M1/M2", "bind-goal/import-native",
                  "binding_v1 LF", "anchor shipped bytes", "task_id",
                  "post-closeout install/readback", "VM Muse",
                  "matrix_pass_rate_by_site", "legacy_defects_with_dedicated_receipt"):
        assert token in wp05a
    wp06a = cases[ob["work_packages"]["WP-06A"]["dedicated_acceptance_case"]]["expected"]
    assert "20–50" in wp06a and "2026-12-26" in wp06a and "pass^k" in wp06a
    wp00d = cases[ob["work_packages"]["WP-00D"]["dedicated_acceptance_case"]]["expected"]
    assert "≥557" in wp00d and "v1/tests" in wp00d and "DENY" in wp00d
    wppp13 = cases[ob["work_packages"]["WP-PP-13"]["dedicated_acceptance_case"]]["expected"]
    assert "12 categories" in wppp13 and "hook fail-open" in wppp13 and "TOCTOU" in wppp13
    # Policy-superseded source wording is provenance-only, never active normative text.
    assert "30 samples" not in cases[ob["work_packages"]["WP-01E2"]["dedicated_acceptance_case"]]["expected"]
    assert "separate Owner decision" not in wp05a
    assert "separate Owner decision" not in cases[ob["work_packages"]["WP-01E2"]["dedicated_acceptance_case"]]["expected"]
    ob_01e2 = ob["work_packages"]["WP-01E2"]
    assert "NON_NORMATIVE_PROVENANCE" in ob_01e2["source_provenance_disposition"]
    assert any("separate Owner decision" in c["raw_text"] for c in ob_01e2["superseded_source_clauses"])
    ob_pp06 = ob["work_packages"]["WP-PP-06"]
    assert "rolling 24h" in ob_pp06["source_title_raw"] and "24h" not in ob_pp06["title"]
    metrics = _json(R21 / "full_scope/CONVERGENCE-OUTCOME-METRICS.json")
    by_id = {m["id"]: m for m in metrics["metrics"]}
    assert by_id["M-RESEAL-WALL-DELTA-PCT"]["threshold"] == 50
    assert by_id["M-ZERO-CHANGE-RESEAL-COUNT-DELTA-PCT"]["threshold"] == 50
    assert by_id["M-FSAR-BLOCKING-CAPTURE-NO-DECREASE"]["threshold"] == 0
    assert by_id["M-BLOCKING-TRAJECTORY-MONOTONIC"]["threshold"] is True
    assert by_id["M-CONVERGENCE-ROUNDS-MAX"]["threshold"] == 6
    assert all(m["on_fail"] == "FAIL_HOLD" for m in metrics["metrics"])
