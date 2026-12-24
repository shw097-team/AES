"""State-machine regressions: dependency lease expiry, release and scope case."""
from __future__ import annotations

import sqlite3
import sys
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from aes import effects_v2, orchestrator, plan_registry
from aes.orchestration import _normalize_scope, _scope_overlap
from aes.orchestrator import _scope_covers
from aes.orchestration import AESError
from test_vnext_runtime import setup_mission, task


def test_effect_id_normalizes_scope_and_target_case_and_separators():
    goal = "a" * 64
    sem = "b" * 64
    id1 = effects_v2.effect_id_for("Src\\Work", goal, "write", "Docs\\File.md", sem)
    id2 = effects_v2.effect_id_for("src/work", goal, "write", "docs/file.md", sem)
    assert id1 == id2


def test_scope_normalization_casefold_and_path_semantics():
    assert _normalize_scope("Src\\A\\./File.py") == "src/a/file.py"
    assert _scope_overlap("Src/A", "src/a/file.py") is True
    assert _scope_overlap("src/ab", "src/a") is False
    assert _scope_covers("SRC/A", "src/a/File.py") is True


def test_expired_ticket_and_lease_are_reaped_not_deadlocked(tmp_path):
    state, _gc, _res, _act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    mission = "m-vnext"
    t1 = orchestrator.issue_ticket(
        state, mission, now=1000, expires_seconds=10)
    grant = orchestrator.issue_grant(
        state, t1["ticket"], now=1001, ttl_seconds=5)
    denied = orchestrator.verify_grant(
        state, grant["grant"], "t1", "lane-1", ["SRC/A/File.py"], now=1007)
    assert denied["ok"] is False
    assert "GRANT_EXPIRED" in denied["reasons"]
    assert "LEASE_INVALID_OR_EXPIRED" in denied["reasons"]

    t2 = orchestrator.issue_ticket(
        state, mission, now=1100, expires_seconds=60)
    assert t2["done"] is False and t2.get("waiting") is not True and t2["ticket"]
    con = sqlite3.connect(state)
    old_ticket = con.execute(
        "SELECT state FROM dispatch_tickets WHERE ticket_id=?",
        (t1["ticket"]["ticket_id"],)).fetchone()[0]
    old_grant = con.execute(
        "SELECT state FROM execution_grants WHERE grant_id=?",
        (grant["grant"]["grant_id"],)).fetchone()[0]
    old_lease = con.execute(
        "SELECT state FROM lane_leases WHERE lease_id=?",
        (grant["lease"]["lease_id"],)).fetchone()[0]
    con.close()
    assert old_ticket == "EXPIRED"
    assert old_grant == "EXPIRED"
    assert old_lease == "RELEASED"

    new_grant = orchestrator.issue_grant(
        state, t2["ticket"], now=1101, ttl_seconds=30)
    assert new_grant["lease"]["lease_id"] != grant["lease"]["lease_id"]
    good = orchestrator.verify_grant(
        state, new_grant["grant"], "t1", "lane-1", ["SRC/A/File.py"], now=1102)
    assert good["ok"] is True


def test_expired_issued_ticket_before_grant_is_reissued(tmp_path):
    state, _gc, _res, _act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    mission = "m-vnext"
    t1 = orchestrator.issue_ticket(state, mission, now=2000, expires_seconds=1)
    t2 = orchestrator.issue_ticket(state, mission, now=2005, expires_seconds=60)
    assert t2["ticket"] and t2["ticket"]["ticket_id"] != t1["ticket"]["ticket_id"]
    con = sqlite3.connect(state)
    state_old = con.execute(
        "SELECT state FROM dispatch_tickets WHERE ticket_id=?",
        (t1["ticket"]["ticket_id"],)).fetchone()[0]
    con.close()
    assert state_old == "EXPIRED"


def test_expired_grant_before_ticket_expiry_is_reissued(tmp_path):
    """A GRANTED ticket whose grant/lease expires first must not deadlock
    issue_ticket until the ticket's later expires_at."""
    state, _gc, _res, _act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    mission = "m-vnext"
    t1 = orchestrator.issue_ticket(state, mission, now=1000, expires_seconds=10)
    assert float(t1["ticket"]["expires_at"]) == 1010.0
    grant = orchestrator.issue_grant(state, t1["ticket"], now=1001, ttl_seconds=5)
    assert float(grant["grant"]["expires_at"]) == 1006.0
    # Intermediate window: grant/lease are expired, ticket's own expiry is not.
    t2 = orchestrator.issue_ticket(state, mission, now=1007, expires_seconds=60)
    assert t2["done"] is False and t2.get("waiting") is not True and t2["ticket"]
    assert t2["ticket"]["ticket_id"] != t1["ticket"]["ticket_id"]
    con = sqlite3.connect(state)
    old_ticket = con.execute(
        "SELECT state FROM dispatch_tickets WHERE ticket_id=?",
        (t1["ticket"]["ticket_id"],)).fetchone()[0]
    old_grant = con.execute(
        "SELECT state FROM execution_grants WHERE grant_id=?",
        (grant["grant"]["grant_id"],)).fetchone()[0]
    old_lease = con.execute(
        "SELECT state FROM lane_leases WHERE lease_id=?",
        (grant["lease"]["lease_id"],)).fetchone()[0]
    con.close()
    assert old_ticket == "EXPIRED"
    assert old_grant == "EXPIRED"
    assert old_lease == "RELEASED"


def test_scope_list_is_set_canonical_for_revise(tmp_path):
    assert plan_registry._normalize_scope_list(["src", "tests"], "T") == \
        plan_registry._normalize_scope_list(["TESTS\\", "./src"], "T")
    state, gc, imp, act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    same_tasks = [task("t1", "lane-1", ["SRC\\A\\./file.py"])]
    new_doc = {"plan_id": "plan-vnext", "goal_id": "goal-vnext",
               "change_reason": "same canonical scope", "tasks": same_tasks}
    res = plan_registry.revise_plan(
        state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert res["invalidated_tasks"] == []


def test_revise_with_no_invalidated_tasks_releases_grants_and_leases(tmp_path):
    state, _gc, imp, act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    t = orchestrator.issue_ticket(state, "m-vnext", act)
    g = orchestrator.issue_grant(state, t["ticket"], now=1000, ttl_seconds=100)
    new_doc = {"plan_id": "plan-vnext", "goal_id": "goal-vnext",
               "change_reason": "only reason changed",
               "tasks": [task("t1", "lane-1", ["src/a/file.py"])]}
    res = plan_registry.revise_plan(
        state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert res["invalidated_tasks"] == []
    assert res["released_leases"] >= 1
    assert res["reissue_required_grants"] >= 1
    con = sqlite3.connect(state)
    assert con.execute("SELECT state FROM lane_leases WHERE lease_id=?",
                       (g["lease"]["lease_id"],)).fetchone()[0] == "RELEASED"
    assert con.execute("SELECT state FROM execution_grants WHERE grant_id=?",
                       (g["grant"]["grant_id"],)).fetchone()[0] == "REISSUE_REQUIRED"
    assert con.execute("SELECT state FROM dispatch_tickets WHERE ticket_id=?",
                       (t["ticket"]["ticket_id"],)).fetchone()[0] == "REISSUE_REQUIRED"
    con.close()


def test_revise_carries_only_terminal_unaffected_results(tmp_path):
    state, _gc, imp, act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"]),
                         task("t2", "lane-2", ["src/b/file.py"])])
    t1 = orchestrator.issue_ticket(state, "m-vnext", act)
    with sqlite3.connect(state) as con:
        con.execute(
            "INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,"
            "ticket_id,grant_id,status,result_digest,raw_json,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("plan-vnext", 1, "t1", "m-vnext", t1["ticket"]["ticket_id"], "g-x",
             "MERGED", "1"*64, "{}", "2026-12-23T00:00:00Z"))
        con.execute(
            "INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,"
            "ticket_id,grant_id,status,result_digest,raw_json,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("plan-vnext", 1, "t2", "m-vnext", "tkt-y", "g-y",
             "RESULT_RECORDED", "2"*64, "{}", "2026-12-23T00:00:00Z"))
    new_doc = {"plan_id": "plan-vnext", "goal_id": "goal-vnext",
               "change_reason": "add terminal/result cases",
               "tasks": [task("t1", "lane-1", ["src/a/file.py"]),
                         task("t2", "lane-2", ["src/b/file.py"]),
                         task("t3", "lane-2", ["src/b/extra.py"])]}
    res = plan_registry.revise_plan(
        state, "plan-vnext", 1, imp["plan_revision"]["digest"], new_doc)
    assert res["carried_forward_results"] == 1
    with sqlite3.connect(state) as con:
        rows = {r[0]: r[1] for r in con.execute(
            "SELECT task_id,status FROM task_results WHERE plan_id='plan-vnext' "
            "AND plan_revision=2")}
    assert rows["t1"] == "MERGED"
    assert "t2" not in rows


def test_begin_effect_validates_scope_attempt_and_round(tmp_path):
    state, gc, _imp, act = setup_mission(
        tmp_path, tasks=[task("t1", "lane-1", ["src/a/file.py"])])
    t = orchestrator.issue_ticket(state, "m-vnext", act)
    g = orchestrator.issue_grant(state, t["ticket"])
    base = dict(
        scope="src/a/file.py", goal_digest=gc["canonical_digest"],
        logical_operation="write", target="src/a/file.py",
        semantic_input_digest="1"*64, plan_revision=1, round_no=1,
        lane_id="lane-1", nonce=t["ticket"]["single_use_nonce"],
        grant_id=g["grant"]["grant_id"], lease_id=g["lease"]["lease_id"],
    )
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, "m-vnext", **dict(base, scope="src/a"))
    assert exc.value.code == "EFFECT_GRANT_SCOPE_MISMATCH"
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, "m-vnext", **dict(base, nonce="wrong"))
    assert exc.value.code in ("EFFECT_ATTEMPT_MISMATCH", "EFFECT_GRANT_SCOPE_MISMATCH")
    with pytest.raises(AESError) as exc:
        effects_v2.begin_effect(state, "m-vnext", **dict(base, round_no=2))
    assert exc.value.code == "EFFECT_ATTEMPT_ROUND_INVALID"
    ok = effects_v2.begin_effect(state, "m-vnext", **base)
    assert ok["state"] == "IN_FLIGHT"


def test_mission_accept_releases_active_grants_leases_and_tickets(tmp_path):
    sys.path.insert(0, str(ROOT / "tests"))
    from test_ambp_r11_upgrade import _mission_receipt
    state, acc, fs_ref = _mission_receipt(tmp_path)
    # `_mission_receipt` creates a mission with two tasks; put a live grant/lease on it.
    t = orchestrator.issue_ticket(state, "m-vnext")
    g = orchestrator.issue_grant(state, t["ticket"], now=1000, ttl_seconds=100)
    # Force acceptance clock-independent: grant not yet expired is fine.
    acc_path = tmp_path / "acc-b5.json"
    acc_path.write_text(json.dumps(acc), encoding="utf-8")
    res = orchestrator.verify_accept(state, acc_path)
    assert res["ok"] and res["terminal"] is True
    con = sqlite3.connect(state)
    assert con.execute("SELECT COUNT(*) FROM lane_leases WHERE mission_id='m-vnext' "
                       "AND state='ACTIVE'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM execution_grants WHERE mission_id='m-vnext' "
                       "AND state='ACTIVE'").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM dispatch_tickets WHERE mission_id='m-vnext' "
                       "AND state IN ('ISSUED','GRANTED','RESULT_RECORDED')").fetchone()[0] == 0
    con.close()
