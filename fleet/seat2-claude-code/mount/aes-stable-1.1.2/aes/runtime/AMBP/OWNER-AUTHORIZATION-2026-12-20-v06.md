# Owner Authorization — AES AMBP v0.5.0 / 2026.12.20-r6（Runtime 實作施工）

| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-20（Asia/Taipei） |
| 授權依據 | Owner 本回合明確指示：依 AMBP v0.5.0/r5 進行完整實作施工，以 AES + CKRS + PA-ASES FDE Stack + Blueprint Compiler 執行全棧 LOOP；最多 3 iterations；授權憑證推送 `shw097-team/AES` |
| Product version | `0.5.0` |
| AMBP revision | `2026.12.20-r6` |

## 1. 授權範圍

1. 依 `AMBP` v0.5.0/r5 實作 R2-P0..R2-P7 核心 thin control plane runtime：vNext contracts/profile/migration、Native Goal/Plan raw adapter、append-only PlanRevision CAS、ExecutionGrant/LaneLease/verify-grant、PA-ASES strict execute gate、HostEvent/DelegationReceipt/worktree checker、bounded effect/recovery、CKRS v0.5 research handoff、PA assure/deliver receipts 與統一 evidence manifest。
2. 依授權在 `AES_Workspace/AES-PA-ASES` 與 `AES_Workspace/AES-CKRS` 的 candidate branch 加入 additive 接縫；**baseline commit/tree/tag、上游 plugin identity、version、ZIP 與 license 不動**；原始 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀。
3. 修補必要的 AMBP 條文、acceptance、bundle、lock 與文件，使實作狀態與證據一致；產物置於 `upgrade-2026.12.20-runtime-v05/` 與版本化 evidence。
4. 使用本機憑證推送 `shw097-team/AES` main 並 readback；憑證不入 repo/log/argv。

## 2. 不變邊界

- 單一 Owner；Main 唯一 canonical writer；3 plugins＋1 active profile family＋1 CLI；不新增第四 plugin/runtime/scheduler/第二 writer。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`；本地 raw parser 只為 `HOST_RAW_VERIFIED_LOCAL` 結構等級，不是 host 密碼學證明。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 僅失敗反例；CEE 固定 `DESCRIPTIVE_ONLY`。
- **R2-P7-PG Promotion Gate** 仍須 Owner 另案明示，不在本次授權自動通過。
- **R2-P8**（OIRP/AIKD/SBB/RCA/CEE/CI 硬化）仍為可選另案，不在本次必要施工範圍。

## 3. 實作驗收邊界

- R2-P0..R2-P7 以本地程式、pytest、負測、故障注入、真實 worktree、PA/CKRS candidate integration 與版本化 raw 證據驗收。
- 未具備真實 host raw 來源的部分，只能記載 `HOST_RAW_VERIFIED_LOCAL`（本機 raw 檔 parser 驗證）或 `COOPERATIVE_OBSERVATION`；不得升級為 host attestation、正式 qualification 或無限制 native E2E。
- 本授權不變更原始上游或 baseline tags；不解除 HOLD/license，不宣正式 release。
