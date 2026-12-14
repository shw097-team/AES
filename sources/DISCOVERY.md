# DISCOVERY

由 `work/build/gen_ambp.py` 自來源逐輪產生；不把 AI 建議升為 Owner 明示。

| Turn | Speaker | Role | 原文／摘要 | Refs |
|---|---|---|---|---|
| N1 | Owner | explicit | 以專案知識庫中 FAR 的四份 zip 與現版 PA-ASES，進行 FAR 的 Codex Skills-Plugin 設計規劃與開發實作，並作為 PA-ASES 首次 Dogfood 自舉驗證／升級項目；搜尋 2026-11-01 後資料、交叉比對，提出完整報告。 | CKRS_AMBP_討論.md L9-26 |
| N2 | Owner | explicit | FAR 僅抽取原始意圖、設計原意、需求與痛點，進行無歷史設計包袱的深度重構；研究能力須充分支援 PA-ASES 全工程研究與 Research→RCA，也可獨立或配合其他專案；做成 Codex 可私人安裝的 Skill-Plugin；最大化整合現有工具與 Runtime；命名與術語與外界接軌。 | CKRS_AMBP_討論.md L1356-1378 |
| N3 | Owner | explicit | 確認 FAR 不是 PA-ASES 升級；兩者共用工具不得造成重複同時使用與治理衝突；FAR 必須支援不同使用者各自的知識庫、Session 上傳文件、指定資料夾與專案知識庫；以客觀工程分析裁決 Router 或 Stack，不得為輕薄放棄高價值重型工具。 | CKRS_AMBP_討論.md L2654-2670 |
| N4 | Owner | explicit | 評估 FAR 改名 CKRS（Composable Deep Research & Knowledge Retrieval Stack）、建立 CKRS AMBP，以及由 Codex 掛載 pa-ases-blueprint-compiler 或本地 PA-ASES 進行完整編制的可行性。 | CKRS_AMBP_討論.md L4020-4035 |
| N5 | Owner | explicit | 對 CKRS_AMBP 進行完整規劃並產出完整可執行規劃方案；本次只產出規劃方案，不實際產出 CKRS_AMBP。 | CKRS_AMBP_討論.md L5064-5077 |
| X01 | Owner | conflict | 本輪明示改為實際執行 CKRS_AMBP 編制 M01–M18 並公開交付；N5「只產出規劃、不實際產出 CKRS_AMBP」的限制由本輪取代，N5 的規劃要求仍有效。 | CKRS_AMBP_EXECPLAN_2026.12.14-r1.md §Owner 委派, 本輪 Owner 指令 |
| N6 | Owner | explicit | 必須掛載使用 PA-ASES Blueprint Compiler，執行「CKRS_AMBP_GOAL_2026.12.14-r1」。 | 本次對話 Owner 訊息（逐字，短句） |
| N8 | Owner | delegation | 委派 Codex 依 EP 自主完成並核證 CKRS_AMBP，使用 Native 多子代理與現版 Blueprint Compiler；完成 EP 任務及公開 Repo 交付讀回才結案，持續執行下一 READY、修補真缺陷、保存進度，僅在完成或真阻斷時停止，不啟動 CKRS 產品施工。 | CKRS_AMBP_EXECPLAN_2026.12.14-r1.md §Owner 委派, GOAL 2026.12.14-r1（／goal 一行） |
| N7 | Owner | explicit | 授權 Codex 使用本地 GitHub 憑證在 shw097-team 建立公開新 Repo「CKRS」，將執行內容、證據、產物與交付上推，供外部 AI 與工程團隊參照；不含其他 Repo 寫入、額外付費或私料外送。 | CKRS_AMBP_EXECPLAN_2026.12.14-r1.md §Owner 委派 原文摘錄 |
| A1 | Assistant | inferred | SUPPORT：初版 FAR Dogfood、R60/R62、舊缺陷與四 Skill 的 AI 分析；不得升為 Owner 明示。 | CKRS_AMBP_討論.md D1 |
| A2 | Assistant | inferred | SUPPORT：Hyperresearch 等新方案與原意重構；AI 建議，不具規範效力。 | CKRS_AMBP_討論.md D2 |
| A3 | Assistant | inferred | SUPPORT：獨立性、共用、QMD/Docling/RAGFlow 與 Composable Stack 分析。 | CKRS_AMBP_討論.md D3 |
| A4 | Assistant | inferred | SUPPORT：CKRS 名稱、四 PACK、現版 PA-ASES CLI 的工程建議。 | CKRS_AMBP_討論.md D4 |
| A5 | Assistant | inferred | SUPPORT：B0–B8、M01–M18、C01–C10 與驗收／編制規劃。 | CKRS_AMBP_討論.md D5 |
| R01 | Owner | rejected | 不搬遷舊 FAR 實作、不預先升級 PA-ASES、不建額外 orchestrator／loop／治理框架；歷史具體實作僅作反例或候選。 | N2 DEC01, EP §目的、範圍與 Owner 委派 |
| G01 | Owner | delegation | 委派 Main 以 Native 子代理平行執行獨立研究與反查；子代理不接觸憑證、不推送、不同寫正式規格，Main 合併與判定。 | EP §Native Harness ＋ Loop |

## 取代與衝突

- `X01`：本輪執行授權取代 `N5` 的「只規劃、不產出」限制；`N5` 的完整規劃要求仍有效。
- 歷史 FAR 設計、Prime-centric 實作、固定 R0–R8 狀態機與舊 291/J5 資格均不继承為本案強制設計。

## 缺件與限制

- 本輪 Owner 僅有 EP 內原文摘錄（非全篇匯出）；已如實標記，不補寫。
- U1/U2 決策文件、四份討論、四份 ZIP 與 r1 藍圖均取得 bytes/hash。
- 外部工具版本、Windows 相容、ACL 與費用未現地實測者標 UNVERIFIED，見 CR。
