# Spec Delta

## Purpose

CKRS 產品獨立性、原生宿主復用、官方私人封裝與工程可施工契約。

## ADDED Requirements

### Requirement: REQ-CKRS-01 — 產品獨立與完整交付

- Domain: `plugin-delivery`；Outcome: O01,O06,O07；來源：〔N2/N3/DEC02/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 為獨立通用 Codex private plugin；不將 PA-ASES、Fabric、HGK、Hermes 或 PA-ASES 升級當 Runtime 依賴，支援非 PA-ASES 專案。
- 施工：C01,C09,C10。

#### Scenario: CKRS-01-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 新乾淨 Codex session、PA-ASES disabled，真呼叫 CKRS 研究入口完成研究，安裝版本可讀回；若相應 live-scope receipt 未設定，本地 contract smoke 仍須真跑並明示 EXPLICIT_CAPABILITY_SCOPE_LIMITED（不得宣該能力已驗或 G05–G08），有 receipt 時始依嚴格規則驗證。

#### Scenario: CKRS-01-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 移除 PA-ASES／提供其他專案；不得因缺 PA-ASES 阻斷，不能暗中呼叫其完整工作流。

### Requirement: REQ-CKRS-02 — 原生宿主及成熟工具復用

- Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N2/N3/F0d/W01/W02/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 優先現有 Codex Runtime、上游 Skills/MCP/Plugins；能力先行，僅補必要接縫，不設第二通用 Runtime/scheduler/router/knowledge platform。
- 施工：C01,C05,C06,C10。

#### Scenario: CKRS-02-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 透過實際宿主 loader 及工具調用紀錄完成研究；依賴清單有角色、版本、授權、接線及替代；若相應 live-scope receipt 未設定，本地 contract smoke 仍須真跑並明示 EXPLICIT_CAPABILITY_SCOPE_LIMITED（不得宣該能力已驗或 G05–G08），有 receipt 時始依嚴格規則驗證。

#### Scenario: CKRS-02-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 未驗 provider 或缺實際依賴不得標已用；禁止將複製的同名完整 Skill 當必要自建。

### Requirement: REQ-CKRS-26 — 官方私人封裝、版本及安裝

- Domain: `plugin-delivery`；Outcome: O06；來源：〔N2/W01/G5/G7/P12/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 以單一官方 manifest、Marketplace、固定依賴、license/NOTICE 合法封裝，真裝載、啟用、正確版本、繁中自然入口。
- 施工：C01,C10。

#### Scenario: CKRS-26-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 實際 Loader install/list/new session/Skill invocation/uninstall 全通過，逐檔 digest 同件，clean rebuild 與正確 product version；若相應 live-scope receipt 未設定，本地 contract smoke 仍須真跑並明示 EXPLICIT_CAPABILITY_SCOPE_LIMITED（不得宣該能力已驗或 G05–G08），有 receipt 時始依嚴格規則驗證。

#### Scenario: CKRS-26-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 舊 cache、版本錯誤、無權安裝、不明 license、未驗外部 tool；停止該採用，不手覆 cache。

### Requirement: REQ-CKRS-30 — 藍圖、唯一規格與工程可施工

- Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N4/N6/G1/G2/P12/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS 工程 SHALL 以實際來源、OpenSpec、四 PACK 投影、合法 DAG 及 PA-ASES native compiler；同件、無未定義 Task、無佔位、缺件 fail closed。
- 施工：C01,C10。

#### Scenario: CKRS-30-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** sources 每個實體附件（attachments）有真 bytes／SHA-256，對話 turn 以 turn id＋引用 locator 留存（存檔 turn 另附 SHA）；需求/任務/案例可解析；原生 COMPILE→bundle-info→candidate import 同 digest，無 T01 佔位。

#### Scenario: CKRS-30-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 錯 hash、缺必需來源、未定義依賴、cycle、T01 佔位、HOLD 被誤激活；拒絕施工或 Bundle。

### Requirement: REQ-CKRS-31 — 真實產品驗收及施工接縫

- Domain: `plugin-delivery`；Outcome: O06；來源：〔N6/G3/G4/G5/P12/N9/N10/N11/N12/N13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS 工程 SHALL 使用 Native Codex/PA-ASES FDE 的真實實作及原生測試，project-specific registry 按需，不把 APPLIED／格式／readme 當產品成功；C01–C09 施工就緒與 C10 驗收 HOLD 分層；C10 以 host-native fresh_subagent 新上下文產生獨立 reviewer receipt（reviewer_id != author_id，綁 behavior-set／逐案 review-data／transcript／host rollout），產品驗證並本地產生 exact-set 64；缺 receipt 回 C10 HOLD，不要求 Owner 手工簽收。
- 施工：C01,C10。

#### Scenario: CKRS-31-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 實際產品檔、原生測試 raw、真 plugin entry、fresh reviewer；new-subagent 獨立 receipt 綁 behavior-set／逐案 review-data／transcript／host rollout；產品本地產生 exact-set 64；凍結驗收分母/expected/subject 同件；C01–C09 施工就緒與 C10 驗收分層。

#### Scenario: CKRS-31-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 預期 echo、缺案、skip、stale、foreign、Maker 改 oracle、自簽或缺 fresh reviewer receipt；拒資格；C10 明確 HOLD 不冒充整體施工前置；不用 PA-ASES Sxx 或 291 當 CKRS 分母。

