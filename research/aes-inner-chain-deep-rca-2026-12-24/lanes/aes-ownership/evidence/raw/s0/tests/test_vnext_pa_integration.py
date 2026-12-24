import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from aes import orchestrator, plan_registry
from aes.orchestration import probe_host, validate_goal_card

ROOT = Path(__file__).resolve().parents[1]
PA_ROOT = ROOT.parent / "AES-PA-ASES"


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def setup_aes(tmp_path, mission="m-pa", task_ids=("T01", "T02")):
    state = tmp_path / "aes-state.db"
    goal = {
        "goal_id": "g-pa", "mission_id": mission, "objective": "PA gate test",
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:pa", "source": "PORTABLE_GOAL",
    }
    gc = validate_goal_card(goal)
    tasks = [
        {"task_id": task_ids[0], "depends_on": [], "lane_id": "lane-1",
         "write_scope": ["src/a/file.py"], "expected": "ok", "input_digest": "1" * 64,
         "acceptance_ref": "AC-AES-52", "rollback_ref": "git-revert"},
        {"task_id": task_ids[1], "depends_on": [], "lane_id": "lane-2",
         "write_scope": ["src/b/file.py"], "expected": "ok", "input_digest": "2" * 64,
         "acceptance_ref": "AC-AES-53", "rollback_ref": "git-revert"},
    ]
    imp = plan_registry.import_native_plan(
        state, mission, gc, {"plan_id": "p-pa", "goal_id": "g-pa",
                             "change_reason": "init", "tasks": tasks})
    host = probe_host(["goals__get_goal", "multi_agent_v1__spawn_agent",
                       "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
                       "multi_agent_v1__close_agent", "update_plan"])
    lanes = [
        {"lane_id": "lane-1", "role": "implementer", "write_scope": ["src/a"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-1",
         "base_commit": "a" * 40},
        {"lane_id": "lane-2", "role": "implementer", "write_scope": ["src/b"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-2",
         "base_commit": "a" * 40},
    ]
    act = orchestrator.activate(state, mission, "M2", goal_binding=imp["goal_binding"],
                                plan=imp["plan_revision"], lanes=lanes,
                                host_receipt=host)["activation"]
    grants = []
    for _ in task_ids:
        t = orchestrator.issue_ticket(state, mission, act)
        assert t["ticket"] is not None
        g = orchestrator.issue_grant(state, t["ticket"])["grant"]
        grants.append(g)
    return state, grants


def make_pa_root(tmp_path, name="pa-root"):
    root = tmp_path / name
    root.mkdir(parents=True)
    write_json(root / "current.json", {
        "scope_state": "OPEN", "dag_ref": "dag.tsv", "bundle_digest": "a" * 64,
    })
    (root / "dag.tsv").write_text(
        "task_id\tdepends_on\twrite_scope\texpected\n"
        "T01\t\tsrc/a/file.py\tdone\n"
        "T02\t\tsrc/b/file.py\tdone\n", encoding="utf-8")
    write_json(root / "sources.json", {"mission_id": "m-pa"})
    ran = []
    for tid in ("T01", "T02"):
        p = root / f"ran-{tid}.txt"
        ran.append((tid, p))
    reg = root / "registry.py"
    reg.write_text(
        "from pathlib import Path\n"
        "def _f(tid, path):\n"
        "    def fn(row):\n"
        "        Path(path).write_text('ran ' + tid, encoding='utf-8')\n"
        "        return {'ok': True, 'task': tid}\n"
        "    return fn\n"
        f"TASKS={{'T01': _f('T01', r'{ran[0][1]}'), 'T02': _f('T02', r'{ran[1][1]}')}}\n",
        encoding="utf-8")
    return root, reg, ran


def trusted_aes_root(tmp_path):
    """Copy the AES runtime into a test-owned directory with trusted ACL.

    The managed workspace grants write ACEs to sandbox groups, which the
    fail-closed APPROVED_ROOT check must reject.  A temp copy has only
    current-user/system/admin/capability ACEs and is suitable for integration.
    """
    root = tmp_path / "trusted-aes"
    shutil.copytree(ROOT / "src", root / "src")
    return root


def run_pa(*args, env_extra=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PA_ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, "-B", "-m", "pa_ases", *map(str, args)],
                          cwd=str(PA_ROOT), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=120)


def _find_files(root: Path, name: str):
    base = str(root)
    if os.name == "nt":
        base = "\\\\?\\" + os.path.abspath(base)
    found = []
    for dirpath, _dirs, files in os.walk(base):
        if name in files:
            found.append(Path(dirpath) / name)
    return found


def test_pa_strict_execute_calls_aes_gate_per_task_and_writes_subordinate_checkpoint(tmp_path):
    if not (PA_ROOT / "src" / "pa_ases").is_dir():
        import pytest
        pytest.skip("AES-PA-ASES sibling absent")
    state, grants = setup_aes(tmp_path)
    trusted = trusted_aes_root(tmp_path)
    pa_root, reg, ran = make_pa_root(tmp_path)
    grant_file = write_json(tmp_path / "grants.json", {"grants": grants})
    p = run_pa("execute", "--root", pa_root, "--sources", pa_root / "sources.json",
               "--registry", reg, "--aes-root", trusted, "--grant", grant_file,
               "--approved-state-db", state, "--approved-aes-root", trusted)
    assert p.returncode == 0, f"stdout={p.stdout} stderr={p.stderr}"
    out = json.loads(p.stdout)
    assert out["status"] == "COMPLETE"
    assert all(path.is_file() for _, path in ran)
    assert (pa_root / "state" / "strict.json").is_file()
    cps = _find_files(pa_root / "state" / "strict", "task-T01.json")
    cps2 = _find_files(pa_root / "state" / "strict", "task-T02.json")
    assert len(cps) == 1 and len(cps2) == 1
    cp = json.loads(cps[0].read_text(encoding="utf-8"))
    assert cp["kind"] == "PAASES_SUBORDINATE_CHECKPOINT"
    for key in ("grant_id", "lease_id", "attempt_id", "receipt_digest", "raw_receipt_ref"):
        assert cp.get(key), key
    raw_cp = Path(cp["raw_receipt_ref"] if Path(cp["raw_receipt_ref"]).is_absolute()
                  else pa_root / "state" / cp["raw_receipt_ref"])
    raw_str = str(raw_cp)
    if os.name == "nt":
        raw_str = "\\\\?\\" + os.path.abspath(raw_str)
    assert os.path.isfile(raw_str)
    # strict root forbids PA-local reconcile
    rec = run_pa("reconcile", "--root", pa_root, "--task", "T01",
                 "--outcome", "NOT_APPLIED", "--evidence", "self")
    assert rec.returncode == 2
    assert "STRICT_RECONCILE_FORBIDDEN" in (rec.stdout + rec.stderr)


def test_pa_strict_gate_deny_has_zero_effect_and_no_state(tmp_path):
    if not (PA_ROOT / "src" / "pa_ases").is_dir():
        import pytest
        pytest.skip("AES-PA-ASES sibling absent")
    state, grants = setup_aes(tmp_path, mission="m-pa-deny")
    trusted = trusted_aes_root(tmp_path)
    # stop revokes all grants -> startup verify must DENY
    orchestrator.stop(state, "m-pa-deny", "test deny")
    pa_root, reg, ran = make_pa_root(tmp_path, name="pa-root-deny")
    grant_file = write_json(tmp_path / "grants-deny.json", {"grants": grants})
    p = run_pa("execute", "--root", pa_root, "--sources", pa_root / "sources.json",
               "--registry", reg, "--aes-root", trusted, "--grant", grant_file,
               "--approved-state-db", state, "--approved-aes-root", trusted)
    assert p.returncode == 2, f"stdout={p.stdout} stderr={p.stderr}"
    assert "AES_VERIFY_GRANT_DENIED" in (p.stdout + p.stderr)
    assert not (pa_root / "state").exists()
    assert not (pa_root / "artifacts").exists()
    assert all(not path.exists() for _, path in ran)
    # unpaired args are refused exit 2 before any effect
    p2 = run_pa("execute", "--root", pa_root, "--sources", pa_root / "sources.json",
                "--registry", reg, "--aes-root", trusted,
                "--approved-state-db", state, "--approved-aes-root", trusted)
    assert p2.returncode == 2 and "STRICT_GATE_ARGS_REQUIRED" in (p2.stdout + p2.stderr)
