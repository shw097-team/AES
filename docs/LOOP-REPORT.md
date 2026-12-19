# AES v0.1.0 → v0.2.0 升級 — LOOP 報告（2026-12-19；≤3 iterations）

## 結論

> 2026-12-19 後續：Owner 已授權將 v0.2.0 由候選升格為主用（MAIN_PRIMARY）並併入 main；見 `CLOSEOUT.md`、`HANDOFF.md` 與 `AMBP/governance/CR-REGISTER.md` CR-AES-011。

- **交付狀態**：AES `0.2.0` **主用版本 `MAIN_PRIMARY`**（AMBP `2026.12.19-r2`；Owner 2026-12-19 由候選升格並併入 main）；`1+1>2` 等主張與外部 HOLD 不變；非正式 OSS release（`formal_release=NOT_AUTHORIZED`）。
- **本輪完成**：activation 強制閘門（CLI＋SQLite 單一 active Goal/Plan＋round/effect 消費）、全 effect mission 隔離、CEE 完整性硬化、manifest/bundle/CKRS bridge/CLI/profile/scope/probe/lane worktree 硬化、AMBP r2 更新＋PA-ASES Blueprint Compiler 重編 bundle、CKRS 0.6.1 research gate（2 讀子代理＋strict closeout）、真跑測試/E2E、fresh review、manifest/secret scan/push/readback 與 clean clone 驗證（見 `evidence/*`）。
- **保留邊界**：`1+1>2`、品質/成本勝過原生＝`NOT_PROVEN`；native Plan E2E＝`LIMITED`（`plan_available=false`）；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`/J5 pending；CKRS v0.6.1 release/license 與 AES LICENSE 不變（`LICENSE-PENDING.md`）；PA-ASES/CKRS 原 workspace 全程唯讀未改。

## 全棧 LOOP（3 iterations，early stop）

| Iter | 主要活動 | 結果 |
|---|---|---|
| 1 | CKRS 0.6.1 gate 研究（probe→bootstrap→2 唯讀 lanes→activation verify→3 lexical searches→JIT O0–O8→completion→closeout）；AMBP r2 檔案更新；PA-ASES compile 重編 bundle；實作 v0.2.0 程式/測試；首次 pytest 9 failures→RCA→修補 | 核心功能與初始 102 tests 基線完成；CKRS closeout strict PASS（44 locators、coverage 0.871、`LOCAL_TEST_ENV_ONLY_STRUCTURAL_PORTABLE_EXECPLAN`）；AMBP bundle verify 6 成員 |
| 2 | 真 E2E、doctor、fresh-context 唯讀 reviewer 審查→初審 FAIL（4 P1 F01–F04、9 P2 F05–F13）→RCA→修補全部 13 項→bundle 重編→全套回歸 | **107 tests、0 failed、0 error、1 skip**；E2E exit 0（activation_accepts_binding=true、bundle digest `20125757…`）；disposition 見 `evidence/review/fresh-review-4.md`、`evidence/loop/LOOP-LOG.md` Iteration 2 |
| 3 | 最終封存：acceptance AC-AES-01..26（AC-26 PASS_TESTED）、fresh-review-4 disposition、CKRS 研究證據副本、pytest/E2E 重跑、manifest 重建驗證、secret scan 0、git commit/push（`657b29c`，tree `452976d`）、remote readback 一致、remote clean clone 驗證（version/doctor/manifest/pytest 全過） | **完成**：107 tests（0 failed/error、1 具名 skip）、E2E exit 0、doctor ok、bundle digest `20125757…`；`delivery/readback-v02.json` match commit/tree=true、`delivery/clean-clone-verify-v02.json` ok=true；本 Iteration 3 docs/receipt 內容另以 commit B 推送，最終 readback 見 `delivery/readback-v02-final.json` |

## 驗證摘要（實跑）

- **pytest**：`python -B -m pytest -q -p no:cacheprovider` → 107 tests、0 failed、0 error、1 skipped（symlink 無權限主機具名 skip）；raw：`evidence/tests/pytest-full.txt`、`junit.xml`、`pytest-receipt.json`。
- **E2E**：`python scripts\e2e_demo.py` → `e2e-summary.json` ok=true、version 0.2.0、activation gate ok、round3 EXHAUSTED、fourth begin TERMINAL_STATE、CKRS binding ok（`host_authenticity_verified=false`）、CEE synthetic claim_scope NOT_PROVEN、AMBP r2 bundle verified（6 成員，digest `839ddd3b…`）。
- **doctor / manifest**：`python -m aes doctor` ok（profile 0.2.0 + bundle r2）；`DELIVERY-MANIFEST.json` 重建並 verify PASS（含所有版本化檔案；排除 __pycache__/`.git`）。
- **secret scan**：`scripts/secret_scan.py` findings_count=0（不 echo 憑證）。
- **fresh review**：`evidence/review/fresh-review-4.md`（新 context 唯讀子代理 Faraday；初審 FAIL 4 P1/9 P2 → 全部修補 → 107 tests 回歸；細節見該檔）。
- **交付**：`shw097-team/AES` main push readback 與 clean clone 驗證成功（commit `657b29cd5c38c8cbea80ae67edfcdf3f95dd94b2`、tree `452976d2d4089918a1ced14c95d4adc679834aec`；receipts：`AES_Workspace/upgrade-2026.12.19-r2/delivery/readback-v02.json`、`clean-clone-verify-v02.json`；說明：`evidence/delivery/README-v02.md`）。本封存 commit（commit B）的遠端讀回另存 `delivery/readback-v02-final.json`、`clean-clone-verify-v02-final.json`。

## 限制與未達（誠實列示）

1. 全部本地證據為 `TEST_ENV_ONLY`／`STRUCTURAL_ONLY_LOCAL_TEST`／unsigned；非 host attestation、非正式 qualification、非 J5。
2. `1+1>2`、品質／成本優勢未經真 CEE（synthetic demo 僅 CLI demo，claim_scope 已強制 NOT_PROVEN）；真 study 需 Owner 另核 CR-AES-007 預算/資料/judge。
3. native Plan E2E 未證（本機無 native plan 工具）；portable ExecPlan fallback 為 LIMITED。
4. PA-ASES runtime 自報 `pa-ases 0.1.0` 與 profile 宣告 compiler plugin `0.3.4` 版本軸不同；本輪只證「唯讀 runtime 可編譯 bundle」，不宣 live 0.3.4 attestation。
5. 單機 SQLite 非 production fencing/受信時鐘；activations 只支援單一 active + 衝突拒，尚無 supersede 版本歷史/CAS 鏈。
6. 外部 HOLD 不變：PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license、AES LICENSE、remote required check、CR-AES-002..005/007/010 等。
7. fresh reviewer 的 P2/觀察項與 disposition 見 `evidence/review/fresh-review-4.md`；未解的列為後續工作而非假 PASS。
