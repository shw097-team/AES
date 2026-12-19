"""Relocation/self-sufficiency regression tests for the packaged plugin.

The installed plugin must not read the development repository's config tree or
guess a product root from its cache location. These tests copy only
plugin-dist/ckrs to an unrelated directory and run real CLI entry points.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


PRODUCT = Path(__file__).resolve().parents[2]
PLUGIN = PRODUCT / "plugin-dist" / "ckrs"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
ENV.pop("CKRS_PRODUCT_ROOT", None)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): _sha(p)
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_bundled_config_is_byte_identical_to_product_config():
    bundled = PLUGIN / "config" / "ckrs"
    assert bundled.is_dir()
    product_config = _tree(PRODUCT / "config" / "ckrs")
    bundled_config = _tree(bundled)
    # dependencies.json lives at the plugin root (one runtime copy); all other
    # runtime policy/registry/config files are byte-identical bundled copies.
    assert "dependencies.json" not in bundled_config
    assert bundled_config == {k: v for k, v in product_config.items()
                              if k != "dependencies.json"}
    assert _sha(PLUGIN / "dependencies.json") == _sha(
        PRODUCT / "config" / "ckrs" / "dependencies.json")


def test_moved_plugin_runs_three_skill_entries_without_dev_repo(tmp_path):
    moved = tmp_path / "relocated" / "ckrs"
    shutil.copytree(PLUGIN, moved)
    cli = moved / "scripts" / "ckrs.py"

    def run(*args: str, timeout: int = 45):
        proc = subprocess.run(
            [sys.executable, "-B", str(cli), *map(str, args)],
            cwd=str(tmp_path), env=ENV, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=False)
        try:
            body = json.loads(proc.stdout)
        except Exception:  # noqa: BLE001
            body = None
        return proc, body

    version = json.loads((moved / "plugin.json").read_text(encoding="utf-8"))["version"]
    proc, body = run("version")
    assert proc.returncode == 0 and body["version"] == version
    assert body["dependency_metadata_source"] == str(moved / "dependencies.json")
    assert Path(body["plugin_root"]).resolve() == moved.resolve()

    # Research entry: bundled specialist registry and U1 policy.
    proc, body = run("specialists")
    assert proc.returncode == 0 and body["ok"] is True
    assert "repo" in body["wired"] and "deep" in body["wired"]
    proc, body = run("web-fetch", "--url", "https://disallowed.invalid/")
    assert proc.returncode == 3 and body["reason"] == "HOST_NOT_ALLOWED"
    assert "SOURCE_MISSING" not in (proc.stdout + proc.stderr)
    brief_out = tmp_path / "brief.json"
    proc, body = run(
        "brief", "--question", "請測試搬移後研究入口",
        "--scope-json", json.dumps({"scope_id": "relocated", "allowed_sources": []}),
        "--out", str(brief_out))
    assert proc.returncode == 0 and body["ok"] is True and brief_out.is_file()

    # Knowledge entry: parser defaults stay inside the moved plugin.
    note = tmp_path / "note.txt"
    note.write_text("relocated plugin ALPHA-7419 中文\n", encoding="utf-8")
    proc, body = run("parse", "--path", str(note))
    assert proc.returncode == 0 and body["ok"] is True
    assert body["document"]["parse_status"] == "COMPLETE"
    parse_out = tmp_path / "parse-out"
    proc, body = run("parse", "--path", str(note), "--out", str(parse_out))
    assert proc.returncode == 0 and (parse_out / "document.json").is_file()

    # Technical investigation entry: engineering research works on an isolated
    # project with no product test fixture dependency.
    project = tmp_path / "project"
    project.mkdir()
    (project / "README.md").write_text("# project\n", encoding="utf-8")
    request = tmp_path / "engineering.json"
    request.write_text(json.dumps({
        "project_name": "p", "project_path": str(project),
        "question": "requirements", "options": [{"name": "alpha"}, {"name": "beta"}],
    }), encoding="utf-8")
    proc, body = run(
        "engineering-research", "--non-research-atomic",
        "--input", str(request))
    assert proc.returncode == 0 and body["result"]["status"] == "CANDIDATE_READY"

    # Independence smoke must scan only the relocated plugin and stay green.
    indep = tmp_path / "independence"
    proc, body = run("independence-check", "--out", str(indep))
    assert proc.returncode == 0
    assert body["result"]["status"] == "INDEPENDENCE_VERIFIED_SMOKE_LIMITED"
    assert body["result"]["pa_ases_imports_found"] == []


def test_moved_plugin_still_fails_closed_for_rlm_without_receipt(tmp_path):
    moved = tmp_path / "isolated" / "ckrs"
    shutil.copytree(PLUGIN, moved)
    corpus = tmp_path / "corpus.md"
    corpus.write_text("sample corpus line\n", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, "-B", str(moved / "scripts" / "ckrs.py"), "rlm",
         "--corpus", str(corpus), "--query", "sample"],
        cwd=str(tmp_path), env=ENV, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30, check=False)
    body = json.loads(proc.stdout)
    assert proc.returncode == 3
    assert body["error"]["code"] == "RLM_PROVIDER_NOT_INSTALLED"
    assert body["qualified"] is False
