# PACK01 · 原意、成果與非目標（CKRS-V041-OUTCOME-JIT）

## 原意 ledger（逐輪，不升格推論）
- `U01` [explicit] 整合既有 RCA，對 CKRS v0.4.0 進行完整重構、升級、修補，使新版 CKRS+對應工具鏈在極簡短 Prompt 下，以時間與 TOKEN 容許值高於原生 1.5–2 倍，讓整體研究表現全面勝過 Codex 原生研究功能。
- `U02` [explicit] 先用 CKRS + PA-ASES Blueprint Compiler + 對應工具鏈研究並編制執行目標的 AMBP、自檢修補；再用 PA-ASES FDE Stack 落地實作；最後執行施工、實跑、檢測、審查、研究、RCA、修補、回歸、驗收直到完成。
- `U03` [explicit] 先制定完整可用的 Exec Plan 與 Goal、完整任務清單並設置原生 goal；兩者分工合作、避免重複內容約束治理，並維持輕薄精簡最小、降低常駐上下文與不必要的驗證。
- `U04` [explicit] 必須啟用原生多子代理並行協作、指定外掛與相關工具鏈，並以 JIT orchestration + HARNESS + LOOP + 動態 DAG 自主迭代至完成。
- `U05` [explicit] 本次產物妥善放在 CKRS 指定工作區；授權以本地 GitHub 憑證將內容、證據、產物與交付推上 REPO 供外部 AI 與工程團隊參照。
- `I01` [inferred] 依 2026-12-18 clean A/B 與 RCA：v0.4.0 敗因是治理成本錯置、exhaustive 靜態清單、challenge sentinel、只驗 provenance、summary/full 重複與 manifest/path 漂移；因此改採 adaptive OutcomeContract、O0–O8 動態 DAG、觸發式驗證、四軸證據、lazy artifacts、單一 canonical report 與預算配置。
- `I02` [inferred] A/B 公平性是硬約束：兩臂 Prompt 只能差在掛載／不掛載 CKRS 前綴與同一任務句，且需分離 cwd、CODEX_HOME 與 plugin mount；未達標不得改判準重跑碰運氣。
- `I03` [inferred] AMBP v1 自檢發現 REQ-10／A8 引用 T1–T11 但未明列 T11；現補定義 T11 為 Outcome-Driven JIT 動態 DAG、gap loop、trigger skip 與 budget fail-closed 驗證，保留 T1–T10，重新編譯 v2。
- `I04` [inferred] 獨立盤點指出 AMBP v2 的 T02 仍寫 v1/拼字錯誤且 acceptance_ref 檔案尚未建立；現改為 v3，修正 T02 為 final AMBP v3，並補上 assurance/acceptance.json 與 T1–T11 驗收映射。

## 非目標

- 不自造搜尋引擎、planner 平台、dashboard、judge 平台或第二 canonical spec。
- 不修改 v0.3.0 tag/release、research/evidence-v2-2026.12.18 凍結證據或歷史 receipts。
- 不擅自改 License、不把候選自簽成正式 release。
- 不靠改題目、改 judge、再加 prompt 指令或碰運氣重跑來製造勝出。
