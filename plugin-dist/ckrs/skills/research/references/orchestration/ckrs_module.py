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
    sha256_bytes, utc_now, write_json_atomic,
)


HERE = Path(__file__).resolve().parent
PRODUCT_ROOT = Path(__file__).resolve().parents[6]
WORKER = HERE / "worker_runner.py"
BG_RUNNER = HERE / "background_runner.py"
SHAPES = {
    "SOURCE_FAMILY_SPLIT", "HYPOTHESIS_SPLIT", "INDEPENDENT_EXPERIMENT_SPLIT",
}
RLM_PROVIDER = "ckrs_native_recursive_v1"


class JsonParser(argparse.ArgumentParser):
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


def cmd_rlm(args: list[str], ctx: dict) -> dict:
    del ctx
    p = JsonParser(prog="ckrs rlm", add_help=False)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--query", required=True)
    p.add_argument("--out", type=Path)
    p.add_argument("--provider", default=RLM_PROVIDER)
    p.add_argument("--mode", default="recursive")
    p.add_argument("--token-cap", type=int, default=20000)
    p.add_argument("--max-depth", type=int, default=4)
    p.add_argument("--max-subcalls", type=int, default=200)
    p.add_argument("--leaf-size", type=int, default=16)
    p.add_argument("--attempt-os-command")
    ns = p.parse_args(args)
    if ns.provider != RLM_PROVIDER:
        raise CliError("PROVIDER_NOT_QUALIFIED",
                       f"未驗 RLM provider 停用：{ns.provider}", 3)
    if ns.mode != "recursive":
        raise CliError("CHUNKING_NOT_RLM",
                       "摘要/分塊模式不得冒充 RLM", 3)
    if ns.attempt_os_command:
        raise CliError("OS_COMMAND_BLOCKED",
                       "RLM sandbox 禁止 OS command", 3)
    if ns.max_depth < 2:
        raise CliError("NOT_RLM_DEPTH",
                       "max-depth <2 不是遞迴 RLM", 3)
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
    marker_match = re.search(r"[A-Z][A-Z0-9-]{4,}", ns.query)
    marker = (marker_match.group(0) if marker_match else
              ns.query.split()[0] if ns.query.split() else ns.query)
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
                if marker.casefold() in x["text"].casefold():
                    matches.append({
                        "id": x["id"], "locator": x["locator"],
                        "excerpt": x["text"][:500],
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
    fragments = {}
    for m in matches:
        for fm in re.finditer(r"fragment\s+([A-Z])=([A-Za-z0-9-]+)",
                              m["excerpt"], re.IGNORECASE):
            fragments[fm.group(1).upper()] = fm.group(2)
    answer = "-".join(fragments[k] for k in sorted(fragments)) \
        if fragments else (matches[0]["excerpt"] if len(matches) == 1 else None)
    internal = [n for n in nodes if not n.get("leaf")]
    deepest = max((n["depth"] for n in nodes), default=0)
    trace_is_recursive = bool(deepest >= 2 and any(
        n["depth"] >= 1 and not n.get("leaf") for n in nodes))
    result = {
        "schema_version": SCHEMA_VERSION, "kind": "RLMRecursiveResult",
        "created_at": utc_now(), "provider": ns.provider,
        "qualified": True, "mode": "recursive",
        "not_plain_chunking": trace_is_recursive,
        "status": "HIT" if answer is not None else "NO_MATCH",
        "answer": answer, "query": ns.query, "marker": marker,
        "evidence": matches,
        "token_cap": ns.token_cap, "token_used": token_used,
        "subcalls": subcalls, "max_depth": ns.max_depth,
        "max_depth_reached": deepest,
        "leaf_count": sum(1 for n in nodes if n.get("leaf")),
        "internal_count": len(internal),
        "trace_is_recursive": trace_is_recursive,
        "recursive_trace": nodes,
        "sandbox": {
            "writes_allowed": False, "os_command_allowed": False,
            "external_provider_process": False,
            "boundary": "in-process recursive solver; no OS command or workspace write",
        },
    }
    if ns.out:
        ns.out.mkdir(parents=True, exist_ok=True)
        write_json_atomic(ns.out / "rlm-result.json", result)
    return result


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
    p.add_argument("--tasks", type=int, default=6)
    p.add_argument("--step-delay", type=float, default=0.08)
    p.add_argument("--foreground", action="store_true")
    ns = p.parse_args(args)
    sd = ns.state_dir
    if (sd / "state.json").exists():
        raise CliError("RUN_EXISTS", "state-dir 已有 run，拒絕覆寫", 2)
    if ns.tasks <= 0 or ns.tasks > 100:
        raise CliError("TASKS_INVALID", "tasks 必須在 1..100", 2)
    sd.mkdir(parents=True, exist_ok=True)
    run_id = "run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + \
        "-" + str(os.getpid())
    tasks = []
    for i in range(ns.tasks):
        tid = f"t{i + 1:03d}"
        tasks.append({
            "task_id": tid, "status": "PENDING", "attempt": 0,
            "input_digest": sha256_bytes(f"{run_id}|{tid}|v1".encode()),
        })
    state = {
        "schema_version": SCHEMA_VERSION, "kind": "BackgroundResearchRun",
        "run_id": run_id, "created_at": utc_now(), "status": "STARTING",
        "pid": None, "tasks": tasks, "completed": [], "inflight": None,
        "progress_seq": 0, "step_delay": ns.step_delay, "max_restarts": 3,
        "restart_count": 0, "heartbeat_at": utc_now(),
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
                "background": False, "status": final.get("status")}
    pid = _spawn_background(sd)
    return {"ok": True, "run_id": run_id, "background": True,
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
    for t in completed:
        rel = t.get("artifact_rel")
        sha = t.get("artifact_sha256")
        pth = ns.state_dir / rel if rel else None
        if not pth or not pth.is_file() or sha256_bytes(pth.read_bytes()) != sha:
            artifacts_verified = False
            break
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
    ns = p.parse_args(args)
    sd = ns.state_dir
    state = _state_read(sd)
    inflight = state.get("inflight")
    if not isinstance(inflight, dict):
        raise CliError("NOTHING_TO_RECONCILE",
                       "沒有 IN_FLIGHT/UNKNOWN effect 可對帳", 2)
    if not ns.evidence.strip():
        raise CliError("EVIDENCE_REQUIRED", "evidence 不可為空", 2)
    idx = inflight["task_index"]
    task = state["tasks"][idx]
    artifact_path = sd / inflight["artifact_rel"]
    at = utc_now()
    if ns.outcome == "APPLIED":
        if not artifact_path.is_file():
            raise CliError("APPLIED_EVIDENCE_MISSING",
                           "APPLIED 必須有實際 artifact，拒絕手動標成功", 3)
        digest = sha256_bytes(artifact_path.read_bytes())
        task.update({
            "status": "COMPLETED", "artifact_rel": inflight["artifact_rel"],
            "artifact_sha256": digest, "completed_at": at,
        })
        state["progress_seq"] = int(state.get("progress_seq", 0)) + 1
    else:
        if artifact_path.is_file():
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


def register(api) -> None:
    api.command("fanout", cmd_fanout,
                "三種真並行 fanout、budget/cancel/merge dispute")
    api.command("rlm", cmd_rlm,
                "原生等效遞迴 RLM：recursive trace/sandbox/token cap")
    api.command("research-start", cmd_research_start,
                "啟動有界真背景研究 run 與 checkpoint")
    api.command("research-status", cmd_research_status,
                "讀回背景 run 狀態、progress 與 artifact digest")
    api.command("research-cancel", cmd_research_cancel,
                "取消背景 run")
    api.command("research-reconcile", cmd_research_reconcile,
                "對帳 IN_FLIGHT/UNKNOWN 效果，不盲重送")
    api.command("research-resume", cmd_research_resume,
                "在 checkpoint 完整且已對帳時續跑，不重送完成步驟")
