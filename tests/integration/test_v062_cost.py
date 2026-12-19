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

ALL_TOOLS = [
    "goals__create_goal",
    "goals__update_goal",
    "functions__update_plan",
    "multi_agent_v1__spawn_agent",
    "multi_agent_v1__send_input",
    "multi_agent_v1__wait_agent",
    "multi_agent_v1__close_agent",
]


def cli(*args: str, timeout: float = 90):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scope(scope_id: str = "v062-scope") -> dict:
    return {
        "scope_id": scope_id,
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }


def _probe(tmp_path: Path) -> Path:
    path = tmp_path / "capabilities.json"
    proc, body = cli(
        "host-activation-probe", "--tools-json", json.dumps(ALL_TOOLS),
        "--out", str(path))
    assert proc.returncode == 0, (proc.stderr, body)
    return path


def _bootstrap(tmp_path: Path, name: str, question: str = "請研究這個問題",
               mode: str | None = None):
    run = tmp_path / name
    args = [
        "research-bootstrap", "--question", question,
        "--scope-json", json.dumps(_scope(), ensure_ascii=False),
        "--capabilities-file", str(_probe(tmp_path)),
        "--out", str(run),
    ]
    if mode:
        args.extend(["--mode", mode])
    proc, body = cli(*args)
    return proc, body, run


def _receipt(run: Path, agents: int = 2) -> dict:
    events = []
    subagents = []
    for i in range(1, agents + 1):
        aid = f"agent-{i}"
        events.extend([
            {"type": "spawn", "tool": "multi_agent_v1__spawn_agent",
             "agent_id": aid, "call_id": f"call-s{i}"},
            {"type": "wait", "tool": "multi_agent_v1__wait_agent",
             "agent_id": aid, "call_id": f"call-w{i}"},
            {"type": "close", "tool": "multi_agent_v1__close_agent",
             "agent_id": aid, "call_id": f"call-c{i}"},
        ])
        subagents.append({
            "agent_id": aid,
            "role": "evidence" if i == 1 else "counterevidence",
            "read_only": True, "canonical_writer": False,
            "status": "completed",
        })
    return {
        "schema_version": 1,
        "kind": "NativeOrchestrationReceipt",
        "goal": {"tool": "goals__create_goal", "id": "goal-1",
                 "status": "active"},
        "exec_plan": {
            "tool": "functions__update_plan", "ref": "execplan.json",
            "digest": _sha(run / "execplan.json"), "mode": "native_plan",
        },
        "run_binding": {
            "brief_sha256": _sha(run / "brief.json"),
            "goal_card_sha256": _sha(run / "goal-card.json"),
            "execplan_sha256": _sha(run / "execplan.json"),
        },
        "events": events,
        "subagents": subagents,
        "main": {"canonical_writer": True},
        "canonical_parallel_writers": 0,
    }


def _write_receipt(run: Path, agents: int = 2,
                   name: str = "native-receipt.json") -> Path:
    path = run / name
    path.write_text(json.dumps(_receipt(run, agents)), encoding="utf-8")
    return path


def _verify(run: Path, receipt: Path, phase: str, min_lanes: int = 2):
    return cli(
        "host-receipt-verify", "--phase", phase,
        "--receipt-file", str(receipt), "--run-dir", str(run),
        "--min-lanes", str(min_lanes), "--local-test-env-only")


def _corpus(tmp_path: Path) -> tuple[Path, Path]:
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "one.md").write_text(
        "ALPHA-TOKEN one\nBETA-TOKEN two\nGAMMA-TOKEN three\n",
        encoding="utf-8")
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "scope_id": "v062-scope",
        "allowed_base": str(tmp_path),
        "roots": [{
            "root_id": "corpus", "family": "knowledge",
            "owner": "fixture", "scope": "corpus", "enabled": True,
            "authorized": True, "evidence_ref": "test",
            "path": corpus.name, "kind": "directory",
        }],
    }), encoding="utf-8")
    return corpus, registry


def test_v062_standard_gap_cap_and_wave_requires_recorded_o4_gap(tmp_path):
    proc, boot, run = _bootstrap(tmp_path, "standard", "請研究這個問題",
                                 mode="standard")
    assert proc.returncode == 0, (proc.stderr, boot)
    brief = json.loads((run / "brief.json").read_text(encoding="utf-8"))
    contract = brief["outcome_contract"]["orchestration_contract"]
    assert brief["outcome_contract"]["research_profile"] == "standard"
    assert brief["outcome_contract"]["exec_plan"]["max_gap_rounds"] == 1
    assert contract["max_initial_lanes"] == 2
    assert contract["max_total_lanes"] == 4
    state = json.loads((run / "jit-state.json").read_text(encoding="utf-8"))
    assert state["max_gap_rounds"] == 1

    two_agents = _write_receipt(run, agents=2)
    assert _verify(run, two_agents, "activation")[0].returncode == 0

    three_agents = _write_receipt(run, agents=3, name="three-agent-receipt.json")
    proc, body = _verify(run, three_agents, "completion")
    assert proc.returncode != 0
    assert "EXTRA_LANES_REQUIRE_RECORDED_GAP" in body["errors"]

    # A forged bare counter without gaps/O4 event/brief binding must not pass.
    state_path = run / "jit-state.json"
    original_state = state_path.read_text(encoding="utf-8")
    forged = json.loads(original_state)
    forged["gap_rounds"] = 1
    state_path.write_text(json.dumps(forged), encoding="utf-8")
    proc, body = _verify(run, three_agents, "completion")
    assert proc.returncode != 0
    assert "EXTRA_LANES_REQUIRE_RECORDED_GAP" in body["errors"]
    state_path.write_text(original_state, encoding="utf-8")

    # A real recorded O4 gap (via JIT commands, bound to the brief) permits the
    # bounded extra lane at completion verification.
    for node in ("O0", "O1", "O2", "O3"):
        proc, body = cli(
            "jit-advance", "--state-file", str(state_path),
            "--node", node, "--status", "DONE")
        assert proc.returncode == 0, (node, proc.stderr, body)
    proc, body = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O4", "--status", "DONE", "--gap", "coverage_gap")
    assert proc.returncode == 0, (proc.stderr, body)
    proc, body = _verify(run, three_agents, "completion")
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["gate_status"] == "COMPLETED"


def test_v062_budget_counters_search_dedupe_and_evidence_cap(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, "budget")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(run, 2)
    assert _verify(run, receipt, "activation")[0].returncode == 0

    first = tmp_path / "batch-dedupe"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(
            ["ALPHA-TOKEN", "ALPHA-TOKEN", "BETA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run), "--out", str(first))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["query_count"] == 4
    assert body["submitted_query_count"] == 4
    assert body["executed_query_count"] == 2
    assert body["duplicate_queries_collapsed"] == 2
    assert len(body["queries"]) == 2
    assert (first / "q01" / "query-ledger.json").is_file()
    assert (first / "q02" / "query-ledger.json").is_file()
    assert not (first / "q03").exists()
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"] == {
        "search_rounds": 1, "total_queries": 2,
        "drilldowns": 0, "gated_cli_calls": 1,
        "search_batches": 1, "evidence_verify_calls": 0,
    }

    second = tmp_path / "batch-two"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "GAMMA-TOKEN"]),
        "--summary-only", "--run-dir", str(run), "--out", str(second))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["budget"]["warning"] is True
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"]["search_batches"] == 2
    assert budget["used"]["search_rounds"] == 2

    third = tmp_path / "batch-three"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run), "--out", str(third))
    assert proc.returncode != 0
    assert body["error"]["code"] == "SEARCH_BUDGET_EXHAUSTED"
    assert not third.exists()

    # First evidence-verify invocation is charged even if its input is invalid;
    # the second one must be refused by the short_fast hard cap (1).
    missing = tmp_path / "missing-evidence.json"
    proc, body = cli(
        "evidence-verify", "--input", str(missing),
        "--run-dir", str(run), "--actor", "main")
    assert proc.returncode != 0
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"]["evidence_verify_calls"] == 1
    proc, body = cli(
        "evidence-verify", "--input", str(missing),
        "--run-dir", str(run), "--actor", "main")
    assert proc.returncode != 0
    assert body["error"]["code"] == "SEARCH_BUDGET_EXHAUSTED"


def test_v062_closeout_transitions_active_gate_without_duplicate_verify(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, "c")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(run, 2)
    assert _verify(run, receipt, "activation")[0].returncode == 0
    assert json.loads((run / "research-gate.json").read_text(
        encoding="utf-8"))["status"] == "ACTIVE"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(run / "searches" / "batch-01"))
    assert proc.returncode == 0, (proc.stderr, body)
    report = run / "research-report.md"
    report.write_text(
        "# answer\nALPHA-TOKEN file:one.md:1\n"
        "## source_locator\nfile:one.md:1\n"
        "## evidence\nfile:one.md:1\n"
        "## limitations\nfixture only\n",
        encoding="utf-8")
    # No separate completion verify: closeout must validate the same receipt
    # and perform the transition itself.
    assert not (run / "host-completion.json").exists()
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(corpus), "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["gate"]["status"] == "COMPLETED"
    assert (run / "host-completion.json").is_file()
    assert (run / "delivery-manifest.json").is_file()

    # Skills no longer instruct a duplicate completion verification.
    for name in ("research", "knowledge-search", "technical-investigation"):
        text = (PLUGIN / "skills" / name / "SKILL.md").read_text(
            encoding="utf-8")
        low = text.lower()
        assert "do not duplicate" in low or "do not call a separate" in low
        assert "research-closeout" in low
        assert "CKRS_ENTRY_ROUTE_V1" in text


def test_v062_tampered_brief_lane_contract_cannot_raise_wave_cap(tmp_path):
    proc, boot, run = _bootstrap(tmp_path, "tamper")
    assert proc.returncode == 0, (proc.stderr, boot)
    brief_path = run / "brief.json"
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    contract = brief["outcome_contract"]["orchestration_contract"]
    contract["max_initial_lanes"] = 4
    contract["max_total_lanes"] = 4
    brief_path.write_text(
        json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    receipt = _write_receipt(
        run, 3, name="tampered-contract-receipt.json")
    proc, body = _verify(run, receipt, "activation")
    assert proc.returncode != 0
    assert "ORCHESTRATION_CONTRACT_TAMPERED" in body["errors"]


def test_v062_closeout_rejects_unbound_alternate_brief(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, "alt-brief")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(run, 2)
    assert _verify(run, receipt, "activation")[0].returncode == 0
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(run / "searches" / "batch-alt"))
    assert proc.returncode == 0, (proc.stderr, body)
    report = run / "research-report.md"
    report.write_text(
        "# answer\nALPHA-TOKEN file:one.md:1\n"
        "## source_locator\nfile:one.md:1\n"
        "## evidence\nfile:one.md:1\n"
        "## limitations\nfixture only\n",
        encoding="utf-8")

    alt = json.loads((run / "brief.json").read_text(encoding="utf-8"))
    alt["outcome_contract"]["coverage_obligations"]["audit_thresholds"][
        "min_locators"] = 0
    alt["outcome_contract"]["entry_route"]["reasons"] = ["tampered"]
    (run / "alt-brief.json").write_text(
        json.dumps(alt, ensure_ascii=False, indent=2), encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "alt-brief.json",
        "--source-root", str(corpus), "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert body["error"]["code"] == "BRIEF_FILE_NOT_BOUND"


def test_v062_forged_full_jit_o4_gap_without_integrity_is_rejected(tmp_path):
    proc, boot, run = _bootstrap(tmp_path, "forged-o4", "請研究這個問題",
                                 mode="standard")
    assert proc.returncode == 0, (proc.stderr, boot)
    state_path = run / "jit-state.json"
    for node in ("O0", "O1", "O2", "O3"):
        proc, body = cli(
            "jit-advance", "--state-file", str(state_path),
            "--node", node, "--status", "DONE")
        assert proc.returncode == 0, (node, proc.stderr, body)
    forged = json.loads(state_path.read_text(encoding="utf-8"))
    forged["gap_rounds"] = 1
    forged["gaps"] = ["forged_gap"]
    forged["events"].append({
        "at": "2026-12-19T00:00:00+00:00", "node": "O4",
        "status": "DONE", "note": "", "evidence_refs": [],
        "gaps": ["forged_gap"], "triggered": False,
    })
    # Deliberately do not recompute integrity_sha256, mimicking a direct JSON
    # edit of the state file.
    state_path.write_text(
        json.dumps(forged, ensure_ascii=False, indent=2), encoding="utf-8")
    receipt = _write_receipt(run, 3, name="three-forged-receipt.json")
    proc, body = _verify(run, receipt, "completion")
    assert proc.returncode != 0
    assert "EXTRA_LANES_REQUIRE_RECORDED_GAP" in body["errors"]
    # A later ordinary jit-advance must not launder the tampered state by
    # restamping a valid integrity digest.
    proc, body = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O0", "--status", "READY")
    assert proc.returncode != 0
    assert body["error"]["code"] == "JIT_STATE_TAMPERED"


