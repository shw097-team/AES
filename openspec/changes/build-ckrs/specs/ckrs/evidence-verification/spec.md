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
- **THEN** 同一 claim 至少兩個非同一上游之獨立來源；SourceDenominator/QueryLedger/SnapshotLedger/DispositionLedger 皆有欄位與 raw；同源 mirror 合併為一個來源。

#### Scenario: CKRS-11-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 只有轉載/摘要/空證據或截斷，不能計兩獨立來源或宣全文件不含某主張。

### Requirement: REQ-CKRS-12 — 重大主張核證

- Domain: `evidence-verification`；Outcome: O01,O04；來源：〔N6/U1/F1 trisource L80–110/W03〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 對重大主張綁定可讀原文及實際支持關係，兩獨立支持來源才能 VERIFIED；不足標 UNVERIFIED/INSUFFICIENT，矛盾標 CONFLICTED。
- 施工：C07。

#### Scenario: CKRS-12-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 重大 claim 以 authority×freshness×provenance 裁定；CrossReferenceLedger 記 agreement/disagreement/overlap；支持與反對證據皆可回原文 locator。

#### Scenario: CKRS-12-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 空支持、同源兩份、缺 locator 或反證未處置，不可 VERIFIED/ALIGNED。

### Requirement: REQ-CKRS-13 — 反證、矛盾與實驗

- Domain: `evidence-verification`；Outcome: O01,O03；來源：〔U2/F2 E-08/F1 trisource L117–138〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 對重大主張查 counterevidence/alternative；適用假設使用可逆診斷或科學實驗，未跑 NOT_RUN，保留異議不得投票消除。
- 施工：C05,C07,C08。

#### Scenario: CKRS-13-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 具名 challenge query/raw 與反例、假設鑑別試驗，對錯誤先驗修改結論。

#### Scenario: CKRS-13-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** query_fn 不存在、反查未執行、衝突 worker 多數票；不得標 Challenge PASS 或 Experiment PASS。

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

