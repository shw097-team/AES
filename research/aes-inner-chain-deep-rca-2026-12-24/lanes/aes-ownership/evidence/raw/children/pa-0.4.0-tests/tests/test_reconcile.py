"""R58: an UNKNOWN effect is reconciled explicitly, then resumed."""
from __future__ import annotations

import json

import pytest

from pa_ases.execution import Budget, Executor, read_dag
from pa_ases.recovery import reconcile
from pa_ases.util import PaAsesError, write_json


def _unknown_state(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    write_json(state / "task-T01.json", {
        "task": "T01", "status": "UNKNOWN", "attempt": 1,
        "input_digest": "digest", "reason": "crashed_after_intent_before_readback"})
    write_json(state / "unknown.json", {"task": "T01"})
    (state / "events.jsonl").write_text("", encoding="utf-8")
    return state


def test_reconcile_applied_records_evidence_and_clears_marker(tmp_path):
    state = _unknown_state(tmp_path)
    result = reconcile(state, "T01", "APPLIED", "receiver shows the fill once")
    assert result["status"] == "APPLIED"
    assert result["unknown_marker_removed"] is True
    assert not (state / "unknown.json").exists()
    cp = json.loads((state / "task-T01.json").read_text(encoding="utf-8"))
    assert cp["status"] == "APPLIED"
    assert cp["detail"]["evidence"] == "receiver shows the fill once"
    assert "Reconciled" in (state / "events.jsonl").read_text(encoding="utf-8")


def test_reconcile_not_applied_allows_one_real_retry(tmp_path):
    state = _unknown_state(tmp_path)
    reconcile(state, "T01", "NOT_APPLIED", "receiver has no record")
    dag = [{"task_id": "T01", "depends_on": []}]
    calls = []

    def task(row):
        calls.append(1)
        return {"ok": True}

    result = Executor(state, {"T01": task}, Budget(5, 30)).run(dag, "digest")
    assert result["status"] == "COMPLETE"
    assert calls == [1]
    cp = json.loads((state / "task-T01.json").read_text(encoding="utf-8"))
    assert cp["status"] == "APPLIED"
    assert cp["attempt"] == 2


def test_reconcile_refuses_non_unknown_and_missing_evidence(tmp_path):
    state = _unknown_state(tmp_path)
    with pytest.raises(PaAsesError) as empty:
        reconcile(state, "T01", "APPLIED", "  ")
    assert empty.value.code == "EVIDENCE_REQUIRED"
    write_json(state / "task-T02.json", {"task": "T02", "status": "APPLIED"})
    with pytest.raises(PaAsesError) as wrong:
        reconcile(state, "T02", "APPLIED", "x")
    assert wrong.value.code == "NOT_RECONCILABLE"
    with pytest.raises(PaAsesError) as missing:
        reconcile(state, "T03", "APPLIED", "x")
    assert missing.value.code == "NOT_FOUND"


def test_reconciled_applied_stays_terminal_across_digests(tmp_path):
    state = _unknown_state(tmp_path)
    reconcile(state, "T01", "APPLIED", "receiver observed the effect")
    dag = [{"task_id": "T01", "depends_on": []}]
    calls = []

    def task(row):
        calls.append(1)
        return {"ok": True}

    result = Executor(state, {"T01": task}, Budget(5, 30)).run(dag, "different-digest")
    assert result["status"] == "COMPLETE"
    assert result["results"]["T01"]["reused"] is True
    assert calls == []


def test_task_id_traversal_and_mismatch_are_refused(tmp_path):
    state = _unknown_state(tmp_path)
    for bad in ("../x", "..\\x", "", "a/b"):
        with pytest.raises(PaAsesError) as exc:
            reconcile(state, bad, "APPLIED", "x")
        assert exc.value.code == "INVALID_TASK_ID"
    write_json(state / "task-T09.json", {"task": "T99", "status": "UNKNOWN"})
    with pytest.raises(PaAsesError) as exc:
        reconcile(state, "T09", "APPLIED", "x")
    assert exc.value.code == "CHECKPOINT_MISMATCH"


def test_unreadable_unknown_marker_is_preserved(tmp_path):
    state = _unknown_state(tmp_path)
    marker = state / "unknown.json"
    marker.write_text("{not json", encoding="utf-8")
    result = reconcile(state, "T01", "NOT_APPLIED", "receiver has no record")
    assert result["unknown_marker_removed"] is False
    assert result["marker_problem"] == "UNKNOWN_MARKER_UNREADABLE"
    assert marker.exists()


def test_reconcile_cli_wiring(tmp_path, capsys):
    from pa_ases.cli import main

    state = _unknown_state(tmp_path)
    root = tmp_path
    code = main(["reconcile", "--root", str(root), "--task", "T01",
                 "--outcome", "NOT_APPLIED", "--evidence", "no receiver record"])
    assert code == 0
    out = capsys.readouterr().out
    assert '"status": "NOT_APPLIED"' in out
    cp = json.loads((state / "task-T01.json").read_text(encoding="utf-8"))
    assert cp["status"] == "NOT_APPLIED"
