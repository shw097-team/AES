import json
import os
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from aes.orchestration import canonical_digest, validate_goal_card

ROOT = Path(__file__).resolve().parents[1]


def run_aes(*args, expect=0):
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
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    p = subprocess.run([sys.executable, "-B", "-m", "aes", *map(str, args)],
                       cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                       env=env, timeout=60)
    assert p.returncode == expect, f"args={args} rc={p.returncode} out={p.stdout} err={p.stderr}"
    return json.loads(p.stdout)


def write_json(path: Path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def test_vnext_cli_full_control_plane_flow(tmp_path):
    mission = "m-cli"
    goal = {
        "goal_id": "g-cli", "mission_id": mission, "objective": "cli flow",
        "constraints": ["TEST_ENV_ONLY"], "verification": ["pytest"],
        "stop_conditions": ["3 rounds"], "acceptance_ref": "AMBP/acceptance/cases.tsv",
        "scope_ref": "scope:cli", "source": "PORTABLE_GOAL",
    }
    gc = validate_goal_card(goal)
    goal_file = write_json(tmp_path / "goal.json", goal)
    plan = {
        "plan_id": "p-cli", "goal_id": "g-cli", "change_reason": "initial",
        "tasks": [
            {"task_id": "t1", "depends_on": [], "lane_id": "lane-1",
             "write_scope": ["src/a/file.py"], "expected": "ok", "input_digest": "1" * 64,
             "acceptance_ref": "AC-AES-52", "rollback_ref": "git-revert"},
            {"task_id": "t2", "depends_on": ["t1"], "lane_id": "lane-2",
             "write_scope": ["src/b/file.py"], "expected": "ok", "input_digest": "2" * 64,
             "acceptance_ref": "AC-AES-53", "rollback_ref": "git-revert"},
        ],
    }
    plan_file = write_json(tmp_path / "plan.json", plan)
    raw = {
        "schema_version": 1, "kind": "CODEX_NATIVE_GOAL_PLAN_RAW_EXPORT",
        "source_interface": "codex.native.goal_plan.export.v1",
        "host_family": "codex", "host_version": "0.164.0",
        "observed_at": "2026-12-20T02:00:00Z", "exported_at": "2026-12-20T02:00:00Z",
        "raw_payload": {"goal": {"goal_id": "g-cli", "goal_digest": gc["canonical_digest"],
                                 "ref": "native-goal-cli"}},
    }
    raw_file = write_json(tmp_path / "raw.json", raw)
    # use current clock? host_adapter freshness uses real now; set observed_at to now
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raw["observed_at"] = raw["exported_at"] = now
    write_json(raw_file, raw)
    hb_file = tmp_path / "host-binding.json"
    hb = run_aes("host", "bind-native", "--raw", raw_file, "--goal-card", goal_file,
                 "--out", hb_file)
    assert hb["kind"] == "NATIVE_BINDING_RECEIPT" and hb["evidence_class"] == "HOST_RAW_VERIFIED_LOCAL"
    state = tmp_path / "state.db"
    imported = run_aes("plan", "import-native", "--state", state, "--mission", mission,
                       "--goal-card", goal_file, "--plan", plan_file,
                       "--host-binding", hb_file, "--out", tmp_path / "import.json")
    assert imported["ok"] and imported["plan_revision"]["revision"] == 1
    binding_file = write_json(tmp_path / "binding.json", imported["goal_binding"])
    rev_file = write_json(tmp_path / "rev1.json", imported["plan_revision"])
    tools = ["goals__get_goal", "multi_agent_v1__spawn_agent",
             "multi_agent_v1__send_input", "multi_agent_v1__wait_agent",
             "multi_agent_v1__close_agent", "update_plan"]
    host_file = tmp_path / "host.json"
    host = run_aes("host-probe", "--tools-json", json.dumps(tools), "--out", host_file)
    assert host["ok"] is True
    lanes = [
        {"lane_id": "lane-1", "role": "implementer", "write_scope": ["src/a"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-1",
         "base_commit": "a" * 40},
        {"lane_id": "lane-2", "role": "implementer", "write_scope": ["src/b"],
         "read_only": True, "canonical_writer": False, "worktree": "../wt-2",
         "base_commit": "a" * 40},
    ]
    lanes_file = write_json(tmp_path / "lanes.json", lanes)
    act_file = tmp_path / "activation.json"
    act = run_aes("orchestrate", "activate", "--state", state, "--mission", mission,
                  "--mode", "M2", "--goal-binding", binding_file, "--plan", rev_file,
                  "--lanes", lanes_file, "--host-receipt", host_file, "--out", act_file)
    assert act["ok"] and act["activation"]["plan_id"] == "p-cli"
    ticket_file = tmp_path / "ticket.json"
    nxt = run_aes("orchestrate", "next", "--state", state, "--mission", mission,
                  "--activation", act_file, "--out", ticket_file)
    assert nxt["ticket"]["task_id"] == "t1"
    grant_file = tmp_path / "grant.json"
    grant_res = run_aes("orchestrate", "grant", "--state", state, "--ticket", ticket_file,
                        "--out", grant_file)
    assert grant_res["grant"]["state"] == "ACTIVE"
    grant_doc = json.loads(grant_file.read_text(encoding="utf-8"))
    vg = run_aes("orchestrate", "verify-grant", "--state", state, "--grant", grant_file,
                 "--task-id", "t1", "--lane-id", "lane-1",
                 "--write-scope", json.dumps(["src/a/file.py"]), "--json")
    assert vg["decision"] == "ALLOW" and vg["ok"] is True
    bad = run_aes("orchestrate", "verify-grant", "--state", state, "--grant", grant_file,
                  "--task-id", "t1", "--lane-id", "lane-1",
                  "--write-scope", json.dumps(["src/evil"]), "--json", expect=2)
    assert bad["decision"] == "DENY" and bad["exit_code"] == 2
    # plan revise requires correct CAS; stale is exit 2
    revise = dict(plan, change_reason="revise",
                  tasks=[dict(plan["tasks"][0], input_digest="9" * 64), plan["tasks"][1]])
    revise_file = write_json(tmp_path / "revise.json", revise)
    stale = run_aes("plan", "revise", "--state", state, "--plan-id", "p-cli",
                    "--expected-revision", "1", "--base-digest", "0" * 64,
                    "--plan", revise_file, expect=2)
    assert stale["error"]["code"] == "PLAN_CAS_CONFLICT"
    rv = run_aes("plan", "revise", "--state", state, "--plan-id", "p-cli",
                 "--expected-revision", "1",
                 "--base-digest", imported["plan_revision"]["digest"],
                 "--plan", revise_file)
    assert rv["revision"] == 2 and rv["invalidated_tasks"] == ["t1", "t2"]
    # after revise old grant is stale DENY exit 2
    stale_grant = run_aes("orchestrate", "verify-grant", "--state", state,
                          "--grant", grant_file, "--task-id", "t1", "--lane-id", "lane-1",
                          "--write-scope", json.dumps(["src/a/file.py"]), "--json", expect=2)
    assert "PLAN_REVISION_STALE" in stale_grant["reasons"]
