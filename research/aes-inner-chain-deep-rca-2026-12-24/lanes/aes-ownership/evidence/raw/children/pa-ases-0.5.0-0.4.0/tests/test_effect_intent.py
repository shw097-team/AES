"""Crash-window durability: intent is durable before an external effect runs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.execution import Budget, Executor, effect_key  # noqa: E402
from pa_ases.util import read_json, write_json  # noqa: E402

DAG = [{"task_id": "T01", "depends_on": [], "expected": "x"}]


def test_intent_is_written_before_effect(tmp_path):
    seen = {}

    def task(row):
        cp = read_json(tmp_path / "task-T01.json")
        seen.update(cp)
        return {"ok": True}

    run = Executor(tmp_path, {"T01": task}, Budget(5, 30)).run(DAG, "digest-1")

    assert run["status"] == "COMPLETE"
    assert seen["status"] == "IN_FLIGHT"
    assert seen["input_digest"] == "digest-1"
    assert seen["effect_key"] == effect_key("pa-ases", "T01", "digest-1")
    assert read_json(tmp_path / "task-T01.json")["status"] == "APPLIED"


def test_in_flight_checkpoint_blocks_until_reconciled(tmp_path):
    write_json(tmp_path / "task-T01.json", {
        "task": "T01", "status": "IN_FLIGHT", "attempt": 1,
        "input_digest": "digest-1", "started_at": "2026-12-09T00:00:00",
    })
    called = []

    def task(row):
        called.append(row["task_id"])
        return {"ok": True}

    run = Executor(tmp_path, {"T01": task}, Budget(5, 30)).run(DAG, "digest-1")

    assert run["status"] == "BLOCKED_UNKNOWN"
    assert called == []
    assert read_json(tmp_path / "task-T01.json")["status"] == "UNKNOWN"


def test_effect_key_is_stable_and_scope_bound():
    first = effect_key("scope-a", "T01", "d")
    assert first == effect_key("scope-a", "T01", "d")
    assert first != effect_key("scope-b", "T01", "d")
    assert len(first) == 64
