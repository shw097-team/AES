import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _test_path_env():
    """Test-only PATH shim so subprocess CLI host-probe sees an observable
    local codex command on CI runners (this is a real local process probe, not
    a production env flag and not host attestation)."""
    env = os.environ.copy()
    shim = Path(tempfile.gettempdir()) / "aes-test-codex-shim"
    shim.mkdir(parents=True, exist_ok=True)
    codex = shim / "codex"
    if not codex.exists():
        codex.write_text("#!/bin/sh\necho codex-cli 9.9.9\n", encoding="utf-8")
        try:
            codex.chmod(0o755)
        except OSError:
            pass
    env["PATH"] = str(shim) + os.pathsep + env.get("PATH", "")
    return env


def run_aes(*args, expect=0):
    env = _test_path_env()
    env["PYTHONPATH"] = str(ROOT / "src")
    p = subprocess.run([sys.executable, "-m", "aes", *args], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    assert p.returncode == expect, f"rc={p.returncode} stdout={p.stdout} stderr={p.stderr}"
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_cli_version_profile_doctor():
    v = run_aes("version")
    assert v["version"] == "1.0.0" and v["ambp_revision"] == "2026.12.23-r14" and v["profile"] == "aes-joint"
    prof = run_aes("profile", "show")
    assert prof["profile"]["lanes"]["shared_max_active_children"] == 3
    assert prof["profile"]["activation"]["require_lane_matrix_for_modes"] == ["M1", "M2", "M3", "M4"]
    doc = run_aes("doctor")
    assert doc["ok"] is True and doc["checks"]["ambp_bundle"]["ok"] is True
    assert doc["checks"]["ckrs_live_binding"]["status"] == "NOT_PROVIDED"


def test_cli_doctor_live_ckrs_binding(tmp_path):
    plugin = tmp_path / "ckrs"
    scripts = plugin / "scripts"
    scripts.mkdir(parents=True)
    script = scripts / "ckrs.py"

    def write(version, tree):
        script.write_text(
            "import json\n"
            f"print(json.dumps({{'name':'ckrs','version':{version!r},"
            f"'plugin_tree_sha256':{tree!r},'runtime_dependency_on_pa_ases':False}}))\n",
            encoding="utf-8",
        )

    write("0.7.0", "266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b")
    ok = run_aes("doctor", "--ckrs-root", str(plugin))
    assert ok["ok"] is True
    assert ok["checks"]["ckrs_live_binding"]["status"] == "VERIFIED_READBACK"
    assert ok["checks"]["ckrs_live_binding"]["tree_variant"] is None

    # An official ZIP extracts as LF, so CKRS's own version CLI reports the
    # LF-normalized pinned tree. Doctor must accept that exact pinned variant.
    write("0.7.0", "4d208cb9c9727dde6f000047b45cd070e6734855ac3a8ed510937aa536aaa2bb")
    lf_ok = run_aes("doctor", "--ckrs-root", str(plugin))
    assert lf_ok["ok"] is True
    assert lf_ok["checks"]["ckrs_live_binding"]["status"] == "VERIFIED_READBACK"
    assert lf_ok["checks"]["ckrs_live_binding"]["tree_variant"] == "LF_NORMALIZED_OFFICIAL_ZIP"

    write("0.5.2", "c" * 64)
    bad = run_aes("doctor", "--ckrs-root", str(plugin), expect=1)
    assert bad["ok"] is False
    assert bad["checks"]["ckrs_live_binding"]["ok"] is False
    assert bad["checks"]["ckrs_live_binding"]["status"] == "BINDING_MISMATCH"

    script.write_text(
        "import json\n"
        "print(json.dumps({'name':'evil','version':'0.7.0','plugin_tree_sha256':"
        "'266f35a8d579ba48bb667f7e7101d6f627ef1852d0e895259edb031995924f7b',"
        "'runtime_dependency_on_pa_ases':False}))\n",
        encoding="utf-8",
    )
    bad_name = run_aes("doctor", "--ckrs-root", str(plugin), expect=1)
    assert bad_name["checks"]["ckrs_live_binding"]["status"] == "BINDING_MISMATCH"

    script.write_text(
        "import json\nprint(json.dumps(['not','object']))\n", encoding="utf-8")
    bad_json = run_aes("doctor", "--ckrs-root", str(plugin), expect=1)
    assert bad_json["checks"]["ckrs_live_binding"]["status"] == "CLI_JSON_INVALID"


def test_cli_host_probe_portable_fallback():
    tools = ["goals__get_goal", "multi_agent_v1__spawn_agent", "multi_agent_v1__send_input",
             "multi_agent_v1__wait_agent", "multi_agent_v1__close_agent"]
    r = run_aes("host-probe", "--tools-json", json.dumps(tools))
    assert r["ok"] is True and r["plan_available"] is False and r["plan_mode"] == "portable_execplan_fallback"


def test_cli_usage_errors_are_json_exit2():
    r = run_aes("plan", expect=2)
    assert r["ok"] is False and r["error"]["code"] == "BAD_ARGUMENTS"
    r2 = run_aes("plan", "validate", expect=2)
    assert r2["ok"] is False and r2["error"]["code"] == "BAD_ARGUMENTS"
    r3 = run_aes("bogus-command", expect=2)
    assert r3["ok"] is False and r3["error"]["code"] == "BAD_ARGUMENTS"


def test_cli_plan_validate_ok_and_error(tmp_path):
    plan = {
        "plan_id": "p1", "plan_version": 1, "goal_id": "g1", "status": "ACTIVE",
        "change_reason": "init",
        "tasks": [
            {"id": "t1", "depends_on": [], "lane": "lane-1", "write_scope": ["src/a"], "expected": "ok"},
            {"id": "t2", "depends_on": [], "lane": "lane-2", "write_scope": ["src/b"], "expected": "ok"},
        ],
    }
    p = tmp_path / "plan.json"
    p.write_text(json.dumps(plan), encoding="utf-8")
    r = run_aes("plan", "validate", "--plan", str(p))
    assert r["ok"] is True and r["lane_count"] == 2
    plan["tasks"][1]["write_scope"] = ["src/a"]
    p.write_text(json.dumps(plan), encoding="utf-8")
    err = run_aes("plan", "validate", "--plan", str(p), expect=2)
    assert err["error"]["code"] == "WRITE_SCOPE_OVERLAP"


def _activation_files(tmp_path):
    tools = ["goals__get_goal", "multi_agent_v1__spawn_agent", "multi_agent_v1__send_input",
             "multi_agent_v1__wait_agent", "multi_agent_v1__close_agent"]
    host = tmp_path / "host.json"
    run_aes("host-probe", "--tools-json", json.dumps(tools), "--out", str(host))
    goal = {
        "goal_id": "goal-1", "mission_id": "demo-m1", "objective": "upgrade",
        "constraints": ["read-only inputs"], "verification": ["pytest"],
        "stop_conditions": ["3 iterations"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:aes-v02", "source": "PORTABLE_GOAL",
    }
    plan = {
        "plan_id": "plan-1", "plan_version": 1, "goal_id": "goal-1", "status": "ACTIVE",
        "change_reason": "upgrade", "tasks": [
            {"id": "t1", "depends_on": [], "lane": "lane-1", "write_scope": ["src/a"], "expected": "ok"},
            {"id": "t2", "depends_on": [], "lane": "lane-2", "write_scope": ["src/b"], "expected": "ok"},
        ],
    }
    lanes = [
        {"lane_id": "lane-1", "role": "researcher", "write_scope": ["src/a"], "read_only": True,
         "canonical_writer": False, "worktree": "../wt-1", "base_commit": "a" * 40},
        {"lane_id": "lane-2", "role": "researcher", "write_scope": ["src/b"], "read_only": True,
         "canonical_writer": False, "worktree": "../wt-2", "base_commit": "a" * 40},
    ]
    gp, pp, lp = tmp_path / "goal.json", tmp_path / "execplan.json", tmp_path / "lanes.json"
    gp.write_text(json.dumps(goal), encoding="utf-8")
    pp.write_text(json.dumps(plan), encoding="utf-8")
    lp.write_text(json.dumps(lanes), encoding="utf-8")
    return host, gp, pp, lp, plan


def test_cli_activation_gate_flow(tmp_path):
    host, gp, pp, lp, plan = _activation_files(tmp_path)
    state = str(tmp_path / "state.db")
    deadline = str(time.time() + 600)
    run_aes("round", "init", "--state", state, "--mission", "demo-m1", "--binding", "b",
            "--deadline", deadline, "--goal-key", "1" * 64)
    refused = run_aes("round", "begin", "--state", state, "--mission", "demo-m1", "--binding", "b", expect=2)
    assert refused["error"]["code"] == "ACTIVATION_REQUIRED"
    lanes_ok = run_aes("lanes", "validate", "--lanes", str(lp), "--ckrs-full")
    assert lanes_ok["ok"] is True and lanes_ok["lane_count"] == 2
    act_file = tmp_path / "activation.json"
    act = run_aes("activation", "validate", "--mode", "M2", "--goal-card", str(gp), "--plan", str(pp),
                  "--host-receipt", str(host), "--lanes", str(lp), "--mission-id", "demo-m1",
                  "--state", state, "--out", str(act_file))
    assert act["ok"] is True and act["registered"]["reused"] is False
    assert act["activation"]["mode"] == "M2" and act_file.is_file()
    # a second, different plan activation is rejected as a second active plan
    plan2 = dict(plan, change_reason="changed-plan")
    pp2 = tmp_path / "execplan2.json"
    pp2.write_text(json.dumps(plan2), encoding="utf-8")
    conflict = run_aes("activation", "validate", "--mode", "M2", "--goal-card", str(gp), "--plan", str(pp2),
                       "--host-receipt", str(host), "--lanes", str(lp), "--mission-id", "demo-m1",
                       "--state", state, expect=2)
    assert conflict["error"]["code"] == "ACTIVATION_CONFLICT"
    begin = run_aes("round", "begin", "--state", state, "--mission", "demo-m1", "--binding", "b")
    assert begin["round"] == 1 and begin["activation_id"] == act["activation"]["activation_id"]
    st = run_aes("round", "status", "--state", state, "--mission", "demo-m1")
    assert len(st["activations"]) == 1


def test_cli_round_strategy_effect_flow(tmp_path):
    state = str(tmp_path / "state.db")
    deadline = str(time.time() + 600)
    base = ["--state", state, "--mission", "m1"]
    assert run_aes("round", "init", *base, "--binding", "b", "--deadline", deadline,
                   "--goal-key", "2" * 64)["mission"]["state"] == "READY"
    act = run_aes("activation", "validate", "--mode", "M0", "--mission-id", "m1", "--state", state)
    assert act["ok"] is True and act["activation"]["mode"] == "M0"
    r1 = run_aes("round", "begin", *base, "--binding", "b")
    assert r1["round"] == 1
    f1 = run_aes("round", "finish", *base, "--binding", "b", "--round", "1", "--candidate", "c1", "--outcome", "FAILED")
    assert f1["state"] == "READY"
    assert run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s1")["count"] == 1
    assert run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s2")["count"] == 2
    err = run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s3", expect=2)
    assert err["error"]["code"] == "STRATEGY_CAP"
    ef = ["--state", state, "--mission", "m1"]
    assert run_aes("effect", "begin", *ef, "--effect-id", "e1", "--attempt-id", "a1")["state"] == "IN_FLIGHT"
    run_aes("effect", "unknown", *ef, "--effect-id", "e1", "--attempt-id", "a1", "--reason", "crash")
    blocked = run_aes("effect", "begin", *ef, "--effect-id", "e1", "--attempt-id", "a2", expect=2)
    assert blocked["error"]["code"] == "UNKNOWN_BLOCKS_RECONCILE"
    rec = run_aes("effect", "reconcile", *ef, "--effect-id", "e1", "--outcome", "APPLIED", "--evidence", "receiver readback")
    assert rec["state"] == "APPLIED"
    missing_mission = run_aes("effect", "status", "--state", state, "--effect-id", "e1", expect=2)
    assert missing_mission["error"]["code"] == "BAD_ARGUMENTS"
    st = run_aes("round", "status", *base)
    assert st["mission"]["rounds_used"] == 1


def test_runtime_has_no_pa_ases_or_ckrs_imports():
    for p in sorted((ROOT / "src" / "aes").glob("*.py")):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"(?m)^\s*(from|import)\s+(pa_ases|ckrs)\b", text), f"forbidden import in {p.name}"


def test_repo_does_not_modify_input_workspaces():
    txt = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / "aes").glob("*.py"))
    assert "PA-ASES_Workspace" not in txt and "CKRS_Workspace" not in txt
