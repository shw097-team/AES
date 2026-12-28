"""SQLite vNext control ledger schema and transaction helpers (AES R2-P1).

All vNext tables live in the same AES SQLite state database as the v0.4
RoundGuard tables.  Existing tables and legacy routes are left untouched; the
new tables are additive and created with CREATE TABLE IF NOT EXISTS.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .orchestration import AESError

HEX64_CHARS = set("0123456789abcdef")


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_digest(obj) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def is_hex64(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in HEX64_CHARS for c in value)


def require_str(value, code: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AESError(code, f"{name} 必須是非空字串")
    return value.strip()


def require_hex64(value, code: str, name: str) -> str:
    if not is_hex64(value):
        raise AESError(code, f"{name} 必須是 64 hex")
    return value


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ledger_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS goal_bindings (
  goal_key TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL,
  goal_id TEXT,
  goal_digest TEXT,
  objective_digest TEXT,
  native_goal_ref TEXT,
  source TEXT,
  bound_at TEXT,
  host_receipt_id TEXT,
  digest TEXT,
  binding_json TEXT
);
CREATE TABLE IF NOT EXISTS plans (
  plan_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  goal_id TEXT NOT NULL,
  created_at TEXT NOT NULL,
  latest_revision INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS plan_revisions (
  plan_id TEXT NOT NULL,
  revision INTEGER NOT NULL,
  mission_id TEXT NOT NULL,
  base_digest TEXT NOT NULL,
  goal_id TEXT NOT NULL,
  status TEXT NOT NULL,
  digest TEXT NOT NULL,
  plan_json TEXT NOT NULL,
  actor TEXT,
  created_at TEXT NOT NULL,
  superseded_at TEXT,
  PRIMARY KEY (plan_id, revision)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_plan_revisions_active
  ON plan_revisions(mission_id) WHERE status='ACTIVE';
CREATE TABLE IF NOT EXISTS activations (
  mission_id TEXT PRIMARY KEY,
  activation_id TEXT NOT NULL,
  receipt_digest TEXT NOT NULL,
  mode TEXT NOT NULL,
  goal_digest TEXT NOT NULL,
  plan_digest TEXT NOT NULL,
  lane_matrix_digest TEXT,
  created_at TEXT NOT NULL,
  digest TEXT,
  receipt_json TEXT,
  plan_id TEXT,
  plan_revision INTEGER,
  host_capability_digest TEXT,
  ckrs_binding_digest TEXT,
  state TEXT
);
CREATE TABLE IF NOT EXISTS dispatch_tickets (
  ticket_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  plan_id TEXT NOT NULL,
  plan_revision INTEGER NOT NULL,
  plan_digest TEXT NOT NULL,
  task_id TEXT NOT NULL,
  lane_id TEXT NOT NULL,
  role TEXT NOT NULL,
  write_scope_json TEXT NOT NULL,
  base_commit TEXT NOT NULL,
  nonce TEXT NOT NULL,
  issued_at TEXT NOT NULL,
  expires_at REAL NOT NULL,
  state TEXT NOT NULL,
  ticket_json TEXT NOT NULL,
  digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS host_events (
  event_id TEXT PRIMARY KEY,
  ticket_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  digest TEXT NOT NULL,
  envelope_json TEXT NOT NULL,
  evidence_class TEXT NOT NULL,
  source_interface TEXT,
  raw_source_ref TEXT,
  raw_source_digest TEXT,
  verification_id TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS host_event_verifications (
  verification_id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL,
  verification_digest TEXT NOT NULL,
  verification_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS execution_grants (
  grant_id TEXT PRIMARY KEY,
  activation_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  goal_digest TEXT NOT NULL,
  plan_id TEXT NOT NULL,
  plan_revision INTEGER NOT NULL,
  plan_digest TEXT NOT NULL,
  task_id TEXT NOT NULL,
  lane_id TEXT NOT NULL,
  role TEXT NOT NULL,
  write_scope_json TEXT NOT NULL,
  profile TEXT NOT NULL,
  mode TEXT NOT NULL,
  ticket_id TEXT NOT NULL,
  attempt_id TEXT NOT NULL,
  issuer TEXT NOT NULL,
  lease_id TEXT NOT NULL,
  fencing_token TEXT NOT NULL,
  issued_at TEXT NOT NULL,
  expires_at REAL NOT NULL,
  state TEXT NOT NULL,
  grant_json TEXT NOT NULL,
  digest TEXT NOT NULL,
  state_revision INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS grant_verifications (
  verification_id TEXT PRIMARY KEY,
  grant_id TEXT NOT NULL,
  verified_at TEXT NOT NULL,
  state_revision INTEGER NOT NULL,
  inputs_digest TEXT NOT NULL,
  decision TEXT NOT NULL,
  reasons_json TEXT NOT NULL,
  digest TEXT NOT NULL,
  receipt_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lane_leases (
  lease_id TEXT PRIMARY KEY,
  lane_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  grant_id TEXT NOT NULL,
  agent_id TEXT NOT NULL,
  fencing_token TEXT NOT NULL,
  expiry REAL NOT NULL,
  heartbeat_at TEXT NOT NULL,
  state TEXT NOT NULL,
  lease_json TEXT NOT NULL,
  digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS delegations (
  delegation_id TEXT PRIMARY KEY,
  ticket_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  lane_id TEXT NOT NULL,
  task_id TEXT NOT NULL,
  parent_agent_id TEXT NOT NULL,
  child_agent_id TEXT NOT NULL,
  merge_commit TEXT,
  ledger_status TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  digest TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS task_results (
  plan_id TEXT NOT NULL,
  plan_revision INTEGER NOT NULL,
  task_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  ticket_id TEXT,
  grant_id TEXT,
  status TEXT NOT NULL,
  result_digest TEXT NOT NULL,
  raw_json TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (plan_id, plan_revision, task_id)
);
CREATE TABLE IF NOT EXISTS reviewer_receipts (
  receipt_id TEXT PRIMARY KEY,
  reviewer_context_id TEXT NOT NULL,
  candidate_digest TEXT NOT NULL,
  plan_digest TEXT NOT NULL,
  oracle_digest TEXT NOT NULL,
  verdict TEXT NOT NULL,
  digest TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  stale_reason TEXT,
  stale_at TEXT
);
CREATE TABLE IF NOT EXISTS acceptance_bindings (
  binding_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  activation_id TEXT NOT NULL,
  plan_id TEXT NOT NULL,
  plan_revision INTEGER NOT NULL,
  plan_digest TEXT NOT NULL,
  subject_digest TEXT NOT NULL,
  acceptance_digest TEXT NOT NULL,
  acceptance_ref TEXT NOT NULL,
  reviewer_receipt_digest TEXT NOT NULL,
  verdict TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  digest TEXT NOT NULL,
  created_at TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'ACTIVE',
  stale_reason TEXT,
  stale_at TEXT
);
CREATE TABLE IF NOT EXISTS research_requests (
  request_id TEXT PRIMARY KEY,
  mission_id TEXT,
  scope_id TEXT,
  question TEXT,
  request_digest TEXT NOT NULL,
  request_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_handoffs (
  handoff_id TEXT PRIMARY KEY,
  request_id TEXT NOT NULL,
  mission_id TEXT,
  plan_id TEXT,
  plan_revision INTEGER,
  lane_id TEXT,
  handoff_digest TEXT NOT NULL,
  handoff_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS effect_attempts (
  effect_id TEXT NOT NULL,
  attempt_id TEXT NOT NULL,
  mission_id TEXT NOT NULL,
  state TEXT NOT NULL,
  grant_id TEXT,
  lease_id TEXT,
  retry_count INTEGER NOT NULL DEFAULT 0,
  evidence_ref TEXT,
  reason TEXT,
  updated_at TEXT NOT NULL,
  attempt_json TEXT NOT NULL,
  PRIMARY KEY (effect_id, attempt_id)
);
CREATE TABLE IF NOT EXISTS mission_states (
  mission_id TEXT PRIMARY KEY,
  state TEXT NOT NULL,
  reason TEXT,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS full_scope_evidence (
  mission_id TEXT NOT NULL,
  bundle_digest TEXT NOT NULL,
  scope_digest TEXT NOT NULL,
  oracle_digest TEXT NOT NULL,
  ledger_digest TEXT NOT NULL,
  subject_digest TEXT NOT NULL,
  build_digest TEXT NOT NULL,
  plan_digest TEXT NOT NULL,
  plan_revision INTEGER NOT NULL,
  runner TEXT NOT NULL,
  runner_sha256 TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (mission_id, bundle_digest)
);
-- AMBP r21 WP-PP-01 additive policy receipt tables.  Existing r14-r20 tables
-- and routes are unchanged; policy receipts are digest-chained append-only.
CREATE TABLE IF NOT EXISTS policy_decisions (
  decision_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  policy_digest TEXT NOT NULL,
  decision_class TEXT,
  rule_id TEXT NOT NULL,
  verdict TEXT NOT NULL,
  exception_class TEXT,
  owner_facing INTEGER NOT NULL DEFAULT 0,
  routing TEXT NOT NULL,
  prev_receipt_hash TEXT NOT NULL,
  receipt_digest TEXT NOT NULL,
  input_digest TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(mission_id, seq)
);
CREATE INDEX IF NOT EXISTS ix_policy_decisions_mission_seq
  ON policy_decisions(mission_id, seq);
CREATE TABLE IF NOT EXISTS policy_obligations (
  decision_id TEXT NOT NULL,
  obligation TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'OPEN',
  evidence_digest TEXT,
  updated_at TEXT NOT NULL,
  PRIMARY KEY (decision_id, obligation)
);
CREATE TABLE IF NOT EXISTS budget_charges (
  charge_id TEXT PRIMARY KEY,
  mission_id TEXT NOT NULL,
  decision_id TEXT,
  lane_id TEXT,
  subagent_id TEXT,
  unit TEXT NOT NULL,
  amount REAL,
  reservation_state TEXT NOT NULL,
  parent_charge_id TEXT,
  created_at TEXT NOT NULL,
  settled_at TEXT,
  charge_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_budget_charges_mission_unit
  ON budget_charges(mission_id, unit);
"""


def _ensure_columns(con: sqlite3.Connection, table: str, columns: list[tuple[str, str]]) -> None:
    existing = {row[1] for row in con.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, ddl in columns:
        if name not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def ensure_vnext_schema(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA_SQL)
    _ensure_columns(con, "goal_bindings", [
        ("goal_id", "TEXT"), ("goal_digest", "TEXT"), ("objective_digest", "TEXT"),
        ("native_goal_ref", "TEXT"), ("source", "TEXT"), ("bound_at", "TEXT"),
        ("host_receipt_id", "TEXT"), ("digest", "TEXT"), ("binding_json", "TEXT"),
    ])
    _ensure_columns(con, "activations", [
        ("digest", "TEXT"), ("receipt_json", "TEXT"), ("plan_id", "TEXT"),
        ("plan_revision", "INTEGER"), ("host_capability_digest", "TEXT"),
        ("ckrs_binding_digest", "TEXT"), ("state", "TEXT"),
    ])
    _ensure_columns(con, "reviewer_receipts", [
        ("status", "TEXT DEFAULT 'ACTIVE'"),
        ("stale_reason", "TEXT"),
        ("stale_at", "TEXT"),
    ])
    _ensure_columns(con, "acceptance_bindings", [
        ("status", "TEXT DEFAULT 'ACTIVE'"),
        ("stale_reason", "TEXT"),
        ("stale_at", "TEXT"),
    ])


@contextmanager
def tx(state_path: str | Path):
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=10.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA busy_timeout=10000")
        ensure_vnext_schema(con)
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


def read_connection(state_path: str | Path) -> sqlite3.Connection:
    path = Path(state_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=10.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout=10000")
    ensure_vnext_schema(con)
    return con


def bump_revision(con: sqlite3.Connection) -> int:
    row = con.execute("SELECT value FROM ledger_meta WHERE key='state_revision'").fetchone()
    current = int(row["value"]) if row is not None else 0
    nxt = current + 1
    con.execute(
        "INSERT INTO ledger_meta(key,value) VALUES('state_revision',?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (str(nxt),),
    )
    return nxt


def current_revision(con: sqlite3.Connection) -> int:
    row = con.execute("SELECT value FROM ledger_meta WHERE key='state_revision'").fetchone()
    return int(row["value"]) if row is not None else 0


def safe_write_json(path: str | Path, obj) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json_file(path: str | Path, code: str = "JSON_INVALID"):
    p = Path(path)
    if not p.is_file():
        raise AESError("FILE_MISSING", f"檔案不存在：{p}")
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError(code, f"{p}: {exc}") from exc
