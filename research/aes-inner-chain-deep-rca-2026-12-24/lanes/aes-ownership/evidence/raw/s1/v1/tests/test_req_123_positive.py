"""REQ-AES-123 / AC-AES-210 positive: three convergence contracts + descriptive CEE."""

from __future__ import annotations

import copy
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AES_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(AES_ROOT / "src"))

from aes import cee_v1  # noqa: E402


def _hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _record(contract: str, record_id: str, **fields) -> dict:
    record = {
        "kind": cee_v1.CONTRACTS[contract]["raw_record_kind"],
        "record_id": record_id,
        "contract": contract,
        "task_id": fields.pop("task_id", "T1"),
        "arm": fields.pop("arm", "N"),
        "origin": cee_v1.V1_ORIGIN,
        "aes_version": "1.0.0",
        "raw_ref": f"cee/raw/{record_id}.json",
    }
    record.update(fields)
    return record


def test_req_123_positive():
    # --- Contracts: three named descriptive contracts with denominator,
    # raw-record identity and missing rule -----------------------------------
    described = cee_v1.describe_contracts()
    assert described["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert set(described["contracts"]) == {
        "COST_LATENCY",
        "BOUNDED_REPAIR",
        "ARCHITECTURE_COMPLEXITY",
    }
    for name in cee_v1.CONTRACT_NAMES:
        contract = described["contracts"][name]
        assert contract["version"] == "1.0.0"
        assert contract["missing_rule"] == "NULL_NOT_ZERO"
        assert "denominator" in contract and contract["denominator"]["definition"]
        assert contract["raw_record_kind"].startswith("CEE_")
        assert contract["metrics"]
    assert set(described["contracts"]["BOUNDED_REPAIR"]["metrics"]) >= {
        "rounds",
        "strategies",
        "unknown_reconciliation_rate",
    }
    assert set(described["contracts"]["ARCHITECTURE_COMPLEXITY"]["metrics"]) >= {
        "runtime",
        "roles",
        "contracts",
        "duplicate_ssot_count",
    }
    assert set(described["contracts"]["COST_LATENCY"]["metrics"]) >= {
        "wall_seconds",
        "tokens",
        "cost_usd",
    }

    # --- Missing metrics are null / NOT_MEASURED, never 0 --------------------
    for empty_input in ({}, None, []):
        empty = cee_v1.evaluate_convergence(empty_input)
        assert empty["ok"] is True
        assert empty["status"] == "NOT_MEASURED"
        assert empty["claim_scope"] == "DESCRIPTIVE_ONLY"
        assert empty["missing_policy"] == "NULL_NOT_ZERO"
        assert empty["release_gate"] is None
        assert empty["claim_ceiling"] == "TEST_ENV_ONLY"
        assert empty["host_authenticity_verified"] is False
        for name in cee_v1.CONTRACT_NAMES:
            result = empty["contracts"][name]
            assert result["status"] == "NOT_MEASURED"
            for metric_name, metric in result["metrics"].items():
                assert metric["value"] is None, (name, metric_name, metric["value"])
                assert metric["value"] != 0
                assert metric["status"] == "NOT_MEASURED"
                assert metric["n"] == 0

    # --- COST_LATENCY partial missing: measured fields computed, missing
    # fields stay None/NOT_MEASURED; missing runs excluded from denominator ---
    cost_records = [
        _record("COST_LATENCY", "cost-1", wall_seconds=2.0, tool_calls=3, task_id="T1", arm="N"),
        _record("COST_LATENCY", "cost-2", tool_calls=5, task_id="T2", arm="N"),
    ]
    cost = cee_v1.evaluate_convergence({"COST_LATENCY": cost_records})
    assert cost["ok"] is True, cost["errors"]
    cost_result = cost["contracts"]["COST_LATENCY"]
    assert cost_result["status"] == "MEASURED"
    wall = cost_result["metrics"]["wall_seconds"]
    assert wall["value"] == 2.0 and wall["n"] == 1 and wall["missing"] == 1
    assert wall["status"] == "MEASURED"
    tool_calls = cost_result["metrics"]["tool_calls"]
    assert tool_calls["value"] == 4.0 and tool_calls["n"] == 2 and tool_calls["missing"] == 0
    for missing_metric in ("tokens", "cost_usd"):
        metric = cost_result["metrics"][missing_metric]
        assert metric["value"] is None
        assert metric["status"] == "NOT_MEASURED"
        assert metric["n"] == 0 and metric["missing"] == 2
        assert metric["value"] != 0
    assert cost_result["denominator"]["measured_count"] == 2
    assert cost_result["denominator"]["attempted_count"] == 2
    assert cost["contracts"]["BOUNDED_REPAIR"]["status"] == "NOT_MEASURED"
    assert cost["contracts"]["ARCHITECTURE_COMPLEXITY"]["status"] == "NOT_MEASURED"

    # --- BOUNDED_REPAIR: rounds / strategies / UNKNOWN reconciliation rate ----
    repair_records = [
        _record(
            "BOUNDED_REPAIR",
            "repair-1",
            rounds=2,
            strategies=1,
            unknown_total=4,
            unknown_reconciled=3,
            task_id="T1",
            arm="J",
        ),
        _record(
            "BOUNDED_REPAIR",
            "repair-2",
            rounds=4,
            strategies=3,
            unknown_total=0,
            unknown_reconciled=0,
            task_id="T2",
            arm="J",
        ),
    ]
    repair = cee_v1.evaluate_convergence({"BOUNDED_REPAIR": repair_records})
    assert repair["ok"] is True, repair["errors"]
    repair_result = repair["contracts"]["BOUNDED_REPAIR"]
    assert repair_result["status"] == "MEASURED"
    assert repair_result["caps"] == {"max_rounds": 3, "max_strategies_per_root_cause": 2}
    rounds = repair_result["metrics"]["rounds"]
    assert rounds["value"] == 3.0 and rounds["n"] == 2
    assert rounds["max_observed"] == 4.0 and rounds["over_cap_count"] == 1
    strategies = repair_result["metrics"]["strategies"]
    assert strategies["value"] == 2.0 and strategies["n"] == 2
    assert strategies["max_observed"] == 3.0 and strategies["over_cap_count"] == 1
    rate = repair_result["metrics"]["unknown_reconciliation_rate"]
    assert rate["status"] == "MEASURED"
    assert abs(rate["value"] - 0.75) < 1e-12
    assert rate["numerator_value"] == 3.0
    assert rate["denominator_value"] == 4.0
    assert rate["denominator"] == "sum_unknown_total_across_measured_episodes"

    # Undefined UNKNOWN reconciliation rate (zero denominator) is null/NOT_MEASURED.
    zero_unknown = cee_v1.evaluate_convergence(
        {
            "BOUNDED_REPAIR": [
                _record(
                    "BOUNDED_REPAIR",
                    "repair-zero",
                    rounds=1,
                    strategies=1,
                    unknown_total=0,
                    unknown_reconciled=0,
                )
            ]
        }
    )
    zero_rate = zero_unknown["contracts"]["BOUNDED_REPAIR"]["metrics"][
        "unknown_reconciliation_rate"
    ]
    assert zero_rate["value"] is None
    assert zero_rate["value"] != 0
    assert zero_rate["status"] == "NOT_MEASURED"
    assert zero_rate["denominator_value"] == 0.0

    # --- ARCHITECTURE_COMPLEXITY: runtime / roles / contracts / duplicate SSOT -
    arch_record = _record(
        "ARCHITECTURE_COMPLEXITY",
        "arch-1",
        runtime=["codex-native"],
        roles=["main", "planner", "reviewer"],
        contracts=["c1", "c2", "c3", "c4"],
        ssot_groups={
            "plan": ["aes.plan_registry"],
            "jit": ["aes.jit_v1.DUTIES"],
            "cee": ["aes.cee_v1.CONTRACTS"],
            "duplicated": ["aes.cee", "aes.cee_v1"],
        },
    )
    arch = cee_v1.evaluate_convergence({"ARCHITECTURE_COMPLEXITY": [arch_record]})
    assert arch["ok"] is True, arch["errors"]
    arch_result = arch["contracts"]["ARCHITECTURE_COMPLEXITY"]
    assert arch_result["status"] == "MEASURED"
    assert arch_result["metrics"]["runtime"]["value"] == 1.0
    assert arch_result["metrics"]["roles"]["value"] == 3.0
    assert arch_result["metrics"]["contracts"]["value"] == 4.0
    assert arch_result["metrics"]["duplicate_ssot_count"]["value"] == 1.0
    assert arch_result["metrics"]["duplicate_ssot_count"]["ssot_groups_audited"] == 4
    assert arch_result["denominator"]["measured_count"] == 1

    missing_arch = cee_v1.evaluate_convergence(
        {"ARCHITECTURE_COMPLEXITY": [_record("ARCHITECTURE_COMPLEXITY", "arch-missing")]}
    )
    for metric_name in ("runtime", "roles", "contracts", "duplicate_ssot_count"):
        metric = missing_arch["contracts"]["ARCHITECTURE_COMPLEXITY"]["metrics"][metric_name]
        assert metric["value"] is None and metric["status"] == "NOT_MEASURED"

    # --- Matched descriptive CEE: same task/model/budget/held-out + blind judge
    dataset_digest = _hex("heldout-local-task-set-v1")
    budget = {"max_tokens": 4000, "max_wall_seconds": 120}
    judge_id = "local-blind-judge-01"
    study_records = []
    for arm, rounds_value, quality in (("N", 1, 0.5), ("J", 2, 1.0)):
        for task_id in ("T1", "T2"):
            study_records.append(
                _record(
                    "BOUNDED_REPAIR",
                    f"desc-repair-{arm}-{task_id}",
                    task_id=task_id,
                    arm=arm,
                    rounds=rounds_value,
                    strategies=1,
                    unknown_total=2,
                    unknown_reconciled=2 if arm == "J" else 1,
                    model="deepseek-v4.1-flash",
                    budget=dict(budget),
                    held_out=True,
                    dataset_digest=dataset_digest,
                    judge_id=judge_id,
                    blinded_to_arm=True,
                    judged_quality=quality + (0.0 if task_id == "T1" else 0.0),
                )
            )
            study_records.append(
                _record(
                    "COST_LATENCY",
                    f"desc-cost-{arm}-{task_id}",
                    task_id=task_id,
                    arm=arm,
                    tool_calls=3 if arm == "N" else 5,
                    model="deepseek-v4.1-flash",
                    budget=dict(budget),
                    held_out=True,
                    dataset_digest=dataset_digest,
                    judge_id=judge_id,
                    blinded_to_arm=True,
                    judged_quality=quality,
                )
            )
    study = {
        "claim_scope": "DESCRIPTIVE_ONLY",
        "arms": ["N", "J"],
        "matching": {
            "tasks": ["T1", "T2"],
            "model": "deepseek-v4.1-flash",
            "budget": budget,
            "held_out": True,
            "dataset_digest": dataset_digest,
            "holdout_digest": _hex("holdout-seal-v1"),
            "holdout_sealed": True,
        },
        "judge_provenance": {
            "judge_id": judge_id,
            "independent_of_maker": True,
            "blind": True,
            "raw_ref": "cee/judge/raw.json",
        },
        "records": study_records,
    }
    descriptive = cee_v1.evaluate_descriptive(study)
    assert descriptive["ok"] is True, descriptive["errors"]
    assert descriptive["status"] == "DESCRIPTIVE"
    assert descriptive["matched"] is True
    assert descriptive["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert descriptive["release_gate"] is None
    assert descriptive["claim_ceiling"] == "TEST_ENV_ONLY"
    assert descriptive["host_authenticity_verified"] is False
    assert descriptive["comparison"]["arms"] == ["N", "J"]
    assert descriptive["comparison"]["pairs"] == 2
    assert descriptive["comparison"]["tasks"] == ["T1", "T2"]
    assert descriptive["comparison"]["model"] == "deepseek-v4.1-flash"
    assert descriptive["comparison"]["judge_id"] == judge_id
    assert set(descriptive["arms"]) == {"N", "J"}
    for arm in ("N", "J"):
        summary = descriptive["arms"][arm]
        assert summary["task_count"] == 2
        assert summary["judged_quality"]["status"] == "MEASURED"
        assert summary["convergence"]["BOUNDED_REPAIR"]["status"] == "MEASURED"
        cost_metrics = summary["convergence"]["COST_LATENCY"]["metrics"]
        assert cost_metrics["tool_calls"]["status"] == "MEASURED"
        assert cost_metrics["wall_seconds"]["value"] is None
        assert cost_metrics["wall_seconds"]["status"] == "NOT_MEASURED"
    entries = {item["metric"]: item for item in descriptive["descriptive_comparison"]}
    assert entries["judged_quality"]["values"] == {"N": 0.5, "J": 1.0}
    assert entries["COST_LATENCY.wall_seconds"]["values"] == {"N": None, "J": None}
    assert entries["COST_LATENCY.wall_seconds"]["statuses"] == {
        "N": "NOT_MEASURED",
        "J": "NOT_MEASURED",
    }
    repeat = cee_v1.evaluate_descriptive(copy.deepcopy(study))
    assert repeat["digest"] == descriptive["digest"]
