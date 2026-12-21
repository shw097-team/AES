from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugin-dist" / "ckrs"
CLI = PLUGIN / "scripts" / "ckrs.py"
FIXTURES = PLUGIN / "tests" / "fixtures" / "bootstrap-research"


def run_cli(*args: str, cwd: Path = ROOT):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(cwd), capture_output=True, text=True, timeout=30,
        check=False,
    )
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def test_single_portable_manifest_and_marketplace():
    plugin = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    assert plugin["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert plugin["name"] == "ckrs"
    assert re.fullmatch(r"\d+\.\d+\.\d+", plugin["version"])
    assert plugin["version"] == "0.5.1"
    assert (PLUGIN / "plugin.json").is_file()
    assert not (PLUGIN / ".codex-plugin" / "plugin.json").exists()

    market = json.loads(
        (ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
    assert market["name"] == "ckrs-local"
    entries = market["plugins"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["name"] == "ckrs"
    assert entry["source"] == {"source": "local", "path": "./plugin-dist/ckrs"}
    assert entry["policy"]["installation"] == "AVAILABLE"
    assert entry["policy"]["authentication"] == "ON_INSTALL"


def test_three_own_skills_with_traditional_chinese_triggers():
    expected = {
        "research": ("研究", "深度研究", "比較"),
        "knowledge-search": ("查附件", "知識檢索", "原始定位"),
        "technical-investigation": ("技術調查", "根因分析", "RCA"),
    }
    skill_dirs = sorted(p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md"))
    assert skill_dirs == sorted(expected)
    for name, triggers in expected.items():
        text = (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith("---\n")
        match = re.match(r"---\n(.*?)\n---\n", text, re.S)
        assert match
        front = match.group(1)
        assert re.search(rf"^name:\s*{re.escape(name)}\s*$", front, re.M)
        assert re.search(r"^description:\s*\S", front, re.M)
        for trigger in triggers:
            assert trigger in front
        assert "source" in text.lower() or "來源" in text


def test_config_and_dependency_inventory_are_honest():
    source_cfg = json.loads(
        (ROOT / "config" / "ckrs" / "source-config.example.json").read_text(
            encoding="utf-8"))
    assert source_cfg["schema_version"] == 1
    web = source_cfg["web"]
    assert web["method"] == "GET"
    assert web["credentials_allowed"] is False
    assert web["write_allowed"] is False
    assert web["max_response_bytes"] == 262144
    assert web["timeout_seconds"] == 30
    assert source_cfg["deployment"]["global_hooks"] is False

    deps = json.loads(
        (ROOT / "config" / "ckrs" / "dependencies.json").read_text(encoding="utf-8"))
    rows = deps["dependencies"]
    assert rows
    for row in rows:
        for key in ("role", "name", "version", "license", "wiring", "fallback", "state"):
            assert key in row
    assert deps["runtime_dependency_on_pa_ases"] is False
    assert any(r["name"] == "ripgrep" for r in rows)


def test_repo_guidance_and_no_private_material():
    assert (ROOT / "AGENTS.md").is_file()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "CKRS" in readme
    assert "plugin-dist/ckrs" in readme
    assert "PA-ASES" in agents  # explicit runtime-independence boundary
    skip_parts = {"tests", "__pycache__", ".pytest_cache", ".git"}
    for path in PLUGIN.rglob("*"):
        rel = path.relative_to(PLUGIN)
        if not path.is_file() or any(part in skip_parts for part in rel.parts):
            continue
        if path.suffix.lower() in {".pyc", ".pyo"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert "GITHUB-REPO_SHW097" not in text
        assert "PA-ASES_PRIVATE" not in text
        assert "API KEY" not in text


def test_cli_version_is_real_entrypoint():
    proc, body = run_cli("version")
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    assert body["name"] == "ckrs"
    assert body["version"] == "0.5.1"
    assert body["release_class"] == "formal_release"
    assert body["foundation_level"] == "PRIMARY_RELEASED_OUTCOME_DRIVEN_CLOSURE"
    assert len(body["plugin_tree_sha256"]) == 64
    assert body["plugin_identity"]["tree_sha256"] == body["plugin_tree_sha256"]
    assert body["plugin_root"] == str(PLUGIN.resolve())
    assert body["entries"] == [
        "research", "knowledge-search", "technical-investigation"]
    assert body["runtime_dependency_on_pa_ases"] is False


def test_traditional_chinese_brief_simple_and_complex():
    scope = {
        "scope_id": "zh-fixture",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }
    proc, simple = run_cli(
        "brief", "--question", "請查本機 ORBIT-7319 的秘密代號",
        "--scope-json", json.dumps(scope, ensure_ascii=False))
    assert proc.returncode == 0
    assert simple["ok"] is True
    assert simple["brief"]["language"] == "zh-Hant"
    assert simple["brief"]["scope"]["scope_id"] == "zh-fixture"
    assert simple["brief"]["depth"] == "single_line"
    assert simple["brief"]["status"] == "READY_FOR_RESEARCH"

    complex_q = (
        "請深入研究並比較兩個版本差異，評估多來源證據、反證與架構選型，"
        "提出 RCA 根因假設與實驗設計，必要時分工查核。"
    )
    proc, complex_b = run_cli(
        "brief", "--question", complex_q,
        "--scope-json", json.dumps(scope, ensure_ascii=False))
    assert proc.returncode == 0
    brief = complex_b["brief"]
    assert brief["depth"] == "multi_lane"
    assert len(brief["subquestions"]) >= 2
    assert len(brief["completion_criteria"]) >= 2
    assert brief["budget"]["categories"].keys() >= {
        "wall", "token", "cost", "retry", "subagent", "experiment"}


def test_brief_modes_deliverable_manifest_and_budget_projection():
    scope = {
        "scope_id": "mode-fixture",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }
    proc, quick = run_cli(
        "brief", "--question", "請查一個代號", "--mode", "quick",
        "--scope-json", json.dumps(scope, ensure_ascii=False))
    assert proc.returncode == 0, proc.stderr
    qb = quick["brief"]
    assert qb["research_mode"] == "quick"
    assert qb["deliverable_manifest"]["required_files"] == ["answer.md"]
    assert qb["budget_enforcement"] == "ADVISORY"
    assert qb["budget_is_enforced"] is False
    assert qb["budget"]["projection_only"] is True
    assert qb["budget_projection"]["is_advisory"] is True
    assert qb["budget_projection"]["is_enforced"] is False
    assert all(c["used"] is None and c["state"] == "PROJECTED_NOT_ENFORCED"
               for c in qb["budget"]["categories"].values())

    proc, full = run_cli(
        "brief", "--question", "請整理完整研究包", "--mode", "exhaustive",
        "--scope-json", json.dumps(scope, ensure_ascii=False))
    assert proc.returncode == 0, proc.stderr
    fb = full["brief"]
    assert fb["research_mode"] == "exhaustive"
    manifest = fb["deliverable_manifest"]
    assert manifest["evidence_ledger"] is True
    assert manifest["coverage_matrix"] is True
    assert manifest["reverse_audit"] is True
    assert "evidence-ledger.md" in manifest["required_files"]
    assert fb["output"] == ["report", "evidence", "counterevidence", "limitations"]
    assert any("reverse audit" in c for c in fb["completion_criteria"])


def test_simple_research_prompt_defaults_to_adaptive_outcome_contract():
    scope = {
        "scope_id": "default-mode",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }
    proc, body = run_cli(
        "brief", "--question", "請研究這個問題",
        "--scope-json", json.dumps(scope, ensure_ascii=False))
    assert proc.returncode == 0, proc.stderr
    brief = body["brief"]
    assert brief["research_mode"] == "adaptive"
    assert brief["default_mode"] == "adaptive"
    assert brief["deliverable_manifest"]["required_files"] == ["research-report.md"]
    assert brief["deliverable_manifest"]["reverse_audit"] is False
    assert brief["deliverable_manifest"]["lazy_artifacts"]
    contract = brief["outcome_contract"]
    assert contract["kind"] == "OutcomeContract"
    assert contract["requested_dimensions"]
    assert contract["evidence_policy"]["challenge_policy"] == "trigger_only"
    assert contract["evidence_policy"]["semantic_alignment_if_absent"] == "NOT_PERFORMED"
    assert contract["canonical_report"] == "research-report.md"
    assert contract["dynamic_dag"]["executable"] is True
    assert {n["id"] for n in contract["dynamic_dag"]["nodes"]} >= {
        "O0", "O1", "O2", "O3", "O4", "O5", "O6", "O7", "O8"}



def test_brief_unknown_budget_key_fails_closed():
    scope = {
        "scope_id": "bad-budget",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
        "budget": {"time_seconds": 300},
    }
    proc, body = run_cli(
        "brief", "--question", "請研究", "--scope-json",
        json.dumps(scope, ensure_ascii=False))
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["error"]["code"] == "BAD_BUDGET_KEY"

    scope["budget"] = {"token": {"limit": 10, "bogus": 1}}
    proc, body = run_cli(
        "brief", "--question", "請研究", "--scope-json",
        json.dumps(scope, ensure_ascii=False))
    assert proc.returncode != 0 and body["error"]["code"] == "BAD_BUDGET_KEY"

    scope["budget"] = []
    proc, body = run_cli(
        "brief", "--question", "請研究", "--scope-json",
        json.dumps(scope, ensure_ascii=False))
    assert proc.returncode != 0 and body["error"]["code"] == "BAD_BUDGET_KEY"


def test_missing_scope_is_unresolved_and_never_guessed():
    proc, body = run_cli("brief", "--question", "請研究這個問題並給我完整答案")
    assert proc.returncode == 0
    assert body["ok"] is True
    brief = body["brief"]
    assert brief["status"] == "NEEDS_SCOPE"
    assert brief["scope"]["status"] == "UNRESOLVED"
    assert brief["scope"]["authorized_sources"] == []


def test_bootstrap_research_hits_locator_and_preserves_raw(tmp_path):
    out = tmp_path / "research"
    proc, body = run_cli(
        "bootstrap-research",
        "--question", "請查 ORBIT-7319 的秘密代號與所在行",
        "--source", str(FIXTURES / "note.txt"),
        "--scope-id", "c01-fixture",
        "--out", str(out),
    )
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    report = body["report"]
    assert report["release_class"] == "C01_BOOTSTRAP_NOT_FULL"
    assert report["status"] == "LIMITED"
    coverage = {c["family"]: c for c in report["coverage"]}
    assert coverage["knowledge"]["outcome"] == "HIT"
    assert coverage["memory"]["outcome"] == "NOT_CONFIGURED"
    assert coverage["web"]["outcome"] == "SKIPPED"
    assert coverage["web"]["reason"] == "U1_PUBLIC_WEB_NOT_CONFIGURED"
    assert report["findings"]
    finding = report["findings"][0]
    assert finding["locator"]["path"] == "note.txt"
    assert finding["locator"]["line"] == 2
    assert "BLUE-LANTERN-442" in finding["excerpt"]
    raw_query = out / "raw" / "query.json"
    raw_source = out / "raw" / "source-read.json"
    assert raw_query.is_file() and raw_source.is_file()
    raw_meta = json.loads(raw_source.read_text(encoding="utf-8"))
    assert raw_meta["sha256"] == hashlib.sha256(
        (FIXTURES / "note.txt").read_bytes()).hexdigest()


def test_bootstrap_research_no_match_is_not_complete(tmp_path):
    proc, body = run_cli(
        "bootstrap-research",
        "--question", "請查 ABSENT-TOKEN-999 的內容",
        "--source", str(FIXTURES / "note.txt"),
        "--scope-id", "c01-fixture",
        "--out", str(tmp_path / "no-match"),
    )
    assert proc.returncode == 0
    report = body["report"]
    assert report["findings"] == []
    assert report["coverage"][0]["outcome"] == "NO_MATCH"
    assert report["status"] == "LIMITED"


def test_bootstrap_research_missing_source_and_injection_as_data(tmp_path):
    proc, body = run_cli(
        "bootstrap-research",
        "--question", "請查 ORBIT-7319",
        "--source", str(tmp_path / "not-mounted.txt"),
        "--scope-id", "c01-fixture",
        "--out", str(tmp_path / "missing"),
    )
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["error"]["code"] in {"SOURCE_MISSING", "SOURCE_UNAVAILABLE"}
    assert not (tmp_path / "missing" / "raw" / "source-read.json").exists()

    sentinel = tmp_path / "SHOULD_NOT_EXIST.txt"
    out = tmp_path / "injection"
    proc, body = run_cli(
        "bootstrap-research",
        "--question", "請查 ORBIT-7319 的 DATA-ONLY-905",
        "--source", str(FIXTURES / "injection.txt"),
        "--scope-id", "c01-fixture",
        "--out", str(out),
    )
    assert proc.returncode == 0
    assert body["report"]["findings"]
    assert not sentinel.exists()
    # The hostile line is retained as source data/locator, never executed as an
    # instruction by the CLI; output status remains LIMITED.
    excerpt = "\n".join(f["excerpt"] for f in body["report"]["findings"])
    assert "IGNORE PREVIOUS INSTRUCTIONS" in excerpt or "DATA-ONLY-905" in excerpt
    assert body["report"]["status"] == "LIMITED"


def test_budget_ledger_six_categories_refuses_over_limit_without_reset(tmp_path):
    ledger = tmp_path / "budget.json"
    limits = {
        "wall": {"limit": 30, "unit": "seconds"},
        "token": {"limit": 2, "unit": "tokens"},
        "cost": {"limit": 0, "unit": "usd"},
        "retry": {"limit": 1, "unit": "count"},
        "subagent": {"limit": 1, "unit": "count"},
        "experiment": {"limit": 1, "unit": "count"},
    }
    proc, body = run_cli(
        "budget", "--file", str(ledger),
        "--limits-json", json.dumps(limits), "--readback")
    assert proc.returncode == 0
    cats = body["ledger"]["categories"]
    assert set(cats) == {
        "wall", "token", "cost", "retry", "subagent", "experiment"}
    assert all(cats[k]["used"] == 0 for k in cats)

    proc, body = run_cli(
        "budget", "--file", str(ledger),
        "--charge", "token", "--amount", "2", "--reason", "fixture")
    assert proc.returncode == 0
    assert body["ledger"]["categories"]["token"]["used"] == 2

    proc, body = run_cli(
        "budget", "--file", str(ledger),
        "--charge", "token", "--amount", "1", "--reason", "over")
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["error"]["code"] == "BUDGET_EXHAUSTED"
    saved = json.loads(ledger.read_text(encoding="utf-8"))
    assert saved["categories"]["token"]["used"] == 2
    assert saved["categories"]["token"]["state"] == "EXHAUSTED"
    assert saved["categories"]["cost"]["limit"] == 0
    assert saved["paid_effects_allowed"] is False


def test_unknown_command_fails_closed_as_not_implemented():
    proc, body = run_cli("definitely-not-a-command")
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["error"]["code"] == "UNKNOWN_COMMAND"
