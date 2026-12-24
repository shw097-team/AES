# GOAL — AES、AES-CKRS LOOP RCA

## 主目標

針對 `source/歷史原始意圖／原意／討論／方案／報告／藍圖/` 與 Codex「AES」專案內全部編制 AES 全棧 AMBP 的 session，執行可追溯的 RCA 研究、交叉比對與鑑定，回答：

> 歷史原始意圖中，AES 全棧內鏈「CKRS、Compiler、FDE」的升級，是否被窄化成只升級「AES 主體」，而沒有同步升級對應的內鏈套件？

## 使用者授權與範圍

- 授權範圍：唯讀分析歷史來源、Codex session、AES / AES-CKRS / AES-PA-ASES 工作區與版本 artifact；在新研究目錄寫作；以授權憑證把研究交付推送到 AES 執行目標 repo。
- 不修改被研究產品、歷史 tags、已發布 ZIP、Oracle、受保護收據或原始 session。
- 掛載使用 AES 1.0.0、CKRS 0.7.0、Blueprint Compiler 0.5.0、FDE Stack 0.4.0 本地外掛，以及對應 Python / pytest / Git / 工具鏈。
- 研究交付物全部放在 `C:\Projects\Agent_Workspace\AES_Workspace`，不把憑證寫入 repo、log、argv 或 artifact。

## 必要研究維度

1. 用戶現況
2. 原始意圖
3. 設計／升級原意
4. 需求／痛點
5. 技術選型
6. 目標
7. 要求
8. 內鏈套件（CKRS、Compiler、FDE）是否各自被升級、版本化、掛載、測試、發布
9. AES 主體與內鏈套件的責任邊界、版本矩陣、live binding、宿主掛載差異
10. RCA：現象、影響、直接原因、促成因素、根因、反證、判級與最小修補方向

## 方法

- AES 工作流：Goal/Plan/Tasks、單一 canonical writer、子代理唯讀或互斥寫域。
- CKRS technical investigation：事實／假設分離，原始 locator，反證，必要時 `UNVERIFIED`。
- FDE assurance：專案原生命令、fresh readback、保留 negative evidence、本地結論標 `TEST_ENV_ONLY`。
- JIT orchestration + HARNESS + LOOP + 動態 DAG：T02–T05 並行，依結果展開／重排，T06 整合後 T07 fresh review，T08 才交付上推。

## 完成條件

- GOAL、PLAN、TASKS、DAG、source inventory、session inventory、內鏈版本／實作／掛載矩陣、索賠證據表、RCA 結論、最小修補路線、驗證結果、遠端讀回收據全部存在。
- 每一項主要結論均有可重現路徑、行號或 session id / ordinal。
- 正反證據都保留；不能證明的部分明示 `UNVERIFIED`／`LIMITED`。
- GitHub push 後以遠端 readback 驗證 commit / branch / artifact。

## 停止條件

- 全部 TASKS DONE 且 fresh verification 完成；或
- 授權、工具或外部服務失效，保留 checkpoint、失敗 raw 與未解 finding，以 `HOLD` 回報。

## 主張上限

本地結構、測試與重讀結果：`TEST_ENV_ONLY`；`host_authenticity_verified=false`。不宣稱外部獨立資格、J5 或超過證據的正式 release 判定。
