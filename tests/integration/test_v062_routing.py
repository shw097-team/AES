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


def test_v062_entry_route_classifier_separates_full_and_atomic(tmp_path):
    prompts = {
        "s2": "聚焦 mix-up 攻擊，綜合 RFC 9700 §4.4.2 至 §4.4.2.2 與 RFC 6749 §3.1.2.3，逐項比較並引用原文。",
        "s3": "一位工程師主張所有 client 都 MUST 內嵌 secret；請判斷真偽、更正並引用 RFC 原文。",
        "s4": "請設計權杖端點的用戶端認證邊界、控制清單與正負面測試，並逐項標示 RFC 規範強度。",
    }
    for name, prompt in prompts.items():
        bpath = tmp_path / f"{name}.json"
        proc, body = cli(
            "brief", "--question", prompt,
            "--scope-json", json.dumps(_scope(), ensure_ascii=False),
            "--out", str(bpath))
        assert proc.returncode == 0, (proc.stderr, body)
        brief = json.loads(bpath.read_text(encoding="utf-8"))
        route = brief["entry_route"]
        assert route["kind"] == "EntryRouteCertificate"
        assert route["rule_version"] == "CKRS_ENTRY_ROUTE_V1"
        assert route["mode"] == "FULL_RESEARCH_GATE", name
        assert len(route["question_sha256"]) == 64
        assert brief["outcome_contract"]["entry_route"] == route
        assert route["reasons"]

    atomic_path = tmp_path / "atomic.json"
    proc, body = cli(
        "brief", "--question", "請查本機 ORBIT-7319 的秘密代號",
        "--scope-json", json.dumps(_scope(), ensure_ascii=False),
        "--out", str(atomic_path))
    assert proc.returncode == 0, (proc.stderr, body)
    atomic_brief = json.loads(atomic_path.read_text(encoding="utf-8"))
    assert atomic_brief["entry_route"]["mode"] == "NON_RESEARCH_ATOMIC"
    assert any("explicit_single_lookup" in r
               for r in atomic_brief["entry_route"]["reasons"])

    # Ambiguous requests default conservatively to the full research gate.
    ambiguous_path = tmp_path / "ambiguous.json"
    proc, body = cli(
        "brief", "--question", "請說明這個項目",
        "--scope-json", json.dumps(_scope(), ensure_ascii=False),
        "--out", str(ambiguous_path))
    assert proc.returncode == 0, (proc.stderr, body)
    ambiguous = json.loads(ambiguous_path.read_text(encoding="utf-8"))
    assert ambiguous["entry_route"]["mode"] == "FULL_RESEARCH_GATE"
    assert "conservative_default_no_atomic_evidence" in ambiguous["entry_route"]["reasons"]

    # Technical investigation/debug wording and CJK enumerations must not be
    # misclassified as an atomic lookup.
    full_only_prompts = [
        "請調查這個後端服務為何逾時",
        "請查這個 bug 的根本原因",
        "請定位這個效能問題",
        "請查找並定位這個問題",
        "請定位並查找這個問題",
        "一、查 A 定義；二、查 B 定義",
        "第一、查找 A 定義；第二、查找 B 定義",
        "（一）查找 A 定義；（二）查找 B 定義",
        "Please debug why the service fails and identify the root cause",
        "Please find the cause of the crash",
    ]
    for index, prompt in enumerate(full_only_prompts):
        path = tmp_path / f"full-only-{index}.json"
        proc, body = cli(
            "brief", "--question", prompt,
            "--scope-json", json.dumps(_scope(), ensure_ascii=False),
            "--out", str(path))
        assert proc.returncode == 0, (prompt, proc.stderr, body)
        route = json.loads(path.read_text(encoding="utf-8"))["entry_route"]
        assert route["mode"] == "FULL_RESEARCH_GATE", (prompt, route)


def test_v062_bootstrap_forces_full_route_and_closeout_rejects_atomic(tmp_path):
    # A manually-atomic-looking question still becomes full when bootstrap is
    # explicitly invoked; the original classification is preserved honestly.
    proc, boot, run = _bootstrap(
        tmp_path, "atomic-bootstrap", "請查本機 ORBIT-7319 的秘密代號")
    assert proc.returncode == 0, (proc.stderr, boot)
    brief = json.loads((run / "brief.json").read_text(encoding="utf-8"))
    route = brief["entry_route"]
    assert route["mode"] == "FULL_RESEARCH_GATE"
    assert route.get("forced_by_bootstrap") is True
    assert route.get("classified_mode") == "NON_RESEARCH_ATOMIC"
    assert boot["entry_route_mode"] == "FULL_RESEARCH_GATE"

    # A tampered brief that downgrades its route cannot close out.
    brief["entry_route"]["mode"] = "NON_RESEARCH_ATOMIC"
    brief["outcome_contract"]["entry_route"]["mode"] = "NON_RESEARCH_ATOMIC"
    (run / "brief.json").write_text(
        json.dumps(brief, ensure_ascii=False, indent=2), encoding="utf-8")
    report = run / "research-report.md"
    report.write_text("# answer\nfile:one.md:1\n", encoding="utf-8")
    proc, body = cli(
        "research-closeout", "--run-dir", str(run),
        "--report", "research-report.md", "--brief-file", "brief.json",
        "--receipt-file", "native-receipt.json", "--local-test-env-only")
    assert proc.returncode != 0
    assert "FULL_RESEARCH_ROUTE_REQUIRED" in body["errors"]

    # Minimal/hand-authored certificates missing required fields and missing
    # top-level/contract equality are rejected.
    for label, mutate in (
        ("minimal", lambda b: (
            b["entry_route"].clear(),
            b["entry_route"].update({
                "kind": "EntryRouteCertificate",
                "mode": "FULL_RESEARCH_GATE",
                "question_sha256": b["entry_route"].get("question_sha256")
                or b["outcome_contract"]["entry_route"].get("question_sha256"),
            }),
            b["outcome_contract"]["entry_route"].clear(),
            b["outcome_contract"]["entry_route"].update(b["entry_route"]),
        )),
        ("missing-top", lambda b: b.pop("entry_route", None)),
    ):
        proc, boot2, run2 = _bootstrap(tmp_path, f"route-{label}")
        assert proc.returncode == 0, (proc.stderr, boot2)
        b = json.loads((run2 / "brief.json").read_text(encoding="utf-8"))
        mutate(b)
        (run2 / "brief.json").write_text(
            json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
        proc, body = cli(
            "research-closeout", "--run-dir", str(run2),
            "--report", "research-report.md", "--brief-file", "brief.json",
            "--receipt-file", "native-receipt.json",
            "--local-test-env-only")
        assert proc.returncode != 0, label
        assert "FULL_RESEARCH_ROUTE_REQUIRED" in body["errors"], label


def test_v062_skills_include_route_precedence_and_thin_budget_terms():
    for name in ("research", "knowledge-search", "technical-investigation"):
        text = (PLUGIN / "skills" / name / "SKILL.md").read_text(
            encoding="utf-8")
        assert "CKRS_ENTRY_ROUTE_V1" in text
        assert "FULL_RESEARCH_GATE" in text
        assert "NON_RESEARCH_ATOMIC" in text
        assert "search_batches" in text
        assert "evidence_verify_calls" in text
