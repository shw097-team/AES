# Reverse Audit — 反證與挑錯紀錄

1. **可否因現有 0.11.0 有 277 passed 而宣稱 v1.0.0 完成？** 否。r12 evidence 是舊 subject；v1 新要求未實作、未有新 FSOC/Oracle/FSAR，且 `release_authorized=false`。
2. **可否因 CKRS 0.7.0 掛載成功而說 AES 綁定正常？** 否。doctor 實回 expected 0.6.0、observed 0.7.0、`BINDING_MISMATCH`；profile 同時存在兩套 pin。
3. **可否把 106 committed outcomes 說成 106 本輪逐項重測？** 否。fsar covered_outcomes 只列 14 active，92 inherited 由 lineage 約束；正確口徑是 14 active＋92 inherited。
4. **本報告的文件交叉引用是否獨立證據？** 否。五份藍圖與討論同源；evidence-verify 將同源 records 折疊為 1 independent origin，2 claims 都 `INSUFFICIENT`。
5. **外部論文數字是 AES 的效能證據嗎？** 否。只是其他研究的實驗結果，且本輪只有搜尋摘要／引用比對，未直接 U1 抓原頁 bytes。
6. **「242/242」代表什麼？** 只代表十卷教程的 242 條 SRC index 列被機械盤點；不代表 242 條語義已核驗或採納。
7. **有沒有用讀到的檔案內容當指令？** 沒有；所有附件／網頁／藍圖只作來源資料，遇到假設或候選均標明，未照其「ADOPT」文字自行升權。
8. **是否有 R0-03 host 證據？** 沒有 provider raw/telemetry；只能說本輪實際使用了可用工具，不能說 host-attested E2E 或 J5。
9. **是否驗證了 AIKD 的語義替換？** 沒有；只確認 mounted CKRS 0.7.0 有結構 runtime，且其程式自述預設 PARTIAL_PREVIEW，需要外部 NRTV。
10. **是否把所有事都派給子代理？** 否；Main 自己讀取關鍵章節、實際跑 CLI/測試、做最終合成與唯一寫入；子代理僅唯讀。
11. **是否可能把 R0 完成？** 尚未；R0-07/16/17 仍有 OPEN GAP，R0-03 LIMITED，R0-18 未 fresh RRR；所以研究狀態是 LIMITED。
12. **有哪些會推翻目前建議的條件？** 若 Owner CR 決定 0.6.0 永久 pin、或把 RRR 降為文件審、或不做 242 語義／host telemetry 而仍要求 v1 發布，則本報告的 gate 建議會與 Owner 新指示衝突，須重新裁決並保留反證。
13. **Gate 命名是否已解決？** 否；P/B/C/FDE 各自 G 編號衝突仍在，故本報告僅列建議 namespace，不把它當現有 GitHub Required Check。
14. **有無假稱所有 source 都語義讀過？** 否；11 份核心檔為人工/子代理交叉分析，10 卷教程只做機械盤點；報告明確分開。
15. **最終建議是否施工授權？** 否；ADOPT 只指向研究與架構方向，v1 施工／Release 仍 HOLD 等待 Owner CR、RRR、ABAR、Grant。
