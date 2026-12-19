import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_aes(*args, expect=0):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    p = subprocess.run([sys.executable, "-m", "aes", *args], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    assert p.returncode == expect, f"rc={p.returncode} stdout={p.stdout} stderr={p.stderr}"
    return json.loads(p.stdout) if p.stdout.strip() else None


def test_cli_version_profile_doctor():
    v = run_aes("version")
    assert v["version"] == "0.1.0" and v["ambp_revision"] == "2026.12.19-r1" and v["profile"] == "aes-joint"
    prof = run_aes("profile", "show")
    assert prof["profile"]["lanes"]["shared_max_active_children"] == 3
    doc = run_aes("doctor")
    assert doc["ok"] is True and doc["checks"]["ambp_bundle"]["ok"] is True


def test_cli_host_probe_portable_fallback():
    tools = ["goals__get_goal", "multi_agent_v1__spawn_agent", "multi_agent_v1__send_input",
             "multi_agent_v1__wait_agent", "multi_agent_v1__close_agent"]
    r = run_aes("host-probe", "--tools-json", json.dumps(tools))
    assert r["ok"] is True and r["plan_available"] is False and r["plan_mode"] == "portable_execplan_fallback"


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


def test_cli_round_strategy_effect_flow(tmp_path):
    state = str(tmp_path / "state.db")
    deadline = str(time.time() + 600)
    base = ["--state", state, "--mission", "m1"]
    assert run_aes("round", "init", *base, "--binding", "b", "--deadline", deadline)["mission"]["state"] == "READY"
    r1 = run_aes("round", "begin", *base, "--binding", "b")
    assert r1["round"] == 1
    f1 = run_aes("round", "finish", *base, "--binding", "b", "--round", "1", "--candidate", "c1", "--outcome", "FAILED")
    assert f1["state"] == "READY"
    assert run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s1")["count"] == 1
    assert run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s2")["count"] == 2
    err = run_aes("strategy", "record", *base, "--root-cause", "R", "--strategy", "s3", expect=2)
    assert err["error"]["code"] == "STRATEGY_CAP"
    ef = ["--state", state]
    assert run_aes("effect", "begin", *ef, "--mission", "m1", "--effect-id", "e1", "--attempt-id", "a1")["state"] == "IN_FLIGHT"
    run_aes("effect", "unknown", *ef, "--effect-id", "e1", "--attempt-id", "a1", "--reason", "crash")
    blocked = run_aes("effect", "begin", *ef, "--mission", "m1", "--effect-id", "e1", "--attempt-id", "a2", expect=2)
    assert blocked["error"]["code"] == "UNKNOWN_BLOCKS_RECONCILE"
    rec = run_aes("effect", "reconcile", *ef, "--effect-id", "e1", "--outcome", "APPLIED", "--evidence", "receiver readback")
    assert rec["state"] == "APPLIED"
    st = run_aes("round", "status", *base)
    assert st["mission"]["rounds_used"] == 1


def test_runtime_has_no_pa_ases_or_ckrs_imports():
    for p in sorted((ROOT / "src" / "aes").glob("*.py")):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"(?m)^\s*(from|import)\s+(pa_ases|ckrs)\b", text), f"forbidden import in {p.name}"


def test_repo_does_not_modify_input_workspaces():
    # static guard: no code path writes to PA-ASES_Workspace / CKRS_Workspace
    txt = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "src" / "aes").glob("*.py"))
    assert "PA-ASES_Workspace" not in txt and "CKRS_Workspace" not in txt
