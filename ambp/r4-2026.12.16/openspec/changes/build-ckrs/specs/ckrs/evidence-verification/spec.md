# Spec Delta

## Purpose

來源紀錄、證據核證、反證、持久研究知識與持續改善提案。

## ADDED Requirements

### Requirement: REQ-CKRS-11 — 來源紀錄、獨立性與重複

- Domain: `evidence-verification`；Outcome: O01,O02；來源：〔U1/F2 F-17/F-19/W03〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 保存每個使用來源的 origin_key、定位、日期、版本/摘要及必要 hash，辨識相同來源／鏡像／衍生索引，截斷不得支持完整否定。
- 施工：C07。

#### Scenario: CKRS-11-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 被 JIT 觸發且要標 VERIFIED 的 claim 至少兩個非同一上游之獨立來源（未觸發者標 DEFERRED）；SourceDenominator/QueryLedger/SnapshotLedger/DispositionLedger 皆有欄位與 raw；同源 mirror 合併為一個來源。

#### Scenario: CKRS-11-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 只有轉載/摘要/空證據或截斷，不能計兩獨立來源或宣全文件不含某主張。

### Requirement: REQ-CKRS-12 — 重大主張核證

- Domain: `evidence-verification`；Outcome: O01,O04；來源：〔N6/U1/F1 trisource L80–110/W03〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 依 REQ-03 統一 JIT 觸發矩陣，對被觸發之重大／數值／規範性主張綁定可讀原文及實際支持關係：符合任一 L2 觸發（高風險、副作用、數值／規範性無 locator、來源衝突、最終發佈 gate）即要求兩獨立支持來源深驗，通過才能 VERIFIED；已驗結果以複合鍵 (claim_digest, policy_version, independence_pair, source_hash, locator) 快取並受 TTL 與新反證失效；不足標 UNVERIFIED/INSUFFICIENT，矛盾標 CONFLICTED，未觸發者標 DEFERRED（不得以 LIMITED 樣本冒充全量）。
- 施工：C07。

#### Scenario: CKRS-12-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 風險分級後，被 L2 觸發之重大／數值／規範性 claim 以 authority×freshness×provenance 裁定；CrossReferenceLedger 記 agreement/disagreement/overlap；支持與反對證據皆可回原文 locator；已驗 claim 以複合鍵 (claim_digest, policy_version, independence_pair, source_hash, locator) 快取，受 TTL 與新反證失效避免重複深驗。

#### Scenario: CKRS-12-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 空支持、同源兩份、缺 locator（觸發 JIT 深驗後仍未補齊）、快取過期或有新反證未處置，不可 VERIFIED/ALIGNED；未觸發深驗者標 DEFERRED，不得標 VERIFIED 或以 LIMITED 樣本冒充全量。

### Requirement: REQ-CKRS-13 — 反證、矛盾與實驗

- Domain: `evidence-verification`；Outcome: O01,O03；來源：〔U2/F2 E-08/F1 trisource L117–138〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 對重大主張查 counterevidence/alternative；反證與實驗採 REQ-03 同一 JIT 觸發矩陣（衝突、高風險、副作用、數值／規範性無 locator 或最終發佈 gate 時深查；一般推論不無條件實驗）；已觸發但未跑標 NOT_RUN、未觸發者標 DEFERRED（≠PASS）；適用假設使用可逆診斷或科學實驗，保留異議不得投票消除。
- 施工：C05,C07,C08。

#### Scenario: CKRS-13-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 衝突、高風險、數值／規範性無 locator 或最終發佈 gate 觸發 JIT 反證後，具名 challenge query/raw 與反例、假設鑑別試驗，對錯誤先驗修改結論。

#### Scenario: CKRS-13-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 已觸發但反查未執行（query_fn 不存在）、或衝突 worker 多數票；不得標 Challenge PASS 或 Experiment PASS；已觸發未跑標 NOT_RUN、低風險未觸發者標 DEFERRED 而非 PASS。

### Requirement: REQ-CKRS-21 — 研究成果與持久知識

- Domain: `evidence-verification`；Outcome: O01,O05；來源：〔F0a/F0c/U1/F2 A-09/DEC09〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 輸出可追溯研究報告、知識 note、RCA、改善提案等適用成果；候選保存至授權 Vault/既有 store，後續主動查閱並重驗 freshness。
- 施工：C07。

#### Scenario: CKRS-21-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 新 session 能讀回舊研究 note、原證據及日期；新衝突資料修正結論，原 note 保留。

#### Scenario: CKRS-21-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 模型口稱記得但無 store evidence、過期原文或跨使用者；不當可驗證記憶或覆寫真相。

### Requirement: REQ-CKRS-22 — 持續改善及自我精煉

- Domain: `research`；Outcome: O05；來源：〔F0a/F0c/F3 CAP07/08/42/P08 §9〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 以真研究／執行軌跡分析、對照試驗及可追溯 Improvement Proposal 支援自學習、自進化、workflow/skill refinement；不自行提升候選權威。
- 施工：C07,C08,C10。

#### Scenario: CKRS-22-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 真失敗或新需求→含 evidence/受影響驗收/rollback 的提案；同資源比較研究方法。

#### Scenario: CKRS-22-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 無真差量不造 Bug；未批准不得自動裝 tool、改 Skill、寫 canonical 或改 oracle。

