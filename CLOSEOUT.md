# AES v0.3.0 — CLOSEOUT（2026-12-20）

## 1. 身分

- Product：AES `0.3.0` — 全域整合升級候選（`TEST_ENV_ONLY`）。
- AMBP：`2026.12.20-r3`；bundle digest 以 `AMBP/bundle/bundle.json` 與 `DELIVERY-MANIFEST.json` 為準。
- Frontend/UI：無新增；AES 是 stdlib Python CLI + 契約／AMBP。
- 前版：v0.2.0／`2026.12.19-r2` 保留在 git 歷史與舊 tags/commits；不是現行 source-of-truth。

## 2. 完成內容

- P-1：`AES-PA-ASES`（PA main `8a9493e`）與 `AES-CKRS`（CKRS main `2ec7090`／v0.5.0）於 `AES_Workspace` 建獨立 clone；tree/plugin tree 匹配、無 origin、baseline tag、SHA inventory；原始 repo 未改。
- CKRS v0.5.0 rebaseline：profile pin `ckrs@0.5.0`／tree `6fbabda…`；`bind-ckrs-v050` 驗 brief↔JIT、audit、query summary、manifest 與 canonical report；legacy 0.6.1 binding 被 active activation 拒。
- Live doctor：`--ckrs-root` 以子程序唯讀讀回 CKRS name/version/tree/runtime dependency；不符 fail-closed。
- Goal/Plan/loop：`goal_key` 必填 64-hex；同 key alias → `GOAL_KEY_CONFLICT`；ACCEPTED 需 `acceptance_digest` + `evidence_ref`；三輪不重置。
- Activation：`--ckrs-full` 必填 v0.5 binding；M1 必有 `single_lane_reason`；`SINGLE_LANE_JUSTIFIED_REQUIRED`。
- CEE：非 synthetic trial 需 telemetry/raw_ref/independent judge provenance；缺則 `EVIDENCE_UNVERIFIED`／`NOT_PROVEN`；synthetic 只證 harness。
- AMBP r3：14 turns、24 REQ、26 DAG rows、35 acceptance cases；PA-ASES Blueprint Compiler 編譯／bundle 驗證。

## 3. 驗證證據（已收斂；最終 push readback 同步於 workspace `FINAL-REMOTE-READBACK.json`）

- P-1 preimage／receipt：`evidence/freeze/`（repo）＋ `AES_Workspace/freeze-manifests/`。
- Unit/integration raw：`evidence/tests/pytest-v03.txt`、`evidence/tests/pytest-v03-receipt.json`。
- E2E：`evidence/e2e/e2e-summary.json`、`evidence/e2e/ckrs-v050-binding-receipt.json`、`evidence/e2e/ckrs-binding-check.json`。
- 外部 CKRS v0.5 run：`evidence/external/ckrs-v050-run-2026-12-20/`。
- Fresh review：`evidence/review/`。
- Secret scan：`evidence/security/secret-scan-v03.json`（0 findings）。
- Delivery：`evidence/delivery/`；reviewed subject `5f770a1` 的 remote readback 與 delivery drill 已入 repo；最終 bookkeeping commit 的 remote readback／clean clone 以 workspace `upgrade-2026.12.20-v03/delivery-final/` 與 `FINAL-REMOTE-READBACK.json` 為準。
- Engineering LOOP ≤5：`evidence/loop/LOOP-LOG-v0.3.0.md`。

## 4. 保留邊界

- `1+1>2`、品質／成本優勢 `NOT_PROVEN`。
- Native Plan E2E `LIMITED`（本機 `plan_available=false`，portable ExecPlan fallback）。
- `host_authenticity_verified=false`、本地證據 `TEST_ENV_ONLY`、`STRUCTURAL_ONLY_LOCAL_TEST`。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；AES formal release `NOT_AUTHORIZED`。
- CKRS 0.6.1／0.6.2 僅反例；不改原 tags/ZIP/receipts；不改 PA-ASES/CKRS 原 Workspace。

## 5. Rollback

- 程式/文件：`git revert` 本次 v0.3.0 commits，或 checkout 前版 `06da116…`。
- CKRS binding：移除 `ckrs_v050_bridge` 呼叫並停用 `--ckrs-full`；不可回升 0.6.1。
- State：保留 SQLite/CEE 原始檔；不手改 DB。安裝候選以私人 wheel/install 目錄替換回復，LKG drill 見交付 evidence。

