"""Single-authority SQLite round, strategy, activation and effect guard for AES.

Local SQLite gives atomic reservation on one host. It is not a security
boundary: production still needs a trusted receiver, fencing and a trusted
monotonic clock (see AMBP PACK03/04 and evidence limitations).

v0.3.0: mission aliases are bound to an explicit 64-hex goal_key (normally the
canonical GoalCard digest) so a caller changing binding + mission_id cannot
silently reset the three-round budget; ACCEPTED requires an explicit
same-digest acceptance reference.  A mission also needs exactly one active
activation receipt before `round begin` or `effect begin`.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class GuardError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _req_str(value, code: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise GuardError(code, f"{name} 必須是非空字串")
    return value.strip()


_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_ALLOWED_MODES = ("M0", "M1", "M2", "M3", "M4")


def _receipt_digest(receipt: dict) -> str:
    raw = json.dumps(receipt, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _canonical_digest(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


_MODE_REQUIRED_DIGESTS = {
    "M0": (),
    "M1": ("plan_digest", "lane_matrix_digest"),
    "M2": ("goal_digest", "plan_digest", "lane_matrix_digest", "host_capability_digest"),
    "M3": ("goal_digest", "plan_digest", "lane_matrix_digest", "host_capability_digest"),
    "M4": ("goal_digest", "plan_digest", "lane_matrix_digest", "host_capability_digest"),
}


def _validate_activation_receipt(receipt, mission_id: str):
    if not isinstance(receipt, dict):
        raise GuardError("ACTIVATION_INVALID", "activation receipt 必須是 JSON object")
    if receipt.get("kind") != "AES_ACTIVATION_RECEIPT":
        raise GuardError("ACTIVATION_INVALID", "activation receipt kind 不符")
    if receipt.get("schema_version") != 1 or isinstance(receipt.get("schema_version"), bool):
        raise GuardError("ACTIVATION_INVALID", "activation receipt schema_version 必須為 1")
    if receipt.get("profile") != "aes-joint":
        raise GuardError("ACTIVATION_INVALID", "activation receipt profile 必須是 aes-joint")
    if receipt.get("status") != "LOCAL_TEST_ENV_ONLY":
        raise GuardError("ACTIVATION_INVALID", "activation receipt status 必須是 LOCAL_TEST_ENV_ONLY")
    if receipt.get("ok") is not True:
        raise GuardError("ACTIVATION_INVALID", "activation receipt ok 必須為 true")
    if not isinstance(receipt.get("created_at"), str) or not receipt["created_at"].strip():
        raise GuardError("ACTIVATION_INVALID", "activation receipt created_at 必須是非空字串")
    aid = receipt.get("activation_id")
    if not isinstance(aid, str) or not aid.strip():
        raise GuardError("ACTIVATION_INVALID", "activation_id 必須是非空字串")
    if receipt.get("mission_id") != mission_id:
        raise GuardError("ACTIVATION_MISSION_MISMATCH", "activation receipt mission_id 與 mission 不符")
    if receipt.get("mode") not in _ALLOWED_MODES:
        raise GuardError("ACTIVATION_INVALID", "activation receipt mode 必須是 M0–M4")
    for key in ("goal_digest", "plan_digest", "lane_matrix_digest",
                "host_capability_digest", "ckrs_binding_digest"):
        val = receipt.get(key)
        if val is not None and (not isinstance(val, str) or not _HEX64.match(val)):
            raise GuardError("ACTIVATION_INVALID", f"activation {key} 必須是 64 hex 或 null")
    for key in _MODE_REQUIRED_DIGESTS[receipt["mode"]]:
        val = receipt.get(key)
        if not isinstance(val, str) or not _HEX64.match(val):
            raise GuardError("ACTIVATION_INVALID", f"{receipt['mode']} activation 需要 {key} 64 hex")
    if receipt.get("host_authenticity_verified") is not False:
        raise GuardError("ACTIVATION_INVALID", "activation host_authenticity_verified 必須固定 false")
    expected_id = "act-" + _canonical_digest({
        "mission": mission_id, "mode": receipt["mode"],
        "goal": receipt.get("goal_digest"), "plan": receipt.get("plan_digest"),
        "host": receipt.get("host_capability_digest"),
        "lanes": receipt.get("lane_matrix_digest"),
        "ckrs": receipt.get("ckrs_binding_digest"),
    })[:16]
    if aid != expected_id:
        raise GuardError("ACTIVATION_INVALID", "activation_id 與 receipt 內容不符（驗證偽造或未經 validate_activation）")
    return _receipt_digest(receipt)


SCHEMA = """
CREATE TABLE IF NOT EXISTS missions (
  mission_id TEXT PRIMARY KEY,
  binding TEXT NOT NULL,
  deadline REAL NOT NULL,
  max_rounds INTEGER NOT NULL,
  rounds_used INTEGER NOT NULL DEFAULT 0,
  state TEXT NOT NULL,
  candidate TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS goal_bindings (
  goal_key TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rounds (
  mission_id TEXT NOT NULL,
  round_no INTEGER NOT NULL,
  state TEXT NOT NULL,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  candidate TEXT,
  outcome TEXT,
  acceptance_digest TEXT,
  evidence_ref TEXT,
  PRIMARY KEY (mission_id, round_no)
);
CREATE TABLE IF NOT EXISTS strategies (
  mission_id TEXT NOT NULL,
  root_cause TEXT NOT NULL,
  strategy TEXT NOT NULL,
  round_no INTEGER,
  recorded_at TEXT NOT NULL,
  PRIMARY KEY (mission_id, root_cause, strategy)
);
CREATE TABLE IF NOT EXISTS effects (
  effect_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  attempt_id TEXT,
  state TEXT NOT NULL,
  retry_count INTEGER NOT NULL DEFAULT 0,
  evidence TEXT,
  reason TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activations (
  mission_id TEXT PRIMARY KEY,
  activation_id TEXT NOT NULL,
  receipt_digest TEXT NOT NULL,
  mode TEXT NOT NULL,
  goal_digest TEXT,
  plan_digest TEXT,
  lane_matrix_digest TEXT,
  created_at TEXT NOT NULL
);
"""


class RoundGuard:
    def __init__(self, state_path: str | Path):
        self.state_path = Path(state_path)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(self.state_path), timeout=10.0, isolation_level=None)
        try:
            con.execute("PRAGMA busy_timeout=10000")
            con.executescript(SCHEMA)
            round_cols = {r[1] for r in con.execute("PRAGMA table_info(rounds)").fetchall()}
            if "acceptance_digest" not in round_cols:
                con.execute("ALTER TABLE rounds ADD COLUMN acceptance_digest TEXT")
            if "evidence_ref" not in round_cols:
                con.execute("ALTER TABLE rounds ADD COLUMN evidence_ref TEXT")
        finally:
            con.close()

    @contextmanager
    def _tx(self):
        con = sqlite3.connect(str(self.state_path), timeout=10.0, isolation_level=None)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA busy_timeout=10000")
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.execute("COMMIT")
        except BaseException:
            try:
                con.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            con.close()

    def _mission(self, con, mission_id: str, binding: str | None = None):
        row = con.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
        if row is None:
            raise GuardError("MISSION_NOT_FOUND", f"找不到 mission {mission_id}")
        if binding is not None and row["binding"] != binding:
            raise GuardError("MISSION_BINDING_CHANGED", "binding 不符")
        return row

    # ---- mission lifecycle -------------------------------------------------
    def init(self, mission_id: str, binding: str, deadline: float, max_rounds: int = 3,
             goal_key: str | None = None) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        binding = _req_str(binding, "INVALID_SCOPE", "binding")
        if not isinstance(goal_key, str) or not goal_key.strip():
            raise GuardError("GOAL_KEY_REQUIRED",
                             "goal_key 必須是穩定 64-hex（建議 GoalCard canonical_digest）；不得省略")
        goal_key = goal_key.strip()
        if not _HEX64.match(goal_key):
            raise GuardError("GOAL_KEY_REQUIRED",
                             "goal_key 必須是穩定 64-hex（建議 GoalCard canonical_digest）；不得省略或由 binding 猜測")
        if not isinstance(deadline, (int, float)) or isinstance(deadline, bool) or deadline <= time.time():
            raise GuardError("INVALID_SCOPE", "deadline 必須是未來 epoch 秒")
        if not isinstance(max_rounds, int) or isinstance(max_rounds, bool) or not (1 <= max_rounds <= 3):
            raise GuardError("INVALID_MAX_ROUNDS", "max_rounds 必須在 1..3")
        now = _utcnow()
        with self._tx() as con:
            row = con.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
            if row is not None:
                if (row["binding"] != binding or row["deadline"] != float(deadline)
                        or row["max_rounds"] != max_rounds):
                    raise GuardError("MISSION_BINDING_CHANGED", "已存在 mission 的 binding/deadline/max_rounds 不同；不得重置")
                gb = con.execute("SELECT goal_key FROM goal_bindings WHERE mission_id=?", (mission_id,)).fetchone()
                if gb is None:
                    other = con.execute("SELECT mission_id FROM goal_bindings WHERE goal_key=?", (goal_key,)).fetchone()
                    if other is not None and other["mission_id"] != mission_id:
                        raise GuardError("GOAL_KEY_CONFLICT", "goal_key 已綁定另一個 mission；不得建立 alias")
                    con.execute("INSERT INTO goal_bindings(goal_key,mission_id,created_at) VALUES(?,?,?)",
                                (goal_key, mission_id, now))
                elif gb["goal_key"] != goal_key:
                    raise GuardError("GOAL_KEY_CHANGED", "已存在 mission 的 goal_key 不同；不得重塑 logical goal")
                return self._status(con, mission_id)
            other = con.execute("SELECT mission_id FROM goal_bindings WHERE goal_key=?", (goal_key,)).fetchone()
            if other is not None and other["mission_id"] != mission_id:
                raise GuardError("GOAL_KEY_CONFLICT",
                                 f"goal_key 已屬於 mission {other['mission_id']}；改名／新 mission_id 不得重置")
            con.execute(
                "INSERT INTO missions(mission_id,binding,deadline,max_rounds,rounds_used,state,updated_at) "
                "VALUES(?,?,?,?,0,'READY',?)",
                (mission_id, binding, float(deadline), max_rounds, now),
            )
            con.execute("INSERT OR IGNORE INTO goal_bindings(goal_key,mission_id,created_at) VALUES(?,?,?)",
                        (goal_key, mission_id, now))
            return self._status(con, mission_id)

    # ---- activation (single active Goal/Plan authority) --------------------
    def _register_activation_tx(self, con, mission_id: str, receipt: dict) -> dict:
        self._mission(con, mission_id)
        digest = _validate_activation_receipt(receipt, mission_id)
        row = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
        if row is not None:
            if row["receipt_digest"] != digest or row["activation_id"] != receipt["activation_id"]:
                # Single-authority adoption: when the active row was written by the
                # vNext orchestrator (AES_ACTIVATION_RECEIPT_V2, state=ACTIVE), accept
                # that row as the one authority instead of creating a second v1 plan.
                keys = row.keys()
                existing = None
                if "receipt_json" in keys and row["receipt_json"]:
                    try:
                        existing = json.loads(row["receipt_json"])
                    except Exception:
                        existing = None
                if (isinstance(existing, dict)
                        and existing.get("kind") == "AES_ACTIVATION_RECEIPT_V2"
                        and "state" in keys and row["state"] == "ACTIVE"):
                    return {"ok": True, "mission_id": mission_id, "activation_id": row["activation_id"],
                            "mode": row["mode"], "receipt_digest": row["receipt_digest"],
                            "reused": True, "authority": "AES_ACTIVATION_RECEIPT_V2"}
                raise GuardError("ACTIVATION_CONFLICT",
                                 "mission 已有不同的 active Goal/Plan activation；不得建立第二 active plan")
            return {"ok": True, "mission_id": mission_id, "activation_id": row["activation_id"],
                    "mode": row["mode"], "receipt_digest": row["receipt_digest"], "reused": True}
        con.execute(
            "INSERT INTO activations(mission_id,activation_id,receipt_digest,mode,goal_digest,plan_digest,"
            "lane_matrix_digest,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (mission_id, receipt["activation_id"], digest, receipt["mode"],
             receipt.get("goal_digest"), receipt.get("plan_digest"),
             receipt.get("lane_matrix_digest"), _utcnow()),
        )
        return {"ok": True, "mission_id": mission_id, "activation_id": receipt["activation_id"],
                "mode": receipt["mode"], "receipt_digest": digest, "reused": False}

    def _require_activation(self, con, mission_id: str):
        row = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
        if row is None:
            raise GuardError("ACTIVATION_REQUIRED",
                             "mission 尚未登記有效 activation receipt；先 activation validate --state 或傳入 activation receipt")
        return row

    def register_activation(self, mission_id: str, receipt: dict) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            return self._register_activation_tx(con, mission_id, receipt)

    def activation_status(self, mission_id: str) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            row = con.execute("SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchone()
            return {"ok": True, "mission_id": mission_id,
                    "activation": dict(row) if row is not None else None}

    def begin(self, mission_id: str, binding: str, activation_receipt: dict | None = None) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        binding = _req_str(binding, "INVALID_SCOPE", "binding")
        with self._tx() as con:
            row = self._mission(con, mission_id, binding)
            if activation_receipt is not None:
                self._register_activation_tx(con, mission_id, activation_receipt)
            act = self._require_activation(con, mission_id)
            if row["deadline"] <= time.time():
                raise GuardError("SCOPE_EXPIRED", "mission deadline 已過")
            if row["state"] in ("ACCEPTED", "BLOCKED_UNKNOWN", "EXHAUSTED", "BLOCKED"):
                raise GuardError("TERMINAL_STATE", f"mission 狀態為 {row['state']}，terminal 不得再開")
            if row["state"] == "IN_FLIGHT":
                raise GuardError("IN_FLIGHT", "mission 已有 IN_FLIGHT round")
            if row["rounds_used"] >= row["max_rounds"]:
                raise GuardError("ROUNDS_EXHAUSTED", "已用盡 rounds")
            n = row["rounds_used"] + 1
            now = _utcnow()
            con.execute("UPDATE missions SET rounds_used=?,state='IN_FLIGHT',updated_at=? WHERE mission_id=?",
                        (n, now, mission_id))
            con.execute("INSERT INTO rounds(mission_id,round_no,state,started_at) VALUES(?,?,?,?)",
                        (mission_id, n, "IN_FLIGHT", now))
            return {"ok": True, "mission_id": mission_id, "round": n, "state": "IN_FLIGHT",
                    "max_rounds": row["max_rounds"], "activation_id": act["activation_id"]}

    def finish(self, mission_id: str, binding: str, round_no: int, candidate: str, outcome: str,
               acceptance_digest: str | None = None, evidence_ref: str | None = None) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        binding = _req_str(binding, "INVALID_SCOPE", "binding")
        candidate = _req_str(candidate, "INVALID_CANDIDATE", "candidate")
        if outcome not in ("ACCEPTED", "FAILED", "UNKNOWN"):
            raise GuardError("INVALID_OUTCOME", "outcome 必須是 ACCEPTED/FAILED/UNKNOWN")
        acc_digest = None
        ev_ref = None
        if outcome == "ACCEPTED":
            if not isinstance(acceptance_digest, str) or not _HEX64.match(acceptance_digest.strip()):
                raise GuardError("ACCEPTANCE_EVIDENCE_REQUIRED",
                                 "ACCEPTED 必須提供 acceptance_digest（64 hex），不得 caller 自述完成")
            if not isinstance(evidence_ref, str) or not evidence_ref.strip():
                raise GuardError("ACCEPTANCE_EVIDENCE_REQUIRED",
                                 "ACCEPTED 必須提供 evidence_ref（同 digest oracle/review 收據）")
            acc_digest = acceptance_digest.strip()
            ev_ref = evidence_ref.strip()
        with self._tx() as con:
            row = self._mission(con, mission_id, binding)
            if row["state"] != "IN_FLIGHT" or row["rounds_used"] != round_no:
                raise GuardError("STALE_ROUND", "round 不是目前 IN_FLIGHT round")
            r = con.execute("SELECT * FROM rounds WHERE mission_id=? AND round_no=?",
                            (mission_id, round_no)).fetchone()
            if r is None or r["state"] != "IN_FLIGHT":
                raise GuardError("STALE_ROUND", "round 狀態不是 IN_FLIGHT")
            now = _utcnow()
            acceptance_scope = None
            mission_terminal = False
            integrated = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='acceptance_bindings'"
            ).fetchone() is not None
            if outcome == "ACCEPTED":
                if integrated:
                    bound = con.execute(
                        "SELECT receipt_json, status FROM acceptance_bindings WHERE mission_id=? "
                        "AND acceptance_digest=? AND verdict='ACCEPTED'",
                        (mission_id, acc_digest)).fetchone()
                    if bound is None:
                        raise GuardError("ACCEPTANCE_BINDING_REQUIRED",
                                         "ACCEPTED round 必須有 orchestrator acceptance binding 同 digest")
                    if bound["status"] not in (None, "ACTIVE"):
                        raise GuardError("ACCEPTANCE_BINDING_STALE",
                                         "acceptance binding 已 stale，不得作為 terminal")
                    bound_obj = json.loads(bound["receipt_json"])
                    acceptance_scope = bound_obj.get("acceptance_scope", "TASK")
                    mission_terminal = bound_obj.get("terminal") is True
                else:
                    # Legacy standalone DB has no orchestrator-issued
                    # acceptance binding. Arbitrary hex/evidence strings must
                    # never become a second Mission terminal writer.
                    raise GuardError(
                        "ACCEPTANCE_BINDING_REQUIRED",
                        "ACCEPTED 必須由 orchestrator acceptance binding 驗證；legacy standalone DB 禁止 terminal",
                    )
            if outcome == "ACCEPTED":
                if integrated:
                    # RoundGuard is never a second Mission terminal writer.
                    # TASK/PHASE acceptance closes the round only; only the
                    # orchestrator-issued MISSION binding may terminalize.
                    new_state = "ACCEPTED" if mission_terminal else "READY"
                else:
                    raise GuardError("ACCEPTANCE_BINDING_REQUIRED",
                                     "legacy standalone RoundGuard 不可寫 ACCEPTED")
            elif outcome == "UNKNOWN":
                new_state = "BLOCKED_UNKNOWN"
            else:
                new_state = "EXHAUSTED" if round_no >= row["max_rounds"] else "READY"
            con.execute(
                "UPDATE rounds SET state=?,outcome=?,candidate=?,finished_at=?,acceptance_digest=?,evidence_ref=? "
                "WHERE mission_id=? AND round_no=?",
                (outcome, outcome, candidate, now, acc_digest, ev_ref, mission_id, round_no),
            )
            con.execute("UPDATE missions SET state=?,candidate=?,updated_at=? WHERE mission_id=?",
                        (new_state, candidate, now, mission_id))
            return {"ok": True, "mission_id": mission_id, "round": round_no, "outcome": outcome,
                    "state": new_state, "candidate": candidate,
                    "acceptance_digest": acc_digest, "evidence_ref": ev_ref,
                    "acceptance_bound": bool(acc_digest and ev_ref),
                    "acceptance_scope": acceptance_scope,
                    "mission_terminal": mission_terminal,
                    "round_state_only": not mission_terminal}

    def record_strategy(self, mission_id: str, root_cause: str, strategy: str, round_no: int | None = None) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        root_cause = _req_str(root_cause, "INVALID_STRATEGY", "root_cause")
        strategy = _req_str(strategy, "INVALID_STRATEGY", "strategy")
        with self._tx() as con:
            self._mission(con, mission_id)
            existing = [r["strategy"] for r in con.execute(
                "SELECT strategy FROM strategies WHERE mission_id=? AND root_cause=? ORDER BY strategy",
                (mission_id, root_cause)).fetchall()]
            if strategy not in existing and len(existing) >= 2:
                raise GuardError("STRATEGY_CAP", f"root_cause {root_cause} 已有兩個策略，第三個拒")
            con.execute("INSERT OR IGNORE INTO strategies(mission_id,root_cause,strategy,round_no,recorded_at) VALUES(?,?,?,?,?)",
                        (mission_id, root_cause, strategy, round_no, _utcnow()))
            return {"ok": True, "mission_id": mission_id, "root_cause": root_cause,
                    "strategies": sorted(set(existing) | {strategy}), "count": len(set(existing) | {strategy})}

    # ---- effects (all operations require explicit mission scope) -----------
    def _effect(self, con, effect_id: str, mission_id: str):
        row = con.execute("SELECT * FROM effects WHERE effect_id=?", (effect_id,)).fetchone()
        if row is None:
            raise GuardError("EFFECT_NOT_FOUND", "effect 不存在")
        if row["mission_id"] != mission_id:
            raise GuardError("EFFECT_MISSION_MISMATCH", "effect 屬於另一個 mission")
        return row

    def effect_begin(self, effect_id: str, mission_id: str, attempt_id: str) -> dict:
        effect_id = _req_str(effect_id, "INVALID_EFFECT", "effect_id")
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        attempt_id = _req_str(attempt_id, "INVALID_EFFECT", "attempt_id")
        with self._tx() as con:
            self._mission(con, mission_id)
            self._require_activation(con, mission_id)
            row = con.execute("SELECT * FROM effects WHERE effect_id=?", (effect_id,)).fetchone()
            now = _utcnow()
            if row is None:
                con.execute("INSERT INTO effects(effect_id,mission_id,attempt_id,state,retry_count,updated_at) "
                            "VALUES(?,?,?,'IN_FLIGHT',0,?)", (effect_id, mission_id, attempt_id, now))
                return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id, "state": "IN_FLIGHT", "retried": False}
            if row["mission_id"] != mission_id:
                raise GuardError("EFFECT_MISSION_MISMATCH", "effect_id 已屬於另一個 mission；不得跨 mission 重用")
            if row["state"] == "APPLIED":
                return {"ok": True, "effect_id": effect_id, "attempt_id": row["attempt_id"], "state": "APPLIED", "reused": True}
            if row["state"] == "UNKNOWN":
                raise GuardError("UNKNOWN_BLOCKS_RECONCILE", "effect 為 UNKNOWN，先 reconcile 不得重送")
            if row["state"] == "IN_FLIGHT":
                raise GuardError("EFFECT_IN_FLIGHT", "effect 已 IN_FLIGHT")
            if row["state"] == "NOT_APPLIED":
                if row["retry_count"] >= 1:
                    raise GuardError("RETRY_EXHAUSTED", "NOT_APPLIED 後僅允許一次重試")
                con.execute("UPDATE effects SET state='IN_FLIGHT',attempt_id=?,retry_count=retry_count+1,updated_at=? WHERE effect_id=?",
                            (attempt_id, now, effect_id))
                return {"ok": True, "effect_id": effect_id, "attempt_id": attempt_id, "state": "IN_FLIGHT", "retried": True}
            raise GuardError("INVALID_STATE", f"未知 effect state {row['state']}")

    def effect_complete(self, effect_id: str, attempt_id: str | None = None,
                        mission_id: str | None = None) -> dict:
        effect_id = _req_str(effect_id, "INVALID_EFFECT", "effect_id")
        if not isinstance(attempt_id, str) or not attempt_id.strip():
            raise GuardError("ATTEMPT_REQUIRED", "effect complete 需要非空 attempt_id")
        attempt_id = attempt_id.strip()
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            row = self._effect(con, effect_id, mission_id)
            if row["attempt_id"] != attempt_id:
                raise GuardError("STALE_ATTEMPT", "attempt_id 不符")
            if row["state"] == "APPLIED":
                return {"ok": True, "effect_id": effect_id, "state": "APPLIED", "reused": True}
            if row["state"] != "IN_FLIGHT":
                raise GuardError("INVALID_STATE", f"effect 狀態 {row['state']} 不可 complete")
            con.execute("UPDATE effects SET state='APPLIED',updated_at=? WHERE effect_id=?", (_utcnow(), effect_id))
            return {"ok": True, "effect_id": effect_id, "state": "APPLIED", "reused": False}

    def effect_unknown(self, effect_id: str, attempt_id: str, reason: str = "",
                       mission_id: str | None = None) -> dict:
        effect_id = _req_str(effect_id, "INVALID_EFFECT", "effect_id")
        attempt_id = _req_str(attempt_id, "INVALID_EFFECT", "attempt_id")
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            row = self._effect(con, effect_id, mission_id)
            if row["attempt_id"] != attempt_id:
                raise GuardError("STALE_ATTEMPT", "attempt_id 不符")
            if row["state"] != "IN_FLIGHT":
                raise GuardError("INVALID_STATE", f"effect 狀態 {row['state']} 不可標 UNKNOWN")
            con.execute("UPDATE effects SET state='UNKNOWN',reason=?,updated_at=? WHERE effect_id=?",
                        (reason or None, _utcnow(), effect_id))
            return {"ok": True, "effect_id": effect_id, "state": "UNKNOWN"}

    def effect_reconcile(self, effect_id: str, outcome: str, evidence: str,
                         mission_id: str | None = None) -> dict:
        effect_id = _req_str(effect_id, "INVALID_EFFECT", "effect_id")
        if outcome not in ("APPLIED", "NOT_APPLIED"):
            raise GuardError("INVALID_OUTCOME", "outcome 必須是 APPLIED/NOT_APPLIED")
        evidence = _req_str(evidence, "EVIDENCE_REQUIRED", "evidence")
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            row = self._effect(con, effect_id, mission_id)
            if row["state"] != "UNKNOWN":
                raise GuardError("NOT_RECONCILABLE", f"effect 狀態 {row['state']} 不是 UNKNOWN")
            con.execute("UPDATE effects SET state=?,evidence=?,updated_at=? WHERE effect_id=?",
                        (outcome, evidence, _utcnow(), effect_id))
            return {"ok": True, "effect_id": effect_id, "state": outcome, "evidence_recorded": True}

    def effect_status(self, effect_id: str, mission_id: str | None = None) -> dict:
        effect_id = _req_str(effect_id, "INVALID_EFFECT", "effect_id")
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            row = self._effect(con, effect_id, mission_id)
            return {"ok": True, **dict(row)}

    # ---- status ------------------------------------------------------------
    def _status(self, con, mission_id: str) -> dict:
        mission = con.execute("SELECT * FROM missions WHERE mission_id=?", (mission_id,)).fetchone()
        if mission is None:
            raise GuardError("MISSION_NOT_FOUND", f"找不到 mission {mission_id}")
        rounds = [dict(r) for r in con.execute(
            "SELECT round_no,state,started_at,finished_at,candidate,outcome,acceptance_digest,evidence_ref "
            "FROM rounds WHERE mission_id=? ORDER BY round_no",
            (mission_id,)).fetchall()]
        strategies = [dict(r) for r in con.execute(
            "SELECT root_cause,strategy,round_no,recorded_at FROM strategies WHERE mission_id=? ORDER BY root_cause,strategy",
            (mission_id,)).fetchall()]
        effects = [dict(r) for r in con.execute(
            "SELECT effect_id,mission_id,attempt_id,state,retry_count,evidence,reason,updated_at FROM effects WHERE mission_id=? ORDER BY effect_id",
            (mission_id,)).fetchall()]
        activations = [dict(r) for r in con.execute(
            "SELECT * FROM activations WHERE mission_id=?", (mission_id,)).fetchall()]
        gb = con.execute("SELECT goal_key FROM goal_bindings WHERE mission_id=?", (mission_id,)).fetchone()
        mission_obj = dict(mission)
        mission_obj["goal_key"] = gb["goal_key"] if gb is not None else None
        return {"ok": True, "mission": mission_obj, "rounds": rounds,
                "strategies": strategies, "effects": effects, "activations": activations}

    def status(self, mission_id: str) -> dict:
        mission_id = _req_str(mission_id, "INVALID_SCOPE", "mission_id")
        with self._tx() as con:
            return self._status(con, mission_id)
