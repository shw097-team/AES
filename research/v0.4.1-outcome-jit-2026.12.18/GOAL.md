# CKRS Outcome-Driven JIT Goal — v0.4.1 完成後續升至 v0.5

## 最終目標
在極簡短 Prompt 下，以 Native ≤1.5× wall time、≤2.0× total tokens 為成本上限，使 CKRS+工具鏈整體研究品質／正確性／覆蓋／可用性超越 Codex Native；以隔離 A/B、盲評、telemetry 與可重現回歸證明，不得冒稱未驗效果。

## Phase 1 — 完成 v0.4.1（目前執行中）
1. 完成 AMBP v3（四 PACK + dag.tsv + digest）與自檢修補。
2. 完成 adaptive OutcomeContract、O0–O8 動態 JIT DAG、trigger-only challenge、四軸證據、lazy search / ledger-summary、portable manifest、tree-digest identity；全量回歸 101 passed。
3. 完成 2 臂 × 2 repeats 隔離 A/B（Native vs CKRS v0.4.1），抽 telemetry、盲評、依門檻裁決。
4. 若 A/B 未達標：保留反證與限制，做 v0.4.1 RCA、修補、回歸；不換 judge 碰運氣，不冒稱勝出。
5. 將 A/B、RCA、修補、證據與交付推送 GitHub。

## Phase 2 — 依 v0.4.1 實證陸續升級至 v0.5
1. 以 v0.4.1 的 A/B / RCA 證據凍結 v0.5 目標與缺口，不重複已證有效部分。
2. 用 CKRS + PA-ASES Blueprint Compiler 編制 v0.5 AMBP，自檢後再施工。
3. 依實證缺口分階段升級 v0.5（候選分支、最小差量、必要時使用既有成熟方案，不自造輪子）。
4. 每階段執行「實作→實跑/檢測/審查→研究→RCA→修補→回歸」，再以隔離 A/B 驗收。
5. v0.5 若達標才提出候選交付與推送；未達標保留證據與 rollback，不宣稱完成。

## 成功條件（全部合取）
- Phase 1 隔離 A/B：盲評整體勝 Native、critical errors=0、wall ≤1.5×、total tokens ≤2.0×；未達標則完整 RCA 與修補紀錄。
- v0.3.0 tag 與凍結 v2 evidence 不改；憑證不入庫、不輸出；主代理唯一 canonical writer。
- 所有產物、證據與分支推送 GitHub 並 readback 一致。
- Phase 2 v0.5 每個里程碑皆有新 AMBP、實作、回歸、獨立審查與實證；不以舊 v0.4.1 成績替代。
