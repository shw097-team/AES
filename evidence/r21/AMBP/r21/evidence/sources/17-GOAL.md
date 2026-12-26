# GOAL｜AES 工程收斂與鏈路優化 RCA／升級規劃

- **Goal ID**：`G-AES-CONVERGENCE-LINK-OPT-20261226`
- **Parent authority**：本次使用者直接指示（2026-12-26）；主研究角度為 `source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md`。
- **Subject**：`C:\Projects\Agent_Workspace\AES_Workspace` 最新版 AES 全棧全內鏈套件；以已安裝的 AES `1.1.2` / AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`、CKRS `0.9.0`、PA Blueprint Compiler `0.6.1`、PA FDE Stack `0.5.1` 為基準。
- **Purpose**：對鑑定報告中的問題、建議與待決事項做 RCA、CODEX SESSION 使用實況研究、2026-12-01 後外部資料交叉鑑定，並形成可施工、可驗收、可回歸、可追溯的工程收斂與升級修補規劃。
- **Claim ceiling**：`RESEARCH_AND_PLANNING_ONLY`；本地證據為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`formal_qualification=false`；`production_release=false`。本研究不把手寫提案升格為 Owner grant，不修改並行施工中的 `AES/` 主體，不重寫歷史版本。

## 成功條件

1. 建立可用的 Goal、PLAN、TASKS、JIT 動態 DAG、HARNESS 與有界 LOOP。
2. 掛載並實際呼叫新版 AES/CKRS 工具鏈，保存版本、doctor、CEE/loop 與規劃驗證收據。
3. 以唯讀多子代理並行完成：CODEX SESSION 使用量化、AES/PA/CKRS 源碼與測試鏈路盤點、鑑定報告逐項證據核對、2026-12-01 後外部資料檢索。
4. 對報告 12 項問題與 Wave 0–5／五鏈＋兩斷點逐項做 RCA、證據分級、反證、成本效益、風險與依賴分析，避免把相關性寫成因果。
5. 形成可執行的升級／修補／收斂／優化規劃：工作包、需求／驗收、依賴 DAG、介面契約、回歸與歷史洞回放、baseline 指標、停止條件、分階段 gate 與 Owner 決策點。
6. 以本機腳本及 fresh-context 子代理做交叉驗證；所有關鍵數字與外部來源可追溯；交付物有 manifest、secret scan 與 remote readback。
7. 將研究過程、證據、產物以非 force 方式推送至 `shw097-team/AES` 的專屬分支並遠端讀回；不列印憑證，不改寫歷史 tag。

## 邊界

- 研究者不建立第二 Runtime、Registry、grant/lease/ledger、terminal writer、issuer 或排程器。
- 不把規劃文件冒充已落地的 Runtime 變更；不將 `TEST_ENV_ONLY`、`HOT`、`TO_VERIFY` 升格為正式 qualification/release。
- 不修改另一並行 session 正在寫入的 `AES/` 工作樹；本研究在專屬 run 目錄寫入。未經新的明確授權，不把研究分支併入 `AES` 的 `main`。
- 外部資料只採 2026-12-01（含）以後的發布／修訂／座談；經典前置論文可作背景但不冒充新資料。
- 不把 token 總量單獨當浪費指標；關注重封時長、修零洞重封、呼叫數、elapsed、cached 重讀、blocking 輪次、治理執行率與 false-completion。

