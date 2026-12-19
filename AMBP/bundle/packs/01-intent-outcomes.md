# PACK01 · 原意、成果與非目標（AES）

## 原意 ledger（逐輪，不升格推論）
- `U01` [explicit] 你必須整合前輪「AES × PA-ASES × CKRS 全域整合升級：鑑定、交叉比對與可執行方案」，用戶授權你執行『可執行的「AES」方案與計畫』，最終目標是『完成首版可用的AES』。
- `U02` [explicit] 必須為AES編制完整可行的AMBP(Agent-Ready Master Blueprint Package)。使用「原生多子代理併行協作+ PA-ASES + CKRS + 對應完整工具鏈 + CODEX原生能力」。
- `U03` [explicit] 以「對相關原生能力做貼合性的優化加強，而非修改重作原生研究能力，達成1+1大於2」為原意；以「勝過現版&原生相關效率/表現/能力/交付品質」為目標；以原生功能設置「goal、PLAN、任務清單」。
- `U04` [explicit] 以「JIT orchestration +HARNESS + LOOP+動態DAG」進行執行 → 審查 / 檢查 /測試→ 研究 → RCA → 修補 → 回歸 → 驗收；全棧 LOOP 最多迭代5次就先停止，最後提出報告。
- `U05` [explicit] 本次任務過程的產物，必須妥善放在「C:\Projects\Agent_Workspace\AES_Workspace」。本次任務執行，不可更改原CKRS_Workspace & PA-ASES_Workspace資料夾的東西(僅可讀取)，必須以全新專案的方式執行，方便未來回推。
- `U06` [explicit] 用戶授權你使用本地「C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt」憑證，在 shw097-team 建立全新REPO「AES」，將執行過程的內容、證據、產物和交付上推到REPO，供外部AI和工程團隊參照REPO進行後續開發。
- `R01` [inferred] 依前輪鑑定：CKRS 0.6.1 required tool groups 為 goal/spawn/send/wait/close，native plan 非必要；缺 native plan 時 portable ExecPlan fallback 合法且須標 LIMITED。閘門以 --local-test-env-only 成功屬 STRUCTURAL_ONLY_LOCAL_TEST（TEST_ENV_ONLY），host_authenticity_verified=false。
- `R02` [inferred] 架構採 3 個既有 plugin（pa-ases-blueprint-compiler 0.3.4、pa-ases-fde-stack 0.1.0、ckrs 0.6.1）加 1 個薄 aes-joint profile 與 AES 編排 CLI；無第 4 plugin、無 scheduler、無第二 canonical writer。
- `R03` [inferred] CKRS full 宣告 2–4 read-only lanes，共享同時 active children 不超過 3（分波 spawn）；worktree/AC08 證據另計，不以 CKRS receipt 冒充真並行。三輪上限、early stop、同根因最多兩策略；1+1>2 在 CEE 實跑前維持 NOT_PROVEN。
- `U07` [explicit] 用戶授權執行升級施工+全棧 LOOP：以 CKRS + PA-ASES Blueprint Compiler + 對應工具鏈研究/編制/升級執行目標（AES v0.1.0）的 AMBP 並自檢修補；以 PA-ASES FDE Stack 落地實作；以原生 GOAL、PLAN、唯讀多子代理並行協作、JIT orchestration + HARNESS + LOOP + 動態 DAG 執行實作→真跑/檢測/審查→研究→RCA→修補→回歸→驗收，全棧 LOOP 最多迭代 3 次。最大化重用既有工具鏈、只做必要最小自建；測試以非商業個人/社群使用平衡成本與可用性；產物置於 AES_Workspace 並授權使用本地憑證推送 shw097-team/AES。

## 非目標

- 不建第 4 個 plugin、不建第二 runtime/scheduler/Goal/Plan/ledger 或 daemon
- 不修改或重作 Codex 原生 Goal/Plan/subagent 研究能力；AES 只做貼合路由與契約
- 不修改 PA-ASES_Workspace 與 CKRS_Workspace（僅唯讀引用）
- 不改 PA-ASES 291/226 分母、expected、Oracle、trust-root、PRODUCT_HOLD/J5；不改 CKRS v0.6.1 release/tag/zip
- 不宣稱 1+1>2、品質/成本勝過原生或正式 release（未經 CEE 實跑 PASS 前一律 NOT_PROVEN）
- 不捏造 telemetry、不把結構 receipt 當 host authenticity、不把 Python thread 當原生子代理
