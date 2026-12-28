# Owner Authorization — AES v0.6.1 + CKRS v0.5.2 + PA test-only main promotion（2026-12-21）

- 日期：2026-12-21（Asia/Taipei）
- 授權來源：Owner 本回合追加授權（使用者訊息）。
- 授權範圍：
  1. 將已測試候選 AES full-stack-loop（CEE 退役 claim 寫入邊界硬化＋證據）、AES-CKRS metadata drift candidate、AES-PA-ASES 時鐘測試候選全部升格主用、併入各自 main 並發布。
  2. AES `0.6.0` → `0.6.1`（AMBP 維持 `2026.12.21-r7`）；AES-CKRS `0.5.1` → `0.5.2`（metadata/packaging additive patch，新 plugin tree `1ba016ff…`）；AES-PA-ASES test-only main promotion（plugin Product versions `0.3.5`／`0.1.1`、product `0.1.0`、core `core/2026.12.07-r1` 不變）。
  3. 新增版本化 release artifacts、tag、GitHub release 並 readback。
- 邊界（不變）：
  - 保留 `v0.5.0`、`v0.6.0`、CKRS `v0.5.1` 與 PA plugin 舊 tags／bytes；既有歷史 evidence 不改寫。
  - AMBP 維持 `2026.12.21-r7`，bundle digest 不變。
  - `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、外部 HOLD 不變。
  - 不改 upstream `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source`；不改 ruleset／branch protection。
