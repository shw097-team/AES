# AES v0.5.0 — AMBP CLOSEOUT

## 1. 身分

- Product／套件識別：AES `0.5.0`（AMBP `2026.12.20-r6`）。
- Governance：`AMBP_MAIN_PRIMARY_RELEASED`（Owner 2026-12-20 升格主用／發布，release tag `v0.5.0`；原 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`）。
- Runtime：`V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`（R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已核准 promotion／發布；R2-P8 PLANNED）。
- Qualification：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；AES release status `MAIN_PRIMARY_RELEASED_V0_5_0`；PA/CKRS J5／license 邊界不變。
- 前版 v0.4.0 及更早保留於 git 歷史與原 evidence，不改寫。

## 2. 完成內容

- 完成 AES v0.5.0/r6 R2-P0..R2-P7 runtime：vNext contracts/profile/migration、Native raw adapter、append-only PlanRevision CAS、ExecutionGrant/LaneLease/PA strict gate、HostEvent/DelegationReceipt/worktree、bounded effect/recovery、CKRS v0.5 handoff、PA assure/deliver receipts 與統一 manifest。
- 新增 `control_ledger.py`、`host_adapter.py`、`plan_registry.py`、`orchestrator.py`、`delegation.py`、`effects_v2.py`、`research_adapter.py`、`paases_evidence.py` 與 vNext CLI；保留 v0.4 可執行契約。
- 在 `AES-PA-ASES` candidate `candidate/aes-v050-strict-gate` 加 strict execute gate／receipts；`AES-CKRS` candidate `candidate/aes-v050-handoff` 加只讀 `aes-handoff`；baseline tag 與原始上游不動。
- sources r6：17 turns／36 REQ／38 DAG／58 AC；AC-48..56 本地 `PASS_TESTED`（TEST_ENV_ONLY）；AC-57..58 仍 `PLANNED`。
- profile／lock 為 `0.5.0`／r6；`native_plan_e2e=LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`；保留退役 claim key 拒絕、CEE `DESCRIPTIVE_ONLY`；Blueprint Compiler 重編 bundle 並同步 lock digest。

## 3. 驗證證據

- Unit／integration：`evidence/tests/pytest-v06.txt`、`evidence/tests/pytest-v06-receipt.json`（r5／v0.4 歷史 raw 保留）
- E2E：`evidence/vnext/e2e/e2e-summary.json` 及 receipts
- Fresh review：`evidence/review/fresh-review-v06-code.md`
- Secret scan：`evidence/security/secret-scan-v06.json`
- Delivery drill：`evidence/vnext/delivery/build-install-rollback.json`；post-push readback／clean clone：`upgrade-2026.12.20-runtime-v05/REPORT.md` 與 workspace delivery evidence
- Manifest：`DELIVERY-MANIFEST.json`
- Engineering LOOP：`evidence/loop/LOOP-LOG-v0.5.0-r6.md`、`docs/LOOP-REPORT.md`

## 4. 保留邊界與限制

- 原始 `PA-ASES_Workspace`／`CKRS_Workspace`／`source` 未改；`AES-PA-ASES`／`AES-CKRS` baseline commit/tree/tag 不動；候選升級只在獨立 candidate branch，未公開散布。
- R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 與 R2-P8 仍 PLANNED；未宣稱 host attestation、無限制 Native Plan E2E、正式 qualification、release 或解除 HOLD/license。
- CKRS `v0.6.1`／`v0.6.2` 僅失敗反例；CEE 僅描述性；PA `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- `host_authenticity_verified=false`；結構 receipt 全是 `TEST_ENV_ONLY`／`LOCAL_TEST_ENV_ONLY_STRUCTURAL`。

## 5. Rollback

- 回 v0.4 baseline commit `009bf89be447af50240e22fbbbff6a9341a5a9f1`；歷史 evidence 保留。
- 安裝回 LKG（delivery drill 記錄）；不手改 SQLite／CEE raw；不回退 CKRS 0.6.x。
