# HANDOFF｜AES-CB01-2026-12-29（卡48 熔斷查核點真接線）

- **Ticket**：`AES-CB01-2026-12-29`
- **Parent goal**：native goal `01a2c216-af30-7a90-b9a8-120d5426211f`
- **Plan**：`P-AES-CB01-R1`（`PLAN.md` / `TASKS.tsv` / `TASK-LIST.md`）
- **Claim ceiling**：`TEST_ENV_ONLY`
- **Owner acceptance for this ticket**：`PENDING_OWNER`（P2 baseline/card21 的 Owner acceptance 為歷史既成事實，不冒充本票接受）
- **Status**：`CLOSEOUT_READY_PENDING_OWNER_ACCEPTANCE` — 施工、故障注入 (a)–(g)、全量回歸、第二席 fresh-context review（ACCEPT／blocking 0）、delta gate ALLOW、封存讀回與結案報告均已完成；到此即停，下一階段待 Owner 授權。

## 已完成的核心交付

1. **唯一強制點**：`AES/src/aes/p2/circuit_breaker.py::admit_repair`；唯一 action wrapper `AES/src/aes/p2/repair_harness.py::run_harness_repair`；真實 CLI `AES/scripts/work_order_repair_harness.py admit-repair`。靜態證明見 `evidence/ENFORCEMENT-POINT-PROOF.json`。
2. **持久計數**：工單目錄內 `circuit-breaker/state.json`，`blocking_id`＋結構化 `family_fingerprint` 雙鍵；結構欄為 `invariant_id`、`rule_id`、`control_point`、`failure_mode`；名稱、標題、訊息、例句不進指紋。
3. **修補前拒絕對**：同號 blocking ≥3 輪／已命名機制根因後同族再重演 1 次／連 2 輪實例修補 blocking 不降，任一成立即拒絕逐實例修補。判定器逾時、空回傳、狀態檔損毀、鎖逾時全部 fail-closed。
4. **trip 事件**：`circuit-breaker/trip-events/TRIP-*.json`＋`circuit-breaker/evidence/trip-evidence-*.json`；含工單、blocking 編號、缺陷族、reason codes、計數軌跡、證據包路徑＋digest，並指示總管凍結同族實例修補、派副手；AES 不含 RCA 模板或診斷。
5. **Trip 後流程**：`MECHANISM` admission 需副手裁決；`half_open_unlock` 需機制改造收據＋已記錄 PASS 審查＋量測探針批計畫；typed `PROBE_BATCH` 通過才清 family；探針失敗／逾時再 trip，總管呈報，不推 Owner。
6. **卡20 回放**：`evidence/fixtures/card20-b05-attempt05-10.json` 逐條抽自卡20原件；ATTEMPT-05..10 共用同一結構指紋；前四輪結構修補為 MECHANISM，不誤跳；換詞 instance 領域在 production harness 真實工單上 trip。
7. **MAKER 登記**：封閉生成改造、fuzz 擴面、嚴重度地板只登記（`MAKER-QUEUE-REGISTRATION.json`），並附同一套 7 項故障注入判準與升級觸發；不施工、不寫卡21目錄。
8. **卡21 對帳**：`CARD21-RECONCILIATION.json`；PATCH_BASE 4 列已由卡21修補封存；本票不雙寫、不重開卡21出口門、不把卡21綠當本票新鮮證據。
9. **安裝版**：本票未刷新本機 Codex cache／seat2 mount，如實列為 drift；workspace build revision 為 `p2-20261229-cb01`，封存 ZIP 本地讀回；不宣稱 installed=sealed。

## 入口

- `GOAL.md` / `PLAN.md` / `TASKS.tsv` / `TASK-LIST.md` / `LOOP-LOG.md`
- `NINE-DIM-BASELINE.md` / `SOURCE-RECONCILIATION.tsv` / `DESIGN-THREE-QUESTIONS.md`
- `evidence/acceptance/ACCEPTANCE-MATRIX.json`
- `evidence/real-work-order/REAL-WORK-ORDER-EVIDENCE.json`
- `evidence/mutation/MUTATION-RECEIPT.json`
- `evidence/ENFORCEMENT-POINT-PROOF.json`
- `CLOSEOUT-REPORT.md`（結案正本）
- `FIVE-CONDITIONS-RECONCILIATION.json`（五條件 machine-readable）
- `evidence/second-seat/SECOND-SEAT-REVIEW.json`（第二席 ACCEPT／blocking 0）
- `evidence/security/SECRET-SCAN-SUMMARY.json`（AES／room secret scan 全綠）
- `EVIDENCE-INDEX.json`／`EVIDENCE-INDEX.md`（全部 room evidence sha256）

## 下一階段（不在本票）

待 Owner 授權下一階段；本票不上推發布、不擴四件套其餘三件、不動卡30/31/44/54/17 自有目錄或在跑房 subject。
