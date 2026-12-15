from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "plugin-dist" / "ckrs" / "scripts" / "ckrs.py"
OTHER = Path(__file__).resolve().parent / "fixtures" / "other-plugin"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def cli(*args: str):
    proc = subprocess.run([sys.executable, str(CLI), *args], cwd=str(ROOT),
                          env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60,
                          check=False)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def modify_other(tmp_path: Path, mutate_fn) -> Path:
    dst = tmp_path / "other-plugin-root"
    shutil.copytree(OTHER, dst)
    mutate_fn(dst)
    return dst


def test_clean_two_plugin_coexistence_single_primary_and_no_writes(tmp_path):
    out = tmp_path / "out"
    proc, body = cli("coexistence-check", "--ckrs-root", str(ROOT),
                     "--plugin-root", str(OTHER), "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    r = body["result"]
    assert r["status"] == "FIXTURE_CONCORDANCE_ONLY_NOT_HOST_VERIFIED"
    assert r["conflicts"] == []
    assert len(r["plugins"]) == 2
    assert r["host_session_verified"] is False
    assert r["active_primary_workflows"] == 0
    assert r["primary_workflow_owner"] is None
    assert r["rca_delegations"] == 0 and r["result_handoff"] is False
    assert r["shared_tools_reusable"] is False
    assert r["independent_workflow_ok"] is False
    assert r["unrelated_workflow_ok"] is False
    assert r["fixture_standalone_smoke_ok"] is True
    assert r["plugin_files_unchanged"] is True
    assert r["scope_classes"]["local_test"] == "TEST_ENV_ONLY"
    assert r["scope_classes"]["formal"] == "NOT_CLAIMED"
    assert (out / "coexistence-report.json").is_file()


def test_conflicts_duplicate_skill_plugin_hook_and_workflow_are_isolated(tmp_path):
    def add_dup_skill(root):
        p = root / "plugin-dist" / "other-plugin" / "skills" / "research"
        p.mkdir(parents=True)
        (p / "SKILL.md").write_text(
            "---\nname: research\ndescription: duplicate complete workflow\n---\nbody\n",
            encoding="utf-8")

    def add_hook(root):
        (root / "plugin-dist" / "other-plugin" / "hooks.json").write_text(
            json.dumps({"hooks": {"Stop": [{"command": "echo stop"}],
                                  "PreToolUse": [{"command": "echo pre"}],
                                  "SessionStart": [{"command": "echo start"}]}}),
            encoding="utf-8")

    def dup_name_and_full(root):
        man = root / "plugin-dist" / "other-plugin" / "plugin.json"
        d = json.loads(man.read_text(encoding="utf-8"))
        d["name"] = "ckrs"
        d["full_rca_workflow"] = True
        man.write_text(json.dumps(d, indent=2), encoding="utf-8")

    for label, mut, expected in [
        ("skill", add_dup_skill, "DUPLICATE_SKILL_NAME"),
        ("hook", add_hook, "GLOBAL_HOOK_CONFLICT"),
        ("name", dup_name_and_full, "DUPLICATE_PLUGIN_NAME"),
    ]:
        case_dir = tmp_path / label
        case_dir.mkdir()
        other = modify_other(case_dir, mut)
        before = {p.relative_to(other).as_posix():
                  p.read_bytes() for p in other.rglob("*") if p.is_file()}
        proc, body = cli("coexistence-check", "--ckrs-root", str(ROOT),
                         "--plugin-root", str(other), "--out",
                         str(case_dir / "out"))
        assert proc.returncode == 0
        r = body["result"]
        assert r["status"] == "CONFLICT_DETECTED"
        types = {c["type"] for c in r["conflicts"]}
        assert expected in types
        assert all(c["isolated"] is True for c in r["conflicts"])
        assert r["host_session_verified"] is False
        assert r["fixture_standalone_smoke_ok"] is True
        assert r["unrelated_workflow_ok"] is False
        assert r["plugin_files_unchanged"] is True
        after = {p.relative_to(other).as_posix():
                 p.read_bytes() for p in other.rglob("*") if p.is_file()}
        assert before == after
        if label == "hook":
            hook = next(c for c in r["conflicts"]
                        if c["type"] == "GLOBAL_HOOK_CONFLICT")
            assert {"Stop", "PreToolUse", "SessionStart"} <= set(hook["events"])
        if label == "name":
            assert "DUPLICATE_FULL_WORKFLOW" in types


def test_independence_without_pa_ases_runtime_and_other_project(tmp_path):
    out = tmp_path / "ind"
    proc, body = cli("independence-check", "--out", str(out))
    assert proc.returncode == 0 and body["ok"] is True
    r = body["result"]
    assert r["status"] == "INDEPENDENCE_VERIFIED_SMOKE_LIMITED"
    assert r["smoke_status"] == "LIMITED_BOOTSTRAP_ONLY"
    assert r["full_workflow_verified"] is False
    assert r["pa_ases_runtime_required"] is False
    assert r["pa_ases_imports_found"] == []
    assert r["isolated_python_version_ok"] is True
    assert r["isolated_workflow_ok"] is True
    assert r["other_project_research_ok"] is True
    assert r["environment_removed_pa_ases"] is True
    assert r["product_source_unchanged"] is True
    assert (out / "independence-report.json").is_file()
    assert not list((ROOT / "plugin-dist" / "ckrs").rglob("__pycache__"))


def test_dogfood_report_boundary_accepts_only_real_no_diff_and_rejects_flags(tmp_path):
    inp = tmp_path / "dogfood.json"
    inp.write_text(json.dumps({
        "notes": ["C01-C08 actual checkpoints recorded"],
        "pa_ases_upgraded": False,
        "artificial_bug_created": False,
        "borrow_ckrs_pass_as_pa_ases_j5": False,
        "j5_blocks_ckrs": False,
    }), encoding="utf-8")
    out = tmp_path / "out"
    proc, body = cli("dogfood-report", "--input", str(inp), "--out", str(out))
    assert proc.returncode == 0 and body["ok"] is True
    r = body["result"]
    assert r["dogfood_decision"] == "DOGFOOD_ONLY_NO_PA_ASES_DIFF"
    assert r["pa_ases_upgraded"] is False
    assert r["artificial_bug_created"] is False
    assert r["pa_ases_self_bootstrap_claim"] is False
    assert r["j5_blocks_ckrs"] is False
    assert r["scope_classes"]["local_test"] == "TEST_ENV_ONLY"
    assert r["scope_classes"]["formal"] == "NOT_CLAIMED"
    bad_flags = [
        "pa_ases_upgraded", "artificial_bug_created",
        "borrow_ckrs_pass_as_pa_ases_j5", "j5_blocks_ckrs",
    ]
    for flag in bad_flags:
        bad = tmp_path / f"{flag}.json"
        bad.write_text(json.dumps({flag: True}), encoding="utf-8")
        proc, body = cli("dogfood-report", "--input", str(bad))
        assert proc.returncode != 0
        assert body["result"]["dogfood_decision"] == "DOGFOOD_BOUNDARY_VIOLATION"
        assert flag in body["result"]["boundary_violations"]
