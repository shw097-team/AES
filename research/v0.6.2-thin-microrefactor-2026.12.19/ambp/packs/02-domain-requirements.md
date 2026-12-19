# PACK02 · 領域與需求索引（CKRS-V062-THIN-MICROREFACTOR）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-V62-01 — 加入 deterministic entry-route classifier/certificate：多子問、跨文件/RFC/規範、設計/控制/測試、假前提更正、反證與缺口分析一律 FULL_RESEARCH_GATE；僅明確單一來源/locator lookup 可 NON_RESEARCH_ATOMIC。
- REQ-V62-02 — research-bootstrap 標記並要求 FULL_RESEARCH_GATE；research-closeout 拒絕非 FULL route 或被篡改/缺少 route certificate 的 run。
- REQ-V62-03 — 三份 Skills 對齊 entry precedence 與 closeout 流程：取消重複的 explicit completion verify；closeout 在取得 receipt 時內含 transition。
- REQ-V62-04 — 薄化 full path：standard/short_fast max_gap_rounds=1；固定 contract max_initial_lanes=2/max_total_lanes=4 且 brief 契約值不得被抬高；大於 2 lanes 僅在 brief-bound jit-state 有 gap_rounds>=1、非空 gaps 與非空 gaps 的 O4 事件時允許。
- REQ-V62-05 — tool-budget 新增 search_batches 與 evidence_verify_calls counters；search-batch 實際只執行 case-insensitive unique queries，並保留 submitted/executed 數量。
- REQ-V62-06 — report-audit 加入 deterministic normative-strength 檢查：同句 cited locator 的 modal strength 必須由來源摘錄支持；MUST→SHOULD 或 MAY→MUST 等不匹配使 closeout 在 manifest/completion 前 fail-closed。
- REQ-V62-07 — 新增 v0.6.2 discriminating evaluation protocol/tooling：frozen checklist、0–3 anchored dimensions (max 24)、adversarial calibration anchors、forced pairwise、ceiling v2 gate；與舊 v0.6.1 evidence 隔離。
- REQ-V62-08 — 版本升為 0.6.2 candidate_release，VERSION/README/AGENTS/RELEASE-STATUS 明確區分 current candidate 與 v0.6.1 formal primary；不宣稱正式發布。
- REQ-V62-09 — 新增正負 tests 並維持既有產品/協議回歸；API 與 frozen helpers 相容，無新 runtime dependency，source-as-data 與單一 writer 邊界不變。
- REQ-V62-10 — 完成 PA-ASES AMBP compile/selfcheck/candidate import、FDE 任務 checkpoint、fresh-context review、RCA/修補、全回歸、真實入口與 install probe、evidence manifest 與 REPO push readback。

## 領域概念

- **EntryRouteCertificate**：brief/outcome_contract 中的 deterministic routing certificate，記錄 FULL_RESEARCH_GATE 或 NON_RESEARCH_ATOMIC、reasons 與 question digest。
- **OrchestrationWavePolicy**：限制初始唯讀 lanes 與 gap 後追加 waves，避免無界重複 spawn/wait/close。
- **NormativeStrengthMismatch**：報告句子的 MUST/SHOULD/MAY 等強度不在所列來源 locators 的 modal union 中，交付前 fail-closed。
- **DiscriminatingEvaluationV2**：以 critical checklist、強制配對與對抗性 anchors 取代已飽和 0–4/32 單一均分的本地評測儀器。
