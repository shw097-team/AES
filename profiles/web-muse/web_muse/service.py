"""Task service for the CKRS web-muse profile.

The service owns task directories, invokes the CKRS v0.5.0 governance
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
from .deliverables import build_decision_digest, build_deliverables, build_failure_deliverables
from .governance import create_brief, evidence_verify, report_audit
from . import plan as plan_mod
from .jit import (
    CLAIMS_NAME as JIT_CLAIMS_NAME, DIRECT_FETCH, DRAFT_NAME as JIT_DRAFT_NAME,
    LOCAL_SOURCE_CLASS, OPERATOR_FED, SOURCE_QUALITIES, UNDECLARED,
    draft_digest,
    evidence_class_of_record, extract_claims, jit_plus_check, ledger_append,
    normalize_url_key,
    ledger_read, reconcile_markers,
)
from .util import (
    BRIDGE_RETRIEVAL_LABEL, DEFAULT_BRIDGE_CLI, DEFAULT_CKRS_CLI, DEFAULT_POLICY,
    FORMAL_RELEASE, RELEASE_CLASS, WebMuseError, append_event, atomic_write_bytes,
    canonical_sha256, file_locator, host_authorized, new_task_id, normalize_host, normalize_hosts,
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
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw):
        raise WebMuseError("SEED_URL_INVALID",
                           "URL whitespace/control characters are forbidden", 400)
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


def _task_mode(task: dict) -> str:
    return task.get("mode") or "pipeline"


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
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: pipeline actions are blocked; "
                               "use jit-fetch/jit-claims/jit-deliver", 409)
        if action == "discover":
            return self._discover_impl(task_dir, task)
        if action == "fetch":
            self._fetch_impl(task_dir, task)
            return self._backfill(task_dir, task)
        if action == "synthesize":
            return self._synthesize_impl(task_dir, task, payload)
        raise WebMuseError("ACTION_UNKNOWN", action, 400)

    def _run_sync_job(self, task_id: str, action: str, payload=None) -> dict:
        with self._lock_for(task_id):
            task_dir, task = load_task(self.data_dir, task_id)
            if _task_mode(task) == "jit":
                raise WebMuseError("MODE_MISMATCH",
                                   "jit task: pipeline actions are blocked", 409)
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
            if _task_mode(task) == "jit":
                raise WebMuseError("MODE_MISMATCH",
                                   "jit task: pipeline actions are blocked", 409)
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
                    search_query: str | None = None, retries: int = 2,
                    local_roots=None, local_files=None,
                    upgrade_defaults: bool = False,
                    mode: str = "pipeline") -> dict:
        if mode not in ("pipeline", "jit"):
            raise WebMuseError("MODE_INVALID",
                               "mode must be 'pipeline' or 'jit'", 400)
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
            "local_roots": [str(Path(p).resolve()) for p in (local_roots or [])],
            "local_files": [str(p) for p in (local_files or [])],
            "upgrade_defaults": bool(upgrade_defaults),
            "mode": mode,
        }
        write_json_atomic(task_dir / "task.json", task)
        append_event(task_dir, "task_created",
                     question=question, scope_id=scope_id, authorized_hosts=hosts)
        scope = {
            "scope_id": scope_id,
            "authorized_sources": (
                [{"family": "web", "kind": "exact_host_allowlist", "hosts": hosts}]
                if hosts else
                [{"family": "web",
                  "kind": "jit_host_approval_at_first_fetch", "hosts": []}]
                if mode == "jit" else []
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
        _dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: exploration is free; use jit-fetch", 409)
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
        if task.get("upgrade_defaults"):
            body = self._discover_multi(task_dir, task, policy_path)
            raw = {"stdout": json.dumps(body, ensure_ascii=False), "stderr": "",
                   "exit_code": 0, "args": ["discover-multi"]}
        else:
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

    def _discover_multi(self, task_dir: Path, task: dict, policy_path: Path) -> dict:
        """U3 multi-query + U8 second index; merged receipt, in-scope first."""
        hosts = task.get("authorized_hosts") or []
        q = task["search_query"]
        variants = [q] + [f"site:{h} {q}" for h in hosts[:2]]
        merged: dict[str, dict] = {}
        attempts_meta = []
        last_body: dict = {}
        for vi, variant in enumerate(variants):
            body, raw = bridge_discover(task_dir, variant, policy_path,
                                        int(task.get("retries", 2)), self.bridge_cli,
                                        engine="ddg", limit=10)
            self._save_raw(task_dir, f"discover-q{vi + 1}", raw)
            last_body = body
            attempts_meta.append({"query": variant, "engine": "ddg",
                                  "status": body.get("status"),
                                  "candidate_count": len(body.get("candidates") or [])})
            for c in body.get("candidates") or []:
                merged.setdefault(c["url"], {**c, "found_by_query": variant,
                                             "engine": "ddg"})
            in_scope = sum(1 for c in merged.values()
                           if host_authorized(c["host"], hosts)[0])
            if vi >= 1 and in_scope >= 3:
                break
        in_scope = sum(1 for c in merged.values() if host_authorized(c["host"], hosts)[0])
        if in_scope < 2:  # U8 second index
            body, raw = bridge_discover(task_dir, q, policy_path,
                                        int(task.get("retries", 2)), self.bridge_cli,
                                        engine="bing-rss", limit=10)
            self._save_raw(task_dir, "discover-bing-rss", raw)
            attempts_meta.append({"query": q, "engine": "bing-rss",
                                  "status": body.get("status"),
                                  "candidate_count": len(body.get("candidates") or [])})
            for c in body.get("candidates") or []:
                merged.setdefault(c["url"], {**c, "found_by_query": q,
                                             "engine": "bing-rss"})
            if body.get("candidates"):
                last_body = body
        candidates = sorted(
            merged.values(),
            key=lambda c: (0 if host_authorized(c["host"], hosts)[0] else 1,
                           c["url"]),
        )[:20]
        for i, c in enumerate(candidates, start=1):
            c["candidate_id"] = f"cand-{i:03d}"
            within, root, basis = host_authorized(c["host"], hosts)
            c["within_task_scope"] = within
            c["authorized_root"] = root
            c["host_basis"] = basis
        receipt = {
            **last_body,
            "schema_version": 1, "kind": "BridgeDiscoveryReceipt",
            "ok": bool(candidates), "status": "HIT" if candidates else last_body.get("status", "DISCOVERY_EMPTY"),
            "query": q, "queries": variants,
            "discovery_attempts_meta": attempts_meta,
            "candidates": candidates, "candidate_count": len(candidates),
            "candidate_urls": [c["url"] for c in candidates],
        }
        write_json_atomic(task_dir / "discovery.json", receipt)
        return receipt

    # ---------- approvals ----------
    def approve(self, task_id: str, candidate_ids=None, urls=None, hosts=None,
                actor: str = "user", user_confirmed: bool = False,
                _internal: bool = False) -> dict:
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
            if _task_mode(task) == "jit" and not _internal:
                raise WebMuseError("MODE_MISMATCH",
                                   "jit task: host approval happens at jit-fetch", 409)
            if self._is_busy(task_dir) and not _internal:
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
                    # U2: seed opens when in-scope candidates <2 or usable
                    # snapshots <2 (fetch backfill stage); else closed.
                    in_scope_cands = [c for c in candidates
                                      if host_authorized(c.get("host"), task.get("authorized_hosts") or [])[0]]
                    usable = [r for r in terminal_fetch_records(task_dir)
                              if r.get("status") in ("HIT", "PARTIAL")]
                    if len(in_scope_cands) >= 2 and len(usable) >= 2:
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
            authorized = list(task.get("authorized_hosts") or [])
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
                within, matched_root, host_basis = host_authorized(host, authorized)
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
                            "authorized_root": matched_root,
                            "host_basis": host_basis,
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

    def approve_auto(self, task_id: str, top: int = 3) -> dict:
        """U4: approve top in-scope discovery candidates (agent, in-scope)."""
        task_dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH", "jit task: no approve-auto", 409)
        discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else {}
        hosts = task.get("authorized_hosts") or []
        cands = [c for c in discovery.get("candidates") or []
                 if host_authorized(c.get("host"), hosts)[0]]
        # prefer distinct origin groups for independence
        picked, seen_origins = [], set()
        for c in cands:
            og = origin_group(c["host"])
            if og not in seen_origins:
                picked.append(c); seen_origins.add(og)
            if len(picked) >= top:
                break
        for c in cands:
            if len(picked) >= top:
                break
            if c not in picked:
                picked.append(c)
        if not picked:
            raise WebMuseError("NO_IN_SCOPE_CANDIDATES", "discovery has no in-scope candidates", 409)
        return self.approve(task_id, candidate_ids=[c["candidate_id"] for c in picked],
                            actor="agent")

    def failure_package(self, task_id: str, reason: str = "") -> dict:
        """U7: failure deliverable package (status/reason/candidates/remedy)."""
        task_dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: delivery only via jit-deliver gate", 409)
        discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else {}
        approvals = read_json(task_dir / "approvals.json") if (task_dir / "approvals.json").is_file() else {}
        manifest = build_failure_deliverables(
            task_dir, task, discovery, approvals, fetch_records(task_dir),
            reason or (self._runtime(task_dir).get("last_error") or {}).get("message", ""),
            utc_now(),
        )
        append_event(task_dir, "failure_package_built", reason=reason)
        state = derive_state(task_dir, task)
        state["failure_package"] = manifest
        return state

    def reject_pending(self, task_id: str, pending_id: str) -> dict:
        _dir, _task = load_task(self.data_dir, task_id)
        if _task_mode(_task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: pending hosts resolve via jit-fetch", 409)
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
        _dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: use jit-fetch (fetch gate)", 409)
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
        self._ingest_local(task_dir, task)
        approvals = read_json(task_dir / "approvals.json") if (task_dir / "approvals.json").is_file() else {}
        discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else None
        seed_urls = _seed_urls(approvals)
        jit_urls = sorted({
            str(c.get("url")) for c in approvals.get("candidate_approvals") or []
            if isinstance(c, dict) and c.get("url") and c.get("source") == "jit_fetch"
        }) if _task_mode(task) == "jit" else []
        discovery_ok = (
            isinstance(discovery, dict)
            and bool(discovery.get("ok"))
            and bool(discovery.get("candidates"))
        )
        if not (discovery_ok or seed_urls or jit_urls):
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
            if any(r.get("source") == "local" for r in terminal_fetch_records(task_dir)):
                return
            raise WebMuseError("NO_APPROVED_URLS", "no candidate URLs have been approved", 409)
        terminal_urls = {r.get("original_url") for r in terminal_fetch_records(task_dir)}
        to_fetch = [u for u in approved_urls if u not in terminal_urls]
        if not to_fetch:
            return
        candidates_by_url = {c.get("url"): c for c in (discovery or {}).get("candidates") or []
                             if isinstance(c, dict)}
        approved_hosts = sorted(host_approvals.keys())
        # U4 parallel fetch (bridge subprocesses), records written in order.
        fetch_ids = {}
        for url in to_fetch:
            fetch_ids[url] = self._next_fetch_id(task_dir)
            (task_dir / "fetches" / fetch_ids[url]).mkdir(parents=True, exist_ok=True)
            # reserve id by placeholder dir; _next_fetch_id scans dirs
        prefetched = {}
        if len(to_fetch) > 1:
            from concurrent.futures import ThreadPoolExecutor
            def _one(u):
                return u, bridge_fetch(
                    task_dir, fetch_ids[u], u, policy_path, approved_hosts,
                    int(task.get("retries", 2)), self.bridge_cli,
                    source=("jit_fetch" if u in jit_urls else
                            "operator_seeded" if u in seed_urls
                            else "discovery_candidate"))
            with ThreadPoolExecutor(max_workers=min(4, len(to_fetch))) as pool:
                for u, res in pool.map(_one, to_fetch):
                    prefetched[u] = res
        for url in to_fetch:
            fetch_id = fetch_ids[url]
            fetch_dir = task_dir / "fetches" / fetch_id
            fetch_dir.mkdir(parents=True, exist_ok=True)
            candidate = candidates_by_url.get(url) or {}
            operator_seeded = url in seed_urls
            approval_source = ("jit_fetch" if url in jit_urls else
                               "operator_seeded" if operator_seeded
                               else "discovery_candidate")
            if url in prefetched:
                body, raw, _snapshot_dir = prefetched[url]
            else:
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
                "evidence_class": DIRECT_FETCH,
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

    def _ingest_local(self, task_dir: Path, task: dict) -> None:
        """U6 local source leg: copy authorized local files as snapshots."""
        roots = [Path(p).resolve() for p in task.get("local_roots") or []]
        files = task.get("local_files") or []
        if not roots or not files:
            return
        done = {r.get("original_url") for r in terminal_fetch_records(task_dir)}
        for rel in files:
            url = f"local://{rel}"
            if url in done:
                continue
            src = None
            for root in roots:
                cand = (root / rel).resolve()
                try:
                    cand.relative_to(root)
                except ValueError:
                    continue
                if cand.is_file() and not cand.is_symlink():
                    src = cand
                    break
            fetch_id = self._next_fetch_id(task_dir)
            fetch_dir = task_dir / "fetches" / fetch_id
            fetch_dir.mkdir(parents=True, exist_ok=True)
            if src is None:
                write_json_atomic(fetch_dir / "record.json", {
                    "schema_version": 1, "kind": "WebMuseFetchRecord",
                    "task_id": task["task_id"], "fetch_id": fetch_id,
                    "candidate_id": None, "source": "local",
                    "operator_seeded": False, "original_url": url, "url": url,
                    "host": "local.invalid", "status": "ERROR", "ok": False,
                    "reason": "LOCAL_FILE_NOT_IN_AUTHORIZED_ROOTS",
                    "attempted_at": utc_now(), "approved_hosts": [],
                })
                continue
            data = src.read_bytes()
            text = data.decode("utf-8-sig", errors="replace")
            snap_dir = task_dir / "snapshots" / fetch_id
            snap_dir.mkdir(parents=True, exist_ok=True)
            name = re.sub(r"[^A-Za-z0-9]+", "_", rel).strip("_")[:72] + ".md"
            content = ("# Snapshot (LOCAL_SOURCE, authorized local root)\n"
                       f"Coverage-Label: LOCAL_SOURCE\nOriginal-URL: {url}\n\n{text}\n")
            snap_path = snap_dir / name
            atomic_write_bytes(snap_path, content.encode("utf-8"))
            snap_sha = sha256_file(snap_path)
            receipt = {
                "schema_version": 1, "kind": "LocalSourceReceipt",
                "coverage_label": "LOCAL_SOURCE", "original_url": url,
                "local_rel": rel, "snapshot_file": name,
                "snapshot_sha256": snap_sha, "source_sha256": sha256_bytes(data),
                "retrieved_at": utc_now(), "approval_source": "local_root",
            }
            rcpt_name = name[:-3] + ".receipt.json"
            write_json_atomic(snap_dir / rcpt_name, receipt)
            write_json_atomic(fetch_dir / "record.json", {
                "schema_version": 1, "kind": "WebMuseFetchRecord",
                "task_id": task["task_id"], "fetch_id": fetch_id,
                "candidate_id": None, "source": "local",
                "operator_seeded": False, "original_url": url, "url": url,
                "host": "local.invalid",
                "origin_group": f"local:{Path(rel).parts[0] if Path(rel).parts else rel}",
                "status": "HIT", "ok": True, "http_status": None,
                "reason": None, "attempted_at": utc_now(),
                "approved_hosts": [], "coverage_label": "LOCAL_SOURCE",
                "evidence_class": LOCAL_SOURCE_CLASS,
                "snapshot_rel": f"snapshots/{fetch_id}/{name}",
                "receipt_rel": f"snapshots/{fetch_id}/{rcpt_name}",
                "snapshot_sha256": snap_sha,
                "receipt_sha256": sha256_file(snap_dir / rcpt_name),
                "snapshot_bytes": snap_path.stat().st_size,
                "truncated": False, "retrieved_at": receipt["retrieved_at"],
                "receipt_validated": True,
            })
            append_event(task_dir, "local_source_ingested", fetch_id=fetch_id, url=url)

    def _backfill(self, task_dir: Path, task: dict) -> None:
        """U4: auto-approve+fetch next in-scope candidates until >=4 usable."""
        if not task.get("upgrade_defaults"):
            return
        for _ in range(6):
            usable = [r for r in terminal_fetch_records(task_dir)
                      if r.get("status") in ("HIT", "PARTIAL")]
            if len(usable) >= 4:
                return
            discovery = read_json(task_dir / "discovery.json") if (task_dir / "discovery.json").is_file() else {}
            approvals = read_json(task_dir / "approvals.json") if (task_dir / "approvals.json").is_file() else {}
            approved = {c.get("url") for c in approvals.get("candidate_approvals") or []}
            hosts = task.get("authorized_hosts") or []
            nxt = [c for c in discovery.get("candidates") or []
                   if c.get("url") not in approved
                   and host_authorized(c.get("host"), hosts)[0]]
            if not nxt:
                return
            append_event(task_dir, "fetch_backfill_approve",
                         candidate_id=nxt[0]["candidate_id"], url=nxt[0]["url"],
                         usable_before=len(usable))
            self.approve(task["task_id"], candidate_ids=[nxt[0]["candidate_id"]],
                         actor="agent", _internal=True)
            self._fetch_impl(task_dir, task)

    # ---------- Muse synthesis + CKRS grading + deliverables ----------
    def synthesize(self, task_id: str, synthesis: dict) -> dict:
        _dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) == "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "jit task: use jit-deliver (delivery gate)", 409)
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
        if snap["lines"] and snap["lines"][0].startswith("# Snapshot"):
            header_end = next(
                (i for i, l in enumerate(snap["lines"], 1) if not l.strip()),
                len(snap["lines"]))
            if line_no <= header_end:
                raise WebMuseError(
                    "SYNTHESIS_CITATION_HEADER",
                    f"{claim_id}/{role}: snapshot header lines cannot "
                    "support claims", 422)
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
            host = (rec["host"] if rec.get("source") == "local"
                    else normalize_host(urlsplit(
                        str(rec.get("original_url") or "")).hostname
                        or rec.get("host") or ""))
            source_map[key] = {
                "fetch_id": fetch_id,
                "snapshot_rel": snap["snap_rel"],
                "receipt_rel": rec.get("receipt_rel"),
                "receipt_sha256": rec.get("receipt_sha256"),
                "snapshot_sha256": snap["digest"],
                "line": line_no,
                "excerpt": excerpt.strip(),
                "host": host,
                "origin_group": (rec.get("origin_group")
                                 if rec.get("source") == "local"
                                 else origin_group(host)),
                "authority": authority,
                "freshness": freshness,
                "truncated": bool(rec.get("truncated")),
                "evidence_class": evidence_class_of_record(rec),
                "source_quality": rec.get("source_quality") or UNDECLARED,
                "coverage_label": rec.get("coverage_label"),
                "retrieved_at": rec.get("retrieved_at"),
                "url": rec.get("original_url"),
                "locator": file_locator(snap["snap_rel"], line_no),
            }
        return key, source_map[key]

    def _auto_support(self, task_dir: Path, records: list[dict],
                      keywords: list) -> list[dict]:
        """U5: scan snapshots for claim keywords; one citation per origin."""
        kws = [str(k) for k in keywords if str(k).strip()]
        out, seen_origins = [], set()
        for rec in records:
            if rec.get("status") not in ("HIT", "PARTIAL") or not rec.get("snapshot_rel"):
                continue
            og = rec.get("origin_group") or origin_group(rec["host"]) \
                if rec.get("source") != "local" else rec.get("origin_group")
            if og in seen_origins:
                continue
            lines = (task_dir / rec["snapshot_rel"]).read_text(
                encoding="utf-8-sig", errors="replace").splitlines()
            for kw in kws:
                hit = next((i for i, l in enumerate(lines, 1)
                            if kw.casefold() in l.casefold()), None)
                if hit:
                    line = lines[hit - 1]
                    start = line.casefold().index(kw.casefold())
                    excerpt = line[start:start + len(kw)]
                    out.append({"fetch_id": rec["fetch_id"], "line": hit,
                                "excerpt": excerpt, "authority": "secondary",
                                "freshness": "current", "auto_scanned": True})
                    seen_origins.add(og)
                    break
        return out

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
        records = terminal_fetch_records(task_dir)
        if _task_mode(task) != "jit" and any(
                r.get("source") == "operator_fed_intake" for r in records):
            raise WebMuseError(
                "MODE_MISMATCH",
                "operator-fed intake records are jit-mode only; pipeline "
                "synthesize cannot grade them", 409)
        if not approved_urls and not any(
                r.get("source") == "local"
                or (_task_mode(task) == "jit"
                    and r.get("source") == "operator_fed_intake")
                for r in records):
            raise WebMuseError("NO_APPROVED_URLS", "no approved URLs", 409)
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
            if not support and claim.get("keywords"):
                support = self._auto_support(task_dir, evidence_records,
                                             claim.get("keywords") or [])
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
                "semantic_alignment": claim.get("semantic_alignment"),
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
            alignment = None
            raw_alignment = c.get("semantic_alignment")
            if isinstance(raw_alignment, dict) and raw_alignment.get("aligned") is True:
                quote = str(raw_alignment.get("quote") or "")
                fetch_id = raw_alignment.get("fetch_id")
                sid = raw_alignment.get("source_id")
                support_ids = {key_to_sid[k] for k in c["support_keys"]}
                candidates = [s for s in sources_enriched
                              if s["source_id"] in support_ids and (
                                  (sid and s["source_id"] == sid)
                                  or (fetch_id and s.get("fetch_id") == fetch_id)
                                  or (not sid and not fetch_id))]
                match = next((s for s in candidates
                              if quote and quote in str(s["excerpt"])), None)
                if match is None:
                    raise WebMuseError(
                        "SEMANTIC_ALIGNMENT_INVALID",
                        f"{c['claim_id']}: quote must appear verbatim in the "
                        "cited source excerpt", 422)
                alignment = {"aligned": True, "status": "ALIGNED",
                             "source_id": match["source_id"],
                             "quote": quote}
            elif alignment is None:
                # Deterministic verbatim containment: the claim text itself
                # appears word-for-word in a cited support excerpt. This is
                # not a semantic inference; paraphrased claims still need an
                # explicit operator semantic_alignment (adversarial-checked).
                support_ids = {key_to_sid[k] for k in c["support_keys"]}
                verbatim = next(
                    (s for s in sources_enriched
                     if s["source_id"] in support_ids
                     and c["text"] in str(s["excerpt"])), None)
                if verbatim is not None:
                    alignment = {"aligned": True, "status": "ALIGNED",
                                 "source_id": verbatim["source_id"],
                                 "quote": c["text"]}
            case_claims.append({
                **({"semantic_alignment": alignment} if alignment else {}),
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
            is_local = rec.get("source") == "local"
            is_intake = rec.get("source") == "operator_fed_intake"
            ev_class = evidence_class_of_record(rec)
            base_channel = {
                "family": "knowledge" if is_local else "web",
                "source_id": (f"local:{fid}" if is_local else
                              f"intake:{fid}" if is_intake else f"bridge:{fid}"),
                "attempted": True,
                "evidence_class": ev_class,
                "retrieval_label": ("LOCAL_SOURCE" if is_local else
                                    OPERATOR_FED if is_intake
                                    else BRIDGE_RETRIEVAL_LABEL),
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
                        "family": "knowledge" if is_local else "web",
                        "outcome": "HIT", "count": 1,
                        "coverage_label": ("LOCAL_SOURCE" if is_local else
                                           OPERATOR_FED if is_intake
                                           else BRIDGE_RETRIEVAL_LABEL),
                    }],
                    "bridge_fetch_id": fid, "search_query": task.get("search_query"),
                    "snapshot_rel": rec["snapshot_rel"],
                    "snapshot_sha256": rec.get("snapshot_sha256"),
                    "probe_line": probe_line,
                    "execution_basis": ("WEB_MUSE_OPERATOR_FED_INTAKE_PROBE" if is_intake
                                        else "WEB_MUSE_BRIDGE_SNAPSHOT_PROBE"),
                }
                write_json_atomic(task_dir / probe_rel, probe_ledger)
                coverage_channels.append({
                    **base_channel, "outcome": "HIT", "count": 1,
                    "query": probe,
                    "locators": [file_locator(rec["snapshot_rel"], probe_line)],
                    "raw_ref": f"file:{probe_rel}",
                    "coverage_probe_basis": ("WEB_MUSE_OPERATOR_FED_INTAKE_PROBE" if is_intake
                                         else "WEB_MUSE_BRIDGE_SNAPSHOT_PROBE"),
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

    # ---------- JIT governance gates ----------
    def _require_jit(self, task_id: str) -> tuple[Path, dict]:
        task_dir, task = load_task(self.data_dir, task_id)
        if _task_mode(task) != "jit":
            raise WebMuseError("MODE_MISMATCH",
                               "pipeline task: JIT gates require mode=jit", 409)
        entries = ledger_read(task_dir)  # fail closed on tampered ledger
        has_jit_state = any((task_dir / n).exists() for n in
                            ("approvals.json", JIT_CLAIMS_NAME, "fetches"))
        if has_jit_state and not entries:
            raise WebMuseError("JIT_LEDGER_TAMPERED",
                               "jit ledger missing while jit state exists", 409)
        gate_events = [e for e in entries if e.get("event") == "jit_claim_gate"]
        gate_path = task_dir / JIT_CLAIMS_NAME
        if gate_events and not gate_path.is_file():
            raise WebMuseError("JIT_LEDGER_TAMPERED",
                               "jit-claims.json missing (markers deleted?)", 409)
        if gate_events and gate_path.is_file():
            gate_data = read_json(gate_path)
            markers = gate_data.get("markers") or []
            if (gate_events[-1].get("claims_sha256") is not None
                    and canonical_sha256(gate_data.get("claims") or [])
                    != gate_events[-1].get("claims_sha256")):
                raise WebMuseError("JIT_LEDGER_TAMPERED",
                                   "claims array tampered vs jit ledger", 409)
            if canonical_sha256(markers) != gate_events[-1].get("markers_sha256"):
                raise WebMuseError("JIT_LEDGER_TAMPERED",
                                   "marker ledger does not match jit ledger", 409)
        approvals_path = task_dir / "approvals.json"
        if approvals_path.is_file():
            approved = set((read_json(approvals_path).get("host_approvals")
                            or {}).keys())
            ledger_hosts = {e.get("host") for e in entries
                            if e.get("event") == "jit_fetch_gate"}
            if not approved <= ledger_hosts:
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "host approvals not present in jit ledger", 409)
        # Intake cross-check: every operator-fed snapshot must match a
        # ledger event, its record labels, snapshot bytes and receipt.
        # Relabeling intake as direct fetch (or deleting files) fails closed.
        intake_events = [e for e in entries
                         if e.get("event") == "jit_intake_gate"]
        records = {r.get("fetch_id"): r for r in fetch_records(task_dir)}
        intake_record_ids = {fid for fid, r in records.items()
                             if r.get("source") == "operator_fed_intake"}
        if intake_record_ids != {e.get("fetch_id") for e in intake_events}:
            raise WebMuseError(
                "JIT_LEDGER_TAMPERED",
                "operator-fed records do not match jit ledger intake events",
                409)
        for event in intake_events:
            rec = records.get(event.get("fetch_id")) or {}
            if (rec.get("evidence_class") != OPERATOR_FED
                    or rec.get("coverage_label") != OPERATOR_FED
                    or rec.get("operator_fed") is not True
                    or rec.get("approved_hosts")
                    or rec.get("host") != event.get("host")
                    or rec.get("origin_group")
                    != origin_group(event.get("host") or "")
                    or rec.get("snapshot_sha256") != event.get("snapshot_sha256")
                    or rec.get("original_url") != event.get("url")):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed record labels/hash do not match ledger", 409)
            snap_path = task_dir / str(rec.get("snapshot_rel") or "")
            rcpt_path = task_dir / str(rec.get("receipt_rel") or "")
            if not snap_path.is_file() or not rcpt_path.is_file():
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed snapshot/receipt missing", 409)
            if sha256_file(snap_path) != rec.get("snapshot_sha256"):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed snapshot bytes tampered", 409)
            receipt = read_json(rcpt_path)
            if (event.get("title") is not None
                    and rec.get("title") != event.get("title")):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed title tampered vs ledger", 409)
            if (event.get("source_quality") is None
                    and rec.get("source_quality") not in (None, UNDECLARED)):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "source_quality added to pre-v4 record (forged "
                    "declaration; re-intake to declare)", 409)
            if (event.get("source_quality") is not None
                    and (rec.get("source_quality")
                         != event.get("source_quality"))):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed source_quality relabeled vs ledger", 409)
            if (receipt.get("kind") != "OperatorFedIntakeReceipt"
                    or receipt.get("evidence_class") != OPERATOR_FED
                    or receipt.get("coverage_label") != OPERATOR_FED
                    or receipt.get("direct_fetch") is not False
                    or (event.get("source_quality") is not None
                        and receipt.get("source_quality")
                        != event.get("source_quality"))
                    or receipt.get("snapshot_sha256")
                    != rec.get("snapshot_sha256")
                    or sha256_file(rcpt_path) != rec.get("receipt_sha256")):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    "operator-fed receipt tampered or relabeled", 409)
        # Every terminal record in a jit task must be anchored in the
        # ledger: intake via jit_intake_gate, direct via
        # jit_fetch_recorded. Forged/relabelled records fail closed.
        direct_events = {}
        for e in entries:
            if e.get("event") == "jit_fetch_recorded" and e.get("fetch_id"):
                direct_events.setdefault(e["fetch_id"], []).append(e)
        for fid, rec in records.items():
            if rec.get("status") in (None, "RUNNING"):
                continue
            src = rec.get("source")
            if src == "operator_fed_intake":
                continue  # checked above
            if src == "local":
                if rec.get("source_quality") not in (None, UNDECLARED):
                    raise WebMuseError("JIT_LEDGER_TAMPERED",
                                       "local record source_quality forged", 409)
                if (rec.get("evidence_class") not in (None, LOCAL_SOURCE_CLASS)
                        or rec.get("coverage_label") != "LOCAL_SOURCE"):
                    raise WebMuseError("JIT_LEDGER_TAMPERED",
                                       "local record relabeled", 409)
                continue
            evs = direct_events.get(fid) or []
            if not any(e.get("url") == rec.get("original_url")
                       and e.get("snapshot_sha256")
                       == rec.get("snapshot_sha256")
                       and e.get("status") == rec.get("status")
                       for e in evs):
                raise WebMuseError(
                    "JIT_LEDGER_TAMPERED",
                    f"direct record {fid} has no matching jit ledger "
                    "fetch event (forged or ledger truncated)", 409)
            if rec.get("evidence_class") not in (None, DIRECT_FETCH):
                raise WebMuseError("JIT_LEDGER_TAMPERED",
                                   "direct record evidence class relabeled",
                                   409)
            if rec.get("source_quality") not in (None, UNDECLARED):
                raise WebMuseError("JIT_LEDGER_TAMPERED",
                                   "direct record source_quality forged "
                                   "(no declaration path; use intake)", 409)
        if (task_dir / "deliverables" / "delivery-manifest.json").is_file() \
                and not any(e.get("event") == "jit_delivery_completed"
                            for e in entries):
            raise WebMuseError(
                "JIT_LEDGER_TAMPERED",
                "delivery manifest exists but ledger delivery event missing "
                "(ledger truncated?)", 409)
        return task_dir, task

    def jit_fetch(self, url: str, task_id: str | None = None,
                  question: str | None = None, scope_id: str | None = None,
                  actor: str = "agent") -> dict:
        """Fetch gate: lazy task creation + host approval at first fetch."""
        if actor != "agent":
            raise WebMuseError(
                "ACTOR_INVALID",
                "jit-fetch actor is the operator (agent); user confirmation "
                "cannot be self-claimed", 400)
        target = _seed_target(url)
        if task_id is None:
            if not question or not scope_id:
                raise WebMuseError(
                    "JIT_TASK_REQUIRED",
                    "jit-fetch without task_id needs question and scope_id", 400)
            st = self.create_task(question, scope_id, [], mode="jit")
            task_id = st["task_id"]
            task_dir, task = load_task(self.data_dir, task_id)
            ledger_append(task_dir, "jit_task_created_lazy",
                          question=question, scope_id=scope_id)
        else:
            task_dir, task = self._require_jit(task_id)
        with self._lock_for(task_id):
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running", 409)
            self._assert_policy_integrity(task_dir, task)
            scope_hosts = task.get("authorized_hosts") or []
            if scope_hosts and not host_authorized(target["host"], scope_hosts)[0]:
                raise WebMuseError(
                    "JIT_HOST_OUT_OF_SCOPE",
                    f"{target['host']} outside task authorized_hosts", 403)
            ledger_path = task_dir / "approvals.json"
            if ledger_path.is_file():
                ledger = read_json(ledger_path)
            else:
                ledger = {
                    "schema_version": 1, "kind": "WebMuseApprovalLedger",
                    "task_id": task_id, "created_at": utc_now(),
                    "updated_at": utc_now(), "authorized_hosts": [],
                    "records": [], "host_approvals": {},
                    "candidate_approvals": [], "pending_hosts": [],
                    "operator_seeded_urls": [], "discovery_status": "JIT",
                }
            for key in ("records", "candidate_approvals", "pending_hosts"):
                ledger.setdefault(key, [])
            ledger.setdefault("host_approvals", {})
            # Redirect pending for this host resolves at the fetch gate.
            for pend in ledger["pending_hosts"]:
                if (isinstance(pend, dict) and pend.get("status") == "PENDING"
                        and pend.get("host") == target["host"]):
                    pend["status"] = "RESOLVED"
                    pend["resolution"] = "JIT_FETCH_GATE"
                    pend["resolved_at"] = utc_now()
                    pend["resolved_by"] = "agent"
            host = target["host"]
            first_for_host = host not in ledger["host_approvals"]
            if first_for_host:
                approval_id = f"apr-{len(ledger['records']) + 1:03d}"
                ledger["records"].append({
                    "approval_id": approval_id, "host": host, "actor": actor,
                    "decision": "APPROVED", "within_task_scope": False,
                    "basis": "JIT_FIRST_FETCH_HOST_APPROVAL",
                    "user_confirmed": False,
                    "recorded_at": utc_now(), "candidate_ids": [],
                    "urls": [target["url"]], "sources": ["jit_fetch"],
                    "operator_seeded": False,
                })
                ledger["host_approvals"][host] = approval_id
            else:
                approval_id = ledger["host_approvals"][host]
            if not any(c.get("url") == target["url"]
                       for c in ledger["candidate_approvals"]):
                used = sum(1 for c in ledger["candidate_approvals"]
                           if str(c.get("candidate_id") or "").startswith("jit-"))
                ledger["candidate_approvals"].append({
                    "candidate_id": f"jit-{used + 1:03d}",
                    "url": target["url"], "host": host,
                    "approval_id": approval_id, "authorized_root": None,
                    "host_basis": "JIT_FIRST_FETCH", "source": "jit_fetch",
                    "operator_seeded": False, "discovery_status": "JIT",
                    "approved_at": utc_now(),
                })
            ledger["updated_at"] = utc_now()
            write_json_atomic(ledger_path, ledger)
            ledger_append(task_dir, "jit_fetch_gate", url=target["url"],
                          host=host, actor=actor,
                          first_for_host=first_for_host,
                          approval_id=approval_id)
            self._begin_job(task_dir, "fetch", "fetch")
            try:
                self._fetch_impl(task_dir, task)
            except Exception as exc:
                self._finish_job(task_dir, "fetch", exc)
                raise
            self._finish_job(task_dir, "fetch", None)
            rec = next((r for r in reversed(fetch_records(task_dir))
                        if r.get("original_url") == target["url"]), {})
            ledger_append(task_dir, "jit_fetch_recorded", url=target["url"],
                          fetch_id=rec.get("fetch_id"),
                          status=rec.get("status"),
                          snapshot_sha256=rec.get("snapshot_sha256"))
            return derive_state(task_dir, task)


    def jit_intake(self, payload, task_id: str | None = None,
                   question: str | None = None, scope_id: str | None = None,
                   actor: str = "agent") -> dict:
        """Intake leg: operator-fed page text registered as labeled snapshot.

        The operator fetched via platform tools (browser.search/open);
        profile never connects directly, so no per-domain approval card.
        Evidence class is OPERATOR_FED_NOT_DIRECT_FETCH everywhere and
        cannot be upgraded; gates are unchanged.
        """
        if actor != "agent":
            raise WebMuseError(
                "ACTOR_INVALID",
                "jit-intake actor is the operator (agent); user confirmation "
                "cannot be self-claimed", 400)
        items = self._validate_intake_payload(payload)
        if task_id is None:
            if not question or not scope_id:
                raise WebMuseError(
                    "JIT_TASK_REQUIRED",
                    "jit-intake without task_id needs question and scope_id",
                    400)
            st = self.create_task(question, scope_id, [], mode="jit")
            task_id = st["task_id"]
            task_dir, task = load_task(self.data_dir, task_id)
            ledger_append(task_dir, "jit_task_created_lazy",
                          question=question, scope_id=scope_id,
                          via="jit_intake")
        else:
            task_dir, task = self._require_jit(task_id)
        with self._lock_for(task_id):
            if self._is_busy(task_dir):
                raise WebMuseError("TASK_BUSY", "another operation is running", 409)
            scope_hosts = task.get("authorized_hosts") or []
            for it in items:
                if scope_hosts and not host_authorized(it["host"], scope_hosts)[0]:
                    raise WebMuseError(
                        "JIT_HOST_OUT_OF_SCOPE",
                        f"{it['host']} outside task authorized_hosts", 403)
            for it in items:
                fetch_id = self._next_fetch_id(task_dir)
                fetch_dir = task_dir / "fetches" / fetch_id
                fetch_dir.mkdir(parents=True, exist_ok=True)
                snap_dir = task_dir / "snapshots" / fetch_id
                snap_dir.mkdir(parents=True, exist_ok=True)
                slug = re.sub(r"[^A-Za-z0-9]+", "_",
                              it["host"] + urlsplit(it["url"]).path
                              ).strip("_")[:72] or "intake"
                name = slug + ".md"
                clean = lambda v: str(v).replace("\r", " ").replace("\n", " ")
                content = (
                    f"# Snapshot ({OPERATOR_FED})\n"
                    f"Evidence-Class: {OPERATOR_FED}\n"
                    f"Coverage-Label: {OPERATOR_FED}\n"
                    f"Original-URL: {it['url']}\n"
                    f"Title: {clean(it['title'])}\n"
                    f"Retrieved-At: {clean(it['retrieved_at'])}\n"
                    f"Source-Tool: {clean(it['source_tool'])}\n"
                    f"Source-Quality: {it['source_quality']}\n"
                    f"Operator-Statement: {clean(it['operator_statement'])}\n"
                    "Note: operator-fed extracted text; hash binds extracted "
                    "text, not origin bytes; no TLS/redirect receipt.\n\n"
                    f"{it['text']}\n")
                snap_path = snap_dir / name
                atomic_write_bytes(snap_path, content.encode("utf-8"))
                snap_sha = sha256_file(snap_path)
                receipt = {
                    "schema_version": 1, "kind": "OperatorFedIntakeReceipt",
                    "evidence_class": OPERATOR_FED,
                    "coverage_label": OPERATOR_FED,
                    "direct_fetch": False,
                    "original_url": it["url"], "host": it["host"],
                    "title": it["title"], "retrieved_at": it["retrieved_at"],
                    "registered_at": utc_now(),
                    "source_tool": it["source_tool"],
                    "source_quality": it["source_quality"],
                    "operator_statement": it["operator_statement"],
                    "actor": actor, "user_confirmed": False,
                    "snapshot_file": name, "snapshot_sha256": snap_sha,
                    "text_sha256": sha256_bytes(it["text"].encode("utf-8")),
                    "intake_payload_sha256": canonical_sha256(it["raw"]),
                }
                rcpt_name = name[:-3] + ".receipt.json"
                write_json_atomic(snap_dir / rcpt_name, receipt)
                write_json_atomic(fetch_dir / "record.json", {
                    "schema_version": 1, "kind": "WebMuseFetchRecord",
                    "task_id": task_id, "fetch_id": fetch_id,
                    "candidate_id": None, "source": "operator_fed_intake",
                    "operator_seeded": False, "operator_fed": True,
                    "original_url": it["url"], "url": it["url"],
                    "host": it["host"],
                    "origin_group": origin_group(it["host"]),
                    "status": "HIT", "ok": True, "http_status": None,
                    "reason": None, "attempted_at": utc_now(),
                    "approved_hosts": [],
                    "evidence_class": OPERATOR_FED,
                    "coverage_label": OPERATOR_FED,
                    "source_quality": it["source_quality"],
                    "title": it["title"],
                    "snapshot_rel": f"snapshots/{fetch_id}/{name}",
                    "receipt_rel": f"snapshots/{fetch_id}/{rcpt_name}",
                    "snapshot_sha256": snap_sha,
                    "receipt_sha256": sha256_file(snap_dir / rcpt_name),
                    "snapshot_bytes": snap_path.stat().st_size,
                    "truncated": False, "retrieved_at": it["retrieved_at"],
                    "receipt_validated": True,
                })
                ledger_append(task_dir, "jit_intake_gate", url=it["url"],
                              host=it["host"], actor=actor,
                              fetch_id=fetch_id, evidence_class=OPERATOR_FED,
                              source_quality=it["source_quality"],
                              title=it["title"],
                              snapshot_sha256=snap_sha,
                              text_sha256=receipt["text_sha256"],
                              source_tool=it["source_tool"])
                append_event(task_dir, "operator_fed_intake_registered",
                             fetch_id=fetch_id, url=it["url"],
                             evidence_class=OPERATOR_FED)
            return derive_state(task_dir, task)

    @staticmethod
    def _validate_intake_payload(payload) -> list[dict]:
        if isinstance(payload, dict) and isinstance(payload.get("items"), list):
            raw_items = payload["items"]
        elif isinstance(payload, list):
            raw_items = payload
        elif isinstance(payload, dict):
            raw_items = [payload]
        else:
            raise WebMuseError("JIT_INTAKE_INVALID",
                               "payload must be object, list, or {items:[...]}",
                               422)
        if not raw_items or len(raw_items) > 200:
            raise WebMuseError("JIT_INTAKE_INVALID",
                               "items must be 1..200", 422)
        items = []
        for idx, raw in enumerate(raw_items):
            if not isinstance(raw, dict):
                raise WebMuseError("JIT_INTAKE_INVALID",
                                   f"item #{idx} must be object", 422)
            try:
                target = _seed_target(raw.get("url"))
            except WebMuseError as exc:
                raise WebMuseError("JIT_INTAKE_INVALID",
                                   f"item #{idx}: {exc.message}", 422) from exc
            text = raw.get("text")
            if not isinstance(text, str) or not text.strip():
                raise WebMuseError("JIT_INTAKE_INVALID",
                                   f"item #{idx}: text must be nonblank", 422)
            if len(text.encode("utf-8")) > 262144:
                raise WebMuseError("JIT_INTAKE_TOO_LARGE",
                                   f"item #{idx}: text exceeds 256 KiB", 413)
            retrieved = raw.get("retrieved_at") or raw.get("fetched_at")
            statement = (raw.get("operator_statement")
                         or raw.get("declaration"))
            if not isinstance(retrieved, str) or not retrieved.strip():
                raise WebMuseError("JIT_INTAKE_INVALID",
                                   f"item #{idx}: retrieved_at required", 422)
            if not isinstance(statement, str) or not statement.strip():
                raise WebMuseError(
                    "JIT_INTAKE_INVALID",
                    f"item #{idx}: operator_statement required", 422)
            for field, cap in (("title", 512), ("operator_statement", 2048),
                               ("retrieved_at", 64), ("source_tool", 128)):
                val = raw.get(field)
                if isinstance(val, str) and len(val) > cap:
                    raise WebMuseError(
                        "JIT_INTAKE_TOO_LARGE",
                        f"item #{idx}: {field} exceeds {cap} chars", 413)
            quality = raw.get("source_quality")
            if quality is not None and quality not in SOURCE_QUALITIES:
                raise WebMuseError(
                    "JIT_INTAKE_INVALID",
                    f"item #{idx}: source_quality must be one of "
                    f"{'/'.join(SOURCE_QUALITIES)}", 422)
            title = raw.get("title") if isinstance(raw.get("title"), str) else ""
            tool = raw.get("source_tool") \
                if isinstance(raw.get("source_tool"), str) \
                and raw["source_tool"].strip() else "platform_tool_unspecified"
            items.append({"url": target["url"], "host": target["host"],
                          "title": title, "text": text,
                          "retrieved_at": retrieved.strip(),
                          "operator_statement": statement.strip(),
                          "source_quality": quality or UNDECLARED,
                          "source_tool": tool.strip(), "raw": raw})
        return items

    def _jit_claim_gate(self, task_dir: Path, draft_md: str, claims,
                        downgrade_ids: set[str]) -> dict:
        if not isinstance(draft_md, str) or not draft_md.strip():
            raise WebMuseError("JIT_DRAFT_REQUIRED", "draft_md must be nonblank", 400)
        explicit = claims if claims is not None else []
        if not isinstance(explicit, list) or not all(
                isinstance(c, dict) and c.get("claim_id") and c.get("text")
                for c in explicit):
            raise WebMuseError("JIT_CLAIMS_INVALID",
                               "claims must be objects with claim_id and text", 422)
        # Union: explicit registration never suppresses extraction floor.
        claims = [dict(c) for c in explicit]
        for c in claims:  # numeric claims cannot opt out of material
            if any(ch.isdigit() for ch in str(c.get("text") or "")):
                c["material"] = True
        known_texts = {str(c["text"]).strip() for c in claims}
        known_ids = {c["claim_id"] for c in claims}
        for ext in extract_claims(draft_md):
            ext_text = ext["text"].strip()
            if any(ext_text in t or t in ext_text for t in known_texts):
                continue
            cid = ext["claim_id"]
            while cid in known_ids:
                cid += "x"
            ext["claim_id"] = cid
            known_ids.add(cid)
            claims.append(ext)
        ids = [c["claim_id"] for c in claims]
        if len(ids) != len(set(ids)):
            raise WebMuseError("JIT_CLAIMS_INVALID", "duplicate claim_id", 422)
        for c in claims:
            if not c.get("challenge_query"):
                c["challenge_query"] = str(c["text"])[:60]
        write_text_atomic(task_dir / JIT_DRAFT_NAME, draft_md)
        # Support counts only if every citation resolves to a real snapshot.
        records = terminal_fetch_records(task_dir)
        latest = {}
        for rec in sorted(records, key=lambda x: str(x.get("fetch_id"))):
            latest[rec.get("original_url")] = rec
        evidence = sorted(latest.values(), key=lambda x: str(x.get("fetch_id")))
        by_id = {r["fetch_id"]: r for r in evidence}
        by_url: dict = {}
        for rec in evidence:
            by_url.setdefault(rec.get("original_url"), []).append(rec)
        supported = set()
        for c in claims:
            support = c.get("support") or []
            if not support or not isinstance(support, list):
                continue
            cache: dict = {}
            source_map: dict = {}
            try:
                for cit in support:
                    self._resolve_citation(task_dir, c["claim_id"], cit,
                                           "support", by_id, by_url,
                                           cache, source_map)
                supported.add(c["claim_id"])
            except WebMuseError:
                continue  # unresolvable support: marker stays OPEN
        gate_path = task_dir / JIT_CLAIMS_NAME
        existing = []
        if gate_path.is_file():
            existing = read_json(gate_path).get("markers") or []
        markers = reconcile_markers(existing, claims, supported, downgrade_ids)
        gate = {
            "schema_version": 1, "kind": "WebMuseJitClaimGate",
            "updated_at": utc_now(), "draft_sha256": draft_digest(draft_md),
            "claims": claims, "markers": markers,
            "open_material_markers": sorted(
                m["claim_id"] for m in markers if m["status"] == "OPEN"),
        }
        write_json_atomic(gate_path, gate)
        ledger_append(task_dir, "jit_claim_gate",
                      draft_sha256=gate["draft_sha256"],
                      claim_ids=ids,
                      open_markers=gate["open_material_markers"],
                      downgraded=sorted(downgrade_ids),
                      markers_sha256=canonical_sha256(markers),
                      claims_sha256=canonical_sha256(claims))
        return gate

    def jit_check(self, task_id: str, draft_md: str, meta,
                  waive=None) -> dict:
        """JIT+ program gate: floors/chapters/source-URLs/budget.

        Fail-closed listing; waived items are ledger-disclosed and
        integrity items cannot be waived. Run before jit-deliver;
        jit-deliver --meta enforces it as a pre-gate."""
        task_dir, _task = self._require_jit(task_id)
        with self._lock_for(task_id):
            records = terminal_fetch_records(task_dir)
            intake_urls = [r["original_url"] for r in records
                           if r.get("source") == "operator_fed_intake"
                           and r.get("original_url")]
            local_records = sum(1 for r in records
                                if r.get("source") == "local")
            # Latest-per-normalized-URL wins (same口徑 as claim gate /
            # synthesize / deliverables); re-intake corrects quality.
            latest = {}
            for r in sorted(records, key=lambda x: str(x.get("fetch_id"))):
                if r.get("original_url"):
                    latest[normalize_url_key(r["original_url"])] = r
            intake_records = [{
                "url": r["original_url"], "title": r.get("title") or "",
                "source_quality": r.get("source_quality") or UNDECLARED}
                for r in latest.values()
                if r.get("source") == "operator_fed_intake"]
            by_id = {r["fetch_id"]: r for r in latest.values()
                     if r.get("fetch_id")}
            by_url = {}
            for r in latest.values():
                by_url.setdefault(r.get("original_url"), []).append(r)
            claim_supports, stale = None, False
            gate_path = task_dir / JIT_CLAIMS_NAME
            if gate_path.is_file():
                gate = read_json(gate_path)
                stale = gate.get("draft_sha256") != draft_digest(draft_md)
                downgraded = {m["claim_id"] for m in gate.get("markers")
                              or [] if m.get("status") == "DOWNGRADED"}
                claim_supports = []
                for c in gate.get("claims") or []:
                    quals = []
                    for cit in c.get("support") or []:
                        if not isinstance(cit, dict):
                            continue
                        # Only resolvable citations count; unknown
                        # fetch_id never falls back to url quality.
                        if cit.get("fetch_id") and cit.get("url"):
                            rec = by_id.get(str(cit["fetch_id"]))
                            if not rec or rec.get("original_url") != cit["url"]:
                                continue
                        try:
                            _k, src = self._resolve_citation(
                                task_dir, c.get("claim_id"), cit,
                                "support", by_id, by_url, {}, {})
                        except WebMuseError:
                            continue
                        quals.append(src.get("source_quality")
                                     or UNDECLARED)
                    claim_supports.append({
                        "claim_id": c.get("claim_id"),
                        "material": bool(c.get("material", True)),
                        "downgraded": c.get("claim_id") in downgraded,
                        "support_qualities": quals})
            _mode = None
            _ep = task_dir / "execplan.json"
            if _ep.is_file():
                _mode = read_json(_ep).get("mode")
            result = jit_plus_check(draft_md, meta, intake_urls,
                                    mode=_mode,
                                    local_records=local_records,
                                    waive=waive,
                                    intake_records=intake_records,
                                    claim_supports=claim_supports,
                                    claim_gate_stale=stale)
            ledger_append(task_dir, "jit_check", ok=result["ok"],
                          failures=result["failures"],
                          waived=result["waived"],
                          counts=result["counts"],
                          source_quality=result.get("source_quality"),
                          draft_sha256=draft_digest(draft_md),
                          meta_sha256=canonical_sha256(meta)
                          if isinstance(meta, dict) else None)
            return {"task_id": task_id, **result}

    def jit_claims(self, task_id: str, draft_md: str, claims=None) -> dict:
        """Claim gate: bind post-draft claims; open NEEDS_EVIDENCE markers."""
        task_dir, _task = self._require_jit(task_id)
        with self._lock_for(task_id):
            return self._jit_claim_gate(task_dir, draft_md, claims, set())

    def jit_audit(self, task_id: str, draft_md: str,
                  dimensions: list[str] | None = None,
                  strict: bool = False) -> dict:
        """CKRS 0.5 report-audit coverage gate over the draft.

        Dimensions default to the brief OutcomeContract coverage
        obligations (core reads them from --brief-file). Advisory by
        default; strict fails closed. Receipt lands in grading/ and the
        JIT ledger.
        """
        task_dir, _task = self._require_jit(task_id)
        with self._lock_for(task_id):
            grading_dir = task_dir / "grading"
            grading_dir.mkdir(parents=True, exist_ok=True)
            report_path = grading_dir / "report-audit-input.md"
            write_text_atomic(report_path, draft_md)
            receipt, raw = report_audit(
                self.ckrs_cli, report_path, task_dir / "brief.json",
                list(dimensions or []),
                grading_dir / "report-audit.json", strict=strict)
            self._save_raw(task_dir, "report-audit", raw)
            ledger_append(task_dir, "jit_report_audit",
                          ok=receipt.get("ok"), strict=strict,
                          missing_dimensions=receipt.get("missing_dimensions"),
                          locator_count=receipt.get("locator_count"),
                          source_coverage_ratio=receipt.get(
                              "source_coverage_ratio"))
            return {"task_id": task_id, "strict": strict, **receipt}


    # ---------- r5 native-collaboration plan ----------
    def _execplan_path(self, task_dir):
        return task_dir / "execplan.json"

    def jit_plan(self, task_id, *, goal_ref, question, mode=None,
                 est_sources=0, cross_document=False, stakes="normal"):
        task_dir, _task = self._require_jit(task_id)
        if self._execplan_path(task_dir).is_file():
            raise WebMuseError(
                "EXECPLAN_EXISTS",
                "execplan already exists; mode downgrade/overwrite "
                "refused (ledger-disclosed upgrade path only)", 409)
        mode = mode or plan_mod.classify_mode(
            est_sources=est_sources, cross_document=cross_document,
            stakes=stakes)
        plan = plan_mod.new_execplan(task_id=task_id, goal_ref=goal_ref,
                                     question=question, mode=mode)
        write_json_atomic(self._execplan_path(task_dir), plan)
        ledger_append(task_dir, "jit_plan_created", mode=mode,
                      goal_ref=goal_ref)
        return plan

    def jit_lane_register(self, task_id, *, lane_id, role, artifact_path):
        with self._lock_for(task_id):
            return self._jit_lane_register_locked(
                task_id, lane_id=lane_id, role=role,
                artifact_path=artifact_path)

    def _jit_lane_register_locked(self, task_id, *, lane_id, role,
                                  artifact_path):
        task_dir, _task = self._require_jit(task_id)
        path = self._execplan_path(task_dir)
        if not path.is_file():
            raise WebMuseError("EXECPLAN_MISSING",
                               "run jit-plan before registering lanes", 409)
        plan = read_json(path)
        try:
            plan_mod.register_lane(plan, lane_id=lane_id, role=role,
                                   artifact_path=artifact_path)
        except ValueError as exc:
            raise WebMuseError("LANE_REGISTER_INVALID", str(exc), 409)
        write_json_atomic(path, plan)
        ledger_append(task_dir, "jit_lane_registered", lane_id=lane_id)
        return plan

    def jit_lane_verify(self, task_id):
        with self._lock_for(task_id):
            return self._jit_lane_verify_locked(task_id)

    def _jit_lane_verify_locked(self, task_id):
        task_dir, _task = self._require_jit(task_id)
        path = self._execplan_path(task_dir)
        if not path.is_file():
            raise WebMuseError("EXECPLAN_MISSING", "no execplan.json", 409)
        plan = read_json(path)
        result = plan_mod.verify_lanes(plan)
        write_json_atomic(path, plan)
        ledger_append(task_dir, "jit_lane_verify", ok=result["ok"],
                      errors=result["errors"],
                      lane_sha256={l["lane_id"]: l.get("sha256")
                                   for l in plan["lanes"]})
        return result

    def jit_deliver(self, task_id: str, draft_md: str, claims=None,
                    downgrade_claim_ids=None, actor: str = "agent",
                    audit: bool = False, strict_audit: bool = False,
                    audit_dimensions: list[str] | None = None) -> dict:
        if actor != "agent":
            raise WebMuseError("ACTOR_INVALID",
                               "jit-deliver actor is the operator (agent)", 400)
        """Delivery gate: fail-closed, then CKRS grading + 7 deliverables."""
        task_dir, task = self._require_jit(task_id)
        downgrade_ids = set(downgrade_claim_ids or [])
        audit_gaps: list[str] = []
        if self._execplan_path(task_dir).is_file():
            # r5: plan-bound tasks cannot bypass lane verification or audit
            lane_result = self.jit_lane_verify(task_id)
            if not lane_result["ok"]:
                raise WebMuseError(
                    "JIT_LANE_GATE_BLOCKED",
                    "lane verification failed: "
                    + ", ".join(lane_result["errors"]), 409)
            audit = True
        else:
            audit_gaps.append(
                "LIMITED_NO_EXECPLAN: delivered without r5 plan/lane "
                "gate (skill step 0 not followed)")
        if audit or strict_audit:
            receipt = self.jit_audit(task_id, draft_md,
                                     dimensions=audit_dimensions,
                                     strict=strict_audit)
            if receipt.get("ok") is not True:
                audit_gaps = [
                    "report-audit advisory: missing_dimensions="
                    f"{receipt.get('missing_dimensions')} errors="
                    f"{receipt.get('errors')} warnings="
                    f"{receipt.get('warnings')}"]
        with self._lock_for(task_id):
            gate = self._jit_claim_gate(task_dir, draft_md, claims, downgrade_ids)
            if not gate["claims"]:
                ledger_append(task_dir, "jit_delivery_blocked",
                              open_markers=[], reason="NO_CLAIMS")
                raise WebMuseError(
                    "JIT_DELIVERY_BLOCKED",
                    "no claims registered or extracted; nothing to grade", 409)
            open_markers = gate["open_material_markers"]
            if open_markers:
                ledger_append(task_dir, "jit_delivery_blocked",
                              open_markers=open_markers)
                raise WebMuseError(
                    "JIT_DELIVERY_BLOCKED",
                    "unresolved NEEDS_EVIDENCE markers (supply evidence or "
                    f"downgrade explicitly): {', '.join(open_markers)}", 409)
            kept = [c for c in gate["claims"]
                    if c["claim_id"] not in downgrade_ids]
            gaps = [f"JIT downgraded claim {m['claim_id']}: {m.get('text', '')}"
                    for m in gate["markers"] if m["status"] == "DOWNGRADED"]
            gaps = audit_gaps + gaps
            conclusion = draft_md
            if gaps:
                conclusion += ("\n\n## JIT 降級未驗證主張（不得引用）\n"
                               + "\n".join(f"- {g}" for g in gaps) + "\n")
            synthesis = {"conclusion_md": conclusion, "claims": kept,
                         "unresolved_gaps": gaps}
            ledger_append(task_dir, "jit_delivery_gate", actor=actor,
                          claim_ids=[c["claim_id"] for c in kept],
                          downgraded=sorted(downgrade_ids),
                          adversarial_challenge="per-claim snapshot scan via "
                                                "CKRS evidence-verify case")
            self._begin_job(task_dir, "synthesize", "grading")
            try:
                self._synthesize_impl(task_dir, task, synthesis)
            except Exception as exc:
                self._finish_job(task_dir, "synthesize", exc)
                raise
            self._finish_job(task_dir, "synthesize", None)
            ledger_append(task_dir, "jit_delivery_completed",
                          deliverables=DOWNLOAD_FILES)
            return derive_state(task_dir, task)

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
