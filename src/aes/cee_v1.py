"""AES v1.0.0 CEE descriptive three-convergence contracts (REQ-AES-123).

Three engineering convergence contracts are defined with an explicit
denominator, raw-record schema and missing-value rule:

* ``COST_LATENCY``
* ``BOUNDED_REPAIR``
* ``ARCHITECTURE_COMPLEXITY``

Missing telemetry is always ``null`` / ``NOT_MEASURED`` and is never coerced to
``0``.  CEE is fixed at ``DESCRIPTIVE_ONLY``: there is no relative-superiority
release gate, and a descriptive comparison is only reported when arms are
matched on task set, model, budget and held-out dataset provenance and scored
by a blind judge with provenance.  Otherwise the result is ``NOT_MEASURED`` or
``LIMITED``.

Pure standard library.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re

CLAIM_CEILING = "TEST_ENV_ONLY"
CLAIM_SCOPE = "DESCRIPTIVE_ONLY"
V1_VERSION = "1.0.0"
V1_ORIGIN = "LOCAL_DESCRIPTIVE_FIXTURE_EPISODE_NOT_PROVIDER_TELEMETRY"
CONTRACT_VERSION = "1.0.0"

CONTRACT_NAMES = ("COST_LATENCY", "BOUNDED_REPAIR", "ARCHITECTURE_COMPLEXITY")
NOT_MEASURED = "NOT_MEASURED"
MEASURED = "MEASURED"
DESCRIPTIVE = "DESCRIPTIVE"
LIMITED = "LIMITED"
REJECTED = "REJECTED"

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_MISSING = object()

FORBIDDEN_GATE_KEYS = frozenset(
    {
        "release_gate",
        "superiority_gate",
        "relative_superiority",
        "relative_superiority_gate",
        "advantage_gate",
        "must_exceed",
        "required_delta",
        "winner_required",
        "gate_decision",
        "release_gate_passed",
        "superiority_claim",
    }
)
_FORBIDDEN_SOURCE_KINDS = frozenset(
    {"PAPER", "ARXIV", "ARXIV_PAPER", "LITERATURE", "HISTORICAL_R12", "R12", "R12_RESULT"}
)
_PAPER_OR_R12_MARKERS = (
    "PAPER",
    "ARXIV",
    "LITERATURE",
    "HISTORICAL",
    "R12",
    "2612.",
)

CONTRACTS: dict[str, dict] = {
    "COST_LATENCY": {
        "contract_id": "CEE-CONV-COST_LATENCY",
        "contract": "COST_LATENCY",
        "version": CONTRACT_VERSION,
        "raw_record_kind": "CEE_COST_LATENCY_RAW_RECORD",
        "description": (
            "Descriptive cost and latency per measured v1 task run. "
            "Denominator is measured runs carrying the metric; missing values "
            "are excluded and reported as null/NOT_MEASURED."
        ),
        "denominator": {
            "name": "measured_task_runs_with_metric",
            "definition": (
                "For each metric: number of v1 actual run records with a non-null "
                "numeric value for that metric.  Contract-level denominator: number "
                "of records with at least one measured cost/latency metric."
            ),
        },
        "missing_rule": "NULL_NOT_ZERO",
        "raw_record_fields": ("record_id", "task_id", "arm", "origin", "aes_version", "raw_ref"),
        "metrics": {
            "wall_seconds": {
                "unit": "seconds",
                "aggregation": "mean",
                "denominator": "measured_runs_with_wall_seconds",
            },
            "tokens": {
                "unit": "tokens",
                "aggregation": "mean",
                "denominator": "measured_runs_with_tokens",
            },
            "cost_usd": {
                "unit": "USD",
                "aggregation": "mean",
                "denominator": "measured_runs_with_cost_usd",
            },
            "tool_calls": {
                "unit": "calls",
                "aggregation": "mean",
                "denominator": "measured_runs_with_tool_calls",
            },
        },
    },
    "BOUNDED_REPAIR": {
        "contract_id": "CEE-CONV-BOUNDED_REPAIR",
        "contract": "BOUNDED_REPAIR",
        "version": CONTRACT_VERSION,
        "raw_record_kind": "CEE_BOUNDED_REPAIR_RAW_RECORD",
        "description": (
            "Descriptive bounded-repair measurement over repair episodes/root-cause "
            "records: rounds used, strategies used per root cause, and UNKNOWN "
            "reconciliation rate.  Caps are reported (max_rounds=3, "
            "max_strategies_per_root_cause=2) without becoming a release gate."
        ),
        "denominator": {
            "name": "measured_repair_episodes",
            "definition": (
                "Rounds/strategies: number of measured repair episodes for the metric. "
                "UNKNOWN reconciliation rate: sum of unknown_total across episodes where "
                "both unknown_total and unknown_reconciled are measured; undefined "
                "(null/NOT_MEASURED) when denominator is zero."
            ),
        },
        "caps": {"max_rounds": 3, "max_strategies_per_root_cause": 2},
        "missing_rule": "NULL_NOT_ZERO",
        "raw_record_fields": (
            "record_id",
            "task_id",
            "arm",
            "origin",
            "aes_version",
            "raw_ref",
            "rounds",
            "strategies",
            "unknown_total",
            "unknown_reconciled",
        ),
        "metrics": {
            "rounds": {
                "unit": "rounds",
                "aggregation": "mean",
                "denominator": "measured_episodes_with_rounds",
            },
            "strategies": {
                "unit": "strategies",
                "aggregation": "mean",
                "denominator": "measured_episodes_with_strategies",
            },
            "unknown_reconciliation_rate": {
                "unit": "ratio",
                "aggregation": "sum_reconciled_over_sum_total",
                "denominator": "sum_unknown_total_across_measured_episodes",
            },
        },
    },
    "ARCHITECTURE_COMPLEXITY": {
        "contract_id": "CEE-CONV-ARCHITECTURE_COMPLEXITY",
        "contract": "ARCHITECTURE_COMPLEXITY",
        "version": CONTRACT_VERSION,
        "raw_record_kind": "CEE_ARCHITECTURE_COMPLEXITY_RAW_RECORD",
        "description": (
            "Descriptive architecture complexity per measured architecture snapshot: "
            "runtime count, role count, contract count, and duplicate SSOT count. "
            "Missing snapshot fields are null/NOT_MEASURED."
        ),
        "denominator": {
            "name": "measured_architecture_snapshots",
            "definition": (
                "Number of architecture audit snapshots carrying the metric. "
                "duplicate_ssot_count is summed across snapshots with measured "
                "ssot_groups; runtime/roles/contracts are means per snapshot."
            ),
        },
        "missing_rule": "NULL_NOT_ZERO",
        "raw_record_fields": ("record_id", "task_id", "arm", "origin", "aes_version", "raw_ref"),
        "metrics": {
            "runtime": {
                "unit": "distinct_ids",
                "aggregation": "mean_per_snapshot",
                "denominator": "measured_architecture_snapshots",
            },
            "roles": {
                "unit": "distinct_ids",
                "aggregation": "mean_per_snapshot",
                "denominator": "measured_architecture_snapshots",
            },
            "contracts": {
                "unit": "distinct_ids",
                "aggregation": "mean_per_snapshot",
                "denominator": "measured_architecture_snapshots",
            },
            "duplicate_ssot_count": {
                "unit": "duplicate_groups",
                "aggregation": "sum_across_measured_snapshots",
                "denominator": "measured_architecture_snapshots",
            },
        },
    },
}


def canonical_bytes(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_canonical(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(value, float) and not math.isfinite(value):
        return False
    return True


def describe_contracts() -> dict:
    """Return a deep copy of the three descriptive contract definitions."""
    return {
        "kind": "AES_CEE_CONVERGENCE_CONTRACTS",
        "schema_version": 1,
        "contract_version": CONTRACT_VERSION,
        "claim_scope": CLAIM_SCOPE,
        "missing_rule": "NULL_NOT_ZERO",
        "contracts": copy.deepcopy(CONTRACTS),
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def _raw_metric(record: dict, name: str):
    """Lookup a metric in ``metrics`` or at record top level; None/missing -> _MISSING."""
    metrics = record.get("metrics")
    if isinstance(metrics, dict) and name in metrics:
        value = metrics[name]
    elif name in record:
        value = record[name]
    else:
        return _MISSING
    if value is None:
        return _MISSING
    return value


def _looks_paper_or_r12(value) -> bool:
    if not isinstance(value, str):
        return False
    text = value.upper()
    return any(marker in text for marker in _PAPER_OR_R12_MARKERS)


def _validate_record_common(record, contract: str) -> tuple[list[str], str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["RAW_RECORD_NOT_OBJECT"], f"<{contract}:unknown>"
    rid_value = record.get("record_id")
    rid = str(rid_value) if _nonempty_str(rid_value) else f"<{contract}:unknown>"
    if not _nonempty_str(rid_value):
        errors.append(f"RAW_RECORD_ID_MISSING:{contract}")
    declared_contract = record.get("contract")
    if declared_contract is not None and declared_contract != contract:
        errors.append(f"RECORD_CONTRACT_MISMATCH:{rid}:{declared_contract}")
    kind = record.get("kind")
    if kind is not None and kind != CONTRACTS[contract]["raw_record_kind"]:
        errors.append(f"RAW_RECORD_KIND_MISMATCH:{rid}")

    origin = record.get("origin")
    if origin != V1_ORIGIN:
        errors.append(f"NON_V1_ORIGIN_REJECTED:{rid}")
        if _looks_paper_or_r12(origin):
            errors.append(f"PAPER_OR_R12_MASQUERADE_REJECTED:{rid}")
    aes_version = record.get("aes_version")
    if aes_version != V1_VERSION:
        errors.append(f"NON_V1_VERSION_REJECTED:{rid}")
        if _looks_paper_or_r12(str(aes_version)):
            errors.append(f"PAPER_OR_R12_MASQUERADE_REJECTED:{rid}")
    source_kind = record.get("source_kind")
    if isinstance(source_kind, str) and source_kind.upper() in _FORBIDDEN_SOURCE_KINDS:
        errors.append(f"PAPER_OR_R12_MASQUERADE_REJECTED:{rid}")
    for marker_key in ("paper_ref", "historical_ref", "r12_ref", "r12_result_ref", "paper_number"):
        if record.get(marker_key) is not None and record.get(marker_key) != "":
            if marker_key == "paper_number":
                errors.append(f"PAPER_OR_R12_MASQUERADE_REJECTED:{rid}")
            else:
                errors.append(f"PAPER_OR_R12_MASQUERADE_REJECTED:{rid}")
    if not _nonempty_str(record.get("raw_ref")):
        errors.append(f"RAW_REF_MISSING:{rid}")

    # Missing values must be null/absent, never zero-filled.
    if record.get("zero_filled") is True or record.get("default_zero") is True:
        errors.append(f"ZERO_FILL_FORBIDDEN:{rid}")
    imputation = record.get("imputation")
    if isinstance(imputation, str) and imputation.upper() in (
        "ZERO",
        "ZERO_FILL",
        "COALESCE_ZERO",
    ):
        errors.append(f"ZERO_FILL_FORBIDDEN:{rid}")
    policy = record.get("missing_value_policy")
    if isinstance(policy, str) and policy.upper() in ("ZERO", "ZERO_FILL"):
        errors.append(f"ZERO_FILL_FORBIDDEN:{rid}")
    for list_key in ("missing_fields", "not_measured_fields", "null_fields"):
        listed = record.get(list_key)
        if isinstance(listed, list):
            for field in listed:
                if isinstance(field, str) and _raw_metric(record, field) is not _MISSING:
                    errors.append(f"ZERO_FILL_FORBIDDEN:{rid}:{field}")
    for status_key in ("field_status", "metric_status"):
        status_map = record.get(status_key)
        if isinstance(status_map, dict):
            for field, status in status_map.items():
                if str(status).upper() == NOT_MEASURED and _raw_metric(record, field) is not _MISSING:
                    errors.append(f"ZERO_FILL_FORBIDDEN:{rid}:{field}")
    return sorted(set(errors)), rid


def _validate_numeric_metric(record: dict, rid: str, field: str, errors: list[str]) -> None:
    value = _raw_metric(record, field)
    if value is _MISSING:
        return
    if not _is_number(value) or float(value) < 0:
        errors.append(f"METRIC_INVALID:{rid}:{field}")


def _validate_contract_specific(record: dict, contract: str, rid: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return errors
    if contract == "COST_LATENCY":
        for field in ("wall_seconds", "tokens", "cost_usd", "tool_calls"):
            _validate_numeric_metric(record, rid, field, errors)
    elif contract == "BOUNDED_REPAIR":
        for field in ("rounds", "strategies", "unknown_total", "unknown_reconciled"):
            _validate_numeric_metric(record, rid, field, errors)
        total = _raw_metric(record, "unknown_total")
        reconciled = _raw_metric(record, "unknown_reconciled")
        if total is not _MISSING and reconciled is not _MISSING:
            if _is_number(total) and _is_number(reconciled) and float(reconciled) > float(total):
                errors.append(f"METRIC_INVALID:{rid}:unknown_reconciled_exceeds_total")
    elif contract == "ARCHITECTURE_COMPLEXITY":
        for field in ("runtime", "roles", "contracts"):
            value = record.get(field)
            if value is None:
                continue
            if not isinstance(value, list) or any(not _nonempty_str(item) for item in value):
                errors.append(f"METRIC_INVALID:{rid}:{field}")
        groups = record.get("ssot_groups")
        if groups is not None:
            if not isinstance(groups, dict):
                errors.append(f"METRIC_INVALID:{rid}:ssot_groups")
            else:
                for key, owners in groups.items():
                    if not _nonempty_str(key) or not isinstance(owners, list) or any(
                        not _nonempty_str(owner) for owner in owners
                    ):
                        errors.append(f"METRIC_INVALID:{rid}:ssot_groups")
    return sorted(set(errors))


def _metric_status(value, n: int) -> str:
    return MEASURED if n > 0 and value is not None else NOT_MEASURED


def _mean_value(values: list[float]) -> float | None:
    """Deterministic trimmed mean (12 decimals) to avoid binary float noise."""
    return round(sum(values) / len(values), 12) if values else None


def _compute_cost_latency(records: list[dict]) -> dict:
    fields = ("wall_seconds", "tokens", "cost_usd", "tool_calls")
    metrics: dict[str, dict] = {}
    measured_any = 0
    for record in records:
        if any(_raw_metric(record, field) is not _MISSING for field in fields):
            measured_any += 1
    for field in fields:
        values = []
        for record in records:
            value = _raw_metric(record, field)
            if value is not _MISSING:
                values.append(float(value))
        n = len(values)
        value = _mean_value(values)
        metrics[field] = {
            "value": value,
            "status": _metric_status(value, n),
            "n": n,
            "missing": len(records) - n,
            "denominator": f"measured_runs_with_{field}",
            "unit": CONTRACTS["COST_LATENCY"]["metrics"][field]["unit"],
        }
    status = (
        NOT_MEASURED
        if all(item["status"] == NOT_MEASURED for item in metrics.values())
        else MEASURED
    )
    return {
        "denominator": {
            "name": "measured_task_runs_with_any_cost_latency_metric",
            "measured_count": measured_any,
            "attempted_count": len(records),
        },
        "metrics": metrics,
        "status": status,
    }


def _compute_bounded_repair(records: list[dict]) -> dict:
    caps = CONTRACTS["BOUNDED_REPAIR"]["caps"]
    metrics: dict[str, dict] = {}

    for field, cap in (("rounds", caps["max_rounds"]), ("strategies", caps["max_strategies_per_root_cause"])):
        values = []
        for record in records:
            value = _raw_metric(record, field)
            if value is not _MISSING:
                values.append(float(value))
        n = len(values)
        mean_value = _mean_value(values)
        metrics[field] = {
            "value": mean_value,
            "status": _metric_status(mean_value, n),
            "n": n,
            "missing": len(records) - n,
            "max_observed": max(values) if n else None,
            "over_cap_count": sum(1 for value in values if value > cap) if n else None,
            "cap": cap,
            "denominator": f"measured_episodes_with_{field}",
            "unit": field,
        }

    pairs = 0
    total_sum = 0.0
    reconciled_sum = 0.0
    for record in records:
        total = _raw_metric(record, "unknown_total")
        reconciled = _raw_metric(record, "unknown_reconciled")
        if total is _MISSING:
            continue
        if reconciled is _MISSING:
            continue
        pairs += 1
        total_sum += float(total)
        reconciled_sum += float(reconciled)
    if pairs and total_sum > 0:
        rate = round(reconciled_sum / total_sum, 12)
        rate_status = MEASURED
    else:
        rate = None
        rate_status = NOT_MEASURED
    metrics["unknown_reconciliation_rate"] = {
        "value": rate,
        "status": rate_status,
        "n": pairs,
        "missing": len(records) - pairs,
        "numerator_value": reconciled_sum if pairs else None,
        "denominator_value": total_sum if pairs else None,
        "denominator": "sum_unknown_total_across_measured_episodes",
        "unit": "ratio",
    }

    measured_any = 0
    repair_fields = ("rounds", "strategies", "unknown_total", "unknown_reconciled")
    for record in records:
        if any(_raw_metric(record, field) is not _MISSING for field in repair_fields):
            measured_any += 1
    status = (
        NOT_MEASURED
        if all(item["status"] == NOT_MEASURED for item in metrics.values())
        else MEASURED
    )
    return {
        "denominator": {
            "name": "measured_repair_episodes",
            "measured_count": measured_any,
            "attempted_count": len(records),
        },
        "caps": dict(caps),
        "metrics": metrics,
        "status": status,
    }


def _compute_architecture_complexity(records: list[dict]) -> dict:
    runtime_vals: list[float] = []
    roles_vals: list[float] = []
    contracts_vals: list[float] = []
    duplicate_vals: list[float] = []
    audited_groups_total = 0
    for record in records:
        runtime = record.get("runtime")
        if isinstance(runtime, list):
            runtime_vals.append(float(len(set(runtime))))
        roles = record.get("roles")
        if isinstance(roles, list):
            roles_vals.append(float(len(set(roles))))
        contracts = record.get("contracts")
        if isinstance(contracts, list):
            contracts_vals.append(float(len(set(contracts))))
        groups = record.get("ssot_groups")
        if isinstance(groups, dict):
            duplicates = sum(
                1
                for owners in groups.values()
                if isinstance(owners, list) and len(set(owners)) > 1
            )
            duplicate_vals.append(float(duplicates))
            audited_groups_total += len(groups)

    def mean_metric(values: list[float]) -> dict:
        n = len(values)
        value = _mean_value(values)
        return {
            "value": value,
            "status": _metric_status(value, n),
            "n": n,
            "missing": len(records) - n,
            "denominator": "measured_architecture_snapshots",
        }

    metrics = {
        "runtime": mean_metric(runtime_vals),
        "roles": mean_metric(roles_vals),
        "contracts": mean_metric(contracts_vals),
        "duplicate_ssot_count": {
            "value": sum(duplicate_vals) if duplicate_vals else None,
            "status": MEASURED if duplicate_vals else NOT_MEASURED,
            "n": len(duplicate_vals),
            "missing": len(records) - len(duplicate_vals),
            "aggregation": "sum_across_measured_snapshots",
            "ssot_groups_audited": audited_groups_total if duplicate_vals else None,
            "denominator": "measured_architecture_snapshots",
        },
    }
    measured_any = 0
    for record in records:
        if any(
            record.get(key) is not None
            for key in ("runtime", "roles", "contracts", "ssot_groups")
        ):
            measured_any += 1
    status = (
        NOT_MEASURED
        if all(item["status"] == NOT_MEASURED for item in metrics.values())
        else MEASURED
    )
    return {
        "denominator": {
            "name": "measured_architecture_snapshots",
            "measured_count": measured_any,
            "attempted_count": len(records),
        },
        "metrics": metrics,
        "status": status,
    }


_COMPUTERS = {
    "COST_LATENCY": _compute_cost_latency,
    "BOUNDED_REPAIR": _compute_bounded_repair,
    "ARCHITECTURE_COMPLEXITY": _compute_architecture_complexity,
}


def evaluate_convergence(raw_records=None) -> dict:
    """Evaluate the three convergence contracts from raw records.

    Missing records/metrics yield ``null`` values with status ``NOT_MEASURED``.
    Hard violations (zero-fill, paper/r12 masquerade, invalid values) fail
    closed with ``ok=False`` and ``status=REJECTED``.
    """
    errors: list[str] = []
    grouped: dict[str, list] = {name: [] for name in CONTRACT_NAMES}
    if raw_records is None:
        pass
    elif isinstance(raw_records, dict):
        for key, value in raw_records.items():
            if key not in CONTRACT_NAMES:
                errors.append(f"UNKNOWN_CONTRACT:{key}")
                continue
            if not isinstance(value, list):
                errors.append(f"RECORDS_NOT_LIST:{key}")
                continue
            grouped[key].extend(value)
    elif isinstance(raw_records, list):
        for record in raw_records:
            if not isinstance(record, dict):
                errors.append("RAW_RECORD_NOT_OBJECT")
                continue
            contract = record.get("contract") or record.get("contract_name")
            if contract not in CONTRACT_NAMES:
                errors.append(f"UNKNOWN_CONTRACT:{contract}")
                continue
            grouped[contract].append(record)
    else:
        errors.append("RAW_RECORDS_INVALID")

    contract_results: dict[str, dict] = {}
    for contract in CONTRACT_NAMES:
        records = grouped[contract]
        contract_errors: list[str] = []
        for record in records:
            common_errors, rid = _validate_record_common(record, contract)
            contract_errors.extend(common_errors)
            contract_errors.extend(_validate_contract_specific(record, contract, rid))
        contract_errors = sorted(set(contract_errors))
        errors.extend(f"{contract}:{err}" for err in contract_errors)
        if contract_errors:
            computed = _COMPUTERS[contract]([])
            computed["status"] = REJECTED
        else:
            computed = _COMPUTERS[contract](records)
        contract_results[contract] = {
            "contract": contract,
            "contract_id": CONTRACTS[contract]["contract_id"],
            "contract_version": CONTRACT_VERSION,
            "ok": not contract_errors,
            "status": computed["status"],
            "errors": contract_errors,
            "denominator": computed["denominator"],
            "metrics": computed["metrics"],
            "raw_record_count": len(records),
            "raw_records_digest": sha256_canonical(records),
            "missing_policy": "NULL_NOT_ZERO",
            **({"caps": computed["caps"]} if "caps" in computed else {}),
        }

    ok = not errors
    if errors:
        status = REJECTED
    elif all(c["status"] == NOT_MEASURED for c in contract_results.values()):
        status = NOT_MEASURED
    else:
        status = MEASURED
    out = {
        "kind": "AES_CEE_CONVERGENCE_LEDGER",
        "schema_version": 1,
        "contract_version": CONTRACT_VERSION,
        "ok": ok,
        "status": status,
        "claim_scope": CLAIM_SCOPE,
        "missing_policy": "NULL_NOT_ZERO",
        "errors": sorted(set(errors)),
        "contracts": contract_results,
        "release_gate": None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out


def _scan_forbidden(obj, path: str = "study"):
    gate_paths: list[str] = []
    bad_claim_scope: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            child = f"{path}.{key}"
            if str(key) in FORBIDDEN_GATE_KEYS:
                gate_paths.append(child)
            if key == "claim_scope" and isinstance(value, str) and value != CLAIM_SCOPE:
                bad_claim_scope.append(child)
            sub_gate, sub_scope = _scan_forbidden(value, child)
            gate_paths.extend(sub_gate)
            bad_claim_scope.extend(sub_scope)
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            sub_gate, sub_scope = _scan_forbidden(value, f"{path}[{index}]")
            gate_paths.extend(sub_gate)
            bad_claim_scope.extend(sub_scope)
    return gate_paths, bad_claim_scope


def _descriptive_result(ok: bool, status: str, errors: list[str], **extra) -> dict:
    out = {
        "kind": "AES_CEE_DESCRIPTIVE_RESULT",
        "schema_version": 1,
        "contract_version": CONTRACT_VERSION,
        "ok": ok,
        "status": status,
        "claim_scope": CLAIM_SCOPE,
        "matched": False,
        "errors": sorted(set(errors)),
        "comparison": None,
        "arms": None,
        "descriptive_comparison": None,
        "release_gate": None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out.update(extra)
    out["digest"] = sha256_canonical(out)
    return out


def evaluate_descriptive(study: dict) -> dict:
    """Descriptive CEE over matched arms; no superiority/release gate exists.

    Required for reporting a matched descriptive comparison: same task set,
    same model, same budget, held-out dataset provenance, and blind judge
    provenance.  Otherwise the result is ``LIMITED``/``NOT_MEASURED``.  Hard
    violations (non-descriptive claim scope, superiority gate attempt,
    paper/r12 masquerade, zero-fill) are ``REJECTED``.
    """
    if not isinstance(study, dict):
        return _descriptive_result(False, REJECTED, ["STUDY_NOT_OBJECT"])

    gate_paths, bad_scope_paths = _scan_forbidden(study, "study")
    hard_errors: list[str] = []
    for path in gate_paths:
        hard_errors.append(f"RELATIVE_SUPERIORITY_GATE_FORBIDDEN:{path}")
    if study.get("claim_scope") != CLAIM_SCOPE:
        hard_errors.append("DESCRIPTIVE_ONLY_REQUIRED")
    for path in bad_scope_paths:
        if path != "study.claim_scope":
            hard_errors.append(f"DESCRIPTIVE_ONLY_REQUIRED:{path}")
        elif "DESCRIPTIVE_ONLY_REQUIRED" not in hard_errors:
            hard_errors.append("DESCRIPTIVE_ONLY_REQUIRED")

    records = study.get("records")
    if records is None or (isinstance(records, list) and not records):
        if hard_errors:
            return _descriptive_result(
                False, REJECTED, hard_errors, study_digest=sha256_canonical(study)
            )
        return _descriptive_result(
            False, NOT_MEASURED, ["RECORDS_REQUIRED"], study_digest=sha256_canonical(study)
        )
    if not isinstance(records, list):
        hard_errors.append("RECORDS_NOT_LIST")
        return _descriptive_result(
            False, REJECTED, hard_errors, study_digest=sha256_canonical(study)
        )

    record_contracts: list[str] = []
    for record in records:
        if not isinstance(record, dict):
            hard_errors.append("RAW_RECORD_NOT_OBJECT")
            continue
        contract = record.get("contract") or record.get("contract_name")
        if contract not in CONTRACT_NAMES:
            rid = record.get("record_id") or "<unknown>"
            hard_errors.append(f"UNKNOWN_CONTRACT:{rid}:{contract}")
            continue
        record_contracts.append(contract)
        common_errors, rid = _validate_record_common(record, contract)
        hard_errors.extend(common_errors)
        hard_errors.extend(_validate_contract_specific(record, contract, rid))
        if not _nonempty_str(record.get("arm")):
            hard_errors.append(f"ARM_MISSING:{rid}")
        if not _nonempty_str(record.get("task_id")):
            hard_errors.append(f"TASK_ID_MISSING:{rid}")

    if hard_errors:
        return _descriptive_result(
            False, REJECTED, hard_errors, study_digest=sha256_canonical(study)
        )

    limited_errors: list[str] = []
    matching = study.get("matching")
    expected_tasks: list[str] = []
    model = None
    budget = None
    dataset_digest = None
    if not isinstance(matching, dict):
        limited_errors.append("MATCHING_PROVENANCE_MISSING")
    else:
        tasks = matching.get("tasks")
        if (
            not isinstance(tasks, list)
            or not tasks
            or any(not _nonempty_str(task) for task in tasks)
        ):
            limited_errors.append("TASK_SET_PROVENANCE_MISSING")
        else:
            expected_tasks = list(dict.fromkeys(tasks))
            if len(expected_tasks) != len(tasks):
                limited_errors.append("TASK_SET_DUPLICATE")
        model = matching.get("model")
        if not _nonempty_str(model):
            limited_errors.append("MODEL_PROVENANCE_MISSING")
        budget = matching.get("budget")
        if budget is None or (isinstance(budget, (dict, list, str)) and not budget):
            limited_errors.append("BUDGET_PROVENANCE_MISSING")
        if matching.get("held_out") is not True:
            limited_errors.append("HELD_OUT_PROVENANCE_MISSING")
        digest_value = matching.get("dataset_digest")
        if not isinstance(digest_value, str) or not HEX64_RE.fullmatch(digest_value):
            limited_errors.append("HELD_OUT_DIGEST_MISSING")
        else:
            dataset_digest = digest_value
        if "holdout_digest" in matching:
            holdout_digest = matching.get("holdout_digest")
            if not isinstance(holdout_digest, str) or not HEX64_RE.fullmatch(holdout_digest):
                limited_errors.append("HELD_OUT_DIGEST_INVALID")
        if "holdout_sealed" in matching and matching.get("holdout_sealed") is not True:
            limited_errors.append("HELD_OUT_NOT_SEALED")

    judge_provenance = study.get("judge_provenance")
    judge_id = None
    if not isinstance(judge_provenance, dict):
        limited_errors.append("BLIND_JUDGE_PROVENANCE_MISSING")
    else:
        if not _nonempty_str(judge_provenance.get("judge_id")):
            limited_errors.append("BLIND_JUDGE_PROVENANCE_MISSING:judge_id")
        else:
            judge_id = judge_provenance["judge_id"]
        if judge_provenance.get("independent_of_maker") is not True:
            limited_errors.append("JUDGE_NOT_INDEPENDENT")
        if (
            judge_provenance.get("blind") is not True
            and judge_provenance.get("blinded_to_arm") is not True
        ):
            limited_errors.append("JUDGE_NOT_BLIND")
        if not _nonempty_str(judge_provenance.get("raw_ref")):
            limited_errors.append("BLIND_JUDGE_PROVENANCE_MISSING:raw_ref")

    record_arms = sorted({record["arm"] for record in records if _nonempty_str(record.get("arm"))})
    declared_arms = study.get("arms")
    if declared_arms is not None:
        if (
            not isinstance(declared_arms, list)
            or any(not _nonempty_str(arm) for arm in declared_arms)
        ):
            limited_errors.append("ARMS_INVALID")
        elif sorted(set(declared_arms)) != record_arms:
            limited_errors.append("ARMS_MISMATCH")
    if len(record_arms) < 2:
        limited_errors.append("ARMS_REQUIRED")

    expected_task_set = set(expected_tasks)
    tasks_by_arm: dict[str, set[str]] = {arm: set() for arm in record_arms}
    for record in records:
        arm = record.get("arm")
        task_id = record.get("task_id")
        if _nonempty_str(arm) and _nonempty_str(task_id):
            tasks_by_arm.setdefault(arm, set()).add(task_id)
        rid = str(record.get("record_id") or "<unknown>")
        if expected_tasks and task_id not in expected_task_set:
            limited_errors.append(f"TASK_SET_MISMATCH:{rid}")
        if _nonempty_str(model):
            rec_model = record.get("model")
            if not _nonempty_str(rec_model):
                limited_errors.append(f"MODEL_PROVENANCE_MISSING:{rid}")
            elif rec_model != model:
                limited_errors.append(f"MODEL_MISMATCH:{rid}")
        if budget is not None:
            if "budget" not in record or record.get("budget") is None:
                limited_errors.append(f"BUDGET_PROVENANCE_MISSING:{rid}")
            elif sha256_canonical(record.get("budget")) != sha256_canonical(budget):
                limited_errors.append(f"BUDGET_MISMATCH:{rid}")
        if record.get("held_out") is not True:
            limited_errors.append(f"HELD_OUT_MISMATCH:{rid}")
        if dataset_digest is not None and record.get("dataset_digest") != dataset_digest:
            limited_errors.append(f"DATASET_MISMATCH:{rid}")
        if judge_id is not None:
            if record.get("judge_id") != judge_id:
                limited_errors.append(f"JUDGE_RECORD_MISMATCH:{rid}")
            if record.get("blinded_to_arm") is not True:
                limited_errors.append(f"JUDGE_RECORD_NOT_BLIND:{rid}")
    if expected_task_set:
        for arm, task_set in sorted(tasks_by_arm.items()):
            if task_set != expected_task_set:
                limited_errors.append(f"TASK_SET_MISMATCH:{arm}")

    if limited_errors:
        return _descriptive_result(
            False,
            LIMITED,
            limited_errors,
            study_digest=sha256_canonical(study),
            matched=False,
        )

    if isinstance(declared_arms, list) and declared_arms:
        arms_sorted = [arm for arm in declared_arms if arm in record_arms]
    else:
        arms_sorted = sorted(record_arms)
    arm_summaries: dict[str, dict] = {}
    for arm in arms_sorted:
        arm_records = [record for record in records if record.get("arm") == arm]
        convergence = evaluate_convergence(arm_records)
        quality_values = [
            float(record["judged_quality"])
            for record in arm_records
            if _is_number(record.get("judged_quality"))
        ]
        quality_n = len(quality_values)
        quality_value = _mean_value(quality_values)
        arm_summaries[arm] = {
            "record_count": len(arm_records),
            "task_count": len(tasks_by_arm.get(arm, set())),
            "convergence": {
                contract: {
                    "status": convergence["contracts"][contract]["status"],
                    "denominator": convergence["contracts"][contract]["denominator"],
                    "metrics": {
                        name: {
                            "value": metric["value"],
                            "status": metric["status"],
                            "n": metric["n"],
                            "missing": metric["missing"],
                            "denominator": metric["denominator"],
                        }
                        for name, metric in convergence["contracts"][contract]["metrics"].items()
                    },
                }
                for contract in CONTRACT_NAMES
            },
            "judged_quality": {
                "value": quality_value,
                "status": _metric_status(quality_value, quality_n),
                "n": quality_n,
                "missing": len(arm_records) - quality_n,
            },
        }

    descriptive_comparison: list[dict] = []
    for contract in CONTRACT_NAMES:
        for metric_name in CONTRACTS[contract]["metrics"]:
            values = {
                arm: arm_summaries[arm]["convergence"][contract]["metrics"][metric_name]["value"]
                for arm in arms_sorted
            }
            statuses = {
                arm: arm_summaries[arm]["convergence"][contract]["metrics"][metric_name]["status"]
                for arm in arms_sorted
            }
            descriptive_comparison.append(
                {
                    "metric": f"{contract}.{metric_name}",
                    "values": values,
                    "statuses": statuses,
                }
            )
    descriptive_comparison.append(
        {
            "metric": "judged_quality",
            "values": {arm: arm_summaries[arm]["judged_quality"]["value"] for arm in arms_sorted},
            "statuses": {arm: arm_summaries[arm]["judged_quality"]["status"] for arm in arms_sorted},
        }
    )

    out = {
        "kind": "AES_CEE_DESCRIPTIVE_RESULT",
        "schema_version": 1,
        "contract_version": CONTRACT_VERSION,
        "ok": True,
        "status": DESCRIPTIVE,
        "claim_scope": CLAIM_SCOPE,
        "matched": True,
        "errors": [],
        "comparison": {
            "arms": arms_sorted,
            "pairs": len(expected_tasks),
            "tasks": sorted(expected_task_set),
            "model": model,
            "budget": copy.deepcopy(budget),
            "budget_digest": sha256_canonical(budget),
            "dataset_digest": dataset_digest,
            "judge_id": judge_id,
            "descriptive_only_note": (
                "Descriptive values only; no relative-superiority claim and no release gate."
            ),
        },
        "arms": arm_summaries,
        "descriptive_comparison": descriptive_comparison,
        "study_digest": sha256_canonical(study),
        "release_gate": None,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    out["digest"] = sha256_canonical(out)
    return out
