# GOAL — AES 全棧 LOOP 續作（2026-12-21）

## Objective

依 2026-12-21 Owner 授權與追加裁定，接續 `AES_Workspace` 的「CKRS v0.6 升級／AES 全棧 LOOP」未竟項目：

1. 先建立並持續維護唯一 Goal、PLAN、TASKS 與 JIT 動態 DAG。
2. 處理可自動完成的工程項目：時鐘相依測試、R2-P8／CKRS 可安全 additive 施工切片、授權事實包、外部工具資格資料、自動化回歸。
3. 以原生多子代理並行研究／審查、Main 唯一 canonical writer，執行「實作 → 審查／測試 → RCA → 修補 → 回歸 → 驗收」。
4. 將本輪過程、證據、產物與交付保存於 `C:\Projects\Agent_Workspace\AES_Workspace`，並推送至 `shw097-team/AES` 的可追溯分支。

## Non-blocking Owner decisions (2026-12-21)

- 作品授權：先維持現狀（全部權利保留；all rights reserved）。
- 自動檢查與新功能：只跑自動測試、不改 ruleset／branch protection，不影響已發布版本、tag 或 release assets。
- 外部獨立評測：不做；本專案僅供個人與社群使用。
- 外部蓋章（J5／宿主簽章）：維持待簽，不影響日常使用。
- 以上全部列為非阻斷，日後無須主動重複提醒，等 Owner 主動提出變更。

## Hard boundaries

- 不改寫既有 `v0.5.0`／`v0.6.0`／`aes-ckrs/v0.5.1`／PA plugin tags 或既有 release ZIP bytes。
- 不更動 GitHub ruleset、branch protection 或 required checks。
- 所有施工變更只在獨立候選分支；Main 是唯一 canonical writer。
- 保留 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、`PRODUCT_HOLD`、`DESCRIPTIVE_ONLY` 等既有邊界；不得把候選或本地結構測試冒充正式資格。
- 憑證不得進 repo、log、argv、文件或 artifact。

