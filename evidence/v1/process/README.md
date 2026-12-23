# AES v1.0.0 / AMBP 2026.12.23-r14 — LOOP 施工與審查過程

本目錄是 `research/aes-v1.0.0-fullstack-construction-2026-12-23/` 的 canonical repo 內留存副本，供外部 AI 與工程團隊追溯施工、RCA、回歸與驗收。

## 流程摘要
- 基線：AES `0.11.0` / AMBP `2026.12.22-r12`；目標與實作：AES `1.0.0` / AMBP `2026.12.23-r14`，130 REQ / 208 DAG / 228 AC / 89 workstream rows（78 named + 11 gates） / 229 tools / 30 ADR / 20 CR。
- 控制面：JIT orchestration + HARNESS + LOOP + 動態 DAG；Main 唯一 canonical writer；子代理並行；歷史 r12 及更早 bytes 保留不改。
- 工具鏈：8/8 mandatory tools `QUALIFIED_ACTIVE_CONSUMED`；AMBP inventory 的 `PENDING_*` 欄位只屬 placeholder，不計作 receipts。
- 第一輪 fresh FSAR：**REJECT**，唯一 blocking **BF-01**：`oirp_v1.delta_impact` 直接迭代 canonical `AMBP/sources.json` 的 comma-separated `tasks` / `acceptance_cases` 字串，產生單字元污染。拒絕原文留存在 `evidence/v1/review/history/round4-reject-0e551a5b/`。
- RCA / 修補：新增 `_id_list` 正規化 comma/semicolon/newline 分隔字串，修正 `delta_impact` 的 requirement/task/case/DAG dependency propagation；補上 canonical `REQ-AES-107` 與 `REVISE`/`DELTA`/`RCA_REBUILD` 正回歸。同時修正兩個非阻斷衛生項：移除誤入 repo 的巢狀 `AES/AES/evidence/v1/security/secret-scan.json`；排除不可自我封裝的 `release-pin.json` / `ledger-pin.json` 於 plugin-dist archive 外；工具 receipt 驗證改為開啟並校驗 live probe/consumer 檔案。
- 第二輪 fresh FSAR：**ACCEPT（0 blocking）**；subject `a08e765b452b7dd238adc3fda4a84caf6f59369feee67bbcfe802e4769678b24`（324 files），review digest `7f7e2441c576a1af4e9533c716f90cf36d79b27b96c2aefec26f8df484c93aba`，raw `evidence/v1/review/fsar-raw.md`。
- 最終執行：51/51 full-scope cases PASS，ledger `516b0b72f5f39a864b3a2e40af9c4f16f05400548ac71a6de7002ed989ec9dc9`，`FULL_SCOPE_ACCEPTED`；Mission E2E `ACCEPTED` 且 idempotent reuse `true`；完整 v1+legacy 回歸 `332 passed, 2 skipped`。
- 交付邊界：本地證據一律 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`；外部獨立評測、J5／宿主簽章、作品授權為非阻斷可選，不列 HOLD、不阻斷。

## 檔案
- `GOAL.md` / `PLAN.md` / `TASKS.md`：目標、計畫、任務完成狀態。
- `FINAL-VALIDATION.json`：最終 digest、ledger、review、audit、manifest、secret scan 摘要。
- `scripts/`：研究/施工/封裝/最終證據重建腳本（canonical repo 內對應實作在 `src/aes/`、`scripts/`）。
