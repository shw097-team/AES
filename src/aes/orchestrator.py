"""Thin execution control plane for AES vNext (R2-P3..R2-P5).

The orchestrator is the only writer for activation/grant/lease/ticket/event/
delegation/acceptance transitions in the AES SQLite state.  It never executes
the user's business effect itself; it issues bounded tickets/grants and
records verified receipts.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import time
import csv
from datetime import datetime, timezone
from pathlib import Path

from . import control_ledger as ledger
from . import effects_v2
from . import full_scope
from .control_ledger import (bump_revision, canonical_digest, canonical_json,
                             current_revision, is_hex64, read_connection,
                             require_hex64, require_str, tx, utcnow)
from .host_adapter import (ALLOWED_EVENT_SOURCE_INTERFACES, CLAIM_CEILING,
                           is_trusted_raw_path)
from .orchestration import (AESError, _normalize_scope, _scope_overlap,
                            _validate_ckrs_binding, _validate_host_receipt,
                            load_profile, validate_goal_card, validate_lanes)
from .plan_registry import (verify_binding, verify_plan_revision,
                            get_goal_binding, get_current_plan)

ALLOWED_EVENT_TYPES = {
    "GOAL_BOUND", "PLAN_BOUND", "SPAWNED", "STARTED", "WORKTREE_READY",
    "RESULT", "FINISHED", "MERGED",
}
HEX_COMMIT = re.compile(r"^[0-9a-fA-F]{7,64}$")


def _now_epoch(now=None) -> float:
    return float(now) if now is not None else time.time()


def _parse_ts(value, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AESError("EVENT_INVALID", f"{name} 必須是 ISO 時間")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AESError("EVENT_INVALID", f"{name} 無法解析：{value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _norm_scope_input(value, code: str = "SCOPE_INVALID") -> list[str]:
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                value = json.loads(text)
            except Exception as exc:  # noqa: BLE001
                raise AESError(code, f"write_scope JSON 無效：{exc}") from exc
        else:
            value = [p.strip() for p in text.split(",") if p.strip()]
    if not isinstance(value, list) or not value:
        raise AESError(code, "write_scope 必須是非空陣列")
    out = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise AESError(code, "write_scope 成員必須是非空字串")
        out.append(_normalize_scope(item))
    return sorted(set(out))


def _scope_covers(lane_scope: str, task_scope: str) -> bool:
    a, b = _normalize_scope(lane_scope), _normalize_scope(task_scope)
    if a == "*" or a == b:
        return True
    return b.startswith(a + "/")


def _load_obj(value, code="OBJECT_INVALID") -> dict:
    if isinstance(value, (str, Path)):
        return ledger.read_json_file(value, code)
    if not isinstance(value, dict):
        raise AESError(code, "必須是物件或 JSON 檔路徑")
    return value


def _verify_activation(receipt: dict) -> dict:
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_ACTIVATION_RECEIPT_V2":
        raise AESError("ACTIVATION_INVALID", "需要 AES_ACTIVATION_RECEIPT_V2")
    body = {k: v for k, v in receipt.items() if k != "digest"}
    if receipt.get("digest") != canonical_digest(body):
        raise AESError("ACTIVATION_INVALID", "activation receipt digest 不符")
    if receipt.get("status") != "LOCAL_TEST_ENV_ONLY" or receipt.get("ok") is not True:
        raise AESError("ACTIVATION_INVALID", "activation status/ok 不符")
    if receipt.get("host_authenticity_verified") is not False:
        raise AESError("ACTIVATION_INVALID", "host_authenticity_verified 必須 false")
    for key in ("activation_id", "mission_id", "mode", "goal_binding_digest",
                "goal_digest", "plan_id", "plan_digest"):
        require_str(receipt.get(key), "ACTIVATION_INVALID", key)
    require_hex64(receipt.get("plan_digest"), "ACTIVATION_INVALID", "plan_digest")
    return receipt


def activate(state_path: str | Path, mission_id: str, mode: str, *,
             goal_binding: dict | str | Path | None = None,
             plan: dict | str | Path | None = None,
             lanes: list[dict] | dict | str | Path | None = None,
             host_receipt: dict | str | Path | None = None,
             ckrs_binding: dict | str | Path | None = None,
             ckrs_full: bool = False,
             profile: dict | None = None,
             actor: str = "main") -> dict:
    mission_id = require_str(mission_id, "INVALID_SCOPE", "mission_id")
    prof = profile or load_profile(Path(__file__).resolve().parents[2])
    if mode not in (prof.get("modes") or {}):
        raise AESError("MODE_INVALID", f"未知 mode：{mode}")
    binding = _load_obj(goal_binding, "GOAL_BINDING_INVALID") if goal_binding is not None else get_goal_binding(state_path, mission_id)
    verify_binding(binding)
    if binding["mission_id"] != mission_id:
        raise AESError("GOAL_BINDING_MISMATCH", "GoalBinding mission_id 不符")
    current = get_current_plan(state_path, mission_id)
    verify_plan_revision(current)
    if current.get("goal_id") != binding["goal_id"]:
        raise AESError("GOAL_PLAN_MISMATCH", "GoalBinding.goal_id 與 PlanRevision.goal_id 不符")
    if plan is not None:
        candidate = _load_obj(plan, "PLAN_INVALID")
        if candidate.get("kind") == "PLAN_REVISION":
            verify_plan_revision(candidate)
        if (candidate.get("plan_id") != current["plan_id"]
                or candidate.get("revision") != current["revision"]
                or candidate.get("digest") != current["digest"]):
            raise AESError("PLAN_REVISION_MISMATCH", "activation plan 與現行 ACTIVE PlanRevision 不符")
    if lanes is None:
        raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 LaneMatrix")
    lane_raw = _load_obj(lanes, "LANES_INVALID") if isinstance(lanes, (str, Path)) else lanes
    if isinstance(lane_raw, dict) and "lanes" in lane_raw:
        lane_list = lane_raw["lanes"]
    else:
        lane_list = lane_raw
    if not isinstance(lane_list, list) or not lane_list:
        raise AESError("LANES_INVALID", "LaneMatrix 必須是非空陣列")
    if mode == "M1":
        if len(lane_list) != 1:
            raise AESError("LANE_COUNT", "M1 必須恰為單一 lane")
        if not isinstance(lane_list[0], dict) or not str(lane_list[0].get("single_lane_reason", "")).strip():
            raise AESError("SINGLE_LANE_JUSTIFIED_REQUIRED", "M1 單 lane 必須提供 single_lane_reason")
    if len(lane_list) == 1:
        if not isinstance(lane_list[0], dict) or not str(lane_list[0].get("single_lane_reason", "")).strip():
            raise AESError("SINGLE_LANE_JUSTIFIED_REQUIRED",
                           "任何單 lane activation 都必須提供 single_lane_reason")
    mode_cfg = (prof.get("modes") or {}).get(mode) or {}
    if ckrs_full and not mode_cfg.get("ckrs_full_allowed", False):
        raise AESError("CKRS_FULL_MODE_FORBIDDEN", f"mode {mode} 不可啟用 CKRS full")
    lanes_res = validate_lanes(lane_list, prof, ckrs_full=ckrs_full)
    lane_by_id = {lane["lane_id"]: lane for lane in lane_list}
    for task in current["tasks"]:
        lane = lane_by_id.get(task["lane_id"])
        if lane is None:
            raise AESError("TASK_LANE_UNKNOWN", f"task {task['task_id']} 指向不存在的 lane {task['lane_id']}")
        lane_scopes = _norm_scope_input(lane.get("write_scope"), "LANES_SCOPE")
        for ts in task["write_scope"]:
            if not any(_scope_covers(ls, ts) for ls in lane_scopes):
                raise AESError("TASK_SCOPE_OUTSIDE_LANE",
                               f"task {task['task_id']} scope {ts} 不在 lane {task['lane_id']} 授權範圍")
    hr = None
    if host_receipt is not None:
        hr = _load_obj(host_receipt, "HOST_RECEIPT_INVALID")
        hr = _validate_host_receipt(hr)
    if mode == "M3" and hr is not None and hr.get("plan_available") is False:
        raise AESError("STRICT_NATIVE_PLAN_REQUIRED",
                       "M3 strict 不得以 portable ExecPlan fallback 啟用")
    req_host = mode in ((prof.get("activation") or {}).get("require_host_receipt_for_modes") or [])
    if req_host and hr is None:
        raise AESError("ACTIVATION_REQUIRED", f"{mode} 需要 HostCapabilityReceipt")
    cb = None
    if ckrs_binding is not None:
        cb = _load_obj(ckrs_binding, "CKRS_BINDING_INVALID")
        cb = _validate_ckrs_binding(cb, None, None, mission_id)
    if ckrs_full and cb is None:
        raise AESError("CKRS_BINDING_REQUIRED", "ckrs_full 需要 v0.5 binding receipt")
    lane_digest = canonical_digest(lane_list)
    host_digest = canonical_digest(hr) if hr else None
    ckrs_digest = canonical_digest(cb) if cb else None
    fields = {
        "mission_id": mission_id,
        "mode": mode,
        "goal_binding_digest": binding["digest"],
        "goal_digest": binding["goal_digest"],
        "plan_id": current["plan_id"],
        "plan_revision": current["revision"],
        "plan_digest": current["digest"],
        "lane_matrix_digest": lane_digest,
        "host_capability_digest": host_digest,
        "ckrs_binding_digest": ckrs_digest,
    }
    activation_id = "act2-" + canonical_digest(fields)[:16]
    receipt = {
        "schema_version": 1,
        "kind": "AES_ACTIVATION_RECEIPT_V2",
        "ok": True,
        "status": "LOCAL_TEST_ENV_ONLY",
        "activation_id": activation_id,
        "profile": prof.get("profile", "aes-joint"),
        **fields,
        "lanes": lane_list,
        "lane_waves": lanes_res["waves"],
        "authorized_by": actor,
        "host_authenticity_verified": False,
        "claim_ceiling": CLAIM_CEILING,
        "created_at": utcnow(),
    }
    receipt["digest"] = canonical_digest(receipt)
    with tx(state_path) as con:
        ms = con.execute("SELECT state FROM mission_states WHERE mission_id=?", (mission_id,)).fetchone()
        if ms is not None and ms["state"] == "STOPPED":
            raise AESError("MISSION_STOPPED", "mission 已 STOPPED，不得啟用")
        row = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
        if row is not None:
            if row["digest"] == receipt["digest"] and row["activation_id"] == activation_id:
                return {"ok": True, "activation": json.loads(row["receipt_json"]), "reused": True}
            if (row["plan_revision"] == current["revision"]
                    and row["plan_digest"] == current["digest"]):
                raise AESError("ACTIVATION_CONFLICT",
                               "mission 已有不同的 ACTIVE activation；不得雙啟用")
            # PlanRevision 已推進：以新 activation 原子取代 stale activation，
            # 同時撤銷舊 activation 下的 active grants/leases。
            con.execute(
                "UPDATE activations SET activation_id=?, receipt_digest=?, digest=?, "
                "receipt_json=?, mode=?, goal_digest=?, plan_id=?, plan_revision=?, "
                "plan_digest=?, lane_matrix_digest=?, host_capability_digest=?, "
                "ckrs_binding_digest=?, created_at=?, state='ACTIVE' WHERE mission_id=?",
                (activation_id, receipt["digest"], receipt["digest"],
                 json.dumps(receipt, ensure_ascii=False, sort_keys=True), mode,
                 binding["goal_digest"], current["plan_id"], current["revision"],
                 current["digest"], lane_digest, host_digest, ckrs_digest,
                 receipt["created_at"], mission_id),
            )
            old_grants = [r["grant_id"] for r in con.execute(
                "SELECT grant_id FROM execution_grants WHERE mission_id=? AND state='ACTIVE'",
                (mission_id,)).fetchall()]
            if old_grants:
                con.execute(
                    "UPDATE execution_grants SET state='REVOKED', "
                    "state_revision=state_revision+1 WHERE mission_id=? AND state='ACTIVE'",
                    (mission_id,),
                )
                con.execute(
                    "UPDATE lane_leases SET state='RELEASED' WHERE mission_id=? "
                    "AND state='ACTIVE'", (mission_id,),
                )
            bump_revision(con)
            return {"ok": True, "activation": receipt, "reused": False, "superseded_stale": True}
        con.execute(
            "INSERT INTO activations(mission_id,activation_id,receipt_digest,digest,receipt_json,mode,goal_digest,"
            "plan_id,plan_revision,plan_digest,lane_matrix_digest,host_capability_digest,"
            "ckrs_binding_digest,created_at,state) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (mission_id, activation_id, receipt["digest"], receipt["digest"],
             json.dumps(receipt, ensure_ascii=False, sort_keys=True), mode,
             binding["goal_digest"], current["plan_id"], current["revision"],
             current["digest"], lane_digest, host_digest, ckrs_digest,
             receipt["created_at"], "ACTIVE"),
        )
        bump_revision(con)
    return {"ok": True, "activation": receipt, "reused": False}


def _require_active_activation(con, mission_id: str) -> dict:
    row = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
    if row is None or row["state"] != "ACTIVE":
        raise AESError("ACTIVATION_REQUIRED", "mission 沒有 ACTIVE activation")
    return json.loads(row["receipt_json"])


def _current_revision_row(con, mission_id: str):
    row = con.execute(
        "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
        (mission_id,)).fetchone()
    if row is None:
        raise AESError("PLAN_REVISION_REQUIRED", "mission 沒有 ACTIVE PlanRevision")
    return row


def _verified_current_plan(con, mission_id: str):
    """Return (row, plan) only after re-verifying the stored JSON digest."""
    row = _current_revision_row(con, mission_id)
    try:
        plan = json.loads(row["plan_json"])
        verify_plan_revision(plan)
    except (ValueError, TypeError, KeyError) as exc:
        raise AESError("PLAN_REVISION_INVALID", f"stored plan_json 無效：{exc}") from exc
    if (not isinstance(plan, dict)
            or plan.get("plan_id") != row["plan_id"]
            or plan.get("revision") != row["revision"]
            or plan.get("digest") != row["digest"]
            or plan.get("mission_id") != mission_id):
        raise AESError("PLAN_REVISION_INVALID", "stored plan_json 與索引欄位不符")
    return row, plan


def _require_mission_open(con, mission_id: str) -> None:
    ms = con.execute("SELECT state FROM mission_states WHERE mission_id=?",
                     (mission_id,)).fetchone()
    if ms is not None and ms["state"] == "STOPPED":
        raise AESError("MISSION_STOPPED", "mission STOPPED")
    if ms is not None and ms["state"] == "ACCEPTED":
        raise AESError("MISSION_ACCEPTED", "mission 已 ACCEPTED terminal")


def _require_active_grant_for_ticket(con, ticket_id: str, now_epoch: float):
    row = con.execute(
        "SELECT g.* FROM execution_grants g JOIN lane_leases l ON l.lease_id=g.lease_id "
        "WHERE g.ticket_id=? AND g.state='ACTIVE' AND g.expires_at>? "
        "AND l.state='ACTIVE' AND l.expiry>? AND l.grant_id=g.grant_id "
        "ORDER BY g.rowid DESC LIMIT 1",
        (ticket_id, now_epoch, now_epoch)).fetchone()
    if row is None:
        raise AESError("ACTIVE_GRANT_REQUIRED",
                       "需要有效未過期 execution grant 與 active lane lease")
    return row


def _reap_expired(con, mission_id: str, now_epoch: float) -> dict:
    """Persist expiry transitions so stale tickets/grants/leases cannot deadlock a lane."""
    expired_tickets = con.execute(
        "UPDATE dispatch_tickets SET state='EXPIRED' "
        "WHERE mission_id=? AND state IN ('ISSUED','GRANTED') AND expires_at<=?",
        (mission_id, now_epoch),
    ).rowcount
    released_leases = con.execute(
        "UPDATE lane_leases SET state='RELEASED' "
        "WHERE mission_id=? AND state='ACTIVE' AND expiry<=?",
        (mission_id, now_epoch),
    ).rowcount
    expired_grants = con.execute(
        "UPDATE execution_grants SET state='EXPIRED', state_revision=state_revision+1 "
        "WHERE mission_id=? AND state='ACTIVE' AND expires_at<=?",
        (mission_id, now_epoch),
    ).rowcount
    # A GRANTED ticket whose bound grant/lease expired before the ticket's own
    # expires_at has no executable path: it is not ISSUED (cannot grant), has
    # no result (cannot merge), and issue_ticket skips GRANTED.  Close that
    # intermediate window in the same reaper transaction so a fresh ticket can
    # be issued immediately once the grant/lease is no longer live.
    stranded_tickets = con.execute(
        "UPDATE dispatch_tickets SET state='EXPIRED' "
        "WHERE mission_id=? AND state='GRANTED' AND NOT EXISTS ("
        "SELECT 1 FROM execution_grants g JOIN lane_leases l ON l.lease_id=g.lease_id "
        "WHERE g.ticket_id=dispatch_tickets.ticket_id AND g.state='ACTIVE' "
        "AND g.expires_at>? AND l.state='ACTIVE' AND l.expiry>? "
        "AND l.grant_id=g.grant_id)",
        (mission_id, now_epoch, now_epoch),
    ).rowcount
    expired_tickets += stranded_tickets
    if expired_tickets or released_leases or expired_grants:
        bump_revision(con)
    return {"expired_tickets": expired_tickets, "expired_grants": expired_grants,
            "released_leases": released_leases}


def issue_ticket(state_path: str | Path, mission_id: str, activation=None, *,
                 expires_seconds: float = 300, now: float | None = None,
                 actor: str = "main") -> dict:
    mission_id = require_str(mission_id, "INVALID_SCOPE", "mission_id")
    act = None
    if activation is not None:
        act = _verify_activation(_load_obj(activation, "ACTIVATION_INVALID"))
        if act["mission_id"] != mission_id:
            raise AESError("ACTIVATION_MISSION_MISMATCH", "activation mission_id 不符")
    current_time = _now_epoch(now)
    with tx(state_path) as con:
        ms = con.execute("SELECT state FROM mission_states WHERE mission_id=?", (mission_id,)).fetchone()
        if ms is not None and ms["state"] == "STOPPED":
            raise AESError("MISSION_STOPPED", "mission STOPPED")
        stored_act = _require_active_activation(con, mission_id)
        if act is not None and act["digest"] != stored_act["digest"]:
            raise AESError("ACTIVATION_MISMATCH", "activation receipt 與目前 mission activation 不符")
        for key in ("activation_id", "goal_digest", "plan_id", "plan_revision", "plan_digest"):
            if act is not None and act.get(key) != stored_act.get(key):
                raise AESError("ACTIVATION_MISMATCH", f"activation {key} 不符")
        _require_mission_open(con, mission_id)
        plan_row, plan = _verified_current_plan(con, mission_id)
        if (plan_row["plan_id"] != stored_act["plan_id"]
                or plan_row["revision"] != stored_act["plan_revision"]
                or plan_row["digest"] != stored_act["plan_digest"]):
            raise AESError("PLAN_REVISION_STALE", "PlanRevision 已變更；需重新 activation")
        _reap_expired(con, mission_id, current_time)
        task_results = {r["task_id"]: r["status"] for r in con.execute(
            "SELECT task_id,status FROM task_results WHERE plan_id=? AND plan_revision=?",
            (plan["plan_id"], plan["revision"])).fetchall()}
        active_tickets = {r["task_id"]: r["state"] for r in con.execute(
            "SELECT task_id,state FROM dispatch_tickets WHERE mission_id=? "
            "AND plan_id=? AND plan_revision=?",
            (mission_id, plan["plan_id"], plan["revision"])).fetchall()}
        terminal = {"APPLIED", "MERGED", "ACCEPTED", "DONE"}
        if all(task_results.get(t["task_id"]) in terminal for t in plan["tasks"]):
            return {"ok": True, "done": True, "ticket": None, "mission_id": mission_id}
        tasks_by_id = {t["task_id"]: t for t in plan["tasks"]}
        lane_by_id = {l["lane_id"]: l for l in stored_act.get("lanes", [])}
        picked = None
        for t in plan["tasks"]:
            tid = t["task_id"]
            if task_results.get(tid) in terminal:
                continue
            if active_tickets.get(tid) in ("ISSUED", "GRANTED", "RESULT_RECORDED", "MERGED"):
                continue
            deps = t.get("depends_on") or []
            if any(task_results.get(d) not in terminal for d in deps):
                continue
            picked = t
            break
        if picked is None:
            return {"ok": True, "done": False, "waiting": True, "ticket": None,
                    "mission_id": mission_id}
        lane = lane_by_id.get(picked["lane_id"])
        if lane is None:
            raise AESError("TASK_LANE_UNKNOWN", "ticket task lane 不存在")
        lane_scopes = _norm_scope_input(lane.get("write_scope"), "LANES_SCOPE")
        for ts in picked["write_scope"]:
            if not any(_scope_covers(ls, ts) for ls in lane_scopes):
                raise AESError("TASK_SCOPE_OUTSIDE_LANE",
                               f"task {picked['task_id']} scope 不在 lane 授權範圍")
        now_iso = utcnow()
        ticket_base = {
            "schema_version": 1,
            "kind": "DISPATCH_TICKET",
            "mission_id": mission_id,
            "plan_id": plan["plan_id"],
            "plan_revision": plan["revision"],
            "plan_digest": plan["digest"],
            "activation_id": stored_act["activation_id"],
            "task_id": picked["task_id"],
            "lane_id": picked["lane_id"],
            "role": lane.get("role", "implementer"),
            "write_scope": picked["write_scope"],
            "base_commit": lane.get("base_commit"),
            "expected_output_schema": "AES_TASK_RESULT_V1",
            "single_use_nonce": secrets.token_hex(16),
            "issued_by": actor,
            "issued_at": now_iso,
            "expires_at": current_time + float(expires_seconds),
            "state": "ISSUED",
            "host_authenticity_verified": False,
            "claim_ceiling": CLAIM_CEILING,
        }
        ticket_base["ticket_id"] = "tkt-" + canonical_digest(ticket_base)[:16]
        ticket_base["digest"] = canonical_digest(ticket_base)
        con.execute(
            "INSERT INTO dispatch_tickets(ticket_id,mission_id,plan_id,plan_revision,plan_digest,"
            "task_id,lane_id,role,write_scope_json,base_commit,nonce,issued_at,expires_at,state,"
            "ticket_json,digest) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ticket_base["ticket_id"], mission_id, plan["plan_id"], plan["revision"],
             plan["digest"], picked["task_id"], picked["lane_id"], ticket_base["role"],
             json.dumps(ticket_base["write_scope"], ensure_ascii=False),
             ticket_base["base_commit"], ticket_base["single_use_nonce"], now_iso,
             ticket_base["expires_at"], "ISSUED",
             json.dumps(ticket_base, ensure_ascii=False, sort_keys=True), ticket_base["digest"]),
        )
        bump_revision(con)
    return {"ok": True, "done": False, "ticket": ticket_base}


def verify_ticket(ticket: dict) -> dict:
    if not isinstance(ticket, dict) or ticket.get("kind") != "DISPATCH_TICKET":
        raise AESError("TICKET_INVALID", "DispatchTicket 必須是物件")
    body = {k: v for k, v in ticket.items() if k != "digest"}
    if ticket.get("digest") != canonical_digest(body):
        raise AESError("TICKET_INVALID", "DispatchTicket digest 不符")
    for key in ("ticket_id", "mission_id", "plan_id", "plan_digest", "task_id", "lane_id",
                "role", "single_use_nonce", "activation_id"):
        require_str(ticket.get(key), "TICKET_INVALID", key)
    return ticket


def issue_grant(state_path: str | Path, ticket, *, actor: str = "main",
                ttl_seconds: float = 300, now: float | None = None) -> dict:
    t = verify_ticket(_load_obj(ticket, "TICKET_INVALID"))
    current_time = _now_epoch(now)
    with tx(state_path) as con:
        _require_mission_open(con, t["mission_id"])
        row = con.execute("SELECT * FROM dispatch_tickets WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
        if row is None or row["digest"] != t["digest"]:
            raise AESError("TICKET_INVALID", "ticket 未由 AES 發行或 digest 不符")
        if row["state"] != "ISSUED":
            raise AESError("TICKET_NOT_ISSUED", f"ticket 狀態 {row['state']} 不可 grant")
        if float(row["expires_at"]) <= current_time:
            raise AESError("TICKET_EXPIRED", "ticket 已過期")
        act = _require_active_activation(con, t["mission_id"])
        if act["activation_id"] != t["activation_id"]:
            raise AESError("ACTIVATION_MISMATCH", "ticket activation 與現行 activation 不符")
        plan_row, plan = _verified_current_plan(con, t["mission_id"])
        if (plan_row["plan_id"] != t["plan_id"] or plan_row["revision"] != t["plan_revision"]
                or plan_row["digest"] != t["plan_digest"]):
            raise AESError("PLAN_REVISION_STALE", "ticket 的 PlanRevision 已不是 current")
        task = next((x for x in plan["tasks"] if x["task_id"] == t["task_id"]), None)
        if task is None:
            raise AESError("TASK_NOT_FOUND", "ticket task 不在 current PlanRevision")
        if task["lane_id"] != t["lane_id"] or _norm_scope_input(task["write_scope"]) != _norm_scope_input(t["write_scope"]):
            raise AESError("TICKET_SCOPE_MISMATCH", "ticket 與 PlanRevision task lane/scope 不符")
        _reap_expired(con, t["mission_id"], current_time)
        existing_lease = con.execute(
            "SELECT lease_id FROM lane_leases WHERE lane_id=? AND state='ACTIVE' AND expiry>?",
            (t["lane_id"], current_time)).fetchone()
        if existing_lease is not None:
            raise AESError("LANE_LEASE_CONFLICT", "lane 已有 active lease；不得雙授權")
        max_active = int((load_profile(Path(__file__).resolve().parents[2])
                          .get("lanes") or {}).get("shared_max_active_children", 3))
        active_count = con.execute(
            "SELECT COUNT(*) AS n FROM lane_leases WHERE mission_id=? "
            "AND state='ACTIVE' AND expiry>?",
            (t["mission_id"], current_time)).fetchone()["n"]
        if int(active_count) >= max_active:
            raise AESError("ACTIVE_CHILDREN_LIMIT",
                           f"mission active children 已達上限 {max_active}")
        now_iso = utcnow()
        lease_id = "lease-" + secrets.token_hex(8)
        fencing = secrets.token_hex(16)
        attempt_id = hashlib.sha256(
            f"{t['plan_revision']}|1|{t['lane_id']}|{t['single_use_nonce']}".encode()).hexdigest()
        base = {
            "schema_version": 1,
            "kind": "EXECUTION_GRANT",
            "activation_id": act["activation_id"],
            "activation_digest": act["digest"],
            "mission_id": t["mission_id"],
            "goal_digest": act["goal_digest"],
            "plan_id": t["plan_id"],
            "plan_revision": t["plan_revision"],
            "plan_digest": t["plan_digest"],
            "task_id": t["task_id"],
            "lane_id": t["lane_id"],
            "role": t["role"],
            "write_scope": t["write_scope"],
            "profile": "aes-joint",
            "mode": act["mode"],
            "ticket_id": t["ticket_id"],
            "attempt_id": attempt_id,
            "issuer": actor,
            "lease_id": lease_id,
            "fencing_token": fencing,
            "aes_state_db": str(Path(state_path).resolve()),
            "issued_at": now_iso,
            "expires_at": min(float(t["expires_at"]), current_time + float(ttl_seconds)),
            "state": "ACTIVE",
            "host_authenticity_verified": False,
            "claim_ceiling": CLAIM_CEILING,
        }
        base["grant_id"] = "grant-" + canonical_digest(base)[:16]
        base["digest"] = canonical_digest(base)
        con.execute(
            "INSERT INTO execution_grants(grant_id,activation_id,mission_id,goal_digest,plan_id,"
            "plan_revision,plan_digest,task_id,lane_id,role,write_scope_json,profile,mode,ticket_id,"
            "attempt_id,issuer,lease_id,fencing_token,issued_at,expires_at,state,grant_json,digest,"
            "state_revision) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (base["grant_id"], base["activation_id"], base["mission_id"], base["goal_digest"],
             base["plan_id"], base["plan_revision"], base["plan_digest"], base["task_id"],
             base["lane_id"], base["role"], json.dumps(base["write_scope"], ensure_ascii=False),
             base["profile"], base["mode"], base["ticket_id"], base["attempt_id"],
             base["issuer"], base["lease_id"], base["fencing_token"], base["issued_at"],
             base["expires_at"], base["state"],
             json.dumps(base, ensure_ascii=False, sort_keys=True), base["digest"], 1),
        )
        lease = {
            "schema_version": 1,
            "kind": "LANE_LEASE",
            "lease_id": lease_id,
            "lane_id": t["lane_id"],
            "mission_id": t["mission_id"],
            "grant_id": base["grant_id"],
            "agent_id": actor,
            "fencing_token": fencing,
            "expiry": base["expires_at"],
            "heartbeat_at": now_iso,
            "state": "ACTIVE",
            "host_authenticity_verified": False,
            "claim_ceiling": CLAIM_CEILING,
        }
        lease["digest"] = canonical_digest(lease)
        con.execute(
            "INSERT INTO lane_leases(lease_id,lane_id,mission_id,grant_id,agent_id,"
            "fencing_token,expiry,heartbeat_at,state,lease_json,digest) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (lease_id, lease["lane_id"], lease["mission_id"], lease["grant_id"],
             lease["agent_id"], fencing, lease["expiry"], now_iso, "ACTIVE",
             json.dumps(lease, ensure_ascii=False, sort_keys=True), lease["digest"]),
        )
        con.execute("UPDATE dispatch_tickets SET state='GRANTED' WHERE ticket_id=?", (t["ticket_id"],))
        bump_revision(con)
    return {"ok": True, "grant": base, "lease": lease}


def verify_grant(state_path: str | Path, grant, task_id: str, lane_id: str,
                 write_scope, *, now: float | None = None) -> dict:
    g = _load_obj(grant, "GRANT_INVALID") if not isinstance(grant, dict) else grant
    task_id = require_str(task_id, "GRANT_INVALID", "task_id")
    lane_id = require_str(lane_id, "GRANT_INVALID", "lane_id")
    req_scope = _norm_scope_input(write_scope)
    reasons: list[str] = []
    gid = g.get("grant_id") if isinstance(g, dict) else None
    if not isinstance(g, dict) or g.get("kind") != "EXECUTION_GRANT":
        reasons.append("GRANT_INVALID")
        g = {}
    if g and g.get("digest") != canonical_digest({k: v for k, v in g.items() if k != "digest"}):
        reasons.append("GRANT_TAMPERED")
    if gid is None:
        reasons.append("GRANT_ID_MISSING")
    current_time = _now_epoch(now)
    with tx(state_path) as con:
        row = con.execute("SELECT * FROM execution_grants WHERE grant_id=?", (gid,)).fetchone() if gid else None
        if row is None:
            reasons.append("GRANT_NOT_FOUND")
            stored = {}
            mission_id = g.get("mission_id", "UNKNOWN")
            cur_rev = current_revision(con)
        else:
            stored = json.loads(row["grant_json"])
            mission_id = row["mission_id"]
            cur_rev = current_revision(con)
            if row["digest"] != g.get("digest") or stored.get("digest") != g.get("digest"):
                reasons.append("GRANT_DIGEST_MISMATCH")
            if row["state"] != "ACTIVE":
                reasons.append("GRANT_NOT_ACTIVE")
            if float(row["expires_at"]) <= current_time:
                reasons.append("GRANT_EXPIRED")
            ms = con.execute("SELECT state FROM mission_states WHERE mission_id=?", (mission_id,)).fetchone()
            if ms is not None and ms["state"] == "STOPPED":
                reasons.append("MISSION_STOPPED")
            elif ms is not None and ms["state"] == "ACCEPTED":
                reasons.append("MISSION_ACCEPTED")
            act = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
            if act is None or act["state"] != "ACTIVE" or act["activation_id"] != row["activation_id"]:
                reasons.append("ACTIVATION_STALE")
            plan_row = con.execute(
                "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
                (mission_id,)).fetchone()
            if (plan_row is None or plan_row["plan_id"] != row["plan_id"]
                    or plan_row["revision"] != row["plan_revision"]
                    or plan_row["digest"] != row["plan_digest"]):
                reasons.append("PLAN_REVISION_STALE")
            else:
                try:
                    plan_obj = json.loads(plan_row["plan_json"])
                    verify_plan_revision(plan_obj)
                    if (plan_obj.get("plan_id") != plan_row["plan_id"]
                            or plan_obj.get("revision") != plan_row["revision"]
                            or plan_obj.get("digest") != plan_row["digest"]
                            or plan_obj.get("mission_id") != mission_id):
                        raise AESError("PLAN_REVISION_INVALID", "stored plan mismatch")
                except (AESError, ValueError, TypeError, KeyError):
                    reasons.append("PLAN_REVISION_INVALID")
            lease = con.execute("SELECT * FROM lane_leases WHERE lease_id=?", (row["lease_id"],)).fetchone()
            if (lease is None or lease["state"] != "ACTIVE"
                    or float(lease["expiry"]) <= current_time
                    or lease["fencing_token"] != row["fencing_token"]
                    or lease["lane_id"] != row["lane_id"]
                    or lease["grant_id"] != row["grant_id"]):
                reasons.append("LEASE_INVALID_OR_EXPIRED")
            if row["task_id"] != task_id:
                reasons.append("WRONG_TASK")
            if row["lane_id"] != lane_id:
                reasons.append("WRONG_LANE")
            if _norm_scope_input(row["write_scope_json"]) != req_scope:
                reasons.append("WRONG_WRITE_SCOPE")
        decision = "ALLOW" if not reasons else "DENY"
        inputs_digest = canonical_digest({
            "grant_digest": g.get("digest"),
            "task_id": task_id,
            "lane_id": lane_id,
            "write_scope": req_scope,
            "state_revision": cur_rev,
        })
        verification_id = "gv-" + secrets.token_hex(8)
        safe_gid = gid if isinstance(gid, str) and gid.strip() else ("missing-" + verification_id[:16])
        receipt = {
            "schema_version": 1,
            "kind": "GRANT_VERIFICATION_RECEIPT",
            "verification_id": verification_id,
            "grant_id": gid,
            "mission_id": mission_id,
            "lease_id": row["lease_id"] if row is not None else None,
            "attempt_id": row["attempt_id"] if row is not None else None,
            "fencing_token": row["fencing_token"] if row is not None else None,
            "role": row["role"] if row is not None else None,
            "verified_at": utcnow(),
            "state_revision": cur_rev,
            "inputs_digest": inputs_digest,
            "decision": decision,
            "reasons": sorted(set(reasons)),
            "task_id": task_id,
            "lane_id": lane_id,
            "write_scope": req_scope,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        receipt["digest"] = canonical_digest(receipt)
        con.execute(
            "INSERT INTO grant_verifications(verification_id,grant_id,verified_at,state_revision,"
            "inputs_digest,decision,reasons_json,digest,receipt_json) VALUES(?,?,?,?,?,?,?,?,?)",
            (verification_id, safe_gid, receipt["verified_at"], cur_rev, inputs_digest,
             decision, json.dumps(receipt["reasons"], ensure_ascii=False), receipt["digest"],
             json.dumps(receipt, ensure_ascii=False, sort_keys=True)),
        )
    return {**receipt, "ok": decision == "ALLOW", "exit_code": 0 if decision == "ALLOW" else 2}


def _verify_event_envelope(event: dict) -> dict:
    if not isinstance(event, dict):
        raise AESError("EVENT_INVALID", "HostEventEnvelope 必須是物件")
    for key in ("event_id", "ticket_id", "event_type", "observed_at"):
        require_str(event.get(key), "EVENT_INVALID", key)
    if event["event_type"] not in ALLOWED_EVENT_TYPES:
        raise AESError("EVENT_INVALID", f"未知 event_type：{event['event_type']}")
    _parse_ts(event["observed_at"], "observed_at")
    if event["event_type"] in ("SPAWNED", "STARTED", "WORKTREE_READY", "RESULT", "FINISHED"):
        require_str(event.get("parent_agent_id"), "EVENT_INVALID", "parent_agent_id")
        require_str(event.get("child_agent_id"), "EVENT_INVALID", "child_agent_id")
    if event["event_type"] == "SPAWNED":
        _parse_ts(event.get("started_at"), "started_at")
    if event["event_type"] == "WORKTREE_READY":
        require_str(event.get("worktree_path"), "EVENT_INVALID", "worktree_path")
        if not isinstance(event.get("base_commit"), str) or not HEX_COMMIT.match(event["base_commit"]):
            raise AESError("EVENT_INVALID", "WORKTREE_READY 需要合法 base_commit")
    if event["event_type"] == "FINISHED" and event.get("finished_at") is not None:
        _parse_ts(event["finished_at"], "finished_at")
    if event["event_type"] == "RESULT" and event.get("output_digest") is not None:
        require_hex64(event["output_digest"], "EVENT_INVALID", "output_digest")
    return event


def record_event(state_path: str | Path, ticket, event, raw_path: str | Path | None = None,
                 *, actor: str = "main") -> dict:
    t = verify_ticket(_load_obj(ticket, "TICKET_INVALID"))
    ev = _verify_event_envelope(_load_obj(event, "EVENT_INVALID") if isinstance(event, (str, Path)) else event)
    if ev["ticket_id"] != t["ticket_id"] or t["mission_id"] != ev.get("mission_id", t["mission_id"]):
        raise AESError("EVENT_TICKET_MISMATCH", "event ticket/mission 不符")
    envelope_digest = canonical_digest(ev)
    raw_ref = None
    raw_src_digest = None
    evidence_class = "COOPERATIVE_OBSERVATION"
    source_interface = ev.get("source_interface")
    if raw_path is not None:
        rp = Path(raw_path)
        if not rp.is_file():
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event file 不存在")
        data = rp.read_bytes()
        try:
            raw_obj = json.loads(data.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise AESError("HOST_EVENT_RAW_INVALID", f"raw event JSON 無效：{exc}") from exc
        if not isinstance(raw_obj, dict):
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event 必須是物件")
        if raw_obj.get("kind") != "CODEX_NATIVE_EVENT_RAW_EXPORT" or raw_obj.get("host_family") != "codex":
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event kind/host_family 不符")
        for key in ("event_id", "ticket_id", "event_type", "source_interface", "host_version", "observed_at"):
            require_str(raw_obj.get(key), "HOST_EVENT_RAW_INVALID", key)
        if raw_obj["source_interface"] not in ALLOWED_EVENT_SOURCE_INTERFACES:
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event source_interface 未 pin")
        if (raw_obj["event_id"] != ev["event_id"] or raw_obj["ticket_id"] != ev["ticket_id"]
                or raw_obj["event_type"] != ev["event_type"]):
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event 與 envelope id/ticket/type 不符")
        if raw_obj["observed_at"] != ev.get("observed_at"):
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event observed_at 與 envelope 不符")
        if ev.get("source_interface") is not None and raw_obj["source_interface"] != ev["source_interface"]:
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event source_interface 與 envelope 不符")
        if raw_obj.get("payload") != ev:
            raise AESError("HOST_EVENT_RAW_INVALID", "raw event payload 與 envelope 全文不符")
        raw_ref = str(rp)
        raw_src_digest = hashlib.sha256(data).hexdigest()
        source_interface = raw_obj["source_interface"]
        evidence_class = (
            "HOST_RAW_VERIFIED_LOCAL" if is_trusted_raw_path(rp)
            else "COOPERATIVE_OBSERVATION"
        )
    with tx(state_path) as con:
        _require_mission_open(con, t["mission_id"])
        trow = con.execute("SELECT * FROM dispatch_tickets WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
        if trow is None or trow["digest"] != t["digest"]:
            raise AESError("TICKET_INVALID", "ticket 未由 AES 發行")
        if trow["state"] not in ("GRANTED", "RESULT_RECORDED"):
            raise AESError("EVENT_NEEDS_GRANT", "native 事件必須先有 ticket grant/lease")
        _require_active_grant_for_ticket(con, t["ticket_id"], _now_epoch())
        erow = con.execute("SELECT * FROM host_events WHERE event_id=?", (ev["event_id"],)).fetchone()
        if erow is not None:
            if erow["digest"] == envelope_digest:
                v = con.execute("SELECT verification_json FROM host_event_verifications WHERE verification_id=?",
                                (erow["verification_id"],)).fetchone()
                return {"ok": True, "verification": json.loads(v["verification_json"]), "reused": True}
            raise AESError("EVENT_DIGEST_CONFLICT", "event_id 重播但 digest 不同")
        verification_id = "vev-" + secrets.token_hex(8)
        verification = {
            "schema_version": 1,
            "kind": "HOST_EVENT_VERIFICATION_RECEIPT",
            "verification_id": verification_id,
            "event_id": ev["event_id"],
            "ticket_id": ev["ticket_id"],
            "verifier_id": "aes.host_event_parser.v1",
 "verifier_version": "0.9.0",
            "raw_source_ref": raw_ref,
            "source_digest": raw_src_digest,
            "observed_digest": envelope_digest,
            "observed_at": ev["observed_at"],
            "verified_at": utcnow(),
            "evidence_class": evidence_class,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
        }
        verification["digest"] = canonical_digest(verification)
        con.execute(
            "INSERT INTO host_events(event_id,ticket_id,mission_id,event_type,digest,"
            "envelope_json,evidence_class,source_interface,raw_source_ref,raw_source_digest,"
            "verification_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (ev["event_id"], ev["ticket_id"], t["mission_id"], ev["event_type"], envelope_digest,
             json.dumps(ev, ensure_ascii=False, sort_keys=True), evidence_class,
             source_interface, raw_ref, raw_src_digest, verification_id, verification["verified_at"]),
        )
        con.execute(
            "INSERT INTO host_event_verifications(verification_id,event_id,verification_digest,"
            "verification_json,created_at) VALUES(?,?,?,?,?)",
            (verification_id, ev["event_id"], verification["digest"],
             json.dumps(verification, ensure_ascii=False, sort_keys=True), verification["verified_at"]),
        )
        bump_revision(con)
    return {"ok": True, "verification": verification, "reused": False}


def _ticket_effect_context(state_path: str | Path, ticket) -> dict:
    """Resolve effect context only from the persisted ticket/grant/lease rows."""
    t = verify_ticket(_load_obj(ticket, "TICKET_INVALID"))
    with tx(state_path) as con:
        trow = con.execute(
            "SELECT * FROM dispatch_tickets WHERE ticket_id=?",
            (t["ticket_id"],),
        ).fetchone()
        if trow is None or trow["digest"] != t["digest"]:
            raise AESError("TICKET_INVALID", "ticket 未由 AES 發行")
        if trow["state"] != "GRANTED":
            raise AESError("TICKET_NOT_GRANTED",
                           f"effect 需要 GRANTED ticket，目前 {trow['state']}")
        _require_mission_open(con, t["mission_id"])
        grow = con.execute(
            "SELECT * FROM execution_grants WHERE ticket_id=? AND state='ACTIVE' "
            "ORDER BY rowid DESC LIMIT 1",
            (t["ticket_id"],),
        ).fetchone()
        if grow is None:
            raise AESError("GRANT_REQUIRED", "ticket 沒有 active execution grant")
        lease = con.execute(
            "SELECT * FROM lane_leases WHERE lease_id=?",
            (grow["lease_id"],),
        ).fetchone()
        if lease is None or lease["state"] != "ACTIVE":
            raise AESError("LEASE_REQUIRED", "grant 沒有 active lane lease")
        if (lease["grant_id"] != grow["grant_id"]
                or lease["mission_id"] != grow["mission_id"]):
            raise AESError("LEASE_GRANT_MISMATCH", "lease 與 grant 不屬於同一 mission")
        grant = json.loads(grow["grant_json"])
        return {
            "ticket": t,
            "grant": grant,
            "lease_id": grow["lease_id"],
            "grant_id": grow["grant_id"],
            "mission_id": grow["mission_id"],
            "goal_digest": grow["goal_digest"],
            "plan_revision": int(grow["plan_revision"]),
            "lane_id": grow["lane_id"],
            "nonce": t["single_use_nonce"],
        }


def _invoke_effective_begin_effect(*args, **kwargs) -> dict:
    """The single orchestrator gateway to effects_v2.begin_effect.

    Production code must call :func:`begin_effect` instead of reaching into
    ``effects_v2`` directly.  This helper is intentionally private so the
    wrapper remains the one stable entry point.
    """
    return effects_v2.begin_effect(*args, **kwargs)


def begin_effect(
    state_path: str | Path,
    ticket=None,
    *,
    mission_id: str | None = None,
    scope: str | None = None,
    goal_digest: str | None = None,
    logical_operation: str,
    target: str,
    semantic_input_digest: str,
    plan_revision: int | None = None,
    round_no: int = 1,
    lane_id: str | None = None,
    nonce: str | None = None,
    grant_id: str | None = None,
    lease_id: str | None = None,
    action_kind: str | None = None,
    change_class: str | None = None,
    evidence: dict | None = None,
    budget: dict | None = None,
    reversibility: str | None = None,
    externality: str | None = None,
    egress_class: str | None = None,
    sole_copy: bool | None = None,
    audit_core_bypass: bool = False,
    intent_conflict: bool | None = None,
    rollback_path_recorded: bool | None = None,
) -> dict:
    """Canonical orchestrator effect gate.

    In the main control-plane path (activate -> next -> grant -> verify ->
    effect -> record-result -> verify-accept), callers pass the persisted
    dispatch ticket.  The wrapper resolves the active grant/lease, verifies
    the grant freshly, chooses the matching write scope, and invokes the
    pinned policy gate through ``effects_v2.begin_effect``.

    Explicit legacy-shaped arguments are accepted only when no ticket is
    supplied; they still travel through this same wrapper and pinned gate.
    """
    t = None
    verification = None
    if ticket is not None:
        ctx = _ticket_effect_context(state_path, ticket)
        t = ctx["ticket"]
        if mission_id is not None and mission_id != ctx["mission_id"]:
            raise AESError("TICKET_MISSION_MISMATCH", "mission_id 與 ticket 不符")
        if grant_id is not None and grant_id != ctx["grant_id"]:
            raise AESError("GRANT_MISMATCH", "grant_id 與 ticket 的 active grant 不符")
        if lease_id is not None and lease_id != ctx["lease_id"]:
            raise AESError("LEASE_MISMATCH", "lease_id 與 ticket 的 active lease 不符")
        mission_id = ctx["mission_id"]
        goal_digest = ctx["goal_digest"]
        plan_revision = ctx["plan_revision"]
        lane_id = ctx["lane_id"]
        nonce = ctx["nonce"]
        grant_id = ctx["grant_id"]
        lease_id = ctx["lease_id"]
        round_no = 1
        target_norm = str(target or "").replace("\\", "/").casefold()
        scopes = [str(s).replace("\\", "/").strip("/").casefold()
                  for s in (ctx["grant"].get("write_scope") or [])]
        matching = [s for s in scopes
                    if s == "*" or target_norm == s or target_norm.startswith(s + "/")]
        if not matching:
            raise AESError("EFFECT_GRANT_SCOPE_MISMATCH",
                           "effect target 不在 ticket/grant write_scope 內")
        if scope is None:
            scope = sorted(matching, key=len, reverse=True)[0]
        verification = verify_grant(
            state_path, ctx["grant"], t["task_id"], t["lane_id"],
            t["write_scope"],
        )
        if verification.get("decision") != "ALLOW":
            raise AESError(
                "EFFECT_GRANT_DENY",
                f"grant verification denied: {verification.get('reasons')}",
            )
    else:
        for name, value in (("mission_id", mission_id), ("goal_digest", goal_digest),
                            ("lane_id", lane_id), ("nonce", nonce),
                            ("scope", scope), ("grant_id", grant_id),
                            ("lease_id", lease_id)):
            if not isinstance(value, str) or not value.strip():
                raise AESError("EFFECT_CONTEXT_REQUIRED",
                               f"無 ticket 時必須提供 {name}")
        if not isinstance(plan_revision, int) or isinstance(plan_revision, bool):
            raise AESError("EFFECT_CONTEXT_REQUIRED", "plan_revision 必須整數")
    result = _invoke_effective_begin_effect(
        state_path, mission_id,
        scope=scope, goal_digest=goal_digest,
        logical_operation=logical_operation, target=target,
        semantic_input_digest=semantic_input_digest,
        plan_revision=int(plan_revision), round_no=round_no,
        lane_id=lane_id, nonce=nonce, grant_id=grant_id, lease_id=lease_id,
        action_kind=action_kind, change_class=change_class,
        evidence=evidence, budget=budget, reversibility=reversibility,
        externality=externality, egress_class=egress_class,
        sole_copy=sole_copy, audit_core_bypass=audit_core_bypass,
        intent_conflict=intent_conflict,
        rollback_path_recorded=rollback_path_recorded,
    )
    return {
        **result,
        "orchestrator_wrapper": "aes.orchestrator.begin_effect",
        "ticket_id": t["ticket_id"] if t is not None else None,
        "grant_verification_digest": (
            verification.get("digest") if verification else None
        ),
    }


def execute_effect(state_path: str | Path, ticket, *, action=None,
                   **effect_kwargs) -> dict:
    """Run one policy-gated effect: begin -> action -> complete.

    If ``begin_effect`` reports an already-APPLIED effect, the action is not
    replayed.  Action exceptions mark the effect UNKNOWN before propagating so
    an UNKNOWN attempt can never be silently retried as a new effect.
    """
    started = begin_effect(state_path, ticket, **effect_kwargs)
    if started.get("reused") is True and started.get("state") == "APPLIED":
        return {"ok": True, "effect": started, "action_executed": False,
                "action_result": None}
    action_result = None
    if callable(action):
        try:
            action_result = action()
        except Exception:
            mark_unknown_effect(
                state_path, started["effect_id"], started["attempt_id"],
                started["mission_id"] if "mission_id" in started
                else _ticket_effect_context(state_path, ticket)["mission_id"],
                "effect_action_raised",
            )
            raise
    completed = complete_effect(
        state_path, started["effect_id"], started["attempt_id"],
        _ticket_effect_context(state_path, ticket)["mission_id"],
    )
    return {
        "ok": True,
        "effect": {**started, **completed},
        "action_executed": callable(action),
        "action_result": action_result,
    }


def complete_effect(state_path: str | Path, effect_id: str, attempt_id: str,
                    mission_id: str) -> dict:
    return effects_v2.complete_effect(state_path, effect_id, attempt_id, mission_id)


def mark_unknown_effect(state_path: str | Path, effect_id: str,
                        attempt_id: str, mission_id: str,
                        reason: str = "crash") -> dict:
    return effects_v2.mark_unknown_effect(
        state_path, effect_id, attempt_id, mission_id, reason)


def reconcile_effect(state_path: str | Path, effect_id: str, outcome: str,
                     evidence_ref: str, mission_id: str) -> dict:
    return effects_v2.reconcile_effect(
        state_path, effect_id, outcome, evidence_ref, mission_id)


def effect_status(state_path: str | Path, effect_id: str,
                  mission_id: str) -> dict:
    return effects_v2.effect_status(state_path, effect_id, mission_id)


def record_result(state_path: str | Path, ticket, raw_result, *,
                  actor: str = "main", effect_id: str | None = None,
                  attempt_id: str | None = None) -> dict:
    t = verify_ticket(_load_obj(ticket, "TICKET_INVALID"))
    raw_ref = None
    if isinstance(raw_result, (str, Path)):
        p = Path(raw_result)
        if not p.is_file():
            raise AESError("RESULT_FILE_MISSING", f"raw result 不存在：{p}")
        data = p.read_bytes()
        try:
            obj = json.loads(data.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise AESError("RESULT_INVALID", f"raw result JSON 無效：{exc}") from exc
        digest = hashlib.sha256(data).hexdigest()
        raw_ref = str(p)
    else:
        obj = raw_result
        digest = canonical_digest(obj)
    if not isinstance(obj, dict) or not obj:
        raise AESError("RESULT_INVALID", "raw result 必須是非空 JSON object")
    with tx(state_path) as con:
        trow = con.execute("SELECT * FROM dispatch_tickets WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
        if trow is None or trow["digest"] != t["digest"]:
            raise AESError("TICKET_INVALID", "ticket 未由 AES 發行")
        if trow["state"] == "RESULT_RECORDED":
            tr = con.execute(
                "SELECT raw_json,result_digest FROM task_results WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
            if tr is not None and tr["result_digest"] == digest:
                receipt = {
                    "schema_version": 1, "kind": "AES_RESULT_RECEIPT", "ok": True,
                    "mission_id": t["mission_id"], "task_id": t["task_id"],
                    "ticket_id": t["ticket_id"], "result_digest": digest,
                    "raw_result_ref": raw_ref, "reused": True, "recorded_by": actor,
                    "recorded_at": utcnow(), "host_authenticity_verified": False,
                    "claim_ceiling": CLAIM_CEILING,
                }
                receipt["digest"] = canonical_digest({k: v for k, v in receipt.items() if k != "digest"})
                return receipt
            raise AESError("RESULT_DIGEST_CONFLICT", "ticket 已有不同 result")
        if trow["state"] != "GRANTED":
            raise AESError("RESULT_NEEDS_GRANT", "record-result 之前必須有有效 grant")
        _require_mission_open(con, t["mission_id"])
        _require_active_grant_for_ticket(con, t["ticket_id"], _now_epoch())
        grows = con.execute(
            "SELECT grant_id FROM execution_grants WHERE ticket_id=? AND state='ACTIVE'",
            (t["ticket_id"],)).fetchall()
        grant_id = grows[0]["grant_id"] if grows else None
        if grant_id is None:
            raise AESError("GRANT_REQUIRED", "找不到 ticket 的 active grant")
        # Every ticket result in the orchestrator main path must be backed by
        # an APPLIED effect that was begun through begin_effect and persisted
        # with a matching policy decision.  Legacy callers cannot bypass it.
        tables = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        effect_row = None
        if {"policy_effect_facts", "policy_decisions"} <= tables:
            effect_row = con.execute(
                "SELECT ea.effect_id, ea.attempt_id, ea.state,"
                " pf.decision_id AS policy_decision_id,"
                " pd.receipt_digest AS policy_receipt_digest,"
                " pd.verdict AS policy_verdict"
                " FROM effect_attempts ea"
                " JOIN policy_effect_facts pf"
                "   ON pf.effect_id=ea.effect_id AND pf.mission_id=ea.mission_id"
                " JOIN policy_decisions pd"
                "   ON pd.decision_id=pf.decision_id AND pd.mission_id=ea.mission_id"
                " WHERE ea.mission_id=? AND ea.grant_id=? AND ea.state='APPLIED'"
                " ORDER BY ea.rowid DESC LIMIT 1",
                (t["mission_id"], grant_id),
            ).fetchone()
        if effect_row is None:
            raise AESError(
                "RESULT_EFFECT_REQUIRED",
                "record-result 需要先完成 policy-gated APPLIED effect",
            )
        if effect_id is not None and effect_id != effect_row["effect_id"]:
            raise AESError("RESULT_EFFECT_MISMATCH", "effect_id 與 ticket 記錄不符")
        if attempt_id is not None and attempt_id != effect_row["attempt_id"]:
            raise AESError("RESULT_ATTEMPT_MISMATCH", "attempt_id 與 ticket 記錄不符")
        if str(effect_row["policy_verdict"] or "").upper() != "AUTO":
            raise AESError("RESULT_EFFECT_POLICY_INVALID",
                           "持久化 policy decision 非 AUTO ALLOW")
        effect_meta = {
            "effect_id": effect_row["effect_id"],
            "attempt_id": effect_row["attempt_id"],
            "policy_decision_id": effect_row["policy_decision_id"],
            "policy_receipt_digest": effect_row["policy_receipt_digest"],
        }
        now_iso = utcnow()
        con.execute(
            "INSERT INTO task_results(plan_id,plan_revision,task_id,mission_id,ticket_id,"
            "grant_id,status,result_digest,raw_json,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(plan_id,plan_revision,task_id) DO UPDATE SET ticket_id=excluded.ticket_id,"
            "grant_id=excluded.grant_id,status='RESULT_RECORDED',result_digest=excluded.result_digest,"
            "raw_json=excluded.raw_json,updated_at=excluded.updated_at",
            (t["plan_id"], t["plan_revision"], t["task_id"], t["mission_id"], t["ticket_id"],
             grant_id, "RESULT_RECORDED", digest,
             json.dumps(obj, ensure_ascii=False, sort_keys=True), now_iso),
        )
        con.execute("UPDATE dispatch_tickets SET state='RESULT_RECORDED' WHERE ticket_id=?",
                    (t["ticket_id"],))
        bump_revision(con)
    receipt = {
        "schema_version": 1,
        "kind": "AES_RESULT_RECEIPT",
        "ok": True,
        "mission_id": t["mission_id"],
        "task_id": t["task_id"],
        "ticket_id": t["ticket_id"],
        "grant_id": grant_id,
        "result_digest": digest,
        "raw_result_ref": raw_ref,
        **effect_meta,
        "reused": False,
        "recorded_by": actor,
        "recorded_at": utcnow(),
        "host_authenticity_verified": False,
        "claim_ceiling": CLAIM_CEILING,
    }
    receipt["digest"] = canonical_digest(receipt)
    return receipt


def verify_delegation_receipt(receipt: dict) -> dict:
    if not isinstance(receipt, dict) or receipt.get("kind") != "DELEGATION_RECEIPT":
        raise AESError("DELEGATION_INVALID", "需要 DELEGATION_RECEIPT")
    body = {k: v for k, v in receipt.items() if k != "digest"}
    if receipt.get("digest") != canonical_digest(body):
        raise AESError("DELEGATION_INVALID", "DelegationReceipt digest 不符")
    for key in ("delegation_id", "ticket_id", "mission_id", "lane_id", "task_id",
                "parent_agent_id", "child_agent_id", "worktree_path", "base_commit",
                "output_digest"):
        require_str(receipt.get(key), "DELEGATION_INVALID", key)
    return receipt


def merge(state_path: str | Path, delegation, merge_commit: str, *,
          actor: str = "main") -> dict:
    d = verify_delegation_receipt(_load_obj(delegation, "DELEGATION_INVALID"))
    if not isinstance(merge_commit, str) or not HEX_COMMIT.match(merge_commit):
        raise AESError("MERGE_COMMIT_INVALID", "merge_commit 必須是 7–64 hex commit")
    if d.get("evidence_class") != "HOST_RAW_VERIFIED_LOCAL":
        raise AESError("DELEGATION_NOT_RAW_VERIFIED",
                       "cooperative observation 不得進 strict merge；需要 raw verified host events")
    with tx(state_path) as con:
        drow = con.execute("SELECT * FROM delegations WHERE delegation_id=?",
                           (d["delegation_id"],)).fetchone()
        if drow is None or drow["digest"] != d["digest"]:
            raise AESError("DELEGATION_INVALID", "delegation 未由 AES 驗證記錄")
        if drow["ledger_status"] == "MERGED":
            if drow["merge_commit"] == merge_commit:
                return {"ok": True, "delegation": json.loads(drow["receipt_json"]), "reused": True}
            raise AESError("MERGE_CONFLICT", "delegation 已 merge 到不同 commit")
        _require_mission_open(con, d["mission_id"])
        tr = con.execute(
            "SELECT * FROM task_results WHERE plan_id=? AND plan_revision=? AND task_id=?",
            (d["plan_id"], d["plan_revision"], d["task_id"])).fetchone()
        if tr is None or tr["ticket_id"] != d["ticket_id"]:
            raise AESError("RESULT_REQUIRED", "merge 前必須有 record-result")
        try:
            _require_active_grant_for_ticket(con, d["ticket_id"], _now_epoch())
        except AESError:
            # A result recorded before expiry remains mergeable after the
            # grant/lease expires, so RESULT_RECORDED can never deadlock.
            ticket_row = con.execute(
                "SELECT state FROM dispatch_tickets WHERE ticket_id=?",
                (d["ticket_id"],)).fetchone()
            recorded = _parse_ts(tr["updated_at"], "task_result.updated_at").timestamp()
            grants = con.execute(
                "SELECT * FROM execution_grants WHERE ticket_id=? ORDER BY rowid DESC",
                (d["ticket_id"],)).fetchall()
            lease_ok = False
            for grow in grants:
                lrow = con.execute(
                    "SELECT * FROM lane_leases WHERE lease_id=?",
                    (grow["lease_id"],)).fetchone()
                if (ticket_row is not None and ticket_row["state"] == "RESULT_RECORDED"
                        and lrow is not None
                        and lrow["grant_id"] == grow["grant_id"]
                        and recorded <= float(grow["expires_at"])
                        and recorded <= float(lrow["expiry"])):
                    lease_ok = True
                    break
            if not lease_ok:
                raise
        now_iso = utcnow()
        merged = dict(d)
        merged.update({"status": "MERGED", "merged_commit": merge_commit,
                       "merged_by": actor, "merged_at": now_iso})
        merged.pop("digest", None)
        merged["digest"] = canonical_digest(merged)
        con.execute(
            "UPDATE delegations SET ledger_status='MERGED', merge_commit=?, receipt_json=?, "
            "digest=? WHERE delegation_id=?",
            (merge_commit, json.dumps(merged, ensure_ascii=False, sort_keys=True),
             merged["digest"], d["delegation_id"]),
        )
        con.execute(
            "UPDATE task_results SET status='MERGED', updated_at=? "
            "WHERE plan_id=? AND plan_revision=? AND task_id=?",
            (now_iso, d["plan_id"], d["plan_revision"], d["task_id"]),
        )
        con.execute("UPDATE dispatch_tickets SET state='MERGED' WHERE ticket_id=?",
                    (d["ticket_id"],))
        con.execute("UPDATE execution_grants SET state='CONSUMED', state_revision=state_revision+1 "
                    "WHERE ticket_id=? AND state IN ('ACTIVE','EXPIRED')", (d["ticket_id"],))
        con.execute("UPDATE lane_leases SET state='RELEASED' WHERE grant_id IN "
                    "(SELECT grant_id FROM execution_grants WHERE ticket_id=?) "
                    "AND state='ACTIVE'", (d["ticket_id"],))
        bump_revision(con)
    return {"ok": True, "delegation": merged, "reused": False}


def _resolve_ref(ref: str, base: Path, code: str) -> Path:
    require_str(ref, code, "ref")
    p = Path(ref)
    if not p.is_absolute():
        p = base / p
    p = p.resolve()
    if not p.is_file():
        raise AESError(code, f"引用檔案不存在：{p}")
    return p


def verify_reviewer_receipt(receipt: dict, *, candidate_digest: str,
                            plan_digest: str, oracle_digest: str,
                            base_dir: Path, maker_context_id: str | None = None) -> dict:
    if not isinstance(receipt, dict) or receipt.get("kind") != "REVIEWER_RECEIPT":
        raise AESError("REVIEWER_RECEIPT_INVALID", "需要 REVIEWER_RECEIPT")
    body = {k: v for k, v in receipt.items() if k != "digest"}
    if receipt.get("digest") != canonical_digest(body):
        raise AESError("REVIEWER_RECEIPT_INVALID", "ReviewerReceipt digest 不符")
    if receipt.get("read_only") is not True or receipt.get("no_repair") is not True:
        raise AESError("REVIEWER_RECEIPT_INVALID", "fresh reviewer 必須 read_only/no_repair")
    if receipt.get("fresh_context") is not True:
        raise AESError("REVIEWER_RECEIPT_INVALID", "reviewer 必須是新 context/session")
    ctx = require_str(receipt.get("reviewer_context_id"), "REVIEWER_RECEIPT_INVALID", "reviewer_context_id")
    if not isinstance(maker_context_id, str) or not maker_context_id.strip():
        raise AESError("REVIEWER_RECEIPT_INVALID", "maker_context_id 必須由 acceptance 明確提供")
    maker = maker_context_id
    if maker == ctx:
        raise AESError("REVIEWER_RECEIPT_INVALID", "maker 自審或同 context 不得 ACCEPT")
    if receipt.get("maker_context_id") not in (None, maker):
        raise AESError("REVIEWER_RECEIPT_INVALID", "reviewer receipt maker_context_id 不符")
    if receipt.get("candidate_digest") != candidate_digest:
        raise AESError("REVIEWER_RECEIPT_INVALID", "candidate_digest 不符")
    if receipt.get("plan_digest") != plan_digest or receipt.get("oracle_digest") != oracle_digest:
        raise AESError("REVIEWER_RECEIPT_INVALID", "plan/oracle digest 不符")
    if receipt.get("verdict") not in ("ACCEPT", "ACCEPTED", "PASS"):
        raise AESError("REVIEWER_RECEIPT_INVALID", "reviewer verdict 不是 ACCEPT")
    raw = _resolve_ref(receipt.get("raw_ref"), base_dir, "REVIEWER_RECEIPT_INVALID")
    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    if receipt.get("raw_digest") != digest:
        raise AESError("REVIEWER_RECEIPT_INVALID", "review raw digest 不符")
    return receipt


def verify_accept(state_path: str | Path, acceptance,
                  reviewer_receipt=None) -> dict:
    base_dir = Path.cwd()
    if isinstance(acceptance, (str, Path)):
        ap = Path(acceptance)
        acc = ledger.read_json_file(ap, "ACCEPTANCE_RECEIPT_INVALID")
        base_dir = ap.resolve().parent
    else:
        acc = acceptance
    if not isinstance(acc, dict) or acc.get("kind") != "ACCEPTANCE_RECEIPT":
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "需要 ACCEPTANCE_RECEIPT")
    body = {k: v for k, v in acc.items() if k != "digest"}
    if acc.get("digest") != canonical_digest(body):
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "AcceptanceReceipt digest 不符")
    for key in ("mission_id", "activation_id", "plan_id", "plan_digest",
                "goal_digest", "subject_digest", "oracle_digest", "test_raw_ref",
                "fresh_review_ref", "maker_context_id"):
        require_str(acc.get(key), "ACCEPTANCE_RECEIPT_INVALID", key)
    for key in ("subject_digest", "plan_digest", "goal_digest", "oracle_digest",
                "test_raw_sha256"):
        require_hex64(acc.get(key), "ACCEPTANCE_RECEIPT_INVALID", key)
    acc_pr = acc.get("plan_revision")
    if isinstance(acc_pr, bool) or not isinstance(acc_pr, int) or acc_pr < 1:
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "plan_revision 必須正整數")
    cases = acc.get("exact_cases")
    if not isinstance(cases, list) or not cases or len(set(cases)) != len(cases):
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "exact_cases 必須是非空且唯一")
    if any(not isinstance(c, str) or not c.strip() for c in cases):
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "exact_cases 必須是非空字串")
    scope = acc.get("acceptance_scope", "TASK")
    if scope not in ("TASK", "PHASE", "MISSION"):
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "acceptance_scope 必須是 TASK/PHASE/MISSION")
    if acc.get("verdict") != "ACCEPTED":
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "acceptance verdict 必須 ACCEPTED")
    round_no = acc.get("round_no")
    if isinstance(round_no, bool) or not isinstance(round_no, int) or not 1 <= round_no <= 3:
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "round_no 必須 1..3")
    test_raw = _resolve_ref(acc["test_raw_ref"], base_dir, "ACCEPTANCE_RECEIPT_INVALID")
    test_raw_digest = hashlib.sha256(test_raw.read_bytes()).hexdigest()
    if acc["test_raw_sha256"] != test_raw_digest:
        raise AESError("ACCEPTANCE_RECEIPT_INVALID", "test_raw hash 不符")
    _resolve_ref(acc["fresh_review_ref"], base_dir, "ACCEPTANCE_RECEIPT_INVALID")
    if scope in ("TASK", "PHASE"):
        known_cases = set()
        for candidate in (
            base_dir / "AMBP" / "acceptance" / "cases.tsv",
            Path(__file__).resolve().parents[2] / "AMBP" / "acceptance" / "cases.tsv",
        ):
            if candidate.is_file():
                with candidate.open(encoding="utf-8") as fh:
                    reader = csv.DictReader(fh, delimiter="\t")
                    known_cases = {row.get("case_id") for row in reader
                                   if isinstance(row.get("case_id"), str)}
                break
        if not known_cases:
            raise AESError("ACCEPTANCE_RECEIPT_INVALID", "找不到 TASK/PHASE oracle case registry")
        if any(c not in known_cases for c in cases):
            raise AESError("ACCEPTANCE_RECEIPT_INVALID",
                           "TASK/PHASE exact_cases 不在 frozen oracle case registry")
    # Reviewer receipt can be nested, passed explicitly, or referenced by file.
    if reviewer_receipt is None and isinstance(acc.get("reviewer_receipt"), dict):
        rr = acc["reviewer_receipt"]
    elif reviewer_receipt is not None:
        rr = _load_obj(reviewer_receipt, "REVIEWER_RECEIPT_INVALID")
    else:
        rp = _resolve_ref(acc["fresh_review_ref"], base_dir, "ACCEPTANCE_RECEIPT_INVALID")
        rr = ledger.read_json_file(rp, "REVIEWER_RECEIPT_INVALID")
    verify_reviewer_receipt(rr, candidate_digest=acc["subject_digest"],
                            plan_digest=acc["plan_digest"], oracle_digest=acc["oracle_digest"],
                            base_dir=base_dir, maker_context_id=acc["maker_context_id"])
    full_result = None
    full_bundle = None
    if scope == "MISSION":
        fs_path = _resolve_ref(acc.get("full_scope_ref"), base_dir, "ACCEPTANCE_RECEIPT_INVALID")
        full_bundle = ledger.read_json_file(fs_path, "MISSION_FULL_SCOPE_INVALID")
        if not isinstance(full_bundle, dict) or not all(
                isinstance(full_bundle.get(k), dict) for k in ("contract", "oracle", "ledger", "review", "binding")):
            raise AESError("MISSION_FULL_SCOPE_INVALID", "full_scope_ref 缺少 contract/oracle/ledger/review/binding")
        b = full_bundle["binding"]
        for key, want in (("mission_id", acc["mission_id"]),
                          ("plan_digest", acc["plan_digest"]),
                          ("subject_digest", acc["subject_digest"]),
                          ("oracle_digest", acc["oracle_digest"])):
            if b.get(key) != want:
                raise AESError("MISSION_BINDING_MISMATCH", f"full scope binding {key} 不符")
        if b.get("maker_context_id") != acc.get("maker_context_id"):
            raise AESError("MISSION_BINDING_MISMATCH", "full scope binding maker_context_id 不符")
        full_result = full_scope.evaluate_execution(
            full_bundle["contract"], full_bundle["oracle"], full_bundle["ledger"],
            full_bundle["review"], b, root=base_dir, require_review=True)
        if not full_result.get("ok"):
            raise AESError("MISSION_SCOPE_INCOMPLETE", ";".join(full_result.get("errors", [])))
        if set(cases) != set(full_result.get("required_cases", [])):
            raise AESError("MISSION_SCOPE_INCOMPLETE", "exact_cases 不等於 frozen required case set")
    bundle_digest = full_scope.commit_bundle_digest(full_bundle) if full_bundle else None
    with tx(state_path) as con:
        if "expected_state_revision" in acc:
            if acc.get("expected_state_revision") != current_revision(con):
                raise AESError("STATE_REVISION_CONFLICT", "acceptance state_revision CAS 不符")
        act = con.execute("SELECT * FROM activations WHERE mission_id=? AND state='ACTIVE'",
                          (acc["mission_id"],)).fetchone()
        if act is None or act["activation_id"] != acc["activation_id"]:
            raise AESError("ACCEPTANCE_ACTIVATION_MISMATCH", "acceptance activation 不符")
        plan_row = con.execute(
            "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
            (acc["mission_id"],)).fetchone()
        if plan_row is None or plan_row["plan_id"] != acc["plan_id"] \
                or plan_row["digest"] != acc["plan_digest"] \
                or plan_row["revision"] != acc_pr:
            raise AESError("ACCEPTANCE_PLAN_MISMATCH", "acceptance plan 不是 current")
        if act["plan_revision"] is not None and act["plan_revision"] != acc_pr:
            raise AESError("ACCEPTANCE_ACTIVATION_MISMATCH", "activation plan_revision 不符")
        if act["goal_digest"] != acc["goal_digest"]:
            raise AESError("ACCEPTANCE_GOAL_MISMATCH", "acceptance goal_digest 不符")
        if scope == "MISSION":
            if full_bundle["binding"].get("plan_revision") != acc_pr:
                raise AESError("MISSION_BINDING_MISMATCH", "full scope binding plan_revision 不符")
            ev_row = con.execute(
                "SELECT * FROM full_scope_evidence WHERE mission_id=? AND bundle_digest=?",
                (acc["mission_id"], bundle_digest)).fetchone()
            if ev_row is None:
                raise AESError("MISSION_SCOPE_UNTRUSTED",
                               "full_scope_ref bundle 未經 trusted runner 註冊")
            here = Path(__file__).resolve()
            runner_candidates = [
                here.parents[2] / "scripts" / "full_scope_gate.py",  # repo layout
                here.parents[3] / "scripts" / "full_scope_gate.py",  # plugin-dist/aes/runtime layout
            ]
            runner = next((c for c in runner_candidates if c.is_file()), runner_candidates[0])
            runner_sha = hashlib.sha256(runner.read_bytes()).hexdigest() if runner.is_file() else ""
            if not runner.is_file() or ev_row["runner_sha256"] != runner_sha:
                raise AESError("MISSION_RUNNER_UNTRUSTED", "trusted runner sha 不符")
            for key, want in (
                ("scope_digest", full_result["scope_digest"]),
                ("oracle_digest", full_bundle["binding"].get("oracle_digest")),
                ("ledger_digest", full_bundle["ledger"].get("ledger_digest")),
                ("subject_digest", acc["subject_digest"]),
                ("build_digest", full_bundle["binding"].get("build_digest")),
                ("plan_digest", acc["plan_digest"]),
                ("plan_revision", acc_pr),
            ):
                if ev_row[key] != want:
                    raise AESError("MISSION_SCOPE_UNTRUSTED", f"registered evidence {key} 不符")
        reviewer_digest = rr["digest"]
        if scope == "MISSION":
            binding_id = "acb-" + canonical_digest({
                "mission_id": acc["mission_id"],
                "scope_digest": full_result["scope_digest"],
                "subject_digest": acc["subject_digest"],
                "build_digest": full_bundle["binding"].get("build_digest"),
                "plan_digest": acc["plan_digest"],
                "oracle_digest": acc["oracle_digest"],
            })[:16]
        else:
            binding_id = "acb-" + canonical_digest({
                "acceptance_digest": acc["digest"], "reviewer_digest": reviewer_digest,
                "mission_id": acc["mission_id"], "subject_digest": acc["subject_digest"],
                "acceptance_scope": scope,
            })[:16]
        existing = con.execute("SELECT * FROM acceptance_bindings WHERE binding_id=?",
                               (binding_id,)).fetchone()
        if existing is not None:
            previous = json.loads(existing["receipt_json"])
            if existing["status"] not in (None, "ACTIVE"):
                raise AESError("ACCEPTANCE_BINDING_STALE", "既有 acceptance binding 已 stale")
            if previous.get("acceptance_scope") != scope:
                raise AESError("ACCEPTANCE_BINDING_STALE", "既有 binding scope 不符")
            if scope == "MISSION":
                state_row = con.execute("SELECT state FROM mission_states WHERE mission_id=?",
                                        (acc["mission_id"],)).fetchone()
                if state_row is None or state_row["state"] != "ACCEPTED":
                    raise AESError("ACCEPTANCE_BINDING_STALE", "既有 mission binding 非現行 ACCEPTED")
            return {"ok": True, "accepted": True, "terminal": scope == "MISSION",
                    "acceptance_scope": scope,
                    "binding": previous, "reused": True}
        reviewer_id = rr.get("receipt_id") or ("rev-" + reviewer_digest[:16])
        con.execute(
            "INSERT OR IGNORE INTO reviewer_receipts(receipt_id,reviewer_context_id,"
            "candidate_digest,plan_digest,oracle_digest,verdict,digest,receipt_json,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (reviewer_id, rr["reviewer_context_id"], rr["candidate_digest"], rr["plan_digest"],
             rr["oracle_digest"], rr["verdict"], reviewer_digest,
             json.dumps(rr, ensure_ascii=False, sort_keys=True), utcnow()),
        )
        binding = {
            "schema_version": 1,
            "kind": "ACCEPTANCE_BINDING",
            "binding_id": binding_id,
            "mission_id": acc["mission_id"],
            "activation_id": acc["activation_id"],
            "plan_id": acc["plan_id"],
            "plan_revision": plan_row["revision"],
            "plan_digest": acc["plan_digest"],
            "subject_digest": acc["subject_digest"],
            "acceptance_digest": acc["digest"],
            "acceptance_ref": acc["fresh_review_ref"],
            "reviewer_receipt_digest": reviewer_digest,
            "verdict": "ACCEPTED",
            "acceptance_scope": scope,
            "terminal": scope == "MISSION",
            "full_scope_digest": full_result.get("scope_digest") if full_result else None,
            "created_at": utcnow(),
            "host_authenticity_verified": False,
            "claim_ceiling": CLAIM_CEILING,
        }
        binding["digest"] = canonical_digest(binding)
        con.execute(
            "INSERT INTO acceptance_bindings(binding_id,mission_id,activation_id,plan_id,"
            "plan_revision,plan_digest,subject_digest,acceptance_digest,acceptance_ref,"
            "reviewer_receipt_digest,verdict,receipt_json,digest,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (binding_id, binding["mission_id"], binding["activation_id"], binding["plan_id"],
             binding["plan_revision"], binding["plan_digest"], binding["subject_digest"],
             binding["acceptance_digest"], binding["acceptance_ref"], reviewer_digest,
             "ACCEPTED", json.dumps(binding, ensure_ascii=False, sort_keys=True),
             binding["digest"], binding["created_at"]),
        )
        if scope == "MISSION":
            # Terminal MISSION acceptance must not leave live execution
            # authority behind (grants/leases/tickets are closed atomically).
            con.execute(
                "UPDATE execution_grants SET state='REVOKED', state_revision=state_revision+1 "
                "WHERE mission_id=? AND state='ACTIVE'",
                (acc["mission_id"],),
            )
            con.execute(
                "UPDATE lane_leases SET state='RELEASED' "
                "WHERE mission_id=? AND state='ACTIVE'",
                (acc["mission_id"],),
            )
            con.execute(
                "UPDATE dispatch_tickets SET state='REVOKED' "
                "WHERE mission_id=? AND state IN ('ISSUED','GRANTED','RESULT_RECORDED','REISSUE_REQUIRED')",
                (acc["mission_id"],),
            )
            con.execute(
                "INSERT INTO mission_states(mission_id,state,reason,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(mission_id) DO UPDATE SET state='ACCEPTED',"
                "reason=excluded.reason,updated_at=excluded.updated_at",
                (acc["mission_id"], "ACCEPTED", "full_scope_mission_acceptance_verified", utcnow()),
            )
            missions_table = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='missions'"
            ).fetchone()
            if missions_table is not None:
                cols = {r[1] for r in con.execute("PRAGMA table_info(missions)").fetchall()}
                if {"mission_id", "state"}.issubset(cols):
                    con.execute(
                        "UPDATE missions SET state='ACCEPTED', updated_at=? WHERE mission_id=?",
                        (utcnow(), acc["mission_id"]),
                    )
        else:
            con.execute(
                "INSERT INTO mission_states(mission_id,state,reason,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(mission_id) DO NOTHING",
                (acc["mission_id"], "EXECUTING", f"{scope.lower()}_accepted_mission_open", utcnow()),
            )
        bump_revision(con)
    return {"ok": True, "accepted": True, "terminal": scope == "MISSION",
            "acceptance_scope": scope, "binding": binding, "reused": False,
            "remaining_outcomes": full_result.get("remaining_outcomes") if full_result else None}


def stop(state_path: str | Path, mission_id: str, reason: str = "owner_stop") -> dict:
    mission_id = require_str(mission_id, "INVALID_SCOPE", "mission_id")
    reason = require_str(reason, "STOP_REASON_REQUIRED", "reason")
    with tx(state_path) as con:
        now_iso = utcnow()
        con.execute(
            "INSERT INTO mission_states(mission_id,state,reason,updated_at) VALUES(?,?,?,?) "
            "ON CONFLICT(mission_id) DO UPDATE SET state='STOPPED',reason=excluded.reason,updated_at=excluded.updated_at",
            (mission_id, "STOPPED", reason, now_iso),
        )
        revoked = con.execute(
            "UPDATE execution_grants SET state='REVOKED', state_revision=state_revision+1 "
            "WHERE mission_id=? AND state='ACTIVE'", (mission_id,)).rowcount
        released = con.execute(
            "UPDATE lane_leases SET state='RELEASED' WHERE mission_id=? AND state='ACTIVE'",
            (mission_id,)).rowcount
        con.execute("UPDATE activations SET state='STOPPED' WHERE mission_id=?", (mission_id,))
        con.execute(
            "UPDATE dispatch_tickets SET state='STOPPED' WHERE mission_id=? "
            "AND state IN ('ISSUED','GRANTED','RESULT_RECORDED')", (mission_id,))
        bump_revision(con)
    return {"ok": True, "mission_id": mission_id, "state": "STOPPED",
            "revoked_grants": revoked, "released_leases": released, "reason": reason}


def record_delegation(state_path: str | Path, ticket, *, actor: str = "main") -> dict:
    """Derive a DelegationReceipt from verified host events for a ticket."""
    from .delegation import build_delegation_from_events
    return build_delegation_from_events(state_path, ticket, actor=actor)
