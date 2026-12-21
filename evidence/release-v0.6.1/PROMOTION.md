# 2026-12-21 全部已測試候選升格主用與發布

Owner 授權將本輪已測試候選全部升格為各自主用、併入 main 並發布。本文件只記錄
事實與邊界，不新增外部資格宣稱。

## 已升格主線

- **AES `0.6.1`**：由候選 `candidate/aes-fullstack-loop-2026-12-21`
  （`023d5b9`）納入 CEE 退役 claim 寫入邊界硬化與 full-stack-loop 證據；
  AMBP 維持 `2026.12.21-r7`；release tag `v0.6.1`。
- **AES-CKRS `0.5.2`**：由候選 `aes-series/aes-ckrs/candidate-aes-fullstack-loop-2026-12-21`
  合併至 `aes-series/aes-ckrs/main`（`cc6cb2c6…`）；修正
  `VERSION.json` `toolchain.blueprint_compiler` metadata drift，並重建一致
  plugin 封裝；plugin tree `1ba016ff…`；release tag `aes-ckrs/v0.5.2`；
  rollback LKG `v0.5.1`。
- **AES-PA-ASES test-only main promotion**：由候選
  `aes-series/aes-pa-ases/candidate-aes-fullstack-loop-2026-12-21` 合併至
  `aes-series/aes-pa-ases/main`（`b891ff42…`）；repo-only tag
  `aes-pa-ases-main-2026-12-21`；plugin 版本維持
  `pa-ases-blueprint-compiler 0.3.5`／`pa-ases-fde-stack 0.1.1`、產品 `0.1.0`／
  core `core/2026.12.07-r1` 不變（不重建 plugin ZIP）。

## 驗證結果

- AES：**160 passed, 1 skipped**；CEE 測試 33 passed。
- AES-CKRS：**106 passed**；ZIP 解壓 tree 與來源 tree 一致；官方隔離安裝 probe
  0.5.2，LKG 0.5.1 rollback 通過。
- AES-PA-ASES：**675 passed, 1 skipped**。
- AES 新 ZIP：39 files、158,725 bytes、SHA-256
  `f0dfce4b3c946e5133b265e47d87f830e4a013445d39192decb3ac876f8e7da4`；
  官方隔離安裝 probe 0.6.1 tree match；LKG 0.6.0 rollback 通過。
- 最終 manifest 與 secret scan 結果在檔案凍結後重建並驗證；詳見
  `RELEASE-RECEIPT.json` 與 `DELIVERY-MANIFEST.json`。

## 保留與邊界

- 保留既有 `v0.5.0`／`v0.6.0`／`aes-ckrs/v0.5.1`／PA plugin 舊 tags 與 ZIP
  原始 bytes；不覆寫歷史 evidence。
- `TEST_ENV_ONLY`、`host_authenticity_verified=false`、PA `PRODUCT_HOLD`／J5
  pending、CKRS/AES `LICENSE-PENDING`、CEE `DESCRIPTIVE_ONLY`、R2-P8 runtime
  未實作部分 `PLANNED` 不變。
