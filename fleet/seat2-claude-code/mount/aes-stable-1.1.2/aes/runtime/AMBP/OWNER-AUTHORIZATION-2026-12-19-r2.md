# Owner 授權記錄 — AES v0.2.0 升級（AMBP 2026.12.19-r2）

> 本檔是 2026-12-19 本次 AES v0.1.0 → v0.2.0 升級任務的授權範圍記錄；不是密碼學簽章，也不是 PA-ASES J5、CKRS formal qualification 或正式 release。簽署方：單一 Owner（本 session 2026-12-19 用戶訊息）。

## 原文要點（用戶訊息）

1. 「必須掛載使用『CKRS & PA-ASES Blueprint Compiler & PA-ASES FDE Stack』外掛程式＋對應工具鏈，再執行任務。」
2. 「對『AES v0.1.0』進行完整升級、驗證、測試：先用 CKRS + PA-ASES Blueprint Compiler + 對應工具鏈研究＋編制＋升級 AMBP 並自檢修補；再用 PA-ASES FDE Stack 落地 AMBP 實作；最後進行實作施工→實跑/檢測/審查/檢查→研究→RCA→修補→回歸→驗收。」
3. 「必須使用『GOAL、PLAN、多子代理並行協作』原生能力，有完整任務清單，設置原生 /goal、兩者良好分工合作、避免重複內容/約束/治理；輕薄精簡最小可用；啟用指定外掛與工具鏈；JIT orchestration + HARNESS + LOOP + 動態 DAG，全棧 LOOP 最多迭代 3 次就先停止，最後提出報告。」
4. 「本次任務產物必須妥善放在執行目標的指定工作區（AES_Workspace）。授權使用本地『GITHUB-REPO_SHW097-4.txt』憑證，將執行過程內容、證據、產物和交付上推到執行目標 REPO（shw097-team/AES）。」
5. 「最大化使用內部/外界現有工具鏈、技術、研究、證據、運行時，只做必要最小自建設計和工程量，避免重複造輪子。」
6. 「實際測試方式、次數、數量以『非商業正式發布產品，僅供個人/社群使用』為考量，達成測試成本和個人可用性的平衡。」

## 授權範圍（本次升級）

- 更新 AES repo 的 AMBP 至 `2026.12.19-r2`、版本 `0.2.0` 候選；以 PA-ASES Blueprint Compiler runtime 唯讀重編 `AMBP/bundle`。
- 修改 `AES_Workspace\AES` 的 `src/aes`、`core/profiles/aes-joint.json`、`core/contracts`、`tests`、`scripts/e2e_demo.py`、docs、evidence 與交付 manifest。
- 以 CKRS 0.6.1 Native Orchestration Gate 執行授權研究（`host-activation-probe`→`research-bootstrap`→原生唯讀子代理→`host-receipt-verify --local-test-env-only`→JIT O0–O8→`research-closeout`），證據置於 `AES_Workspace\upgrade-2026.12.19-r2\research-run`。
- 執行 ≤3 次全棧 LOOP、fresh review（新 context 唯讀）、secret scan、commit、push 到 `shw097-team/AES` 並 readback／clean clone 驗證。
- 新 CR-AES-006..010 於授權範圍內記錄（見 `governance/CR-REGISTER.md`）；超出範圍者維持 PROPOSED/HOLD。

## 明確不在授權範圍（維持 HOLD/唯讀）

- 不改 `PA-ASES_Workspace`、`CKRS_Workspace`（含其 AMBP/Grant/approval/trust-root/ruleset/tag/release/license/plugin cache）。
- 不變更 PA-ASES `PRODUCT_HOLD`/J5/promotion；不變更 CKRS v0.6.1 release 身分或 license `PENDING`；不變更 AES LICENSE（仍 `PENDING`）或宣正式 release / `PRODUCT_QUALIFIED` / `DELIVERED` / `CLOSED`。
- 不宣稱 `1+1>2`、品質/效率勝過原生（無真 CEE PASS 前一律 `NOT_PROVEN`）；不宣稱 native Plan E2E（本機 `plan_available=false`）或 host authenticity（`host_authenticity_verified=false`）。
- 不把憑證寫入 repo/log/argv/文件；不將第三方教材內容重散布。
