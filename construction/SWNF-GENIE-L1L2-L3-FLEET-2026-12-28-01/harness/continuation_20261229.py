#!/usr/bin/env python3
"""Merge Owner 2026-12-29 continuation/publication mandate into plan/control files."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import update_task as UT  # noqa: E402

TASKS_TSV = C.CONSTRUCTION / "TASKS.tsv"
DAG_JSON = C.CONTROL / "DAG.json"
JIT_JSON = C.CONTROL / "jit-state.json"
LOOP_JSONL = C.CONTROL / "LOOP-LOG.jsonl"

NEW_ROWS = [
    {
        "task_id": "T07",
        "title": "第二席獨立複核六收據＋封存（唯讀、brief 綁標準/指紋、直落盤）；finding 修補＋負測＋再複核至 blocking=0",
        "grade": "S",
        "depends_on": "T00,T01,T02,T03,T04,T05",
        "owner_lane": "seat2-review",
        "status": "READY",
        "evidence": "evidence/T07/**;seat2-decision/**",
        "exit_condition": "Seat2 直接落盤複核；blocking=0；修補負測與再複核收據",
    },
    {
        "task_id": "T08",
        "title": "T06 殘餘補送包：六筆四欄位可執行 append（腳本＋預檢＋冪等＋負測）；P1 乾淨交接即執行 delta/分段/入帳",
        "grade": "S",
        "depends_on": "T06",
        "owner_lane": "main",
        "status": "READY",
        "evidence": "evidence/T08/**;fleet/l1l2-lite/residual-append/**",
        "exit_condition": "append 腳本/預檢/冪等/負測全綠；P1 未交接時保留預檢收據；P1 乾淨後執行入帳",
    },
    {
        "task_id": "T09",
        "title": "P1 封存/交接狀態唯讀重查迴圈（不寫 P1/AES 本體）",
        "grade": "S",
        "depends_on": "-",
        "owner_lane": "main",
        "status": "READY",
        "evidence": "evidence/T09/**",
        "exit_condition": "重查 log 有時點、subject、HOLD/clean 判定；P1 clean 後觸發 T08",
    },
    {
        "task_id": "T10",
        "title": "公開 repo SWNF-GENIE：去識別打包＋全量 secret scan＋建公開 repo＋上推＋fresh clone 讀回/測試/收據",
        "grade": "S",
        "depends_on": "T07,T08",
        "owner_lane": "main",
        "status": "READY",
        "evidence": "evidence/T10/**;publish/SWNF-GENIE/**",
        "exit_condition": "repo URL 回報；secret scan 0 命中/0 絕對路徑；fresh clone 檔案/指紋/測試通過",
    },
    {
        "task_id": "T11",
        "title": "結案封存：最終非 force 上推＋遠端讀回＋還原演練＋HANDOFF/CLOSEOUT 結案版＋五條件機械核對",
        "grade": "S",
        "depends_on": "T07,T08,T09,T10",
        "owner_lane": "main",
        "status": "READY",
        "evidence": "evidence/T11/**;seal-final/**;HANDOFF.md;CLOSEOUT.md",
        "exit_condition": "五條件全達；封存/讀回/還原綠；不標 PASS/CLOSED、不代簽 Owner",
    },
]


def main() -> int:
    with TASKS_TSV.open("r", encoding="utf-8", newline="") as fh:
        rdr = csv.DictReader(fh, delimiter="\t")
        fields = list(rdr.fieldnames or [])
        rows = list(rdr)
    by_id = {r["task_id"]: r for r in rows}
    # T06 is no longer an UNVERIFIED exit; it is active work.
    if "T06" in by_id:
        by_id["T06"]["status"] = "IN_PROGRESS"
        by_id["T06"]["exit_condition"] = (
            "六收據＋封存讀回＋殘餘 append 包；P1 乾淨後全域入帳；結案版封存完成；"
            "UNVERIFIED/HOLD 非合法出口"
        )
    for nr in NEW_ROWS:
        if nr["task_id"] not in by_id:
            rows.append(nr)
            by_id[nr["task_id"]] = nr
    with TASKS_TSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    UT.write_task_list(rows)

    dag = C.read_json(DAG_JSON)
    node_by_id = {n["id"]: n for n in dag.get("nodes", [])}
    if "T06" in node_by_id:
        node_by_id["T06"]["status"] = "IN_PROGRESS"
    for nr in NEW_ROWS:
        deps = [] if nr["depends_on"] == "-" else [x.strip() for x in nr["depends_on"].split(",")]
        sleep_node = {
            "id": nr["task_id"],
            "grade": nr["grade"],
            "depends_on": deps,
            "status": nr["status"],
            "lane": nr["owner_lane"],
        }
        if nr["task_id"] in node_by_id:
            node_by_id[nr["task_id"]].update(sleep_node)
        else:
            dag["nodes"].append(sleep_node)
    dag["continuation"] = "OWNER-2026-12-29"
    dag["stop_point"] = {
        "closure_conditions": [
            "seat2_independent_readonly_review_blocking_zero",
            "residual_append_package_ready_and_triggered_when_p1_clean",
            "p1_readonly_recheck_loop",
            "public_repo_SWNF-GENIE_pushed_readback_tests_receipt",
            "final_seal_nonforce_push_readback_restore_handoff_closeout",
        ],
        "unverified_or_hold_is_valid_exit": False,
        "claim_ceiling": C.CLAIM_CEILING,
        "owner_acceptance": "PENDING_OWNER",
    }
    dag["updated_at_utc"] = C.utc_now()
    C.write_json(DAG_JSON, dag)

    jit = {
        "schema": "SWNF_JIT_STATE_V1",
        "goal_id": C.GOAL_ID,
        "plan_id": "P-SWNF-GENIE-L1L2-L3-FLEET-R3",
        "continuation": "OWNER-2026-12-29",
        "updated_at_utc": C.utc_now(),
        "updated_task": "T06",
        "updated_status": "IN_PROGRESS",
        "tasks": {r["task_id"]: r["status"] for r in rows},
        "loop_policy": (
            "JIT orchestration + HARNESS + LOOP + dynamic DAG; execute -> review/check -> "
            "research -> RCA -> fix -> regression -> accept; no round cap; force self-RCA after every 5 non-closing rounds"
        ),
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(JIT_JSON, jit)
    C.write_json(C.CONTROL / "CONTINUATION-2026-12-29.json", {
        "schema": "SWNF_CONTINUATION_MANDATE_V1",
        "merged_at_utc": C.utc_now(),
        "owner_approval": "2026-12-29",
        "public_repo": "shw097-team/SWNF-GENIE",
        "new_tasks": [r["task_id"] for r in NEW_ROWS],
        "t06_status": "IN_PROGRESS",
        "closure_conditions": dag["stop_point"]["closure_conditions"],
        "credential_discipline": [
            "local read only",
            "never printed",
            "never written to file/log/receipt/commit",
            "never pushed",
            "no copy retained after use",
        ],
        "claim_ceiling": C.CLAIM_CEILING,
    })
    existing = [
        ev for ev in C._read_shared_lines(LOOP_JSONL)
        if ev.get("event") == "CONTINUATION_2026_12_29_PLAN_MERGED"
    ]
    if not existing:
        C.append_jsonl(LOOP_JSONL, {
            "schema": "SWNF_LOOP_EVENT_V1",
            "ts_utc": C.utc_now(),
            "event": "CONTINUATION_2026_12_29_PLAN_MERGED",
            "tasks": {r["task_id"]: r["status"] for r in rows},
            "claim_ceiling": C.CLAIM_CEILING,
        })
    print(json.dumps({
        "ok": True,
        "tasks": {r["task_id"]: r["status"] for r in rows},
        "new_tasks": [r["task_id"] for r in NEW_ROWS],
        "plan_id": jit["plan_id"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
