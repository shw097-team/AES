from __future__ import annotations

import json
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugin-dist" / "ckrs"
CLI = PLUGIN / "scripts" / "ckrs.py"
FIX = ROOT / "tests" / "knowledge-search" / "fixtures"


def run_search(*args: str):
    proc = subprocess.run(
        [sys.executable, str(CLI), "search", *args],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=45, check=False,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def by_id(items, key="root_id"):
    return {item[key]: item for item in items}


def test_nine_root_three_family_query_conflict_and_coverage(tmp_path):
    out = tmp_path / "ledger"
    proc, body = run_search(
        "--registry", str(FIX / "roots-9.json"),
        "--query", "ORCHID-404", "--scope-id", "fixture-nine",
        "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    assert body["kind"] == "SearchReceipt"
    assert "ledger" not in body
    ledger = json.loads((out / "query-ledger.json").read_text(encoding="utf-8"))
    assert ledger["scope_id"] == "fixture-nine"
    assert len(ledger["roots"]) == 9
    roots = by_id(ledger["roots"])
    assert roots["root_k_project"]["outcome"] == "HIT"
    assert roots["root_k_unauth"]["outcome"] == "SKIPPED"
    assert roots["root_m_vault"]["outcome"] == "HIT"
    assert roots["root_m_missing"]["outcome"] == "UNAVAILABLE"
    assert roots["root_w_snapshot"]["outcome"] == "HIT"
    assert roots["root_w_unauth"]["outcome"] == "SKIPPED"
    assert roots["root_w_missing"]["outcome"] == "UNAVAILABLE"
    for root in ledger["roots"]:
        assert root["family"] in {"knowledge", "memory", "web"}
        assert "owner" in root and "scope" in root and "evidence_ref" in root
        assert root["query"] == "ORCHID-404"
        assert "outcome" in root and "result_count" in root
        assert "locators" in root
    families = {c["family"]: c for c in ledger["coverage"]}
    assert set(families) == {"knowledge", "memory", "web"}
    assert all(c["outcome"] == "HIT" for c in families.values())
    assert all(c["attempted"] is True for c in families.values())
    text = json.dumps(ledger, ensure_ascii=False)
    assert "FORBIDDEN-LEAK" not in text
    assert "WEB-LEAK" not in text
    assert ledger["engine"] == ("ripgrep" if shutil.which("rg") else "python_fallback")
    assert ledger["conflicts"]
    conflict = ledger["conflicts"][0]
    values = {v["value"] for v in conflict["values"]}
    assert {"RED-17", "BLUE-29"} <= values
    assert len(conflict["evidence_refs"]) >= 2
    assert {ref["family"] for ref in conflict["evidence_refs"]} >= {
        "knowledge", "memory", "web"}
    for finding in ledger["findings"]:
        loc = finding["locator"]
        assert loc["root_id"] and loc["path"] and loc["line"] >= 1
        assert not Path(loc["path"]).is_absolute()
    raw = json.loads((out / "query-ledger.json").read_text(encoding="utf-8"))
    assert raw == ledger


def test_unconfigured_and_unauthorized_families_are_distinct(tmp_path):
    proc, body = run_search(
        "--registry", str(FIX / "registry-none.json"),
        "--query", "ORCHID-404")
    assert proc.returncode == 0
    fam = {c["family"]: c for c in body["ledger"]["coverage"]}
    assert fam["knowledge"]["outcome"] == "HIT"
    assert fam["memory"]["outcome"] == "NOT_CONFIGURED"
    assert fam["memory"]["attempted"] is False
    assert fam["web"]["outcome"] == "NOT_CONFIGURED"
    assert fam["web"]["attempted"] is False

    proc, body = run_search(
        "--registry", str(FIX / "registry-skipped.json"),
        "--query", "ORCHID-404")
    assert proc.returncode == 0
    fam = {c["family"]: c for c in body["ledger"]["coverage"]}
    assert fam["memory"]["outcome"] == "SKIPPED"
    assert fam["web"]["outcome"] == "SKIPPED"
    assert "RED-17" not in json.dumps(
        [r for r in body["ledger"]["roots"] if r["family"] != "knowledge"])


def test_session_attachment_hit_and_missing_empty_are_distinct(tmp_path):
    proc, body = run_search(
        "--registry", str(FIX / "registry-attachments.json"),
        "--query", "SESSION-UNIQUE-843",
        "--attachment", str(FIX / "attachments" / "session_note.txt"),
        "--attachments-json", str(FIX / "attachments-manifest.json"))
    assert proc.returncode == 0, proc.stderr
    ledger = body["ledger"]
    atts = by_id(ledger["session_attachments"], key="id")
    assert atts["session_note"]["outcome"] == "HIT"
    assert atts["session_note"]["locators"][0]["line"] == 2
    assert "session-attachment:" in atts["session_note"]["locators"][0]["uri"]
    assert atts["unmounted"]["outcome"] == "MISSING"
    assert atts["missing"]["outcome"] == "MISSING"
    assert atts["empty"]["outcome"] == "UNAVAILABLE"
    assert all(a["outcome"] != "HIT" for a in
               [atts["unmounted"], atts["missing"], atts["empty"]])
    assert any("SESSION-UNIQUE-843" in f["excerpt"] for f in ledger["findings"])
    assert all(f["locator"]["kind"] == "session_attachment"
               for f in ledger["findings"])
    assert all("missing" not in f["excerpt"].lower()
               for f in ledger["findings"])


def test_two_scoped_runs_are_isolated_and_relative_located(tmp_path):
    proc_a, body_a = run_search(
        "--registry", str(FIX / "registry-alice.json"),
        "--query", "SCOPE-TOKEN-111", "--scope-id", "user-alice")
    proc_b, body_b = run_search(
        "--registry", str(FIX / "registry-bob.json"),
        "--query", "SCOPE-TOKEN-111", "--scope-id", "user-bob")
    assert proc_a.returncode == 0 and proc_b.returncode == 0
    text_a = json.dumps(body_a, ensure_ascii=False)
    text_b = json.dumps(body_b, ensure_ascii=False)
    assert "ALICE-ANSWER" in text_a and "BOB-ANSWER" not in text_a
    assert "BOB-ANSWER" in text_b and "ALICE-ANSWER" not in text_b
    loc_a = body_a["ledger"]["findings"][0]["locator"]
    loc_b = body_b["ledger"]["findings"][0]["locator"]
    assert loc_a["path"] == "answer.md" and loc_a["line"] == 2
    assert loc_b["path"] == "answer.md" and loc_b["line"] == 2
    assert loc_a["root_id"] == "root_alice_project"
    assert loc_b["root_id"] == "root_bob_project"
    proc_wrong, body_wrong = run_search(
        "--registry", str(FIX / "registry-alice.json"),
        "--query", "SCOPE-TOKEN-111", "--scope-id", "user-bob")
    assert proc_wrong.returncode != 0
    assert body_wrong["ok"] is False
    assert body_wrong["error"]["code"] == "SCOPE_MISMATCH"


def test_long_windows_path_list_uses_length_aware_batches(tmp_path):
    allowed = tmp_path / "long-paths"
    allowed.mkdir()
    # >32K UTF-16 chars if all paths are passed in one rg argv, but each
    # individual path stays short enough for the filesystem.
    # Keep each individual path below legacy Windows MAX_PATH (260) so the
    # fixture works on hosts without LongPathsEnabled, while the combined argv
    # still exceeds the ~32K UTF-16 command-line limit (260 paths * ~190 chars).
    stem = "long-path-seg-" + ("x" * 48)
    for i in range(260):
        p = allowed / f"{stem}-{i:03d}.txt"
        p.write_text("nothing here\n" if i else "LONG-PATH-HIT\n", encoding="utf-8")
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1, "scope_id": "long-path-fixture",
        "allowed_base": str(allowed),
        "roots": [{
            "root_id": "long-root", "family": "knowledge", "owner": "x",
            "scope": "fixture", "enabled": True, "authorized": True,
            "evidence_ref": "fixture", "kind": "project_files", "path": ".",
        }],
    }), encoding="utf-8")
    proc, body = run_search(
        "--registry", str(registry), "--query", "LONG-PATH-HIT")
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True
    assert body["ledger"]["findings_total"] == 1
    assert body["ledger"]["operation_status"] == "SUCCESS"
    assert body["ledger"]["retrieval_mode"].startswith("exact_lexical")


def test_search_batches_by_windows_utf16_command_length(monkeypatch):
    scripts = str((PLUGIN / "scripts").resolve())
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    spec = importlib.util.spec_from_file_location(
        "ckrs_c02_batch_test",
        PLUGIN / "skills" / "knowledge-search" / "ckrs_module.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    files = [
        Path("C:/授權資料/長路徑 segment") / f"{'字' * 90}-{i:03d}.md"
        for i in range(400)
    ]
    calls = []

    def fake_run(command, **kwargs):
        calls.append(list(command))
        return subprocess.CompletedProcess(command, 1, "", "")

    monkeypatch.setattr(module.shutil, "which", lambda _: "rg")
    monkeypatch.setattr(module.subprocess, "run", fake_run)
    matches, engine, errors = module._search_files_raw("UNIQUE-TOKEN", files)
    assert matches == [] and engine == "ripgrep" and errors == []
    assert len(calls) > 1
    seen = []
    for command in calls:
        args = command[command.index("--") + 2:]
        seen.extend(args)
        units = len(module.subprocess.list2cmdline(command).encode(
            "utf-16-le", "surrogatepass")) // 2
        assert units <= 24000
    assert seen == [str(p) for p in files]


def test_query_ledger_summary_first_and_separated_status(tmp_path):
    out = tmp_path / "ledger-summary"
    proc, body = run_search(
        "--registry", str(FIX / "roots-9.json"),
        "--query", "ORCHID-404", "--scope-id", "fixture-nine",
        "--summary-only", "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    assert body["kind"] == "SearchReceipt"
    assert "ledger" not in body
    ledger = json.loads((out / "query-ledger.json").read_text(encoding="utf-8"))
    assert ledger["operation_status"] == "SUCCESS"
    assert ledger["retrieval_mode"].startswith("exact_lexical")
    assert ledger["scope_limitations"]
    assert ledger["findings"] == []
    assert ledger["findings_total"] > 0
    assert ledger["findings_truncated"] is True
    assert ledger["findings_ref"] is None
    assert ledger["drilldown"]["required"] is True
    assert ledger["drilldown"]["materialized"] is False
    assert not (out / "findings-full.json").exists()
    assert ledger["status"] == "LIMITED"  # compatibility alias only

    proc2, body2 = run_search(
        "--registry", str(FIX / "roots-9.json"),
        "--query", "ORCHID-404", "--scope-id", "fixture-nine",
        "--drilldown", "--out", str(out))
    assert proc2.returncode == 0, proc2.stderr
    assert body2["findings_ref"] == "findings-full.json"
    drill = json.loads((out / "query-ledger.json").read_text(encoding="utf-8"))
    assert drill["drilldown"]["materialized"] is True
    full = json.loads((out / "findings-full.json").read_text(encoding="utf-8"))
    assert len(full["findings"]) == drill["findings_total"]
    assert full["findings_total"] == ledger["findings_total"]


def _make_junction(link: Path, target: Path) -> None:
    if os.name == "nt":
        proc = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", check=False)
        if proc.returncode != 0:
            os.symlink(target, link, target_is_directory=True)
    else:
        os.symlink(target, link, target_is_directory=True)


def test_unauthorized_root_traversal_and_reparse_are_rejected(tmp_path):
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    (outside / "secret.md").write_text(
        "ORCHID-404 value=TRAVERSAL-SECRET\n", encoding="utf-8")

    def run_custom(root_path: str, name: str, base: Path | None = None):
        registry = tmp_path / f"{name}.json"
        registry.write_text(json.dumps({
            "schema_version": 1, "scope_id": name,
            "allowed_base": str(base or allowed),
            "roots": [{
                "root_id": "evil", "family": "knowledge", "owner": "x",
                "scope": "x", "enabled": True, "authorized": True,
                "evidence_ref": "E", "kind": "project_files",
                "path": root_path,
            }],
        }), encoding="utf-8")
        return run_search("--registry", str(registry), "--query", "ORCHID-404")

    proc, body = run_custom("../outside", "traversal")
    assert proc.returncode == 0
    assert body["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED"
    assert "TRAVERSAL-SECRET" not in json.dumps(body, ensure_ascii=False)

    preset = os.environ.get("CKRS_REPARSE_FIXTURE")
    if preset and Path(preset).exists():
        preset_path = Path(os.path.abspath(preset))
        proc, body = run_custom(preset_path.name, "reparse-root",
                                base=preset_path.parent)
        assert proc.returncode == 0
        assert body["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED"
        assert "SECRET" not in json.dumps(body, ensure_ascii=False)
    else:
        try:
            _make_junction(allowed / "linked", outside)
        except OSError:
            # Demonstrable host limitation: test still checks real reparse
            # detection via a known system junction if available.
            candidate = Path(os.environ.get(
                "LOCALAPPDATA", "")) / "Application Data"
            if candidate.exists() and candidate.is_symlink():
                proc, body = run_custom(str(candidate), "reparse-root")
                assert proc.returncode == 0
                assert body["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED"
            else:
                raise
        else:
            proc, body = run_custom("linked", "reparse-root")
            assert proc.returncode == 0
            assert body["ledger"]["roots"][0]["outcome"] == "ACCESS_DENIED"
            assert "TRAVERSAL-SECRET" not in json.dumps(body, ensure_ascii=False)
            link = allowed / "linked"
            if os.path.islink(link):
                os.unlink(link)
            else:
                os.rmdir(link)


def test_installed_cache_version_uses_bundled_dependency_metadata(tmp_path):
    version = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))[
        "version"]
    base = Path(tempfile.mkdtemp(prefix="ckrs-cache-"))
    cache = base / "p" / "c" / "ckrs" / version
    try:
        shutil.copytree(PLUGIN, cache)

        def run_installed(*args: str):
            proc = subprocess.run(
                [sys.executable, "-B", str(cache / "scripts" / "ckrs.py"), *args],
                cwd=str(base), capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=45, check=False,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                     "PYTHONUTF8": "1"})
            try:
                body = json.loads(proc.stdout)
            except Exception:  # noqa: BLE001
                body = None
            return proc, body

        proc, body = run_installed("version")
        assert proc.returncode == 0, proc.stderr
        assert body["version"] == version
        assert body["runtime_dependency_on_pa_ases"] is False
        src = Path(body["dependency_metadata_source"]).resolve()
        assert src == (cache / "dependencies.json").resolve()
        assert src.is_relative_to(cache.resolve())

        proc, cap = run_installed("capabilities")
        assert proc.returncode == 0, proc.stderr
        assert Path(cap["dependency_metadata_source"]).resolve() == src
        assert cap["version"] == version

        # Without bundled metadata, an installed cache must fail closed rather than
        # assuming the false/true dependency state from a guessed parent directory.
        (cache / "dependencies.json").unlink()
        proc, bad = run_installed("version")
        assert proc.returncode != 0 and bad["ok"] is False
        assert bad["error"]["code"] == "DEPENDENCY_METADATA_MISSING"
    finally:
        shutil.rmtree(base, ignore_errors=True)
