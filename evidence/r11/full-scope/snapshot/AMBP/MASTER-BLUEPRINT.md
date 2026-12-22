# AES AMBP 2026.12.22-r11 — FSCL Master Blueprint

唯一核心是 Full-Scope Evidence-Gated LOOP（FSCL），不是新增第四 runtime；本版為 **AES 0.10.0**，治理狀態 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`：

1. **FSOC**：`AES_FULL_SCOPE_CONTRACT` 保存所有 REQUIRED outcomes、來源、必要案例、statement、lineage 與 excluded authority；`check_scope_preservation` 拒移除/optionalize。
2. **Oracle Lock**：`AES_ORACLE_LOCK` 綁定 scope digest 與 typed oracle；`compare_oracle_locks` 以 `ORACLE_DOWNGRADE_DENIED` 拒絕 85→75 等降級，不硬編領域門檻。
3. **SBB-LI**：單一 FDE SBB core、Compiler 前置與 Execute 施工雙入口、Design/Build/Evolution 三階段；決策記錄綁定 outcome、fit-gap、consumer task 與 output digest；Compiler PACK03/04 消費。
4. **TRC/JIT**：每 task 14 能力 exact-set；trigger 由 features 推導；raw/consumption receipt 必須存在且 kind/task/digest/effect 相符；qualification 不得自我消費。
5. **FSAR**：distinct-context full-scope reviewer 讀 immutable snapshot，重建原意、審全量、findings→repair；只讀且無終態權。
6. **Mission Acceptance**：TASK/PHASE 只記局部並保持 Mission OPEN；MISSION 必須真 ledger + FSAR + exact cases + full binding + CAS，唯一交易寫入 ACCEPTED。
7. **EDL/DF**：D3/D4 同 oracle 紅→修補→綠；DF-01..20、FS-01..12、SBB-01..10 成為永久負向/正向回歸。
8. **能力保全契約**：保留 `GoalBinding`、`PlanRevision`、`AcceptanceReceipt`、`ReviewerReceipt`、`CKRSResearchRequest`、`CKRSResearchHandoff`、`AIKD`、`OIRP`、`CEE DESCRIPTIVE_ONLY`、`RCA`、`Assure`、`Deliver`；`ExecutionGrant`/`LaneLease`/`EffectAttempt`/`TASK/PHASE/MISSION` 皆在同一薄控制面，無第四 runtime。

權威順序：Owner 最新明示 > Owner authorization r13 / CR-AES-028 > `AMBP/sources.json` r11 / OpenSpec > Blueprint/profile > 一般文件。所有本地證據標 `TEST_ENV_ONLY`，不冒充宿主簽章。
