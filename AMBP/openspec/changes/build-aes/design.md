# Design — AES v0.5.0（AMBP 2026.12.20-r5）

## Context

AES 是 PA-ASES × CKRS 的 thin execution control plane，不是第四個 runtime／scheduler。v0.5.0 把 r2 方案完整內嵌為可施工 AMBP；治理狀態與 runtime 狀態分離：AMBP 為主用可施工，R2-P0..P8 runtime 仍 PLANNED。

## Goals / Non-goals

**Goals**

1. 以 r2 為依據升級 AMBP r5／v0.5.0，新增 REQ-026..036、DAG T28..T38、AC-37..58。
2. 自足內嵌責任權威、契約、CLI、R2-P0..P8／P7-PG、enforcement matrix、Open Owner Decisions 與防降級 DoR。
3. 更正 fixture→無 Native Plan、副本永久唯讀、passive validator 等舊誤讀；保留 v0.4 需求撤回與 CEE 描述性邊界。
4. 重新編譯 bundle、更新 lock、重跑回歸與新證據；R2 runtime 不假稱完成。

**Non-goals**

- 不新增第四 plugin／runtime／scheduler／第二 writer；不改原始上游或 baseline tags。
- 不實作或宣稱 R2-P0..P8 runtime、native adapter、grant gate、真 E2E 已完成。
- 不恢復已撤回相對優勢 claim、不做正式 release。

## Decisions

### D1 — 狀態分離與預授權邊界

Owner 預授權只適用於 AMBP 主用施工基線：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`。runtime 仍 `V040_RUNTIME_BASELINE_R2_TARGET_PLANNED`；新 REQ 全為 normative PLANNED，新 runtime AC 全 PLANNED。不得把文件主用、bundle compile 或 `aes version=0.5.0` 當新 runtime／Native Plan E2E 已完成。

### D2 — Profile claim key 白名單

`claim_status` 只允許：

- `native_plan_e2e`: `LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`（不再誤稱宿主沒有 Native Plan）
- `formal_release`: `NOT_AUTHORIZED`

任何其他 key（含退役 key）→ `PROFILE_INVALID`。正式值／邊界由 profile 與測試釘選。

### D3 — CEE 固定描述性範圍

- 保留 preregistration、holdout、trial cap、duplicate 拒、provenance gate、hash/lock 完整性。
- evaluate 回傳描述性 metrics 與 legacy 觀測欄位；`claim_scope` 恆為 `DESCRIPTIVE_ONLY`。
- 不回傳退役結果欄位；synthetic demo 注記 not evidence。
- legacy verdict／G0–G2 僅供分析相容，不是產品承諾、需求或驗收門檻。

### D4 — 活計畫／執行權威與三 repo 邊界

- 需求/規格權威：AMBP/OpenSpec；實施視圖：Native Plan/Tasks；唯一控制記錄：AES plan_registry append-only CAS；PA checkpoint／CKRS JIT 是從屬 run receipts。
- AES 是 activation/grant/lease/effect/acceptance 唯一決策權威；PA strict execute 在啟動／每 task／每 effect 前新鮮 verify-grant；PA 不得自發 lease/retry/reconcile。
- 原始上游唯讀；AES-PA-ASES／AES-CKRS 是保留 baseline 的候選升級副本，只能另開 candidate branch/version；P7-PG 需 Owner 明示。
- Enforcement 分級：CLI 管理路徑 machine-enforced、Main native tool calls cooperative、native direct=`UNENFORCED_NATIVE_DIRECT`；不宣無法繞過。

### D5 — 追溯、自足與證據

- `sources.json` r5 → PA-ASES compile → bundle；bundle digest 寫入 `core/AES.lock.json`。
- Acceptance 58 案（36 歷史重跑＋11 DOC_CONTRACT_TESTED＋11 runtime PLANNED）、OpenSpec 36 REQ、四 PACK 同步。
- 外部 r2 僅 provenance，規範全部內嵌 AMBP；保留 v0.3/v0.4 evidence，新增版本化 v0.5 evidence。

## Risks

| Risk | Mitigation |
|---|---|
| 把 AMBP 主用誤讀為 runtime 已完成 | 狀態分離欄位、TRUE PLANNED AC 與 fresh review 反查 |
| fixture 被誤讀為宿主無 Native Plan | REQ-028/Spec 明文與文件殘留測試 |
| 新 AC 假 PASS | 文件契約 DOC_CONTRACT_TESTED 與 runtime PLANNED 分列，tests 檢查狀態白名單 |
| 契約只連外部報告、clean clone 不自足 | sources 內嵌全部 vNext 契約／phase／願景，bundle pack 驗證 |
| v0.4 歷史或退休 claim 被覆寫 | 版本化新 evidence；negative tests 禁退役 key與比較宣稱 |

## Migration / Rollback

- Migration：AMBP 版本與 r5 重編、profile 版本／claim 邊界更新；不改既有 SQLite schema／狀態語意（vNext migration 屬 R2-P1 PLANNED）。
- Rollback：revert v0.5 AMBP commits 回 v0.4 baseline `009bf89…`；不回升 CKRS 0.6.x；v0.4 evidence 歷史不改寫。
