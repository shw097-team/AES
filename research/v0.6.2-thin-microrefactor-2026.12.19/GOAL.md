# Goal — CKRS v0.6.2 薄化與微重構

在 CKRS 現有 native-orchestration 接縫上做貼合性加強，不重寫原生研究能力或核心搜尋／證據引擎。

## 成果目標

1. 非-atomic 研究（多子問、跨文件綜合、假前提更正、設計／控制／測試）不得落入 `NON_RESEARCH_ATOMIC`；atomic 僅限單一 locator 查詢。
2. 薄化 full orchestration：限制子代理 wave、搜尋批次、evidence 驗證次數、工具呼叫與輸出大小；移除重複 completion verify，超限精簡交付／回報缺口。
3. 加入交付前 normative-strength 檢查，攔截 MUST/SHOULD/MAY 強度反轉或無依據聲稱。
4. 更新評測工具為可鑑別版本：0–3 錨定、critical checklist、adversarial anchors、forced preference；不得再用已飽和 0–4 32 分作唯一品質門檻。
5. 以 PA-ASES Blueprint Compiler 產出、自檢 AMBP；以 FDE Stack 落地，完成實跑、fresh review、RCA、修補、回歸與驗收。
6. 保存證據與可重現 artifacts；在授權下 push 至 repo，不虛稱正式品質勝出或未執行項目。

## 停止條件

- 全棧 LOOP 最多 3 輪；每輪以真實測試與 fresh review 決定是否再修。
- 未達品質／回歸／新鮮審查 gate 時只保留 candidate 與未解 finding，不以文件冒充 PASS。
- 不改 frozen historical evidence 或已發布 tags/receipts。
