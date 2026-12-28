#!/usr/bin/env python3
"""Update TASKS.tsv, DAG.json, TASK-LIST.md and jit-state.json for a task status."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

TASKS_TSV = C.CONSTRUCTION / "TASKS.tsv"
TASK_LIST_MD = C.CONSTRUCTION / "TASK-LIST.md"
DAG_JSON = C.CONTROL / "DAG.json"
JIT_JSON = C.CONTROL / "jit-state.json"
LOOP_JSONL = C.CONTROL / "LOOP-LOG.jsonl"
STATUSES = ["READY", "IN_PROGRESS", "REVIEW", "DONE", "BLOCKED", "UNVERIFIED"]
MARK = {"READY": "[ ]", "IN_PROGRESS": "[~]", "REVIEW": "[R]", "DONE": "[x]", "BLOCKED": "[!]", "UNVERIFIED": "[!]"}


def read_tasks() -> tuple[list[str], list[dict[str, str]]]:
    with TASKS_TSV.open("r", encoding="utf-8", newline="") as fh:
        rdr = csv.DictReader(fh, delimiter="\t")
        return list(rdr.fieldnames or []), list(rdr)


def write_tasks(fields: list[str], rows: list[dict[str, str]]) -> None:
    with TASKS_TSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_task_list(rows: list[dict[str, str]]) -> None:
    lines = [
        "# TASK LIST — SWNF GENIE L1~L2 lite × L3 艦隊成軍",
        "",
        "狀態：`[ ]` READY、`[~]` IN_PROGRESS、`[R]` REVIEW、`[x]` DONE、`[!]` BLOCKED/UNVERIFIED（附原因）。",
        "主清單同步 `TASKS.tsv`；Owner R2 增補已併入。",
        "",
    ]
    for r in rows:
        st = r.get("status", "READY")
        lines.append(f"- {MARK.get(st, '[ ]')} **{r['task_id']}** {r['title']} — `{st}`")
    lines += [
        "",
        "**停點**：六件任務收據（T00–T05）落盤＋T06 封存讀回＋closeout 完成即停。",
        "",
    ]
    C.write_text(TASK_LIST_MD, "\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--status", required=True, choices=STATUSES)
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    fields, rows = read_tasks()
    found = None
    for r in rows:
        if r["task_id"] == args.task:
            r["status"] = args.status
            found = r
            break
    if found is None:
        raise SystemExit(f"unknown task: {args.task}")
    write_tasks(fields, rows)
    write_task_list(rows)

    dag = C.read_json(DAG_JSON)
    for node in dag.get("nodes", []):
        if node.get("id") == args.task:
            node["status"] = args.status
    dag["updated_at_utc"] = C.utc_now()
    C.write_json(DAG_JSON, dag)

    jit = {
        "schema": "SWNF_JIT_STATE_V1",
        "goal_id": C.GOAL_ID,
        "plan_id": C.PLAN_ID,
        "updated_at_utc": C.utc_now(),
        "updated_task": args.task,
        "updated_status": args.status,
        "tasks": {r["task_id"]: r["status"] for r in rows},
        "loop_policy": "execute -> review/check -> research(if needed) -> RCA -> fix -> regression -> accept; no round cap; RCA before continuing after 5 non-converging rounds",
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(JIT_JSON, jit)
    C.append_jsonl(LOOP_JSONL, {
        "schema": "SWNF_LOOP_EVENT_V1",
        "ts_utc": C.utc_now(),
        "task_id": args.task,
        "status": args.status,
        "note": args.note,
        "jit_state_sha256": C.sha256_file(JIT_JSON),
        "claim_ceiling": C.CLAIM_CEILING,
    })
    print(json.dumps({"ok": True, "task": args.task, "status": args.status, "tasks": jit["tasks"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
