"""WP-06A private eval: real failed-task corpus, executed attempts, real mutants."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import pytest

from aes.r21 import evaluation as ev
from aes.r21.common import R21Error, canonical_digest, verify_seal, write_json

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent


def test_wp_wp_06a(tmp_path):
    tasks = ev.build_real_private_eval_tasks(WORKSPACE)
    assert 20 <= len(tasks) <= 50
    assert any(t["task_id"] == ev.INCIDENT_TASK_ID for t in tasks)
    incident = next(t for t in tasks if t["task_id"] == ev.INCIDENT_TASK_ID)
    assert incident["origin"] == "REAL_2026_12_26_INCIDENT"
    for task in tasks:
        assert task["probe"] and task["expected_verdict"]
        assert task["source_refs"]
        for ref in task["source_refs"]:
            p = WORKSPACE / ref["path"]
            assert p.is_file(), ref["path"]
            assert hashlib.sha256(p.read_bytes()).hexdigest() == ref["sha256"]
            assert ref["locator"]
    # Label-only mutants without a real operation are rejected at freeze time.
    label_only = [{"mutant_id": "M-LABEL", "task_id": tasks[0]["task_id"],
                   "semantic_mutation": "mutate-critical-0"}]
    with pytest.raises(R21Error) as exc:
        ev.freeze_eval_corpus(
            tasks,
            oracle_specs={t["task_id"]: {"expected_verdict": t["expected_verdict"]}
                          for t in tasks},
            critical_mutants=label_only,
        )
    assert exc.value.code == "MUTANT_INVALID"

    receipt = ev.run_private_eval(WORKSPACE, k=2)
    ev.validate_private_eval_receipt(receipt)
    assert receipt["identical_frozen_tasks"] is True
    assert receipt["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert receipt["no_relative_advantage_gate"] is True
    assert receipt["baseline"]["tasks_measured"] == receipt["candidate"]["tasks_measured"] == len(tasks)
    metrics = receipt["metrics"]
    assert metrics["pass_pow_k"] == 1.0
    assert metrics["false_completion_rate"] == 0.0
    assert metrics["critical_mutant_kill_rate"] == 1.0
    assert metrics["wall_cost"]["candidate_wall_total_s"] >= 0.0
    assert metrics["wall_cost"]["candidate_calls_total"] == len(tasks) * 2
    assert receipt["baseline"]["pass_pow_k"] < receipt["candidate"]["pass_pow_k"]
    assert receipt["baseline"]["false_completion_rate"] > 0.0
    # Regression capture is measured only over non-ACCEPT regression targets.
    assert receipt["baseline"]["regression_capture_rate"] == 0.0
    assert receipt["candidate"]["regression_capture_rate"] == 1.0
    expected_regression_attempts = 2 * sum(
        1 for t in tasks if t["expected_verdict"] != "ACCEPT")
    assert receipt["baseline"]["regression_targets_evaluated"] == expected_regression_attempts
    assert receipt["candidate"]["regression_targets_evaluated"] == expected_regression_attempts
    for key in ("pass_pow_k", "false_completion_rate", "critical_mutant_kill_rate"):
        ci = receipt["confidence_intervals"][key]
        assert ci is not None and ci["low"] <= ci["high"]
        assert ci["method"] == "wilson_95"
    # Raw attempt receipts are present with measured wall/calls and digests.
    raw = receipt["raw_attempt_receipts"]
    assert len(raw) == 2 * len(tasks) * 2
    for att in raw[:8]:
        body = {k: v for k, v in att.items() if k != "receipt_digest"}
        assert att["receipt_digest"] == canonical_digest(body)
        assert isinstance(att["success"], bool) and isinstance(att["false_completion"], bool)
        assert isinstance(att["calls"], int) and att["calls"] >= 1
        assert att["wall_s"] >= 0.0
        assert att["task_digest"] == canonical_digest(next(
            t for t in tasks if t["task_id"] == att["task_id"]))
        if att["expected_verdict"] == "ACCEPT":
            assert att["regression_target"] is False
            assert att["regression_captured"] is None
        else:
            assert att["regression_target"] is True
            assert att["regression_captured"] is (
                att["oracle_verdict"] == att["expected_verdict"])
    baseline_decisions = {
        (a["oracle_verdict"], a["oracle_code"])
        for a in raw if a["arm"] == "baseline"
    }
    assert len(baseline_decisions) >= 5  # executed per-probe baseline, not a constant
    # Mutants are executed, not caller labels.
    assert len(receipt["mutant_receipts"]) == 5
    for mr in receipt["mutant_receipts"]:
        assert mr["operation"] in ev.MUTANT_OPERATIONS
        assert mr["killed"] is True
        assert mr["mutation_applied"] is True
        assert mr["patched_function_calls"] >= 1
        body = {k: v for k, v in mr.items() if k != "receipt_digest"}
        assert mr["receipt_digest"] == canonical_digest(body)
    executed = ev.verify_private_eval_receipt_consistency(
        receipt, tasks=tasks, reexecute=True)
    assert executed["ok"] is True and executed["raw_attempts"] == len(raw)
    # A surviving no-op mutant is visible and reduces kill rate.
    specs = ev.default_critical_mutants(tasks)
    noop = dict(specs[0], mutant_id="M-NOOP", operation="noop")
    partial = ev.run_private_eval(WORKSPACE, k=2, mutant_specs=[noop] + specs[1:])
    assert partial["metrics"]["critical_mutant_kill_rate"] < 1.0
    assert next(m for m in partial["mutant_receipts"]
                if m["mutant_id"] == "M-NOOP")["killed"] is False
    write_json(tmp_path / "private-eval-receipt.json", receipt)
    # Receipt tamper fails closed.
    bad = dict(receipt)
    bad["metrics"] = dict(receipt["metrics"], pass_pow_k=0.0)
    with pytest.raises(R21Error):
        ev.validate_private_eval_receipt(bad)


def test_ac_aes_415(tmp_path):
    receipt = ev.run_private_eval(WORKSPACE, k=2)
    assert receipt["identical_frozen_tasks"] is True
    assert receipt["tasks_digest"]
    assert receipt["baseline"]["tasks_measured"] == receipt["candidate"]["tasks_measured"]
    metrics = receipt["metrics"]
    assert metrics["pass_pow_k"] != metrics["false_completion_rate"]
    assert metrics["critical_mutant_kill_rate"] == 1.0
    assert receipt["confidence_intervals"]["critical_mutant_kill_rate"]["low"] <= 1.0
    assert receipt["confidence_intervals"]["pass_pow_k"] is not None
    assert receipt["confidence_intervals"]["false_completion_rate"] is not None
    assert receipt["claim_scope"] == "DESCRIPTIVE_ONLY"
    assert receipt["no_relative_advantage_gate"] is True
    ev.validate_private_eval_receipt(receipt)
    tasks = ev.build_real_private_eval_tasks(WORKSPACE)
    assert any(t["origin"] == "REAL_2026_12_26_INCIDENT" for t in tasks)
    for task in tasks:
        assert any((WORKSPACE / ref["path"]).is_file() for ref in task["source_refs"])
    # Real configurable mutant run: replacing one op with no-op survives.
    specs = ev.default_critical_mutants(tasks)
    specs[-1] = dict(specs[-1], mutant_id="M-NOOP2", operation="noop")
    partial = ev.run_private_eval(WORKSPACE, k=2, mutant_specs=specs)
    assert partial["metrics"]["critical_mutant_kill_rate"] < 1.0
    noop_receipt = next(m for m in partial["mutant_receipts"]
                        if m["mutant_id"] == "M-NOOP2")
    assert noop_receipt["killed"] is False
    write_json(tmp_path / "ac415.json", receipt)
