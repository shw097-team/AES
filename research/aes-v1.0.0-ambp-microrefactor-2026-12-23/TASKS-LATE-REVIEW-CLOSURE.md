# TASKS — Late Independent Review REWORK Closure

狀態：`DONE_CLOSED_INDEPENDENT_REVIEW_ACCEPT`（Main 更新；已收到 fresh independent review ACCEPT 通知，blocking=0）

| ID | 依賴 | 任務 | Owner | 狀態 | 證據/驗收 |
|---|---|---|---|---|---|
| L0 | — | 核對掛載 AES/CKRS/PA Compiler、工具鏈，封存晚到 REWORK，建立本次 Goal/PLAN/TASKS | Main | DONE | `checks/reviews/round3-late-reworks-tool-canonical-ids.json`、plugin/tool receipts |
| L1 | L0 | 把 229 項工具 `required_by` 全部 canonical 化為 `REQ-AES-NNN`，重建 TOOL-COVERAGE | Main | DONE | 0 bad tokens、683 canonical tokens |
| L2 | L1 | checker 拒絕裸數字/未知/空 token；補 destructive negative | Main | DONE | `scripts/run_checks.py` tool check |
| L3 | L2 | 全量 self-check 18/18（含 final gate）、bundle 6 member/digest、208 co-reach FINAL、130/208/228、mandatory/ADR/trace | Main | DONE | `checks/summary.json` 18/18 PASS，0 blocking |
| L4 | L3 | 啟動全新 fresh 獨立 Reviewer，只讀審查 required_by 修補與全量不縮水；**等待獨立審查通知** | Fresh Reviewer | DONE | `checks/independent-review.json`、raw md、subagent notification |
| L5 | L4 | 收到 ACCEPT 通知後標記 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`，更新 README/MASTER/entry/self-check/goal | Main | DONE | `IMPLEMENTATION-ENTRY.md`、final status fields |
| L6 | L5 | 重建 delivery manifest、secret scan、推送同一 GitHub branch、remote readback | Main | DONE | `delivery/*`、GitHub branch readback |
| L7 | L6 | 本地工程衛生、CLEANUP-MANIFEST、完整 CLOSEOUT/HANDOFF 並上推 | Main | DONE | `CLEANUP-MANIFEST.json`、`CLOSEOUT.md`、`HANDOFF.md` |

