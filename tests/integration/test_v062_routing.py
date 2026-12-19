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
        "Find the pros and cons of SQLite versus PostgreSQL.",
        "Search both files and tell me how they differ.",
        "Find A. Find B.",
        "查找 README.md 和 plugin.json 的位置",
        "查找 auth.py 及 config.py 的定義",
        "Please lookup README.md and LICENSE-PENDING.md",
        "Find README.md. Summarize it.",
        "Search README.md and summarize its claims.",
        "Find a comparison of SQLite and PostgreSQL.",
        "Find which of SQLite and PostgreSQL is better.",
        "Find ORBIT-7319 and ORBIT-7320.",
        "查找 ORBIT-7319 和 ORBIT-7320 的代號",
        "Find README.md and config.ini",
        "Find config.ini and settings.ini",
        "Find Dockerfile and Makefile",
        "Find README.md and tell me its purpose",
        "Find A and tell me B",
        "Find README.md and explain its purpose",
        "查找 README.md；並告訴我內容重點",
        "Find which database is faster, SQLite or PostgreSQL",
        "Find contrast between SQLite and PostgreSQL",
        "Find whether SQLite or PostgreSQL is better",
        "Find README.md, Dockerfile",
        "Find Dockerfile, Makefile",
        "查找 README.md，Dockerfile 的位置",
        "Find README.md, tell me its purpose",
        "Find README.md: tell me its purpose",
        "查找 README.md，告訴我內容",
        "Find which database is more secure, SQLite or PostgreSQL",
        "Find whether SQLite or PostgreSQL is more reliable",
        "Find pros/cons of SQLite or PostgreSQL",
        "Find dag.tsv or TASKS.tsv",
        "Find dag.tsv plus TASKS.tsv",
        "查找 dag.tsv 或 TASKS.tsv 的位置",
        "Find whether SQLite is safer than PostgreSQL",
        "Find which database is safer SQLite or PostgreSQL",
        "Find whether SQLite or PostgreSQL is cheaper",
        "Find if Redis is worse than Memcached",
        "Find whether config.json is safer than environment",
        "Find if config.json is worse than yaml",
        "Find if README.md is preferable to notice",
        "查找 config.json 是否比 yaml 更安全",
        "查找 README.md、.gitattributes 的位置",
        "Find README.md、.gitattributes",
        "Find README.md / .gitattributes",
        "Find README.md | .gitattributes",
        "Find README.md. Check line 5.",
        "Find README.md. Review it.",
        "Find README.md。再檢查第5行",
        "Find README.md\nRead it.",
        "Find if config.json is more robust than yaml",
        "Find if config.json is newer than yaml",
        "查找 config.json 是否更穩健",
        "Find README.md、releases/ckrs-0.6.1-skills-plugin.zip",
        "Find README.md. Open it.",
        "Find README.md. Use it to answer.",
        "Find README.md. Look at line 5.",
        "Find README.md, open it",
        "Find README.md, use it to answer",
        "Find README.md, look at line 5",
        "Find dag.tsv/TASKS.tsv",
        "Find README.md/TASKS.tsv",
        "查找 README.md以及TASKS.tsv",
        "Find README.md和TASKS.tsv",
        "Find README.md或TASKS.tsv",
        "Find README.md或.env",
        "Find README.md以及.env",
        "Find README.md和.env",
        "Find README.md以及sub/TASKS.tsv",
        "Find README.md并TASKS.tsv",
        "Find README.md与TASKS.tsv",
        "Find README.md并且TASKS.tsv",
        "Find README.md. Please check it",
        "Find README.md\nValidate the result",
        "Find README.md. Double-check the result",
        "Find README.md, please check it",
        "Find README.md, validate it",
        "查找 README.md。請檢查內容",
        "查找 README.md：檢查內容",
        "查找 README.md 然後檢查內容",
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

    # A genuinely explicit single-locator lookup remains atomic.
    single_path = tmp_path / "single-lookup.json"
    proc, body = cli(
        "brief", "--question", "Find ORBIT-7319 in README.md",
        "--scope-json", json.dumps(_scope(), ensure_ascii=False),
        "--out", str(single_path))
    assert proc.returncode == 0, (proc.stderr, body)
    single = json.loads(single_path.read_text(encoding="utf-8"))
    assert single["entry_route"]["mode"] == "NON_RESEARCH_ATOMIC"

    for prompt in (
        "Find ORBIT-7319 in README.md (e.g. section 1)",
        "Find VS Code settings in settings.json",
        "Find README.md in U.S. docs",
        "Find README.md etc. in section 2",
        "Find VS-Code settings in settings.json",
        "Find README.md at 10:30",
        "Find README.md (see: line 2)",
        "Find README.md, line 5",
        "Find README.md in C++ project",
        "Find README.md for A & B",
        "Find config.json, line 5",
        "Find README.md; line 5",
        "Find README.md 更新",
        "查找 README.md 的更新",
        "Find whether README.md mentions TLS",
        "Find README.md in U.S. docs",
    ):
        p = tmp_path / f"single-{abs(hash(prompt))}.json"
        proc, body = cli(
            "brief", "--question", prompt,
            "--scope-json", json.dumps(_scope(), ensure_ascii=False),
            "--out", str(p))
        assert proc.returncode == 0, (prompt, proc.stderr, body)
        route = json.loads(p.read_text(encoding="utf-8"))["entry_route"]
        assert route["mode"] == "NON_RESEARCH_ATOMIC", (prompt, route)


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


def test_v062_forced_route_requires_bound_bootstrap_receipt(tmp_path):
    proc, boot, run = _bootstrap(
        tmp_path, "forced-binding", "請查本機 ORBIT-7319 的秘密代號")
    assert proc.returncode == 0, (proc.stderr, boot)
    brief = json.loads((run / "brief.json").read_text(encoding="utf-8"))
    assert brief["entry_route"].get("forced_by_bootstrap") is True
    report = run / "research-report.md"
    report.write_text("# answer\nfixture\n", encoding="utf-8")

    receipt_path = run / "bootstrap-receipt.json"
    original = json.loads(receipt_path.read_text(encoding="utf-8"))
    for label, mutate in (
        ("missing", lambda r: receipt_path.unlink()),
        ("tampered-mode", lambda r: (
            r.__setitem__("entry_route_mode", "NON_RESEARCH_ATOMIC"),
            receipt_path.write_text(
                json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8"),
        )),
    ):
        if label == "tampered-mode":
            receipt_path.write_text(
                json.dumps(original, ensure_ascii=False, indent=2),
                encoding="utf-8")
        mutate(dict(original))
        proc, body = cli(
            "research-closeout", "--run-dir", str(run),
            "--report", "research-report.md", "--brief-file", "brief.json",
            "--receipt-file", "missing-receipt.json",
            "--local-test-env-only")
        assert proc.returncode != 0, label
        assert "FULL_RESEARCH_ROUTE_REQUIRED" in body["errors"], (label, body)
        if label == "missing":
            receipt_path.write_text(
                json.dumps(original, ensure_ascii=False, indent=2),
                encoding="utf-8")
