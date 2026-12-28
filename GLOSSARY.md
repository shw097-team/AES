# AES 白話術語對照（Glossary）

| 代號 | 白話說明 |
|---|---|
| AMBP | AES 的需求、藍圖、施工與驗收封存基線 |
| goal | Owner 用自然語言說的一次目標 |
| oracle | 施工前凍結、用來判斷成品是否正確的驗收尺 |
| receipt | 可重算的收據，記錄誰在什麼輸入下得到什麼結果 |
| policy gate | 每次動作前先查 Owner 政策；不允許就停住 |
| FSAR / fresh review | 使用新上下文、唯讀地重新檢查，不幫施工者修 |
| TEST_ENV_ONLY | 只代表本地測試環境，不代表正式上線、宿主認證或商業資格 |
| private_deliverable_accepted | 私人自用成品已通過本次驗收；不等於對外發布 |
| public_release | 對外發布；本次不做，永遠是 false |

任何政策內容、例外或收據都先看 `AGENTS.md`、`core/r23-revision.json` 與 sealed policy pack。
