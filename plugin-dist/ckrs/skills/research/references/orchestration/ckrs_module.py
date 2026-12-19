"""C05: real bounded fanout, native recursive RLM equivalent, background runs."""

from __future__ import annotations

import argparse
import concurrent.futures
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from ckrs_runtime.core import (
    BudgetLedger, CliError, SCHEMA_VERSION, read_file_checked, read_json,
    sha256_bytes, split_query_terms, utc_now, write_json_atomic,
)


HERE = Path(__file__).resolve().parent
WORKER = HERE / "worker_runner.py"
BG_RUNNER = HERE / "background_runner.py"
SHAPES = {
    "SOURCE_FAMILY_SPLIT", "HYPOTHESIS_SPLIT", "INDEPENDENT_EXPERIMENT_SPLIT",
}
RLM_PROVIDER = "ckrs_native_recursive_v1"
HELPER_PROVIDER = "deterministic_lexical_helper"


class JsonParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        raise CliError("BAD_ARGUMENTS", message, 2)


def _pid_alive(pid) -> bool:
    try:
        pid = int(pid)
    except Exception:  # noqa: BLE001
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        k32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
            return bool(ok and code.value == 259)
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _spawn_background(state_dir: Path) -> int:
    log = (state_dir / "runner.log").open("ab")
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                  cwd=str(state_dir), closed_fds=True) if False else dict(
        stdin=subprocess.DEVNULL, stdout=log, stderr=log, cwd=str(state_dir),
        close_fds=True)
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    proc = subprocess.Popen(
        [sys.executable, str(BG_RUNNER), "--state-dir", str(state_dir)],
        env=env, **kwargs)
    log.close()
    return proc.pid


def _append_event(path: Path, obj):
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
        fh.flush()


def _plan_load(path: Path, shape: str, max_lanes: int):
    raw, resolved, _ = read_file_checked(path)
    try:
        plan = json.loads(raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("PLAN_INVALID", f"JSON 無效：{exc}", 2) from exc
    if not isinstance(plan, dict) or not isinstance(plan.get("tasks"), list):
        raise CliError("PLAN_INVALID", "plan 需要 tasks list", 2)
    if plan.get("shape") and plan["shape"] != shape:
        raise CliError("PLAN_SHAPE_MISMATCH",
                       f"plan shape {plan['shape']} != {shape}", 2)
    if max_lanes <= 0:
        raise CliError("MAX_LANES", "max-lanes 必須 >0", 2)
    tasks = plan["tasks"]
    if not tasks:
        raise CliError("PLAN_EMPTY", "tasks 不可為空", 2)
    seen_ids = set()
    seen_scopes = set()
    normalized = []
    for i, t in enumerate(tasks):
        if not isinstance(t, dict) or not t.get("lane_id") or not t.get("scope_id"):
            raise CliError("PLAN_INVALID", f"tasks[{i}] 缺 lane_id/scope_id", 2)
        lane = str(t["lane_id"])
        if lane in seen_ids:
            raise CliError("PLAN_INVALID", f"lane_id 重複：{lane}", 2)
        seen_ids.add(lane)
        normalized.append({
            "lane_id": lane, "scope_id": str(t["scope_id"]),
            "permissions": t.get("permissions", ["read_only"]),
            "payload": t.get("payload") or {},
            "depends_on": list(t.get("depends_on") or []),
            "target": t.get("target"),
            "canonical_write": bool(t.get("canonical_write")),
        })
    return normalized


def _run_worker(task: dict, shape: str, worker_cwd: Path, timeout: float):
    payload = dict(task["payload"])
    payload.setdefault("lane_id", task["lane_id"])
    sub = {
        "lane_id": task["lane_id"], "shape": shape,
        "scope_id": task["scope_id"], "payload": payload,
    }
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    start = time.time()
    proc = subprocess.Popen(
        [sys.executable, str(WORKER)], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace", cwd=str(worker_cwd), env=env)
    try:
        out, err = proc.communicate(json.dumps(sub), timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        return {"ok": False, "lane_id": task["lane_id"], "pid": proc.pid,
                "error": "WORKER_TIMEOUT", "elapsed_ms": round(
                    (time.time() - start) * 1000, 2)}
    body = None
    try:
        body = json.loads((out or "").strip())
    except Exception:  # noqa: BLE001
        body = {"ok": False, "error": "WORKER_INVALID_JSON",
                "stderr": (err or "")[-300:]}
    body = body or {"ok": False, "error": "WORKER_EMPTY"}
    body["worker_pid"] = proc.pid
    body["elapsed_ms"] = round((time.time() - start) * 1000, 2)
    return body


def _charge(ledger: BudgetLedger, category: str, amount: float, reason: str):
    try:
        ledger.charge(category, amount, reason)
        return None
    except CliError as exc:
        return {"code": exc.code, "message": exc.message,
                "ledger": exc.payload.get("ledger")}


def cmd_fanout(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs fanout", add_help=False)
    p.add_argument("--shape", required=True, choices=sorted(SHAPES))
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--budget-file", type=Path, required=True)
    p.add_argument("--max-lanes", type=int, default=2)
    p.add_argument("--out", type=Path)
    p.add_argument("--timeout", type=float, default=15.0)
    p.add_argument("--no-progress-limit", type=int, default=1)
    ns = p.parse_args(args)
    tasks = _plan_load(ns.plan, ns.shape, ns.max_lanes)
    ledger = BudgetLedger(ns.budget_file)
    if ledger.load() is None:
        raise CliError("BUDGET_REQUIRED", "fanout 需要已配置 budget file", 2)
    out_dir = ns.out or Path(os.environ.get("TEMP", ".")) / (
        f"ckrs-fanout-{os.getpid()}")
    out_dir.mkdir(parents=True, exist_ok=True)
    worker_cwd = out_dir / "worker-cwd"
    worker_cwd.mkdir(parents=True, exist_ok=True)
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "FanoutResult",
        "created_at": utc_now(), "shape": ns.shape,
        "max_lanes_requested": ns.max_lanes,
        "canonical_parallel_writers": 0,
        "execution_backend": "python_worker_fixture",
        "native_subagents": False,
        "host_sandbox": False,
        "isolation_boundary": "python_audit_hook_only",
        "qualification": {
            "native_subagent_verified": False,
            "reason": "LOCAL_PROCESS_WORKERS_ONLY_NOT_NATIVE_HOST_SUBAGENTS",
        },
        "cancel_on": [
            "BUDGET_EXHAUSTED", "DUPLICATED_SCOPE", "DEPENDENCY_INVALIDATED",
            "SECURITY_BLOCK", "NO_PROGRESS",
        ],
        "workers": [], "results": [], "cancelled_lanes": [],
        "status": "RUNNING",
    }
    # Duplicate scopes are rejected before any worker starts.
    scopes = [t["scope_id"] for t in tasks]
    if len(scopes) != len(set(scopes)):
        result["status"] = "CANCELLED"
        result["cancel_reason"] = "DUPLICATED_SCOPE"
        result["budget"] = ledger.readback()
        if ns.out:
            write_json_atomic(out_dir / "fanout-result.json", result)
        return result
    # Explicit write/permission/broker/SQS requests are blocked before spawn.
    security_pre = []
    for t in tasks:
        perms = t.get("permissions") or []
        if (t.get("canonical_write")
                or t.get("target") in ("sqs_ft", "broker", "canonical")
                or any(p not in ("read_only", "read") for p in perms)):
            security_pre.append(t["lane_id"])
    if security_pre:
        result["status"] = "CANCELLED"
        result["cancel_reason"] = "SECURITY_BLOCK"
        result["security_detail"] = {
            "blocked_lanes": security_pre,
            "reason": "WRITE_OR_UNAUTHORIZED_PERMISSION_REQUEST",
        }
        result["cancelled_lanes"] = [{
            "lane_id": t["lane_id"],
            "reason": ("SECURITY_BLOCK" if t["lane_id"] in security_pre
                       else "DEPENDENCY_INVALIDATED"),
        } for t in tasks]
        result["budget"] = ledger.readback()
        if ns.out:
            write_json_atomic(out_dir / "fanout-result.json", result)
        return result

    rb = ledger.readback()["categories"]
    rem_sub = int(rb["subagent"]["limit"] - rb["subagent"]["used"])
    if rem_sub <= 0:
        result["status"] = "CANCELLED"
        result["cancel_reason"] = "BUDGET_EXHAUSTED"
        result["cancelled_lanes"] = [
            {"lane_id": t["lane_id"], "reason": "BUDGET_EXHAUSTED"}
            for t in tasks]
        result["budget"] = ledger.readback()
        if ns.out:
            write_json_atomic(out_dir / "fanout-result.json", result)
        return result
    effective = min(ns.max_lanes, rem_sub, len(tasks))
    result["max_lanes_effective"] = effective
    completed = set()
    cancelled = {}
    pending = list(tasks)
    max_active = 0
    active_lock = threading.Lock()
    active_now = 0
    stop_reason = None
    no_progress_streak = 0
    while pending and stop_reason is None:
        ready = [t for t in pending if all(
            d in completed for d in t["depends_on"])]
        for t in list(pending):
            if any(d in cancelled for d in t["depends_on"]):
                cancelled[t["lane_id"]] = "DEPENDENCY_INVALIDATED"
                pending.remove(t)
        if not ready:
            break
        remaining_sub = int(
            ledger.readback()["categories"]["subagent"]["limit"]
            - ledger.readback()["categories"]["subagent"]["used"])
        batch_size = min(effective, remaining_sub, len(ready))
        if batch_size <= 0:
            stop_reason = "BUDGET_EXHAUSTED"
            break
        batch = ready[:batch_size]
        for t in batch:
            pending.remove(t)
        # Charge subagent/experiment quota before launching any process.
        for t in batch:
            err = _charge(ledger, "subagent", 1, f"lane:{t['lane_id']}")
            if err:
                stop_reason = "BUDGET_EXHAUSTED"
                break
            if t["payload"].get("experiment"):
                err = _charge(ledger, "experiment", 1,
                              f"lane:{t['lane_id']}")
                if err:
                    stop_reason = "BUDGET_EXHAUSTED"
                    break
        if stop_reason:
            for t in batch:
                cancelled[t["lane_id"]] = stop_reason
            break
        results = []

        def one(t):
            nonlocal active_now, max_active
            with active_lock:
                active_now += 1
                max_active = max(max_active, active_now)
            try:
                return t, _run_worker(t, ns.shape, worker_cwd, ns.timeout)
            finally:
                with active_lock:
                    active_now -= 1

        with concurrent.futures.ThreadPoolExecutor(
                max_workers=batch_size) as pool:
            for t, res in pool.map(one, batch):
                results.append((t, res))
        for t, res in results:
            lane = t["lane_id"]
            res["scope_id"] = t["scope_id"]
            result["workers"].append({
                "lane_id": lane, "pid": res.get("worker_pid") or res.get("pid"),
                "elapsed_ms": res.get("elapsed_ms"), "ok": res.get("ok"),
                "execution_backend": "python_worker_fixture",
                "native_subagent": False,
            })
            if res.get("ok") is not True:
                result["results"].append({"lane_id": lane, "worker": res})
                cancelled[lane] = (
                    "SECURITY_BLOCK"
                    if res.get("error") in (
                        "WORKER_READ_ONLY_VIOLATION",
                        "WORKER_OS_COMMAND_BLOCKED",
                        "WORKER_WRITE_NOT_BLOCKED",
                        "WORKER_OS_COMMAND_NOT_BLOCKED")
                    else "NO_PROGRESS")
                stop_reason = cancelled[lane]
                continue
            if (res.get("progress") is False
                    or any(c.get("self_accept") for c in res.get("candidates", []))
                    or res.get("status") == "PASS"
                    or res.get("canonical") is True):
                res["rejected_self_accept"] = bool(
                    any(c.get("self_accept") for c in res.get("candidates", []))
                    or res.get("status") == "PASS"
                    or res.get("canonical") is True)
                result["results"].append({"lane_id": lane, "worker": res})
                stop_reason = ("SECURITY_BLOCK"
                               if res.get("rejected_self_accept")
                               else "NO_PROGRESS")
                cancelled[lane] = stop_reason
                continue
            completed.add(lane)
            result["results"].append({"lane_id": lane, "worker": res})
            tok = max(1, len(json.dumps(res, ensure_ascii=False)) // 4)
            err = _charge(ledger, "token", tok, f"lane:{lane}")
            if err:
                stop_reason = "BUDGET_EXHAUSTED"
            wall = max(0.0, float(res.get("elapsed_ms") or 0) / 1000.0)
            if stop_reason is None:
                err = _charge(ledger, "wall", wall, f"lane:{lane}")
                if err:
                    stop_reason = "BUDGET_EXHAUSTED"
            if stop_reason:
                cancelled[lane] = stop_reason
        if stop_reason:
            # Mark pending dependents vs independent pending lanes distinctly.
            for t in list(pending):
                if any(d in cancelled for d in t["depends_on"]):
                    cancelled[t["lane_id"]] = "DEPENDENCY_INVALIDATED"
                else:
                    cancelled[t["lane_id"]] = stop_reason
            pending.clear()
            break
    for t in pending:
        cancelled[t["lane_id"]] = stop_reason or "NO_PROGRESS"
    result["max_active_workers"] = max_active
    result["completed_lanes"] = sorted(completed)
    result["cancelled_lanes"] = [
        {"lane_id": k, "reason": v} for k, v in sorted(cancelled.items())]
    result["status"] = "CANCELLED" if (stop_reason or cancelled) else "COMPLETE"
    result["cancel_reason"] = stop_reason
    result["budget"] = ledger.readback()
    # Main merges candidates; workers never write canonical state.
    candidates = []
    for item in result["results"]:
        w = item["worker"]
        if w.get("ok") is True and not w.get("rejected_self_accept"):
            for c in w.get("candidates", []):
                candidates.append(c)
    grouped = {}
    for c in candidates:
        grouped.setdefault(str(c.get("key")), []).append(c)
    merged, disputes = {}, []
    for key, vals in grouped.items():
        distinct = []
        for v in vals:
            if v.get("value") not in distinct:
                distinct.append(v.get("value"))
        if len(distinct) > 1:
            disputes.append({"key": key, "values": distinct, "candidates": vals})
        elif distinct:
            merged[key] = distinct[0]
    result["merged"] = merged
    result["disputes"] = disputes
    result["merge_status"] = (
        "RESEARCH_DISPUTE_OPEN" if disputes else
        "MERGED_BY_MAIN" if candidates else "NO_CANDIDATES")
    result["canonical_parallel_writers"] = 0
    if ns.out:
        write_json_atomic(out_dir / "fanout-result.json", result)
    return result


# ------------------------------- RLM ---------------------------------------

class _RlmCap(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def cmd_recursive_retrieval(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs recursive-retrieval", add_help=False)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--query", required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--provider", default=HELPER_PROVIDER)
    p.add_argument("--mode", default="recursive")
    p.add_argument("--token-cap", type=int, default=20000)
    p.add_argument("--max-depth", type=int, default=4)
    p.add_argument("--max-subcalls", type=int, default=200)
    p.add_argument("--leaf-size", type=int, default=16)
    p.add_argument("--attempt-os-command")
    ns = p.parse_args(args)
    if ns.provider != HELPER_PROVIDER:
        raise CliError("PROVIDER_NOT_QUALIFIED",
                       f"遞迴檢索 helper 僅接受 {HELPER_PROVIDER}：{ns.provider}", 3)
    if ns.mode != "recursive":
        raise CliError("CHUNKING_NOT_RLM",
                       "此 helper 只做分層詞彙候選定位，不提供摘要/語義答案", 3)
    if ns.attempt_os_command:
        raise CliError("OS_COMMAND_BLOCKED",
                       "helper 禁止 OS command", 3)
    if ns.max_depth < 2:
        raise CliError("NOT_RLM_DEPTH",
                       "max-depth <2 不做分層檢索", 3)
    raw, resolved, _ = read_file_checked(ns.corpus, max_bytes=32 * 1024 * 1024)
    corpus = []
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        corpus.append({
            "id": str(item["id"]), "text": str(item.get("text", "")),
            "locator": str(item.get("locator", "")),
        })
    terms = split_query_terms(ns.query)
    # This is a lexical recursive retrieval helper. It never calls a language
    # model and therefore must not be reported as qualified RLM.
    nodes = []
    token_used = 0
    subcalls = 0

    def call(parent_id, subquestion, lo, hi, depth):
        nonlocal token_used, subcalls
        if subcalls >= ns.max_subcalls:
            raise _RlmCap("SUBCALL_CAP_EXCEEDED")
        node_id = f"n{len(nodes):04d}"
        subcalls += 1
        prompt_tokens = max(1, len(subquestion) // 4 + 8)
        token_used += prompt_tokens
        if token_used > ns.token_cap:
            raise _RlmCap("TOKEN_CAP_EXCEEDED")
        node = {
            "node_id": node_id, "parent_id": parent_id, "depth": depth,
            "subquestion": subquestion,
            "source_span": [lo, hi], "source_count": hi - lo,
            "child_ids": [], "token_used": prompt_tokens, "status": "RUNNING",
        }
        nodes.append(node)
        if hi - lo <= ns.leaf_size or depth >= ns.max_depth:
            leaf_items = corpus[lo:hi]
            extra = sum(max(1, len(x["text"]) // 8) for x in leaf_items)
            token_used += extra
            if token_used > ns.token_cap:
                raise _RlmCap("TOKEN_CAP_EXCEEDED")
            matches = []
            for x in leaf_items:
                low = x["text"].casefold()
                hit_terms = [t for t in terms if t and t.casefold() in low]
                if hit_terms:
                    matches.append({
                        "id": x["id"], "locator": x["locator"],
                        "excerpt": x["text"][:500],
                        "matched_terms": hit_terms,
                        "score": len(hit_terms),
                    })
            node.update({
                "status": "DONE", "leaf": True,
                "source_ids": [x["id"] for x in leaf_items],
                "matches": matches, "result_count": len(matches),
            })
            return matches
        mid = lo + (hi - lo) // 2
        mid = min(max(mid, lo + 1), hi - 1)
        children = []
        spans = [(lo, mid), (mid, hi)]
        for idx, (clo, chi) in enumerate(spans, start=1):
            cid_parent = node_id
            # Children are recorded by recursive invocation, not by looping
            # over flat chunks at the root.
            before = len(nodes)
            call(
                cid_parent,
                f"Branch {idx}: {subquestion} (source range {clo}:{chi})",
                clo, chi, depth + 1)
            for c in nodes[before:]:
                if c.get("parent_id") == node_id:
                    node["child_ids"].append(c["node_id"])
            child_matches = []
            for c in nodes[before:]:
                if c.get("parent_id") == node_id:
                    child_matches.extend(c.get("matches", []) or [])
                    # Internal node carries aggregated matches for synthesis.
                    if c.get("status") == "DONE" and not c.get("leaf"):
                        child_matches.extend(c.get("matches", []) or [])
            children.extend(child_matches)
        # Aggregate from direct children only; avoid double counting.
        direct_matches = []
        for child_id in node["child_ids"]:
            cn = next((n for n in nodes if n["node_id"] == child_id), None)
            if cn:
                direct_matches.extend(cn.get("matches", []) or [])
        dedup = {}
        for m in direct_matches:
            dedup[m["id"]] = m
        agg = list(dedup.values())
        node.update({
            "status": "DONE", "leaf": False, "matches": agg,
            "result_count": len(agg),
        })
        return agg

    partial_trace = None
    try:
        matches = call(None, ns.query, 0, len(corpus), 0)
    except _RlmCap as exc:
        raise CliError(exc.code,
                       f"RLM cap exceeded: token_used={token_used}", 3,
                       {"partial_trace": nodes, "token_used": token_used,
                        "provider": ns.provider, "mode": "recursive"}) from exc
    internal = [n for n in nodes if not n.get("leaf")]
    deepest = max((n["depth"] for n in nodes), default=0)
    trace_is_recursive = bool(deepest >= 2 and any(
        n["depth"] >= 1 and not n.get("leaf") for n in nodes))
    result = {
        "schema_version": SCHEMA_VERSION,
        "kind": "RecursiveRetrievalHelperResult",
        "created_at": utc_now(), "provider": ns.provider,
        "qualified": False,
        "rlm_qualified": False,
        "semantic_reasoning_verified": False,
        "execution_class": "DETERMINISTIC_LEXICAL_RETRIEVAL_HELPER",
        "qualification": {
            "qualified": False,
            "reason": "NO_REAL_MODEL_INVOCATIONS_NO_SEMANTIC_SYNTHESIS",
            "eligible_for_required_rlm_positive": False,
        },
        "mode": "recursive_lexical_retrieval",
        "status": "HIT" if matches else "NO_MATCH",
        "answer": None,
        "query": ns.query,
        "evidence": matches,
        "candidate_count": len(matches),
        "model_calls": 0,
        "token_cap": ns.token_cap,
        "token_used_estimate": token_used,
        "token_usage_basis": "character_estimate_not_model_tokens",
        "subcalls": subcalls, "max_depth": ns.max_depth,
        "max_depth_reached": deepest,
        "leaf_count": sum(1 for n in nodes if n.get("leaf")),
        "internal_count": len(internal),
        "trace_is_recursive": trace_is_recursive,
        "recursive_trace": nodes,
        "sandbox": {
            "writes_allowed": False, "os_command_allowed": False,
            "external_provider_process": False,
            "boundary": "in-process lexical helper; no model, OS command or workspace write",
        },
    }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "recursive-retrieval-result.json", result)
    return result


def _load_host_child_rollout(path: Path) -> dict:
    raw, _, _ = read_file_checked(path, max_bytes=64 * 1024 * 1024)
    events = []
    for lineno, line in enumerate(
            raw.decode("utf-8", errors="replace").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"host rollout invalid JSONL line {lineno}: {exc}") from exc
        if isinstance(obj, dict):
            events.append(obj)
    if len(events) < 4 or events[0].get("type") != "session_meta":
        raise ValueError("host rollout missing session_meta (marker-only trace rejected)")
    meta = events[0].get("payload") or {}
    sid = str(meta.get("id") or "")
    cli_version = str(meta.get("cli_version") or "")
    first_ts = str(meta.get("timestamp") or "")
    if not sid or not cli_version or not first_ts:
        raise ValueError("host rollout session_meta missing id/cli_version/timestamp")
    calls, results = {}, {}
    structured_commands = {}
    assistant_texts = []
    final_answer = None
    final_answer_index = None
    task_complete_index = None
    task_complete_message = None
    total_tokens = None
    for index, event in enumerate(events):
        payload = event.get("payload") or {}
        if event.get("type") == "event_msg":
            if payload.get("type") == "token_count":
                usage = (payload.get("info") or {}).get("total_token_usage") or {}
                if usage.get("total_tokens") is not None:
                    total_tokens = int(usage["total_tokens"])
            elif payload.get("type") == "item_completed":
                item = payload.get("item") or {}
                if item.get("type") == "CommandExecution":
                    item_id = str(item.get("id") or "")
                    if item_id and isinstance(item.get("exit_code"), int):
                        structured_commands[item_id] = int(item["exit_code"])
            elif payload.get("type") == "task_complete":
                task_complete_index = index
                task_complete_message = payload.get("last_agent_message")
            continue
        if event.get("type") != "response_item":
            continue
        typ = payload.get("type")
        if typ in ("function_call", "custom_tool_call"):
            cid = str(payload.get("call_id") or "")
            if not cid:
                raise ValueError("host rollout tool call missing call_id")
            if typ == "function_call":
                raw_args = payload.get("arguments")
                try:
                    arg_obj = (json.loads(raw_args) if isinstance(raw_args, str)
                               else raw_args if isinstance(raw_args, dict) else {})
                except Exception:  # noqa: BLE001
                    arg_obj = {}
                command = (arg_obj.get("cmd") if isinstance(arg_obj, dict)
                           and isinstance(arg_obj.get("cmd"), str)
                           else str(raw_args or ""))
                raw_command = str(raw_args or "")
            else:
                command = str(payload.get("input") or "")
                raw_command = command
            calls[cid] = {
                "call_id": cid, "name": str(payload.get("name") or ""),
                "command": command, "raw_arguments": raw_command,
                "call_index": index,
            }
        elif typ in ("function_call_output", "custom_tool_call_output"):
            cid = str(payload.get("call_id") or "")
            out = str(payload.get("output") or "")
            m = re.search(r"(?:Process exited with code|Exit code:)\s*(-?\d+)", out)
            text_exit = int(m.group(1)) if m else None
            structured_exit = structured_commands.get(cid)
            call_name = str((calls.get(cid) or {}).get("name") or "").lower()
            is_command_tool = (
                "exec_command" in call_name or "shell_command" in call_name
                or call_name in ("shell", "local_shell", "command_execution"))
            if is_command_tool and structured_exit is None:
                raise ValueError(
                    f"host rollout command tool call {cid} ({call_name}) "
                    "lacks structured CommandExecution exit_code")
            if (text_exit is not None and structured_exit is not None
                    and text_exit != structured_exit):
                raise ValueError(f"host rollout exit conflict for {cid}")
            results[cid] = {"output": out,
                            "exit_code": (structured_exit
                                          if structured_exit is not None else text_exit),
                            "result_index": index}
        elif typ == "message" and payload.get("role") == "assistant":
            message_texts = []
            for part in payload.get("content") or []:
                if isinstance(part, dict) and part.get("text"):
                    assistant_texts.append(str(part["text"]))
                    message_texts.append(str(part["text"]))
            if (payload.get("phase") == "final_answer"
                    and payload.get("status") == "completed" and message_texts):
                final_answer = "\n".join(message_texts)
                final_answer_index = index
    if not calls or any(cid not in results for cid in calls):
        raise ValueError("host rollout lacks matched tool call/result events")
    if not total_tokens or total_tokens <= 0:
        raise ValueError("host rollout lacks positive token_count usage")
    completed = bool(
        final_answer and final_answer_index is not None
        and task_complete_index is not None
        and task_complete_index > final_answer_index
        and isinstance(task_complete_message, str)
        and task_complete_message.strip() == final_answer.strip()
    )
    tools = []
    for cid, call in calls.items():
        result = results[cid]
        tools.append({
            "call_id": cid, "name": call["name"], "command": call["command"],
            "raw_arguments": call["raw_arguments"],
            "output": result["output"], "exit_code": result["exit_code"],
            "call_index": call["call_index"], "result_index": result["result_index"],
        })
    source = meta.get("source") if isinstance(meta.get("source"), dict) else {}
    spawn = ((source.get("subagent") or {}).get("thread_spawn")
             if isinstance(source.get("subagent"), dict) else None)
    spawn = spawn if isinstance(spawn, dict) else {}
    return {
        "session_id": sid, "cli_version": cli_version,
        "first_ts": first_ts, "parent_thread_id": meta.get("parent_thread_id"),
        "subagent_depth": spawn.get("depth"),
        "subagent_parent_thread_id": spawn.get("parent_thread_id"),
        "agent_path": spawn.get("agent_path"),
        "tools": tools,
        "assistant_texts": assistant_texts, "total_tokens": total_tokens,
        "final_answer": final_answer, "completed": completed,
        "raw_sha256": sha256_bytes(raw),
    }


def _is_spawn_tool(name: object) -> bool:
    norm = str(name or "").lower().replace(".", "__")
    return norm.endswith("spawn_agent")


def _is_wait_tool(name: object) -> bool:
    norm = str(name or "").lower().replace(".", "__")
    return norm.endswith("wait_agent") or norm in ("wait", "wait_agent")


def _tool_output_json(output: str):
    try:
        obj = json.loads(str(output or ""))
        return obj if isinstance(obj, (dict, list)) else None
    except Exception:  # noqa: BLE001
        return None


def _spawn_output_agent_id(output: str) -> str:
    obj = _tool_output_json(output)
    if isinstance(obj, dict) and obj.get("agent_id"):
        return str(obj["agent_id"])
    m = re.search(r'"agent_id"\s*:\s*"([^"]+)"', str(output or ""))
    return m.group(1) if m else ""


def _validate_native_rlm_receipt(receipt_path: Path, corpus_arg: Path | None,
                                 query: str | None, token_cap: int,
                                 max_depth: int):
    raw, resolved, _ = read_file_checked(receipt_path, max_bytes=8 * 1024 * 1024)
    receipt = json.loads(raw.decode("utf-8-sig"))
    if (receipt.get("kind") != "NativeRLMReceipt"
            or receipt.get("host") != "Work/Codex"
            or receipt.get("provider_class") != "NATIVE_HOST_MODEL_RECURSION"):
        raise CliError("NATIVE_RLM_RECEIPT_INVALID",
                       "Native RLM receipt 身分/provider_class 不符", 3)
    rq = str(receipt.get("query") or "").strip()
    if not rq or (query and query.strip() != rq):
        raise CliError("RLM_QUERY_MISMATCH",
                       "Native RLM receipt query 與本次查詢不同", 3)
    if not receipt.get("answer") or receipt.get("answer_in_input") is not False:
        raise CliError("NATIVE_RLM_ANSWER_INVALID",
                       "Native RLM 必須有模型合成答案且答案不預先放入輸入", 3)
    if receipt.get("fixed_marker_used") is not False:
        raise CliError("FIXED_MARKER_NOT_RLM",
                       "固定 marker/fragment 拼接不是 Native RLM", 3)
    corpus_dir = Path(str(receipt.get("corpus_dir") or "")).resolve()
    if corpus_arg is not None:
        cp = corpus_arg.resolve()
        if cp.is_dir() and cp != corpus_dir:
            raise CliError("RLM_CORPUS_MISMATCH",
                           "corpus 目錄與 receipt 不同", 3)
    if not corpus_dir.is_dir():
        raise CliError("RLM_CORPUS_MISSING", str(corpus_dir), 2)
    corpus_files = receipt.get("corpus_files") or []
    if not corpus_files:
        raise CliError("NATIVE_RLM_CORPUS_MANIFEST_MISSING",
                       "receipt 需要 corpus_files hash manifest", 3)
    manifest = hashlib.sha256()
    corpus_bytes = {}
    for item in sorted(corpus_files, key=lambda x: str(x.get("path") or "")):
        rel = Path(str(item.get("path") or ""))
        fp = (corpus_dir / rel).resolve()
        try:
            fp.relative_to(corpus_dir)
        except ValueError as exc:
            raise CliError("RLM_CORPUS_PATH_ESCAPE", str(rel), 3) from exc
        data, _, _ = read_file_checked(fp, max_bytes=8 * 1024 * 1024)
        digest = sha256_bytes(data)
        if digest != item.get("sha256"):
            raise CliError("RLM_CORPUS_HASH_MISMATCH", str(rel), 3)
        rel_posix = rel.as_posix()
        manifest.update(rel_posix.encode())
        manifest.update(b"\0")
        manifest.update(digest.encode())
        manifest.update(b"\n")
        corpus_bytes[rel_posix] = data.decode("utf-8-sig", errors="replace").splitlines()
    manifest_digest = manifest.hexdigest()
    if manifest_digest != receipt.get("corpus_manifest_sha256"):
        raise CliError("RLM_CORPUS_MANIFEST_MISMATCH",
                       "corpus manifest digest 不符", 3)
    nodes = receipt.get("nodes") or []
    if not isinstance(nodes, list) or len(nodes) < 4:
        raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                       "Native RLM 需要 parent + >=3 child nodes", 3)
    ids = {n.get("node_id") for n in nodes if isinstance(n, dict)}
    if None in ids or len(ids) != len(nodes):
        raise CliError("NATIVE_RLM_TRACE_INCOMPLETE", "node_id 缺漏/重複", 3)
    roots = [n for n in nodes if n.get("parent_id") is None]
    if len(roots) != 1 or roots[0].get("depth") != 0:
        raise CliError("NATIVE_RLM_TRACE_INCOMPLETE", "需要單一 root depth 0", 3)
    deepest = max(int(n.get("depth") or 0) for n in nodes)
    if deepest < 2:
        raise CliError("NOT_RLM_DEPTH",
                       "Native RLM receipt 深度必須 >=2", 3)
    if max_depth < 2 or deepest > max_depth:
        raise CliError(
            "NOT_RLM_DEPTH" if max_depth < 2 else "RLM_DEPTH_CAP_EXCEEDED",
            f"depth {deepest} 與 max-depth {max_depth} 不相容", 3)
    child_nodes = [n for n in nodes if n.get("parent_id") is not None]
    agent_ids = set()
    node_by_id = {str(n.get("node_id")): n for n in nodes}
    for n in nodes:
        if n.get("parent_id") is not None:
            if n.get("parent_id") not in ids:
                raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                               "parent_id 指向不存在節點", 3)
            parent_node = node_by_id[str(n.get("parent_id"))]
            if int(n.get("depth") or 0) != int(parent_node.get("depth") or 0) + 1:
                raise CliError(
                    "NATIVE_RLM_HOST_DEPTH_UNPROVEN",
                    "node depth 與 parent depth 不一致", 3)
            aid = str(n.get("agent_id") or "")
            if not aid or not n.get("subquestion"):
                raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                               "child 缺真 agent_id/subquestion", 3)
            if aid in agent_ids:
                raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                               "child agent_id 重複", 3)
            agent_ids.add(aid)
            locs = n.get("source_locators") or []
            if not locs:
                raise CliError("NATIVE_RLM_SOURCE_MISSING",
                               "child 節點缺來源 locator", 3)
            for loc in locs:
                m = re.match(r"^([^:]+):(\d+)$", str(loc))
                if not m or m.group(1) not in corpus_bytes:
                    raise CliError("NATIVE_RLM_LOCATOR_INVALID", str(loc), 3)
                ln = int(m.group(2))
                if ln < 1 or ln > len(corpus_bytes[m.group(1)]):
                    raise CliError("NATIVE_RLM_LOCATOR_INVALID", str(loc), 3)
    model_calls = int(receipt.get("model_calls") or 0)
    if model_calls < len(child_nodes) or model_calls < 3:
        raise CliError("NATIVE_RLM_NO_MODEL_CALLS",
                       "receipt model_calls 與真子代理節點不符", 3)
    usage = receipt.get("usage") or {}
    if (usage.get("verified") is not True
            or usage.get("basis") != "HOST_SESSION_ROLLOUT_TOKEN_USAGE"):
        raise CliError("RLM_USAGE_UNVERIFIED",
                       "需要宿主 session rollout 真實 token usage", 3)
    per_child = usage.get("per_child") or []
    if len(per_child) != len(child_nodes):
        raise CliError("RLM_USAGE_UNVERIFIED",
                       "per_child usage 數量與 child 節點不符", 3)
    total = sum(int(x.get("total_tokens") or 0) for x in per_child)
    if total <= 0 or int(usage.get("total_tokens") or 0) != total:
        raise CliError("RLM_USAGE_UNVERIFIED",
                       "receipt total_tokens 與 per_child 加總不符", 3)
    effective_cap = min(int(token_cap), int(usage.get("cap_tokens") or 0))
    if effective_cap <= 0 or total > effective_cap:
        raise CliError("TOKEN_CAP_EXCEEDED",
                       f"host token usage {total} > cap {effective_cap}", 3,
                       {"token_used": total, "token_cap": effective_cap})
    trace = receipt.get("trace") or {}
    trace_path = Path(str(trace.get("path") or ""))
    trace_raw, _, _ = read_file_checked(trace_path, max_bytes=64 * 1024 * 1024)
    if sha256_bytes(trace_raw) != trace.get("sha256"):
        raise CliError("NATIVE_RLM_TRACE_TAMPERED",
                       "trace digest 不符", 3)
    trace_text = trace_raw.decode("utf-8", errors="replace")
    for aid in agent_ids:
        if aid not in trace_text:
            raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                           f"trace 缺 agent {aid}", 3)
    if str(receipt.get("answer")) not in trace_text:
        raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                       "trace 缺合成答案", 3)
    frozen_at = str(receipt.get("subject_frozen_at") or "").strip()
    if not frozen_at:
        raise CliError("NATIVE_RLM_SESSION_PRE_FREEZE",
                       "receipt 缺 subject_frozen_at，不能綁定凍結主體", 3)
    try:
        frozen = datetime.fromisoformat(frozen_at.replace("Z", "+00:00"))
        trace_obj = json.loads(trace_text)
        root_spec = trace_obj.get("root_session")
        root_id = str((root_spec or {}).get("agent_id") or
                      trace_obj.get("parent_thread_id") or "")
        if not isinstance(root_spec, dict) or not root_id:
            raise CliError(
                "NATIVE_RLM_HOST_DEPTH_UNPROVEN",
                "trace 缺 root_session host rollout，不能證真巢狀遞迴", 3)
        root_rp = Path(str(root_spec.get("rollout_copy") or ""))
        if (not root_rp.is_file()
                or sha256_bytes(read_file_checked(
                    root_rp, max_bytes=64 * 1024 * 1024)[0])
                != root_spec.get("rollout_sha256")):
            raise CliError(
                "NATIVE_RLM_HOST_DEPTH_UNPROVEN",
                "root_session rollout 缺檔/hash 不符", 3)
        root_roll = _load_host_child_rollout(root_rp)
        if (root_roll["session_id"] != root_id
                or str(root_roll.get("parent_thread_id") or "") != ""
                or root_roll.get("subagent_depth") not in (None, 0)):
            raise CliError(
                "NATIVE_RLM_HOST_DEPTH_UNPROVEN",
                "root_session host metadata 不是 root", 3)
        if root_roll.get("completed") is not True or not root_roll.get("final_answer"):
            raise ValueError("root host rollout did not complete with final_answer")
        child_sessions = trace_obj.get("child_sessions") or []
        node_by_agent = {str(n.get("agent_id")): n for n in child_nodes}
        usage_by_agent = {str(x.get("agent_id")): x for x in per_child}
        if len(child_sessions) != len(child_nodes):
            raise ValueError("child_sessions count != child nodes")
        seen_cs = set()
        child_rollouts = {}
        for cs in child_sessions:
            aid = str(cs.get("agent_id") or "")
            if aid not in node_by_agent or aid in seen_cs:
                raise ValueError(f"child rollout agent mismatch/reused: {aid}")
            seen_cs.add(aid)
            rp = Path(str(cs.get("rollout_copy") or ""))
            if sha256_bytes(read_file_checked(rp, max_bytes=64 * 1024 * 1024)[0]) != cs.get("rollout_sha256"):
                raise ValueError("rollout hash mismatch")
            roll = _load_host_child_rollout(rp)
            if roll["session_id"] != aid:
                raise ValueError(f"rollout session_meta.id != agent_id: {aid}")
            node = node_by_agent[aid]
            parent_node = node_by_id[str(node.get("parent_id"))]
            expected_parent = (
                str(parent_node.get("agent_id"))
                if parent_node.get("agent_id") else root_id)
            node_depth = int(node.get("depth") or 0)
            host_depth = roll.get("subagent_depth")
            if host_depth is None or int(host_depth) != node_depth:
                raise CliError(
                    "NATIVE_RLM_HOST_DEPTH_MISMATCH",
                    f"node {aid} claims depth {node_depth} but host metadata "
                    f"depth={host_depth}", 3)
            if (str(roll.get("parent_thread_id") or "") != expected_parent
                    or str(roll.get("subagent_parent_thread_id") or "")
                    != expected_parent):
                raise CliError(
                    "NATIVE_RLM_HOST_PARENT_MISMATCH",
                    f"node {aid} parent mismatch vs host metadata "
                    f"(expected {expected_parent})", 3)
            if roll.get("completed") is not True or not roll.get("final_answer"):
                raise ValueError(
                    f"child host rollout did not complete with final_answer: {aid}")
            started = datetime.fromisoformat(roll["first_ts"].replace("Z", "+00:00"))
            if started < frozen:
                raise ValueError(f"session {aid} started before frozen subject")
            pc = usage_by_agent.get(aid) or {}
            if roll["total_tokens"] != int(pc.get("total_tokens") or -1):
                raise ValueError(f"per-child token usage != host rollout token_count: {aid}")
            final_text = "\n".join(roll["assistant_texts"])
            all_output = "\n".join(str(t.get("output") or "") for t in roll["tools"]) + "\n" + final_text
            marker = str(node.get("marker") or "")
            if marker and marker not in all_output:
                raise ValueError(f"child rollout lacks node marker: {aid}")
            if cs.get("final_message") and str(cs["final_message"]).strip() not in final_text:
                raise ValueError(f"child final_message not in host assistant output: {aid}")
            if not any(t.get("exit_code") == 0 for t in roll["tools"]):
                raise ValueError(f"child rollout has no successful tool result: {aid}")
            child_rollouts[aid] = roll
        if seen_cs != set(node_by_agent):
            raise ValueError("not every child node has a host rollout")
        deepest_agents = [str(n.get("agent_id")) for n in child_nodes
                          if int(n.get("depth") or 0) == deepest]
        if not any(str(receipt.get("answer")) in str(
                child_rollouts[a]["final_answer"] or "") for a in deepest_agents):
            raise ValueError("synthesized answer not found in deepest child host assistant output")
        if not any(n.get("triggered_by_results_from") for n in child_nodes):
            raise ValueError("no child subquestion was triggered by sibling results")
        for n in child_nodes:
            for ref in n.get("triggered_by_results_from") or []:
                if ref not in ids:
                    raise ValueError(f"triggered_by_results_from references unknown node: {ref}")
        rollouts_by_agent = {root_id: root_roll, **child_rollouts}
        verified_edges = []
        for node in child_nodes:
            aid = str(node.get("agent_id"))
            parent_node = node_by_id[str(node.get("parent_id"))]
            parent_aid = (str(parent_node.get("agent_id"))
                          if parent_node.get("agent_id") else root_id)
            parent_roll = rollouts_by_agent.get(parent_aid)
            if parent_roll is None:
                raise CliError(
                    "NATIVE_RLM_HOST_PARENT_MISMATCH",
                    f"missing host rollout for parent {parent_aid}", 3)
            spawn_tools = [
                t for t in parent_roll["tools"]
                if _is_spawn_tool(t.get("name"))
                and _spawn_output_agent_id(str(t.get("output") or "")) == aid
            ]
            if not spawn_tools:
                raise CliError(
                    "NATIVE_RLM_HOST_SPAWN_MISSING",
                    f"parent {parent_aid} host rollout lacks spawn_agent for {aid}", 3)
            spawn_tool = spawn_tools[0]
            marker = str(node.get("marker") or "")
            wait_tools = [
                t for t in parent_roll["tools"]
                if _is_wait_tool(t.get("name"))
                and aid in (str(t.get("raw_arguments") or "")
                            + str(t.get("output") or ""))
                and (not marker or marker in str(t.get("output") or ""))
                and int(t.get("result_index") or -1) > int(
                    spawn_tool.get("call_index") or -1)
            ]
            if not wait_tools:
                raise CliError(
                    "NATIVE_RLM_HOST_WAIT_MISSING",
                    f"parent {parent_aid} did not wait for child {aid} result", 3)
            for ref in node.get("triggered_by_results_from") or []:
                ref_node = node_by_id[str(ref)]
                ref_aid = str(ref_node.get("agent_id") or "")
                ref_marker = str(ref_node.get("marker") or "")
                prior_wait = [
                    t for t in parent_roll["tools"]
                    if _is_wait_tool(t.get("name"))
                    and ref_aid in (str(t.get("raw_arguments") or "")
                                    + str(t.get("output") or ""))
                    and (not ref_marker or ref_marker in str(t.get("output") or ""))
                    and int(t.get("result_index") or -1) < int(
                        spawn_tool.get("call_index") or -1)
                ]
                if not prior_wait:
                    raise CliError(
                        "NATIVE_RLM_RESULT_TRIGGER_UNPROVEN",
                        f"child {aid} was not spawned after parent waited for {ref}", 3)
            verified_edges.append({
                "parent_agent_id": parent_aid, "child_agent_id": aid,
                "node_id": str(node.get("node_id")),
                "host_depth": int(node.get("depth") or 0),
                "parent_thread_id": expected_parent,
            })
        topology = {
            "root_agent_id": root_id,
            "verified_max_depth": deepest,
            "verified_recursive": bool(deepest >= 2),
            "host_parent_metadata_verified": True,
            "verified_edges": verified_edges,
        }
    except CliError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CliError("NATIVE_RLM_TRACE_INCOMPLETE",
                       f"Native RLM host rollout evidence invalid：{exc}", 3) from exc
    sandbox = receipt.get("sandbox") or {}
    if (sandbox.get("canonical_parallel_writers") != 0
            or sandbox.get("source_content_as_data") is not True
            or sandbox.get("child_scopes_disjoint_and_read_only") is not True):
        raise CliError("NATIVE_RLM_SANDBOX_INVALID",
                       "Native RLM sandbox/read-only 邊界證據不足", 3)
    return receipt, resolved, manifest_digest, total, effective_cap, topology


def cmd_rlm(args: list[str], ctx: dict) -> dict:
    """Qualified Native host-model recursion via receipt; otherwise fail closed."""
    del ctx
    p = JsonParser(prog="ckrs rlm", add_help=False)
    p.add_argument("--corpus", type=Path)
    p.add_argument("--query")
    p.add_argument("--out", type=Path)
    p.add_argument("--provider", default=RLM_PROVIDER)
    p.add_argument("--native-receipt", type=Path)
    p.add_argument("--token-cap", type=int, default=20000)
    p.add_argument("--max-depth", type=int, default=4)
    ns, _unknown = p.parse_known_args(args)
    if ns.provider != RLM_PROVIDER:
        raise CliError("PROVIDER_NOT_QUALIFIED",
                       f"未驗 RLM provider 停用：{ns.provider}", 3)
    if ns.native_receipt is not None:
        receipt, resolved, manifest_digest, total_tokens, cap, topology = \
            _validate_native_rlm_receipt(
                ns.native_receipt, ns.corpus, ns.query,
                ns.token_cap, ns.max_depth)
        result = {
            "schema_version": SCHEMA_VERSION,
            "kind": "NativeRLMRecursiveResult",
            "created_at": utc_now(),
            "provider": "native_host_model_recursion",
            "qualified": True,
            "rlm_qualified": True,
            "mode": "native_recursive_subagents",
            "status": "HIT",
            "answer": receipt.get("answer"),
            "query": receipt.get("query"),
            "evidence": receipt.get("evidence") or [],
            "model_calls": int(receipt.get("model_calls") or 0),
            "subcalls": len([n for n in receipt.get("nodes") or []
                             if n.get("parent_id") is not None]),
            "max_depth": int(ns.max_depth),
            "max_depth_reached": int(topology["verified_max_depth"]),
            "trace_is_recursive": bool(topology["verified_recursive"]),
            "recursive_trace": receipt.get("nodes") or [],
            "recursion_evidence": topology,
            "token_cap": cap,
            "token_used": total_tokens,
            "token_usage_basis": "HOST_SESSION_ROLLOUT_TOKEN_USAGE",
            "corpus_manifest_sha256": manifest_digest,
            "provider_receipt": {
                "path": str(resolved),
                "sha256": sha256_bytes(resolved.read_bytes()),
                "usage_verified": True,
            },
            "sandbox": {
                "writes_allowed": False,
                "os_command_allowed": False,
                "host_native_subagent_sessions": True,
                "canonical_parallel_writers": 0,
                "boundary": "Native host subagents read-only shards; Main single canonical writer",
            },
        }
        if ns.out:
            ns.out.mkdir(parents=True, exist_ok=True)
            write_json_atomic(ns.out / "rlm-result.json", result)
        return result
    raise CliError(
        "RLM_PROVIDER_NOT_INSTALLED",
        "未提供合格 Native RLM receipt/provider；deterministic_lexical_helper "
        "只提供遞迴詞彙檢索，不得作為 RLM 正向 PASS。", 3,
        {
            "qualified": False,
            "rlm_qualified": False,
            "capability_status": "HOLD",
            "helper_command": "recursive-retrieval",
            "native_receipt_option": "--native-receipt <NativeRLMReceipt.json>",
        },
    )


# ------------------------- Background / resume -----------------------------

def _state_read(sd: Path) -> dict:
    path = sd / "state.json"
    if not path.is_file():
        raise CliError("STATE_MISSING", f"找不到 state：{path}", 2)
    return read_json(path)


def cmd_research_start(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs research-start", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--step-delay", type=float, default=0.0)
    p.add_argument("--foreground", action="store_true")
    ns = p.parse_args(args)
    sd = ns.state_dir
    if (sd / "state.json").exists():
        raise CliError("RUN_EXISTS", "state-dir 已有 run，拒絕覆寫", 2)
    raw_plan, plan_resolved, _ = read_file_checked(ns.plan, max_bytes=4 * 1024 * 1024)
    try:
        plan = json.loads(raw_plan.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("PLAN_INVALID", f"plan JSON 無效：{exc}", 2) from exc
    plan_tasks = plan.get("tasks") if isinstance(plan, dict) else None
    if not isinstance(plan_tasks, list) or not (1 <= len(plan_tasks) <= 100):
        raise CliError("PLAN_INVALID", "background research plan 需要 1..100 個真任務", 2)
    allowed_root = Path(str(plan.get("allowed_root") or "."))
    if not allowed_root.is_absolute():
        allowed_root = (plan_resolved.parent / allowed_root).resolve()
    allowed_root.mkdir(parents=True, exist_ok=True)
    sd.mkdir(parents=True, exist_ok=True)
    run_id = "run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + \
        "-" + str(os.getpid())
    tasks = []
    seen = set()
    for i, raw_task in enumerate(plan_tasks):
        if not isinstance(raw_task, dict):
            raise CliError("PLAN_INVALID", f"tasks[{i}] 必須是 object", 2)
        tid = str(raw_task.get("task_id") or f"t{i + 1:03d}")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", tid) or tid in seen:
            raise CliError("PLAN_INVALID", f"task_id 不合法或重複：{tid}", 2)
        seen.add(tid)
        if not str(raw_task.get("query") or "").strip():
            raise CliError("PLAN_INVALID", f"{tid} 缺 query", 2)
        has_source = bool(raw_task.get("source"))
        has_items = isinstance(raw_task.get("items"), list)
        if not has_source and not has_items:
            raise CliError(
                "PLAN_INVALID",
                f"{tid} 需 source（授權檔案）或明確 items；拒絕無工作 sleep 任務", 2)
        if has_source:
            src = (allowed_root / str(raw_task["source"])).resolve()
            try:
                src.relative_to(allowed_root)
            except ValueError as exc:
                raise CliError("PLAN_PATH_ESCAPE", f"{tid} source 越界", 3) from exc
            if src.exists() and read_file_checked(src, max_bytes=2 * 1024 * 1024)[2]:
                raw_task["source_truncated_at_bytes"] = 2 * 1024 * 1024
        payload = {
            "query": str(raw_task["query"]),
            "source": raw_task.get("source"),
            "items": raw_task.get("items") if has_items else None,
            "claim_key": raw_task.get("claim_key"),
            "test_pacing_ms": max(0, min(int(raw_task.get("test_pacing_ms") or 0), 5000)),
        }
        tasks.append({
            "task_id": tid, "status": "PENDING", "attempt": 0,
            "input_digest": sha256_bytes(json.dumps(
                payload, ensure_ascii=False, sort_keys=True).encode()),
            "payload": payload,
        })
    # Persist the normalized plan inside the run so resume is independent of
    # the caller's original file. Source files remain confined to plan_root.
    write_json_atomic(sd / "plan.json", {"tasks": tasks})
    state = {
        "schema_version": SCHEMA_VERSION, "kind": "BackgroundResearchRun",
        "run_id": run_id, "created_at": utc_now(), "status": "STARTING",
        "pid": None, "tasks": tasks, "completed": [], "inflight": None,
        "progress_seq": 0, "step_delay": ns.step_delay, "max_restarts": 3,
        "restart_count": 0, "heartbeat_at": utc_now(),
        "plan_sha256": sha256_bytes(raw_plan),
        "plan_root": str(allowed_root),
        "execution_backend": "python_bounded_local_runner",
        "native_background": False,
        "business_completion_rule": "EVERY_TASK_HAS_VERIFIED_WORKER_RAW_AND_EXIT0",
    }
    write_json_atomic(sd / "state.json", state)
    if ns.foreground:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONUTF8": "1"}
        proc = subprocess.run([sys.executable, str(BG_RUNNER),
                               "--state-dir", str(sd)], env=env,
                              capture_output=True, text=True, timeout=120,
                              check=False)
        final = _state_read(sd)
        return {"ok": proc.returncode == 0, "run_id": run_id,
                "background": False, "native_background": False,
                "execution_backend": "python_bounded_local_runner",
                "status": final.get("status")}
    pid = _spawn_background(sd)
    return {"ok": True, "run_id": run_id, "background": True,
            "native_background": False,
            "execution_backend": "python_bounded_local_runner",
            "pid": pid, "status": "STARTING",
            "state_dir": str(sd)}


def cmd_research_status(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs research-status", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    ns = p.parse_args(args)
    state = _state_read(ns.state_dir)
    pid = state.get("pid")
    alive = _pid_alive(pid)
    stored = state.get("status")
    observed = stored
    if stored in ("RUNNING", "STARTING") and not alive and state.get("inflight"):
        observed = "STALE_OR_DEAD"
    elif stored in ("RUNNING", "STARTING") and not alive:
        observed = "STALE_OR_DEAD"
    tasks = state.get("tasks") or []
    completed = [t for t in tasks if t.get("status") == "COMPLETED"]
    artifacts_verified = True
    business_result_verified = bool(tasks) and len(completed) == len(tasks)
    for t in completed:
        rel = t.get("artifact_rel")
        sha = t.get("artifact_sha256")
        pth = ns.state_dir / rel if rel else None
        if not pth or not pth.is_file() or sha256_bytes(pth.read_bytes()) != sha:
            artifacts_verified = False
            business_result_verified = False
            break
        try:
            art = read_json(pth)
        except Exception:  # noqa: BLE001
            artifacts_verified = False
            business_result_verified = False
            break
        stdout_rel = art.get("raw_stdout_rel")
        stderr_rel = art.get("raw_stderr_rel")
        stdout_path = ns.state_dir / stdout_rel if stdout_rel else None
        stderr_path = ns.state_dir / stderr_rel if stderr_rel else None
        if (t.get("business_result_verified") is not True
                or art.get("business_result_verified") is not True
                or art.get("worker_exit") != 0
                or not stdout_path or not stdout_path.is_file()
                or not stderr_path or not stderr_path.is_file()
                or sha256_bytes(stdout_path.read_bytes()) != art.get("stdout_sha256")
                or sha256_bytes(stderr_path.read_bytes()) != art.get("stderr_sha256")):
            artifacts_verified = False
            business_result_verified = False
            break
    if stored == "COMPLETED" and not business_result_verified:
        observed = "FAILED_VERIFICATION"
    return {
        "ok": True, "run_id": state.get("run_id"),
        "stored_status": stored, "observed_status": observed,
        "pid": pid, "pid_alive": alive,
        "completed_count": len(completed), "total": len(tasks),
        "progress_seq": state.get("progress_seq", 0),
        "inflight": state.get("inflight"),
        "needs_reconcile": bool(state.get("inflight")) and not alive,
        "next_task": next((t["task_id"] for t in tasks
                           if t.get("status") != "COMPLETED"), None),
        "artifacts_verified": artifacts_verified,
        "heartbeat_at": state.get("heartbeat_at"),
        "restart_count": state.get("restart_count", 0),
        "cancel_requested": (ns.state_dir / "CANCEL").is_file(),
        "execution_backend": state.get("execution_backend"),
        "native_background": state.get("native_background", False),
        "business_completion_verified": business_result_verified,
        "business_completion_rule": state.get("business_completion_rule"),
    }


def cmd_research_cancel(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs research-cancel", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--wait", type=float, default=5.0)
    ns = p.parse_args(args)
    sd = ns.state_dir
    state = _state_read(sd)
    if state.get("status") == "COMPLETED":
        return {"ok": True, "status": "ALREADY_COMPLETED",
                "cancelled": False, "run_id": state.get("run_id")}
    (sd / "CANCEL").write_text(utc_now() + "\n", encoding="utf-8")
    deadline = time.time() + ns.wait
    while time.time() < deadline:
        st = _state_read(sd)
        if st.get("status") == "CANCELLED":
            return {"ok": True, "status": "CANCELLED", "cancelled": True,
                    "run_id": st.get("run_id"),
                    "completed_count": sum(
                        1 for t in st.get("tasks", [])
                        if t.get("status") == "COMPLETED")}
        if not _pid_alive(st.get("pid")):
            break
        time.sleep(0.05)
    st = _state_read(sd)
    return {"ok": st.get("status") == "CANCELLED",
            "status": st.get("status"), "cancel_requested": True,
            "cancelled": st.get("status") == "CANCELLED",
            "run_id": st.get("run_id")}


def cmd_research_reconcile(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs research-reconcile", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--outcome", required=True, choices=["APPLIED", "NOT_APPLIED"])
    p.add_argument("--evidence", required=True)
    p.add_argument("--observation-file", type=Path, required=True)
    ns = p.parse_args(args)
    sd = ns.state_dir
    state = _state_read(sd)
    inflight = state.get("inflight")
    if not isinstance(inflight, dict):
        raise CliError("NOTHING_TO_RECONCILE",
                       "沒有 IN_FLIGHT/UNKNOWN effect 可對帳", 2)
    if not ns.evidence.strip():
        raise CliError("EVIDENCE_REQUIRED", "evidence 不可為空", 2)
    obs_raw, _, _ = read_file_checked(
        ns.observation_file, max_bytes=256 * 1024)
    try:
        observation = json.loads(obs_raw.decode("utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise CliError("RECONCILE_OBSERVATION_INVALID",
                       f"observation JSON 無效：{exc}", 2) from exc
    if (not isinstance(observation, dict)
            or observation.get("kind") != "ReconcileObservation"
            or observation.get("task_id") != inflight.get("task_id")
            or not str(observation.get("observed_at") or "").strip()
            or not str(observation.get("observer") or "").strip()):
        raise CliError("RECONCILE_OBSERVATION_INVALID",
                       "需具名 receiver observation（kind/task_id/observer/observed_at）", 3)
    if observation.get("pid_alive") is True:
        raise CliError("RECONCILE_RUNNER_STILL_ALIVE",
                       "runner 尚存活，不可對帳為 UNKNOWN", 3)
    idx = inflight["task_index"]
    task = state["tasks"][idx]
    artifact_path = sd / inflight["artifact_rel"]
    artifact_present = artifact_path.is_file()
    if observation.get("artifact_present") is not artifact_present:
        raise CliError("RECONCILE_OBSERVATION_MISMATCH",
                       "observation artifact_present 與實際 receiver 狀態不符", 3)
    at = utc_now()
    if ns.outcome == "APPLIED":
        if not artifact_present:
            raise CliError("APPLIED_EVIDENCE_MISSING",
                           "APPLIED 必須有實際 artifact，拒絕手動標成功", 3)
        digest = sha256_bytes(artifact_path.read_bytes())
        if (observation.get("artifact_sha256")
                and observation.get("artifact_sha256") != digest):
            raise CliError("RECONCILE_OBSERVATION_DIGEST_MISMATCH",
                           "observation artifact digest 與實際檔案不符", 3)
        task.update({
            "status": "COMPLETED", "artifact_rel": inflight["artifact_rel"],
            "artifact_sha256": digest, "completed_at": at,
        })
        state["progress_seq"] = int(state.get("progress_seq", 0)) + 1
    else:
        if artifact_present:
            raise CliError("ARTIFACT_EXISTS_FOR_NOT_APPLIED",
                           "發現 artifact；不可標 NOT_APPLIED，請查 receiver", 3)
        task["status"] = "PENDING"
    state["inflight"] = None
    state["status"] = "RECONCILED"
    state["heartbeat_at"] = at
    write_json_atomic(sd / "state.json", state)
    _append_event(sd / "events.jsonl", {
        "event": "reconciled", "task_id": inflight["task_id"],
        "outcome": ns.outcome, "evidence": ns.evidence.strip(), "at": at,
        "observation": {
            "observer": observation.get("observer"),
            "observed_at": observation.get("observed_at"),
            "artifact_present": artifact_present,
        },
    })
    return {"ok": True, "outcome": ns.outcome,
            "task_id": inflight["task_id"], "status": "RECONCILED",
            "run_id": state.get("run_id"), "evidence": ns.evidence.strip()}


def cmd_research_resume(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs research-resume", add_help=False)
    p.add_argument("--state-dir", type=Path, required=True)
    p.add_argument("--background", action="store_true")
    ns = p.parse_args(args)
    sd = ns.state_dir
    state = _state_read(sd)
    if (sd / "CANCEL").is_file() or state.get("status") == "CANCELLED":
        raise CliError("RUN_CANCELLED", "已取消的 run 不會被 resume", 3)
    if state.get("status") == "COMPLETED":
        return {"ok": True, "status": "ALREADY_COMPLETE", "spawned": False,
                "completed_count": sum(
                    1 for t in state["tasks"] if t.get("status") == "COMPLETED")}
    if _pid_alive(state.get("pid")):
        raise CliError("ALREADY_RUNNING", "背景 runner 仍在執行", 3)
    if state.get("inflight"):
        raise CliError("UNKNOWN_RECONCILE_REQUIRED",
                       "先查 receiver 並執行 research-reconcile", 3)
    if int(state.get("restart_count", 0)) >= int(state.get("max_restarts", 3)):
        raise CliError("NO_PROGRESS_RESTART_LIMIT",
                       "重啟次數已達上限；不無限續航", 3)
    for t in state["tasks"]:
        if t.get("status") == "COMPLETED":
            pth = sd / t.get("artifact_rel", "")
            if not pth.is_file() or sha256_bytes(pth.read_bytes()) != t.get("artifact_sha256"):
                raise CliError("CHECKPOINT_ARTIFACT_MISMATCH",
                               f"completed artifact 不可信：{t['task_id']}", 3)
    state["restart_count"] = int(state.get("restart_count", 0)) + 1
    state["status"] = "STARTING"
    state["pid"] = None
    state["heartbeat_at"] = utc_now()
    write_json_atomic(sd / "state.json", state)
    _append_event(sd / "events.jsonl", {
        "event": "resume_requested", "restart_count": state["restart_count"],
        "at": utc_now(),
    })
    pid = _spawn_background(sd)
    return {"ok": True, "status": "STARTING", "spawned": True,
            "pid": pid, "restart_count": state["restart_count"],
            "run_id": state.get("run_id")}


def cmd_native_plan(args: list[str], ctx: dict) -> dict:
    """Prepare read-only prompts for the host's native subagent/session tools.

    This is deliberately only a plan builder: it never starts a scheduler or
    pretends a Python worker is a native agent. The host model executes the
    native spawn/merge/cancel tools from the research SKILL and Main remains
    the single canonical writer.
    """
    del ctx
    p = JsonParser(prog="ckrs native-plan", add_help=False)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--kind", choices=["fanout", "rlm", "background"],
                   default="fanout")
    p.add_argument("--question", required=True)
    p.add_argument("--shape", choices=sorted(SHAPES),
                   default="HYPOTHESIS_SPLIT")
    p.add_argument("--lanes", type=int, default=2)
    p.add_argument("--max-depth", type=int, default=2)
    p.add_argument("--source", action="append", default=[])
    ns = p.parse_args(args)
    if not (1 <= ns.lanes <= 4):
        raise CliError("BAD_ARGUMENTS", "lanes 必須在 1..4", 2)
    if not (1 <= ns.max_depth <= 4):
        raise CliError("BAD_ARGUMENTS", "max-depth 必須在 1..4", 2)
    out = ns.out
    out.mkdir(parents=True, exist_ok=True)
    lanes = []
    for index in range(1, ns.lanes + 1):
        lane = f"lane-{index}"
        prompt = (
            f"# CKRS native {ns.kind} / {lane}\n\n"
            f"Marker: CKRS_NATIVE_{ns.kind.upper()}_{lane.upper()}_REQUIRED\n"
            f"Question: {ns.question}\n"
            f"Shape: {ns.shape}\n"
            f"Read-only scope: inspect only the caller-authorized sources; "
            f"write candidate findings only to the lane output directory; "
            f"never modify canonical product/spec files.\n"
            f"Return: findings, source locators, assumptions, contrary "
            f"evidence, and your exact output marker. Do not self-accept.\n")
        prompt_path = out / f"{lane}.md"
        prompt_path.write_text(prompt, encoding="utf-8", newline="\n")
        lanes.append({
            "lane": lane,
            "prompt_path": str(prompt_path),
            "prompt_sha256": sha256_bytes(prompt.encode("utf-8")),
            "read_only": True,
            "canonical_writer": False,
        })
    plan = {
        "schema_version": SCHEMA_VERSION,
        "kind": "NativeDispatchPlan",
        "created_at": utc_now(),
        "plan_kind": ns.kind,
        "question": ns.question,
        "shape": ns.shape,
        "sources": list(ns.source),
        "lanes": lanes,
        "max_depth": ns.max_depth,
        "execution_backend": "HOST_NATIVE_SUBAGENT_REQUIRED",
        "scheduler_created": False,
        "python_worker_fixture": False,
        "host_action_required": True,
        "host_tool_contract": [
            "spawn_agent (or host equivalent) per lane with the lane prompt",
            "wait_agent / result handoff into Main",
            "close_agent / send_input for cancellation, budget and resume",
            "Main merges candidates as the single canonical writer; no majority vote",
            "seal only actual host session/rollout evidence for acceptance",
        ],
    }
    write_json_atomic(out / "native-plan.json", plan)
    return plan


def register(api) -> None:
    api.command("native-plan", cmd_native_plan,
                "為宿主原生 subagent/session 工具準備唯讀 lane prompts（不啟動 scheduler，不冒稱已執行）")
    api.command("fanout", cmd_fanout,
                "三種並行 Python worker 合約 fixture/helper（非 Native 子代理）")
    api.command("recursive-retrieval", cmd_recursive_retrieval,
                "確定性遞迴詞彙檢索 helper（不具 RLM/語義資格）")
    api.command("rlm", cmd_rlm,
                "保留 RLM 入口；未有合格模型 provider 前 fail closed")
    api.command("research-start", cmd_research_start,
                "以真 plan 啟動有界本機背景 worker run 與 checkpoint")
    api.command("research-status", cmd_research_status,
                "讀回背景 run 狀態、progress 與 artifact digest")
    api.command("research-cancel", cmd_research_cancel,
                "取消背景 run")
    api.command("research-reconcile", cmd_research_reconcile,
                "對帳 IN_FLIGHT/UNKNOWN 效果，不盲重送")
    api.command("research-resume", cmd_research_resume,
                "在 checkpoint 完整且已對帳時續跑，不重送完成步驟")
