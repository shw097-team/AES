# Design — AES v0.4.0（AMBP 2026.12.20-r4）

## Context

AES 是 PA-ASES × CKRS 的薄組合契約，不是第四個 runtime。v0.4.0 是需求撤回與一致性升級，不擴大產品範圍。

## Goals / Non-goals

**Goals**

1. 從現行需求、原始意圖、設計目標、profile、CEE 與驗收中移除前版相對優勢比較。
2. 保留所有 v0.3.0 的 baseline、快照、安全與證據誠實機制。
3. 重新編譯 r4 AMBP，完成完整本地與交付驗證。

**Non-goals**

- 不新增功能承諾、不建立新效果 claim、不做正式 release。
- 不改 upstream workspaces、不重作原生能力、不新增第四 plugin。

## Decisions

### D1 — 需求撤回，不是改標為待證

Owner 要求直接刪除該需求與原意。因此不把它改名成新的待證 claim 或限制條目；只保留 CEE 描述性比較能力。

### D2 — Profile claim key 白名單

`claim_status` 只允許：

- `native_plan_e2e`: `LIMITED_PORTABLE_FALLBACK_ON_HOST_WITHOUT_NATIVE_PLAN`
- `formal_release`: `NOT_AUTHORIZED`

任何其他 key（含退役 key）→ `PROFILE_INVALID`。

### D3 — CEE 固定描述性範圍

- 保留 preregistration、holdout、trial cap、duplicate 拒、provenance gate、hash/lock 完整性。
- evaluate 回傳描述性 metrics 與 legacy 觀測欄位；`claim_scope` 恆為 `DESCRIPTIVE_ONLY`。
- 不回傳退役結果欄位；synthetic demo 注記 not evidence。
- legacy verdict／G0–G2 僅供分析相容，不是產品承諾、需求或驗收門檻。

### D4 — 其他邊界不變

- CKRS v0.5.0 pin 與 plugin tree 不變；0.6.x legacy 僅歷史。
- P-1 快照、單一 Owner、Main canonical writer、LOOP ≤5、delivery rounds ≤3 不變。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license PENDING；formal release NOT_AUTHORIZED；native Plan LIMITED；host_authenticity_verified=false。

### D5 — 追溯與證據

- `sources.json` r4 → PA-ASES compile → bundle；bundle digest 寫入 `core/AES.lock.json`。
- Acceptance 36 案、OpenSpec 25 REQ、四 PACK 同步。
- 保留 v0.3.0 evidence；新增 v0.4.0 LOOP／review／security／delivery evidence。

## Risks

| Risk | Mitigation |
|---|---|
| 舊字眼殘留現行文件 | fresh review 掃描現行 normative 檔案，歷史 evidence 明確標歷史 |
| Profile 仍接受退役 key | negative test + 白名單實作 |
| CEE 結果被誤讀為相對優勢 | `claim_scope=DESCRIPTIVE_ONLY` 固定，測試／E2E 驗證 |
| AMBP bundle 與 sources 不同步 | 重編並更新 lock digest；bundle verify test |
| 驗證不足就宣稱完成 | full pytest、E2E、review、manifest、readback、clean clone |

## Migration / Rollback

- Migration：版本升級與 r4 重編；不變更既有 SQLite schema／狀態語意。
- Rollback：revert v0.4.0 commits，或回 `fcf73f6cc510acc05e3bec4a52c5c6f202471603`；不回升 CKRS 0.6.x。
