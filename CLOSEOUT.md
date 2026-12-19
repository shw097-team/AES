# AES v0.4.0 — CLOSEOUT

## 1. 身分

- Product：AES `0.4.0` — 全域整合升級候選（`TEST_ENV_ONLY`）。
- AMBP：`2026.12.20-r4`；bundle digest 見 `AMBP/bundle/bundle.json` 與 `core/AES.lock.json`。
- Frontend/UI：無；AES 是 stdlib Python CLI＋契約＋AMBP。
- 前版：v0.3.0 及更早保留於 git 歷史與原 evidence；不作現行 source-of-truth。

## 2. 完成內容

- Owner 2026-12-20 撤回前版相對優勢比較需求與原意；版本升至 `0.4.0`／`2026.12.20-r4`。
- Profile `claim_status` 只允許 `native_plan_e2e`、`formal_release`；退役 key → `PROFILE_INVALID`。
- CEE evaluate 固定 `claim_scope="DESCRIPTIVE_ONLY"`；移除退役結果欄位；保留 preregistration／holdout／provenance 完整性。
- AMBP r4：15 turns、25 REQ、27 DAG、36 AC；OpenSpec 25 scenarios；四 PACK、acceptance、CR-AES-018、Owner 授權同步。
- 保留 CKRS v0.5.0 唯一基線、P-1 快照、v0.5 bridge、live doctor、goal_key、acceptance binding、activation gate、manifest／bundle 硬化。

## 3. 驗證證據

- Unit／integration：`evidence/tests/pytest-v04.txt`、`evidence/tests/pytest-v04-receipt.json`
- E2E：`evidence/e2e/e2e-summary.json`、`evidence/e2e/ckrs-v050-binding-receipt.json`、`evidence/e2e/cee-synthetic-demo.json`
- Fresh review：`evidence/review/`
- Secret scan：`evidence/security/secret-scan-v04.json`
- Delivery drill：`evidence/delivery/build-install-rollback.json`
- Manifest：`DELIVERY-MANIFEST.json`
- Readback／clean clone：`evidence/delivery/remote-readback.json`、`evidence/delivery/clean-clone.json`、`AES_Workspace/FINAL-REMOTE-READBACK.json`
- Engineering LOOP：`evidence/loop/LOOP-LOG-v0.4.0.md`、`docs/LOOP-REPORT.md`

## 4. 保留邊界

- Native Plan E2E `LIMITED`（本機 `plan_available=false`，portable ExecPlan fallback）。
- `host_authenticity_verified=false`；結構 receipt `TEST_ENV_ONLY`／`LOCAL_TEST_ENV_ONLY_STRUCTURAL`。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- CKRS `v0.6.1`／`v0.6.2` 僅失敗反例；不改 upstream workspace、tags、ZIP、receipts。
- CEE 僅描述性比較，無真實效果研究。

## 5. Rollback

- 程式／文件：`git revert` v0.4.0 commits，或回 v0.3.0 `fcf73f6cc510acc05e3bec4a52c5c6f202471603`。
- 安裝：以 delivery drill 的 LKG restore 路徑替換；保留原始候選 evidence。
- 狀態：保留 SQLite／CEE raw；不手改 DB；`UNKNOWN` 依 reconcile policy。
- 不可回升 CKRS 0.6.x。
