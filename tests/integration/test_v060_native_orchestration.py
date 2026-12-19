from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
PLUGIN = ROOT / "plugin-dist" / "ckrs"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str, timeout: float = 60):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False,
    )
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scope(scope_id: str) -> dict:
    return {
        "scope_id": scope_id,
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }


def _bootstrap(tmp_path: Path, question: str = "請研究這個問題",
               name: str = "run", with_scope: bool = True):
    run = tmp_path / name
    args = [
        "research-bootstrap", "--question", question,
        "--capabilities-file", str(
            tmp_path / f"{name}-capabilities.json"),
        "--out", str(run),
    ]
    (tmp_path / f"{name}-capabilities.json").write_text(json.dumps({
        "ok": True, "status": "AVAILABLE", "missing": [],
        "plan_available": True,
    }), encoding="utf-8")
    if with_scope:
        args.extend([
            "--scope-json",
            json.dumps(_scope("v06-scope"), ensure_ascii=False),
        ])
    proc, body = cli(*args)
    return proc, body, run


def _bound_receipt(run: Path) -> dict:
    plan_mode = "native_plan"
    plan_tool = "native_update_plan"
    return {
        "schema_version": 1,
        "kind": "NativeOrchestrationReceipt",
        "goal": {"tool": "goals__create_goal", "id": "goal-1",
                 "status": "active"},
        "exec_plan": {
            "tool": plan_tool, "ref": "execplan.json",
            "digest": _sha(run / "execplan.json"), "mode": plan_mode,
        },
        "run_binding": {
            "brief_sha256": _sha(run / "brief.json"),
            "goal_card_sha256": _sha(run / "goal-card.json"),
            "execplan_sha256": _sha(run / "execplan.json"),
        },
        "events": [
            {"type": "spawn", "tool": "multi_agent_v1__spawn_agent",
             "agent_id": "agent-1", "call_id": "call-s1"},
            {"type": "wait", "tool": "multi_agent_v1__wait_agent",
             "agent_id": "agent-1", "call_id": "call-w1"},
            {"type": "close", "tool": "multi_agent_v1__close_agent",
             "agent_id": "agent-1", "call_id": "call-c1"},
            {"type": "spawn", "tool": "multi_agent_v1__spawn_agent",
             "agent_id": "agent-2", "call_id": "call-s2"},
            {"type": "wait", "tool": "multi_agent_v1__wait_agent",
             "agent_id": "agent-2", "call_id": "call-w2"},
            {"type": "close", "tool": "multi_agent_v1__close_agent",
             "agent_id": "agent-2", "call_id": "call-c2"},
        ],
        "subagents": [
            {"agent_id": "agent-1", "role": "evidence",
             "read_only": True, "canonical_writer": False,
             "status": "completed"},
            {"agent_id": "agent-2", "role": "counterevidence",
             "read_only": True, "canonical_writer": False,
             "status": "completed"},
        ],
        "main": {"canonical_writer": True},
        "canonical_parallel_writers": 0,
    }


def _write_registry(tmp_path: Path, corpus: Path) -> Path:
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "scope_id": "batch-scope",
        "allowed_base": str(tmp_path),
        "roots": [{
            "root_id": "corpus", "family": "knowledge", "owner": "fixture",
            "scope": "corpus", "enabled": True, "authorized": True,
            "evidence_ref": "test", "path": corpus.name, "kind": "directory",
        }],
    }), encoding="utf-8")
    return registry


def _add_query_ledger(tmp_path: Path, run: Path, corpus: Path) -> None:
    registry = _write_registry(tmp_path, corpus)
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "doc evidence",
        "--scope-id", "batch-scope", "--summary-only",
        "--out", str(run / "searches" / "q01"))
    assert proc.returncode == 0, (proc.stderr, body)


def test_v06_short_prompt_brief_has_mandatory_native_contract():
    question = "請研究這個問題"
    proc, body = cli(
        "brief", "--question", question,
        "--scope-json", json.dumps(_scope("short"), ensure_ascii=False))
    assert proc.returncode == 0, proc.stderr
    brief = body["brief"]
    contract = brief["outcome_contract"]
    assert brief["depth"] == "single_line"
    assert contract["research_profile"] == "short_fast"
    assert contract["fast_path"] is True
    orch = contract["orchestration_contract"]
    assert orch["required"] is True
    assert orch["goal_required"] is True
    assert orch["execplan_required"] is True
    assert orch["native_subagents_required"] is True
    assert orch["min_lanes"] == 2 and orch["max_lanes"] == 4
    assert orch["receipt_required"] is True
    assert orch["main_canonical_writer"] is True
    assert brief["deliverable_manifest"]["native_subagents"] == (
        "required_min_2_read_only_lanes")
    goal = contract["goal_card"]
    assert goal["objective"] == question
    assert goal["user_prompt_preserved"] is True
    assert goal["done_when"]
    assert goal["stop_conditions"]
    plan = contract["exec_plan"]
    assert plan["plan_profile"] == "short_fast"
    assert len(plan["tasks"]) >= 4
    assert len(plan["lane_matrix"]) == 2
    assert all(lane.get("scope_slice") and lane.get("claim_slice")
               for lane in plan["lane_matrix"])
    assert plan["does_not_duplicate_outcome_contract"] is True


def test_v06_research_bootstrap_creates_goal_execplan_lanes_and_jit(tmp_path):
    proc, body, run = _bootstrap(tmp_path)
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["kind"] == "ResearchBootstrapReceipt"
    assert "brief" not in body
    assert body["status"] == "READY_FOR_RESEARCH"
    assert body["scope_status"] == "RESOLVED"
    assert body["research_profile"] == "short_fast"
    for name in (
        "brief.json", "jit-state.json", "goal-card.json", "execplan.json",
        "lane-1.md", "lane-2.md", "bootstrap-receipt.json",
    ):
        assert (run / name).is_file(), name
    assert len(body["lanes"]) == 2
    actions = " ".join(body["required_host_actions"])
    for marker in (
        "native_goal", "execplan", "native_readonly_subagents",
        "orchestration_receipt",
    ):
        assert marker in actions
    lane1 = (run / "lane-1.md").read_text(encoding="utf-8")
    assert "Scope slice:" in lane1 and "Claim slice:" in lane1
    state = json.loads((run / "jit-state.json").read_text(encoding="utf-8"))
    assert state["research_profile"] == "short_fast"
    assert state["max_gap_rounds"] == 1
    assert "O5" not in state["required_missing"]
    assert body["host_capability"] == "HOST_RECEIPT_REQUIRED"


def test_v06_bootstrap_missing_scope_is_nonzero_and_non_executable(tmp_path):
    proc, body, run = _bootstrap(tmp_path, name="no-scope", with_scope=False)
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["status"] == "NEEDS_SCOPE"
    assert body["brief_status"] == "NEEDS_SCOPE"
    assert body["scope_status"] == "UNRESOLVED"
    assert body["lanes"] == []
    assert body["required_host_actions"] == []
    assert (run / "brief.json").is_file()
    assert not (run / "jit-state.json").exists()
    assert not (run / "lane-1.md").exists()


def test_v06_host_receipt_verify_binds_run_and_fails_closed(tmp_path):
    proc, boot, run = _bootstrap(tmp_path)
    assert proc.returncode == 0, boot
    valid = _bound_receipt(run)
    good = tmp_path / "good.json"
    good.write_text(json.dumps(valid), encoding="utf-8")
    out = tmp_path / "receipt-verify.json"
    proc, body = cli(
        "host-receipt-verify", "--receipt-file", str(good),
        "--run-dir", str(run), "--min-lanes", "2",
        "--local-test-env-only", "--out", str(out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["structural_ok"] is True
    assert body["status"] == "STRUCTURAL_ONLY_LOCAL_TEST"
    assert body["kind"] == "HostReceiptVerification"
    assert body["subagent_count"] == 2
    assert body["run_binding_verified"] is True
    assert body["host_authenticity_verified"] is False
    assert body["errors"] == []

    # default is fail-closed: structural validity alone is not host acceptance
    proc, body = cli(
        "host-receipt-verify", "--receipt-file", str(good),
        "--run-dir", str(run), "--min-lanes", "2")
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["status"] == "UNVERIFIED_HOST_RECEIPT"
    assert "HOST_ATTESTATION_NOT_VERIFIED" in body["errors"]

    # min-lanes cannot weaken the contract below 2
    proc, body = cli(
        "host-receipt-verify", "--receipt-file", str(good),
        "--run-dir", str(run), "--min-lanes", "1")
    assert proc.returncode != 0
    assert body["error"]["code"] == "BAD_ARGUMENTS"

    # run-dir binding is mandatory
    proc, body = cli("host-receipt-verify", "--receipt-file", str(good))
    assert proc.returncode != 0
    assert body["error"]["code"] == "BAD_ARGUMENTS"

    cases = [
        ("canonical_parallel_writers", 1, "CANONICAL_PARALLEL_WRITERS"),
        ("too_few", None, "MIN_LANES_NOT_MET"),
        ("duplicate", None, "DUPLICATE_SUBAGENT_ID"),
        ("read_only", None, "SUBAGENT_NOT_READ_ONLY"),
        ("canonical_subagent", None, "SUBAGENT_CANONICAL_WRITER"),
        ("goal_status", None, "GOAL_STATUS_INVALID"),
        ("goal_tool", None, "GOAL_TOOL_INVALID"),
        ("bad_digest", None, "EXECPLAN_DIGEST_MISMATCH"),
        ("missing_event", None, "MISSING_HOST_EVENT"),
        ("wrong_event_tool", None, "INVALID_EVENT_TOOL"),
        ("bad_binding", None, "RUN_BINDING_MISMATCH"),
    ]
    for name, value, expected in cases:
        bad = json.loads(json.dumps(valid))
        if name == "canonical_parallel_writers":
            bad[name] = value
        elif name == "too_few":
            bad["subagents"] = bad["subagents"][:1]
        elif name == "duplicate":
            bad["subagents"][1]["agent_id"] = bad["subagents"][0]["agent_id"]
        elif name == "read_only":
            bad["subagents"][0]["read_only"] = False
        elif name == "canonical_subagent":
            bad["subagents"][0]["canonical_writer"] = True
        elif name == "goal_status":
            bad["goal"]["status"] = "madeup"
        elif name == "goal_tool":
            bad["goal"]["tool"] = "exec_command"
        elif name == "bad_digest":
            bad["exec_plan"]["digest"] = "a" * 64
        elif name == "missing_event":
            bad["events"] = bad["events"][:-1]
        elif name == "wrong_event_tool":
            bad["events"][0]["tool"] = "exec_command"
        elif name == "bad_binding":
            bad["run_binding"]["brief_sha256"] = "0" * 64
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(bad), encoding="utf-8")
        proc, body = cli(
            "host-receipt-verify", "--receipt-file", str(path),
            "--run-dir", str(run), "--min-lanes", "2")
        assert proc.returncode != 0, name
        assert body["ok"] is False
        assert any(expected in err for err in body["errors"]), (
            name, body["errors"])


def test_v06_jit_advance_batch_atomic_and_gap_round_cap(tmp_path):
    proc, body, run = _bootstrap(tmp_path)
    assert proc.returncode == 0, body
    state_file = run / "jit-state.json"
    updates = [
        {"node": "O0", "status": "DONE"},
        {"node": "O1", "status": "DONE"},
        {"node": "O2", "status": "DONE"},
        {"node": "O3", "status": "DONE"},
    ]
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps(updates))
    assert proc.returncode == 0, (proc.stderr, body)
    state = json.loads(state_file.read_text(encoding="utf-8"))
    for nid in ("O0", "O1", "O2", "O3"):
        assert state["nodes"][nid]["status"] == "DONE"
    assert state["nodes"]["O5"]["status"] == "NOT_TRIGGERED"

    before = state_file.read_bytes()
    bad_updates = [
        {"node": "O4", "status": "DONE"},
        {"node": "O8", "status": "DONE"},
    ]
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps(bad_updates))
    assert proc.returncode != 0
    assert body["error"]["code"] == "DEPENDENCY_NOT_DONE"
    assert state_file.read_bytes() == before

    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps([
            {"node": "O4", "status": "DONE",
             "gap": "missing_dimension"},
        ]))
    assert proc.returncode == 0, (proc.stderr, body)
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps([
            {"node": "O1b", "status": "DONE"},
            {"node": "O3b", "status": "DONE"},
        ]))
    assert proc.returncode == 0, (proc.stderr, body)
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps([
            {"node": "O4", "status": "DONE",
             "gap": "second_gap"},
        ]))
    assert proc.returncode != 0
    assert body["error"]["code"] == "GAP_ROUNDS_EXHAUSTED"


def test_v06_short_fast_o5_completion_and_material_trigger(tmp_path):
    # no material claim: O5 becomes explicit NOT_TRIGGERED and COMPLETE is clean
    proc, body, run = _bootstrap(tmp_path, name="run-no-claims")
    assert proc.returncode == 0, body
    state_file = run / "jit-state.json"
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps([
            {"node": n, "status": "DONE"}
            for n in ("O0", "O1", "O2", "O3")
        ]))
    assert proc.returncode == 0, body
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state_file),
        "--updates-json", json.dumps([
            {"node": "O4", "status": "DONE"},
            {"node": "O7", "status": "DONE"},
            {"node": "O8", "status": "DONE"},
        ]))
    assert proc.returncode == 0, (proc.stderr, body)
    st = json.loads(state_file.read_text(encoding="utf-8"))
    assert st["status"] == "COMPLETE"
    assert st["nodes"]["O5"]["status"] == "NOT_TRIGGERED"

    # triggered material claim re-requires O5 and forbids skipping it
    proc, body, run2 = _bootstrap(tmp_path, name="run-claims")
    assert proc.returncode == 0, body
    state2 = run2 / "jit-state.json"
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state2),
        "--updates-json", json.dumps([
            {"node": n, "status": "DONE"}
            for n in ("O0", "O1", "O2", "O3")
        ]))
    assert proc.returncode == 0, body
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state2),
        "--updates-json", json.dumps([
            {"node": "O4", "status": "DONE", "material_claims": True},
        ]))
    assert proc.returncode == 0, (proc.stderr, body)
    st2 = json.loads(state2.read_text(encoding="utf-8"))
    assert st2["o5_triggered"] is True
    assert st2["nodes"]["O5"]["status"] == "READY"
    assert "O5" in st2["required_missing"]
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(state2),
        "--updates-json", json.dumps([
            {"node": "O5", "status": "NOT_TRIGGERED"},
        ]))
    assert proc.returncode != 0
    assert body["error"]["code"] == "REQUIRED_NODE_CANNOT_SKIP"


def test_v06_search_batch_writes_ledgers_dedupes_and_reports_no_match(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "one.md").write_text("ALPHA-TOKEN line one\n", encoding="utf-8")
    (corpus / "two.md").write_text("BETA-TOKEN line two\n", encoding="utf-8")
    registry = _write_registry(tmp_path, corpus)
    out = tmp_path / "batch"
    proc, body = cli(
        "search-batch", "--non-research-atomic", "--registry", str(registry),
        "--scope-id", "batch-scope",
        "--queries-json",
        json.dumps(["ALPHA-TOKEN", "NO-SUCH-TOKEN", "ALPHA-TOKEN"]),
        "--summary-only", "--out", str(out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["kind"] == "SearchBatchReceipt"
    assert body["query_count"] == 3
    assert body["submitted_query_count"] == 3
    assert body["executed_query_count"] == 2
    assert body["duplicate_queries_collapsed"] == 1
    assert body["hit_queries"] == 1
    assert body["no_match_queries"] == 1
    assert body["deduped_locator_count"] == 1
    assert body["dedupe_source_truncated"] is False
    assert len(body["queries"]) == 2
    assert (out / "q01" / "query-ledger.json").is_file()
    assert (out / "q02" / "query-ledger.json").is_file()
    assert not (out / "q03" / "query-ledger.json").exists()
    assert (out / "batch-ledger.json").is_file()
    assert not (out / "q01" / "findings-full.json").exists()
    batch = json.loads((out / "batch-ledger.json").read_text(encoding="utf-8"))
    assert batch["kind"] == "SearchBatchLedger"
    assert batch["query_count"] == 3 and batch["executed_query_count"] == 2
    assert batch["duplicate_queries_collapsed"] == 1
    assert batch["hit_queries"] == 1 and batch["no_match_queries"] == 1
    assert batch["deduped_locator_count"] == 1
    assert "queries" in batch and len(json.dumps(body)) < 8000

    # too few queries is rejected; failed run must not poison the output path
    bad_out = tmp_path / "batch-single"
    proc, body = cli(
        "search-batch", "--non-research-atomic", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN"]),
        "--summary-only", "--out", str(bad_out))
    assert proc.returncode != 0 and not bad_out.exists()
    bad_out2 = tmp_path / "batch-retry"
    proc, body = cli(
        "search-batch", "--non-research-atomic", "--registry", str(tmp_path / "missing.json"),
        "--queries-json", json.dumps(["A", "B"]),
        "--summary-only", "--out", str(bad_out2))
    assert proc.returncode != 0 and not bad_out2.exists()
    proc, body = cli(
        "search-batch", "--non-research-atomic", "--registry", str(registry),
        "--scope-id", "batch-scope",
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--out", str(bad_out2))
    assert proc.returncode == 0, (proc.stderr, body)

    # >20 locators: summary source is truncated; never claim complete dedupe count
    corpus2 = tmp_path / "many"
    corpus2.mkdir()
    (corpus2 / "many.md").write_text(
        "\n".join(f"MANY-HIT line {i}" for i in range(25)) + "\n",
        encoding="utf-8")
    reg2 = tmp_path / "registry-many.json"
    reg2.write_text(json.dumps({
        "schema_version": 1, "scope_id": "many", "allowed_base": str(tmp_path),
        "roots": [{"root_id": "many", "family": "knowledge", "owner": "x",
                   "scope": "many", "enabled": True, "authorized": True,
                   "evidence_ref": "x", "path": "many", "kind": "directory"}],
    }), encoding="utf-8")
    out3 = tmp_path / "batch-many"
    proc, body = cli(
        "search-batch", "--non-research-atomic", "--registry", str(reg2), "--scope-id", "many",
        "--queries-json", json.dumps(["MANY-HIT", "ABSENT-X"]),
        "--summary-only", "--out", str(out3))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["dedupe_source_truncated"] is True
    assert body["dedupe_complete"] is False
    assert body["deduped_locator_count"] is None
    assert body["deduped_locator_count_observed"] <= 20


def test_v06_research_closeout_gates_manifest_stability_and_path_safety(tmp_path):
    proc, body, run = _bootstrap(tmp_path)
    assert proc.returncode == 0, body
    src = tmp_path / "corpus"
    src.mkdir()
    (src / "doc.md").write_text("doc evidence\n", encoding="utf-8")
    _add_query_ledger(tmp_path, run, src)
    receipt_path = run / "native-receipt.json"
    receipt_path.write_text(json.dumps(_bound_receipt(run)), encoding="utf-8")
    report = run / "research-report.md"
    report.write_text(
        "# answer\n答案 file:doc.md:1\n"
        "## source_locator\nfile:doc.md:1\n"
        "## evidence\nfile:doc.md:1\n"
        "## limitations\n限制：只驗 fixture。\n",
        encoding="utf-8")
    base_args = [
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md",
        "--brief-file", "brief.json",
        "--source-root", str(src),
        "--receipt-file", "native-receipt.json",
        "--local-test-env-only",
    ]
    proc, body = cli(*base_args)
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["kind"] == "ResearchCloseoutReceipt"
    assert body["ok"] is True
    assert body["status"] == "LOCAL_TEST_ENV_ONLY_STRUCTURAL"
    assert body["acceptance_scope"] == "LOCAL_TEST_ENV_ONLY_NOT_FORMAL"
    assert body["orchestration_receipt"]["run_binding_verified"] is True
    for name in (
        "report-audit.json", "query-summary.json",
        "delivery-manifest.json", "closeout-receipt.json",
    ):
        assert (run / name).is_file(), name
    # manifest must stay valid immediately after closeout receipt is written
    proc, verify = cli(
        "manifest-verify", "--manifest", str(run / "delivery-manifest.json"),
        "--run-dir", str(run))
    assert proc.returncode == 0, verify
    assert verify["errors"] == []

    # missing host receipt is a hard gate
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(src))
    assert proc.returncode != 0
    assert "HOST_ORCHESTRATION_RECEIPT_REQUIRED" in body["errors"]

    # structurally valid unsigned receipt still cannot become a default PASS
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(src), "--receipt-file", "native-receipt.json")
    assert proc.returncode != 0
    assert "HOST_AUTHENTICITY_UNVERIFIED" in body["errors"]

    # zero query ledger is a hard gate
    proc, _, run2 = _bootstrap(tmp_path, name="run-no-ledger")
    assert proc.returncode == 0
    (run2 / "native-receipt.json").write_text(
        json.dumps(_bound_receipt(run2)), encoding="utf-8")
    (run2 / "research-report.md").write_text(
        "# answer\nfile:doc.md:1\n## source_locator\nfile:doc.md:1\n"
        "## evidence\nfile:doc.md:1\n## limitations\nfixture\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run2),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(src), "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert "NO_QUERY_LEDGER" in body["errors"]

    # strict audit failure is non-zero and never false PASS
    bad_report = run / "bad-report.md"
    bad_report.write_text(
        "# answer\n缺少維度與無效定位 file:missing.md:99\n", encoding="utf-8")
    proc, body = cli(*base_args, "--report", "bad-report.md",
                     "--strict-coverage")
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["report_audit"]["errors"]

    # manifest-out may not escape run dir or overwrite reserved artifacts
    for bad in (
        "../escaped.json", "research-report.md", "brief.json",
        "native-receipt.json", "lane-1.md",
    ):
        proc, body = cli(*base_args, "--manifest-out", bad)
        assert proc.returncode != 0, bad
        assert body["error"]["code"] == "UNSAFE_MANIFEST_PATH"


def test_v06_needs_scope_cannot_closeout(tmp_path):
    proc, _, run = _bootstrap(tmp_path, name="scope-closeout",
                              with_scope=False)
    assert proc.returncode != 0
    (run / "research-report.md").write_text(
        "# answer\n## source_locator\n## evidence\n## limitations\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md")
    assert proc.returncode != 0
    assert "BRIEF_SCOPE_NOT_RESOLVED" in body["errors"]


def test_v06_skill_config_and_quality_reference_present():
    cfg = json.loads(
        (PLUGIN / "config" / "ckrs" / "source-config.example.json").read_text(
            encoding="utf-8"))
    research_cfg = cfg["research"]
    assert research_cfg["native_orchestration"]["required"] is True
    assert research_cfg["native_orchestration"]["min_lanes"] == 2
    assert research_cfg["native_orchestration"]["max_lanes"] == 4
    assert research_cfg["simple_single_agent_allowed"] is False

    skill = (PLUGIN / "skills" / "research" / "SKILL.md").read_text(
        encoding="utf-8")
    for marker in (
        "Native Orchestration (MANDATORY)",
        "research-bootstrap",
        "host-receipt-verify",
        "search-batch",
        "research-closeout",
        "BLOCKED_HOST_CAPABILITY",
        "cross-document-completeness",
    ):
        assert marker in skill, marker
    ref = (PLUGIN / "skills" / "research" / "references" / "methods" /
           "cross-document-completeness.md")
    assert ref.is_file()
    text = ref.read_text(encoding="utf-8")
    for marker in (
        "alternatives_considered", "later_sources_checked",
        "negative_tests", "residual_gaps", "PKCE", "DPoP",
    ):
        assert marker in text, marker

    version = cli("version")[1]
    assert version["version"] == "0.6.2"
    assert version["release_class"] == "candidate_release"
