# AES v1.0.0 全棧微重構 R0 研究交付包（2026-12-23）

> **狀態：`LIMITED`／研究整合完成；`release_authorized=false`；`host_authenticity_verified=false`；本地證據 `TEST_ENV_ONLY`。**
> 這是供外部 AI 與工程團隊參照的 R0 研究交付，不是 Owner CR、施工 Grant 或 v1.0.0 發布證明。

## 先讀入口
1. `research-report.md` — 唯一 canonical 研究報告（含 11 個維度、來源定位、RCA、架構、18 R0 包、反證、限制與建議）
2. `PLAN.md` / `TASKS.md` — 研究與後續施工前置計畫／可執行任務清單
3. `goal-plan-tasks.json` / `research-dag.json` / `tasks.json` — goal、PLAN、18 包 DAG 與機器可讀 TASKS
4. `current-state-gap-matrix.csv` — AES 0.11.0 現況 vs v1.0.0 目標（26 項落差）
5. `external-research.md` — 2026-11-01 至 2026-12-23 外部研究與反證
6. `gap-closure.md` — O4 真實缺口 → O1b/O3b 定向重讀紀錄
7. `source-manifest.json` / `evidence-ledger.md` / `reverse-audit.md` / `intent-quotes.md`
8. `evidence/evidence-result.json`、`challenges/o6/challenge-result.json`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`

## 核心結論
- **ADOPT**：以現行 AES 0.11.0 控制面為主，收斂成「一個 Native Codex 引擎＋雙核心（CKRS／PA-ASES）＋三個 Plugin（CKRS／Blueprint Compiler／FDE Stack）＋七項 JIT 能力＋三個成果成熟度（R／B／E）」；不新增第四 Runtime、第二 Planner、第二 Scheduler 或第二 canonical writer。
- **HOLD**：v1.0.0 正式施工與 Release；先關閉 CKRS 版本 pin、RRR/ABAR stage admission、R0-16 242 教程語義、AIKD raw/NRTV、真 host telemetry、fresh RRR/ABAR/FSAR 與 Owner CR。
- **P0 現況矛盾**：AES profile/README 宣稱 CKRS binding 0.7.0，但 `aes doctor --ckrs-root <mounted>` 實回 `BINDING_MISMATCH`（expected 0.6.0、observed 0.7.0）。
- **現行基線**：commit `6a11fa9870a674c336712f65616215bf11c6e196`；pytest `277 passed, 2 skipped`；manifest `903 files verified`；loop `STRUCTURAL_PASS_ONLY`；r12 FSAR 本地 `ACCEPT`（0 blocking、7 advisory；covered_outcomes=14 active，106 committed universe=14 active+92 inherited）。

## 覆蓋與限制
- 11 份授權核心文件的 hash/行數見 `source-inventory.json`；10 卷 AI 教程 4,683,839 bytes／137,106 行／242 SRC rows 只完成**機械盤點**，未完成 242 條逐項語義採用。
- `evidence-verify` 實跑 2 material claims：因同屬同一來源語料，2/2 均 `INSUFFICIENT`（5 source records→1 independent origin，`research_status=LIMITED`）；未將同源文件硬升 `VERIFIED`。
- O6 challenge 對 release 授權查詢測試 3 candidates、0 匹配，結果 `RESISTED`（同一本地語料來源，非全網證明）。
- 外部搜尋為 `SEARCH_SURFACED + ATTACHMENT_CITED`，未做直接 U1 逐頁 HTTP bytes 取證。
