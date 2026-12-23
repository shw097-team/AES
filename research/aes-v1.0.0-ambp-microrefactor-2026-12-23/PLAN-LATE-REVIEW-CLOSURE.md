# PLAN — Late Independent Review REWORK Closure（2026-12-23）

## 目標與邊界
- 目標：完整修補晚到 REWORK `IR-BLOCK-001`（工具 `required_by` 非 canonical token），再跑全量自檢、fresh 獨立審查，取得獨立審查通知後才升格、推送與結案。
- 不縮水：AMBP 維持 130 REQ / 208 DAG / 228 AC / 78 workstreams + 11 gates（六族全量 active）；不得以 MVP、切片或候選層取代最終完整定案。
- 唯一 writer：Main；子代理只讀／互斥 write scope；無第四 runtime/planner/scheduler/daemon/第二 writer。
- 約束：不得修改已發布 tags/ZIP/歷史 evidence、不改 GitHub ruleset、不宣稱 v1 runtime/Release 已完成。
- 邊界：`TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`、CEE `DESCRIPTIVE_ONLY`。

## 模式
`JIT orchestration + HARNESS + LOOP + dynamic DAG`。結案停止條件（全部滿足）：
1. 229/229 工具 `required_by` 全為 canonical `REQ-AES-NNN`，無裸數字/未知/重複/空；
2. `TOOL-COVERAGE.md` 與 registry 同步，`run_checks.py` 對非 canonical token fail-closed；
3. 全量 self-check 含 final-gate PASS，0 blocking；
4. 新 fresh 獨立審查回傳 `ACCEPT` 通知，0 blocking；
5. 升格狀態 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION` 在本地交付與遠端分支一致；
6. manifest/secret scan/remote readback 更新；
7. 本地工程衛生、`CLEANUP-MANIFEST.json`、`CLOSEOUT.md`、`HANDOFF.md` 完成且上推。

## 階段（皆屬同一全量 LOOP）
| Stage | 內容 | 輸出 | Gate |
|---|---|---|---|
| L0 | 掛載核對 AES/CKRS/PA Compiler + 工具鏈、Goal/Plan/Tasks、來源與 REWORK 收據封存 | evidence、`checks/reviews/round3-*` | L-G0 |
| L1 | RCA：canonicalize 全部工具 `required_by`、重建 registry/TOOL-COVERAGE | `TOOLCHAIN-REGISTRY.json`、`TOOL-COVERAGE.md` | L-G1 |
| L2 | 加嚴 checker：split comma、fullmatch、存在性、負例 | `scripts/run_checks.py` | L-G2 |
| L3 | 全量自檢與回歸（bundle 6 member/digest、130/208/228、co-reach FINAL、mandatory/ADR/trace） | `checks/*.json` | L-G3 |
| L4 | Fresh 獨立審查（新 context、只讀、不修補）並**等待審查通知** | `checks/independent-review.json/raw.md` | L-G4 |
| L5 | 升格 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`、更新 README/MASTER/entry/self-check | deliverable + checks | L-G5 |
| L6 | delivery manifest/secret scan/push readback/remote readback | `delivery/`、GitHub branch | L-G6 |
| L7 | 工程衛生（歸位/清除空目錄/封存舊 review）、CLEANUP-MANIFEST、CLOSEOUT、HANDOFF | root files | L-G7 |

## 失敗路由
`MISSING_EVIDENCE→重讀/取得 raw；DESIGN_DEFECT→RCA+patch；TOOL_GAP→SBB/TRC；HOST_LIMIT→誠實 LIMITED+CR；REVIEW_REJECT→回 L1/L2 修補重跑 L3；PUSH_FAIL→保持本地完整並重試安全替代`。不得以改摘要、删 scope、繞過 Grant 或跳過 fresh review 結案。

