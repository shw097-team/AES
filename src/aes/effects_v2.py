"""Bounded effect attempts, deterministic identity, recovery and telemetry (R2-P5)."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from .control_ledger import (bump_revision, canonical_digest, require_hex64,
                             require_str, tx, utcnow)
from .host_adapter import CLAIM_CEILING
from .orchestration import AESError, _normalize_scope


def _raise_for_policy_decision(decision, *, label: str = "policy gate") -> None:
    """Fail closed on any non-ALLOW policy gate result."""
    if isinstance(decision, dict) and decision.get("ok") is True:
        return
    code = "POLICY_GATE_DENIED"
    message = f"{label} denied or held before effect"
    if isinstance(decision, dict):
        code = str(decision.get("error_code") or decision.get("outcome")
                   or decision.get("reason") or code)
        message = str(decision.get("message") or decision.get("reason") or message)
    raise AESError(code, message)


def _effect_target_scope(target: str) -> str:
    t = str(target or "").replace("\\", "/").strip().lower()
    t = t.lstrip("./")
    if t.startswith("/") or t.startswith("../") or ":" in t:
        return "OUTSIDE_OWNER"
    if ("core/policies/" in t or "owner_policy" in t
            or "policy_pack" in t or t.startswith("policy/")):
        return "POLICY_PATH"
    if t.startswith("acceptance/") or "/acceptance/" in t:
        return "ACCEPTANCE_PATH"
    if t.startswith("evidence/") or t.startswith("ambp/") or "/evidence/" in t:
        return "SEALED_HISTORY"
    return "TASK_WORKSPACE"


def _evaluate_effect_policy_receipt(
    *,
    mission_id: str,
    lane_id: str,
    logical_operation: str,
    target: str,
) -> tuple[dict, str]:
    """Return a real AES_POLICY_DECISION_V1 receipt for an effect request."""
    from .r21 import policy_engine, policy_runtime

    policy, policy_digest, _pin = policy_runtime.load_pinned_policy()
    facts = policy_engine.make_facts(
        action_kind="CODE_EDIT",
        change_class="CODE",
        target_scope=_effect_target_scope(target),
        target_paths=[str(target)],
        sole_copy=False,
        evidence={"grant_valid": True, "rollback_path_recorded": True},
    )
    facts["budget"] = {}
    receipt = policy_engine.evaluate(
        policy,
        facts,
        policy_digest=policy_digest,
        mission_id=mission_id,
        task_id="",
        lane_id=lane_id,
        step_id=logical_operation,
        seq=0,
        prev_receipt_hash=policy_engine.GENESIS_HASH,
        decided_at=utcnow(),
    )
    return receipt, policy_digest


def _default_policy_decision(
    *,
    mission_id: str,
    lane_id: str,
    logical_operation: str,
    target: str,
    effect_id: str,
) -> tuple[dict, dict]:
    """Evaluate the pinned AES Owner policy and verify it through the PA gate."""
    from .r21 import pa_gate_bridge

    receipt, policy_digest = _evaluate_effect_policy_receipt(
        mission_id=mission_id, lane_id=lane_id,
        logical_operation=logical_operation, target=target,
    )
    decision = pa_gate_bridge.pre_effect_verify(
        mission_id=mission_id,
        expected_policy_pack_digest=policy_digest,
        expected_input_digest=receipt["input_digest"],
        effect_id=effect_id,
        receipt=receipt,
        require_ticket=False,
        require_grant=False,
    )
    return decision, receipt


def effect_id_for(scope: str, goal_digest: str, logical_operation: str,
                  target: str, semantic_input_digest: str) -> str:
    require_hex64(goal_digest, "EFFECT_INVALID", "goal_digest")
    require_hex64(semantic_input_digest, "EFFECT_INVALID", "semantic_input_digest")
    scope = require_str(scope, "EFFECT_INVALID", "scope")
    op = require_str(logical_operation, "EFFECT_INVALID", "logical_operation")
    target = require_str(target, "EFFECT_INVALID", "target")
    # Effect identity is filesystem-scope identity: apply the same canonical
    # casefold/slash/relative normalization used by grant/lease verification.
    norm_scope = _normalize_scope(scope)
    norm_target = _normalize_scope(target)
    raw = f"{norm_scope}|{goal_digest}|{op}|{norm_target}|{semantic_input_digest}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def attempt_id_for(plan_revision: int, round_no: int, lane_id: str, nonce: str) -> str:
    if isinstance(plan_revision, bool) or not isinstance(plan_revision, int) or plan_revision < 1:
        raise AESError("EFFECT_INVALID", "plan_revision 必須是 >=1 整數")
    if isinstance(round_no, bool) or not isinstance(round_no, int) or not 1 <= round_no <= 3:
        raise AESError("EFFECT_INVALID", "round_no 必須是 1..3")
    lane_id = require_str(lane_id, "EFFECT_INVALID", "lane_id")
    nonce = require_str(nonce, "EFFECT_INVALID", "nonce")
    raw = f"{plan_revision}|{round_no}|{lane_id}|{nonce}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _latest_attempt(con, effect_id: str, mission_id: str):
    return con.execute(
        "SELECT * FROM effect_attempts WHERE effect_id=? AND mission_id=? ORDER BY rowid DESC LIMIT 1",
        (effect_id, mission_id)).fetchone()


def _validate_grant_lease(con, *, mission_id: str, grant_id: str | None,
                          lease_id: str | None, goal_digest: str,
                          plan_revision: int, lane_id: str, scope: str,
                          target: str, now_epoch: float, effect_id: str,
                          attempt_id: str, round_no: int) -> None:
    grant_id = require_str(grant_id, "GRANT_REQUIRED", "grant_id")
    lease_id = require_str(lease_id, "GRANT_REQUIRED", "lease_id")
    grow = con.execute("SELECT * FROM execution_grants WHERE grant_id=?",
                       (grant_id,)).fetchone()
    if (grow is None or grow["mission_id"] != mission_id
            or grow["state"] != "ACTIVE" or float(grow["expires_at"]) <= now_epoch):
        raise AESError("EFFECT_GRANT_INVALID", "effect 需要 mission 內有效 ACTIVE grant")
    if (grow["lease_id"] != lease_id or grow["goal_digest"] != goal_digest
            or int(grow["plan_revision"]) != int(plan_revision)
            or grow["lane_id"] != lane_id):
        raise AESError("EFFECT_GRANT_SCOPE_MISMATCH",
                       "grant 與 effect 的 mission/goal/plan/lane/lease 不符")
    try:
        granted = json.loads(grow["write_scope_json"])
    except Exception as exc:  # noqa: BLE001
        raise AESError("EFFECT_GRANT_SCOPE_MISMATCH", "grant write_scope 無效") from exc
    norm_target = _normalize_scope(target)
    norm_scope = _normalize_scope(scope)
    norm_granted = [_normalize_scope(x) for x in granted if isinstance(x, str)]
    if not any(g == "*" or norm_target == g or norm_target.startswith(g + "/")
               for g in norm_granted):
        raise AESError("EFFECT_GRANT_SCOPE_MISMATCH",
                       "effect target 不在 grant write_scope 內")
    if not any(g == "*" or norm_scope == g or norm_scope.startswith(g + "/")
               for g in norm_granted):
        raise AESError("EFFECT_GRANT_SCOPE_MISMATCH",
                       "effect scope 不在 grant write_scope 內")
    if not (norm_scope == "*" or norm_target == norm_scope
            or norm_target.startswith(norm_scope + "/")):
        raise AESError("EFFECT_GRANT_SCOPE_MISMATCH",
                       "effect target 不在 caller scope 內")
    if isinstance(round_no, bool) or not isinstance(round_no, int) or round_no != 1:
        raise AESError("EFFECT_ATTEMPT_ROUND_INVALID",
                       "grant 僅綁定 round 1；其他 round 必須重新取得授權")
    if attempt_id != grow["attempt_id"]:
        prior = con.execute(
            "SELECT state FROM effect_attempts WHERE effect_id=? AND mission_id=? ORDER BY rowid",
            (effect_id, mission_id)).fetchall()
        last_state = prior[-1]["state"] if prior else None
        if last_state == "UNKNOWN":
            raise AESError("UNKNOWN_BLOCKS_RECONCILE", "effect UNKNOWN；先 reconcile 才可續行")
        if last_state in ("IN_FLIGHT", "AUTHORIZED"):
            raise AESError("EFFECT_IN_FLIGHT", "effect 已有 IN_FLIGHT attempt")
        if last_state == "NOT_APPLIED" and len(prior) >= 2:
            raise AESError("RETRY_EXHAUSTED", "NOT_APPLIED 僅允許一次新 attempt")
        allowed = (last_state == "APPLIED"
                   or (last_state == "NOT_APPLIED" and len(prior) == 1))
        if not allowed:
            raise AESError("EFFECT_ATTEMPT_MISMATCH",
                           "attempt_id 必須等於 grant 綁定；僅 APPLIED 重用或 NOT_APPLIED 一次重試例外")
    act = con.execute(
        "SELECT activation_id,state FROM activations WHERE mission_id=?",
        (mission_id,)).fetchone()
    if act is None or act["state"] != "ACTIVE" or act["activation_id"] != grow["activation_id"]:
        raise AESError("EFFECT_ACTIVATION_STALE", "grant activation 已非 current ACTIVE")
    lrow = con.execute("SELECT * FROM lane_leases WHERE lease_id=?",
                       (lease_id,)).fetchone()
    if (lrow is None or lrow["state"] != "ACTIVE"
            or lrow["grant_id"] != grant_id or lrow["mission_id"] != mission_id
            or lrow["lane_id"] != grow["lane_id"]
            or lrow["fencing_token"] != grow["fencing_token"]
            or float(lrow["expiry"]) <= now_epoch):
        raise AESError("EFFECT_LEASE_INVALID", "effect 需要有效 ACTIVE lane lease")
    prow = con.execute(
        "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
        (mission_id,)).fetchone()
    if (prow is None or prow["plan_id"] != grow["plan_id"]
            or prow["revision"] != grow["plan_revision"]
            or prow["digest"] != grow["plan_digest"]):
        raise AESError("EFFECT_PLAN_STALE", "effect 的 grant plan 已不是 current ACTIVE")


def begin_effect(state_path: str | Path, mission_id: str, *, scope: str,
                 goal_digest: str, logical_operation: str, target: str,
                 semantic_input_digest: str, plan_revision: int, round_no: int,
                 lane_id: str, nonce: str, grant_id: str | None = None,
                 lease_id: str | None = None,
                 policy_verifier=None, policy_context: dict | None = None) -> dict:
    mission_id = require_str(mission_id, "INVALID_SCOPE", "mission_id")
    effect_id = effect_id_for(scope, goal_digest, logical_operation, target,
                              semantic_input_digest)
    attempt_id = attempt_id_for(plan_revision, round_no, lane_id, nonce)
    # AMBP r21 WP-PP-04: optional pre-effect policy gate.  The hook is
    # fail-closed and runs before any ledger transaction/side effect.  Callers
    # that do not opt in retain the historical r20 behavior verbatim.
    if policy_verifier is not None and policy_context is not None:
        raise AESError("POLICY_GATE_INVALID", "policy_verifier 與 policy_context 只能擇一")
    if policy_verifier is not None:
        if not callable(policy_verifier):
            raise AESError("POLICY_GATE_INVALID", "policy_verifier 必須可呼叫")
        request = {
            "mission_id": mission_id,
            "effect_id": effect_id,
            "attempt_id": attempt_id,
            "goal_digest": goal_digest,
            "plan_revision": plan_revision,
            "round_no": round_no,
            "lane_id": lane_id,
            "scope": scope,
            "target": target,
            "logical_operation": logical_operation,
            "semantic_input_digest": semantic_input_digest,
            "grant_id": grant_id,
            "lease_id": lease_id,
        }
        try:
            decision = policy_verifier(request)
        except Exception as exc:  # noqa: BLE001 - never fail open
            raise AESError("POLICY_GATE_CRASH", f"policy gate crashed: {exc}") from exc
        _raise_for_policy_decision(decision, label="policy_verifier")
    elif policy_context is not None:
        if not isinstance(policy_context, dict):
            raise AESError("POLICY_GATE_INVALID", "policy_context 必須是 object")
        try:
            from .r21 import pa_gate_bridge
            kwargs = dict(policy_context)
            kwargs.setdefault("mission_id", mission_id)
            kwargs.setdefault("effect_id", effect_id)
            if "receipt" not in kwargs and "receipt_loader" not in kwargs:
                receipt, policy_digest = _evaluate_effect_policy_receipt(
                    mission_id=mission_id, lane_id=lane_id,
                    logical_operation=logical_operation, target=target,
                )
                kwargs.update({
                    "receipt": receipt,
                    "expected_policy_pack_digest": policy_digest,
                    "expected_input_digest": receipt["input_digest"],
                })
            decision = pa_gate_bridge.pre_effect_verify(**kwargs)
        except Exception as exc:  # noqa: BLE001 - never fail open
            raise AESError("POLICY_GATE_CRASH", f"PA policy gate unavailable: {exc}") from exc
        _raise_for_policy_decision(decision, label="policy_context")
    policy_hook_supplied = policy_verifier is not None or policy_context is not None
    # The default policy gate is mandatory and runs before the ledger
    # transaction is opened.  A forbidden effect therefore cannot create or
    # mutate the SQLite state file as a side effect of being denied.
    if not policy_hook_supplied:
        default_decision, _default_receipt = _default_policy_decision(
            mission_id=mission_id, lane_id=lane_id,
            logical_operation=logical_operation, target=target,
            effect_id=effect_id,
        )
        _raise_for_policy_decision(default_decision, label="default policy gate")
    with tx(state_path) as con:
        ms = con.execute("SELECT state FROM mission_states WHERE mission_id=?", (mission_id,)).fetchone()
        if ms is not None and ms["state"] == "STOPPED":
            raise AESError("MISSION_STOPPED", "mission STOPPED")
        if ms is not None and ms["state"] == "ACCEPTED":
            raise AESError("MISSION_ACCEPTED", "mission 已 ACCEPTED terminal")
        _validate_grant_lease(
            con, mission_id=mission_id, grant_id=grant_id, lease_id=lease_id,
            goal_digest=goal_digest, plan_revision=plan_revision,
            lane_id=lane_id, scope=scope, target=target, now_epoch=time.time(),
            effect_id=effect_id, attempt_id=attempt_id, round_no=round_no)
        other_mission = con.execute(
            "SELECT mission_id FROM effect_attempts WHERE effect_id=? LIMIT 1",
            (effect_id,)).fetchone()
        if other_mission is not None and other_mission["mission_id"] != mission_id:
            raise AESError("EFFECT_SCOPE_CONFLICT",
                           "相同 effect_id 已屬於其他 mission；不得跨 mission 重用")
        count = con.execute(
            "SELECT COUNT(*) AS n FROM effect_attempts WHERE effect_id=? AND mission_id=?",
            (effect_id, mission_id)).fetchone()["n"]
        last = _latest_attempt(con, effect_id, mission_id)
        if last is not None:
            if last["state"] == "APPLIED":
                return {"ok": True, "effect_id": effect_id, "attempt_id": last["attempt_id"],
                        "state": "APPLIED", "reused": True, "retried": False}
            if last["state"] == "UNKNOWN":
                raise AESError("UNKNOWN_BLOCKS_RECONCILE", "effect UNKNOWN；先 reconcile 才可續行")
            if last["state"] in ("IN_FLIGHT", "AUTHORIZED"):
                raise AESError("EFFECT_IN_FLIGHT", "effect 已有 IN_FLIGHT attempt")
            if last["state"] == "NOT_APPLIED":
                if count >= 2:
                    raise AESError("RETRY_EXHAUSTED", "NOT_APPLIED 僅允許一次新 attempt")
            else:
                raise AESError("EFFECT_INVALID", f"未知 effect state {last['state']}")
        retry_count = max(0, int(count) - 1) if count > 0 else 0
        attempt = {
            "schema_version": 1,
            "kind": "EFFECT_ATTEMPT",
            "effect_id": effect_id,
            "attempt_id": attempt_id,
            "mission_id": mission_id,
            "state": "IN_FLIGHT",
            "grant_id": grant_id,
            "lease_id": lease_id,
            "retry_count": retry_count,
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "created_at": utcnow(),
        }
        attempt["digest"] = canonical_digest(attempt)
        con.execute(
            "INSERT INTO effect_attempts(effect_id,attempt_id,mission_id,state,grant_id,"
            "lease_id,retry_count,evidence_ref,reason,updated_at,attempt_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (effect_id, attempt_id, mission_id, "IN_FLIGHT", grant_id, lease_id,
             retry_count, None, None, attempt["created_at"],
             json.dumps(attempt, ensure_ascii=False, sort_keys=True)),
        )
        bump_revision(con)
    return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id,
            "state": "IN_FLIGHT", "reused": False, "retried": count > 0}


def _get_attempt(con, effect_id: str, attempt_id: str):
    row = con.execute(
        "SELECT * FROM effect_attempts WHERE effect_id=? AND attempt_id=?",
        (effect_id, attempt_id)).fetchone()
    if row is None:
        raise AESError("EFFECT_NOT_FOUND", "找不到 effect attempt")
    return row


def complete_effect(state_path: str | Path, effect_id: str, attempt_id: str,
                    mission_id: str) -> dict:
    require_str(mission_id, "INVALID_SCOPE", "mission_id")
    with tx(state_path) as con:
        row = _get_attempt(con, effect_id, attempt_id)
        if row["mission_id"] != mission_id:
            raise AESError("EFFECT_MISSION_MISMATCH", "effect mission 不符")
        if row["state"] == "APPLIED":
            return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id,
                    "state": "APPLIED", "reused": True}
        if row["state"] != "IN_FLIGHT":
            raise AESError("INVALID_STATE", f"effect 狀態 {row['state']} 不可 complete")
        con.execute("UPDATE effect_attempts SET state='APPLIED',updated_at=? "
                    "WHERE effect_id=? AND attempt_id=?", (utcnow(), effect_id, attempt_id))
        bump_revision(con)
    return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id,
            "state": "APPLIED", "reused": False}


def mark_unknown_effect(state_path: str | Path, effect_id: str, attempt_id: str,
                        mission_id: str, reason: str = "crash") -> dict:
    require_str(mission_id, "INVALID_SCOPE", "mission_id")
    with tx(state_path) as con:
        row = _get_attempt(con, effect_id, attempt_id)
        if row["mission_id"] != mission_id:
            raise AESError("EFFECT_MISSION_MISMATCH", "effect mission 不符")
        if row["state"] != "IN_FLIGHT":
            raise AESError("INVALID_STATE", f"effect 狀態 {row['state']} 不可標 UNKNOWN")
        con.execute("UPDATE effect_attempts SET state='UNKNOWN',reason=?,updated_at=? "
                    "WHERE effect_id=? AND attempt_id=?",
                    (reason, utcnow(), effect_id, attempt_id))
        bump_revision(con)
    return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id, "state": "UNKNOWN"}


def reconcile_effect(state_path: str | Path, effect_id: str, outcome: str,
                     evidence_ref: str, mission_id: str) -> dict:
    require_str(mission_id, "INVALID_SCOPE", "mission_id")
    evidence_ref = require_str(evidence_ref, "EVIDENCE_REQUIRED", "evidence_ref")
    if outcome not in ("APPLIED", "NOT_APPLIED"):
        raise AESError("INVALID_OUTCOME", "outcome 必須是 APPLIED/NOT_APPLIED")
    with tx(state_path) as con:
        rows = con.execute("SELECT * FROM effect_attempts WHERE effect_id=? ORDER BY rowid DESC",
                           (effect_id,)).fetchall()
        if not rows:
            raise AESError("EFFECT_NOT_FOUND", "找不到 effect")
        row = rows[0]
        if row["mission_id"] != mission_id:
            raise AESError("EFFECT_MISSION_MISMATCH", "effect mission 不符")
        if row["state"] != "UNKNOWN":
            raise AESError("NOT_RECONCILABLE", f"effect 狀態 {row['state']} 不是 UNKNOWN")
        con.execute("UPDATE effect_attempts SET state=?,evidence_ref=?,updated_at=? "
                    "WHERE effect_id=? AND attempt_id=?",
                    (outcome, evidence_ref, utcnow(), effect_id, row["attempt_id"]))
        bump_revision(con)
    return {"ok": True, "effect_id": effect_id, "attempt_id": row["attempt_id"],
            "state": outcome, "evidence_recorded": True}


def effect_status(state_path: str | Path, effect_id: str, mission_id: str) -> dict:
    require_str(mission_id, "INVALID_SCOPE", "mission_id")
    with tx(state_path) as con:
        rows = con.execute(
            "SELECT effect_id,attempt_id,mission_id,state,grant_id,lease_id,retry_count,"
            "evidence_ref,reason,updated_at FROM effect_attempts WHERE effect_id=? ORDER BY rowid",
            (effect_id,)).fetchall()
    if not rows:
        raise AESError("EFFECT_NOT_FOUND", "找不到 effect")
    attempts = [dict(r) for r in rows]
    if any(a["mission_id"] != mission_id for a in attempts):
        raise AESError("EFFECT_MISSION_MISMATCH", "effect mission 不符")
    return {"ok": True, "effect_id": effect_id, "state": attempts[-1]["state"],
            "attempts": attempts}


def normalize_telemetry(raw: dict | None) -> dict:
    fields = ("tokens", "cost", "wall_seconds", "tool_turns", "spawns")
    if not isinstance(raw, dict):
        return {"ok": True, "status": "UNKNOWN", "missing": list(fields),
                **{k: None for k in fields}, "claim_ceiling": CLAIM_CEILING}
    out = {}
    missing = []
    for key in fields:
        val = raw.get(key)
        if val is None or isinstance(val, bool) or not isinstance(val, (int, float)) or val < 0:
            out[key] = None
            missing.append(key)
        else:
            out[key] = val
    return {"ok": True, "status": "UNKNOWN" if missing else "KNOWN",
            "missing": missing, **out, "claim_ceiling": CLAIM_CEILING}


def no_progress_guard(signatures: list[str], *, max_repeats: int = 3) -> dict:
    if isinstance(max_repeats, bool) or not isinstance(max_repeats, int) or max_repeats < 2:
        raise AESError("BAD_ARGUMENTS", "max_repeats 必須 >=2")
    if not isinstance(signatures, list) or any(not isinstance(s, str) or not s.strip() for s in signatures):
        raise AESError("BAD_ARGUMENTS", "signatures 必須是非空字串陣列")
    if len(signatures) < max_repeats:
        return {"ok": True, "stopped": False, "state": "PROGRESSING",
                "observed": len(signatures), "threshold": max_repeats}
    tail = signatures[-max_repeats:]
    if len(set(tail)) == 1:
        return {"ok": True, "stopped": True, "state": "STOP_NO_PROGRESS",
                "signature": tail[0], "repeats": max_repeats}
    return {"ok": True, "stopped": False, "state": "PROGRESSING",
            "observed": len(signatures), "threshold": max_repeats}
