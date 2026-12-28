"""Native delegation, HostEvent verification, worktree isolation (R2-P4)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import control_ledger as ledger
from .control_ledger import (bump_revision, canonical_digest, require_hex64,
                             require_str, tx, utcnow)
from .host_adapter import CLAIM_CEILING
from .orchestration import AESError, _normalize_scope, _scope_overlap
from .orchestrator import verify_ticket, verify_delegation_receipt


def _parse_ts(value, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise AESError("DELEGATION_INVALID", f"{name} 必須是 ISO 時間")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError as exc:
        raise AESError("DELEGATION_INVALID", f"{name} 無法解析") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _scope_set(scope) -> list[str]:
    if isinstance(scope, str):
        return sorted({_normalize_scope(x.strip()) for x in scope.split(",") if x.strip()})
    if not isinstance(scope, list) or not scope:
        raise AESError("DELEGATION_INVALID", "write_scope 必須是非空陣列")
    return sorted({_normalize_scope(x) for x in scope})


def build_delegation_from_events(state_path: str | Path, ticket, *, actor: str = "main") -> dict:
    t = verify_ticket(ticket if isinstance(ticket, dict) else ledger.read_json_file(ticket, "TICKET_INVALID"))
    with tx(state_path) as con:
        trow = con.execute("SELECT * FROM dispatch_tickets WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
        if trow is None or trow["digest"] != t["digest"]:
            raise AESError("TICKET_INVALID", "ticket 未由 AES 發行")
        rows = con.execute(
            "SELECT * FROM host_events WHERE ticket_id=? ORDER BY rowid", (t["ticket_id"],)).fetchall()
        if not rows:
            raise AESError("DELEGATION_INCOMPLETE", "ticket 沒有已驗證 host events")
        events = []
        verifications = []
        for r in rows:
            env = json.loads(r["envelope_json"])
            vrow = con.execute(
                "SELECT verification_json FROM host_event_verifications WHERE verification_id=?",
                (r["verification_id"],)).fetchone()
            if vrow is None:
                raise AESError("DELEGATION_INCOMPLETE", "event 缺少 verification receipt")
            ver = json.loads(vrow["verification_json"])
            events.append(env)
            verifications.append(ver)
        types = {e["event_type"] for e in events}
        if "SPAWNED" not in types or "WORKTREE_READY" not in types:
            raise AESError("DELEGATION_INCOMPLETE", "delegation 需要 SPAWNED 與 WORKTREE_READY events")
        if "RESULT" not in types and "FINISHED" not in types:
            raise AESError("DELEGATION_INCOMPLETE", "delegation 需要 RESULT/FINISHED event")
        spawn = next(e for e in events if e["event_type"] == "SPAWNED")
        wt = next(e for e in events if e["event_type"] == "WORKTREE_READY")
        result_ev = next((e for e in events if e["event_type"] == "RESULT"), None)
        fin = next((e for e in events if e["event_type"] == "FINISHED"), None)
        parent = spawn.get("parent_agent_id")
        child = spawn.get("child_agent_id")
        if verifications:
            raw_ok = all(v.get("evidence_class") == "HOST_RAW_VERIFIED_LOCAL" for v in verifications)
        else:
            raw_ok = False
        evidence_class = "HOST_RAW_VERIFIED_LOCAL" if raw_ok else "COOPERATIVE_OBSERVATION"
        started = spawn.get("started_at") or spawn.get("observed_at")
        ended = None
        if fin is not None:
            ended = fin.get("finished_at") or fin.get("observed_at")
        elif result_ev is not None:
            ended = result_ev.get("finished_at") or result_ev.get("observed_at")
        if not ended:
            ended = started
        worktree_path = require_str(wt.get("worktree_path"), "DELEGATION_INVALID", "worktree_path")
        base_commit = wt.get("base_commit")
        require_str(base_commit, "DELEGATION_INVALID", "base_commit")
        head_commit = wt.get("head_commit") or base_commit
        output_digest = result_ev.get("output_digest") if result_ev else None
        if output_digest is None:
            tr = con.execute(
                "SELECT result_digest FROM task_results WHERE plan_id=? AND plan_revision=? AND task_id=?",
                (t["plan_id"], t["plan_revision"], t["task_id"])).fetchone()
            output_digest = tr["result_digest"] if tr else canonical_digest(events)
        require_hex64(output_digest, "DELEGATION_INVALID", "output_digest")
        vrefs = [{"verification_id": v["verification_id"], "digest": v["digest"],
                  "event_id": v["event_id"], "evidence_class": v["evidence_class"]}
                 for v in verifications]
        fields = {
            "schema_version": 1,
            "kind": "DELEGATION_RECEIPT",
            "mission_id": t["mission_id"],
            "plan_id": t["plan_id"],
            "plan_revision": t["plan_revision"],
            "plan_digest": t["plan_digest"],
            "ticket_id": t["ticket_id"],
            "lane_id": t["lane_id"],
            "task_id": t["task_id"],
            "parent_agent_id": parent,
            "child_agent_id": child,
            "started_at": started,
            "ended_at": ended,
            "worktree_path": worktree_path,
            "base_commit": base_commit,
            "head_commit": head_commit,
            "write_scope": _scope_set(t["write_scope"]),
            "output_digest": output_digest,
            "verification_refs": vrefs,
            "evidence_class": evidence_class,
            "status": "ACTIVE",
            "actor": actor,
            "host_authenticity_verified": False,
            "claim_ceiling": CLAIM_CEILING,
            "created_at": utcnow(),
        }
        fields["delegation_id"] = "del-" + canonical_digest(fields)[:16]
        fields["digest"] = canonical_digest(fields)
        existing = con.execute("SELECT * FROM delegations WHERE ticket_id=?", (t["ticket_id"],)).fetchone()
        if existing is not None:
            if existing["digest"] == fields["digest"]:
                return {"ok": True, "delegation": json.loads(existing["receipt_json"]), "reused": True}
            raise AESError("DELEGATION_CONFLICT", "ticket 已有不同 delegation receipt")
        con.execute(
            "INSERT INTO delegations(delegation_id,ticket_id,mission_id,lane_id,task_id,"
            "parent_agent_id,child_agent_id,merge_commit,ledger_status,receipt_json,digest,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (fields["delegation_id"], t["ticket_id"], t["mission_id"], t["lane_id"], t["task_id"],
             parent, child, None, "ACTIVE", json.dumps(fields, ensure_ascii=False, sort_keys=True),
             fields["digest"], fields["created_at"]),
        )
        bump_revision(con)
    return {"ok": True, "delegation": fields, "reused": False}


def _git(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(path), capture_output=True, text=True, timeout=30)


def inspect_worktree(path: str | Path, *, base_commit: str | None = None,
                     head_commit: str | None = None,
                     write_scope: list[str] | None = None) -> dict:
    p = Path(path).resolve()
    if not p.is_dir() or p.is_symlink():
        raise AESError("WORKTREE_MISSING", f"worktree 不存在或為 symlink：{p}")
    p1 = _git(p, "rev-parse", "--is-inside-work-tree")
    if p1.returncode != 0 or p1.stdout.strip() != "true":
        raise AESError("WORKTREE_NOT_GIT", f"不是 git worktree：{p}")
    top = _git(p, "rev-parse", "--show-toplevel")
    if top.returncode != 0 or not top.stdout.strip():
        raise AESError("WORKTREE_NOT_GIT", "無法解析 worktree toplevel")
    top_path = Path(top.stdout.strip()).resolve()
    if top_path != p:
        raise AESError("WORKTREE_PATH_MISMATCH", f"worktree toplevel 不符：{top_path} != {p}")
    head = _git(p, "rev-parse", "HEAD").stdout.strip()
    if not head:
        raise AESError("WORKTREE_NOT_GIT", "無法解析 HEAD")
    if head_commit and head.lower() != head_commit.lower():
        raise AESError("WORKTREE_HEAD_MISMATCH", f"HEAD {head} != {head_commit}")
    if base_commit:
        anc = _git(p, "merge-base", "--is-ancestor", base_commit, head)
        if anc.returncode != 0:
            raise AESError("WORKTREE_BASE_MISMATCH", "base_commit 不是 HEAD ancestor")
    common = _git(p, "rev-parse", "--git-common-dir")
    common_path = common.stdout.strip() if common.returncode == 0 else ""
    changed = []
    st = _git(p, "status", "--porcelain")
    if st.returncode == 0:
        for line in st.stdout.splitlines():
            if len(line) >= 4:
                changed.append(line[3:].strip())
    if write_scope and changed:
        scopes = _scope_set(write_scope)
        for rel in changed:
            norm = _normalize_scope(rel)
            if not any(norm == s or norm.startswith(s + "/") or s == "*" for s in scopes):
                raise AESError("WORKTREE_SCOPE_VIOLATION", f"未授權變更：{rel}")
    return {"ok": True, "worktree_path": str(p), "head_commit": head,
            "base_commit": base_commit, "git_common_dir": common_path,
            "changed_paths": changed}


def verify_native_parallelism(receipts: list[dict], *, min_children: int = 2,
                              require_raw: bool = True, check_git: bool = False) -> dict:
    if not isinstance(receipts, list) or len(receipts) < min_children:
        raise AESError("PARALLEL_CHILDREN_REQUIRED",
                       f"native 並行至少需要 {min_children} 個 delegation")
    parsed = []
    child_ids = set()
    worktrees = set()
    for raw in receipts:
        r = verify_delegation_receipt(raw)
        if require_raw and r.get("evidence_class") != "HOST_RAW_VERIFIED_LOCAL":
            raise AESError("PARALLEL_RAW_REQUIRED", "嚴格並行需要 HOST_RAW_VERIFIED_LOCAL events")
        child_ids.add(r["child_agent_id"])
        wt = Path(r["worktree_path"]).resolve().as_posix().casefold()
        if wt in worktrees:
            raise AESError("WORKTREE_DUPLICATE", "不同 delegation 不得共用 worktree")
        worktrees.add(wt)
        scopes = set(r.get("write_scope") or [])
        if not scopes:
            raise AESError("PARALLEL_SCOPE_MISSING", "delegation 缺少 write_scope")
        start = _parse_ts(r["started_at"], "started_at")
        end = _parse_ts(r["ended_at"], "ended_at")
        if end < start:
            raise AESError("PARALLEL_TIMESTAMP_INVALID", "ended_at 早於 started_at")
        if check_git:
            inspect_worktree(r["worktree_path"], base_commit=r["base_commit"],
                             head_commit=r.get("head_commit"), write_scope=list(scopes))
        parsed.append({**r, "_start": start, "_end": end, "_scope": scopes})
    if len(child_ids) < min_children:
        raise AESError("PARALLEL_CHILDREN_REQUIRED", "需要 distinct native child agent IDs")
    if len(worktrees) < min_children:
        raise AESError("WORKTREE_DUPLICATE", "需要至少兩個 disjoint worktrees")
    # disjoint lane scopes pairwise
    for i in range(len(parsed)):
        for j in range(i + 1, len(parsed)):
            if parsed[i]["lane_id"] == parsed[j]["lane_id"]:
                raise AESError("PARALLEL_LANE_DUPLICATE", "並行 delegation 不得同 lane")
            if any(_scope_overlap(a, b) for a in parsed[i]["_scope"] for b in parsed[j]["_scope"]):
                raise AESError("PARALLEL_SCOPE_OVERLAP", "並行 delegation write_scope 重疊")
    max_start = max(p["_start"] for p in parsed)
    min_end = min(p["_end"] for p in parsed)
    overlap = (min_end - max_start).total_seconds()
    if overlap <= 0:
        raise AESError("PARALLEL_NO_TIME_OVERLAP", "normal child 沒有時間重疊")
    return {"ok": True, "child_count": len(child_ids), "child_ids": sorted(child_ids),
            "worktree_count": len(worktrees), "overlap_seconds": overlap,
            "evidence_classes": sorted({p["evidence_class"] for p in parsed}),
            "claim_ceiling": CLAIM_CEILING}
