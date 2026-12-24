"""R25: a new-project DAG executes through a project-specific TaskRef registry."""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.bundle import build_bundle, import_bundle

PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}


def run_cli(*args):
    env = {"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"), "PYTHONUTF8": "1"}
    return subprocess.run([sys.executable, "-m", "pa_ases", *args],
                          capture_output=True, text=True, env=env)


def test_new_project_taskref_registry(tmp_path):
    dag = [
        {"task_id": "T01", "depends_on": "", "expected": "create base file"},
        {"task_id": "T02", "depends_on": "T01", "expected": "append derived file"},
    ]
    bundle = build_bundle(
        tmp_path / "bundle",
        mission_id="bmk-local-cli",
        revision="2026.12.08-bmk-1",
        base_ref="none",
        target_ref="refs/heads/main",
        acceptance_ref="cw-fixture/1",
        scope_ref="cw-fixture/1",
        packs=PACKS,
        dag_rows=dag,
        source_refs=[{"turn": "T1", "role": "explicit"}],
    )
    root = tmp_path / "exec"
    import_bundle(tmp_path / "bundle", root, formal=False)
    sources = {
        "mission_id": "bmk-local-cli",
        "turns": [{"id": "T1", "role": "explicit", "text": "build bmk"}],
        "requirements": [],
        "dag": dag,
    }
    (tmp_path / "sources.json").write_text(json.dumps(sources), encoding="utf-8")
    registry = tmp_path / "registry_bmk.py"
    registry.write_text(
        "def registry(tc):\n"
        "    def t01(row):\n"
        "        out = tc.root / 'build' / 'a.txt'\n"
        "        out.parent.mkdir(parents=True, exist_ok=True)\n"
        "        out.write_text('A', encoding='utf-8')\n"
        "        return {'ok': True, 'path': 'build/a.txt'}\n"
        "    def t02(row):\n"
        "        base = (tc.root / 'build' / 'a.txt').read_text(encoding='utf-8')\n"
        "        (tc.root / 'build' / 'b.txt').write_text(base + 'B', encoding='utf-8')\n"
        "        return {'ok': True, 'value': 'AB'}\n"
        "    return {'T01': t01, 'T02': t02}\n",
        encoding="utf-8",
    )
    result = run_cli("execute", "--root", str(root), "--sources", str(tmp_path / "sources.json"),
                     "--registry", str(registry), "--max-tasks", "2")
    assert result.returncode == 0, result.stderr
    doc = json.loads(result.stdout)
    assert doc["status"] == "COMPLETE"
    assert (root / "build" / "a.txt").read_text(encoding="utf-8") == "A"
    assert (root / "build" / "b.txt").read_text(encoding="utf-8") == "AB"
    again = run_cli("execute", "--root", str(root), "--sources", str(tmp_path / "sources.json"),
                    "--registry", str(registry), "--max-tasks", "2")
    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout)["status"] == "COMPLETE"
