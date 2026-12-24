from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str, timeout: int = 60):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(ROOT), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def make_search_fixture(tmp_path: Path):
    allowed = tmp_path / "allowed"
    (allowed / "docs").mkdir(parents=True)
    (allowed / "docs" / "note.md").write_text(
        "ALPHA-777 first line\nBETA-888 second line\n", encoding="utf-8")
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "scope_id": "scope-v041",
        "allowed_base": str(allowed),
        "roots": [{
            "root_id": "fixture-root", "family": "knowledge",
            "owner": "Owner", "scope": "v041-test", "enabled": True,
            "authorized": True, "evidence_ref": "fixture",
            "kind": "project_files", "path": "docs",
        }],
    }, ensure_ascii=False), encoding="utf-8")
    return registry, allowed


def test_t6_search_artifacts_are_portable_after_relocation(tmp_path):
    registry, allowed = make_search_fixture(tmp_path)
    run = tmp_path / "run"
    out = run / "searches" / "q1"
    proc, body = cli(
        "search", "--registry", str(registry), "--query", "ALPHA-777",
        "--scope-id", "scope-v041", "--summary-only", "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert body["kind"] == "SearchReceipt"
    assert "ledger" not in body
    assert not (out / "findings-full.json").exists()
    ledger_path = out / "query-ledger.json"
    raw = ledger_path.read_text(encoding="utf-8")
    assert str(allowed) not in raw
    assert str(out) not in raw
    ledger = json.loads(raw)
    assert ledger["registry_ref"] == "registry.json"
    assert ledger["findings_ref"] is None
    assert ledger["drilldown"]["required"] is True
    assert ledger["drilldown"]["materialized"] is False

    moved = tmp_path / "moved-run"
    shutil.move(str(run), str(moved))
    moved_ledger = moved / "searches" / "q1" / "query-ledger.json"
    data = json.loads(moved_ledger.read_text(encoding="utf-8"))
    assert data["registry_ref"] == "registry.json"
    assert data["findings_ref"] is None
    assert data["drilldown"]["materialized"] is False
    assert str(tmp_path) not in moved_ledger.read_text(encoding="utf-8")


def test_t8_query_summary_is_recomputed_from_all_ledgers(tmp_path):
    run = tmp_path / "run"
    for idx in range(1, 22):
        qdir = run / "searches" / f"q{idx:02d}"
        qdir.mkdir(parents=True)
        if idx == 21:
            hits, outcome = 0, "SUCCESS"
        elif idx == 20:
            hits, outcome = 2131, "SUCCESS"
        else:
            hits, outcome = 1000, "SUCCESS"
        ledger = {
            "schema_version": 1, "kind": "QueryLedger",
            "created_at": f"2026-12-18T00:00:{idx:02d}Z",
            "scope_id": "scope-v041", "query": f"QUERY-{idx:02d}",
            "operation_status": outcome,
            "retrieval_mode": "exact_lexical_ripgrep",
            "findings_total": hits, "findings_truncated": False,
            "findings_ref": None,
        }
        (qdir / "query-ledger.json").write_text(
            json.dumps(ledger, ensure_ascii=False), encoding="utf-8")
    out = run / "query-summary.json"
    proc, body = cli("ledger-summary", "--state-dir", str(run), "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert body["ledger_count"] == 21
    assert body["total_hits"] == 21131
    summary = json.loads(out.read_text(encoding="utf-8"))
    assert summary["computed_from_ledgers"] is True
    assert summary["ledger_count"] == 21
    assert summary["total_hits"] == 21131
    assert len(summary["queries"]) == 21
    refs = {row["ledger_ref"] for row in summary["queries"]}
    assert refs == {
        f"searches/q{i:02d}/query-ledger.json" for i in range(1, 22)}
    assert all(not Path(r).is_absolute() and ".." not in Path(r).parts
               for r in refs)


def test_t7_t10_manifest_detects_drift_unlisted_missing_unsafe_and_duplicate(tmp_path):
    run = tmp_path / "run"
    (run / "evidence").mkdir(parents=True)
    report = run / "research-report.md"
    report.write_text("# Report\n\nCanonical answer.\n", encoding="utf-8")
    evidence = run / "evidence" / "evidence.json"
    evidence.write_text('{"kind":"EvidenceVerificationResult"}\n', encoding="utf-8")
    manifest = run / "delivery-manifest.json"
    proc, body = cli("manifest-build", "--run-dir", str(run),
                     "--out", str(manifest))
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    m = json.loads(manifest.read_text(encoding="utf-8"))
    assert m["canonical_report"] == "research-report.md"
    assert all(not Path(r["path"]).is_absolute()
               and ".." not in Path(r["path"]).parts and ":" not in r["path"]
               for r in m["files"])
    proc, verify = cli("manifest-verify", "--manifest", str(manifest),
                       "--run-dir", str(run))
    assert proc.returncode == 0 and verify["ok"] is True

    # Tampered summary fields and missing bytes must fail closed.
    tampered = tmp_path / "tampered-manifest.json"
    bad_summary = json.loads(manifest.read_text(encoding="utf-8"))
    bad_summary["file_count"] = 999
    bad_summary["total_bytes"] = 0
    tampered.write_text(json.dumps(bad_summary), encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(tampered),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert "FILE_COUNT_MISMATCH" in verify["errors"]
    assert "TOTAL_BYTES_MISMATCH" in verify["errors"]
    no_bytes = tmp_path / "no-bytes-manifest.json"
    bad_row = json.loads(manifest.read_text(encoding="utf-8"))
    bad_row["files"][0].pop("bytes", None)
    no_bytes.write_text(json.dumps(bad_row), encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(no_bytes),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert any(e.startswith("FILE_ROW_BYTES_MISSING:")
               for e in verify["errors"])

    # Hash drift.
    original_report = report.read_text(encoding="utf-8")
    report.write_text(original_report + "drift\n", encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(manifest),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert verify["ok"] is False
    assert "research-report.md" in verify["hash_mismatch"]
    report.write_text(original_report, encoding="utf-8")

    # Unlisted artifact.
    extra = run / "extra.txt"
    extra.write_text("unlisted\n", encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(manifest),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert "extra.txt" in verify["unlisted"]
    extra.unlink()

    # Missing artifact.
    evidence.unlink()
    proc, verify = cli("manifest-verify", "--manifest", str(manifest),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert "evidence/evidence.json" in verify["missing"]
    evidence.write_text('{"kind":"EvidenceVerificationResult"}\n', encoding="utf-8")

    # Duplicate canonical report copy inside run dir.
    copy_dir = run / "copy"
    copy_dir.mkdir()
    (copy_dir / "research-report.md").write_text(
        original_report, encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(manifest),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert any("DUPLICATE_CANONICAL_REPORT" in e for e in verify["errors"])
    assert any("MULTIPLE_CANONICAL_REPORTS" in e for e in verify["errors"])
    shutil.rmtree(copy_dir)

    # Unsafe relative path in manifest.
    unsafe = tmp_path / "unsafe-manifest.json"
    bad = json.loads(manifest.read_text(encoding="utf-8"))
    bad["files"].append({
        "path": "../escape.md", "role": "artifact",
        "bytes": 1, "sha256": "0" * 64,
    })
    unsafe.write_text(json.dumps(bad), encoding="utf-8")
    proc, verify = cli("manifest-verify", "--manifest", str(unsafe),
                       "--run-dir", str(run))
    assert proc.returncode != 0
    assert "../escape.md" in verify["unsafe_paths"]


def test_t11_jit_dynamic_dag_gap_loop_trigger_skip_and_budget(tmp_path):
    scope = {
        "scope_id": "jit-scope",
        "allowed_sources": [{"family": "knowledge", "root_id": "fixture"}],
    }
    run = tmp_path / "run"
    run.mkdir()
    brief_file = run / "brief.json"
    proc, brief_receipt = cli(
        "brief", "--question",
        "請深入研究並比較多來源證據，提出 RCA 根因與完整需求功能目標清冊。",
        "--scope-json", json.dumps(scope, ensure_ascii=False),
        "--out", str(brief_file))
    assert proc.returncode == 0, proc.stderr
    assert brief_receipt["kind"] == "BriefReceipt"
    assert "brief" not in brief_receipt
    assert brief_file.is_file()
    brief = json.loads(brief_file.read_text(encoding="utf-8"))
    assert brief["research_mode"] == "adaptive"

    proc, init = cli("jit-init", "--brief-file", str(brief_file), "--out", str(run))
    assert proc.returncode == 0, proc.stderr
    assert init["next_actions"] == ["O0"]
    state_path = run / "jit-state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["kind"] == "OutcomeJitDag"
    assert state["canonical_report"] == "research-report.md"
    assert state["budget_profile"]["soft_multipliers"]["total_tokens"] == 2.0
    assert state["budget_profile"]["token_allocation_targets"][
        "core_reading_reasoning_report"] == 0.60
    assert str(tmp_path) not in state_path.read_text(encoding="utf-8")

    proc, err = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O1", "--status", "DONE")
    assert proc.returncode != 0
    assert err["error"]["code"] == "DEPENDENCY_NOT_DONE"
    proc, err = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O0", "--status", "SKIPPED")
    assert proc.returncode != 0
    assert err["error"]["code"] == "REQUIRED_NODE_CANNOT_SKIP"

    for node in ("O0", "O1", "O2", "O3"):
        proc, body = cli(
            "jit-advance", "--state-file", str(state_path),
            "--node", node, "--status", "DONE")
        assert proc.returncode == 0, (node, proc.stderr)
    proc, st = cli("jit-status", "--state-file", str(state_path))
    assert set(st["next_actions"]) >= {"O4", "O5"}

    proc, adv = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O4", "--status", "DONE", "--gap", "missing_dimension")
    assert proc.returncode == 0
    assert "O1b" in adv["next_actions"]
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["nodes"]["O1b"]["status"] == "READY"
    assert state["nodes"]["O4"]["status"] == "WAITING_GAP_CLOSURE"
    assert state["pending_gap_closure"] is True
    assert state["gap_rounds"] == 1
    proc, err = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O4", "--status", "DONE")
    assert proc.returncode != 0
    assert err["error"]["code"] == "GAP_CLOSURE_IN_PROGRESS"

    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O1b", "--status", "DONE")
    assert proc.returncode == 0
    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O3b", "--status", "DONE")
    assert proc.returncode == 0
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["nodes"]["O4"]["status"] == "READY"

    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O4", "--status", "DONE")
    assert proc.returncode == 0
    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O5", "--status", "DONE", "--triggered", "false")
    assert proc.returncode == 0
    proc, st = cli("jit-status", "--state-file", str(state_path))
    by_id = {n["id"]: n for n in st["nodes"]}
    assert by_id["O6"]["status"] == "NOT_TRIGGERED"
    assert "O7" in st["next_actions"]
    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O7", "--status", "DONE")
    assert proc.returncode == 0
    proc, _ = cli(
        "jit-advance", "--state-file", str(state_path),
        "--node", "O8", "--status", "DONE")
    assert proc.returncode == 0
    proc, st = cli("jit-status", "--state-file", str(state_path))
    assert st["status"] == "COMPLETE"

    # Budget soft fail-closed on a second run: overrun must not mutate state.
    run2 = tmp_path / "run-budget"
    run2.mkdir()
    budget = run2 / "budget.json"
    proc, _ = cli(
        "budget", "--file", str(budget), "--limits-json",
        json.dumps({"token": {"limit": 20, "soft_limit": 10, "hard_limit": 20},
                    "wall": {"limit": 100, "soft_limit": 100, "hard_limit": 100}}))
    assert proc.returncode == 0
    proc, _ = cli("jit-init", "--brief-file", str(brief_file), "--out", str(run2),
                  "--budget-file", str(budget))
    assert proc.returncode == 0
    state2 = run2 / "jit-state.json"
    before = state2.read_bytes()
    proc, err = cli(
        "jit-advance", "--state-file", str(state2), "--node", "O0",
        "--status", "DONE", "--budget-file", str(budget),
        "--charge-category", "token", "--charge-amount", "11",
        "--charge-reason", "over-soft-limit")
    assert proc.returncode != 0
    assert err["error"]["code"] == "BUDGET_SOFT_LIMIT_PAUSED"
    assert state2.read_bytes() == before
    proc, body = cli(
        "jit-advance", "--state-file", str(state2), "--node", "O0",
        "--status", "DONE", "--budget-file", str(budget),
        "--charge-category", "token", "--charge-amount", "4",
        "--charge-reason", "within-soft-limit")
    assert proc.returncode == 0, proc.stderr
    assert body["node_status"] == "DONE"

    # A triggered O6 cannot be skipped.
    run3 = tmp_path / "run-trigger"
    run3.mkdir()
    proc, _ = cli("jit-init", "--brief-file", str(brief_file), "--out", str(run3))
    assert proc.returncode == 0
    state3 = run3 / "jit-state.json"
    for node in ("O0", "O1", "O2", "O3"):
        proc, _ = cli("jit-advance", "--state-file", str(state3),
                      "--node", node, "--status", "DONE")
        assert proc.returncode == 0
    proc, _ = cli("jit-advance", "--state-file", str(state3),
                  "--node", "O4", "--status", "DONE")
    assert proc.returncode == 0
    proc, _ = cli("jit-advance", "--state-file", str(state3),
                  "--node", "O5", "--status", "DONE", "--triggered", "true")
    assert proc.returncode == 0
    for bad_status in ("SKIPPED", "NOT_TRIGGERED"):
        proc, err = cli("jit-advance", "--state-file", str(state3),
                        "--node", "O6", "--status", bad_status)
        assert proc.returncode != 0
        assert err["error"]["code"] == "TRIGGERED_CHALLENGE_CANNOT_SKIP"
    proc, err = cli(
        "jit-advance", "--state-file", str(state3),
        "--node", "O6", "--status", "NOT_TRIGGERED",
        "--triggered", "false")
    assert proc.returncode != 0
    assert err["error"]["code"] == "TRIGGERED_CANNOT_BE_CLEARED"

    # Budget configured but zero usage recorded cannot complete at O8.
    run4 = tmp_path / "run-budget-zero"
    run4.mkdir()
    budget4 = run4 / "budget.json"
    proc, _ = cli("budget", "--file", str(budget4), "--limits-json",
                  json.dumps({"token": {"limit": 20, "soft_limit": 10,
                                        "hard_limit": 20}}))
    assert proc.returncode == 0
    proc, _ = cli("jit-init", "--brief-file", str(brief_file),
                  "--out", str(run4), "--budget-file", str(budget4))
    assert proc.returncode == 0
    state4 = run4 / "jit-state.json"
    for node in ("O0", "O1", "O2", "O3", "O4", "O5"):
        proc, _ = cli("jit-advance", "--state-file", str(state4),
                      "--node", node, "--status", "DONE",
                      "--triggered", "false")
        assert proc.returncode == 0
    proc, _ = cli("jit-advance", "--state-file", str(state4),
                  "--node", "O7", "--status", "DONE")
    assert proc.returncode == 0
    proc, err = cli("jit-advance", "--state-file", str(state4),
                    "--node", "O8", "--status", "DONE")
    assert proc.returncode != 0
    assert err["error"]["code"] == "BUDGET_USAGE_NOT_RECORDED"
