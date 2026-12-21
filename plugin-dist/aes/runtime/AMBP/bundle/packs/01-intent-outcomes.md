# PACK01 · 原意、成果與非目標（AES）

## 原意 ledger（逐輪，不升格推論）
- `U01` [explicit] 你必須整合前輪「AES × PA-ASES × CKRS 全域整合升級：鑑定、交叉比對與可執行方案」，用戶授權你執行『可執行的「AES」方案與計畫』，最終目標是『完成首版可用的AES』。
- `U02` [explicit] 必須為AES編制完整可行的AMBP(Agent-Ready Master Blueprint Package)。使用「原生多子代理併行協作+ PA-ASES + CKRS + 對應完整工具鏈 + CODEX原生能力」。
- `U03` [explicit] 以「對相關原生能力做貼合性的優化加強，而非修改重作原生研究能力」為原意；以原生功能設置「goal、PLAN、任務清單」。
- `U04` [explicit] 以「JIT orchestration +HARNESS + LOOP+動態DAG」進行執行 → 審查 / 檢查 /測試→ 研究 → RCA → 修補 → 回歸 → 驗收；全棧 LOOP 最多迭代5次就先停止，最後提出報告。
- `U05` [explicit] 本次任務過程的產物，必須妥善放在「C:\Projects\Agent_Workspace\AES_Workspace」。本次任務執行，不可更改原CKRS_Workspace & PA-ASES_Workspace資料夾的東西(僅可讀取)，必須以全新專案的方式執行，方便未來回推。
- `U06` [explicit] 用戶授權你使用本地「C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt」憑證，在 shw097-team 建立全新REPO「AES」，將執行過程的內容、證據、產物和交付上推到REPO，供外部AI和工程團隊參照REPO進行後續開發。
- `R01` [inferred] 依前輪鑑定：CKRS 0.6.1 required tool groups 為 goal/spawn/send/wait/close，native plan 非必要；缺 native plan 時 portable ExecPlan fallback 合法且須標 LIMITED。閘門以 --local-test-env-only 成功屬 STRUCTURAL_ONLY_LOCAL_TEST（TEST_ENV_ONLY），host_authenticity_verified=false。
- `R02` [inferred] 架構採 3 個既有 plugin（pa-ases-blueprint-compiler 0.3.4、pa-ases-fde-stack 0.1.0、ckrs 0.6.1）加 1 個薄 aes-joint profile 與 AES 編排 CLI；無第 4 plugin、無 scheduler、無第二 canonical writer。
- `R03` [inferred] CKRS full 宣告 2–4 read-only lanes，共享同時 active children 不超過 3（分波 spawn）；worktree/AC08 證據另計，不以 CKRS receipt 冒充真並行。三輪上限、early stop、同根因最多兩策略。
- `U07` [explicit] 用戶授權執行升級施工+全棧 LOOP：以 CKRS + PA-ASES Blueprint Compiler + 對應工具鏈研究/編制/升級執行目標（AES v0.1.0）的 AMBP 並自檢修補；以 PA-ASES FDE Stack 落地實作；以原生 GOAL、PLAN、唯讀多子代理並行協作、JIT orchestration + HARNESS + LOOP + 動態 DAG 執行實作→真跑/檢測/審查→研究→RCA→修補→回歸→驗收，全棧 LOOP 最多迭代 3 次。最大化重用既有工具鏈、只做必要最小自建；測試以非商業個人/社群使用平衡成本與可用性；產物置於 AES_Workspace 並授權使用本地憑證推送 shw097-team/AES。
- `U08` [explicit] Owner 決策 2026-12-20：CKRS 用 v0.5.0 為整合基線；v0.6.1 與 v0.6.2 是失敗版本的反例，不得作主用、升級基線或部署候選；歷史 tags/ZIP/證據保留但隔離。
- `U09` [explicit] Owner 授權 2026-12-20：將現版 PA-ASES 與 CKRS 凍結並複製進 AES_Workspace，命名為 AES-PA-ASES 與 AES-CKRS；完成 AES × PA-ASES × CKRS 全域整合升級，產出完整可用的新版 AES；全棧 LOOP 最多 5 次，成功即停。
- `U10` [explicit] 必須掛載 AES + CKRS + PA-ASES FDE Stack + PA-ASES Blueprint Compiler；以 Blueprint Compiler 研究、編制、自檢修補 AMBP，再以 FDE Stack 實作；原生多子代理並行、貼合原生能力不重作、JIT/HARNESS/LOOP/動態 DAG、施工→審查/測試→研究→RCA→修補→回歸→驗收；產物置 AES_Workspace；授權憑證上推 shw097-team/AES 並讀回。
- `C01` [conflict] 2026-12-19 藍圖/舊計畫的 CKRS 0.6.1 基線已被 Owner 2026-12-20 決策取代：CKRS v0.5.0 唯一基線，0.6.1/0.6.2 僅失敗反例；任何舊 0.6.1 pin、bridge 或部署建議不得再生效。
- `U11` [explicit] Owner 2026-12-20 追加授權：直接刪除前版關於相對優勢比較之需求與原始意圖；此後不得列為 AMBP 需求、驗收、profile claim_status、CEE 目標或現行文件之限制，CEE 僅保留描述性比較。
- `U12` [explicit] 必須以《AES_PA-ASES × CKRS 全域整合升級藍圖》與 r2 整合方案為主角度，對 AES 現行 AMBP 進行完整升級、自檢與修補；新版 AMBP 經 Owner 預授權直接升格為「主用＋可執行施工」定案；保留 A、PA-ASES、CKRS 原始意圖／設計原意／需求／痛點／目標與所有 HOLD／license 邊界；授權以本機憑證推送成果至 shw097-team/AES。
- `U13` [explicit] 依 AES AMBP v0.5.0（2026.12.20-r5）以 AES + CKRS + PA-ASES FDE Stack + Blueprint Compiler 進行完整實作施工，實作 R2-P0..R2-P7、修補必要的 AMBP、最多 3 次全棧 LOOP、完整測試與 fresh review、commit/push/readback 至 shw097-team/AES；R2-P7-PG 與 R2-P8 另行處理，不以文件冒充實作。
- `U14` [explicit] 使用 CKRS 依《AES_PA-ASES × CKRS 全域整合升級藍圖》交叉比對現版 AES 是否為 Thin Joint Collaboration Profile、AES-PA-ASES 是否為 Engineering Core、AES-CKRS 是否為 Knowledge & Research Core、外部工具鏈是否正常安裝並能協作。
- `U15` [explicit] 整合《AES_全域藍圖》《AES-CKRS_升級藍圖》《AES-PA-ASES_升級藍圖》與本 SESSION 研究，對現版 AES 提出完整全域升級、修補研究報告與可執行方案。
- `U16` [explicit] 以三藍圖與本 SESSION 全部 AES 研究深度整合，對 AES 現版 AMBP 進行完整升級、修補、擴充與自檢修補，產出可直接進入實作施工的新版 AMBP，直接升格為主用＋可執行施工，並授權以本地憑證推送 shw097-team/AES。
- `U21` [explicit] 整合 AES R2-P8 RCA，完成缺口解決方案研究與實作，修補 AES AMBP／AES／AES-PA-ASES／AES-CKRS，使 R2-P8 全部 runtime 能力實際可執行、測試、驗收與交付，消除候選、PLANNED 與 runtime 缺口，完成版本化 install/readback 並推送 GitHub；作品授權、外部獨立評測、J5／宿主簽章僅列可選待辦，不作為阻斷。

## 已記錄衝突／取代

- `C01` 取代 ['R02']: 2026-12-19 藍圖/舊計畫的 CKRS 0.6.1 基線已被 Owner 2026-12-20 決策取代：CKRS v0.5.0 唯一基線，0.6.1/0.6.2 僅失敗反例；任何舊 0.6.1 pin、bridge 或部署建議不得再生效。

## 非目標

- 不建第 4 個 plugin、不建第二 runtime／scheduler／常駐 daemon／第二 canonical writer 或第二 Goal/Plan ledger
- 原始 PA-ASES_Workspace、CKRS_Workspace、AES_Workspace/source 永遠唯讀；AES-PA-ASES／AES-CKRS 副本只可在保留 baseline 下另開 candidate branch／version 升級，不公開散布
- 不重作 Codex 原生 Goal／Plan／Plan mode／subagent／worktree 能力；AES 只做貼合式 thin execution control plane
- 不修改 PA-ASES 291/226 分母、expected、Oracle、trust-root、PRODUCT_HOLD/J5；CKRS v0.6.1／v0.6.2 只作失敗反例
- 不把已撤回的相對優勢比較／1+1>2／品質成本優勢重新列為需求、限制、claim 或驗收；CEE 固定 DESCRIPTIVE_ONLY
- 不宣稱 host attestation、無限制 Native Plan E2E 已通過、正式 qualification、release 或解除 HOLD/license；R2-P7-PG 與 R2-P8 仍 PLANNED
- 不捏造 telemetry、raw event、child agent ID、worktree、許可證或簽章；缺值保留 UNKNOWN/MISSING/NOT_RUN
