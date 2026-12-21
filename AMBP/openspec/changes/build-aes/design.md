# Design — AES v0.5.0（AMBP 2026.12.21-r7）

## Context

AES 是 PA-ASES × CKRS 的 thin execution control plane，不是第四個 runtime／scheduler。v0.5.0/r7 把 r2 方案內嵌並完成 R2-P0..R2-P7 runtime 實作與本地測試（TEST_ENV_ONLY）；治理狀態與 runtime 狀態分離，R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。

## Goals / Non-goals

**Goals**

1. 以 r2 為依據升級 AMBP r7／v0.5.0，新增 REQ-026..036、DAG T28..T38、AC-37..58。
2. 自足內嵌責任權威、契約、CLI、R2-P0..R2-P7 實作、P7-PG／P8 另案、enforcement matrix、Open Owner Decisions 與防降級 DoR。
3. 更正 fixture→無 Native Plan、副本永久唯讀、passive validator 等舊誤讀；保留 v0.4 需求撤回與 CEE 描述性邊界。
4. 重新編譯 bundle、更新 lock、重跑回歸與新證據；本地 TEST_ENV_ONLY 實作不冒充 host attestation 或正式完成。

**Non-goals**

- 不新增第四 plugin／runtime／scheduler／第二 writer；不改原始上游或 baseline tags。
- R2-P7-PG Promotion Gate 與 R2-P8 不在本輪必要範圍；不宣 host attestation／無限制 native E2E／正式 qualification／release。
- 不恢復已撤回相對優勢 claim、不做正式 release。

## Decisions

### D1 — 狀態分離與預授權邊界

Owner 預授權適用於 AMBP 主用施工基線與 R2-P0..R2-P7 本地實作施工：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；runtime 為 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`（TEST_ENV_ONLY）。R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）；不得把 local raw、bundle compile 或 `aes version=0.5.0` 當 host attestation／正式 qualification 完成。

### D2 — Profile claim key 白名單

`claim_status` 只允許：

- `native_plan_e2e`: `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`（本機 raw adapter 已實作；仍非 host attestation，不誤稱宿主沒有 Native Plan）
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

- `sources.json` r7 → PA-ASES compile → bundle；bundle digest 寫入 `core/AES.lock.json`。
- Acceptance 58 案（36 歷史重跑＋11 DOC_CONTRACT_TESTED＋9 runtime PASS_TESTED local＋2 PLANNED）、OpenSpec 36 REQ、四 PACK 同步。
- 外部 r2 僅 provenance，規範全部內嵌 AMBP；保留 v0.3/v0.4/v0.5 evidence，新增版本化 r6 evidence。

## Risks

| Risk | Mitigation |
|---|---|
| 把 AMBP 主用或 local TEST_ENV_ONLY 誤讀為正式完成 | 狀態分離欄位、AC-57..58 PLANNED 與 fresh review 反查 |
| fixture 被誤讀為宿主無 Native Plan | REQ-028/Spec 明文與文件殘留測試 |
| 新 AC 假 PASS | 文件契約 DOC_CONTRACT_TESTED、AC-48..56 local PASS_TESTED 與 AC-57..58 PLANNED 分列，tests 檢查狀態白名單 |
| 契約只連外部報告、clean clone 不自足 | sources 內嵌全部 vNext 契約／phase／願景，bundle pack 驗證 |
| v0.4 歷史或退休 claim 被覆寫 | 版本化新 evidence；negative tests 禁退役 key與比較宣稱 |

## Migration / Rollback

- Migration：AMBP r7、profile vnext_runtime／claim 邊界更新；control_ledger 以 additive tables 共用既有 SQLite，legacy 行為保留（R2-P1 已實作並本地測試）。
- Rollback：revert v0.5 AMBP commits 回 v0.4 baseline `009bf89…`；不回升 CKRS 0.6.x；v0.4 evidence 歷史不改寫。

## AMBP r7 升級設計（2026.12.21-r7）

- `sources.json` r7 → PA-ASES Blueprint Compiler compile → bundle（6 members）→ bundle digest `ef7019b03061794e55021bee1a23ea17c04213dc3c6dc18b141f3bb4c7feb964` 寫入 `core/AES.lock.json`。
- Profile `ambp_revision=2026.12.21-r7`，新增 `ambp_status=AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`、`r2_p8_status=AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（load_profile 契約不變）。
- `plugin-dist/aes/runtime` 同步 src/core/AMBP；`AMBP/r7/` 提供藍圖追溯矩陣、工具鏈覆蓋矩陣、自檢與破壞性缺漏測試紀錄。
- 回滾：revert r7 commit 回 r6（bundle digest 016fd307…）或 v0.4 baseline；不改 tag v0.5.0；v0.3–r6 歷史 evidence 不改寫。
