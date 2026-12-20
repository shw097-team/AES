# AES v0.5.0 — AMBP CLOSEOUT

## 1. 身分

- Product／套件識別：AES `0.5.0`（AMBP `2026.12.20-r5`）。
- Governance：`AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`（AMBP 規範／施工計畫主用）。
- Runtime：`V040_RUNTIME_BASELINE_R2_TARGET_PLANNED`（R2-P0..P8／P7-PG ALL PLANNED）。
- Qualification：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；formal release `NOT_AUTHORIZED`。
- 前版 v0.4.0 及更早保留於 git 歷史與原 evidence，不改寫。

## 2. 完成內容

- 依 r2 方案升級 `AMBP/sources.json`、四份 Blueprint、OpenSpec、acceptance、Owner v05、CR-AES-019 與現行文件。
- 新增 REQ-AES-026..036（36 REQ）、DAG T28..T38（38 DAG）、AC-AES-37..47 文件契約 `DOC_CONTRACT_TESTED`、AC-AES-48..58 runtime `PLANNED`（58 AC）。
- 自足內嵌 vNext 契約、狀態權威、命令介面、enforcement matrix、R2-P0..P8／P7-PG、Open Owner Decisions、DoR 與防降級。
- 版本／profile／lock 升至 `0.5.0`／r5；`native_plan_e2e=LIMITED_NATIVE_BINDING_NOT_IMPLEMENTED`；保留退役 claim key 拒絕、CEE `DESCRIPTIVE_ONLY`。
- PA-ASES Blueprint Compiler 重編 bundle；lock digest 同步；保留 v0.4 可執行契約與歷史證據。

## 3. 驗證證據

- Unit／integration：`evidence/tests/pytest-v05.txt`、`evidence/tests/pytest-v05-receipt.json`
- E2E：`evidence/v05/e2e/e2e-summary.json` 及 receipts
- Fresh review：`evidence/review/fresh-review-v05-*.md`
- Secret scan：`evidence/security/secret-scan-v05.json`
- Delivery drill：`evidence/v05/delivery/build-install-rollback.json`；post-push readback／clean clone：`upgrade-2026.12.20-v05/delivery/remote-readback.json`、`clean-clone.json`、`REPORT.md`
- Manifest：`DELIVERY-MANIFEST.json`
- Engineering LOOP：`evidence/loop/LOOP-LOG-v0.5.0.md`、`docs/LOOP-REPORT.md`

## 4. 保留邊界與限制

- 原始 `PA-ASES_Workspace`／`CKRS_Workspace`／`source` 未改；`AES-PA-ASES`／`AES-CKRS` baseline commit/tree/tag 不動；本輪未開 runtime candidate branch。
- R2 runtime（adapter、plan registry、orchestrator、grant/lease、delegation/worktree、CKRS handoff、PA assure/deliver、P7-PG、P8）全部 PLANNED，未宣稱已實作或 Native E2E 通過。
- CKRS `v0.6.1`／`v0.6.2` 僅失敗反例；CEE 僅描述性；PA `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- `host_authenticity_verified=false`；結構 receipt 全是 `TEST_ENV_ONLY`／`LOCAL_TEST_ENV_ONLY_STRUCTURAL`。

## 5. Rollback

- 回 v0.4 baseline commit `009bf89be447af50240e22fbbbff6a9341a5a9f1`；歷史 evidence 保留。
- 安裝回 LKG（delivery drill 記錄）；不手改 SQLite／CEE raw；不回退 CKRS 0.6.x。
