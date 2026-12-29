"""Small JIT harness for the AES P2 construction ticket.

It maintains only the local ticket DAG state and a run log; it does not add a
daemon, scheduler, database or second AES ledger.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "jit-state.json"
LOG = HERE / "harness-run.log"
ROOT = HERE.parents[2]
AES = ROOT / "AES"


def load_tasks() -> dict[str, dict]:
    rows = []
    lines = (HERE.parent / "TASKS.tsv").read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    for line in lines[1:]:
        if line.strip():
            rows.append(dict(zip(header, line.split("\t"))))
    return {r["task_id"]: r for r in rows}


def load_state() -> dict:
    if STATE.is_file():
        return json.loads(STATE.read_text(encoding="utf-8"))
    tasks = load_tasks()
    state = {
        "schema_version": 1,
        "kind": "AES_P2_JIT_STATE",
        "nodes": {
            tid: {
                "status": r["status"],
                "depends_on": [x for x in r["depends_on"].split(",") if x],
                "grade": r["grade"],
                "write_scope": r["write_scope"],
                "attempts": 0,
                "last_receipt": None,
            }
            for tid, r in tasks.items()
        },
    }
    save_state(state)
    return state


def save_state(state: dict) -> None:
    STATE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def ready_nodes(state: dict) -> list[str]:
    done = {tid for tid, n in state["nodes"].items() if n["status"] == "DONE"}
    return sorted(
        tid for tid, n in state["nodes"].items()
        if n["status"] in ("READY", "IN_PROGRESS")
        and all(dep in done for dep in n["depends_on"])
    )


def set_status(task: str, status: str, receipt: str | None = None) -> dict:
    state = load_state()
    if task not in state["nodes"]:
        raise SystemExit(f"unknown task: {task}")
    node = state["nodes"][task]
    node["status"] = status
    if receipt:
        node["last_receipt"] = receipt
    if status == "IN_PROGRESS":
        node["attempts"] = int(node.get("attempts", 0)) + 1
    save_state(state)
    return state


def record_run(task: str, argv: list[str], out_name: str | None = None) -> dict:
    ev = HERE.parent / "evidence" / task
    ev.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cp = subprocess.run(
        argv, cwd=str(AES), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    import hashlib
    log = ev / (out_name or "run.log")
    log.write_text(cp.stdout + ("\n--- STDERR ---\n" + cp.stderr if cp.stderr else ""),
                   encoding="utf-8", newline="\n")
    receipt = {
        "schema_version": 1,
        "kind": "AES_P2_HARNESS_RUN",
        "task": task,
        "argv": argv,
        "cwd": str(AES),
        "started_at": started,
        "exit_code": cp.returncode,
        "stdout_sha256": hashlib.sha256(cp.stdout.encode("utf-8")).hexdigest(),
        "stderr_sha256": hashlib.sha256(cp.stderr.encode("utf-8")).hexdigest(),
        "log_ref": str(log.relative_to(ROOT)).replace("\\", "/"),
    }
    (ev / (out_name or "run") ).with_suffix(".receipt.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": started, "task": task, "argv": argv,
                             "exit_code": cp.returncode}, ensure_ascii=False) + "\n")
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["init", "ready", "start", "done", "status", "run"])
    ap.add_argument("--task")
    ap.add_argument("--receipt")
    ap.add_argument("--out-name")
    ap.add_argument("argv", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    if args.action == "init":
        state = load_state()
        print(json.dumps({"ok": True, "ready": ready_nodes(state)}, ensure_ascii=False))
    elif args.action == "ready":
        print(json.dumps({"ready": ready_nodes(load_state())}, ensure_ascii=False))
    elif args.action in ("start", "done"):
        state = set_status(args.task, "IN_PROGRESS" if args.action == "start" else "DONE",
                           args.receipt)
        print(json.dumps({"ok": True, "task": args.task,
                          "status": state["nodes"][args.task]["status"]},
                         ensure_ascii=False))
    elif args.action == "status":
        print(json.dumps(load_state(), ensure_ascii=False, indent=2, sort_keys=True))
    elif args.action == "run":
        cmd = list(args.argv)
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        rec = record_run(args.task or "UNKNOWN", cmd, args.out_name)
        print(json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True))
        return int(rec["exit_code"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
