from __future__ import annotations

import concurrent.futures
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


def cli(*args: str, timeout: float = 60):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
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


def _write_registry(tmp_path: Path, corpus: Path) -> Path:
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "scope_id": "v061-budget-scope",
        "allowed_base": str(tmp_path),
        "roots": [{
            "root_id": "corpus", "family": "knowledge", "owner": "fixture",
            "scope": "corpus", "enabled": True, "authorized": True,
            "evidence_ref": "test", "path": corpus.name, "kind": "directory",
        }],
    }), encoding="utf-8")
    return registry


def _corpus(tmp_path: Path) -> tuple[Path, Path]:
    corpus = tmp_path / "corpus"
    corpus.mkdir(exist_ok=True)
    (corpus / "one.md").write_text(
        "ALPHA-TOKEN line one\nBETA-TOKEN line two\n", encoding="utf-8")
    return corpus, _write_registry(tmp_path, corpus)


def _probe_file(tmp_path: Path, tools=None, name: str = "capabilities.json") -> Path:
    path = tmp_path / name
    proc, body = cli(
        "host-activation-probe",
        "--tools-json", json.dumps(tools if tools is not None else ALL_TOOLS),
        "--out", str(path))
    return path


def _bootstrap(tmp_path: Path, name: str = "run",
               question: str = "請研究這個問題",
               with_capabilities: bool = True,
               capability_path: Path | None = None):
    run = tmp_path / name
    args = [
        "research-bootstrap", "--question", question,
        "--scope-json", json.dumps(_scope("v061-scope"), ensure_ascii=False),
        "--out", str(run),
    ]
    if with_capabilities:
        cap = capability_path or _probe_file(tmp_path)
        args.extend(["--capabilities-file", str(cap)])
    proc, body = cli(*args)
    return proc, body, run


def _bound_receipt(run: Path) -> dict:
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
            {"agent_id": "agent-1", "role": "evidence", "read_only": True,
             "canonical_writer": False, "status": "completed"},
            {"agent_id": "agent-2", "role": "counterevidence", "read_only": True,
             "canonical_writer": False, "status": "completed"},
        ],
        "main": {"canonical_writer": True},
        "canonical_parallel_writers": 0,
    }


def _write_receipt(tmp_path: Path, run: Path, name: str = "native-receipt.json") -> Path:
    path = run / name
    path.write_text(json.dumps(_bound_receipt(run)), encoding="utf-8")
    return path


def _activate(run: Path, receipt: Path):
    return cli(
        "host-receipt-verify", "--phase", "activation",
        "--receipt-file", str(receipt), "--run-dir", str(run),
        "--min-lanes", "2", "--local-test-env-only")


def _complete(run: Path, receipt: Path):
    return cli(
        "host-receipt-verify", "--phase", "completion",
        "--receipt-file", str(receipt), "--run-dir", str(run),
        "--min-lanes", "2", "--local-test-env-only")


def _gate(run: Path) -> dict:
    return json.loads((run / "research-gate.json").read_text(encoding="utf-8"))


def test_v061_three_skills_share_gate_and_atomic_boundary():
    marker = "CKRS_NATIVE_ORCHESTRATION_GATE_V1"
    for name in ("research", "knowledge-search", "technical-investigation"):
        text = (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert marker in text, name
        assert "host-activation-probe" in text, name
        assert "NON_RESEARCH_ATOMIC" in text, name
        assert "Native Orchestration" in text or "Native Orchestration Gate" in text
    cfg = json.loads(
        (PLUGIN / "config" / "ckrs" / "source-config.example.json").read_text(
            encoding="utf-8"))
    assert cfg["research"]["native_orchestration"]["required"] is True
    assert cfg["research"]["native_orchestration"]["non_research_atomic_allowed"] is True
    version = cli("version")[1]
    assert version["version"] == "0.6.2"
    assert version["release_class"] == "candidate_release"
    assert version["foundation_level"] == (
        "CANDIDATE_THIN_ORCHESTRATION_MICROREFACTOR")


def test_v061_host_activation_probe_and_blocked_bootstrap(tmp_path):
    full = tmp_path / "full.json"
    proc, body = cli(
        "host-activation-probe", "--tools-json", json.dumps(ALL_TOOLS),
        "--out", str(full))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["status"] == "AVAILABLE"
    assert body["missing"] == []
    assert body["plan_available"] is True
    assert body["spawn_available"] is True
    assert body["host_authenticity_verified"] is False
    assert full.is_file()

    portable = tmp_path / "portable.json"
    proc, body = cli(
        "host-activation-probe",
        "--tools-json", json.dumps(
            [t for t in ALL_TOOLS if "plan" not in t.lower()]),
        "--out", str(portable))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["plan_available"] is False
    assert body["plan_mode"] == "portable_execplan_fallback"

    blocked = tmp_path / "blocked.json"
    proc, body = cli(
        "host-activation-probe",
        "--tools-json", json.dumps(
            [t for t in ALL_TOOLS if "spawn" not in t.lower()]),
        "--out", str(blocked))
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["status"] == "BLOCKED_HOST_CAPABILITY"
    assert any("spawn" in item for item in body["missing"])
    assert blocked.is_file()

    proc, body, run = _bootstrap(
        tmp_path, name="blocked-run", capability_path=blocked)
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["status"] == "BLOCKED_HOST_CAPABILITY"
    assert not (run / "jit-state.json").exists()
    assert not (run / "lane-1.md").exists()
    assert not (run / "research-gate.json").exists()


def test_v061_gate_lifecycle_retrieval_roles_and_stale_binding(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="lifecycle")
    assert proc.returncode == 0, (proc.stderr, boot)
    assert boot["gate_status"] == "PENDING_HOST_ACTIVATION"
    gate = _gate(run)
    assert gate["kind"] == "ResearchGate"
    assert gate["status"] == "PENDING_HOST_ACTIVATION"
    assert "brief.json" in gate["run_binding"]["files"]
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["kind"] == "ToolBudgetLedger"
    assert budget["limits"]["total_queries"] > 0

    # Research retrieval is denied before activation and cannot leave output.
    before = tmp_path / "search-before.json"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run), "--out", str(before))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    assert not before.exists()

    receipt = _write_receipt(tmp_path, run)
    proc, body = _activate(run, receipt)
    assert proc.returncode == 0, (proc.stderr, body)
    assert _gate(run)["status"] == "ACTIVE"
    assert (run / "host-activation.json").is_file()
    assert not (run / "host-completion.json").exists()

    out = tmp_path / "batch-lane"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--actor", "lane:agent-1", "--out", str(out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["budget"]["enforced"] is True
    assert out.is_dir()

    # Lane cannot run canonical/final commands.
    proc, body = cli(
        "manifest-build", "--run-dir", str(run),
        "--out", str(run / "lane-manifest.json"),
        "--actor", "lane:agent-1")
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_ROLE_FORBIDDEN"
    assert not (run / "lane-manifest.json").exists()

    # Pending JIT control is allowed for Main; lane is forbidden.
    updates = json.dumps([{"node": "O0", "status": "DONE"}])
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(run / "jit-state.json"),
        "--updates-json", updates)
    assert proc.returncode == 0, (proc.stderr, body)
    proc, body = cli(
        "jit-advance-batch", "--state-file", str(run / "jit-state.json"),
        "--updates-json", updates, "--actor", "lane:agent-1")
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_ROLE_FORBIDDEN"

    # Tampered run artifacts make the gate stale before completion.
    lane = run / "lane-1.md"
    lane.write_text(lane.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    proc, body = _complete(run, receipt)
    assert proc.returncode != 0
    assert "ACTIVATION_STALE" in body["errors"]
    # A stale gate cannot be used by gated retrieval.
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run), "--actor", "main",
        "--out", str(tmp_path / "stale-search"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_STALE"


def test_v061_completion_gate_and_budget_soft_hard_dedupe(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="budget")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(tmp_path, run)
    assert _activate(run, receipt)[0].returncode == 0

    # Duplicate query strings in one batch are charged once.
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(
            ["ALPHA-TOKEN", "ALPHA-TOKEN", "BETA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(tmp_path / "batch-1"))
    assert proc.returncode == 0, (proc.stderr, body)
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"] == {
        "search_rounds": 1, "total_queries": 2,
        "drilldowns": 0, "gated_cli_calls": 1,
        "search_batches": 1, "evidence_verify_calls": 0,
    }
    assert body["budget"]["warning"] is False

    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(tmp_path / "batch-2"))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["budget"]["warning"] is True
    assert "SEARCH_BUDGET_SOFT_LIMIT" in body["budget"]["warnings"]

    # Third round exceeds short_fast hard limit: no receipt/ledger is left.
    exceeded = tmp_path / "batch-3"
    budget_before = (run / "tool-budget.json").read_bytes()
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run), "--out", str(exceeded))
    assert proc.returncode != 0
    assert body["error"]["code"] == "SEARCH_BUDGET_EXHAUSTED"
    assert not exceeded.exists()
    assert (run / "tool-budget.json").read_bytes() == budget_before
    budget2 = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget2["used"]["search_rounds"] == 2
    assert budget2["used"]["total_queries"] == 4

    proc, body = _complete(run, receipt)
    assert proc.returncode == 0, (proc.stderr, body)
    assert _gate(run)["status"] == "COMPLETED"
    assert (run / "host-completion.json").is_file()

    # Completed runs cannot be reopened or used for new research effects.
    proc, body = _activate(run, receipt)
    assert proc.returncode != 0
    assert body["status"] == "ACTIVATION_REQUIRED"
    assert _gate(run)["status"] == "COMPLETED"
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run), "--actor", "main",
        "--out", str(tmp_path / "after-completion"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    assert not (tmp_path / "after-completion").exists()
    # Downgrading a COMPLETED gate back to ACTIVE is detected as tampering.
    gate_path = run / "research-gate.json"
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    gate["status"] = "ACTIVE"
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run), "--actor", "main",
        "--out", str(tmp_path / "downgraded-search"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_STALE"


def test_v061_budget_lock_is_atomic_under_concurrency(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="concurrent")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(tmp_path, run)
    assert _activate(run, receipt)[0].returncode == 0
    # standard-ish provenance not needed; short_fast has total_queries=6.
    def one(i: int):
        return cli(
            "search-batch", "--registry", str(registry),
            "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
            "--summary-only", "--run-dir", str(run),
            "--out", str(tmp_path / f"concurrent-{i}"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(one, (1, 2)))
    assert all(p.returncode == 0 for p, _ in results), results
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"]["total_queries"] == 4
    assert budget["used"]["gated_cli_calls"] == 2
    assert budget["used"]["search_rounds"] == 2


def test_v061_gated_engineering_research_and_search_before_activation(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="eng")
    assert proc.returncode == 0, (proc.stderr, boot)
    project = tmp_path / "project"
    project.mkdir()
    (project / "README.md").write_text("Alpha design\n", encoding="utf-8")
    eng_input = tmp_path / "eng.json"
    eng_input.write_text(json.dumps({
        "project_path": str(project),
        "question": "Alpha design selection",
        "options": [{"name": "Alpha"}, {"name": "Beta"}],
    }), encoding="utf-8")
    eng_out = tmp_path / "eng-out"
    proc, body = cli(
        "engineering-research", "--input", str(eng_input),
        "--run-dir", str(run), "--actor", "lane:agent-1",
        "--out", str(eng_out))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    assert not eng_out.exists()

    receipt = _write_receipt(tmp_path, run)
    assert _activate(run, receipt)[0].returncode == 0
    proc, body = cli(
        "engineering-research", "--input", str(eng_input),
        "--run-dir", str(run), "--actor", "lane:agent-1",
        "--out", str(eng_out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["result"]["kind"] == "EngineeringResearch"
    assert body["budget"]["enforced"] is True

    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run), "--actor", "main",
        "--out", str(tmp_path / "single-search"))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["budget"]["enforced"] is True
    budget = json.loads((run / "tool-budget.json").read_text(encoding="utf-8"))
    assert budget["used"]["gated_cli_calls"] == 2


def test_v061_closeout_requires_gate_and_manifest_stays_stable(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="closeout")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(tmp_path, run)
    assert _activate(run, receipt)[0].returncode == 0
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--run-dir", str(run),
        "--out", str(run / "searches" / "batch-01"))
    assert proc.returncode == 0, (proc.stderr, body)
    assert _complete(run, receipt)[0].returncode == 0
    report = run / "research-report.md"
    report.write_text(
        "# answer ALPHA-TOKEN\nfile:one.md:1\n"
        "## source_locator\nfile:one.md:1\n"
        "## evidence\nfile:one.md:1\n"
        "## limitations\nfixture only\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(corpus),
        "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["ok"] is True
    assert body["gate"]["status"] == "COMPLETED"
    assert (run / "host-activation.json").is_file()
    assert (run / "host-completion.json").is_file()
    proc, verify = cli(
        "manifest-verify", "--manifest", str(run / "delivery-manifest.json"),
        "--run-dir", str(run))
    assert proc.returncode == 0, verify
    assert verify["errors"] == []

    # Tampered activation gate blocks closeout even with a valid receipt.
    gate_path = run / "research-gate.json"
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    gate["run_binding"]["files"]["brief.json"] = "0" * 64
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(corpus),
        "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert "ACTIVATION_STALE" in body["errors"]


def test_v061_raw_batch_requires_atomic_flag_and_lifecycle_is_main_only(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, run = _bootstrap(tmp_path, name="roles")
    assert proc.returncode == 0, (proc.stderr, boot)
    raw_out = tmp_path / "raw-batch"
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--out", str(raw_out))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ORCHESTRATION_REQUIRED"
    assert not raw_out.exists()
    proc, body = cli(
        "search-batch", "--registry", str(registry),
        "--queries-json", json.dumps(["ALPHA-TOKEN", "BETA-TOKEN"]),
        "--summary-only", "--non-research-atomic", "--out", str(raw_out))
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["treatment_class"] == "NON_RESEARCH_ATOMIC"

    project = tmp_path / "eng-project"
    project.mkdir()
    (project / "README.md").write_text("Alpha design\n", encoding="utf-8")
    eng_input = tmp_path / "eng.json"
    eng_input.write_text(json.dumps({
        "project_path": str(project), "question": "Alpha",
        "options": [{"name": "Alpha"}],
    }), encoding="utf-8")
    proc, body = cli("engineering-research", "--input", str(eng_input))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ORCHESTRATION_REQUIRED"
    proc, body = cli(
        "engineering-research", "--input", str(eng_input),
        "--non-research-atomic")
    assert proc.returncode == 0, (proc.stderr, body)
    assert body["treatment_class"] == "NON_RESEARCH_ATOMIC"

    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--actor", "lane:agent-1")
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_ROLE_FORBIDDEN"
    proc, body = cli(
        "web-fetch", "--url", "https://disallowed.invalid/",
        "--run-dir", str(run), "--actor", "main")
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    receipt = _write_receipt(tmp_path, run)
    proc, body = cli(
        "host-receipt-verify", "--phase", "activation",
        "--receipt-file", str(receipt), "--run-dir", str(run),
        "--actor", "lane:agent-1", "--local-test-env-only")
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_ROLE_FORBIDDEN"


def test_v061_blocked_bootstrap_retry_and_deleted_or_tampered_gate(tmp_path):
    blocked_cap = tmp_path / "blocked-cap.json"
    proc, body = cli(
        "host-activation-probe",
        "--tools-json", json.dumps(
            [t for t in ALL_TOOLS if "spawn" not in t.lower()]),
        "--out", str(blocked_cap))
    assert proc.returncode != 0
    proc, blocked, run = _bootstrap(
        tmp_path, name="retry", capability_path=blocked_cap)
    assert proc.returncode != 0
    assert not (run / "brief.json").exists()
    # Same run-dir can be retried once the capability is available.
    proc, ok, _ = _bootstrap(tmp_path, name="retry")
    assert proc.returncode == 0, (proc.stderr, ok)

    # Omitting the capability probe for a READY scope is fail-closed.
    proc, no_cap, run_nocap = _bootstrap(
        tmp_path, name="no-cap", with_capabilities=False)
    assert proc.returncode != 0
    assert no_cap["status"] == "BLOCKED_HOST_CAPABILITY"
    assert not (run_nocap / "brief.json").exists()

    # Editing plaintext gate status to ACTIVE cannot bypass activation.
    tampered_run = tmp_path / "tampered"
    proc, boot, run2 = _bootstrap(tmp_path, name="tampered")
    assert proc.returncode == 0, (proc.stderr, boot)
    gate_path = run2 / "research-gate.json"
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    gate["status"] = "ACTIVE"
    gate_path.write_text(json.dumps(gate), encoding="utf-8")
    corpus, registry = _corpus(tmp_path)
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run2), "--actor", "main",
        "--out", str(tmp_path / "tampered-search"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_STALE"

    # Deleting the gate from a bootstrapped run cannot downgrade it to legacy.
    deleted_run = tmp_path / "deleted-gate"
    proc, boot, run3 = _bootstrap(tmp_path, name="deleted-gate")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(tmp_path, run3)
    assert _activate(run3, receipt)[0].returncode == 0
    (run3 / "research-gate.json").unlink()
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run3), "--actor", "main",
        "--out", str(tmp_path / "deleted-search"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    assert not (tmp_path / "deleted-search").exists()
    proc, body = _complete(run3, receipt)
    assert proc.returncode != 0
    assert body["status"] == "ACTIVATION_REQUIRED"
    (run3 / "bootstrap-receipt.json").unlink()
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-TOKEN",
        "--summary-only", "--run-dir", str(run3), "--actor", "main",
        "--out", str(tmp_path / "deleted-both-search"))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"


def test_v061_closeout_failure_keeps_gate_active_and_duplicate_flags_use_last(tmp_path):
    corpus, registry = _corpus(tmp_path)
    proc, boot, active_run = _bootstrap(tmp_path, name="active")
    assert proc.returncode == 0, (proc.stderr, boot)
    receipt = _write_receipt(tmp_path, active_run)
    assert _activate(active_run, receipt)[0].returncode == 0
    report = active_run / "research-report.md"
    report.write_text(
        "# answer\nfile:one.md:1\n## source_locator\nfile:one.md:1\n"
        "## evidence\nfile:one.md:1\n## limitations\nfixture\n",
        encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(active_run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--source-root", str(corpus), "--receipt-file", "native-receipt.json",
        "--local-test-env-only")
    assert proc.returncode != 0
    assert "NO_QUERY_LEDGER" in body["errors"]
    # Failed closeout must not prematurely complete the gate.
    assert _gate(active_run)["status"] == "ACTIVE"
    assert not (active_run / "host-completion.json").exists()

    proc, boot2, pending_run = _bootstrap(tmp_path, name="pending")
    assert proc.returncode == 0, (proc.stderr, boot2)
    lane_manifest = pending_run / "duplicate-flag-manifest.json"
    proc, body = cli(
        "manifest-build",
        "--run-dir", str(active_run),
        "--run-dir", str(pending_run),
        "--out", str(lane_manifest))
    assert proc.returncode != 0
    assert body["error"]["code"] == "ACTIVATION_REQUIRED"
    assert not lane_manifest.exists()
    abbreviated = pending_run / "abbreviated-manifest.json"
    proc, body = cli(
        "manifest-build", "--run-d", str(pending_run),
        "--out", str(abbreviated))
    assert proc.returncode != 0
    assert body["error"]["code"] == "BAD_ARGUMENTS"
    assert not abbreviated.exists()
