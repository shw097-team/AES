# PACK02 · 領域與需求索引（CKRS-V060-NATIVE-ORCHESTRATION）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-V6-01 — brief/OutcomeContract 對所有研究模式輸出 research_profile、GoalCard、輕薄 ExecPlan 與 orchestration_contract；即使極簡短 Prompt 也要求 native Goal/ExecPlan/min_lanes=2。
- REQ-V6-02 — research Skill 與 config 明定每次研究啟用原生 Goal、ExecPlan、2–4 條唯讀原生子代理；宿主缺少能力時 BLOCKED_HOST_CAPABILITY 或顯式 LIMITED，不得靜默單線或冒充。
- REQ-V6-03 — 提供 research-bootstrap 一次產生 brief/jit/GoalCard/ExecPlan/lane prompts 與 compact receipt；提供 host-receipt-verify 驗證 Goal、ExecPlan、subagent spawn/wait/close 真實 receipt。
- REQ-V6-04 — JIT 支援 jit-advance-batch 原子批次推進與 max_gap_rounds；short_fast profile 可使用 minimal required node set，standard/deep 保留完整 O0–O8 與 strict coverage 能力。
- REQ-V6-05 — knowledge-search 新增 search-batch：單一 CLI 執行多查詢、各寫 ledger、回 dedupe summary/compact receipt，預設不輸出完整 findings。
- REQ-V6-06 — 新增 research-closeout 一次執行 report-audit（按 profile strict/advisory）、ledger-summary、manifest-build、manifest-verify，任何必要 gate 失敗回非零且不得假 PASS。
- REQ-V6-07 — 新增 false-premise/security/RFC/工程題型觸發的 cross-document-completeness 短 checklist 與報告欄位（alternatives_considered/later_sources_checked/negative_tests/residual_gaps），避免每題膨脹。
- REQ-V6-08 — 保留既有 104 回歸行為與安全邊界；新功能有 RED→GREEN 正負測試，full pytest、fresh review、RCA/修補/回歸證據、AMBP compile/selfcheck/import 與 push readback 完整；不依賴 PA-ASES runtime。

## 領域概念

- **GoalCard**：供宿主建立/同步原生 Goal 的簡短可驗收成果契約。
- **ExecPlan**：只記任務依賴、唯讀/寫域、lane 分派與驗證的輕薄執行計畫；不重複 Goal 的內容與約束。
- **NativeOrchestrationContract**：每次 CKRS 研究強制使用原生 Goal/ExecPlan/多子代理的契約與 fail-closed 規則。
- **HostReceipt**：由真實宿主 Goal/Plan/subagent 工具事件或 ID 證明的 orchestration receipt，不接受 Python worker 冒充。
- **research_profile**：short_fast/standard/deep 的任務型態路由，決定必要 DAG 節點、審計強度與 gap 回合上限。
