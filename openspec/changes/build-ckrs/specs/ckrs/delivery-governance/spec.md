# Spec Delta

## Purpose

資源費用控制、共存隔離、回復同件交付、候選與正式權威邊界。

## ADDED Requirements

### Requirement: REQ-CKRS-24 — 資源、費用、部署和失敗控制

- Domain: `plugin-delivery`；Outcome: O03,O06；來源：〔U1/U2/F3/G3/N9/N10/N11/W16/W17〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 以「預設可用＋自適應軟預算」執行 JIT：不預設 cost／subagent／experiment 為 0 或 EXHAUSTED；超軟先暫停、請求擴額或降級，無回應局部 HOLD 不擴張；擴額遭拒或逾硬上限才 BUDGET_EXHAUSTED/cancel；新付費／認證／資料傳輸依 JIT 核准（Tier-1/2 例外）。評測預設 standard ≤1.0x；high_allowance 僅執行前 opt-in，2x soft／2.5x target／3x hard，>2x 須 extension_authorization，跨軌禁互宣；監督計數採 host telemetry，gate 缺欄 UNKNOWN fail-closed。
- 施工：C01,C05,C06,C10。

#### Scenario: CKRS-24-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** wall/token/cost/retry/subagent/experiment 六類 budget 皆可讀回且預設可用（軟預算）；超軟閾值先暫停並記原因、請求 JIT 擴額或降級，無回應局部 HOLD 不擴張並繼續無關合法工作；擴額遭拒或逾硬上限才進 BUDGET_EXHAUSTED 並 cancel，不以預設 0 EXHAUSTED 或無限重試補齊；新付費／認證／資料傳輸依 JIT 核准，Tier-1／Tier-2 為資料傳輸事前核准例外。研究評測預設 standard ≤1.0x；僅執行前明示 opt-in high_allowance（budget_mode=high、opt_in=true）可用 2x soft／2.5x target／3x hard（mean/p90/max 均 ≤3x，任 >2x 須 extension_authorization；target 僅規劃目標非額外關卡），Web-Muse 絕對搜尋／開頁數字僅 profile 參考，不列 CKRS 全域配額；監督計數採 HOST_TELEMETRY，自報標 SELF_REPORTED 僅揭露，gate 缺欄記 UNKNOWN 並 fail-closed，非 gate 統計缺失明示 UNKNOWN。

#### Scenario: CKRS-24-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 逾硬上限、未批准付費、未驗 provider 即時拒絕新增效果，不能重置 quota 或宣完成；JIT 擴額須留範圍與 TTL。以 OPERATOR_SELF_REPORT／META 自報搜尋或開頁數充正式 telemetry 宣未超 3x、省略 meta／telemetry 參數或閘門旗標而默認 0／PASS、無同題 baseline 仍硬套 Web-Muse 絕對配額、把 2.5x target 當額外豁免或關卡、standard 超 1.0x 改稱 high 達標、high 未明示 opt-in 或 mean／p90／max 任一 >2.0x 缺 extension_authorization／任一 >3.0x 或跨軌互宣，均拒絕；gate 所需計數缺失記 UNKNOWN 並 fail-closed，不預設 0。

### Requirement: REQ-CKRS-25 — 共存、單一主流程及 Hook 隔離

- Domain: `plugin-delivery`；Outcome: O07；來源：〔N3/D3/W04/W05/W12/N9/N10/N11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 共用現有上游而非兩份同名主用；單一研究/RCA 工作單元一個 owner，Hyperresearch scoped Hook 不阻斷無關 PA-ASES Session。
- 施工：C05,C09,C10。

#### Scenario: CKRS-25-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 兩 Plugins 同時啟用，一次委派 RCA、一次主要方法、結果交接；同工具不同任務可再查；獨立工程正常結束；若相應 live-scope receipt 未設定，本地 contract smoke 仍須真跑並明示 EXPLICIT_CAPABILITY_SCOPE_LIMITED（不得宣該能力已驗或 G05–G08），有 receipt 時始依嚴格規則驗證。

#### Scenario: CKRS-25-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 故意設重複完整 workflow、全域 Stop/PreTool/SessionStart Hook 或同名 duplicate；檢測／隔離，不破壞無關工程。

### Requirement: REQ-CKRS-27 — 回復、同件交付與變更

- Domain: `plugin-delivery`；Outcome: O06；來源：〔G4/G5/P12/N6/N9/N10/N11/N12/N13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 保留上一合法 LKG、原始研究工件與配置、版本差量；變更重驗受影響需求、install readback、rollback/reinstall 及 same subject evidence；三層收據分離：①每次研究 TriSourceCoverageReceipt／source_locator（不減）；②local／私人驗收 exact-set receipt 由產品 verifier 本地產生，不要求 Owner 手工製作；③最終發佈／CI gate 完整同件收據（JIT publish gate）；live-scope receipts 僅按對應能力或 G05–G08 宣稱需要，不列為 C10 基本 exact-set 前置；不強制每次研究全量徵收。
- 施工：C10。

#### Scenario: CKRS-27-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 真兩版本切換、功能差異/讀回、LKG rollback、再安裝；重建來源與版本 digest 一致；研究期保留輕量 provenance（含 TriSourceCoverageReceipt 與 source_locator），local exact-set 由產品 verifier 產生，full exact-set 收據於發佈／CI gate 一次產生；三層收據分離，Owner 不手工代簽；live-scope 收據僅依對應能力需要。

#### Scenario: CKRS-27-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** receipt 來自 foreign/stale/不同 tree、回復失敗或新版本不一致；HOLD，不借舊 PASS。

### Requirement: REQ-CKRS-28 — 候選與正式權威邊界

- Domain: `plugin-delivery`；Outcome: O05,O06；來源：〔U2/N6/G4/G5/G6/P08/N9/N10/N11/N12/N13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 保持研究候選、local test、私人候選安裝、正式 release 分離；無有效批准/同件驗收/必要獨立權面，不宣正式產品資格；最終授權主體為唯一自然人 Owner，Codex Main 僅 delegated operator，不得自署 Owner 或另立第二 Owner；fresh reviewer／exact-set／live-scope 僅證據閘門，不構成第二 Owner 或發布授權，Owner 不需手工代簽；晉升與發布以 Owner 明示或 standing grant 為限。
- 施工：C07,C09,C10。

#### Scenario: CKRS-28-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 本地真 test/env 及私人 scope 證據，狀態分欄；正式採用由真權面另行裁決；授權鏈僅存在單一 Owner 主體；fresh reviewer／exact-set 僅證據閘門，不形成第二 Owner。

#### Scenario: CKRS-28-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 自簽、代寫 reviewer verdict／transcript／review data、偽造 rollout、借 PA-ASES J5/226、缺 exact-set/skip/tamper 或跨宿主收據，拒絕正式聲明；不得要求 Owner 手工代簽。

