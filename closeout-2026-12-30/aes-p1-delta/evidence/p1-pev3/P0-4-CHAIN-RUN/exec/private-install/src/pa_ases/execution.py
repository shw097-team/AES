"""Bounded DAG executor with durable checkpoints and idempotent effects (S05/S11)."""

from __future__ import annotations

import time
from pathlib import Path

from .util import (PaAsesError, canonical_json, now_iso, read_file_bytes, read_json,
                   native_path, sha256_bytes, write_json)


class Budget:
    def __init__(self, max_tasks: int, max_seconds: float):
        self.max_tasks = max_tasks
        self.max_seconds = max_seconds
        self.started = time.time()
        self.used_tasks = 0

    @property
    def remaining_tasks(self) -> int:
        return max(0, self.max_tasks - self.used_tasks)

    def remaining_seconds(self) -> float:
        return max(0.0, self.max_seconds - (time.time() - self.started))


def read_dag(path: Path) -> list[dict]:
    rows, header = [], None
    for line in read_file_bytes(path).decode("utf-8").splitlines():
        if not line.strip():
            continue
        if header is None:
            header = line.split("\t")
            continue
        values = line.split("\t")
        row = dict(zip(header, values + [""] * (len(header) - len(values))))
        row["depends_on"] = [
            d.strip() for d in (row.get("depends_on") or "").split(",") if d.strip()
        ]
        if row["task_id"] in (r["task_id"] for r in rows):
            raise PaAsesError("SCHEMA_UNSUPPORTED", f"DAG 任務重複 {row['task_id']}")
        rows.append(row)
    ids = {r["task_id"] for r in rows}
    if not rows:
        # A DAG with no tasks is not a completed build; it used to execute as
        # COMPLETE with zero results.
        raise PaAsesError("DAG_EMPTY", "DAG 沒有任何任務")
    for row in rows:
        for dep in row["depends_on"]:
            if dep not in ids:
                raise PaAsesError("SCHEMA_UNSUPPORTED", f"未知依賴 {dep}")
    # cycle check
    state: dict[str, int] = {}

    def visit(node, stack):
        if state.get(node) == 1:
            raise PaAsesError("SCHEMA_UNSUPPORTED", "DAG 有環：" + "->".join(stack + [node]))
        if state.get(node) == 2:
            return
        state[node] = 1
        row = next(r for r in rows if r["task_id"] == node)
        for dep in row["depends_on"]:
            visit(dep, stack + [node])
        state[node] = 2

    for row in rows:
        visit(row["task_id"], [])
    # Execution order must not depend on an author having hand-sorted rows:
    # return a stable topological order while preserving original row order
    # among simultaneously ready tasks.
    by_id = {r["task_id"]: r for r in rows}
    position = {r["task_id"]: i for i, r in enumerate(rows)}
    deps = {r["task_id"]: list(dict.fromkeys(r["depends_on"])) for r in rows}
    ready = sorted(
        [tid for tid, ds in deps.items() if not ds], key=position.get)
    ordered = []
    while ready:
        tid = ready.pop(0)
        ordered.append(by_id[tid])
        for other, ds in deps.items():
            if tid in ds:
                ds.remove(tid)
                if not ds:
                    ready.append(other)
                    ready.sort(key=position.get)
    if len(ordered) != len(rows):
        raise PaAsesError("SCHEMA_UNSUPPORTED", "DAG 有無法拓撲排序的依賴死鎖")
    return ordered


class RetryPolicy:
    """Bounded retries with a same-root-cause brake (SRC05:T08).

    Two consecutive failures with the same cause mean the diagnosis has to
    change before another attempt; exceeding the attempt cap can never report
    the task as done.
    """

    def __init__(self, max_attempts: int = 1, same_cause_limit: int = 2):
        self.max_attempts = max(1, int(max_attempts))
        self.same_cause_limit = max(2, int(same_cause_limit))


class Executor:
    def __init__(self, state_dir: Path, registry: dict, budget: Budget,
                 retry: RetryPolicy | None = None, scope: str = "pa-ases",
                 strict_gate=None):
        self.state_dir = Path(state_dir)
        self.registry = registry
        self.budget = budget
        self.retry = retry
        self.scope = scope
        self.strict_gate = strict_gate
        self.log_path = self.state_dir / "events.jsonl"
        if strict_gate is not None:
            if retry is not None:
                raise PaAsesError("STRICT_RETRY_FORBIDDEN",
                                  "strict AES gate 模式禁止 PA 自行 RetryPolicy")
        else:
            self.state_dir.mkdir(parents=True, exist_ok=True)
            self._load_budget()

    def _load_budget(self):
        budget_file = self.state_dir / "budget.json"
        if budget_file.is_file():
            data = read_json(budget_file)
            self.budget.used_tasks = int(data.get("used_tasks", 0))
            self.budget.started = time.time() - float(data.get("elapsed", 0))

    def _save_budget(self):
        write_json(self.state_dir / "budget.json", {
            "used_tasks": self.budget.used_tasks,
            "elapsed": round(time.time() - self.budget.started, 1),
            "max_tasks": self.budget.max_tasks,
            "max_seconds": self.budget.max_seconds,
        })

    def _event(self, obj):
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(canonical_json(obj) + "\n")

    def _checkpoint_path(self, task_id: str) -> Path:
        return self.state_dir / f"task-{task_id.replace('/', '_')}.json"

    def _strict_cp_path(self, task_id: str, binding: dict) -> Path:
        safe = task_id.replace("/", "_")
        return (self.state_dir / "strict" / str(binding["grant_id"])
                / str(binding["lease_id"]) / str(binding["attempt_id"])
                / f"task-{safe}.json")

    def _strict_binding(self, row: dict) -> dict:
        self.strict_gate.verify_task(row)
        return self.strict_gate.verify_effect(row)

    def _run_strict_task(self, row: dict, input_digest: str) -> dict:
        tid = row["task_id"]
        binding = self._strict_binding(row)
        cp_path = self._strict_cp_path(tid, binding)
        if cp_path.is_file():
            cp = read_json(cp_path)
            if cp.get("status") == "APPLIED" and cp.get("input_digest") == input_digest:
                return {"status": "APPLIED", "reused": True, "detail": cp.get("detail"),
                        "gate_binding": binding}
            raise PaAsesError("STRICT_CHECKPOINT_BLOCKED",
                              f"{tid} 已有 strict checkpoint 狀態 {cp.get('status')}；不得自動重送")
        fn = self.registry.get(tid)
        if fn is None:
            raise PaAsesError("MISSING_MEMBER", f"沒有實作任務 {tid}")
        Path(native_path(cp_path.parent)).mkdir(parents=True, exist_ok=True)
        started = now_iso()
        write_json(cp_path, {
            "schema_version": 2, "kind": "PAASES_SUBORDINATE_CHECKPOINT",
            "task": tid, "status": "IN_FLIGHT", "attempt": 1,
            "grant_id": binding["grant_id"], "lease_id": binding["lease_id"],
            "attempt_id": binding["attempt_id"], "input_digest": input_digest,
            "receipt_digest": binding["digest"],
            "raw_receipt_ref": binding.get("raw_receipt_ref"),
            "gate_verification_id": binding.get("verification_id"),
            "started_at": started, "at": started,
        })
        self._event({"event": "StrictRunStarted", "task": tid,
                     "grant_id": binding["grant_id"], "at": started})
        try:
            detail = fn(row)
            if isinstance(detail, dict) and "ok" in detail and not detail.get("ok"):
                raise PaAsesError("TASK_FAILED",
                                  f"{tid} postcondition 未成立（ok={detail.get('ok')!r}）")
        except Exception as exc:  # noqa: BLE001
            cause = f"{type(exc).__name__}: {exc}"
            write_json(cp_path, {
                "schema_version": 2, "kind": "PAASES_SUBORDINATE_CHECKPOINT",
                "task": tid, "status": "FAILED", "attempt": 1,
                "grant_id": binding["grant_id"], "lease_id": binding["lease_id"],
                "attempt_id": binding["attempt_id"], "input_digest": input_digest,
                "receipt_digest": binding["digest"],
                "raw_receipt_ref": binding.get("raw_receipt_ref"),
                "gate_verification_id": binding.get("verification_id"),
                "error": cause, "at": now_iso(),
            })
            self._event({"event": "StrictTaskFailed", "task": tid,
                         "error": cause[:400], "at": now_iso()})
            return {"status": "FAILED", "error": str(exc), "gate_binding": binding}
        write_json(cp_path, {
            "schema_version": 2, "kind": "PAASES_SUBORDINATE_CHECKPOINT",
            "task": tid, "status": "APPLIED", "attempt": 1,
            "grant_id": binding["grant_id"], "lease_id": binding["lease_id"],
            "attempt_id": binding["attempt_id"], "input_digest": input_digest,
            "receipt_digest": binding["digest"],
            "raw_receipt_ref": binding.get("raw_receipt_ref"),
            "gate_verification_id": binding.get("verification_id"),
            "detail": detail, "at": now_iso(),
        })
        self._event({"event": "StrictTaskApplied", "task": tid,
                     "grant_id": binding["grant_id"], "at": now_iso()})
        return {"status": "APPLIED", "detail": detail, "gate_binding": binding}

    def run(self, dag: list[dict], input_digest: str, stop_after: int | None = None) -> dict:
        if self.strict_gate is not None:
            self.strict_gate.verify_startup()
            self.state_dir.mkdir(parents=True, exist_ok=True)
            self._load_budget()
        results = {}
        for row in dag:
            if (self.state_dir / "STOP").is_file():
                write_json(self.state_dir / "partial.json", {
                    "status": "STOP_REQUESTED", "completed": list(results),
                    "remaining_tasks": self.budget.remaining_tasks, "at": now_iso(),
                })
                return {"status": "STOP_REQUESTED", "results": results,
                        "remaining_tasks": self.budget.remaining_tasks}
            tid = row["task_id"]
            if self.strict_gate is not None:
                deps = [d for d in row["depends_on"]]
                if any(results.get(d, {}).get("status") != "APPLIED" for d in deps):
                    raise PaAsesError("DEPENDENCY_UNMET", f"{tid} 的前置尚未完成")
                if self.budget.remaining_tasks <= 0 or self.budget.remaining_seconds() <= 0:
                    write_json(self.state_dir / "partial.json", {
                        "status": "STOPPED", "remaining_tasks": self.budget.remaining_tasks,
                        "remaining_seconds": self.budget.remaining_seconds(),
                        "completed": [k for k, v in results.items() if v["status"] == "APPLIED"],
                        "next": tid, "at": now_iso(),
                    })
                    return {"status": "STOPPED", "results": results,
                            "remaining_tasks": self.budget.remaining_tasks}
                outcome = self._run_strict_task(row, input_digest)
                self.budget.used_tasks += 1
                self._save_budget()
                results[tid] = outcome
                if outcome["status"] != "APPLIED":
                    return {"status": "FAILED", "task": tid, "results": results}
                if stop_after is not None and self.budget.used_tasks >= stop_after:
                    write_json(self.state_dir / "partial.json", {
                        "status": "STOPPED_FOR_INTERRUPT", "completed": list(results),
                        "remaining_tasks": self.budget.remaining_tasks,
                        "remaining_seconds": self.budget.remaining_seconds(), "at": now_iso(),
                    })
                    return {"status": "STOPPED_FOR_INTERRUPT", "results": results,
                            "remaining_tasks": self.budget.remaining_tasks}
                continue
            cp_path = self._checkpoint_path(tid)
            cp = read_json(cp_path) if cp_path.is_file() else None
            reconciled = (cp or {}).get("detail", {}).get("reconciled") is True
            if (cp and cp.get("status") == "APPLIED"
                    and (cp.get("input_digest") == input_digest or reconciled)):
                # A reconciled APPLIED is a human/agent observation of an
                # effect that already happened.  It must stay terminal even if
                # the bundle digest changed, or the same effect could run twice.
                results[tid] = {"status": "APPLIED", "reused": True, "detail": cp.get("detail")}
                continue
            if cp and cp.get("status") == "IN_FLIGHT":
                # The process died after recording intent but before readback.
                # The effect may or may not have landed: fail closed as UNKNOWN.
                cp = dict(cp)
                cp["status"] = "UNKNOWN"
                cp["reason"] = "crashed_after_intent_before_readback"
                write_json(cp_path, cp)
            if cp and cp.get("status") == "UNKNOWN":
                # An unknown effect must be reconciled before any new attempt.
                write_json(self.state_dir / "unknown.json", {
                    "task": tid, "at": now_iso(),
                    "next": "reconcile with the authoritative receiver, then set APPLIED or NOT_APPLIED",
                })
                results[tid] = {"status": "UNKNOWN", "blocked": True}
                self._event({"event": "BlockedUnknown", "task": tid, "at": now_iso()})
                return {"status": "BLOCKED_UNKNOWN", "task": tid, "results": results}
            deps = [d for d in row["depends_on"]]
            if any(results.get(d, {}).get("status") != "APPLIED" for d in deps):
                raise PaAsesError("DEPENDENCY_UNMET", f"{tid} 的前置尚未完成")
            if self.budget.remaining_tasks <= 0 or self.budget.remaining_seconds() <= 0:
                write_json(self.state_dir / "partial.json", {
                    "status": "STOPPED", "remaining_tasks": self.budget.remaining_tasks,
                    "remaining_seconds": self.budget.remaining_seconds(),
                    "completed": [k for k, v in results.items() if v["status"] == "APPLIED"],
                    "next": tid, "at": now_iso(),
                })
                return {"status": "STOPPED", "results": results,
                        "remaining_tasks": self.budget.remaining_tasks}
            fn = self.registry.get(tid)
            if fn is None:
                raise PaAsesError("MISSING_MEMBER", f"沒有實作任務 {tid}")
            attempt = (cp or {}).get("attempt", 0) + 1
            causes = list((cp or {}).get("causes") or [])
            while True:
                self._event({"event": "RunStarted", "task": tid, "attempt": attempt, "at": now_iso()})
                # Durable intent: written and fsynced before the effect runs, so a
                # crash window can never silently re-execute an external effect.
                write_json(cp_path, {
                    "task": tid, "status": "IN_FLIGHT", "attempt": attempt,
                    "input_digest": input_digest,
                    "effect_key": effect_key(self.scope, tid, input_digest),
                    "started_at": now_iso(),
                })
                try:
                    detail = fn(row)
                    # ``is False`` let a task that returned ``0``, ``""`` or
                    # ``None`` be recorded APPLIED (and reused by the next
                    # run).  A declared postcondition must be truthy — this
                    # keeps the documented JSON 0/1 convention.
                    if (isinstance(detail, dict) and "ok" in detail
                            and not detail.get("ok")):
                        raise PaAsesError(
                            "TASK_FAILED",
                            f"{tid} 的 postcondition 未成立（ok={detail.get('ok')!r}）")
                except Exception as exc:  # preserve failure, do not advance
                    cause = f"{type(exc).__name__}: {exc}"
                    record = {
                        "task": tid, "status": "FAILED", "attempt": attempt,
                        "input_digest": input_digest, "error": cause, "at": now_iso(),
                    }
                    if self.retry is not None:
                        causes.append(cause[:160])
                        record["causes"] = list(causes)
                    write_json(cp_path, record)
                    self._event({"event": "TaskFailed", "task": tid, "attempt": attempt,
                                 "error": cause[:400], "at": now_iso()})
                    if self.retry is None:
                        results[tid] = {"status": "FAILED", "error": str(exc)}
                        return {"status": "FAILED", "task": tid, "results": results}
                    tail = causes[-self.retry.same_cause_limit:]
                    if (len(tail) == self.retry.same_cause_limit
                            and len(set(tail)) == 1):
                        results[tid] = {"status": "DIAGNOSIS_STALE", "attempts": attempt,
                                        "cause": causes[-1]}
                        return {"status": "DIAGNOSIS_STALE", "task": tid,
                                "attempts": attempt, "results": results}
                    if attempt >= self.retry.max_attempts:
                        results[tid] = {"status": "RETRY_EXHAUSTED", "attempts": attempt,
                                        "cause": causes[-1]}
                        return {"status": "RETRY_EXHAUSTED", "task": tid,
                                "attempts": attempt, "results": results}
                    cp = record
                    attempt += 1
                    continue
                break
            write_json(cp_path, {
                "task": tid, "status": "APPLIED", "attempt": attempt, "input_digest": input_digest,
                "detail": detail, "at": now_iso(),
            })
            self._event({"event": "TaskApplied", "task": tid, "attempt": attempt, "at": now_iso()})
            self.budget.used_tasks += 1
            self._save_budget()
            results[tid] = {"status": "APPLIED", "detail": detail}
            if stop_after is not None and self.budget.used_tasks >= stop_after:
                write_json(self.state_dir / "partial.json", {
                    "status": "STOPPED_FOR_INTERRUPT", "completed": list(results),
                    "remaining_tasks": self.budget.remaining_tasks,
                    "remaining_seconds": self.budget.remaining_seconds(), "at": now_iso(),
                })
                return {"status": "STOPPED_FOR_INTERRUPT", "results": results,
                        "remaining_tasks": self.budget.remaining_tasks}
        return {"status": "COMPLETE", "results": results,
                "remaining_tasks": self.budget.remaining_tasks}

    def status(self, dag: list[dict]) -> dict:
        out = []
        for row in dag:
            cp = self._checkpoint_path(row["task_id"])
            data = read_json(cp) if cp.is_file() else {"status": "PENDING"}
            out.append({"task_id": row["task_id"], "status": data.get("status"),
                        "attempt": data.get("attempt"), "at": data.get("at")})
        return {"tasks": out,
                "remaining_tasks": self.budget.remaining_tasks,
                "remaining_seconds": round(self.budget.remaining_seconds(), 1)}


def effect_key(scope: str, task_id: str, input_digest: str) -> str:
    return sha256_bytes(f"{scope}|{task_id}|{input_digest}".encode())
