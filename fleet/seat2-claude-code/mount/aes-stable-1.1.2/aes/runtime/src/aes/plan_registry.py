"""GoalBinding and append-only PlanRevision CAS registry (R2-P2)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .control_ledger import (bump_revision, canonical_digest, is_hex64, require_hex64,
                             require_str, tx, utcnow, safe_write_json)
from .host_adapter import verify_native_binding
from .orchestration import (AESError, _normalize_scope, validate_goal_card,
                            validate_plan)

ZERO64 = "0" * 64


def _objective_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _revision_digest(rev: dict) -> str:
    return canonical_digest({k: v for k, v in rev.items()
                             if k not in ("digest", "status", "superseded_at")})


def _normalize_scope_list(value, task_id: str) -> list[str]:
    if isinstance(value, str):
        raw = [p.strip() for p in value.split(",") if p.strip()]
    elif isinstance(value, list):
        raw = []
        for item in value:
            if not isinstance(item, str):
                raise AESError("TASK_SPEC_INVALID", f"{task_id}.write_scope 必須是字串或字串陣列")
            raw.extend(p.strip() for p in item.split(",") if p.strip())
    else:
        raise AESError("TASK_SPEC_INVALID", f"{task_id}.write_scope 必須是字串或字串陣列")
    if not raw:
        raise AESError("TASK_SPEC_INVALID", f"{task_id}.write_scope 不可為空")
    # write_scope is a set: order and duplicate spellings are not semantic.
    return sorted({_normalize_scope(p) for p in raw})


def normalize_task_spec(task: dict) -> dict:
    if not isinstance(task, dict):
        raise AESError("TASK_SPEC_INVALID", "task 必須是物件")
    tid = task.get("task_id", task.get("id"))
    tid = require_str(tid, "TASK_SPEC_INVALID", "task_id")
    lane_id = task.get("lane_id", task.get("lane"))
    lane_id = require_str(lane_id, "TASK_SPEC_INVALID", f"{tid}.lane_id")
    dep_raw = task.get("depends_on") or []
    if not isinstance(dep_raw, list) or any(not isinstance(d, str) or not d.strip() for d in dep_raw):
        raise AESError("TASK_SPEC_INVALID", f"{tid}.depends_on 必須是字串陣列")
    input_digest = require_hex64(task.get("input_digest"), "TASK_SPEC_INVALID", f"{tid}.input_digest")
    acceptance_ref = require_str(task.get("acceptance_ref"), "TASK_SPEC_INVALID", f"{tid}.acceptance_ref")
    rollback_ref = require_str(task.get("rollback_ref"), "TASK_SPEC_INVALID", f"{tid}.rollback_ref")
    expected = require_str(task.get("expected"), "TASK_SPEC_INVALID", f"{tid}.expected")
    scope = _normalize_scope_list(task.get("write_scope", task.get("write_scopes")), tid)
    spec = {
        "task_id": tid,
        "depends_on": [d.strip() for d in dep_raw],
        "lane_id": lane_id,
        "write_scope": scope,
        "expected": expected,
        "input_digest": input_digest,
        "acceptance_ref": acceptance_ref,
        "rollback_ref": rollback_ref,
    }
    for key in ("intent_ledger_digest", "intent_projection_id",
                "intent_delta_digest", "intent_legacy"):
        if key in task and task[key] is not None:
            spec[key] = task[key]
    return spec


def _normalize_plan(plan_doc: dict, mission_id: str, goal_id: str, actor: str,
                    revision: int, base_digest: str, change_reason: str) -> dict:
    if not isinstance(plan_doc, dict):
        raise AESError("PLAN_INVALID", "Plan 必須是物件")
    plan_id = require_str(plan_doc.get("plan_id"), "PLAN_INVALID", "plan_id")
    doc_goal = plan_doc.get("goal_id")
    if doc_goal is not None and doc_goal != goal_id:
        raise AESError("GOAL_PLAN_MISMATCH", "plan.goal_id 與 GoalBinding 不符")
    raw_tasks = plan_doc.get("tasks")
    if not isinstance(raw_tasks, list) or not raw_tasks:
        raise AESError("PLAN_INVALID", "tasks 必須是非空陣列")
    tasks = [normalize_task_spec(t) for t in raw_tasks]
    # Reuse the mature v0.4 DAG/scope validator on a converted legacy shape.
    legacy_plan = {
        "plan_id": plan_id,
        "plan_version": revision,
        "goal_id": goal_id,
        "status": "ACTIVE",
        "change_reason": change_reason,
        "tasks": [
            {"id": t["task_id"], "lane": t["lane_id"], "write_scope": t["write_scope"],
             "expected": t["expected"], "depends_on": t["depends_on"]}
            for t in tasks
        ],
    }
    validate_plan(legacy_plan, goal_card=None, strict=True)
    rev = {
        "schema_version": 1,
        "kind": "PLAN_REVISION",
        "plan_id": plan_id,
        "revision": revision,
        "mission_id": mission_id,
        "base_digest": base_digest,
        "goal_id": goal_id,
        "status": "ACTIVE",
        "tasks": tasks,
        "change_reason": change_reason,
        "actor": actor,
        "created_at": utcnow(),
    }
    for key in ("intent_ledger_digest", "intent_projection_id",
                "intent_delta_digest", "intent_fidelity", "intent_binding"):
        if key in plan_doc and plan_doc[key] is not None:
            rev[key] = plan_doc[key]
    if isinstance(plan_doc.get("semantic_delta"), dict) and \
            "intent_delta_digest" not in rev:
        rev["intent_delta_digest"] = canonical_digest(plan_doc["semantic_delta"])
    if "intent_delta_digest" in rev and not is_hex64(rev["intent_delta_digest"]):
        raise AESError("INTENT_DELTA_DIGEST_INVALID",
                       "intent_delta_digest 必須是 64 hex")
    rev["digest"] = _revision_digest(rev)
    return rev


def _public_binding(binding: dict) -> dict:
    return {k: v for k, v in binding.items() if k not in ("digest", "ok", "reused")}


def bind_goal(state_path: str | Path, goal_card: dict, *, host_binding: dict | None = None,
              goal_key: str | None = None, actor: str = "main",
              intent_ledger: dict | None = None) -> dict:
    gc = validate_goal_card(goal_card, intent_ledger=intent_ledger)
    mission_id = require_str(gc["mission_id"], "GOAL_BINDING_INVALID", "mission_id")
    goal_digest = gc["canonical_digest"]
    goal_key = goal_key or goal_digest
    require_hex64(goal_key, "GOAL_BINDING_INVALID", "goal_key")
    source = "PORTABLE_GOAL"
    native_goal_ref = None
    host_receipt_id = None
    if host_binding is not None:
        verify_native_binding(host_binding, expected_goal_digest=goal_digest)
        if host_binding.get("evidence_class") == "HOST_RAW_VERIFIED_LOCAL":
            source = "HOST_NATIVE_GOAL"
        native_goal_ref = host_binding.get("goal_ref")
        host_receipt_id = host_binding.get("digest")
    binding = {
        "schema_version": 1,
        "kind": "GOAL_BINDING",
        "mission_id": mission_id,
        "goal_key": goal_key,
        "goal_id": gc["goal_id"],
        "goal_digest": goal_digest,
        "objective_digest": _objective_digest(gc["objective"]),
        "native_goal_ref": native_goal_ref,
        "source": source,
        "bound_at": utcnow(),
        "host_receipt_id": host_receipt_id,
        "host_authenticity_verified": False,
        "intent_status": gc.get("intent_status") or "UNVERIFIED_LEGACY",
        "claim_ceiling": gc.get("claim_ceiling") or "UNVERIFIED_LEGACY",
        "intent_ledger_digest": gc.get("intent_ledger_digest") if intent_ledger is not None else None,
        "intent_projection_id": gc.get("intent_projection_id") if intent_ledger is not None else None,
    }
    binding["digest"] = canonical_digest(binding)
    with tx(state_path) as con:
        row = con.execute("SELECT * FROM goal_bindings WHERE mission_id=?", (mission_id,)).fetchone()
        if row is not None:
            raw_binding = row["binding_json"]
            if raw_binding is None:
                # Adoption: a RoundGuard-created row has only goal_key/mission_id/created_at.
                # Accept it only when the stable goal_key matches, then backfill the
                # extended GoalBinding columns; otherwise fail closed with a named error.
                if row["goal_key"] != goal_key:
                    raise AESError("GOAL_BINDING_CONFLICT", "mission 已有不同的 GoalBinding；不得重綁")
                con.execute(
                    "UPDATE goal_bindings SET goal_id=?,goal_digest=?,objective_digest=?,native_goal_ref=?,"
                    "source=?,bound_at=?,host_receipt_id=?,digest=?,binding_json=? WHERE mission_id=?",
                    (binding["goal_id"], goal_digest, binding["objective_digest"],
                     binding["native_goal_ref"], binding["source"], binding["bound_at"],
                     binding["host_receipt_id"], binding["digest"],
                     json.dumps(binding, ensure_ascii=False, sort_keys=True), mission_id),
                )
                bump_revision(con)
                return {"ok": True, **binding, "reused": True}
            existing = json.loads(raw_binding)
            if existing.get("digest") == binding["digest"]:
                return {"ok": True, **existing, "reused": True}
            raise AESError("GOAL_BINDING_CONFLICT", "mission 已有不同的 GoalBinding；不得重綁")
        other = con.execute("SELECT mission_id FROM goal_bindings WHERE goal_key=?", (goal_key,)).fetchone()
        if other is not None:
            raise AESError("GOAL_KEY_CONFLICT", "goal_key 已綁定另一個 mission")
        con.execute(
            "INSERT INTO goal_bindings(mission_id,goal_key,created_at,goal_id,goal_digest,"
            "objective_digest,native_goal_ref,source,bound_at,host_receipt_id,digest,binding_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (mission_id, goal_key, binding["bound_at"], binding["goal_id"], goal_digest,
             binding["objective_digest"], binding["native_goal_ref"], binding["source"],
             binding["bound_at"],
             binding["host_receipt_id"], binding["digest"],
             json.dumps(binding, ensure_ascii=False, sort_keys=True)),
        )
        bump_revision(con)
        return {"ok": True, **binding, "reused": False}


def get_goal_binding(state_path: str | Path, mission_id: str) -> dict:
    with tx(state_path) as con:
        row = con.execute("SELECT binding_json FROM goal_bindings WHERE mission_id=?", (mission_id,)).fetchone()
    if row is None:
        raise AESError("GOAL_BINDING_REQUIRED", f"mission {mission_id} 尚未綁定 GoalBinding")
    return json.loads(row["binding_json"])


def verify_binding(binding: dict) -> dict:
    if not isinstance(binding, dict) or binding.get("kind") != "GOAL_BINDING":
        raise AESError("GOAL_BINDING_INVALID", "GoalBinding kind 不符")
    body = _public_binding(binding)
    if binding.get("digest") != canonical_digest(body):
        raise AESError("GOAL_BINDING_INVALID", "GoalBinding digest 不符")
    for key in ("mission_id", "goal_key", "goal_id", "goal_digest", "objective_digest"):
        require_str(binding.get(key), "GOAL_BINDING_INVALID", key)
    require_hex64(binding["goal_key"], "GOAL_BINDING_INVALID", "goal_key")
    require_hex64(binding["goal_digest"], "GOAL_BINDING_INVALID", "goal_digest")
    return binding


def import_plan(state_path: str | Path, mission_id: str, plan_doc: dict,
                *, actor: str = "main") -> dict:
    binding = get_goal_binding(state_path, mission_id)
    verify_binding(binding)
    plan_id = require_str(plan_doc.get("plan_id"), "PLAN_INVALID", "plan_id")
    change_reason = require_str(plan_doc.get("change_reason", "initial"), "PLAN_INVALID",
                                "change_reason")
    rev = _normalize_plan(plan_doc, mission_id, binding["goal_id"], actor, 1, ZERO64,
                          change_reason)
    with tx(state_path) as con:
        existing = con.execute("SELECT * FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
        if existing is not None:
            raise AESError("PLAN_EXISTS", f"plan_id 已存在：{plan_id}")
        active = con.execute(
            "SELECT plan_id,revision FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
            (mission_id,)).fetchone()
        if active is not None:
            raise AESError("PLAN_ACTIVE_EXISTS", "mission 已有 ACTIVE PlanRevision")
        con.execute("INSERT INTO plans(plan_id,mission_id,goal_id,created_at,latest_revision) "
                    "VALUES(?,?,?,?,1)",
                    (plan_id, mission_id, binding["goal_id"], rev["created_at"]))
        con.execute(
            "INSERT INTO plan_revisions(plan_id,revision,mission_id,base_digest,goal_id,status,"
            "digest,plan_json,actor,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (plan_id, 1, mission_id, ZERO64, binding["goal_id"], "ACTIVE", rev["digest"],
             json.dumps(rev, ensure_ascii=False, sort_keys=True), actor, rev["created_at"]),
        )
        bump_revision(con)
    return {"ok": True, "goal_binding": binding, "plan_revision": rev, "reused": False}


def import_native_plan(state_path: str | Path, mission_id: str, goal_card: dict,
                       plan_doc: dict, *, host_binding: dict | None = None,
                       goal_key: str | None = None, actor: str = "main") -> dict:
    binding = bind_goal(state_path, goal_card, host_binding=host_binding,
                        goal_key=goal_key, actor=actor)
    res = import_plan(state_path, mission_id, plan_doc, actor=actor)
    return {"ok": True, "goal_binding": binding, "plan_revision": res["plan_revision"],
            "reused": bool(binding.get("reused")) and res.get("reused", False)}


def _current_active(con, mission_id: str):
    return con.execute(
        "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
        (mission_id,)).fetchone()


def verify_plan_revision(plan_rev: dict) -> dict:
    if not isinstance(plan_rev, dict) or plan_rev.get("kind") != "PLAN_REVISION":
        raise AESError("PLAN_REVISION_INVALID", "PlanRevision kind 不符")
    if plan_rev.get("digest") != _revision_digest(plan_rev):
        raise AESError("PLAN_REVISION_INVALID", "PlanRevision digest 不符")
    require_hex64(plan_rev.get("base_digest"), "PLAN_REVISION_INVALID", "base_digest")
    return plan_rev


def get_plan_revision(state_path: str | Path, plan_id: str, revision: int | None = None):
    with tx(state_path) as con:
        if revision is None:
            row = con.execute(
                "SELECT * FROM plan_revisions WHERE plan_id=? ORDER BY revision DESC LIMIT 1",
                (plan_id,)).fetchone()
        else:
            row = con.execute(
                "SELECT * FROM plan_revisions WHERE plan_id=? AND revision=?",
                (plan_id, int(revision))).fetchone()
    if row is None:
        raise AESError("PLAN_NOT_FOUND", f"找不到 plan {plan_id} revision {revision}")
    rev = json.loads(row["plan_json"])
    rev["status"] = row["status"]
    if row["superseded_at"]:
        rev["superseded_at"] = row["superseded_at"]
    return rev


def get_current_plan(state_path: str | Path, mission_id: str) -> dict:
    with tx(state_path) as con:
        row = _current_active(con, mission_id)
    if row is None:
        raise AESError("PLAN_REVISION_REQUIRED", f"mission {mission_id} 沒有 ACTIVE PlanRevision")
    return json.loads(row["plan_json"])


def _changed_task_fields(old: dict, new: dict) -> bool:
    keys = ("input_digest", "write_scope", "expected", "depends_on", "lane_id",
            "acceptance_ref", "rollback_ref")
    return any(old.get(k) != new.get(k) for k in keys)


def _invalidated_tasks(old_tasks: list[dict], new_tasks: list[dict]) -> list[str]:
    old_map = {t["task_id"]: t for t in old_tasks}
    new_map = {t["task_id"]: t for t in new_tasks}
    changed = {tid for tid, t in new_map.items()
               if tid not in old_map or _changed_task_fields(old_map[tid], t)}
    # propagate through both old and new dependency edges
    children: dict[str, set[str]] = {}
    for t in old_tasks + new_tasks:
        for dep in t.get("depends_on", []):
            children.setdefault(dep, set()).add(t["task_id"])
    impacted = set(changed)
    stack = list(changed)
    while stack:
        cur = stack.pop()
        for child in children.get(cur, set()):
            if child not in impacted:
                impacted.add(child)
                stack.append(child)
    return sorted(impacted)


def revise_plan(state_path: str | Path, plan_id: str, expected_revision: int,
                base_digest: str, plan_doc: dict, *, actor: str = "main") -> dict:
    require_hex64(base_digest, "PLAN_CAS_CONFLICT", "base_digest")
    if isinstance(expected_revision, bool) or not isinstance(expected_revision, int):
        raise AESError("PLAN_CAS_CONFLICT", "expected_revision 必須是整數")
    with tx(state_path) as con:
        prow = con.execute("SELECT * FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
        if prow is None:
            raise AESError("PLAN_NOT_FOUND", f"找不到 plan {plan_id}")
        cur_row = con.execute(
            "SELECT * FROM plan_revisions WHERE plan_id=? AND status='ACTIVE'",
            (plan_id,)).fetchone()
        if cur_row is None:
            raise AESError("PLAN_CAS_CONFLICT", "plan 沒有 ACTIVE revision 可供 CAS")
        current = json.loads(cur_row["plan_json"])
        verify_plan_revision(current)
        if cur_row["revision"] != expected_revision or current["digest"] != base_digest:
            raise AESError("PLAN_CAS_CONFLICT",
                           f"CAS 不符：expected={expected_revision}/{base_digest} current={cur_row['revision']}/{current['digest']}")
        change_reason = require_str(plan_doc.get("change_reason", "revise"), "PLAN_INVALID",
                                    "change_reason")
        new_rev_no = int(cur_row["revision"]) + 1
        new_rev = _normalize_plan(plan_doc, prow["mission_id"], prow["goal_id"], actor,
                                  new_rev_no, current["digest"], change_reason)
        invalidated = _invalidated_tasks(current["tasks"], new_rev["tasks"])
        old_obj = dict(current)
        old_obj["status"] = "SUPERSEDED"
        old_obj["superseded_at"] = utcnow()
        old_obj["digest"] = _revision_digest(old_obj)
        con.execute(
            "UPDATE plan_revisions SET status='SUPERSEDED', superseded_at=?, plan_json=? "
            "WHERE plan_id=? AND revision=?",
            (old_obj["superseded_at"],
             json.dumps(old_obj, ensure_ascii=False, sort_keys=True),
             plan_id, expected_revision),
        )
        con.execute(
            "INSERT INTO plan_revisions(plan_id,revision,mission_id,base_digest,goal_id,status,"
            "digest,plan_json,actor,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (plan_id, new_rev_no, prow["mission_id"], current["digest"], prow["goal_id"],
             "ACTIVE", new_rev["digest"], json.dumps(new_rev, ensure_ascii=False, sort_keys=True),
             actor, new_rev["created_at"]),
        )
        con.execute("UPDATE plans SET latest_revision=? WHERE plan_id=?",
                    (new_rev_no, plan_id))
        mission_id = prow["mission_id"]
        affected_set = set(invalidated)
        all_old_tasks = sorted({t["task_id"] for t in current["tasks"]})
        affected_list = sorted(affected_set)
        unaffected_list = sorted(set(all_old_tasks) - affected_set)
        # Earliest-affected-stage closure: only affected task results are
        # invalidated.  Unaffected results retain their original rows and are
        # carried into the new revision with explicit lineage metadata.
        old_results = con.execute(
            "SELECT * FROM task_results WHERE mission_id=? AND plan_revision<?",
            (mission_id, new_rev_no)).fetchall()
        unaffected_rows = [r for r in old_results if r["task_id"] not in affected_set]
        carried = 0
        terminal_results = {"APPLIED", "MERGED", "ACCEPTED", "DONE"}
        for row in unaffected_rows:
            if row["status"] not in terminal_results:
                # Only truly terminal unaffected results may be carried
                # forward; RESULT_RECORDED/FAILED rows must be re-run.
                continue
            exists = con.execute(
                "SELECT 1 FROM task_results WHERE plan_id=? AND plan_revision=? AND task_id=?",
                (plan_id, new_rev_no, row["task_id"])).fetchone()
            if exists is not None:
                continue
            raw = json.loads(row["raw_json"] or "{}")
            raw["carried_forward_from_revision"] = row["plan_revision"]
            raw["carried_forward_original_status"] = row["status"]
            raw["carried_forward_original_result_digest"] = row["result_digest"]
            con.execute(
                "INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,ticket_id,"
                "grant_id,status,result_digest,raw_json,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (plan_id, new_rev_no, row["task_id"], mission_id, row["ticket_id"],
                 row["grant_id"], row["status"], row["result_digest"],
                 json.dumps(raw, ensure_ascii=False, sort_keys=True), utcnow()),
            )
            carried += 1
        if affected_list:
            marks = ",".join("?" for _ in affected_list)
            revoked_tickets = con.execute(
                f"UPDATE dispatch_tickets SET state='REVOKED' WHERE mission_id=? AND plan_revision<? "
                f"AND task_id IN ({marks}) AND state NOT IN ('DONE','REJECTED','REVOKED')",
                (mission_id, new_rev_no, *affected_list)).rowcount
            revoked_grants = con.execute(
                f"UPDATE execution_grants SET state='REVOKED' WHERE mission_id=? AND plan_revision<? "
                f"AND task_id IN ({marks}) AND state='ACTIVE'",
                (mission_id, new_rev_no, *affected_list)).rowcount
            invalidated_results = con.execute(
                f"UPDATE task_results SET status='REVISION_INVALIDATED' "
                f"WHERE mission_id=? AND plan_revision<? AND task_id IN ({marks}) "
                f"AND status NOT IN ('REVISION_INVALIDATED','FAILED','REJECTED')",
                (mission_id, new_rev_no, *affected_list)).rowcount
            untouched_active_tickets = con.execute(
                f"UPDATE dispatch_tickets SET state='REISSUE_REQUIRED' "
                f"WHERE mission_id=? AND plan_revision<? AND task_id NOT IN ({marks}) "
                f"AND state IN ('ISSUED','GRANTED','RESULT_RECORDED')",
                (mission_id, new_rev_no, *affected_list)).rowcount
            untouched_active_grants = con.execute(
                f"UPDATE execution_grants SET state='REISSUE_REQUIRED' "
                f"WHERE mission_id=? AND plan_revision<? AND task_id NOT IN ({marks}) "
                f"AND state='ACTIVE'",
                (mission_id, new_rev_no, *affected_list)).rowcount
        else:
            revoked_tickets = 0
            revoked_grants = 0
            invalidated_results = 0
            untouched_active_tickets = con.execute(
                "UPDATE dispatch_tickets SET state='REISSUE_REQUIRED' "
                "WHERE mission_id=? AND plan_revision<? "
                "AND state IN ('ISSUED','GRANTED','RESULT_RECORDED')",
                (mission_id, new_rev_no)).rowcount
            untouched_active_grants = con.execute(
                "UPDATE execution_grants SET state='REISSUE_REQUIRED' "
                "WHERE mission_id=? AND plan_revision<? AND state='ACTIVE'",
                (mission_id, new_rev_no)).rowcount
        released_leases = con.execute(
            "UPDATE lane_leases SET state='RELEASED' WHERE mission_id=? AND state='ACTIVE' "
            "AND grant_id IN (SELECT grant_id FROM execution_grants WHERE mission_id=? AND plan_revision<?)",
            (mission_id, mission_id, new_rev_no)).rowcount
        stale_reviewer_receipts = con.execute(
            "UPDATE reviewer_receipts SET status='STALE', stale_reason=?, stale_at=? "
            "WHERE plan_digest<>? AND status='ACTIVE'",
            (f"plan_revision_invalidated:{new_rev_no}", utcnow(), new_rev["digest"])).rowcount
        stale_acceptance_bindings = con.execute(
            "UPDATE acceptance_bindings SET status='STALE', stale_reason=?, stale_at=? "
            "WHERE mission_id=? AND status='ACTIVE' "
            "AND (plan_revision<? OR plan_digest<>?)",
            (f"plan_revision_invalidated:{new_rev_no}", utcnow(), mission_id,
             new_rev_no, new_rev["digest"])).rowcount
        unknown_effects = con.execute(
            "SELECT COUNT(*) AS n FROM effect_attempts WHERE mission_id=? AND state IN ('IN_FLIGHT','UNKNOWN')",
            (mission_id,)).fetchone()["n"]
        applied_effects = con.execute(
            "SELECT COUNT(*) AS n FROM effect_attempts WHERE mission_id=? AND state='APPLIED'",
            (mission_id,)).fetchone()["n"]
        bump_revision(con)
    return {"ok": True, "plan_id": plan_id, "revision": new_rev_no,
            "plan_revision": new_rev, "invalidated_tasks": invalidated,
            "invalidation_codes": {t: "REVISION_INVALIDATED" for t in invalidated},
            "revoked_tickets": revoked_tickets, "revoked_grants": revoked_grants,
            "released_leases": released_leases, "invalidated_results": invalidated_results,
            "reissue_required_tickets": untouched_active_tickets,
            "reissue_required_grants": untouched_active_grants,
            "unaffected_tasks": unaffected_list,
            "carried_forward_results": carried,
            "stale_reviewer_receipts": stale_reviewer_receipts,
            "stale_acceptance_bindings": stale_acceptance_bindings,
            "affected_stage_closure": {
                "earliest_stage": "PLAN_REVISION",
                "policy": "EARLIEST_AFFECTED_STAGE_CLOSURE",
                "affected_tasks": affected_list,
                "unaffected_tasks": unaffected_list,
                "preserve_applied_effects": True,
            },
            "unknown_effects": unknown_effects, "applied_effects_preserved": applied_effects}


def activate_plan(state_path: str | Path, plan_id: str, revision: int | None = None) -> dict:
    with tx(state_path) as con:
        prow = con.execute("SELECT * FROM plans WHERE plan_id=?", (plan_id,)).fetchone()
        if prow is None:
            raise AESError("PLAN_NOT_FOUND", f"找不到 plan {plan_id}")
        if revision is None:
            row = con.execute(
                "SELECT * FROM plan_revisions WHERE plan_id=? ORDER BY revision DESC LIMIT 1",
                (plan_id,)).fetchone()
        else:
            row = con.execute(
                "SELECT * FROM plan_revisions WHERE plan_id=? AND revision=?",
                (plan_id, int(revision))).fetchone()
        if row is None:
            raise AESError("PLAN_NOT_FOUND", "找不到指定 revision")
        if row["status"] == "ACTIVE":
            return {"ok": True, "plan_id": plan_id, "revision": row["revision"],
                    "plan_revision": json.loads(row["plan_json"]), "reused": True}
        if row["status"] == "SUPERSEDED":
            raise AESError("PLAN_REVISION_SUPERSEDED", "SUPERSEDED revision 不得重新啟用")
        other = _current_active(con, prow["mission_id"])
        if other is not None:
            raise AESError("PLAN_ACTIVE_CONFLICT", "mission 已有另一個 ACTIVE PlanRevision")
        con.execute("UPDATE plan_revisions SET status='ACTIVE' WHERE plan_id=? AND revision=?",
                    (plan_id, row["revision"]))
        bump_revision(con)
        rev = json.loads(row["plan_json"])
        return {"ok": True, "plan_id": plan_id, "revision": row["revision"],
                "plan_revision": rev, "reused": False}


def supersede_plan(state_path: str | Path, plan_id: str, revision: int) -> dict:
    with tx(state_path) as con:
        row = con.execute(
            "SELECT * FROM plan_revisions WHERE plan_id=? AND revision=?",
            (plan_id, int(revision))).fetchone()
        if row is None:
            raise AESError("PLAN_NOT_FOUND", "找不到指定 revision")
        if row["status"] == "SUPERSEDED":
            return {"ok": True, "plan_id": plan_id, "revision": revision,
                    "status": "SUPERSEDED", "reused": True}
        con.execute("UPDATE plan_revisions SET status='SUPERSEDED', superseded_at=? "
                    "WHERE plan_id=? AND revision=?", (utcnow(), plan_id, int(revision)))
        bump_revision(con)
    return {"ok": True, "plan_id": plan_id, "revision": revision, "status": "SUPERSEDED",
            "reused": False}


def list_plan_revisions(state_path: str | Path, plan_id: str) -> dict:
    with tx(state_path) as con:
        rows = con.execute(
            "SELECT revision,status,digest,base_digest,created_at,superseded_at "
            "FROM plan_revisions WHERE plan_id=? ORDER BY revision", (plan_id,)).fetchall()
    return {"ok": True, "plan_id": plan_id,
            "revisions": [dict(r) for r in rows]}


def write_json(path: str | Path, obj) -> None:
    safe_write_json(path, obj)
