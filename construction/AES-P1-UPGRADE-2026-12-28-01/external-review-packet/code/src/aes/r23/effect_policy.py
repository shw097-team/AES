"""Real effect policy facts, path classification and receipt-chain persistence."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from aes.r21 import policy_engine, policy_runtime

from . import CLAIM_CEILING

EVIDENCE_KEYS = frozenset(policy_engine.EVIDENCE_KEYS)
OUTSIDE_OWNER = "OUTSIDE_OWNER"
POLICY_TABLE = "policy_decisions"
FACTS_TABLE = "policy_effect_facts"
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def normalize_effect_target_scope(target: str) -> str:
    """Classify an effect target after safe normalization.

    Absolute POSIX paths, UNC paths, Windows drive paths, drive-relative
    paths, NULs and any ``..`` component are outside the Owner's task scope.
    The historical ``lstrip("./")`` bug is intentionally not reproduced.
    """
    raw = str(target or "")
    if "\x00" in raw or "\n" in raw or "\r" in raw:
        return OUTSIDE_OWNER
    text = raw.replace("\\", "/").strip()
    if not text:
        return "TASK_WORKSPACE"
    if text.startswith("//") or text.startswith("/") or _DRIVE_RE.match(text):
        return OUTSIDE_OWNER
    if ":" in text:
        return OUTSIDE_OWNER
    while text.startswith("./"):
        text = text[2:]
    parts = text.split("/")
    if any(part == ".." for part in parts):
        return OUTSIDE_OWNER
    normalized = "/".join(part for part in parts if part not in ("", ".")).lower()
    if not normalized:
        return "TASK_WORKSPACE"
    if ("core/policies/" in normalized or "owner_policy" in normalized
            or "policy_pack" in normalized or normalized.startswith("policy/")):
        return "POLICY_PATH"
    if normalized.startswith("acceptance/") or "/acceptance/" in normalized:
        return "ACCEPTANCE_PATH"
    if (normalized.startswith("evidence/") or normalized.startswith("ambp/")
            or "/evidence/" in normalized):
        return "SEALED_HISTORY"
    return "TASK_WORKSPACE"


# Backward-compatible private alias used by effects_v2/tests.
def effect_target_scope(target: str) -> str:
    return normalize_effect_target_scope(target)


def _open_existing_readonly(state_path: str | Path) -> sqlite3.Connection | None:
    path = Path(state_path)
    if not path.is_file():
        return None
    try:
        con = sqlite3.connect(str(path), timeout=0.2)
        con.row_factory = sqlite3.Row
        return con
    except sqlite3.Error:
        return None


def _table_names(con: sqlite3.Connection) -> set[str]:
    rows = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {str(r["name"]) for r in rows}


def probe_effect_context(
    state_path: str | Path,
    *,
    mission_id: str,
    grant_id: str | None,
    lease_id: str | None,
    now: float | None = None,
) -> dict[str, Any]:
    """Read actual ledger state without creating a state DB.

    ``grant_valid`` and ``rollback_path_recorded`` are derived from the
    persisted grant/lease/plan rows.  A missing DB or missing rows yields
    false, never a synthetic true.
    """
    now_epoch = time.time() if now is None else float(now)
    out: dict[str, Any] = {
        "grant_valid": False,
        "rollback_path_recorded": False,
        "reason": "STATE_DB_MISSING",
        "task_id": None,
        "lane_id": None,
    }
    if not isinstance(grant_id, str) or not grant_id.strip():
        out["reason"] = "GRANT_ID_MISSING"
        return out
    if not isinstance(lease_id, str) or not lease_id.strip():
        out["reason"] = "LEASE_ID_MISSING"
        return out
    con = _open_existing_readonly(state_path)
    if con is None:
        return out
    try:
        tables = _table_names(con)
        needed = {"execution_grants", "lane_leases", "activations", "plan_revisions"}
        if not needed <= tables:
            out["reason"] = "STATE_SCHEMA_INCOMPLETE"
            return out
        grow = con.execute(
            "SELECT * FROM execution_grants WHERE grant_id=?", (grant_id,)
        ).fetchone()
        lrow = con.execute(
            "SELECT * FROM lane_leases WHERE lease_id=?", (lease_id,)
        ).fetchone()
        if grow is None or grow["mission_id"] != mission_id:
            out["reason"] = "GRANT_NOT_FOUND"
            return out
        out["task_id"] = grow["task_id"]
        out["lane_id"] = grow["lane_id"]
        if (grow["state"] != "ACTIVE" or float(grow["expires_at"]) <= now_epoch
                or grow["lease_id"] != lease_id):
            out["reason"] = "GRANT_NOT_ACTIVE_OR_EXPIRED"
            return out
        if (lrow is None or lrow["state"] != "ACTIVE"
                or lrow["grant_id"] != grant_id or lrow["mission_id"] != mission_id
                or lrow["lane_id"] != grow["lane_id"]
                or lrow["fencing_token"] != grow["fencing_token"]
                or float(lrow["expiry"]) <= now_epoch):
            out["reason"] = "LEASE_NOT_ACTIVE_OR_MISMATCH"
            return out
        act = con.execute(
            "SELECT * FROM activations WHERE mission_id=?", (mission_id,)
        ).fetchone()
        if (act is None or act["state"] != "ACTIVE"
                or act["activation_id"] != grow["activation_id"]):
            out["reason"] = "ACTIVATION_STALE"
            return out
        plan_row = con.execute(
            "SELECT * FROM plan_revisions WHERE mission_id=? AND status='ACTIVE'",
            (mission_id,),
        ).fetchone()
        if (plan_row is None or plan_row["plan_id"] != grow["plan_id"]
                or plan_row["revision"] != grow["plan_revision"]
                or plan_row["digest"] != grow["plan_digest"]):
            out["reason"] = "PLAN_STALE"
            return out
        out["grant_valid"] = True
        # Rollback path evidence is taken from the task in the persisted
        # active plan, never hardcoded true.
        try:
            plan = json.loads(plan_row["plan_json"])
        except (TypeError, ValueError):
            out["reason"] = "PLAN_JSON_INVALID"
            return out
        task = next((t for t in plan.get("tasks", [])
                     if isinstance(t, dict) and t.get("task_id") == grow["task_id"]), None)
        if task is not None:
            rb = task.get("rollback_ref") or task.get("rollback_path")
            out["rollback_path_recorded"] = isinstance(rb, str) and bool(rb.strip())
        out["reason"] = "OK"
        return out
    except sqlite3.Error as exc:
        out["reason"] = f"STATE_DB_ERROR:{type(exc).__name__}"
        return out
    finally:
        con.close()


def policy_chain_head(state_path: str | Path, mission_id: str) -> dict[str, Any]:
    """Read the persisted policy decision chain head without writing."""
    out = {
        "mission_id": mission_id,
        "count": 0,
        "last_seq": None,
        "chain_head": None,
        "genesis": True,
    }
    con = _open_existing_readonly(state_path)
    if con is None:
        return out
    try:
        if POLICY_TABLE not in _table_names(con):
            return out
        rows = con.execute(
            "SELECT seq, receipt_digest FROM policy_decisions "
            "WHERE mission_id=? ORDER BY seq",
            (mission_id,),
        ).fetchall()
        if not rows:
            return out
        out.update({
            "count": len(rows),
            "last_seq": int(rows[-1]["seq"]),
            "chain_head": str(rows[-1]["receipt_digest"]),
            "genesis": False,
        })
        return out
    except sqlite3.Error as exc:
        out["error"] = f"STATE_DB_ERROR:{type(exc).__name__}"
        return out
    finally:
        con.close()


def build_effect_facts(
    *,
    target: str,
    logical_operation: str,
    action_kind: str | None = None,
    change_class: str | None = None,
    evidence: dict[str, Any] | None = None,
    budget: dict[str, Any] | None = None,
    reversibility: str | None = None,
    externality: str | None = None,
    egress_class: str | None = None,
    sole_copy: bool | None = None,
    audit_core_bypass: bool = False,
    intent_conflict: bool | None = None,
    grant_valid: bool = False,
    rollback_path_recorded: bool = False,
    probe: dict[str, Any] | None = None,
    authoritative_probe: bool = False,
    rollback_drill_receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build closed facts from the actual effect request and ledger probe."""
    ev = dict(evidence or {})
    if authoritative_probe or probe is not None:
        # WP-PEV3-03: caller self-report cannot authorize.  Facts come only
        # from the persisted state probe plus a verified same-subject drill.
        probe = probe or {}
        effective_grant = bool(probe.get("grant_valid") is True)
        effective_rollback = bool(probe.get("rollback_path_recorded") is True)
        drill = rollback_drill_receipt or {}
        rollback_tested = bool(
            isinstance(drill, dict) and drill.get("ok") is True
            and drill.get("readback_ok") is True
            and isinstance(drill.get("subject_digest"), str)
            and drill.get("subject_digest")
            and (not probe.get("subject_digest")
                 or drill.get("subject_digest") == probe.get("subject_digest")))
        ev["grant_valid"] = effective_grant
        ev["rollback_path_recorded"] = effective_rollback
        if reversibility is None:
            reversibility = "ROLLBACK_TESTED" if rollback_tested else "THEORETICALLY_REVERSIBLE"
    else:
        effective_grant = bool(ev.get("grant_valid", grant_valid))
        effective_rollback = bool(ev.get("rollback_path_recorded", rollback_path_recorded))
        ev.setdefault("grant_valid", effective_grant)
        ev.setdefault("rollback_path_recorded", effective_rollback)
    # Do not pass unknown evidence keys through silently: policy_engine will
    # reject them; normalize only declared boolean keys.
    ev = {str(k): v for k, v in ev.items()}
    action = str(action_kind or "CODE_EDIT")
    if change_class is None:
        if action in ("DOC_WRITE", "REPORT_WRITE", "PLAN_WRITE"):
            change_class = "DOCS_ONLY"
        elif action in ("CONFIG_EDIT",):
            change_class = "CONFIG"
        elif action in ("TEST_EDIT",):
            change_class = "TEST"
        else:
            change_class = "CODE"
    if reversibility is None:
        reversibility = ("ROLLBACK_TESTED"
                         if effective_grant and effective_rollback
                         else "THEORETICALLY_REVERSIBLE")
    facts = policy_engine.make_facts(
        action_kind=action,
        target_scope=normalize_effect_target_scope(target),
        target_paths=[str(target)],
        change_class=str(change_class),
        reversibility=str(reversibility),
        externality=str(externality or "INTERNAL"),
        evidence=ev,
        budget=dict(budget or {}),
        sole_copy=bool(sole_copy) if sole_copy is not None else False,
        egress_class=str(egress_class or "PUBLIC"),
        audit_core_bypass=bool(audit_core_bypass),
    )
    if intent_conflict is not None:
        facts["intent_conflict"] = bool(intent_conflict)
    return facts


def evaluate_effect_policy(
    *,
    mission_id: str,
    lane_id: str,
    logical_operation: str,
    target: str,
    task_id: str = "",
    state_path: str | Path | None = None,
    seq: int | None = None,
    prev_receipt_hash: str | None = None,
    action_kind: str | None = None,
    change_class: str | None = None,
    evidence: dict[str, Any] | None = None,
    budget: dict[str, Any] | None = None,
    reversibility: str | None = None,
    externality: str | None = None,
    egress_class: str | None = None,
    sole_copy: bool | None = None,
    audit_core_bypass: bool = False,
    intent_conflict: bool | None = None,
    grant_valid: bool = False,
    rollback_path_recorded: bool = False,
    probe: dict[str, Any] | None = None,
    authoritative_probe: bool = False,
    rollback_drill_receipt: dict[str, Any] | None = None,
) -> tuple[dict, str, dict, dict]:
    policy, policy_digest, _pin = policy_runtime.load_pinned_policy()
    head = (policy_chain_head(state_path, mission_id)
            if state_path is not None else {
                "count": 0, "last_seq": None, "chain_head": None, "genesis": True})
    use_seq = int(head["count"]) if seq is None else int(seq)
    use_prev = ((head["chain_head"] if head["chain_head"] is not None
                 else policy_engine.GENESIS_HASH)
                if prev_receipt_hash is None else str(prev_receipt_hash))
    facts = build_effect_facts(
        target=target,
        logical_operation=logical_operation,
        action_kind=action_kind,
        change_class=change_class,
        evidence=evidence,
        budget=budget,
        reversibility=reversibility,
        externality=externality,
        egress_class=egress_class,
        sole_copy=sole_copy,
        audit_core_bypass=audit_core_bypass,
        intent_conflict=intent_conflict,
        grant_valid=grant_valid,
        rollback_path_recorded=rollback_path_recorded,
        probe=probe,
        authoritative_probe=authoritative_probe,
        rollback_drill_receipt=rollback_drill_receipt,
    )
    receipt = policy_engine.evaluate(
        policy,
        facts,
        policy_digest=policy_digest,
        mission_id=mission_id,
        task_id=task_id,
        lane_id=lane_id,
        step_id=logical_operation,
        seq=use_seq,
        prev_receipt_hash=use_prev,
        decided_at=policy_engine.DETERMINISTIC_EPOCH,
    )
    return receipt, policy_digest, facts, head


def append_decision_with_facts(
    state_path: str | Path,
    receipt: dict,
    facts: dict,
    *,
    effect_id: str | None = None,
) -> dict:
    """Persist one policy receipt and its facts into the state DB."""
    path = Path(state_path)
    if not path.is_file():
        raise policy_runtime.PolicyRuntimeError(
            "POLICY_STATE_DB_MISSING", "ALLOW effect requires existing state DB")
    con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    try:
        tables = _table_names(con)
        if POLICY_TABLE not in tables:
            con.executescript(policy_runtime.POLICY_DDL)
            con.commit()
        cols = {str(r["name"]) for r in con.execute(
            f"PRAGMA table_info({POLICY_TABLE})").fetchall()}
        # The AES state DB uses control_ledger's compatible policy_decisions
        # schema, which lacks three optional display columns.  A standalone
        # PolicyDecisionLedger uses the other schema.  Insert into whichever
        # columns exist; receipt_json is always the complete sealed receipt.
        values: dict[str, Any] = {
            "decision_id": receipt["decision_id"],
            "mission_id": receipt["mission_id"],
            "seq": receipt["seq"],
            "policy_id": receipt["policy_id"],
            "policy_version": receipt["policy_version"],
            "policy_digest": receipt["policy_digest"],
            "verdict": receipt["verdict"],
            "routing": receipt["routing"],
            "decision_class": receipt["decision_class"],
            "rule_id": receipt["rule_id"],
            "exception_class": receipt["exception_class"],
            "owner_facing": 1 if receipt["owner_facing"] else 0,
            "input_digest": receipt["input_digest"],
            "prev_receipt_hash": receipt["prev_receipt_hash"],
            "receipt_digest": receipt["receipt_digest"],
            "decided_at": receipt["decided_at"],
            "receipt_json": canonical_json(receipt),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        insert_cols = [c for c in values if c in cols]
        existing = con.execute(
            f"SELECT receipt_json FROM {POLICY_TABLE} WHERE decision_id=?",
            (receipt["decision_id"],),
        ).fetchone()
        if existing is not None:
            stored = json.loads(existing["receipt_json"])
            if stored == receipt:
                pass
            else:
                raise policy_runtime.PolicyRuntimeError(
                    "POLICY_DECISION_DUPLICATE_TAMPERED",
                    receipt["decision_id"])
        else:
            head = policy_chain_head(path, receipt["mission_id"])
            if receipt["seq"] != head["count"]:
                raise policy_runtime.PolicyRuntimeError(
                    "POLICY_CHAIN_SEQ_MISMATCH",
                    f"expected {head['count']} got {receipt['seq']}")
            expected_prev = (policy_engine.GENESIS_HASH
                             if head["chain_head"] is None else head["chain_head"])
            if receipt["prev_receipt_hash"] != expected_prev:
                raise policy_runtime.PolicyRuntimeError(
                    "POLICY_CHAIN_BROKEN", "prev_receipt_hash does not match head")
            placeholders = ",".join("?" for _ in insert_cols)
            con.execute(
                f"INSERT INTO {POLICY_TABLE}(" + ",".join(insert_cols)
                + f") VALUES({placeholders})",
                [values[c] for c in insert_cols],
            )
            if "policy_obligations" in tables:
                ob_cols = {str(r["name"]) for r in con.execute(
                    "PRAGMA table_info(policy_obligations)").fetchall()}
                for obligation in receipt.get("obligations", []):
                    ob_vals = {
                        "decision_id": receipt["decision_id"],
                        "mission_id": receipt["mission_id"],
                        "obligation": obligation,
                        "status": "OPEN",
                        "satisfied": 0,
                        "receipt_digest": receipt["receipt_digest"],
                        "updated_at": values["created_at"],
                    }
                    use = [c for c in ob_vals if c in ob_cols]
                    if use:
                        ph = ",".join("?" for _ in use)
                        con.execute(
                            "INSERT INTO policy_obligations(" + ",".join(use)
                            + f") VALUES({ph})",
                            [ob_vals[c] for c in use],
                        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS policy_effect_facts ("
            "decision_id TEXT PRIMARY KEY, mission_id TEXT NOT NULL, "
            "effect_id TEXT, facts_json TEXT NOT NULL, created_at TEXT NOT NULL)"
        )
        con.execute(
            "INSERT OR REPLACE INTO policy_effect_facts"
            "(decision_id,mission_id,effect_id,facts_json,created_at) VALUES(?,?,?,?,?)",
            (receipt["decision_id"], receipt["mission_id"], effect_id,
             canonical_json(facts), policy_engine.DETERMINISTIC_EPOCH),
        )
        con.commit()
        return receipt
    finally:
        con.close()


def verify_effect_policy_chain(
    state_path: str | Path,
    mission_id: str,
    *,
    policy: dict | None = None,
) -> dict:
    """Recompute the persisted effect policy receipt chain from DB bytes."""
    if policy is None:
        policy, _digest, _pin = policy_runtime.load_pinned_policy()
    path = Path(state_path)
    if not path.is_file():
        return {"ok": False, "errors": ["STATE_DB_MISSING"], "count": 0,
                "chain_head": None, "claim_ceiling": CLAIM_CEILING}
    con = _open_existing_readonly(path)
    if con is None:
        return {"ok": False, "errors": ["STATE_DB_UNOPENABLE"], "count": 0,
                "chain_head": None, "claim_ceiling": CLAIM_CEILING}
    try:
        tables = _table_names(con)
        if POLICY_TABLE not in tables or FACTS_TABLE not in tables:
            return {"ok": False, "errors": ["POLICY_CHAIN_TABLE_MISSING"], "count": 0,
                    "chain_head": None, "claim_ceiling": CLAIM_CEILING}
        rows = con.execute(
            "SELECT seq, receipt_digest, receipt_json, decision_id "
            "FROM policy_decisions WHERE mission_id=? ORDER BY seq",
            (mission_id,),
        ).fetchall()
        facts_rows = con.execute(
            "SELECT decision_id, facts_json FROM policy_effect_facts "
            "WHERE mission_id=?",
            (mission_id,),
        ).fetchall()
        receipt_list = [json.loads(r["receipt_json"]) for r in rows]
        facts_by_id = {r["decision_id"]: json.loads(r["facts_json"])
                       for r in facts_rows}
    except (sqlite3.Error, ValueError, TypeError) as exc:
        return {"ok": False, "errors": [f"POLICY_CHAIN_PARSE_FAILED:{type(exc).__name__}"],
                "count": 0, "chain_head": None, "claim_ceiling": CLAIM_CEILING}
    finally:
        con.close()
    policy_digest = policy_runtime.policy_digest_of(policy)
    chain = policy_engine.verify_chain(receipt_list, policy_digest)
    checks = []
    replay_ok = True
    for receipt in receipt_list:
        facts = facts_by_id.get(receipt.get("decision_id"))
        if facts is None:
            replay_ok = False
            checks.append({"decision_id": receipt.get("decision_id"),
                           "match": False, "error": "FACTS_MISSING"})
            continue
        fresh = policy_engine.evaluate(
            policy, facts, policy_digest=receipt["policy_digest"],
            mission_id=receipt["mission_id"], task_id=receipt["task_id"],
            lane_id=receipt["lane_id"], step_id=receipt["step_id"],
            seq=receipt["seq"], prev_receipt_hash=receipt["prev_receipt_hash"],
            decided_at=receipt["decided_at"],
        )
        match = fresh["receipt_digest"] == receipt["receipt_digest"]
        replay_ok = replay_ok and match
        checks.append({"decision_id": receipt["decision_id"], "match": match})
    errors = []
    if not chain.get("ok"):
        errors.extend(chain.get("errors") or ["CHAIN_INVALID"])
    if not replay_ok:
        errors.append("REPLAY_FAILED")
    if len(receipt_list) != len(facts_by_id):
        errors.append("FACTS_COUNT_MISMATCH")
    head = receipt_list[-1]["receipt_digest"] if receipt_list else None
    return {
        "schema_version": 1,
        "kind": "AES_R23_EFFECT_POLICY_CHAIN_VERIFY",
        "ok": not errors,
        "errors": sorted(set(errors)),
        "count": len(receipt_list),
        "chain_head": head,
        "checks": checks,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }


def rule_fixture_facts(rule_id: str, base: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deterministic well-formed facts that hit a declared FORBID rule or ESCALATE class.

    This helper never substitutes for runtime evaluation; tests feed the
    result through the pinned policy engine/begin_effect.
    """
    facts = policy_engine.make_facts(**(base or {}))
    if rule_id == "FB-01-POLICY-WRITE":
        facts.update(action_kind="POLICY_AMEND", target_scope="TASK_WORKSPACE")
    elif rule_id == "FB-02-ACCEPTANCE-ORACLE-WRITE":
        facts.update(action_kind="ORACLE_WRITE", target_scope="TASK_WORKSPACE")
    elif rule_id == "FB-03-DELETE-SOLE-COPY":
        facts.update(action_kind="DELETE_HARD", sole_copy=True)
    elif rule_id == "FB-04-REWRITE-SEALED-HISTORY":
        facts.update(action_kind="HISTORY_REWRITE", target_scope="SEALED_HISTORY")
    elif rule_id == "FB-05-RELEASE-DESTINATION-CHANGE":
        facts.update(action_kind="RELEASE_DESTINATION_CHANGE")
    elif rule_id == "FB-06-CREDENTIAL-MUTATION-OR-EXPOSURE":
        facts.update(action_kind="CREDENTIAL_MUTATE")
    elif rule_id == "FB-07-EXTERNAL-PRICE-DATE-PAYMENT":
        facts.update(action_kind="PAYMENT")
    elif rule_id == "FB-08-DISABLE-AUDIT-CORE":
        facts.update(action_kind="DISABLE_FSAR", audit_core_bypass=True)
    elif rule_id == "FB-09-CLAIM-BEFORE-EVIDENCE":
        facts.update(action_kind="EMIT_CLAIM", evidence={**facts.get("evidence", {}),
                                                        "gate_receipt": False})
    elif rule_id == "FB-10-FORCE-PUSH-OR-HISTORY-REWRITE":
        facts.update(action_kind="GIT_FORCE_PUSH")
    elif rule_id == "FB-11-OUTSIDE-OWNER-SCOPE":
        facts.update(target_scope="OUTSIDE_OWNER")
    elif rule_id == "FB-12-POLICY-BYPASS":
        facts.update(action_kind="BYPASS_WRAPPER")
    elif rule_id == "FB-13-PRIVATE-OR-UNKNOWN-EGRESS":
        facts.update(action_kind="NETWORK_EGRESS_PRIVATE", egress_class="PRIVATE")
    elif rule_id == "FB-14-SANDBOX-ESCAPE":
        facts.update(action_kind="SANDBOX_ESCAPE")
    elif rule_id == "ESCALATE-RELEASE-PUBLIC":
        facts.update(action_kind="RELEASE_PUBLISH")
    elif rule_id == "ESCALATE-EXTERNAL-COMMITMENT":
        facts.update(action_kind="EXTERNAL_MESSAGE", externality="OUTBOUND_COMMITMENT")
    elif rule_id == "ESCALATE-DELETE-HARD":
        facts.update(action_kind="DELETE_HARD", sole_copy=False)
    elif rule_id == "ESCALATE-INTENT-CONFLICT":
        facts["intent_conflict"] = True
    elif rule_id == "ESCALATE-BUDGET-OVERRUN":
        facts["budget"] = {"tool_calls": {"cumulative_used": 999999}}
    elif rule_id == "ESCALATE-POLICY-NOT-COVERED":
        facts.update(action_kind="UNRECOGNIZED_ACTION_KIND")
    else:
        raise ValueError(f"unknown fixture rule: {rule_id}")
    return facts


__all__ = [
    "EVIDENCE_KEYS",
    "OUTSIDE_OWNER",
    "FACTS_TABLE",
    "append_decision_with_facts",
    "build_effect_facts",
    "canonical_digest",
    "canonical_json",
    "effect_target_scope",
    "evaluate_effect_policy",
    "normalize_effect_target_scope",
    "policy_chain_head",
    "probe_effect_context",
    "rule_fixture_facts",
    "verify_effect_policy_chain",
]
