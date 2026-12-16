"""Task service for the CKRS web-muse profile.

The service owns task directories, invokes the frozen CKRS v0.2.1 governance
CLI, records the bridge retrieval leg (discovery -> approval -> fetch ->
receipt), validates Muse synthesis, and builds deterministic deliverables.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import threading
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from . import CORE_VERSION, PROFILE_ID, __version__
from . import state as state_mod
from .bridge_client import discover as bridge_discover
from .bridge_client import fetch as bridge_fetch
from .deliverables import build_decision_digest, build_deliverables
from .governance import create_brief, evidence_verify
from .util import (
    BRIDGE_RETRIEVAL_LABEL, DEFAULT_BRIDGE_CLI, DEFAULT_CKRS_CLI, DEFAULT_POLICY,
    FORMAL_RELEASE, RELEASE_CLASS, WebMuseError, append_event, atomic_write_bytes,
    canonical_sha256, file_locator, new_task_id, normalize_host, normalize_hosts,
    origin_group, pick_probe_query, read_json, safe_task_dir, sha256_bytes,
    sha256_file, utc_now, write_json_atomic, write_text_atomic,
)
from .state import (
    DOWNLOAD_FILES, current_input_digest, derive_state, fetch_records, load_task,
    terminal_fetch_records,
)


ACTION_STATE_MAP = {"discover": "discovery", "fetch": "fetch", "synthesize": "grading"}


def _seed_target(url) -> dict:
    """Validate an operator-supplied HTTPS seed URL (host-only scope check)."""
    if not isinstance(url, str) or not url.strip():
        raise WebMuseError("SEED_URL_INVALID", "url must be nonblank", 400)
    raw = url.strip()
    parsed = urlsplit(raw)
    if parsed.scheme != "https" or not parsed.hostname:
        raise WebMuseError("SEED_URL_INVALID", f"https URL required: {raw!r}", 400)
    if parsed.username or parsed.password:
        raise WebMuseError("SEED_URL_INVALID", "URL userinfo is forbidden", 400)
    host = normalize_host(parsed.hostname)
    return {"url": raw, "host": host}


def _seed_urls(approvals: dict) -> list[str]:
    return sorted({
        str(c.get("url"))
        for c in approvals.get("candidate_approvals") or []
        if isinstance(c, dict) and c.get("url") and c.get("operator_seeded")
    })


class WebMuseService:
    def __init__(self, data_dir: Path, policy_path: Path | None = None,
                 ckrs_cli: Path | None = None, bridge_cli: Path | None = None):
        self.data_dir = Path(data_dir).resolve()
        self.tasks_dir = self.data_dir / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        self.policy_path = Path(policy_path or DEFAULT_POLICY).resolve()
        self.ckrs_cli = Path(ckrs_cli or DEFAULT_CKRS_CLI).resolve()
        self.bridge_cli = Path(bridge_cli or DEFAULT_BRIDGE_CLI).resolve()
        self._locks: dict[str, threading.RLock] = {}
        self._locks_guard = threading.Lock()
        self._bridge_module = None

    # ---------- locks and background jobs ----------
    def _lock_for(self, task_id: str) -> threading.RLock:
        with self._locks_guard:
            if task_id not in self._locks:
                self._locks[task_id] = threading.RLock()
            return self._locks[task_id]

    def _runtime(self, task_dir: Path) -> dict:
        p = task_dir / "runtime.json"
        if not p.is_file():
            return {}
        try:
            d = json.loads(p.read_text(encoding="utf-8-sig"))
            return d if isinstance(d, dict) else {}
        except Exception:  # noqa: BLE001
            return {}

    def _write_runtime(self, task_dir: Path, runtime: dict) -> None:
        write_json_atomic(task_dir / "runtime.json", runtime)

    def _is_busy(self, task_dir: Path) -> bool:
        aj = self._runtime(task_dir).get("active_job")
        return isinstance(aj, dict) and aj.get("status") == "running"

    def _begin_job(self, task_dir: Path, action: str, state_key: str) -> dict:
        runtime = self._runtime(task_dir)
        runtime["active_job"] = {
            "job_id": uuid.uuid4().hex[:12],
            "action": action,
            "state": state_key,
            "status": "running",
            "started_at": utc_now(),
        }
        runtime.pop("last_error", None)
        self._write_runtime(task_dir, runtime)
        append_event(task_dir, "job_started", action=action, state=state_key)
        return runtime

    def _finish_job(self, task_dir: Path, action: str, exc: Exception | None = None) -> None:
        runtime = self._runtime(task_dir)
        active = runtime.get("active_job") or {}
        if exc is None:
            runtime["active_job"] = None
            runtime["last_job"] = {
                "action": action, "state": active.get("state"),
                "status": "completed", "finished_at": utc_now(),
            }
            runtime.pop("last_error", None)
            append_event(task_dir, "job_completed", action=action)
        else:
            runtime["active_job"] = None
            runtime["last_job"] = {
                "action": action, "state": active.get("state"),
                "status": "failed", "finished_at": utc_now(),
            }
            runtime["last_error"] = {
                "at": utc_now(), "action": action,
                "code": getattr(exc, "code", type(exc).__name__),
                "message": str(exc),
            }
            append_event(task_dir, "job_failed", action=action,
                         code=getattr(exc, "code", type(exc).__name__), message=str(exc))
        self._write_runtime(task_dir, runtime)

    def _action_fn(self, action: str, task_dir: Path, task: dict, payload=None):
        if action == "discover":
            return self._discover_impl(task_dir, task)
        if action == "fetch":
            return self._fetch_impl(task_dir, task)
        if action == "synthesize":
            return self._synthesize_impl(task_dir, task, payload)
        raise WebMuseError("ACTION_UNKNOWN", action, 400)

    def _run_sync_job(self, task_id: str, action: str, payload=None) -> dict:
        with self._lock_for(task_id):
            task_dir, task = load_task(self.data_dir, task_id)
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running for this task", 409)
            self._begin_job(task_dir, action, ACTION_STATE_MAP[action])
            try:
                self._action_fn(action, task_dir, task, payload)
            except Exception as exc:
                self._finish_job(task_dir, action, exc)
                raise
            self._finish_job(task_dir, action, None)
            return derive_state(task_dir, task)

    def _background_run(self, task_id: str, action: str, payload=None) -> None:
        lock = self._lock_for(task_id)
        with lock:
            task_dir = None
            try:
                task_dir, task = load_task(self.data_dir, task_id)
                self._action_fn(action, task_dir, task, payload)
            except Exception as exc:  # noqa: BLE001
                if task_dir is not None:
                    try:
                        self._finish_job(task_dir, action, exc)
                    except Exception:  # noqa: BLE001
                        pass
            else:
                self._finish_job(task_dir, action, None)

    def start_background(self, task_id: str, action: str, payload=None) -> dict:
        if action not in ACTION_STATE_MAP:
            raise WebMuseError("ACTION_UNKNOWN", action, 400)
        with self._lock_for(task_id):
            task_dir, task = load_task(self.data_dir, task_id)
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running for this task", 409)
            self._begin_job(task_dir, action, ACTION_STATE_MAP[action])
            state = derive_state(task_dir, task)
        thread = threading.Thread(
            target=self._background_run, args=(task_id, action, payload), daemon=True,
        )
        thread.start()
        return state

    # ---------- policies / task creation ----------
    def _bridge_contract(self):
        if self._bridge_module is None:
            spec = importlib.util.spec_from_file_location("ckrs_web_muse_bridge_contract", self.bridge_cli)
            if spec is None or spec.loader is None:
                raise WebMuseError("BRIDGE_CLI_MISSING", f"cannot load {self.bridge_cli}", 500)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self._bridge_module = module
        return self._bridge_module

    def _read_valid_policy(self) -> tuple[bytes, dict]:
        if not self.policy_path.is_file():
            raise WebMuseError("U1_POLICY_MISSING", f"missing policy: {self.policy_path}", 500)
        raw = self.policy_path.read_bytes()
        try:
            obj = json.loads(raw.decode("utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            raise WebMuseError("U1_POLICY_INVALID", str(exc), 500) from exc
        validated = self._bridge_contract().validate_policy(obj)
        return raw, validated

    def _task_policy_path(self, task_dir: Path) -> Path:
        return task_dir / "config" / "u1-policy.json"

    def _assert_policy_integrity(self, task_dir: Path, task: dict) -> Path:
        p = self._task_policy_path(task_dir)
        if not p.is_file():
            raise WebMuseError("TASK_POLICY_MISSING", "task-local u1-policy.json missing", 500)
        if sha256_file(p) != task.get("policy_file_sha256"):
            raise WebMuseError("TASK_POLICY_TAMPERED", "task-local policy digest mismatch", 409)
        return p

    def create_task(self, question: str, scope_id: str, authorized_hosts=None,
                    search_query: str | None = None, retries: int = 2) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise WebMuseError("QUESTION_REQUIRED", "question must be nonblank", 400)
        if not isinstance(scope_id, str) or not scope_id.strip():
            raise WebMuseError("SCOPE_ID_REQUIRED", "scope_id must be nonblank", 400)
        if isinstance(retries, bool) or not isinstance(retries, int) or not (0 <= retries <= 5):
            raise WebMuseError("RETRIES_INVALID", "retries must be an integer in [0,5]", 400)
        question = question.strip()
        scope_id = scope_id.strip()
        search_query = (search_query or question).strip() if isinstance(search_query or question, str) else ""
        if not search_query:
            search_query = question
        hosts = normalize_hosts(authorized_hosts)
        raw_policy, validated_policy = self._read_valid_policy()
        task_id = new_task_id()
        task_dir = self.tasks_dir / task_id
        while task_dir.exists():
            task_id = new_task_id()
            task_dir = self.tasks_dir / task_id
        task_dir.mkdir(parents=True, exist_ok=True)
        policy_out = self._task_policy_path(task_dir)
        atomic_write_bytes(policy_out, raw_policy)
        task = {
            "schema_version": 1,
            "kind": "WebMuseTask",
            "task_id": task_id,
            "created_at": utc_now(),
            "profile": PROFILE_ID,
            "profile_version": __version__,
            "core_version": CORE_VERSION,
            "formal_release": FORMAL_RELEASE,
            "release_class": RELEASE_CLASS,
            "question": question,
            "scope_id": scope_id,
            "authorized_hosts": hosts,
            "search_query": search_query,
            "retries": retries,
            "delivery_format": [
                "conclusion.md", "claim-grades-table.md",
                "coverage-ledger.json", "unresolved-gaps.md",
            ],
            "policy_file_sha256": sha256_bytes(raw_policy),
            "policy_canonical_sha256": canonical_sha256(validated_policy),
            "base_allowed_roots": validated_policy["allowed_roots"],
        }
        write_json_atomic(task_dir / "task.json", task)
        append_event(task_dir, "task_created",
                     question=question, scope_id=scope_id, authorized_hosts=hosts)
        scope = {
            "scope_id": scope_id,
            "authorized_sources": (
                [{"family": "web", "kind": "exact_host_allowlist", "hosts": hosts}]
                if hosts else []
            ),
            "authorized_hosts": hosts,
            "delivery_format": [
                "conclusion.md", "claim-grades-table.md",
                "coverage-ledger.json", "unresolved-gaps.md",
            ],
        }
        brief, raw = create_brief(self.ckrs_cli, task_dir, question, scope)
        self._save_raw(task_dir, "brief", raw)
        append_event(task_dir, "brief_created", status=brief.get("status"),
                     scope_status=(brief.get("scope") or {}).get("status"))
        return derive_state(task_dir, task)

    def list_tasks(self) -> list[dict]:
        items = []
        if not self.tasks_dir.is_dir():
            return items
        for p in sorted(self.tasks_dir.iterdir(), key=lambda x: x.name, reverse=True):
            if not p.is_dir() or not (p / "task.json").is_file():
                continue
            try:
                task = read_json(p / "task.json")
                st = derive_state(p, task)
                items.append({
                    "task_id": st["task_id"], "question": st["question"],
                    "created_at": st["created_at"], "current_state": st["current_state"],
                    "completed": st["completed"],
                    "research_status": (st.get("grading") or {}).get("research_status"),
                    "active_job": st.get("active_job"),
                })
            except Exception:  # noqa: BLE001
                continue
        return items

    def get_task(self, task_id: str) -> dict:
        task_dir, task = load_task(self.data_dir, task_id)
        return derive_state(task_dir, task)

    def _save_raw(self, base_dir: Path, label: str, raw: dict) -> None:
        raw_dir = Path(base_dir) / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        write_text_atomic(raw_dir / f"{label}.stdout.txt", raw.get("stdout", ""))
        write_text_atomic(raw_dir / f"{label}.stderr.txt", raw.get("stderr", ""))
        write_json_atomic(raw_dir / f"{label}.meta.json", {
            "exit_code": raw.get("exit_code"),
            "args": raw.get("args") or [],
            "recorded_at": utc_now(),
        })

    def _save_fetch_raw(self, fetch_dir: Path, raw: dict) -> None:
        write_text_atomic(fetch_dir / "bridge.stdout.txt", raw.get("stdout", ""))
        write_text_atomic(fetch_dir / "bridge.stderr.txt", raw.get("stderr", ""))
        write_json_atomic(fetch_dir / "bridge.meta.json", {
            "exit_code": raw.get("exit_code"),
            "args": raw.get("args") or [],
            "recorded_at": utc_now(),
        })

    # ---------- discovery ----------
    def discover(self, task_id: str) -> dict:
        return self._run_sync_job(task_id, "discover")

    def _discover_impl(self, task_dir: Path, task: dict) -> None:
        policy_path = self._assert_policy_integrity(task_dir, task)
        brief = read_json(task_dir / "brief.json") if (task_dir / "brief.json").is_file() else None
        if not isinstance(brief, dict) or brief.get("status") != "READY_FOR_RESEARCH":
            raise WebMuseError("BRIEF_NOT_READY", "CKRS brief is NEEDS_SCOPE; provide user-authorized hosts", 409)
        old_path = task_dir / "discovery.json"
        if old_path.is_file():
            try:
                old = read_json(old_path)
                if old.get("ok") and old.get("candidates"):
                    raise WebMuseError("DISCOVERY_ALREADY_COMPLETE", "discovery is already complete; create a new task to redo", 409)
            except WebMuseError:
                raise
            except Exception:  # noqa: BLE001
                pass
        body, raw = bridge_discover(task_dir, task["search_query"], policy_path,
                                    int(task.get("retries", 2)), self.bridge_cli)
        self._save_raw(task_dir, "discover", raw)
        if not body.get("ok"):
            status = str(body.get("status") or "FAILED")
            code = (
                status if status in ("DISCOVERY_EMPTY", "DISCOVERY_FAILED")
                else f"DISCOVERY_{status}"
            )
            append_event(
                task_dir, "discovery_failed", status=status,
                reason=body.get("reason"), http_status=body.get("http_status"),
                response_bytes=body.get("response_bytes"),
                response_sha256=body.get("response_sha256"),
                search_attempts=body.get("search_attempts") or [],
            )
            raise WebMuseError(
                code,
                f"{body.get('reason') or ''} {body.get('message') or ''}".strip(),
                422,
            )
        disc_path = task_dir / "discovery.json"
        if not disc_path.is_file():
            write_json_atomic(disc_path, body)
        disc = read_json(disc_path)
        if disc.get("kind") != "BridgeDiscoveryReceipt":
            raise WebMuseError("DISCOVERY_RECEIPT_INVALID", "bridge discovery.json invalid", 502)
        if not disc.get("candidates"):
            raise WebMuseError("DISCOVERY_NO_CANDIDATES", "bridge discover returned no candidates", 422)
        append_event(task_dir, "discovery_completed",
                     candidates=len(disc.get("candidates") or []),
                     attempts=disc.get("attempts"), retry_count=disc.get("retry_count"))

    # ---------- approvals ----------
    def approve(self, task_id: str, candidate_ids=None, urls=None, hosts=None,
                actor: str = "user", user_confirmed: bool = False) -> dict:
        if actor not in ("user", "agent"):
            raise WebMuseError("ACTOR_INVALID", "actor must be user or agent", 400)
        if isinstance(candidate_ids, str):
            candidate_ids = [candidate_ids]
        if isinstance(urls, str):
            urls = [urls]
        if isinstance(hosts, str):
            hosts = [hosts]
        candidate_ids = list(candidate_ids or [])
        urls = list(urls or [])
        hosts = list(hosts or [])
        if not (candidate_ids or urls or hosts):
            raise WebMuseError("APPROVAL_TARGET_REQUIRED", "select candidate_ids, urls, or hosts", 400)
        with self._lock_for(task_id):
            task_dir, task = load_task(self.data_dir, task_id)
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running for this task", 409)
            self._assert_policy_integrity(task_dir, task)
            discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else None
            discovery_status = str((discovery or {}).get("status") or "NOT_RUN")
            discovery_ok = (
                isinstance(discovery, dict)
                and bool(discovery.get("ok"))
                and bool(discovery.get("candidates"))
            )
            ledger_path = task_dir / "approvals.json"
            if ledger_path.is_file():
                ledger = read_json(ledger_path)
            else:
                ledger = {
                    "schema_version": 1, "kind": "WebMuseApprovalLedger",
                    "task_id": task_id, "created_at": utc_now(), "updated_at": utc_now(),
                    "authorized_hosts": task.get("authorized_hosts") or [],
                    "records": [], "host_approvals": {},
                    "candidate_approvals": [], "pending_hosts": [],
                    "operator_seeded_urls": [], "discovery_status": None,
                }
            ledger.setdefault("records", [])
            ledger.setdefault("host_approvals", {})
            ledger.setdefault("candidate_approvals", [])
            ledger.setdefault("pending_hosts", [])
            ledger.setdefault("operator_seeded_urls", [])
            candidates = (discovery or {}).get("candidates") or []
            cand_by_id = {c.get("candidate_id"): c for c in candidates if isinstance(c, dict)}
            cand_by_url = {c.get("url"): c for c in candidates if isinstance(c, dict)}
            targets: list[dict] = []
            for cid in candidate_ids:
                c = cand_by_id.get(cid)
                if not c:
                    raise WebMuseError("CANDIDATE_NOT_FOUND", str(cid), 404)
                targets.append({
                    "host": c["host"], "url": c["url"],
                    "candidate_id": c["candidate_id"],
                    "source": "discovery_candidate",
                })
            for url in urls:
                c = cand_by_url.get(url)
                if c:
                    targets.append({
                        "host": c["host"], "url": c["url"],
                        "candidate_id": c["candidate_id"],
                        "source": "discovery_candidate",
                    })
                    continue
                if discovery_ok:
                    raise WebMuseError("CANDIDATE_NOT_FOUND", str(url), 404)
                seed = _seed_target(url)
                targets.append({
                    "host": seed["host"], "url": seed["url"],
                    "candidate_id": None, "source": "operator_seeded",
                })
            pending_by_host = {
                p.get("host"): p for p in ledger["pending_hosts"]
                if isinstance(p, dict) and p.get("status") == "PENDING"
            }
            for raw_host in hosts:
                host = normalize_host(raw_host)
                if host in pending_by_host:
                    pending = pending_by_host[host]
                    if pending.get("kind") in ("CANDIDATE_APPROVAL", "OPERATOR_SEED_APPROVAL"):
                        targets.append({
                            "host": host, "url": pending.get("url"),
                            "candidate_id": pending.get("candidate_id"),
                            "source": pending.get("source") or (
                                "operator_seeded"
                                if pending.get("kind") == "OPERATOR_SEED_APPROVAL"
                                else "discovery_candidate"
                            ),
                        })
                    else:
                        targets.append({
                            "host": host, "url": None, "candidate_id": None,
                            "source": "host_approval",
                        })
                else:
                    matching = [c for c in candidates if c.get("host") == host]
                    if matching:
                        for c in matching:
                            targets.append({
                                "host": host, "url": c["url"],
                                "candidate_id": c["candidate_id"],
                                "source": "discovery_candidate",
                            })
                    else:
                        raise WebMuseError("HOST_NOT_IN_DISCOVERY", host, 404)
            authorized = set(task.get("authorized_hosts") or [])
            # dedupe targets preserving order
            seen_targets = set()
            unique_targets = []
            for t in targets:
                key = (t["host"], t.get("url"), t.get("candidate_id"))
                if key not in seen_targets:
                    seen_targets.add(key)
                    unique_targets.append(t)

            def next_pending_id() -> str:
                return f"pend-{len(ledger['pending_hosts']) + 1:03d}"

            def next_seed_id() -> str:
                used = sum(
                    1 for c in ledger["candidate_approvals"]
                    if isinstance(c, dict) and str(c.get("candidate_id") or "").startswith("seed-")
                )
                return f"seed-{used + 1:03d}"

            def add_pending(host: str, url: str | None, candidate_id: str | None,
                            reason: str, requested_by: str,
                            kind: str = "CANDIDATE_APPROVAL",
                            source: str = "discovery_candidate") -> dict:
                for p in ledger["pending_hosts"]:
                    if (isinstance(p, dict) and p.get("status") == "PENDING"
                            and p.get("host") == host):
                        if url and not p.get("url"):
                            p["url"] = url
                            p["source"] = source
                        return p
                p = {
                    "pending_id": next_pending_id(), "host": host, "url": url,
                    "original_url": url, "candidate_id": candidate_id,
                    "kind": kind, "source": source,
                    "operator_seeded": source == "operator_seeded",
                    "reason": reason, "requested_at": utc_now(),
                    "requested_by": requested_by, "status": "PENDING",
                }
                ledger["pending_hosts"].append(p)
                return p

            for t in unique_targets:
                host = normalize_host(t["host"])
                within = host in authorized
                target_source = t.get("source") or "discovery_candidate"
                pending_kind = (
                    "OPERATOR_SEED_APPROVAL" if target_source == "operator_seeded"
                    else "CANDIDATE_APPROVAL" if t.get("url") and t.get("candidate_id")
                    else "HOST_APPROVAL"
                )
                if actor == "agent" and not within:
                    add_pending(host, t.get("url"), t.get("candidate_id"),
                                "OUT_OF_TASK_SCOPE_AGENT_MUST_ASK_USER", "agent",
                                kind=pending_kind, source=target_source)
                    ledger["records"].append({
                        "approval_id": None, "host": host, "actor": "agent",
                        "decision": "PENDING_USER", "within_task_scope": False,
                        "basis": "AGENT_CANNOT_APPROVE_OUTSIDE_USER_TASK_SCOPE",
                        "user_confirmed": False, "recorded_at": utc_now(),
                        "url": t.get("url"), "candidate_id": t.get("candidate_id"),
                        "source": target_source,
                        "operator_seeded": target_source == "operator_seeded",
                    })
                    continue
                if actor == "user" and not within and not user_confirmed:
                    add_pending(host, t.get("url"), t.get("candidate_id"),
                                "USER_CONFIRMATION_REQUIRED", "user",
                                kind=pending_kind, source=target_source)
                    ledger["records"].append({
                        "approval_id": None, "host": host, "actor": "user",
                        "decision": "PENDING_USER", "within_task_scope": False,
                        "basis": "EXPLICIT_USER_CONFIRMATION_REQUIRED_OUTSIDE_SCOPE",
                        "user_confirmed": False, "recorded_at": utc_now(),
                        "url": t.get("url"), "candidate_id": t.get("candidate_id"),
                        "source": target_source,
                        "operator_seeded": target_source == "operator_seeded",
                    })
                    continue
                if host not in ledger["host_approvals"]:
                    approval_id = f"apr-{len(ledger['records']) + 1:03d}"
                    if actor == "agent" and within:
                        basis = "WITHIN_USER_TASK_SCOPE_AUTO_APPROVED"
                    elif actor == "user" and within:
                        basis = "USER_EXPLICIT_APPROVAL_WITHIN_TASK_SCOPE"
                    else:
                        basis = "USER_EXPLICIT_OVERRIDE_OUTSIDE_INITIAL_SCOPE"
                    rec = {
                        "approval_id": approval_id, "host": host, "actor": actor,
                        "decision": "APPROVED", "within_task_scope": bool(within),
                        "basis": basis, "user_confirmed": bool(user_confirmed),
                        "recorded_at": utc_now(), "candidate_ids": [], "urls": [],
                        "sources": [], "operator_seeded": False,
                    }
                    ledger["records"].append(rec)
                    ledger["host_approvals"][host] = approval_id
                else:
                    approval_id = ledger["host_approvals"][host]
                    rec = next((r for r in ledger["records"] if r.get("approval_id") == approval_id), None)
                if rec is not None:
                    if t.get("candidate_id") and t["candidate_id"] not in rec["candidate_ids"]:
                        rec["candidate_ids"].append(t["candidate_id"])
                    if t.get("url") and t["url"] not in rec["urls"]:
                        rec["urls"].append(t["url"])
                    sources = rec.setdefault("sources", [])
                    if target_source not in sources:
                        sources.append(target_source)
                    if target_source == "operator_seeded":
                        rec["operator_seeded"] = True
                if t.get("url"):
                    candidate_id = t.get("candidate_id") or next_seed_id()
                    if not any(c.get("url") == t["url"] and c.get("host") == host
                               for c in ledger["candidate_approvals"]):
                        ledger["candidate_approvals"].append({
                            "candidate_id": candidate_id, "url": t["url"],
                            "host": host, "approval_id": approval_id,
                            "source": target_source,
                            "operator_seeded": target_source == "operator_seeded",
                            "discovery_status": discovery_status,
                            "approved_at": utc_now(),
                        })
                for p in ledger["pending_hosts"]:
                    if isinstance(p, dict) and p.get("status") == "PENDING" and p.get("host") == host:
                        p["status"] = "RESOLVED"
                        p["resolution"] = "APPROVED"
                        p["resolved_at"] = utc_now()
                        p["resolved_by"] = actor
            ledger["operator_seeded_urls"] = _seed_urls(ledger)
            ledger["discovery_status"] = "HIT" if discovery_ok else discovery_status
            ledger["discovery_ok"] = discovery_ok
            ledger["updated_at"] = utc_now()
            write_json_atomic(ledger_path, ledger)
            append_event(task_dir, "approval_updated", actor=actor,
                         selected=len(unique_targets),
                         approved_hosts=sorted(ledger["host_approvals"].keys()),
                         operator_seeded_urls=ledger["operator_seeded_urls"],
                         open_pending=sum(1 for p in ledger["pending_hosts"]
                                          if isinstance(p, dict) and p.get("status") == "PENDING"))
            return derive_state(task_dir, task)

    def reject_pending(self, task_id: str, pending_id: str) -> dict:
        with self._lock_for(task_id):
            task_dir, task = load_task(self.data_dir, task_id)
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running for this task", 409)
            ledger_path = task_dir / "approvals.json"
            if not ledger_path.is_file():
                raise WebMuseError("APPROVALS_MISSING", "no approval ledger", 404)
            ledger = read_json(ledger_path)
            target = None
            for p in ledger.get("pending_hosts") or []:
                if isinstance(p, dict) and p.get("pending_id") == pending_id and p.get("status") == "PENDING":
                    target = p
                    break
            if target is None:
                raise WebMuseError("PENDING_NOT_FOUND", str(pending_id), 404)
            target["status"] = "REJECTED"
            target["resolution"] = "REJECTED"
            target["resolved_at"] = utc_now()
            ledger.setdefault("records", []).append({
                "approval_id": None, "host": target.get("host"), "actor": "user",
                "decision": "REJECTED", "within_task_scope": False,
                "basis": "USER_REJECTED_OUT_OF_SCOPE_HOST", "user_confirmed": True,
                "recorded_at": utc_now(), "pending_id": pending_id,
            })
            ledger["updated_at"] = utc_now()
            write_json_atomic(ledger_path, ledger)
            # Mark the fetch record that requested this approval as terminal SKIPPED.
            fetch_id = target.get("fetch_id")
            if fetch_id:
                rp = task_dir / "fetches" / str(fetch_id) / "record.json"
                if rp.is_file():
                    rec = read_json(rp)
                    if rec.get("status") == "APPROVAL_REQUIRED":
                        rec["status"] = "SKIPPED"
                        rec["reason"] = "APPROVAL_REJECTED_BY_USER"
                        rec["rejected_at"] = utc_now()
                        write_json_atomic(rp, rec)
            append_event(task_dir, "pending_rejected", pending_id=pending_id,
                         host=target.get("host"))
            return derive_state(task_dir, task)

    # ---------- fetch ----------
    def fetch(self, task_id: str) -> dict:
        return self._run_sync_job(task_id, "fetch")

    def _next_fetch_id(self, task_dir: Path) -> str:
        nums = []
        fd = task_dir / "fetches"
        if fd.is_dir():
            for p in fd.iterdir():
                m = re.fullmatch(r"fetch-(\d+)", p.name)
                if m:
                    nums.append(int(m.group(1)))
        return f"fetch-{max(nums, default=0) + 1:03d}"

    def _fetch_impl(self, task_dir: Path, task: dict) -> None:
        policy_path = self._assert_policy_integrity(task_dir, task)
        brief = read_json(task_dir / "brief.json") if (task_dir / "brief.json").is_file() else None
        if not isinstance(brief, dict) or brief.get("status") != "READY_FOR_RESEARCH":
            raise WebMuseError("BRIEF_NOT_READY", "CKRS brief is not ready", 409)
        approvals = read_json(task_dir / "approvals.json") if (task_dir / "approvals.json").is_file() else {}
        discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else None
        seed_urls = _seed_urls(approvals)
        discovery_ok = (
            isinstance(discovery, dict)
            and bool(discovery.get("ok"))
            and bool(discovery.get("candidates"))
        )
        if not (discovery_ok or seed_urls):
            raise WebMuseError(
                "DISCOVERY_REQUIRED",
                "successful discovery or an approved operator seed URL is required before fetch",
                409,
            )
        open_pending = [p for p in approvals.get("pending_hosts") or []
                        if isinstance(p, dict) and p.get("status") == "PENDING"]
        if open_pending:
            raise WebMuseError("PENDING_APPROVALS", "approve or reject pending hosts before fetching", 409)
        host_approvals = approvals.get("host_approvals") or {}
        approved_urls = sorted({
            c.get("url") for c in approvals.get("candidate_approvals") or []
            if isinstance(c, dict) and c.get("url") and c.get("host") in host_approvals
        })
        if not approved_urls:
            raise WebMuseError("NO_APPROVED_URLS", "no candidate URLs have been approved", 409)
        terminal_urls = {r.get("original_url") for r in terminal_fetch_records(task_dir)}
        to_fetch = [u for u in approved_urls if u not in terminal_urls]
        if not to_fetch:
            return
        candidates_by_url = {c.get("url"): c for c in (discovery or {}).get("candidates") or []
                             if isinstance(c, dict)}
        approved_hosts = sorted(host_approvals.keys())
        for url in to_fetch:
            fetch_id = self._next_fetch_id(task_dir)
            fetch_dir = task_dir / "fetches" / fetch_id
            fetch_dir.mkdir(parents=True, exist_ok=True)
            candidate = candidates_by_url.get(url) or {}
            operator_seeded = url in seed_urls
            approval_source = "operator_seeded" if operator_seeded else "discovery_candidate"
            body, raw, _snapshot_dir = bridge_fetch(
                task_dir, fetch_id, url, policy_path, approved_hosts,
                int(task.get("retries", 2)), self.bridge_cli,
                source=approval_source,
            )
            self._save_fetch_raw(fetch_dir, raw)
            host = candidate.get("host") or normalize_host(urlsplit(url).hostname or "")
            record = {
                "schema_version": 1, "kind": "WebMuseFetchRecord",
                "task_id": task["task_id"], "fetch_id": fetch_id,
                "candidate_id": candidate.get("candidate_id"),
                "source": approval_source,
                "operator_seeded": operator_seeded,
                "discovery_status": (discovery or {}).get("status") or "NOT_RUN",
                "original_url": url, "url": url, "host": host,
                "attempted_at": utc_now(), "approved_hosts": approved_hosts,
                "status": body.get("status"), "ok": bool(body.get("ok")),
                "http_status": body.get("http_status"), "reason": body.get("reason"),
                "message": body.get("message"), "attempts": body.get("attempts"),
                "retry_count": body.get("retry_count"),
                "coverage_label": body.get("coverage_label"),
                "bridge": body.get("bridge"),
                "redirects": body.get("redirects"), "redirect_chain": body.get("redirect_chain"),
                "proxy_credentials_used": body.get("proxy_credentials_used"),
                "credentials_sent_to_origin": body.get("credentials_sent_to_origin"),
            }
            status = body.get("status")
            if status in ("HIT", "PARTIAL"):
                snapshot_file = body.get("snapshot_file")
                receipt_file = body.get("receipt_file")
                snapshot_dir = task_dir / "snapshots" / fetch_id
                if not snapshot_file or not receipt_file:
                    raise WebMuseError("BRIDGE_RECEIPT_INCOMPLETE", "snapshot/receipt file missing", 502)
                snap_path = (snapshot_dir / str(snapshot_file)).resolve()
                rcpt_path = (snapshot_dir / str(receipt_file)).resolve()
                try:
                    snap_path.relative_to(snapshot_dir.resolve())
                    rcpt_path.relative_to(snapshot_dir.resolve())
                except ValueError as exc:
                    raise WebMuseError("BRIDGE_PATH_UNSAFE", "snapshot path escaped", 502) from exc
                if not snap_path.is_file() or not rcpt_path.is_file():
                    raise WebMuseError("BRIDGE_FILES_MISSING", "snapshot or receipt not found", 502)
                receipt = read_json(rcpt_path)
                snap_sha = sha256_file(snap_path)
                if (receipt.get("kind") != "BridgeFetchReceipt"
                        or receipt.get("snapshot_sha256") != snap_sha
                        or body.get("snapshot_sha256") != snap_sha
                        or receipt.get("snapshot_file") != snapshot_file
                        or receipt.get("coverage_label") != BRIDGE_RETRIEVAL_LABEL
                        or receipt.get("approval_source") != approval_source):
                    raise WebMuseError("BRIDGE_RECEIPT_MISMATCH", "snapshot digest or label mismatch", 502)
                if sorted(set(receipt.get("extra_hosts_approved") or [])) != approved_hosts:
                    raise WebMuseError("BRIDGE_APPROVAL_RECORD_MISMATCH", "extra_hosts_approved mismatch", 502)
                record.update({
                    "snapshot_rel": f"snapshots/{fetch_id}/{snapshot_file}",
                    "receipt_rel": f"snapshots/{fetch_id}/{receipt_file}",
                    "snapshot_sha256": snap_sha,
                    "receipt_sha256": sha256_file(rcpt_path),
                    "snapshot_bytes": snap_path.stat().st_size,
                    "bytes": receipt.get("bytes"),
                    "truncated": bool(receipt.get("truncated") or status == "PARTIAL"),
                    "content_type": receipt.get("content_type"),
                    "retrieved_at": receipt.get("retrieved_at"),
                    "receipt_validated": True,
                })
            elif status == "APPROVAL_REQUIRED":
                req_host_raw = body.get("approval_required_host") or body.get("host")
                if not req_host_raw:
                    raise WebMuseError("BRIDGE_APPROVAL_TARGET_MISSING", "approval host missing", 502)
                req_host = normalize_host(req_host_raw)
                pending = next((p for p in approvals.get("pending_hosts") or []
                                if isinstance(p, dict) and p.get("status") == "PENDING"
                                and p.get("host") == req_host), None)
                if pending is None:
                    pending = {
                        "pending_id": f"pend-{len(approvals.get('pending_hosts') or []) + 1:03d}",
                        "host": req_host,
                        "url": body.get("approval_required_url") or url,
                        "original_url": url,
                        "blocked_url": body.get("approval_required_url"),
                        "candidate_id": candidate.get("candidate_id"),
                        "kind": "REDIRECT_APPROVAL" if (
                            body.get("requested_from") or body.get("redirect_chain")
                        ) else "DIRECT_HOST_APPROVAL",
                        "fetch_id": fetch_id,
                        "reason": body.get("reason") or "HOST_NOT_APPROVED",
                        "requested_from": body.get("requested_from"),
                        "redirect_chain": body.get("redirect_chain") or [],
                        "requested_at": utc_now(), "requested_by": "bridge_fetch",
                        "status": "PENDING",
                    }
                    approvals.setdefault("pending_hosts", []).append(pending)
                    approvals["updated_at"] = utc_now()
                    write_json_atomic(task_dir / "approvals.json", approvals)
                record.update({
                    "pending_id": pending.get("pending_id"),
                    "approval_required_host": req_host,
                    "approval_required_url": body.get("approval_required_url") or url,
                    "requested_from": body.get("requested_from"),
                    "redirect_chain": body.get("redirect_chain") or [],
                })
            write_json_atomic(fetch_dir / "record.json", record)
            append_event(task_dir, "fetch_recorded", fetch_id=fetch_id, url=url,
                         status=status, host=host)
            if status == "APPROVAL_REQUIRED":
                break

    # ---------- Muse synthesis + CKRS grading + deliverables ----------
    def synthesize(self, task_id: str, synthesis: dict) -> dict:
        return self._run_sync_job(task_id, "synthesize", synthesis)

    def _resolve_citation(self, task_dir: Path, claim_id: str, cit: dict,
                          role: str, records_by_id: dict, records_by_url: dict,
                          cache: dict, source_map: dict) -> tuple[tuple, dict]:
        if not isinstance(cit, dict):
            raise WebMuseError("SYNTHESIS_CITATION_INVALID", f"{claim_id}/{role}: citation must be object", 422)
        rec = None
        if cit.get("fetch_id"):
            rec = records_by_id.get(str(cit["fetch_id"]))
            if rec is None:
                raise WebMuseError("SYNTHESIS_FETCH_NOT_FOUND", f"{claim_id}/{role}: {cit['fetch_id']}", 422)
        elif cit.get("url"):
            matches = records_by_url.get(str(cit["url"])) or []
            if len(matches) != 1:
                raise WebMuseError("SYNTHESIS_FETCH_NOT_UNIQUE", f"{claim_id}/{role}: {cit['url']}", 422)
            rec = matches[0]
        else:
            raise WebMuseError("SYNTHESIS_FETCH_REQUIRED", f"{claim_id}/{role}: fetch_id or url required", 422)
        if rec.get("status") not in ("HIT", "PARTIAL") or not rec.get("snapshot_rel"):
            raise WebMuseError("SYNTHESIS_FETCH_NO_SNAPSHOT", f"{claim_id}/{role}: {rec.get('fetch_id')}", 422)
        fetch_id = rec["fetch_id"]
        snap_rel = rec["snapshot_rel"]
        if fetch_id not in cache:
            snap_path = (task_dir / snap_rel).resolve()
            try:
                snap_path.relative_to(task_dir.resolve())
            except ValueError as exc:
                raise WebMuseError("SNAPSHOT_PATH_UNSAFE", snap_rel, 500) from exc
            if not snap_path.is_file():
                raise WebMuseError("SNAPSHOT_MISSING", snap_rel, 500)
            data = snap_path.read_bytes()
            digest = sha256_bytes(data)
            if digest != rec.get("snapshot_sha256"):
                raise WebMuseError("SNAPSHOT_DIGEST_MISMATCH", f"{fetch_id}: {snap_rel}", 409)
            lines = data.decode("utf-8-sig", errors="replace").splitlines()
            cache[fetch_id] = {"data": data, "digest": digest, "lines": lines, "snap_rel": snap_rel}
        snap = cache[fetch_id]
        line_no = cit.get("line")
        if isinstance(line_no, bool) or not isinstance(line_no, int) or line_no < 1:
            raise WebMuseError("SYNTHESIS_LINE_INVALID", f"{claim_id}/{role}: line={line_no!r}", 422)
        if line_no > len(snap["lines"]):
            raise WebMuseError("SYNTHESIS_LINE_OUT_OF_RANGE", f"{claim_id}/{role}: {line_no}", 422)
        line_text = snap["lines"][line_no - 1]
        excerpt = cit.get("excerpt")
        if not isinstance(excerpt, str) or not excerpt.strip():
            raise WebMuseError("SYNTHESIS_EXCERPT_REQUIRED", f"{claim_id}/{role}: excerpt required", 422)
        if excerpt.strip() not in line_text:
            raise WebMuseError("SYNTHESIS_LOCATOR_EXCERPT_MISMATCH",
                               f"{claim_id}/{role}: excerpt not on {snap['snap_rel']}:{line_no}", 422)
        authority = cit.get("authority") if isinstance(cit.get("authority"), str) and cit.get("authority").strip() else "unknown"
        freshness = cit.get("freshness") if isinstance(cit.get("freshness"), str) and cit.get("freshness").strip() else "unknown"
        key = (fetch_id, line_no, excerpt.strip())
        if key not in source_map:
            host = normalize_host(rec["host"])
            source_map[key] = {
                "fetch_id": fetch_id,
                "snapshot_rel": snap["snap_rel"],
                "receipt_rel": rec.get("receipt_rel"),
                "receipt_sha256": rec.get("receipt_sha256"),
                "snapshot_sha256": snap["digest"],
                "line": line_no,
                "excerpt": excerpt.strip(),
                "host": host,
                "origin_group": origin_group(host),
                "authority": authority,
                "freshness": freshness,
                "truncated": bool(rec.get("truncated")),
                "retrieved_at": rec.get("retrieved_at"),
                "url": rec.get("original_url"),
                "locator": file_locator(snap["snap_rel"], line_no),
            }
        return key, source_map[key]

    def _synthesize_impl(self, task_dir: Path, task: dict, synthesis: dict) -> None:
        if not isinstance(synthesis, dict):
            raise WebMuseError("SYNTHESIS_INVALID", "synthesis must be a JSON object", 422)
        conclusion_md = synthesis.get("conclusion_md")
        if not isinstance(conclusion_md, str) or not conclusion_md.strip():
            raise WebMuseError("SYNTHESIS_CONCLUSION_REQUIRED", "conclusion_md must be nonblank", 422)
        claims_in = synthesis.get("claims", [])
        if not isinstance(claims_in, list):
            raise WebMuseError("SYNTHESIS_CLAIMS_INVALID", "claims must be a list", 422)
        gaps_in = synthesis.get("unresolved_gaps", [])
        if not isinstance(gaps_in, list) or not all(isinstance(x, str) for x in gaps_in):
            raise WebMuseError("SYNTHESIS_GAPS_INVALID", "unresolved_gaps must be a list of strings", 422)
        approvals = read_json(task_dir / "approvals.json") if (task_dir / "approvals.json").is_file() else {}
        if any(isinstance(p, dict) and p.get("status") == "PENDING" for p in approvals.get("pending_hosts") or []):
            raise WebMuseError("PENDING_APPROVALS", "resolve pending approvals before grading", 409)
        host_approvals = approvals.get("host_approvals") or {}
        approved_urls = sorted({
            c.get("url") for c in approvals.get("candidate_approvals") or []
            if isinstance(c, dict) and c.get("url") and c.get("host") in host_approvals
        })
        if not approved_urls:
            raise WebMuseError("NO_APPROVED_URLS", "no approved URLs", 409)
        records = terminal_fetch_records(task_dir)
        terminal_urls = {r.get("original_url") for r in records}
        if any(u not in terminal_urls for u in approved_urls):
            raise WebMuseError("FETCH_NOT_COMPLETE", "all approved URLs need a terminal fetch record before grading", 409)
        # One latest terminal record per original URL for evidence use.
        latest_by_url = {}
        for rec in sorted(records, key=lambda x: str(x.get("fetch_id"))):
            latest_by_url[rec.get("original_url")] = rec
        evidence_records = sorted(latest_by_url.values(), key=lambda x: str(x.get("fetch_id")))
        records_by_id = {r["fetch_id"]: r for r in evidence_records}
        records_by_url = {}
        for rec in evidence_records:
            records_by_url.setdefault(rec.get("original_url"), []).append(rec)

        # Persist the exact Muse synthesis input used for this grading run.
        write_json_atomic(task_dir / "synthesis.json", synthesis)
        grading_dir = task_dir / "grading"
        grading_dir.mkdir(parents=True, exist_ok=True)
        (grading_dir / "challenges").mkdir(parents=True, exist_ok=True)
        (grading_dir / "coverage-probes").mkdir(parents=True, exist_ok=True)
        cache: dict = {}
        source_map: dict = {}
        raw_claims = []
        seen_claim_ids = set()
        for idx, claim in enumerate(claims_in):
            if not isinstance(claim, dict):
                raise WebMuseError("SYNTHESIS_CLAIM_INVALID", f"claim #{idx} must be object", 422)
            cid = claim.get("claim_id")
            if not isinstance(cid, str) or not cid.strip():
                raise WebMuseError("SYNTHESIS_CLAIM_ID_REQUIRED", f"claim #{idx} needs claim_id", 422)
            cid = cid.strip()
            if cid in seen_claim_ids:
                raise WebMuseError("SYNTHESIS_CLAIM_ID_DUPLICATE", cid, 422)
            seen_claim_ids.add(cid)
            text = claim.get("text")
            if not isinstance(text, str) or not text.strip():
                raise WebMuseError("SYNTHESIS_CLAIM_TEXT_REQUIRED", cid, 422)
            material = bool(claim.get("material", True))
            negative = bool(claim.get("negative", False))
            support = claim.get("support", claim.get("evidence", []))
            contrary = claim.get("contrary", [])
            if not isinstance(support, list) or not isinstance(contrary, list):
                raise WebMuseError("SYNTHESIS_CITATIONS_INVALID", f"{cid}: support/contrary must be lists", 422)
            support_keys = []
            for cit in support:
                key, _src = self._resolve_citation(
                    task_dir, cid, cit, "support", records_by_id, records_by_url,
                    cache, source_map)
                if key not in support_keys:
                    support_keys.append(key)
            contrary_keys = []
            for cit in contrary:
                key, _src = self._resolve_citation(
                    task_dir, cid, cit, "contrary", records_by_id, records_by_url,
                    cache, source_map)
                if key not in contrary_keys:
                    contrary_keys.append(key)
            challenge_query = claim.get("challenge_query")
            if not challenge_query and isinstance(claim.get("challenge"), dict):
                challenge_query = claim["challenge"].get("query")
            if not isinstance(challenge_query, str) or not challenge_query.strip():
                challenge_query = cid
            raw_claims.append({
                "claim_id": cid, "text": text.strip(), "material": material,
                "negative": negative, "support_keys": support_keys,
                "contrary_keys": contrary_keys,
                "contrary_disposition": str(claim.get("contrary_disposition") or "UNRESOLVED"),
                "challenge_query": challenge_query.strip(),
                "quantitative": bool(claim.get("quantitative", False)),
            })
        # Assign stable source IDs in first-appearance order.
        sources_enriched = []
        key_to_sid = {}
        for n, (key, src) in enumerate(source_map.items(), start=1):
            sid = f"s-{n:03d}"
            key_to_sid[key] = sid
            entry = {"source_id": sid, **src}
            sources_enriched.append(entry)
        source_records = [
            {
                "source_id": s["source_id"],
                "origin_key": s["origin_group"],
                "independence_group": s["origin_group"],
                "authority": s["authority"],
                "freshness": s["freshness"],
                "locator": s["locator"],
                "excerpt": s["excerpt"],
                "digest": s["snapshot_sha256"],
                "truncated": s["truncated"],
                "retrieved_at": s.get("retrieved_at") or utc_now(),
            }
            for s in sources_enriched
        ]
        case_claims = []
        for idx, c in enumerate(raw_claims, start=1):
            q = c["challenge_query"]
            matched = [s for s in sources_enriched if q.casefold() in str(s["excerpt"]).casefold()]
            challenge_receipt = {
                "schema_version": 1, "kind": "ChallengeQueryReceipt",
                "query": q, "query_sha256": sha256_bytes(q.encode("utf-8")),
                "executed_at": utc_now(), "query_exit": 0,
                "execution_basis": "LOCAL_SOURCE_SCAN_WEB_MUSE",
                "searched_source_hashes": sorted(
                    sha256_bytes(str(s["excerpt"]).encode("utf-8")) for s in sources_enriched
                ),
                "matched_source_ids": [s["source_id"] for s in matched],
                "matched_locators": [s["locator"] for s in matched],
                "counterexamples": [
                    {"source_id": s["source_id"], "locator": s["locator"], "excerpt": s["excerpt"]}
                    for s in matched
                ],
            }
            cr_path = grading_dir / "challenges" / f"challenge-{idx:03d}.json"
            write_json_atomic(cr_path, challenge_receipt)
            cr_sha = sha256_file(cr_path)
            case_claims.append({
                "claim_id": c["claim_id"], "text": c["text"],
                "material": c["material"], "negative": c["negative"],
                "support_refs": [key_to_sid[k] for k in c["support_keys"]],
                "contrary_refs": [key_to_sid[k] for k in c["contrary_keys"]],
                "contrary_disposition": c["contrary_disposition"],
                "challenge": {
                    "query": q,
                    "receipt_path": str(cr_path.resolve()),
                    "receipt_sha256": cr_sha,
                    "execution_basis": "LOCAL_SOURCE_SCAN_WEB_MUSE",
                },
            })
        # Build web coverage channels from real bridge fetch records.
        coverage_channels = []
        for rec in evidence_records:
            fid = rec["fetch_id"]
            status = rec.get("status")
            base_channel = {
                "family": "web", "source_id": f"bridge:{fid}", "attempted": True,
                "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
                "bridge_fetch_id": fid,
                "receipt_ref": f"file:{rec.get('receipt_rel')}" if rec.get("receipt_rel") else None,
                "snapshot_sha256": rec.get("snapshot_sha256"),
            }
            if status in ("HIT", "PARTIAL"):
                snap_path = task_dir / rec["snapshot_rel"]
                data = snap_path.read_bytes()
                if sha256_bytes(data) != rec.get("snapshot_sha256"):
                    raise WebMuseError("SNAPSHOT_DIGEST_MISMATCH", rec["snapshot_rel"], 409)
                lines = data.decode("utf-8-sig", errors="replace").splitlines()
                if status == "PARTIAL":
                    coverage_channels.append({
                        **base_channel, "outcome": "PARTIAL", "count": 1,
                        "reason": "MAX_RESPONSE_BYTES_EXCEEDED",
                    })
                    continue
                probe_line = None
                linked = [s for s in sources_enriched if s.get("fetch_id") == fid]
                if linked:
                    probe_line = linked[0]["line"]
                else:
                    for li, line_text in enumerate(lines[1:], start=2):
                        if pick_probe_query(line_text):
                            probe_line = li
                            break
                if not probe_line or probe_line > len(lines):
                    probe_line = 1
                line_text = lines[probe_line - 1]
                probe = pick_probe_query(line_text)
                if not probe or probe.casefold() not in line_text.casefold():
                    # Deterministic fallback: full line is itself present on the line.
                    probe = line_text.strip()
                if not probe:
                    coverage_channels.append({
                        **base_channel, "outcome": "ERROR", "count": 0,
                        "reason": "COVERAGE_PROBE_EMPTY",
                    })
                    continue
                probe_rel = f"grading/coverage-probes/{fid}.json"
                probe_ledger = {
                    "schema_version": 1, "kind": "QueryLedger",
                    "created_at": utc_now(), "query": probe,
                    "coverage": [{
                        "family": "web", "outcome": "HIT", "count": 1,
                        "coverage_label": BRIDGE_RETRIEVAL_LABEL,
                    }],
                    "bridge_fetch_id": fid, "search_query": task.get("search_query"),
                    "snapshot_rel": rec["snapshot_rel"],
                    "snapshot_sha256": rec.get("snapshot_sha256"),
                    "probe_line": probe_line,
                    "execution_basis": "WEB_MUSE_BRIDGE_SNAPSHOT_PROBE",
                }
                write_json_atomic(task_dir / probe_rel, probe_ledger)
                coverage_channels.append({
                    **base_channel, "outcome": "HIT", "count": 1,
                    "query": probe,
                    "locators": [file_locator(rec["snapshot_rel"], probe_line)],
                    "raw_ref": f"file:{probe_rel}",
                    "coverage_probe_basis": "WEB_MUSE_BRIDGE_SNAPSHOT_PROBE",
                })
            else:
                outcome = "SKIPPED" if status == "SKIPPED" else "ERROR"
                coverage_channels.append({
                    **base_channel, "outcome": outcome, "count": 0,
                    "reason": rec.get("reason") or status,
                })
        evidence_case = {
            "schema_version": 1, "kind": "EvidenceCase",
            "scope_id": task["scope_id"], "query": task["search_query"],
            "profile": PROFILE_ID, "task_id": task["task_id"],
            "sources": source_records, "claims": case_claims,
            "coverage": coverage_channels, "findings": [],
        }
        case_path = grading_dir / "evidence-case.json"
        write_json_atomic(case_path, evidence_case)
        result, raw = evidence_verify(self.ckrs_cli, task_dir, case_path, grading_dir)
        self._save_raw(task_dir, "evidence-verify", raw)
        coverage_rec = result.get("tri_source_coverage_receipt") or {}
        if (result.get("research_status") == "COMPLETE"
                and not coverage_rec.get("all_required_families_hit")):
            raise WebMuseError("GOVERNANCE_INVARIANT_VIOLATION",
                               "CKRS returned COMPLETE without all required families HIT", 500)
        write_json_atomic(grading_dir / "sources.json", sources_enriched)
        decision_digest = build_decision_digest(task, sources_enriched, result)
        generated_at = utc_now()
        discovery_path = task_dir / "discovery.json"
        discovery = read_json(discovery_path) if discovery_path.is_file() else {
            "status": "NOT_RUN", "ok": False, "candidates": [],
        }
        build_deliverables(
            task_dir, task, result, sources_enriched, evidence_records,
            discovery, approvals, synthesis, decision_digest, generated_at,
        )
        run_meta = {
            "schema_version": 1, "kind": "WebMuseGradingRunMeta",
            "input_digest": current_input_digest(task_dir),
            "evidence_result_sha256": sha256_file(grading_dir / "evidence-result.json"),
            "synthesis_sha256": sha256_file(task_dir / "synthesis.json"),
            "decision_digest": decision_digest,
            "generated_at": generated_at,
        }
        write_json_atomic(grading_dir / "run-meta.json", run_meta)
        append_event(task_dir, "grading_completed",
                     research_status=result.get("research_status"),
                     decision_digest=decision_digest,
                     claims=len(result.get("claims") or []))
        append_event(task_dir, "delivery_completed", decision_digest=decision_digest)

    # ---------- downloads ----------
    def get_download(self, task_id: str, filename: str) -> tuple[bytes, str, str]:
        if filename not in DOWNLOAD_FILES:
            raise WebMuseError("DOWNLOAD_NOT_ALLOWED", filename, 404)
        task_dir, _task = load_task(self.data_dir, task_id)
        path = (task_dir / "deliverables" / filename).resolve()
        try:
            path.relative_to((task_dir / "deliverables").resolve())
        except ValueError as exc:
            raise WebMuseError("DOWNLOAD_PATH_UNSAFE", filename, 400) from exc
        if not path.is_file():
            raise WebMuseError("DOWNLOAD_NOT_FOUND", filename, 404)
        if filename.endswith(".md"):
            ctype = "text/markdown; charset=utf-8"
        elif filename.endswith(".json"):
            ctype = "application/json; charset=utf-8"
        elif filename.endswith(".zip"):
            ctype = "application/zip"
        else:
            ctype = "application/octet-stream"
        return path.read_bytes(), filename, ctype
