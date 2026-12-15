# PACK01 · 原意、成果與非目標（CKRS-NATIVE-CONSTRUCTION）

## 原意 ledger（逐輪，不升格推論）
- `N1` [explicit] 以專案知識庫中 FAR 的四份 zip 與現版 PA-ASES，進行 FAR 的 Codex Skills-Plugin 設計規劃與開發實作，並作為 PA-ASES 首次 Dogfood 自舉驗證／升級項目；搜尋 2026-11-01 後資料、交叉比對，提出完整報告。
- `N2` [explicit] FAR 僅抽取原始意圖、設計原意、需求與痛點，進行無歷史設計包袱的深度重構；研究能力須充分支援 PA-ASES 全工程研究與 Research→RCA，也可獨立或配合其他專案；做成 Codex 可私人安裝的 Skill-Plugin；最大化整合現有工具與 Runtime；命名與術語與外界接軌。
- `N3` [explicit] 確認 FAR 不是 PA-ASES 升級；兩者共用工具不得造成重複同時使用與治理衝突；FAR 必須支援不同使用者各自的知識庫、Session 上傳文件、指定資料夾與專案知識庫；以客觀工程分析裁決 Router 或 Stack，不得為輕薄放棄高價值重型工具。
- `N4` [explicit] 評估 FAR 改名 CKRS（Composable Deep Research & Knowledge Retrieval Stack）、建立 CKRS AMBP，以及由 Codex 掛載 pa-ases-blueprint-compiler 或本地 PA-ASES 進行完整編制的可行性。
- `N5` [explicit] 對 CKRS_AMBP 進行完整規劃並產出完整可執行規劃方案；本次只產出規劃方案，不實際產出 CKRS_AMBP。
- `X01` [conflict] 本輪明示改為實際執行 CKRS_AMBP 編制 M01–M18 並公開交付；N5「只產出規劃、不實際產出 CKRS_AMBP」的限制由本輪取代，N5 的規劃要求仍有效。
- `N6` [explicit] 必須掛載使用 PA-ASES Blueprint Compiler，執行「CKRS_AMBP_GOAL_2026.12.14-r1」。
- `N8` [delegation] 委派 Codex 依 EP 自主完成並核證 CKRS_AMBP，使用 Native 多子代理與現版 Blueprint Compiler；完成 EP 任務及公開 Repo 交付讀回才結案，持續執行下一 READY、修補真缺陷、保存進度，僅在完成或真阻斷時停止，不啟動 CKRS 產品施工。
- `N7` [explicit] 授權 Codex 使用本地 GitHub 憑證在 shw097-team 建立公開新 Repo「CKRS」，將執行內容、證據、產物與交付上推，供外部 AI 與工程團隊參照；不含其他 Repo 寫入、額外付費或私料外送。
- `A1` [inferred] SUPPORT：初版 FAR Dogfood、R60/R62、舊缺陷與四 Skill 的 AI 分析；不得升為 Owner 明示。
- `A2` [inferred] SUPPORT：Hyperresearch 等新方案與原意重構；AI 建議，不具規範效力。
- `A3` [inferred] SUPPORT：獨立性、共用、QMD/Docling/RAGFlow 與 Composable Stack 分析。
- `A4` [inferred] SUPPORT：CKRS 名稱、四 PACK、現版 PA-ASES CLI 的工程建議。
- `A5` [inferred] SUPPORT：B0–B8、M01–M18、C01–C10 與驗收／編制規劃。
- `R01` [rejected] 不搬遷舊 FAR 實作、不預先升級 PA-ASES、不建額外 orchestrator／loop／治理框架；歷史具體實作僅作反例或候選。
- `G01` [delegation] 委派 Main 以 Native 子代理平行執行獨立研究與反查；子代理不接觸憑證、不推送、不同寫正式規格，Main 合併與判定。

## 已記錄衝突／取代

- `X01` 取代 ['N5']: 本輪明示改為實際執行 CKRS_AMBP 編制 M01–M18 並公開交付；N5「只產出規劃、不實際產出 CKRS_AMBP」的限制由本輪取代，N5 的規劃要求仍有效。

## 非目標

- 不建新的全域 Agent OS/Runtime、Provider registry engine、scheduler、第二 Tracker。
- 不建第二 RAG 平台、通用 crawler、Skill Loader、全域 cache manager、第二 Compiler。
- 不搬遷或重跑舊 FAR 實作，不預先升級 PA-ASES。
- 不為自舉而改 PA-ASES；不自作 license、批准或正式發布。
- 不預設免費額外服務或付費配額；不設定任意 LOC/Skill 數上限。
