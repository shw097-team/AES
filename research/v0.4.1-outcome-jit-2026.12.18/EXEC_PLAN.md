# CKRS Exec Plan — v0.4.1 → v0.5（輕薄版）

## 原則
- 原生 Goal 管最終結果與跨階段停止條件；本 Plan 只管 DAG 依賴、寫入範圍與可執行驗證，避免重複治理。
- 單一 canonical writer：主代理；子代理唯讀候選；隔離 A/B 每格使用獨立 CODEX_HOME/work/TEMP。
- 先證據後升級：v0.5 只針對 v0.4.1 A/B/RCA 暴露的缺口施工，不重做已證有效部分。
- 未達標不改判準、不換 judge；保留反證並回退。

## Phase 1：v0.4.1（T01–T11）
| ID | 任務 | 依賴 | 狀態 |
|---|---|---|---|
| T01 | 基線盤點與既有 RCA 整合 | — | DONE |
| T02 | AMPB v1→v3 編譯、自檢、匯入 | T01 | DONE |
| T03 | v0.4.1 核心契約與 P0/P1 修補 | T02 | DONE |
| T04 | Outcome-JIT O0–O8 動態 DAG | T03 | DONE |
| T05 | 獨立 review + P1/P2 修補 + 全量回歸（101 passed） | T03,T04 | DONE |
| T06 | 凍結公平 A/B protocol/rubric/prompts/runner | T04,T05 | DONE |
| T07 | 2 臂 × 2 repeats 隔離 A/B 實跑 | T06 | RUNNING |
| T08 | Telemetry 比值與盲評裁決 | T07 | PENDING |
| T09 | 未達標之 RCA→修補→回歸（達標則跳過） | T08 | PENDING |
| T10 | v0.4.1 證據、交付與 GitHub readback | T08,T09 | PENDING |
| T11 | v0.4.1 階段收斂與 v0.5 gap 清單 | T10 | PENDING |

## Phase 2：v0.5（T12–T17）
| ID | 任務 | 依賴 | 狀態 |
|---|---|---|---|
| T12 | 由 v0.4.1 實證定義 v0.5 目標、缺口與停止條件 | T11 | PENDING |
| T13 | CKRS + Blueprint Compiler 編制 v0.5 AMBP 並自檢 | T12 | PENDING |
| T14 | 分階段實作 v0.5 最小改動與回歸測試 | T13 | PENDING |
| T15 | 獨立審查、RCA、修補與回歸 | T14 | PENDING |
| T16 | v0.5 隔離 A/B、盲評、telemetry 與門檻裁決 | T15 | PENDING |
| T17 | v0.5 交付、GitHub 推送與最終 handoff（未達標保留反證） | T16 | PENDING |

## 停止條件
- 各階段達標且證據齊備；或
- 經完整 RCA 證明在授權內無法達標，保留最佳可回退候選與未解清單，不假稱成功。
