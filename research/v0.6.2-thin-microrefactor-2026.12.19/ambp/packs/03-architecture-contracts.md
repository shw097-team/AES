# PACK03 · 架構、契約與宿主（CKRS-V062-THIN-MICROREFACTOR）

## 組件

- **brief routing seam**：在不改 core 搜尋/證據引擎下，先產生 deterministic entry route certificate。
- **orchestration cost seam**：profile counters、gap-round cap、wave verification 與 closeout deduplication。
- **audit normative seam**：利用既有 explicit locator resolution 對 report modal strength 做 fail-closed 比對。
- **evaluation instrument**：獨立研究目錄中的 discriminating protocol/helpers/tests；不修改 frozen v0.6.1 evidence。
- **release/candidate truth**：plugin/version/docs 清楚分離 0.6.2 candidate 與 v0.6.1 formal release。

## 契約

- `EntryRouteV1`：kind=EntryRouteCertificate; mode in FULL_RESEARCH_GATE|NON_RESEARCH_ATOMIC; question_sha256=sha256(question); reasons[]; conservative default FULL_RESEARCH_GATE.
- `NativeOrchestrationContractV2`：保留 required/min_lanes=2/max_lanes=4；新增固定 max_initial_lanes=2,max_total_lanes=4；>2 lanes 需 brief-bound OutcomeJitDag 有 gap_rounds>=1、非空 gaps、非空 gaps 的 O4 event；contract 值若被改大於固定值回 ORCHESTRATION_CONTRACT_TAMPERED.
- `ToolBudgetV2`：保留原四 counters；新增 search_batches/evidence_verify_calls；atomic ledger charge 與 soft/hard refusal；refusal 不寫 output。
- `NormativeStrengthAuditV1`：對含 modal 與 explicit file locator 的 report line，report modal set 必須是該行所有 resolved source excerpts 的 modal union 子集；否則回 NORMATIVE_STRENGTH_MISMATCH 並 ok=false.
- `DiscriminatingEvalV2`：checklist/anchors/forced-pairwise/0–3 ceiling gate 皆 deterministic；calibration key 不在 judge-visible tree；raw judge outputs 不重寫。

## 宿主角色

- Native Codex Goal/Plan/Subagent tools：研究、審查、實作與 LOOP 的原生編排（AVAILABLE_IN_SESSION）
- CKRS v0.6.1 canonical product runtime：研究入口、protocol 與被升級標的產品（LOCAL_TEST_ENV_ONLY）
- PA-ASES Blueprint Compiler + FDE Stack：AMBP compile/selfcheck、candidate import、task checkpoints 與 assure/deliver（LOCAL_TEST_ENV_ONLY）
- GitHub shw097-team/CKRS：branch/main push 與 readback（OWNER_AUTHORIZED）
