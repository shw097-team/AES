# Spec Delta

## Purpose

資源費用控制、共存隔離、回復同件交付、候選與正式權威邊界。

## ADDED Requirements

### Requirement: REQ-CKRS-24 — 資源、費用、部署和失敗控制

- Domain: `plugin-delivery`；Outcome: O03,O06；來源：〔U1/U2/F3 CAP45/G3〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 在有效 budget、時限、並行額度、成本、平台能力內執行；新付費、認證、資料傳輸、服務部署需適用批准；同根因有界修補，局部 HOLD 不擴張。
- 施工：C01,C05,C06,C10。

#### Scenario: CKRS-24-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** wall/token/cost/retry/subagent/experiment 六類 budget 皆可讀回；超限中止或降級並記原因，不以無限重試補齊。

#### Scenario: CKRS-24-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 預算不足、未批准付費、未驗 provider；拒新增效果，不能重置 quota 或宣已完成。

### Requirement: REQ-CKRS-25 — 共存、單一主流程及 Hook 隔離

- Domain: `plugin-delivery`；Outcome: O07；來源：〔N3/D3 §3–5/W04/W05/W12〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 共用現有上游而非兩份同名主用；單一研究/RCA 工作單元一個 owner，Hyperresearch scoped Hook 不阻斷無關 PA-ASES Session。
- 施工：C05,C09,C10。

#### Scenario: CKRS-25-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 兩 Plugins 同時啟用，一次委派 RCA、一次主要方法、結果交接；同工具不同任務可再查；獨立工程正常結束。

#### Scenario: CKRS-25-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 故意設重複完整 workflow、全域 Stop/PreTool/SessionStart Hook 或同名 duplicate；檢測／隔離，不破壞無關工程。

### Requirement: REQ-CKRS-27 — 回復、同件交付與變更

- Domain: `plugin-delivery`；Outcome: O06；來源：〔G4/G5/P12/N6〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 保留上一合法 LKG、原始研究工件與配置、版本差量；變更重驗受影響需求、install readback、rollback/reinstall 及 same subject evidence。
- 施工：C10。

#### Scenario: CKRS-27-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 真兩版本切換、功能差異/讀回、LKG rollback、再安裝；重建來源與版本 digest 一致。

#### Scenario: CKRS-27-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** receipt 來自 foreign/stale/不同 tree、回復失敗或新版本不一致；HOLD，不借舊 PASS。

### Requirement: REQ-CKRS-28 — 候選與正式權威邊界

- Domain: `plugin-delivery`；Outcome: O05,O06；來源：〔U2/N6/G4/G5/G6/P08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 保持研究候選、local test、私人候選安裝、正式 release 分離；無有效批准/同件驗收/必要獨立權面，不宣正式產品資格。
- 施工：C07,C09,C10。

#### Scenario: CKRS-28-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 本地真 test/env 及私人 scope 證據，狀態分欄；正式採用由真權面另行裁決。

#### Scenario: CKRS-28-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 自簽、借 PA-ASES J5/226、缺 exact-set/skip/tamper 或跨宿主收據，拒絕正式聲明。

