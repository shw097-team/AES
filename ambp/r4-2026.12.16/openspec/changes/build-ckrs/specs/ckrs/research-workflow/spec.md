# Spec Delta

## Purpose

自然語言研究規劃、多代理、RLM、長程背景、專業研究與品質成本比較。

## ADDED Requirements

### Requirement: REQ-CKRS-03 — 自然語言研究規劃

- Domain: `research`；Outcome: O01,O04；來源：〔N2/F0a/F0c/F2 E-02〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 將研究目標轉為 scope、時間窗、風險分級、深度、問題拆分、輸出及完成條件；治理採 JIT 分級（統一觸發矩陣）：L0 硬不變量常駐；低風險與簡易任務預設輕量可執行（免全量預算預登錄、免事前全量 receipt；TriSourceCoverageReceipt 與 source_locator 仍照常）；符合任一 L2 觸發（高風險、副作用、數值／規範性主張無 locator、來源衝突、最終發佈 gate）才升級對應核准、雙來源深驗或反證；簡單任務不強制完整重型流程。
- 施工：C01,C05。

#### Scenario: CKRS-03-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 中文問題真轉成 Brief（含 scope、時間窗與風險分級）；低風險任務以輕量治理直接取得研究成果，符合 L2 觸發者升級深驗與 JIT 核准；較複雜任務有適用研究分工。

#### Scenario: CKRS-03-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 問題缺必要 scope 或權限時標未決、限域完成其他合法研究；不得猜測授權。

### Requirement: REQ-CKRS-15 — 多代理及單一 Writer

- Domain: `research`；Outcome: O03,O07；來源：〔U2/F0c/W05〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 預設多子代理，簡單可單線；Native 分來源／假設／獨立實驗，預算有界、互斥候選輸出、無 canonical 並行寫及多數決。
- 施工：C05,C09。

#### Scenario: CKRS-15-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 至少各一次真 SOURCE_FAMILY_SPLIT/HYPOTHESIS_SPLIT/INDEPENDENT_EXPERIMENT_SPLIT；max_lanes 受 budget 限制、canonical_parallel_writers=0，worker read-only 且結果由 Main 合併。

#### Scenario: CKRS-15-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 正式寫入、重複 scope/權限、budget exhausted、cancel_on（BUDGET_EXHAUSTED/DUPLICATED_SCOPE/DEPENDENCY_INVALIDATED/SECURITY_BLOCK/NO_PROGRESS）、worker self-accept、寫 SQS FT/broker 皆須拒絕；merge collision 記 RESEARCH_DISPUTE_OPEN，不以多數決。

### Requirement: REQ-CKRS-16 — RLM／程序化大上下文

- Domain: `research`；Outcome: O03；來源：〔F0c L5/F0d/F3 CAP03/12/W14/CR08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 支援大量語料外部化、程序化選取、遞迴上下文研究及可定位合併；真 RLM 能力以具實際遞迴執行紀錄的成熟 provider 或等效原生實現達成，不預設 Prime。
- 施工：C05。

#### Scenario: CKRS-16-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** RLM 真遞迴子呼叫（非分塊）留下 recursive trace、sandbox 邊界與 token cap；每個子問題可回父問題與來源。

#### Scenario: CKRS-16-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 僅摘要/分塊或 provider 未資格、越權 OS command；不宣 RLM 合格，停用未驗 provider。

### Requirement: REQ-CKRS-17 — 長程、背景及恢復

- Domain: `research`；Outcome: O03；來源：〔F0c/U2/F3 CAP05/44/45/G3/CR09〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 支援有界長程工作、真背景持續研究（宿主具能力時實際啟用）、原生 resume/checkpoint、取消、剩餘預算與 UNKNOWN 對帳；無人值守時採非互動、明確機讀狀態輸出與有界 timeout；JIT 核准無回應時預設降級為局部 HOLD 並繼續無關合法工作，不無限期等待。
- 施工：C05,C10。

#### Scenario: CKRS-17-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 長程任務實際中斷/重啟，真背景觀測、原生狀態/已完成工件讀回，續跑不重送；取消可停止；全流程非互動、狀態可機讀。

#### Scenario: CKRS-17-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 宿主不能背景、程序 kill 後效果未知、無進展；記限制並先 reconcile，不能盲重試或承諾無限續航；JIT 核准無回應不得無限等待或整案阻塞，預設局部 HOLD 並繼續無關合法工作。

### Requirement: REQ-CKRS-18 — 通用與專業研究

- Domain: `research`；Outcome: O01,O03；來源：〔N2/F0c/W04/W09/W10/W11/W13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 提供一般、深度、文獻、Repo、近期社群、科學／假設實驗等研究，合理選用 Hyperresearch、last30days、ARIS、Context7、Firecrawl 或等效既有能力；具名工具／工作流／開源項目須逐項登錄來源、pin、入口、權限、替代與現況（tooling.candidates.tsv／pins.json）；具名工具缺失時禁止靜默降級為低階 fallback，必須顯式標 FALLBACK／LIMITED／NOT_INSTALLED 與原因，且不得以工具名冒充已用。
- 施工：C05,C06。

#### Scenario: CKRS-18-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 真選定 research use cases：深研、近時指定日期、論文、API 版本、Repo Issue/PR/Release，真調用已准上游並有成果；tooling.candidates.tsv／pins.json 逐列具名並含替代欄。

#### Scenario: CKRS-18-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 工具未跑或版本/日期不符不得說已用；需求未完全覆蓋即 LIMITED/HOLD 適用能力，不以工具名算完成；具名工具缺失時靜默降級為低階 fallback 一律判失敗，不得標 PASS。

### Requirement: REQ-CKRS-29 — 可比較研究品質與成本

- Domain: `research`；Outcome: O01,O03,O05；來源：〔N2/F0d/W03/D1 §12/15〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 以固定需求、來源與 oracle 的代表性研究集，評估來源核真、重大 claim coverage、知識廣度/深度、反證、錯誤自信、耗時/成本及人工介入；並同時量測治理開銷（governance overhead：wall time、token、receipt/ledger 數、逾時／誤攔）與品質，驗證 JIT 分層後品質不降、開銷下降；評測須以可重跑凍結 baseline 集、rubric／oracle 與明列門檻執行，不以一次性實驗名稱或單次觀察為規範。
- 施工：C07,C10。

#### Scenario: CKRS-29-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 至少三種代表性任務含跨文件、錯誤先驗及近期版本衝突；固定資源及新上下文，記真輸出及非自評核對；同步輸出治理開銷（時間、token、receipt/ledger 數、逾時／誤攔）與可重跑凍結 baseline／rubric／oracle 對照並套用明列門檻。

#### Scenario: CKRS-29-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 不以報告長、來源數、模型自評、舊 benchmark 或不同資源的結果宣效益；不以治理儀式數量當品質；缺資料明示無結論。

