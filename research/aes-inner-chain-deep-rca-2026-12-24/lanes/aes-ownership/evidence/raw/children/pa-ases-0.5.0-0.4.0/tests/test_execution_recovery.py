"""R25: UNKNOWN reconciliation and retry brakes on the executor."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.bundle import build_bundle, import_bundle
from pa_ases.execution import Budget, Executor, RetryPolicy, read_dag

PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}


def make_root(tmp, dag):
    build_bundle(
        tmp / "bundle", mission_id="M", revision="r1", base_ref="none",
        target_ref="t", acceptance_ref="a", scope_ref="s", packs=PACKS,
        dag_rows=dag, source_refs=[{"turn": "T1", "role": "explicit"}],
    )
    import_bundle(tmp / "bundle", tmp / "exec", formal=False)
    root = tmp / "exec"
    current = json.loads((root / "current.json").read_text(encoding="utf-8"))
    rows = read_dag(root / current["dag_ref"])
    return root, current, rows


def test_unknown_blocks_until_reconciled(tmp_path):
    dag = [{"task_id": "T01", "depends_on": "", "expected": "a"},
           {"task_id": "T02", "depends_on": "T01", "expected": "b"}]
    root, current, rows = make_root(tmp_path, dag)
    (root / "state").mkdir()
    (root / "state" / "task-T01.json").write_text(json.dumps({
        "task": "T01", "status": "UNKNOWN", "attempt": 1,
        "input_digest": current["bundle_digest"],
    }), encoding="utf-8")
    calls = []

    def t01(row):
        calls.append("T01")
        return {"ok": True}

    def t02(row):
        calls.append("T02")
        return {"ok": True}

    run = Executor(root / "state", {"T01": t01, "T02": t02}, Budget(5, 30)).run(
        rows, current["bundle_digest"]
    )
    assert run["status"] == "BLOCKED_UNKNOWN"
    assert calls == []

    (root / "state" / "task-T01.json").write_text(json.dumps({
        "task": "T01", "status": "APPLIED", "attempt": 1,
        "input_digest": current["bundle_digest"], "detail": {"ok": True},
    }), encoding="utf-8")
    run2 = Executor(root / "state", {"T01": t01, "T02": t02}, Budget(5, 30)).run(
        rows, current["bundle_digest"]
    )
    assert run2["status"] == "COMPLETE"
    assert calls == ["T02"]


def test_same_cause_brake_and_retry_exhaustion(tmp_path):
    dag = [{"task_id": "T01", "depends_on": "", "expected": "x"}]
    root, current, rows = make_root(tmp_path, dag)

    def always_fail(row):
        raise RuntimeError("same root cause")

    run = Executor(root / "state", {"T01": always_fail}, Budget(5, 30),
                   RetryPolicy(max_attempts=3, same_cause_limit=2)).run(
        rows, current["bundle_digest"]
    )
    assert run["status"] == "DIAGNOSIS_STALE"

    root2, current2, rows2 = make_root(tmp_path / "second", dag)
    run2 = Executor(root2 / "state", {"T01": always_fail}, Budget(5, 30),
                    RetryPolicy(max_attempts=1, same_cause_limit=2)).run(
        rows2, current2["bundle_digest"]
    )
    assert run2["status"] == "RETRY_EXHAUSTED"
