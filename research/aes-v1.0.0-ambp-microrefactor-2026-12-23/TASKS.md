# TASKS — 動態任務清單

狀態：`DONE_CLOSED`（Main 更新；T00–T12 全數完成；詳細機器狀態見 `checks/task-ledger.json`）

| ID | 依賴 | 工作 | 狀態 | 證據 |
|---|---|---|---|---|
| T00 | — | 建立 Goal/PLAN/TASKS/工作區與掛載基線 | DONE | GOAL.md、PLAN.md、本檔 |
| T01 | T00 | 全來源 inventory/hash/可定位清單 | DONE | `inputs/source-index.json`（354 files） |
| T02 | T00 | 啟動 3 個並行唯讀子代理（領域、工具/工作包、教程/反向） | DONE | `lanes/`（A/B/C 全數交付） |
| T03 | T01,T02 | 整合現況/意圖/需求/缺口/衝突裁決 | DONE | `lanes/INTEGRATION.md`、`governance/CR-REGISTER.tsv` |
| T04 | T03 | 形成 v1.0.0 完整四 PACK、AMBP 來源與 OpenSpec 投影 | DONE | `deliverable/AMBP/`（130 REQ/208 DAG/228 AC） |
| T05 | T04 | 編譯 Blueprint Compiler bundle 與結構預檢 | DONE | `deliverable/AMBP/bundle/`、`checks/compile.json` |
| T06 | T05 | 破壞性/反向/飄移/覆蓋/防降級/可行性等全套審查 | DONE | `checks/*.json`（17/17 structural PASS） |
| T07 | T06 | RCA、修補、重編、回歸 | DONE | `checks/remediation-log.md` |
| T08 | T07 | fresh 獨立審查與 E2E 施工放行演練 | DONE | `checks/independent-review.json`（ACCEPT）、`checks/blueprint-e2e-drill.json` |
| T09 | T08 | manifest、secret scan、交付封裝與 GitHub push/readback | DONE | `delivery/`、`delivery/remote-readback.json` |


| T10 | T09 | 晚到 REWORK 修正：tool required_by canonicalization + 新 self-check + fresh re-review | DONE | `checks/reviews/round3-late-reworks-tool-canonical-ids.json`、`checks/independent-review.json` |
| T11 | T10 | 升格為 `AMBP_ADMITTED_READY_FOR_IMPLEMENTATION`、更新 README/MASTER/self-check | DONE | `deliverable/AMBP/IMPLEMENTATION-ENTRY.md` |
| T12 | T11 | 工程衛生、封存舊 review、CLEANUP-MANIFEST、CLOSEOUT/HANDOFF、最終 push/readback | DONE | `CLOSEOUT.md`、`HANDOFF.md`、`CLEANUP-MANIFEST.json` |