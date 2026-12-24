# Owner Authorization — AMBP 2026.12.21-r7 + Versioned Promotion r8（2026-12-21）

- 日期：2026-12-21（Asia/Taipei）
- 授權來源：Owner 本回合任務指示（使用者訊息）。
- 授權範圍：
  1. 把本 SESSION 對 AES、AES-CKRS、AES-PA-ASES 的全部施工實作內容升格為主用、發布並併入 MAIN，同步升級 README＋AGENTS。
  2. 正式版本化 promotion CR：AES `0.5.0` → `0.6.0`（AMBP 維持 `2026.12.21-r7`）；AES-CKRS `0.5.0` → `0.5.1`（依 `DEPRECATIONS.md` 新 prereg protocol、重建 release ZIP／install probe／LKG rollback）；AES-PA-ASES Blueprint Compiler `0.3.4` → `0.3.5`、FDE Stack `0.1.0` → `0.1.1`（PA CR＋批准、保留舊 bytes）。
  3. 產出可在 GPT 平台私人建立安裝＋掛載使用的「AES、AES-CKRS、AES-PA-ASES」升級新版 ZIP。
- 邊界（不變）：
  - 保留 `v0.5.0` 舊 tag／bytes；不改寫 v0.3/v0.4/v0.5/r6 歷史 evidence 與既有 AC-AES-01..58。
  - AMBP 維持 `2026.12.21-r7`；PA 產品 `0.1.0`／core `core/2026.12.07-r1` 不變。
  - `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`、CEE `DESCRIPTIVE_ONLY`、formal qualification 不變；外部 HOLD 不得自我認證關閉。
  - R2-P8 runtime 未實作部分仍 PLANNED，不得標 PASS_TESTED。
  - 上游 `PA-ASES_Workspace`、`CKRS_Workspace`、`AES_Workspace/source` 唯讀；只在 AES 系列施工。
