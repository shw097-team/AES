# AES v0.4.0 Goal（AMBP 2026.12.20-r4）

| 欄位 | 內容 |
|---|---|
| Mission | 完成 AES × PA-ASES × CKRS 全域整合升級，產出完整可用的 AES v0.4.0 候選 |
| Product version | `0.4.0` |
| AMBP revision | `2026.12.20-r4` |
| 授權 | `AMBP/OWNER-AUTHORIZATION-2026-12-20-v04.md`；承接 2026-12-20 Owner 任務 |
| 狀態 | `ACTIVE_CANDIDATE`；`TEST_ENV_ONLY` |

## 1. 現行目標

1. 保留 AES 作為 PA-ASES 與 CKRS 的組合／路由契約：三個既有 plugin、單一薄 `aes-joint` profile、標準庫 Python CLI；不新增第四 plugin、runtime、scheduler 或第二 canonical writer。
2. 保留 CKRS `v0.5.0` 唯一基線、`AES-PA-ASES`／`AES-CKRS` P-1 私有凍結快照、主權分離與 read-only 組合。
3. 保留單一 Owner、Main 唯一 canonical writer、工程全棧 LOOP ≤5、runtime delivery rounds ≤3、early stop 與不重置。
4. 保留 native-first：只做 probe、路由、限制、receipt 與薄編排，不重作原生 Goal／Plan／子代理能力。
5. **依 Owner 2026-12-20 指示，撤回前版相對優勢比較需求與原意**：不再列為需求、設計目標、驗收、profile claim 或現行文件限制；CEE 只保留描述性比較。
6. 讓 CEE 的 evaluate 結果固定 `claim_scope="DESCRIPTIVE_ONLY"`；profile 拒絕退役 claim key；legacy 觀測欄位不得被當作產品承諾。
7. 以完整本地測試、E2E、fresh review、secret scan、manifest、GitHub readback 與 clean clone 驗證 v0.4.0 候選，並保留 v0.3.0 歷史證據。

## 2. 原始意圖

Owner 只需描述自然語言目標、權限與約束；AES 將材料整理、AMBP 編制、施工、實跑／檢查／審查、RCA、修補、回歸與驗收串成有界自主流程，成功立即停止。無人值守僅限已授權範圍，不等於無限權限、花費或發佈。

PA-ASES 維持私人、單一 Owner 的自主工程堆疊與 Main 單一 canonical writer；CKRS 維持獨立知識研究 stack 與自有 gate，runtime 不依賴 PA-ASES；兩者不互相冒充認證或正式裁決。

## 3. 非目標

- 不新增第 4 個 plugin、常駐 scheduler、第二 Goal／Plan 或第二 canonical writer。
- 不修改 `PA-ASES_Workspace`、`CKRS_Workspace` 或 `AES_Workspace/source`；只讀取既有證據。
- 不重作 Codex 原生 Goal／Plan／多子代理研究能力。
- 不改 PA-ASES 凍結分母、Oracle、trust-root、`PRODUCT_HOLD`、J5 或正式 release 權限。
- 不把已撤回的相對優勢比較重新包裝成待證目標、限制、claim 或新需求。
- 不捏造 telemetry、host authenticity、獨立評審或真實 CEE 效果。
- 不以治理量、輪數、agent 數量或檔案長度替代交付品質。

## 4. 成功條件

1. **AMBP 完整**：`sources.json` r4（15 turns／25 REQ／27 DAG／36 AC）、四 PACK、OpenSpec、acceptance、CR register 與授權完整。
2. **可驗 bundle**：PA-ASES Blueprint Compiler 成功編譯；bundle／content digest、成員 SHA 與必要成員驗證通過。
3. **版本契約**：`aes version` 回 `0.4.0`／`2026.12.20-r4`；profile、lock、bridge 與文件版本一致。
4. **需求撤回落地**：profile `claim_status` 只含 `native_plan_e2e`、`formal_release`；退役 key → `PROFILE_INVALID`；CEE 所有結果 `DESCRIPTIVE_ONLY`；現行 normative 文件不再包含該需求。
5. **功能不倒退**：CKRS v0.5.0 baseline、P-1、goal_key、acceptance binding、activation gate、CEE integrity／provenance、manifest／bundle 硬化全部保留。
6. **完整驗證**：pytest 全綠、真 CLI E2E、fresh review、secret scan 0、wheel/install/rollback drill、manifest 驗證與 clean clone 重跑。
7. **交付可追溯**：commit／push 至 `shw097-team/AES` main，remote readback 與本地 commit/tree 一致；不洩漏憑證。

## 5. 不變邊界

- `host_authenticity_verified=false`；結構 receipt 一律 `LOCAL_TEST_ENV_ONLY_STRUCTURAL`／`TEST_ENV_ONLY`。
- Native Plan E2E `LIMITED`（本機無 native plan，使用 portable ExecPlan fallback）。
- PA-ASES `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`。
- CKRS `v0.6.1`／`v0.6.2` 僅保留為失敗反例，不作 active baseline。
- 工程全棧 LOOP 最多 5 iterations；AES runtime L3 delivery rounds 最多 3；兩者分層。

## 6. 停止條件

成功即停；達 terminal、HOLD、無新進展或工程 LOOP 達 5 iterations 即停並提交報告。未完成事項必須保留為 residual／HOLD，不得開第 6 次或宣稱完成。
