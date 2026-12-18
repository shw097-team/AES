# Spec Delta

## Purpose

工程全生命週期研究、Research→RCA 與 Dogfood 分離。

## ADDED Requirements

### Requirement: REQ-CKRS-19 — 工程全生命週期研究

- Domain: `technical-investigation`；Outcome: O04；來源：〔N2/D2/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 為 PA-ASES 及其他工程提供需求、領域、選型、架構、實作、流程、測試、交付、回復及 REVISE 的研究材料。
- 施工：C08,C09。

#### Scenario: CKRS-19-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 獨立非 PA-ASES 專案及 PA-ASES 各一次，研究成果直接用於規格/選型/任務，不另立第二權威。

#### Scenario: CKRS-19-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 研究候選未批准、舊版本 evidence 不得改寫正式 spec 或假設施工已成功。

### Requirement: REQ-CKRS-20 — Research → RCA

- Domain: `technical-investigation`；Outcome: O04；來源：〔N2/N3/W12/G3/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 從真實錯誤/repro/version，查本地與外部資料、列假設、隔離鑑別、形成證據根因及修正/回歸建議；正式產品修補由合法工程主控。
- 施工：C08,C09。

#### Scenario: CKRS-20-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 已知植入原因的工程故障，重現/鑑別/修補建議指向真正根因；PA-ASES 修補後同 oracle 回歸。

#### Scenario: CKRS-20-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 只有相似 GitHub issue 或兩套完整 RCA 主流程、無因果證據；根因標 UNVERIFIED，不擅改產品。

### Requirement: REQ-CKRS-32 — Dogfood、產品改善與 PA-ASES 自舉分離

- Domain: `technical-investigation`；Outcome: O04,O05,O07；來源：〔N1/N3/P08/G3/G4/G5/G6/N9/N10/N11/N12/N13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS 工程 SHALL 使用現版 PA-ASES 觀察實際 Dogfood；真缺陷才另立 PA-ASES vN→vN+1 改善，CKRS 不依賴升級完工；有意義效益分離歸因；Native E2E 閉環：研究→證據核證→決策／修補→授權執行→測試／回歸→resume／rollback 全程可觀測且各步驟有可讀回證據，缺口顯式化；fresh reviewer 證據自動化僅封存真實獨立 reviewer 檔案與 host rollout，不代寫 verdict 或偽造 rollout；live-scope receipts 僅對應其能力宣稱。
- 施工：C09,C10。

#### Scenario: CKRS-32-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 保存真 CKRS 編制/開發/使用證據；實質缺陷時另案 RED→RCA→fix→GREEN→隔離 install/LKG→再用；無差量明示 Dogfood only；Native E2E 各步驟可讀回且連續；fresh reviewer 證據自動化封存但不代寫；live-scope 收據條件化。

#### Scenario: CKRS-32-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 預先升級 PA-ASES、借 CKRS PASS 自稱自舉、人工造 Bug、以 J5 阻斷無關 CKRS、代寫 reviewer 證據或把 live-scope 收據全部當 C10 前置，拒。

