"""Host plugin-cache drift must be a machine-checkable observable."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check-plugin-drift.py"

spec = importlib.util.spec_from_file_location("check_plugin_drift", SCRIPT)
drift = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = drift
spec.loader.exec_module(drift)


def write(root: Path, relative: str, text: str = "x\n") -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_pair(tmp_path: Path) -> tuple[Path, Path]:
    installed = tmp_path / "installed"
    source = tmp_path / "source"
    for name in ("plugin.json", "skills/demo/SKILL.md", "nested/deep/a.txt"):
        write(installed, name, f"{name}\n")
        write(source, name, f"{name}\n")
    return installed, source


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


def test_identical_trees_report_ok_and_exit_zero(tmp_path):
    installed, source = make_pair(tmp_path)
    report = drift.compare(installed, source)
    assert report["ok"] is True
    assert report["missing"] == []
    assert report["extra"] == []
    assert report["changed"] == []
    assert report["counts"] == {
        "installed_files": 3,
        "source_files": 3,
        "missing": 0,
        "extra": 0,
        "changed": 0,
    }

    proc = run_cli("--installed", str(installed), "--source", str(source))
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["ok"] is True


def test_changed_file_is_reported_and_exits_two(tmp_path):
    installed, source = make_pair(tmp_path)
    write(source, "skills/demo/SKILL.md", "changed\n")

    report = drift.compare(installed, source)
    assert report["ok"] is False
    assert report["changed"] == ["skills/demo/SKILL.md"]
    assert report["missing"] == []
    assert report["extra"] == []

    proc = run_cli("--installed", str(installed), "--source", str(source))
    assert proc.returncode == 2, proc.stderr
    assert json.loads(proc.stdout)["changed"] == ["skills/demo/SKILL.md"]


def test_source_only_file_is_missing(tmp_path):
    installed, source = make_pair(tmp_path)
    write(source, "skills/only-in-source.md")

    report = drift.compare(installed, source)
    assert report["ok"] is False
    assert report["missing"] == ["skills/only-in-source.md"]
    assert report["extra"] == []
    assert report["changed"] == []


def test_installed_only_file_is_extra(tmp_path):
    installed, source = make_pair(tmp_path)
    write(installed, "stale-cache-entry.md")

    report = drift.compare(installed, source)
    assert report["ok"] is False
    assert report["missing"] == []
    assert report["extra"] == ["stale-cache-entry.md"]
    assert report["changed"] == []


def test_ignored_files_do_not_count(tmp_path):
    installed, source = make_pair(tmp_path)
    write(installed, "install-receipt.json", "{}\n")
    write(installed, ".codex-remote-plugin-install.json", "{}\n")
    write(installed, ".codex-plugin/plugin.json", "{}\n")
    write(installed, "__pycache__/x.pyc", "bytecode\n")

    report = drift.compare(installed, source)
    assert report["ok"] is True
    assert report["counts"]["installed_files"] == 3
    assert report["missing"] == []
    assert report["extra"] == []
    assert report["changed"] == []


def test_missing_path_exits_one(tmp_path):
    installed, source = make_pair(tmp_path)
    absent = tmp_path / "does-not-exist"

    proc = run_cli("--installed", str(absent), "--source", str(source))
    assert proc.returncode == 1, proc.stderr
    assert json.loads(proc.stdout)["ok"] is False

    proc = run_cli("--installed", str(installed), "--source", str(absent))
    assert proc.returncode == 1, proc.stderr


def test_library_compare_refuses_missing_root():
    path = Path(__file__).resolve().parents[1] / "scripts" / "check-plugin-drift.py"
    spec = importlib.util.spec_from_file_location("drift_lib", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    with pytest.raises(ValueError):
        module.compare(Path("definitely-absent-a"), Path("definitely-absent-b"))
