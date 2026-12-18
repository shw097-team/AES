from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
SCRIPT_DIR = ROOT / "plugin-dist" / "ckrs" / "scripts"


def run_cli(*args: str, env: dict | None = None, timeout: int = 60):
    merged = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    if env:
        for key, value in env.items():
            if value is None:
                merged.pop(key, None)
            else:
                merged[key] = str(value)
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
        cwd=str(ROOT), env=merged, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout, check=False,
    )
    try:
        body = json.loads(proc.stdout)
    except Exception:
        body = None
    return proc, body


def make_fake_qmd(tmp_path: Path):
    pkg = tmp_path / "fake-qmd" / "node_modules" / "@tobilu" / "qmd"
    bindir = pkg / "bin"
    bindir.mkdir(parents=True)
    (pkg / "package.json").write_text(
        json.dumps({"name": "@tobilu/qmd", "version": "2.9.0"}),
        encoding="utf-8",
    )
    script = bindir / "qmd_probe.py"
    script.write_text(
        "import json, sys\n"
        "args = sys.argv[1:]\n"
        "joined = ' '.join(args)\n"
        "if '--version' in args:\n"
        "    print('qmd 2.9.0 (aa247d0)')\n"
        "    raise SystemExit(0)\n"
        "collection = args[args.index('-c') + 1] if '-c' in args else 'missing'\n"
        "if 'unmapped' in joined:\n"
        "    file = 'qmd://' + collection + '/not-in-manifest.md'\n"
        "    line = 2\n"
        "elif 'missing-line' in joined:\n"
        "    file = 'qmd://' + collection + '/sec-0002.md'\n"
        "    line = None\n"
        "else:\n"
        "    file = 'qmd://' + collection + '/sec-0001.md'\n"
        "    line = 2\n"
        "item = {'docid': '#probe', 'score': 0.91, 'file': file, "
        "'title': 'probe', 'snippet': 'derived snippet'}\n"
        "if line is not None:\n"
        "    item['line'] = line\n"
        "print(json.dumps([item], ensure_ascii=False))\n",
        encoding="utf-8",
    )
    if os.name == "nt":
        launcher = bindir / "qmd.cmd"
        launcher.write_text(
            f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n',
            encoding="ascii",
        )
    else:
        launcher = bindir / "qmd"
        launcher.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR)
    return launcher


def make_models(tmp_path: Path) -> Path:
    cache = tmp_path / "qmd-cache"
    models = cache / "qmd" / "models"
    models.mkdir(parents=True)
    for name in (
        "embeddinggemma-300M-Q8_0.gguf",
        "qmd-query-expansion-1.7B-q4_k_m.gguf",
        "qwen3-reranker-0.6b-q8_0.gguf",
    ):
        (models / name).write_bytes(b"fixture-" + name.encode("ascii"))
    return cache


def test_qmd_sectionize_splits_headings_excludes_fences_and_records_provenance(tmp_path):
    work = tmp_path / "work"
    docs = work / "docs"
    docs.mkdir(parents=True)
    source = docs / "note.md"
    source.write_text(
        "# Title\n\nintro\n\n```md\n# not a heading\n```\n\n"
        "## Alpha\nline alpha 1\nline alpha 2\n\n## Beta\nline beta\n",
        encoding="utf-8",
    )
    proc, body = run_cli(
        "qmd-sectionize",
        "--work-dir", str(work),
        "--collection", "probe",
        "--source", "docs/note.md",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert body["ok"] is True
    assert body["kind"] == "QMDSectionizeResult"
    assert body["section_count"] == 3
    assert body["source"]["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    manifest = json.loads(
        (work / ".ckrs" / "qmd-sections" / "probe.manifest.json").read_text(
            encoding="utf-8"))
    sections = manifest["sections"]
    assert [s["heading"] for s in sections] == ["Title", "Alpha", "Beta"]
    assert sections[0]["source_line_start"] == 1
    assert sections[0]["source_line_end"] == 8
    assert sections[1]["heading_path"] == ["Title", "Alpha"]
    assert sections[1]["source_line_start"] == 9
    assert sections[1]["source_line_end"] == 12
    assert sections[2]["heading_path"] == ["Title", "Beta"]
    assert sections[2]["source_line_start"] == 13
    assert sections[2]["source_line_end"] == 14
    derived = work / manifest["derived_path"]
    for item in sections:
        data = (derived / item["file"]).read_bytes()
        assert item["sha256"] == hashlib.sha256(data).hexdigest()
    assert "# not a heading" in (derived / "sec-0001.md").read_text(encoding="utf-8")
    assert (derived / "sec-0002.md").read_text(encoding="utf-8").startswith("## Alpha")
    assert (derived / "sec-0003.md").read_text(encoding="utf-8").startswith("## Beta")


def test_qmd_sectionize_rejects_workdir_escape(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("# outside\nsecret\n", encoding="utf-8")
    proc, body = run_cli(
        "qmd-sectionize",
        "--work-dir", str(work),
        "--collection", "probe",
        "--source", str(outside),
    )
    assert proc.returncode != 0
    assert body["ok"] is False
    assert body["error"]["code"] == "QMD_PATH_OUTSIDE_WORKDIR"
    assert not (work / ".ckrs").exists()
    docs = work / "docs"
    docs.mkdir()
    (docs / "note.md").write_text("# inside\nline\n", encoding="utf-8")
    link = tmp_path / "linked-work"
    try:
        os.symlink(work, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        return
    proc, body = run_cli(
        "qmd-sectionize",
        "--work-dir", str(link),
        "--collection", "probe",
        "--source", "docs/note.md",
    )
    assert proc.returncode != 0
    assert body["error"]["code"] == "QMD_WORKDIR_INVALID"


def test_qmd_search_adds_mapped_source_locator_and_never_invents_line_one(tmp_path):
    work = tmp_path / "work"
    docs = work / "docs"
    docs.mkdir(parents=True)
    (docs / "note.md").write_text(
        "# Title\n\nintro\n\n```md\n# not a heading\n```\n\n"
        "## Alpha\nline alpha 1\nline alpha 2\n\n## Beta\nline beta\n",
        encoding="utf-8",
    )
    proc, _ = run_cli(
        "qmd-sectionize", "--work-dir", str(work),
        "--collection", "probe", "--source", "docs/note.md",
    )
    assert proc.returncode == 0
    fake = make_fake_qmd(tmp_path)
    env = {"CKRS_QMD_BIN": str(fake), "CKRS_QMD_NODE": None}
    proc, body = run_cli(
        "qmd-search", "--work-dir", str(work), "--collection", "probe",
        "--query", "alpha", "--mode", "query", "--limit", "3", env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    row = body["results"][0]
    assert row["locator"] == "qmd://probe/sec-0001.md#L2"
    assert row["source_locator"] == "docs/note.md#L2"
    assert row["locator_resolved"] is True
    assert row["exact_line_resolved"] is True
    assert row["source"]["section_id"] == "sec-0001"
    assert row["source"]["line"] == 2
    assert row["source"]["heading_path"] == ["Title"]
    assert body["retrieval_mode"] == "query_rrf_no_rerank"
    assert body["hybrid_retrieval"] is True
    assert body["hybrid_reranked"] is False
    assert body["rerank_mode"] == "rrf_only"
    assert body["collection_scope_filter_verified"] is True
    assert "caller" in body["authorization_basis"]

    proc, reranked = run_cli(
        "qmd-search", "--work-dir", str(work), "--collection", "probe",
        "--query", "alpha", "--mode", "query", "--rerank", "--limit", "3",
        env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert reranked["hybrid_reranked"] is True
    assert reranked["rerank_mode"] == "llm"
    assert reranked["retrieval_mode"] == "query"

    proc, missing = run_cli(
        "qmd-search", "--work-dir", str(work), "--collection", "probe",
        "--query", "missing-line", "--mode", "query", env=env,
    )
    assert proc.returncode == 0
    row2 = missing["results"][0]
    assert row2["line"] is None
    assert "#L1" not in row2["locator"]
    assert row2["source_locator"] == "docs/note.md#L9-L12"
    assert row2["locator_resolved"] is True
    assert row2["exact_line_resolved"] is False

    proc, unmapped = run_cli(
        "qmd-search", "--work-dir", str(work), "--collection", "probe",
        "--query", "unmapped", "--mode", "query", env=env,
    )
    assert proc.returncode == 0
    row3 = unmapped["results"][0]
    assert row3["source_locator"] is None
    assert row3["source"] is None
    assert row3["locator_resolved"] is False


def test_qmd_doctor_reports_ready_and_missing_configuration(tmp_path):
    fake = make_fake_qmd(tmp_path)
    cache = make_models(tmp_path)
    env = {"CKRS_QMD_BIN": str(fake), "CKRS_QMD_NODE": None}
    proc, body = run_cli(
        "qmd-doctor", "--cache-dir", str(cache), env=env,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert body["ok"] is True
    assert body["kind"] == "QMDDoctorResult"
    assert body["ready"] is True
    assert body["status"] == "READY"
    assert body["qmd"]["version"] == "2.9.0"
    assert body["qmd"]["version_matches_pin"] is True
    assert body["probe"]["exit"] == 0
    assert body["models"]["ready"] is True
    assert body["models"]["missing"] == []

    proc, missing = run_cli(
        "qmd-doctor", "--cache-dir", str(cache),
        env={"CKRS_QMD_BIN": None, "CKRS_QMD_NODE": None},
    )
    assert proc.returncode == 0
    assert missing["ok"] is True
    assert missing["ready"] is False
    assert missing["status"] == "QMD_BIN_MISSING"
    assert missing["qmd"]["bin"] is None


def test_capabilities_checks_qmd_node_requirement_and_version(tmp_path):
    fake = make_fake_qmd(tmp_path)
    proc, body = run_cli(
        "capabilities",
        env={"CKRS_QMD_BIN": str(fake), "CKRS_QMD_NODE": None},
    )
    assert proc.returncode == 0
    cap = next(c for c in body["capabilities"]
               if c["capability"] == "hybrid_semantic_qmd")
    assert cap["status"] == "AVAILABLE_CONFIGURED"
    assert "2.9.0" in cap["basis"]
    assert "qmd-doctor" in cap["basis"]

    # On Windows, a non-.cmd/.bat launcher requires a Node executable path.
    if os.name == "nt":
        js = tmp_path / "fake-qmd.js"
        js.write_text("// probe\n", encoding="utf-8")
        proc, blocked = run_cli(
            "capabilities",
            env={"CKRS_QMD_BIN": str(js), "CKRS_QMD_NODE": None},
        )
        assert proc.returncode == 0
        cap2 = next(c for c in blocked["capabilities"]
                    if c["capability"] == "hybrid_semantic_qmd")
        assert cap2["status"] == "BLOCKED_CONFIGURATION_MISSING"
        assert "CKRS_QMD_NODE" in cap2["basis"]


def test_cli_emits_utf8_json_under_cp950_strict():
    code = (
        "from ckrs_runtime.cli import _configure_utf8_stdio, _emit;"
        "_configure_utf8_stdio();"
        "_emit({'ok': True, 'text': '通过 ✓'})"
    )
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": str(SCRIPT_DIR),
        "PYTHONUTF8": "0",
        "PYTHONIOENCODING": "cp950:strict",
    }
    proc = subprocess.run(
        [sys.executable, "-B", "-c", code], env=env,
        capture_output=True, timeout=30, check=False,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    body = json.loads(proc.stdout.decode("utf-8"))
    assert body == {"ok": True, "text": "通过 ✓"}
