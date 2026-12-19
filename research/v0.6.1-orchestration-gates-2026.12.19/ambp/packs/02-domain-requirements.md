# PACK02 · 領域與需求索引（CKRS-V061-ORCHESTRATION-GATES）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-V61-01 — 三份 SKILL.md 的 frontmatter 與 body 必須有同一段 mandatory native-orchestration guard；純原子檢索標 NON_RESEARCH_ATOMIC。
- REQ-V61-02 — 新增 host-activation-probe：檢查 Goal、Plan/portable fallback、spawn/send/wait/close；缺必要工具回非零 BLOCKED_HOST_CAPABILITY 且 bootstrap 不產生研究 lanes。
- REQ-V61-03 — research-bootstrap 建立 research-gate.json（PENDING_HOST_ACTIVATION）與 run artifact hash binding；host-receipt-verify 支援 phase activation/completion 並寫 host-activation/host-completion；缺 receipt 或順序錯誤即 fail-closed。
- REQ-V61-04 — 研究型 search/search-batch/engineering-research 支援 --run-dir/--actor；有 gate 時僅 ACTIVE/authorized actor 可執行，lane 禁寫 canonical/final，篡改 run binding 回 ACTIVATION_STALE，跨 run 回 ACTIVATION_STALE。
- REQ-V61-05 — bootstrap 建 profile tool-budget.json；search/search-batch/engineering-research 在執行前原子扣款、去重並限制 search_rounds/total_queries/drilldowns/gated_cli_calls；超硬限回 SEARCH_BUDGET_EXHAUSTED，不得靜默 PASS 或假造 token/wall。
- REQ-V61-06 — research-closeout 必須有 ACTIVE/COMPLETED gate 與相應 activation/completion 證據，保留既有 report-audit、ledger summary、manifest 驗證與路徑安全。
- REQ-V61-07 — 保留舊版非 run-dir 原子查詢相容性；保留 104 項 legacy contract；新 gates 有正負 integration tests、manifest/plugin tree 一致、完整 pytest 通過。
- REQ-V61-08 — 更新 candidate version 0.6.1-gates 文件與 OpenSpec delta；完成 AMBP compile/selfcheck/import、fresh review、RCA fix regression、push readback；main/tag/frozen evidence 零修改。

## 領域概念

- **ResearchGate**：run-dir 綁定的生命週期狀態與 artifact hash gate：PENDING_HOST_ACTIVATION/ACTIVE/COMPLETED/BLOCKED。
- **HostCapabilityProbe**：以實際可得工具觀測判定宿主是否有 Native Goal/Plan/子代理能力；缺能力 fail-closed。
- **ToolBudgetLedger**：只記 runtime 真實可見的 deterministic counters，不表示 token/wall 已被宿主強制。
- **NonResearchAtomic**：單一授權精確查詢的相容模式，不冒充完整 CKRS 研究，也不計為有效 treatment。
