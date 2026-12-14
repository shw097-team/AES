from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
FIX = Path(__file__).resolve().parent / "fixtures"
RLM_GEN = FIX / "rlm" / "generate_corpus.py"
RLM_ORACLE = FIX / "rlm" / "oracle.json"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str, timeout: float = 60):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args], cwd=str(ROOT), env=ENV,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def make_budget(path: Path, **overrides):
    limits = {
        "wall": {"limit": 600, "unit": "seconds"},
        "token": {"limit": 100000, "unit": "tokens"},
        "cost": {"limit": 0, "unit": "usd"},
        "retry": {"limit": 2, "unit": "count"},
        "subagent": {"limit": 5, "unit": "count"},
        "experiment": {"limit": 4, "unit": "count"},
    }
    for k, v in overrides.items():
        limits[k] = {"limit": v, "unit": limits[k]["unit"]}
    proc, body = cli("budget", "--file", str(path),
                     "--limits-json", json.dumps(limits))
    assert proc.returncode == 0, proc.stderr
    return path


def write_plan(path: Path, shape: str, tasks: list[dict]):
    path.write_text(json.dumps({"shape": shape, "tasks": tasks},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_three_real_parallel_fanout_shapes_and_budget_ledger(tmp_path):
    for shape in ("SOURCE_FAMILY_SPLIT", "HYPOTHESIS_SPLIT",
                  "INDEPENDENT_EXPERIMENT_SPLIT"):
        base = tmp_path / shape.lower()
        base.mkdir()
        budget = make_budget(base / "budget.json")
        if shape == "SOURCE_FAMILY_SPLIT":
            tasks = [
                {"lane_id": "knowledge", "scope_id": f"{shape}-k",
                 "payload": {"query": "CASE-X", "delay_ms": 150,
                             "items": [{"id": "k1", "text": "CASE-X value=Y-1",
                                        "locator": "mem://k1"}]}},
                {"lane_id": "memory", "scope_id": f"{shape}-m",
                 "payload": {"query": "CASE-X", "delay_ms": 150,
                             "items": [{"id": "m1", "text": "CASE-X value=Y-1",
                                        "locator": "mem://m1"}]}},
            ]
        elif shape == "HYPOTHESIS_SPLIT":
            tasks = [
                {"lane_id": "h1", "scope_id": f"{shape}-1",
                 "payload": {"query": "H1", "delay_ms": 150,
                             "claim_key": "hyp-1",
                             "items": [{"id": "e1", "text": "H1 value=SUPPORTED",
                                        "locator": "mem://e1"}]}},
                {"lane_id": "h2", "scope_id": f"{shape}-2",
                 "payload": {"query": "H2", "delay_ms": 150,
                             "claim_key": "hyp-2",
                             "items": [{"id": "e2", "text": "H2 value=ALTERNATIVE",
                                        "locator": "mem://e2"}]}},
            ]
        else:
            tasks = [
                {"lane_id": "exp1", "scope_id": f"{shape}-1",
                 "payload": {"query": "A", "delay_ms": 150,
                             "experiment": "count_matching",
                             "experiment_items": [
                                 {"match": "A"}, {"match": "B"}]}},
                {"lane_id": "exp2", "scope_id": f"{shape}-2",
                 "payload": {"query": "A", "delay_ms": 150,
                             "experiment": "count_matching",
                             "experiment_items": [
                                 {"match": "A"}, {"match": "A"}]}},
            ]
        plan = write_plan(base / "plan.json", shape, tasks)
        out = base / "out"
        proc, body = cli(
            "fanout", "--shape", shape, "--plan", str(plan),
            "--budget-file", str(budget), "--max-lanes", "2",
            "--out", str(out))
        assert proc.returncode == 0, proc.stderr
        assert body["shape"] == shape
        assert body["status"] == "COMPLETE", body
        assert body["canonical_parallel_writers"] == 0
        assert body["max_active_workers"] >= 2
        assert len(body["workers"]) == 2
        pids = [w["pid"] for w in body["workers"]]
        assert len(set(pids)) == 2 and all(pids)
        assert all(r["worker"]["read_only_audit_hook"] is True
                   for r in body["results"])
        assert all(r["worker"]["ok"] is True for r in body["results"])
        cats = body["budget"]["categories"]
        assert set(cats) == {"wall", "token", "cost", "retry",
                             "subagent", "experiment"}
        assert cats["subagent"]["used"] == 2
        assert cats["cost"]["used"] == 0 and cats["cost"]["limit"] == 0
        if shape == "INDEPENDENT_EXPERIMENT_SPLIT":
            assert cats["experiment"]["used"] == 2
            assert all(r["worker"]["experiment"]["progress"] is True
                       for r in body["results"])
        assert (out / "fanout-result.json").is_file()
        assert body["merge_status"] in {"MERGED_BY_MAIN", "NO_CANDIDATES"}


def test_fanout_rejects_duplicate_scope_write_self_accept_and_dependency(tmp_path):
    budget = make_budget(tmp_path / "budget.json")
    base_payload = {"query": "Q", "items": [{"id": "i", "text": "Q value=v"}]}

    # duplicate scope
    plan = write_plan(tmp_path / "dup.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "a", "scope_id": "same", "payload": base_payload},
        {"lane_id": "b", "scope_id": "same", "payload": base_payload},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(budget), "--max-lanes", "2")
    assert body["status"] == "CANCELLED"
    assert body["cancel_reason"] == "DUPLICATED_SCOPE"
    assert body["workers"] == []

    # explicit unauthorized write / SQS / broker permissions
    for i, task in enumerate([
        {"lane_id": "w", "scope_id": "s-w", "canonical_write": True,
         "payload": base_payload},
        {"lane_id": "q", "scope_id": "s-q", "target": "sqs_ft",
         "payload": base_payload},
        {"lane_id": "b", "scope_id": "s-b", "target": "broker",
         "permissions": ["broker_write"], "payload": base_payload},
    ]):
        plan = write_plan(tmp_path / f"sec{i}.json", "HYPOTHESIS_SPLIT", [task])
        proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT",
                         "--plan", str(plan), "--budget-file", str(budget),
                         "--max-lanes", "1")
        assert body["status"] == "CANCELLED"
        assert body["cancel_reason"] == "SECURITY_BLOCK"
        assert body["workers"] == []

    # real OS read-only audit hook blocks worker write attempt
    sentinel = tmp_path / "worker_should_not_write.txt"
    plan = write_plan(tmp_path / "write-attempt.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "w1", "scope_id": "scope-w1",
         "payload": {"attempt_write_path": str(sentinel)}},
        {"lane_id": "dep", "scope_id": "scope-dep",
         "depends_on": ["w1"], "payload": base_payload},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(budget), "--max-lanes", "2")
    assert body["status"] == "CANCELLED"
    assert body["cancel_reason"] == "SECURITY_BLOCK"
    assert not sentinel.exists()
    assert any(c["lane_id"] == "dep" and
               c["reason"] == "DEPENDENCY_INVALIDATED"
               for c in body["cancelled_lanes"])
    assert all(w["lane_id"] != "dep" for w in body["workers"])
    assert any(r["worker"].get("error") == "WORKER_READ_ONLY_VIOLATION"
               for r in body["results"])

    # worker self-accept is rejected and never merged
    plan = write_plan(tmp_path / "self.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "self", "scope_id": "scope-self",
         "payload": {"query": "Q", "self_accept": True}},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(budget), "--max-lanes", "1")
    assert body["status"] == "CANCELLED"
    assert body["cancel_reason"] == "SECURITY_BLOCK"
    assert any(r["worker"].get("rejected_self_accept") is True
               for r in body["results"])
    assert "ACCEPT_ME" not in json.dumps(body.get("merged", {}))


def test_fanout_no_progress_merge_dispute_lanes_and_budget_exhaustion(tmp_path):
    budget = make_budget(tmp_path / "budget.json")
    plan = write_plan(tmp_path / "stall.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "s", "scope_id": "scope-s", "payload": {"stall": True}},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(budget), "--max-lanes", "1")
    assert body["status"] == "CANCELLED"
    assert body["cancel_reason"] == "NO_PROGRESS"

    # two values, with a 2:1 majority for A; must still dispute, not vote
    plan = write_plan(tmp_path / "dispute.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "l1", "scope_id": "s1",
         "payload": {"candidates": [{"key": "claim", "value": "A"}]}},
        {"lane_id": "l2", "scope_id": "s2",
         "payload": {"candidates": [{"key": "claim", "value": "A"}]}},
        {"lane_id": "l3", "scope_id": "s3",
         "payload": {"candidates": [{"key": "claim", "value": "B"}]}},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(budget), "--max-lanes", "3")
    assert body["status"] == "COMPLETE"
    assert body["merge_status"] == "RESEARCH_DISPUTE_OPEN"
    assert "claim" not in body["merged"]
    assert body["disputes"] and set(body["disputes"][0]["values"]) == {"A", "B"}

    # max_lanes=1 enforced by actual concurrency observation
    b1 = make_budget(tmp_path / "budget1.json")
    plan = write_plan(tmp_path / "lanes.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": "a", "scope_id": "a",
         "payload": {"query": "Q", "delay_ms": 120,
                     "items": [{"id": "1", "text": "Q value=v"}]}},
        {"lane_id": "b", "scope_id": "b",
         "payload": {"query": "Q", "delay_ms": 120,
                     "items": [{"id": "2", "text": "Q value=v"}]}},
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT", "--plan", str(plan),
                     "--budget-file", str(b1), "--max-lanes", "1")
    assert body["status"] == "COMPLETE"
    assert body["max_lanes_effective"] == 1
    assert body["max_active_workers"] == 1

    # exhausted subagent budget clamps lanes, preserves quota and refuses rerun
    b2 = make_budget(tmp_path / "budget-small.json", subagent=1)
    plan3 = write_plan(tmp_path / "three.json", "HYPOTHESIS_SPLIT", [
        {"lane_id": f"l{i}", "scope_id": f"s{i}",
         "payload": {"query": "Q", "items": [{"id": str(i), "text": "Q value=v"}]}}
        for i in range(3)
    ])
    proc, body = cli("fanout", "--shape", "HYPOTHESIS_SPLIT",
                     "--plan", str(plan3), "--budget-file", str(b2),
                     "--max-lanes", "3")
    assert body["status"] == "CANCELLED"
    assert body["cancel_reason"] == "BUDGET_EXHAUSTED"
    assert body["max_lanes_effective"] == 1
    assert len(body["workers"]) == 1
    assert body["budget"]["categories"]["subagent"]["used"] == 1
    assert body["budget"]["categories"]["subagent"]["limit"] == 1
    proc, body2 = cli("fanout", "--shape", "HYPOTHESIS_SPLIT",
                      "--plan", str(plan3), "--budget-file", str(b2),
                      "--max-lanes", "3")
    assert body2["cancel_reason"] == "BUDGET_EXHAUSTED"
    assert body2["workers"] == []
    assert body2["budget"]["categories"]["subagent"]["used"] == 1

    # paid cost charge refused and ledger not reset
    proc, body = cli("budget", "--file", str(b2), "--charge", "cost",
                     "--amount", "1", "--reason", "unapproved")
    assert proc.returncode != 0
    assert body["error"]["code"] == "PAID_EFFECT_NOT_AUTHORIZED"
    assert body["ledger"]["categories"]["cost"]["used"] == 0


def test_rlm_recursive_trace_oracle_caps_and_unqualified_provider(tmp_path):
    corpus = tmp_path / "corpus.jsonl"
    proc = subprocess.run(
        [sys.executable, str(RLM_GEN), "--out", str(corpus), "--count", "1000"],
        env=ENV, capture_output=True, text=True, check=True)
    assert corpus.is_file() and len(corpus.read_text(encoding="utf-8").splitlines()) == 1000
    oracle = json.loads(RLM_ORACLE.read_text(encoding="utf-8"))
    out = tmp_path / "rlm"
    proc, body = cli(
        "rlm", "--corpus", str(corpus), "--query", oracle["query"],
        "--out", str(out), "--token-cap", "100000", "--max-depth", "6",
        "--max-subcalls", "200", "--leaf-size", "16")
    assert proc.returncode == 0, proc.stderr
    assert body["status"] == "HIT"
    assert body["answer"] == oracle["expected_answer"]
    assert body["qualified"] is True and body["mode"] == "recursive"
    assert body["trace_is_recursive"] is True
    assert body["not_plain_chunking"] is True
    assert body["max_depth_reached"] >= oracle["require_depth_at_least"]
    assert body["leaf_count"] >= 4 and body["internal_count"] >= 3
    assert body["token_used"] <= body["token_cap"] == 100000
    assert body["sandbox"]["writes_allowed"] is False
    assert body["sandbox"]["os_command_allowed"] is False
    assert {e["id"] for e in body["evidence"]} >= set(oracle["needle_ids"])
    assert all(e["locator"].startswith("rlm://") for e in body["evidence"])
    trace = body["recursive_trace"]
    ids = {n["node_id"] for n in trace}
    assert len(trace) == body["subcalls"]
    assert trace[0]["parent_id"] is None and trace[0]["depth"] == 0
    for node in trace:
        assert node["source_span"][0] < node["source_span"][1]
        assert node["source_span"][1] <= 1000
        if node["parent_id"] is not None:
            assert node["parent_id"] in ids
        if not node.get("leaf"):
            assert len(node["child_ids"]) >= 2
        else:
            assert len(node.get("source_ids", [])) <= 16
    raw = json.loads((out / "rlm-result.json").read_text(encoding="utf-8"))
    assert raw["answer"] == oracle["expected_answer"]

    # token cap stops before giving an answer
    p, b = cli("rlm", "--corpus", str(corpus), "--query", oracle["query"],
               "--token-cap", "20", "--max-depth", "4")
    assert p.returncode != 0 and b["ok"] is False
    assert b["error"]["code"] in {"TOKEN_CAP_EXCEEDED", "SUBCALL_CAP_EXCEEDED"}
    assert "answer" not in b
    # unqualified provider / chunking / OS command rejected
    assert cli("rlm", "--corpus", str(corpus), "--query", oracle["query"],
               "--provider", "unverified-provider")[1]["error"]["code"] == "PROVIDER_NOT_QUALIFIED"
    assert cli("rlm", "--corpus", str(corpus), "--query", oracle["query"],
               "--mode", "chunk_summary")[1]["error"]["code"] == "CHUNKING_NOT_RLM"
    marker_file = tmp_path / "os_command_should_not_run.txt"
    p, b = cli("rlm", "--corpus", str(corpus), "--query", oracle["query"],
               "--attempt-os-command", f"echo bad > {marker_file}")
    assert p.returncode != 0 and b["error"]["code"] == "OS_COMMAND_BLOCKED"
    assert not marker_file.exists()


def wait_status(state_dir: Path, predicate, timeout: float = 15.0):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        proc, body = cli("research-status", "--state-dir", str(state_dir))
        if proc.returncode == 0:
            last = body
            if predicate(body):
                return body
        time.sleep(0.06)
    raise AssertionError(f"status timeout; last={last}")


def test_background_verified_progress_cancel_resume_and_unknown_reconcile(tmp_path):
    # normal background completion + no-op resume (no resend)
    sd_done = tmp_path / "run-complete"
    proc, body = cli("research-start", "--state-dir", str(sd_done),
                     "--tasks", "3", "--step-delay", "0.05")
    assert proc.returncode == 0 and body["background"] is True and body["pid"]
    done = wait_status(sd_done, lambda b: b["observed_status"] == "COMPLETED")
    assert done["completed_count"] == 3 and done["total"] == 3
    assert done["progress_seq"] == 3 and done["artifacts_verified"] is True
    events_before = (sd_done / "events.jsonl").read_text(encoding="utf-8")
    proc, body = cli("research-resume", "--state-dir", str(sd_done))
    assert proc.returncode == 0 and body["status"] == "ALREADY_COMPLETE"
    assert body["spawned"] is False
    assert (sd_done / "events.jsonl").read_text(encoding="utf-8") == events_before

    # real background cancel
    sd_cancel = tmp_path / "run-cancel"
    proc, body = cli("research-start", "--state-dir", str(sd_cancel),
                     "--tasks", "12", "--step-delay", "0.12")
    assert proc.returncode == 0
    wait_status(sd_cancel, lambda b: b["completed_count"] >= 1)
    proc, body = cli("research-cancel", "--state-dir", str(sd_cancel),
                     "--wait", "5")
    assert body["status"] == "CANCELLED" and body["cancelled"] is True
    st = wait_status(sd_cancel, lambda b: b["observed_status"] == "CANCELLED")
    c1 = st["completed_count"]
    assert c1 < 12 and st["cancel_requested"] is True
    time.sleep(0.3)
    st2 = wait_status(sd_cancel, lambda b: b["observed_status"] == "CANCELLED")
    assert st2["completed_count"] == c1
    proc, body = cli("research-resume", "--state-dir", str(sd_cancel))
    assert proc.returncode != 0 and body["error"]["code"] == "RUN_CANCELLED"

    # kill mid-effect -> STALE/INFLIGHT -> reconcile NOT_APPLIED -> resume no resend
    sd_kill = tmp_path / "run-kill"
    proc, body = cli("research-start", "--state-dir", str(sd_kill),
                     "--tasks", "8", "--step-delay", "0.35")
    assert proc.returncode == 0
    wait_status(sd_kill, lambda b: b["inflight"] is not None and
                b["completed_count"] >= 1)
    state_path = sd_kill / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    before_completed = {
        t["task_id"]: (sd_kill / t["artifact_rel"]).read_bytes()
        for t in state["tasks"] if t.get("status") == "COMPLETED"
    }
    pid = state["pid"]
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass
    deadline = time.time() + 5
    while time.time() < deadline:
        st = cli("research-status", "--state-dir", str(sd_kill))[1]
        if not st["pid_alive"]:
            break
        time.sleep(0.05)
    st = cli("research-status", "--state-dir", str(sd_kill))[1]
    assert st["pid_alive"] is False
    assert st["observed_status"] == "STALE_OR_DEAD"
    assert st["needs_reconcile"] is True
    proc, body = cli("research-resume", "--state-dir", str(sd_kill),
                     "--background")
    assert proc.returncode != 0
    assert body["error"]["code"] == "UNKNOWN_RECONCILE_REQUIRED"
    proc, body = cli("research-reconcile", "--state-dir", str(sd_kill),
                     "--outcome", "NOT_APPLIED",
                     "--evidence", "process killed before artifact/readback")
    assert proc.returncode == 0 and body["outcome"] == "NOT_APPLIED"
    proc, body = cli("research-resume", "--state-dir", str(sd_kill),
                     "--background")
    assert proc.returncode == 0 and body["spawned"] is True
    final = wait_status(sd_kill, lambda b: b["observed_status"] == "COMPLETED",
                        timeout=20)
    assert final["completed_count"] == 8 and final["artifacts_verified"] is True
    assert final["progress_seq"] == 8
    for tid, content in before_completed.items():
        t = next(x for x in json.loads(state_path.read_text(encoding="utf-8"))[
            "tasks"] if x["task_id"] == tid)
        assert (sd_kill / t["artifact_rel"]).read_bytes() == content
    events = [json.loads(x) for x in (sd_kill / "events.jsonl").read_text(
        encoding="utf-8").splitlines() if x.strip()]
    completed_events = [e for e in events if e.get("event") == "task_completed"]
    assert len(completed_events) == 8
    for tid in before_completed:
        assert sum(1 for e in completed_events if e["task_id"] == tid) == 1
    assert any(e.get("event") == "reconciled" and e.get("outcome") == "NOT_APPLIED"
               for e in events)
