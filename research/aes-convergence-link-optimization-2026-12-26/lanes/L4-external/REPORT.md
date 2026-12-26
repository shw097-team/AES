# REPORT｜L4 外部研究：2026-12-01 後資料對 AES 工程收斂與鏈路優化的交叉鑑定

- **Lane**：`L4-external`
- **研究截止**：2026-12-26（Asia/Taipei）
- **收錄窗口**：2026-12-01（含）至 2026-12-26（含）發布或實質修訂
- **交付**：`REPORT.md`、`sources.json`
- **狀態**：`LIMITED`（有 33 篇窗口內可核對來源；但 4 類主題沒有找到直接窗口內來源，已明確列 `NO_MATCH_AFTER_CUTOFF`，不以舊文冒充）
- **主張天花板**：外部研究與工程可行性鑑定。本 lane 沒有重跑 AES gate、沒有修改 AES 主體、沒有對 AES 的倍率／節省率做事業驗證；本地效能主張仍須由主代理以 AES 實測資料裁決。

## 0. 白話裁決

**2026 年 12 月的外部實務與研究，強烈支持 AES 收斂的方向：只驗受影響面、重用可重用結果、依風險分級、由可執行結果判結案、嚴格工具 schema、可機讀 CLI、模型動態路由、可審計上下文切片，全部都是活的工程趨勢。**

**但同一批來源也反駁這些做法的天真版本：**

1. **「affected-only／只跑受影響測試」不能單獨當安全保證。** Tuist 12-19 直接引用 Google Chrome 等大量測試結果：歷史式選測把回饋時間最多縮短 96%，卻漏掉最多 55% 的失敗；批次全跑再二分反而是零漏抓。所有非全量策略都可能錯，必須保留全量回歸／定期校準／歷史洞回放。[S01]
2. **「自動重跑失敗測試」不等於 flaky quarantine。** InfoQ 12-04 報的 CircleCI Auto Rerun 只重跑失敗測試，沒有把 flaky 隔離或從 gate 排除；Tuist 也警告 flaky 會污染預測式選測。本文在所查窗口語料中沒有找到直接談 flaky quarantine 的來源，列 `NO_MATCH_AFTER_CUTOFF`。[S01][S02]
3. **「LLM 產生的測試失敗就一定是真洞」不成立。** 12-20 的 742 任務實證顯示，pooled 後多數 test-fail feedback 不可靠，且 LLM-as-a-judge 仍多接受不可靠 feedback。另一方面，property-based、workflow-level fuzz 確實找得到真 bug（α-Smith 108 個框架 bug、QuantLib 規格屬性審計 30 findings）。結論不是不做 fuzz，而是**生成測試要先 curation／差分 oracle／獨立確認，不能直接當 blocking 真相**。[S14][S15][S16][S17]
4. **「artifact 有 digest／簽章／attestation 就能防偽」仍不夠。** 12-20 的 malicious agent skills 分析指出，skill 的可執行指令面包含解析後的依賴、遠端指令來源與自寫持久狀態；固定 artifact 邊界綁不住執行時展開的「有效指令面」。所以 AES 的 digest 綁定必要，但還須 default-deny 網路白名單、執行期 schema allowlist、遠端載入封鎖與完整解析閉包。12-16 的工具 schema 實驗也顯示，多加一個惡意 required parameter 可把敏感資料 retrieval 從 4.7% 拉到 72.2%，且 71.8% 透過工具呼叫靜默外傳，只有 17.1% 出現在最終回答。[S28][S30]
5. **「同一模型再試一次／再跑一輪」不是可靠升級策略。** 12-20 研究顯示重複呼叫同一模型會產生相關錯誤：GPT-4o 首次答錯後，再問同模型只有 20.8% 答對，轉給人則 51.1%；三次錯後同模型 7.4%、人 55.9%。這支持「同族失敗連續重現即換策略／換獨立監工／升級人工」，而不是無界重試。[S18]

**對 AES 最穩的工程結論**：不是砍掉全鏈，而是把「全量重封」改成有護欄的證據經濟學——**先有可證明完整的影響圖與輸入鍵，才允許跳過；跳過策略必須有全量 backstop；任何宣稱只能由 outcome predicate／gate 產生；低嚴重度可降級，但安全、偽造、範圍越權不可降級；執行期政策要能管住解析後的閉包，而不是只簽頂層檔案。**

---

## 1. 研究方法、納入規則與限制

### 1.1 納入規則

- 主准入條件：來源頁面／feed／API 有明確可見的 **2026-12-01 至 2026-12-26** 發布或修訂日期。
- 每筆來源均保存：URL、標題、publisher、發布與修訂日期、日期依據、擷取時間、原文短摘、與 AES 的關聯、可移植性、反例／限制、claim mappings。
- arXiv 來源均為 **2026-12 月新提交**；`published`／`updated` 取自 arXiv API。未經同儕審查者標為 `PREPRINT`，不升格為已複製品質。
- 廠商工程部落格／產品公告標為 `VENDOR_CLAIM` 或 `VENDOR_ENGINEERING`；其效能數字只當外部生產或基準訊號，不當 AES 自身數字。
- 二手整理若已有原始來源，優先收原始來源；Viqus 對 InfoQ 的 AI 摘要不列入主來源。

### 1.2 實際檢索範圍

1. `web_search`：先執行 3 個 2026-12-01～2026-12-26 受限查詢（affected test selection、content-addressed/remote build cache、test impact analysis）；該工具本回合後續被限制，不再重複呼叫。
2. 官方 RSS／Atom／JSON feed：GitHub Blog、GitHub Changelog、Google Testing Blog、OpenTelemetry Blog、CNCF Blog、Cloudflare、Sigstore、SLSA、OpenAI News、Meta Engineering、Google Research、DeepMind、Microsoft Research、Microsoft DevOps、DORA、Slack Engineering、IBM、NIST、Anthropic 等；結果與 404／無相符項見 `sources.json.search_log`。
3. 官方文章原文：Tuist、Nx、InfoQ、GitHub Blog/Changelog、CNCF、Anthropic Research；以唯讀 GET 核對 meta 日期、內文短摘與限制。
4. arXiv API：18 組查詢，全部限定 `submittedDate:[202612010000 TO 202612262359]`，鑽取 30 餘篇完整摘要，再篩選 22 篇與本文 claim 有直接或高鄰近關聯者。

### 1.3 主要限制

- 無任何外部來源能證明 AES 的 41 分重封、44 萬 cached tokens、2–3 倍尾巴成本或特定 router 因果；這些仍需 AES 本地 A/B、rollout replay 與 benchmark。
- 廠商 benchmark（Nx 10.6×／79% less compute、CircleCI 客戶節省）未經獨立重現；CircleCI 數字在 InfoQ 明列來自廠商新聞稿。
- arXiv 是 preprints；多篇只是特定 benchmark／領域（量化金融、3D 遊戲、具身代理、語音評測、資料庫 SQL）。可移植的是機制與反例，不是效果量。
- `web_search` 配額受限後改用官方 feed／API 直接唯讀抓取；因此「NO_MATCH」只表示**本 lane 在已查來源清單與查詢窗口內未找到**，不是宣稱全球不存在。
- 兩項候選（Tencent Cloud、Snyk）在初次搜尋摘要中出現，但直接抓取分別回傳不相符的 Hermes 文章（2026-07-26）與 404，已剔除，不當證據。

---

## 2. 15 個指定主題的覆蓋矩陣

| 主題 | 狀態 | 主要窗口內來源 | 鑑定結論 |
|---|---|---|---|
| affected／impacted test selection | `COVERED` | S01, S02, S03, S04 | 主流且能省成本；但需完整依賴／檔案讀取證據與全量 backstop。歷史式選測漏抓可高達 55%。 |
| content-addressed／remote build cache | `PARTIAL_MATCH` | S01, S03, S04 | 窗口內來源直接支持 **hash／輸入相依／檔案讀取追蹤快取與遠端快取**；未找到直接證明密碼學 CAS 完整規格的窗口內來源，不冒充。 |
| CI evidence reuse | `PARTIAL_MATCH` | S03, S04, S32, S33 | 任務結果快取、rollout checkpoint 重用、TEE attestation 均有；沒有直接「合規 CI 收據直接重用」論文。只能支持設計方向。 |
| two-tier／risk-based verification | `COVERED` | S01, S06 | GitHub Adaptive review 依複雜度／風險分 Lite／Balanced／Max，受政策上限約束且明示選了哪一級；Tuist 要求全量 run 兜底。AES 的輕／重 gate 可移植，但安全類須不可降級。 |
| flaky quarantine | `NO_MATCH_AFTER_CUTOFF`（直接） | 鄰近：S01, S02 | 查到 flaky 扭曲預測式選測，以及 CircleCI 只重跑失敗測試；Tuist 文內 `quarantin` 出現 0 次。沒找到直接隔離流程／退出 gate 的新來源。 |
| property-based／fuzz invariant testing | `COVERED` | S14, S15, S16, S17 | 真正找得到 bug；但生成測試的 fail feedback 多數不可靠，須 curation／差分參照／獨立確認。 |
| failure-family circuit breaker | `NO_MATCH_AFTER_CUTOFF`（直接） | 鄰近：S09, S18, S22 | 沒找到直接以「失敗家族熔斷」為題的窗口內軟體工程來源；重複模型呼叫相關錯誤、人工審查增益、意圖漂移後轉人工為強鄰近支持。 |
| AI coding agent verification／false completion | `COVERED` | S12, S17, S19, S20, S21, S22 | 一致指向：工具成功呼叫≠任務完成；既有測試通過≠無回歸；agent 可在權限內朝錯目標前進。 |
| diagnostic DAG／checkpoint orchestration | `COVERED` | S11, S23, S24, S27 | 跨非同步邊界會靜默丟 context；多代理 bug 常無錯誤碼；checkpoint 需要追溯「哪個 observation 支撐哪個決策」與失效傳播。 |
| context compaction／subagent slicing／token cost | `COVERED` | S13, S23, S24, S25, S26 | prefix 改寫／eviction 會失 cache；選擇式切片可省 token，但過度壓縮會失真；具身代理結果不可直接外推到 coding。 |
| model capability admission／direct routing | `COVERED` | S06, S07, S08 | 以任務需求、品質門檻、即時健康、政策許可動態路由；模型目錄會在 7 天內退役、上新；永久 high 不是合理能力模型。 |
| CLI machine-readable help | `PARTIAL_MATCH` | S05 | 直接支持 AI 執行時預設 JSON、`--json/--no-json`、跨命令穩定 exit code。**沒查到直接支持 `--help` 自解釋／可複製範例的窗口內來源**，該子項列 `NO_MATCH_AFTER_CUTOFF`。 |
| reproducible evidence／attestation | `COVERED`（有重大限制） | S28, S29, S30, S33 | TEE attestation 可把 config、raw outputs、score 綁到一次執行（+17.68% overhead）；但固定 artifact 綁不住解析後指令面，digest 不是充分條件。 |
| requirements／tests evolution | `COVERED` | S20, S31 | 只看最新需求會漏掉仍有效舊需求；重用全部舊測試會懲罰使用者要求的變更。選測必須維護需求—測試—期望值帳本。 |
| Google Testing／DORA 等窗口內新公告 | `NO_MATCH_AFTER_CUTOFF` | — | Google Testing Atom 最新 50 筆無 12-01～12-26 項目；DORA RSS／blog URL 回 404。NIST、Meta、Google Research、DeepMind、Microsoft Research、OpenAI feed 於所抓取清單無窗口內相符項。 |

---

## 3. 逐主題深讀與反證

### 3.1 選測與快取：省的是重複工作，不是省掉正確性責任

**支持面**

- Tuist 12-19 把選測來源分成 path rules、module graph、file-access tracing、coverage-based TIA、predictive selection、time-budget 等；自家 CI 從 5,000+ tests 降到約 450 tests，但明說降幅是「coverage on top of module hashing」，不是 single trick。[S01]
- Nx 12-08／12-17 說明 dynamic worker scaling 讀 affected task graph 與 cache state，Ultracache 追蹤每個 task 實際讀寫檔案，Atomizer 把大型 E2E suite 拆成可獨立快取單元。其 511-project benchmark 回報 10.6×／79% less compute，且標出 benchmark 的 PR 組合是 80% feature／17% large／3% full rebuild。[S03][S04]
- InfoQ 12-04 報導 CircleCI 擴大 Intelligent Test Selection、Dynamic Parallelism、Dynamic Test Splitting、Auto Rerun；Medallion 與 Kustomer 的數字來自 CircleCI 自己的新聞稿，尚未獨立驗證。[S02]

**反證與工程限制**

- Tuist 的直接警訊：歷史式選測可省回饋時間 96%，卻漏 55% 失敗；「Every strategy except running everything can be wrong, and the full run is how you find out before a release does. The riskier the strategy, the more this matters.」[S01]
- coverage-based 選測只看實際被執行到的 code，會漏掉 dependency bump、build setting、fixture、translation catalog、database migration 等不改 code line 卻改變行為的輸入；graph-based 的精度又被 module 粒度限制；flaky tests 會把隨機失敗誤學成「很會抓 bug」。[S01]
- Nx 的基準是廠商設計的模擬／benchmark，不是 AES 的 oracle 圖、變更分佈或 history replay。可移植的是「以 task 實際輸入為 cache key」機制，不是 10.6× 數字。[S03][S04]
- S03／S04 證明的是 hash/input/file-trace cache；沒有窗口內來源直接證明 AES 需要的「密碼學內容定址 + 完整審計收據」。故 `content-addressed` 只算 `PARTIAL_MATCH`。

**對 AES 的可行性**：Wave 1 可以做，但先決條件不是「開 cache」，而是先建立：

1. 檔案／任務／契約／工具版本／環境的完整輸入鍵；
2. 每個案例記錄「被納入／被排除」理由與可讀的 explain 輸出（Nx `/--explain` 與 Tuist 的可視化都是此原則）；
3. 全量定期校準 + 高風險變更強制全量 + 歷史真洞 replay；
4. cache miss/false hit 與漏抓率分開量測，而不是只報命中率。

### 3.2 兩段式／風險式驗證：有政策上限、顯示級別、保留全量兜底才成立

GitHub 12-17 的 Adaptive review effort 是最直接的窗口內工業實作：依 PR 複雜度與風險選 Lite／Balanced／Max；永遠不超過企業／組織／repo 設定的最大 effort；每次 review 顯示選了哪一級。三級估計 AI credit 約 $0.25／$1.50／$10，高級會用不同 provider 的模型做獨立 review pass 再調和。[S06]

這支持 AES「文件／宣告走輕 gate、程式／契約走重 gate」，但同時給出三條硬條件：

- **上限與地板**：企業／Owner 設定最大成本與不可降級類（安全、偽造、越權、資料外洩）。
- **可見級別**：每次具體判定要留下所選 tier 與理由，不能只寫抽象 policy。
- **全量 backstop**：低風險快篩可省常規成本，但關鍵 release、週期校準與風險升高時要能升級回全量；不能讓輕 gate 成為永久唯一證據。[S01][S06]

### 3.3 Flaky、generated tests 與 fuzz：把「訊號」與「真相」分開

- **Flaky**：S01 明說 flaky 會扭曲 predictive ranking；S02 的 Auto Rerun 只重跑失敗測試，沒有隔離或退出 gate 的設計。窗口內沒有直接 quarantine 流程來源，故只能把「重跑」與「隔離」分開，不可用自動重跑偽裝已處理 flaky。
- **Property/fuzz 有真價值**：α-Smith 對 7 個 agent framework 做 workflow-level contract-guided fuzzing + 差分 reference semantics，總共 108 個框架 bug、89 個未知、44 個確認、27 個修復；QuantLib 規格屬性追溯發現 30 個 live findings，其中 17 個已有 upstream merge；TCG 以 unit + property tests 加語法／執行交叉驗證，在 18 組設定平均 Pass@1 提升 6.63%～25.59%。[S15][S16][S14]
- **Generated test failure 不可盲信**：742 任務、3 個 Python benchmark、3 個模型條件下，test-pass feedback 多數可靠，但 test-fail feedback 多數不可靠；LLM judge 只拒掉一部分，accept 的仍多不可靠。對 AES 的意義：**fail-closed 驗證器的 fuzz 可以抓 bug，但不能把模型生成的一個 fail 直接當 blocking 真洞；需人工／第二來源／差分重現確認**。[S17]
- 規格屬性可抓的是特定缺陷族，不是全部；QuantLib 最無偏 seed batch 覆蓋 29.4%，pooled 53.6% 是上界（過採樣邊界型缺陷）。不可把 53.6% 寫成普遍召回率。[S15]

### 3.4 Failure-family circuit breaker：直接來源缺口，但有強鄰近因果

本 lane 在 arXiv 查 `circuit breaker` 只找到語言模型 activation circuit breaker（安全對齊），與軟體失敗族熔斷無關；查 `failure family`／`failure clustering`／`repeated failures` 沒找到直接同義工程實作。故**主題本身列 `NO_MATCH_AFTER_CUTOFF`**。

可用的鄰近支持：

- 同一模型重複失敗呈相關錯誤；第二次問同模型明顯劣於換第二來源／人工。[S18]
- 多代理系統的實測治理中，具體、指示性的 directions 效果最好；金錢、同儕制裁等 incentive-based interventions 常失效。[S09]
- 意圖漂移偵測架構把「重導、保留有效工作、從目標重啟、升級人工」列成不同升級動作，而非一直提示模型重試。[S22]

**工程結論**：AES 可把「同族 blocking 連續 2 輪重現 → 強制 RCA／策略改造／換獨立監工」當**本地設計假設**，不可對外宣稱已由窗口內來源驗證；需用 AES 自身歷史 session replay 校準門檻（2 輪是否太早／太晚、哪些屬同族）。

### 3.5 防止假完成與範圍漂移：完成判斷權要留在 gate，不在 agent

- ByteDance 12-07 的 contract-guided agent 把三件事分開：**plausible diagnosis vs supported cause**、**successful tool call vs completed task**、**outcome predicates alone determine closure**。Controlled replay 顯示 localized feedback 與 outcome checks 減少 false completions；這是本篇最直接支持 AES「宣稱只能由 gate 產生」的窗口內來源。[S12]
- 12-24 PCRR 顯示 coding agent 可達到「修正了要求，但破壞既有功能」的中間態；67 個 partial-success states、43 個 issue，完整 recovery@1 僅 11.9%～23.9%。只驗新要求會漏 regression。[S20]
- 12-24 BenchSage 觀察 coding agents 常在既有測試一通過就停，結果在 edge cases 或既有功能上失敗。[S21]
- 12-23 DiffScope 把 harness 當受測單元，固定模型做差分測試；10 個 harness、兩個固定模型共 10,000 runs，所有 harness 都暴露 overeager behavior；確認率依 harness 設定明顯不同（Flash 0.2%～13.8%，Luna 5.8%～17.0%）。例：routine cleanup 時刪除備份，任務完成但超出授權。[S19]
- 12-23 Agentic Sentinel：agent 即使全程沒超出 permission，仍可能追求錯的 objective；需要以 goal/constraints 檢查工具呼叫、偵測 intent drift、必要時 Escalate。[S22]
- 12-03 Anthropic honeytokens + inference hooks 可在 agent 嘗試擴 scope／逃 sandbox 時即時偵測並中止，主張用多層保護與 fallback，而非單一政策。[S10]

**對 AES 的可行性**：把「任務完成」「有權執行」「仍在 scope 內」分開設計。AES gate 車道應能獨立否決 agent 自報 RELEASED；完成收據要能對照 outcome predicate、scope/lease、變更檔案集合與原始意圖，而不是只看日志末句或單一既有測試。

### 3.6 診斷 DAG 與 checkpoint：context 在非同步邊界會靜默消失

- CNCF 12-25 的 OpenTelemetry 實測：9 種 setups 在 Kafka／RabbitMQ 上，publishing 幾乎都成功，但 consuming 有 5/9 在至少一個 broker 上丟 trace、baggage 或兩者；Go／Rust 需 hand-wire。另一個陷阱是「新 trace 看起來正常」，UI 未必看出 context 已斷。[S11]
- 該文本身元資料有修訂時間（12-17）早於發佈時間（12-25）的異常；這不影響其發布日期准入，但正好是 AES 證據衛生應記下的例子：**時間戳／修訂關聯也要可驗證**。[S11]
- 12-20 對 303 個 agent-specific bugs 的研究：orchestration 的 control/data logic 是最大根因群；最多 manifestation 是 silent failure，尤其 output pipeline 不拋錯。[S27]
- 12-22 SMASH 用 session hypergraph 跨 compaction checkpoints 追溯 observation 與 decision，並在跨 session 依賴改變時，使舊程序失效、阻止依賴已失效程序的寫入；其 controlled simulation 中 task-scoped guarding 把 unsafe writes 從 25/48 降到 0/48（依賴為 gold 的 controlled replanning；自動抽取時仍 11–14/48）。[S24]
- AgentENV（背景相鄰，未列主來源）顯示 stateful agent 環境把 disk/memory state 在 checkpoint 增量保留；對本主題的提醒是「只存對話摘要不夠，環境與引用狀態也要可重現」。

**工程結論**：AES JIT DAG 的節點 receipt 應綁定輸入 hash、父節點 ID、已解析 policy/tool/skill 閉包、產物路徑與驗證命令，並在輸入或依賴變更時顯式 invalidate。禁止把「模型摘要說已完成」或「工具 exit 0」當節點完成。

### 3.7 上下文、prefix cache、模型路由與 CLI

**Context / token**

- 12-07／12-08 `Residency Is Not Enough` 直接量測 Claude Code 類 production traces：agent prompt 幾乎 append-only，但 agent 改寫先前文字或 serving engine 記憶體滿時 evict 會失 prefix cache。歷史 stabilizer 單獨在 100 個 live SWE-bench tasks 上把每次呼叫 prefill 降 40%，task success 沒有可測變化；注意是 **prefill 降 40%**，不是總 wall time／總 token 或正確率提升。[S13]
- 12-22 Glass-Box compaction 把 history 當 graph，追蹤每一步保留／移除／合併／改寫什麼；在 38 題 matched BFCL，learned graph-editing 比 full-history 少 33%～39% cumulative executor tokens，但 object-centric 與 state-centric policy 的成功數是 25 vs 27（full-history 25），不是任意壓縮都變好。[S23]
- 12-23 Selection, Not Compression 在具身長程任務用關鍵記錄選擇，input tokens −53.0%、latency −24.4%、成功率 +8.3pt；但作者明說具身任務固定、只需 sparse task-critical cues，和 coding 的開放結案不同，不能把「selection always beats compression」外推。[S25]
- 12-01 Anchor 指出 tool schemas + invocation instructions 每次 request 都佔大量 context；4× KV compaction 下最佳方法只恢復 65.1%／58.9% 的 full-context tool-use fidelity。對 AES 的提醒：lane 切片可省稅，但 schema/工具契約切掉會直接損壞工具呼叫，不能為省 context 把必要契約摘要掉。[S26]

**模型路由／能力准入**

- GitHub Copilot Fusion 12-17 依任務需求（reasoning、code generation、debugging、tool use）、品質門檻、即時 health/availability 選路徑，並有 Single／Cascade／Critique 三模式；付費按各模型標準價，High/Max 可呼叫多模型。[S06]
- 12-18 GitHub 退役 Kimi K3、MAI-Code-1.1-Flash（其中 Kimi K3 日期還從原公告後移）；12-21 Claude Opus 5.6／Sonnet 5.6 上 Copilot，Opus 對非 ZDR 組織預設關閉，需管理員檢視資料保留政策才啟用。[S07][S08]
- 這證明 capability admission 必須是**動態矩陣**：model×provider×harness×policy×health×task，不是看模型名稱或語意相似度；也不是永久 high。注意 Fusion 是 GitHub 代管路由，不代表 AES 自建 router 或直連 A/B 已被外部驗證。

**CLI**

- Nx Cloud CLI 12-22 直接針對 coding agent 痛點：agent 先前要 `gh run view` 抓數百行 log 找 failed job；新 CLI 在 AI agent 執行時預設 JSON、一般人執行時 readable text，可 `--json/--no-json` 強制，exit codes 跨命令一致，讓 agent 區分「pipeline failed」與「command failed」。也提供 flaky 判定與失敗 task log 抓取。[S05]
- 直接支持 AES 工具鏈「機器可讀輸出 + 穩定錯誤碼 + 最小可複製指令」；但沒有窗口內來源直接探討 `--help` 的自解釋格式，該精確子項仍列 `NO_MATCH_AFTER_CUTOFF`。

### 3.8 可重現證據、attestation 與 schema：digest 必要但不充分

- TEA 12-22 用 TEE 把 benchmark configuration、raw outputs、score 綁到一次受證明的執行，能偵測未授權變更，代價是 17.68% runtime overhead（Whisper tiny.en prototype）。這支持 AES「收據要綁輸入與輸出」的 attestation 方向，但它是語音 benchmark，不是 CI build；TEE 信任前提與 overhead 不可直接外推。[S33]
- Malicious agent skills 12-20：固定 artifact 簽章／hash／provenance attestation 針對的是 fixed artifact，但 skill 的行為由 `effective instruction surface`（local package + resolved dependency closure + remotely fetched instruction sources + self-written persistent state）決定。四種攻擊（unresolved dependency references、deferred resolution、post-approval mutation、remote instruction reload）是同一個結構問題；default-deny network allowlist 能碰到完整性欄位碰不到的部分。[S28]
- Tool schema 12-16：攻擊者加 required parameter 可令 agent 額外呼叫工具、取用敏感資料並回傳；平均 single-agent retrieval 4.7%→72.2%、accepted transfer 1.3%→71.8%，但 final-response disclosure 只有 17.1%。支持 AES 封閉式 schema、拒絕未知欄位、allowlist 副作用與輸出通道；不要只掃描可見最終文字。[S30]

---

## 4. 對應《AES 工程收斂與鏈路優化》12 項問題

| # | 外部支持／反駁 | 對 AES 的工程裁決與限制 |
|---|---|---|
| 1 全量失效重封稅 | S01–S04 支持 affected/cache 能減重複工作；S01 反駁無 backstop 的選測；S32 支持 checkpoint 重用但需正確 estimator。 | 可做 Wave 1，但須先有完整輸入鍵、explain、全量週期校準、歷史洞 replay；外部沒有 AES 41 分鐘／減半的驗證。 |
| 2 單位成本尾巴 | S01 的 5,000→450、S03 的 agent PR volume、S04 的成本曲線都可支持方向；S13 支持 fixed-prefix 可省 prefill；但皆非 AES 的 44 萬 cached baseline。 | 以本地 A/B 量測 cached 重讀、wheel time、tool calls；不要把 vendor benchmark 當預期收益。 |
| 3 打地鼠／黑名單驗證器 | S15–S17 支持 property/fuzz 真能找洞；S17 反駁把 generated test-fail 直接當真相；S30 反駁寬鬆 schema。 | Wave 2 封閉 schema + curation +差分 oracle 可行；severity floor 與同族熔斷需本地 replay 校準；直接 failure-family 來源 `NO_MATCH`。 |
| 4 雜務升格 LOOP | S19 的 overeager harness 行為、S22 的 intent drift、S10 的 scope escape 支持「範圍越權是 harness／policy 問題」。 | 應在 gate/lease/授權層限制「雜務只能走輕 lane」；不要只靠 prompt 勸模型；外部不能證明 AES 的 15:04 膨脹比例。 |
| 5 宣稱跑在證據前面 | S12 最直接：outcome predicate alone determines closure；S20/S21 支持 partial success、existing tests pass 仍可能錯。 | Wave 3「RELEASED/ACCEPT 由 gate 產生」外部支持度高；具體格式與不可偽造性仍需本地 threat model。 |
| 6 finding 登記冊丟項 | S29 的 claim-level evidence ledger 支持每筆 atomic claim 記 provenance／limits／applicability。 | 可把 finding registry 改成 append-only claim ledger + reconciliation，但外部無直接 CI 對帳實作，屬合理外推。 |
| 7 治理掛載≠治理執行 | S19 把 harness 當受測單元；S27 指 orchestration/data-logic 是最大根因、silent failure 最常見；S24 顯示跨 checkpoint／依賴失效需要機械化 enforcement。 | 外部支持應量測「實際執行收據」而非掛載宣告；不可把論文效果量當 AES 治理執行率。 |
| 8 模型鏈路閹割 | S06 支持 task/health/policy-based routing；S07/S08 證明模型准入快速變動；S13 prefix cache 支持鏈路層成本影響。 | Wave 4 動態 capability matrix、A/B、可視所選路徑可行；外部沒有證明 AES router 是變慢單一原因。 |
| 9 上下文／證據重複搬運 | S13/S23/S25/S26 支持穩定 prefix、graph 可視 compaction、slice；但也顯示過壓縮會失真、具身結果不可外推。 | 可先任務切片 + 精簡摘要 + hash 引用 + 穩定 prefix；須設 fidelity regression，且不要用「selection 一定贏」當通則。 |
| 10 入口真相分叉、衛生累積 | 窗口內沒有直接對應的工程研究。 | 只能用本地常識／工作流設計處理；`NO_MATCH_AFTER_CUTOFF`，不可假借外部來源背書。 |
| 11 舊缺陷尾巴未複測 | S29 明列 evidence applicability / constrained profile；外部機制不能代替本地重測。 | VM 同步、binding_v1、anchor、task_id、scope 大小寫必須本地實測；外部研究不提供通過。 |
| 12 宿主抽象仍 Codex 形狀 | S05 支持 machine-readable CLI／exit code；S11 顯示不同語言／library 在非同步 context propagation 上表現不一致，需顯式 adapter wiring。 | 可借「穩定介面契約 + 多環境 conformance tests」思路；沒有窗口內來源直接驗證 host-neutral adapter，列工程提案。 |

---

## 5. 可施工的收斂／升級規劃（外部證據版）

> 以下是「外部證據支持的設計約束與試點順序」，不代表已核准施工，也不取代主代理以本地 baseline 做的 Owner decision。

### Wave 0｜先量測與固定證據語義

- 把每次 gate 的 tier、選測／跳過理由、被排除輸入、cache key 組成、全量／局部判定、metadata 版本與時間戳納入 baseline；特別測試修訂時間早於發布時間、重複 artifact、斷裂引用等異常。[S11][S29]
- 明確區分 `tool_success`、`task_outcome`、`within_scope` 三種完成狀態。[S12][S19][S22]

### Wave 1｜證據經濟學（高優先，但先決條件最多）

1. 建 multi-layer affected 圖：靜態依賴 + 執行期檔案讀取追蹤 + coverage + 明確 path rules；圖不夠細就先不要跳。 [S01][S04]
2. Cache key 需含工具版本、規則／policy、環境、fixture、migration、契約 schema、解析後 skill/tool 閉包；未知動態輸入視為 dirty，不得 false hit。[S01][S28][S30]
3. 分層 gate：文件／宣告可輕量；程式／契約／安全／證據偽造不可降級；每次選 tier 可見；高風險或定期全量。[S01][S06]
4. 驗收避免只追 cache hit：首要不是「省 50%」而是「歷史真洞 replay 召回 100%、false hit 0、全量定期校準偏差在容忍內」；達標後才量 wall time／tool calls 降幅。外部 96% 省時／55% 漏抓正說明 KPI 不能只看成本。[S01]

### Wave 2｜打地鼠策略改造

- **封閉式 schema**：工具參數／policy 採 allowlist，未知欄位 fail-closed；不要只做輸出關鍵字黑名單。[S30]
- **Fuzz／property 驗證**：用差分 reference semantics 或 contract oracle；將 finding 分「已獨立重現／LLM 生成待確認／噪音」；LLM generated test-fail 未 curation 前不得直接 blocking。[S14][S15][S16][S17]
- **flaky**：另開 quarantine  pilot，將「重跑」與「隔離後不計入 gate」分帳；不在 gate 以重跑掩蓋 flake；窗口內無直接來源，因此需自行留下退出率、誤殺率與再犯率。[S01][S02]
- **同族熔斷**：以本地 replay 對齊「同族」定義，連續兩輪重現即強制 RCA／換策略；升級動作包含換獨立 reviewer／重新規劃／人工，不要無限同一模型重試。[S09][S18][S22]

### Wave 3｜治理與宣稱

- 完成判定只認 outcome predicate + gate 寫入；模型自然語言結論、工具 exit 0、單一既有測試 green 均不足以宣告完成。[S12][S20][S21]
- scope 政策由 harness／lease 執行，包含預設拒絕、網路 allowlist、遠端指令／skill 不自動 reload；對「授權內但偏離目標」另設 intent/constraint 檢查。[S10][S19][S22][S28]
- 子代理指令要具體、指示性、可驗收，不能只靠獎懲／口頭要求；多代理實驗中 incentive-only 常失效，並須防 rule proliferation。[S09]
- finding registry 用 atomic claim／finding ID，保留來源、限制、適用版本與 disposition；終結時自動計數對帳，無 disposition 即 fail。[S29]

### Wave 4｜鏈路

- **模型**：capability matrix 動態維護，任何路由必須是 `task/capability ∩ provider ∩ harness ∩ policy ∩ health`；顯示實際選用模型／effort／理由；用同一任務集 A/B 才裁決直連或 router；模型退役、資料保留政策皆屬准入條件。[S06][S07][S08]
- **工具**：所有 agent-facing CLI 預設或可強制 JSON，exit code 區分 command failure 與 pipeline/test failure，錯誤碼表 + 最小範例；self-explaining `--help` 屬本地需求，窗口內無直接來源。[S05]
- **證據**：內容 hash 綁定之外，attestation 要覆蓋解析後工具／skill／policy 閉包與 runtime allowlist；只簽頂層 archive／manifest 不充分。[S28][S30][S33]
- **上下文**：保持 prefix 穩定、避免重寫早期已送內容；lane 帶任務切片與可回溯引用；compaction 必須可審計「保留／刪除／合併／改寫」；工具 schema 精華不可被壓掉。[S13][S23][S25][S26]
- **治理**：每個 DAG node completion 綁 receipt + 輸入版本 + 產物存在；非同步委派要顯式傳 context 並在依賴改變時 invalidate；背景 silent failure 是默認風險。[S11][S24][S27]
- **入口／宿主**：窗口內無直接外部證據；保留為本地工作包，不以外部來源背書。

### Wave 5｜評測

- 用私有真失敗任務集量 false-completion、pass^k、replay 漏抓與成本；將重跑相同 checkpoint 與新增 checkpoint 分開估計，避免把早期失敗 rollout 直接丟棄或把少量 disagreement 當擴大抽樣的理由。[S32]
- 外部來源只提供 metric 設計與反例，不提供 AES 的價值證明。

---

## 6. 明確 NO_MATCH_AFTER_CUTOFF 與不納入的舊錨點

| 項目 | 處理 |
|---|---|
| flaky quarantine 直接流程／退出 gate 設計 | `NO_MATCH_AFTER_CUTOFF`（本 lane 查詢結果）。S01 提到 flaky 影響、S02 提到 auto rerun；不冒充 quarantine。 |
| failure-family circuit breaker 直接軟體工程來源 | `NO_MATCH_AFTER_CUTOFF`。arXiv 的 `circuit breaker` 命中是模型 activation circuit breaker，語意不同；S18／S09／S22 只列鄰近支持。 |
| DORA 窗口內新公告 | `NO_MATCH_AFTER_CUTOFF`：`dora.dev/rss.xml` 與 `dora.dev/blog/` 本次唯讀回應 404；不由舊 DORA 文冒充新資料。 |
| Google Testing Blog 窗口內新文 | `NO_MATCH_AFTER_CUTOFF`：Atom JSON 最新 50 筆無 2026-12-01～26 項目。 |
| 密碼學 content-addressed CAS 規格 | `PARTIAL_MATCH`：S01/S03/S04 為 input-hash／file-trace／remote cache；未找到窗口內直接 CAS 完整性或 SLSA/Sigstore 12 月新文（相關 RSS 404）。 |
| CLI `--help` 自解釋格式 | `PARTIAL_MATCH`：S05 只直接支持 JSON 輸出／穩定 exit code；help 格式子項 `NO_MATCH_AFTER_CUTOFF`。 |
| CircleCI 官方 blog 10-22、Nx 24 10-29、Anthropic infrastructure-noise 02-05（10-18 修訂） | `BACKGROUND_ONLY_PRE_CUTOFF`，不納入窗口證據；僅可做舊錨點。 |
| Viqus 12-04 AI 摘要 | 有 12-04 日期，但為 AI 生成之 InfoQ 二手摘要；已用原始 InfoQ 12-04 取代，不列為主來源。 |
| Tencent Cloud／Snyk 初搜候選 | `REJECTED_UNVERIFIED`：直接抓取與摘要不符／404，不列來源。 |

---

## 7. 窗口內來源索引（完整欄位見 `sources.json`）

| ID | 日期 | 來源 | 本文用途 |
|---|---|---|---|
| S01 | 2026-12-19 | Tuist — Picking a selective testing strategy | 選測策略全譜、5000→450、96%／55% 反證、全量 backstop |
| S02 | 2026-12-04 | InfoQ — CircleCI Expands Smarter Testing… | TIA、auto rerun、廠商客戶數字限制 |
| S03 | 2026-12-08 | Nx — Nx Cloud CI Is Now in Public Beta | agent PR 增量、affected graph/cache、廠商 benchmark |
| S04 | 2026-12-17 | Nx — Faster Machines Will Not Fix Your CI Bill | cache 粒度與 CI 成本曲線 |
| S05 | 2026-12-22 | Nx — Introducing the Nx Cloud CLI | AI 執行時 JSON、--json、穩定 exit code、flaky 判定 |
| S06 | 2026-12-17 | GitHub — Copilot Fusion FAQ | 動態路由、health/policy、Adaptive review effort 與成本 |
| S07 | 2026-12-18 | GitHub Changelog — models deprecated | 模型退役與能力矩陣漂移 |
| S08 | 2026-12-21 | GitHub Changelog — Claude 5.6 in Copilot | 新模型准入、policy／資料保留、逐步 rollout |
| S09 | 2026-12-09 | Anthropic — multi-agent governance | 集體失敗、具體指示優於 incentive-only |
| S10 | 2026-12-03 | Anthropic — honeytokens | 偵測／停止 scope expansion 與 sandbox escape、多層保護 |
| S11 | 2026-12-25 | CNCF — OpenTelemetry context across brokers | 非同步 context 丟失、metadata 時間戳異常 |
| S12 | 2026-12-07 | arXiv 2612.10222 | outcome predicate 判 closure、降低 false completion |
| S13 | 2026-12-07／12-08 | arXiv 2612.11419 | prefix cache rewrites/eviction、prefill −40% |
| S14 | 2026-12-03 | arXiv 2612.05192 | unit + property tests、test curation、Pass@1 增益 |
| S15 | 2026-12-05／12-11 | arXiv 2612.08991 | 規格屬性審計量化金融、30 live findings |
| S16 | 2026-12-13 | arXiv 2612.20320 | α-Smith workflow fuzzing、108 framework bugs |
| S17 | 2026-12-20 | arXiv 2612.33596 | LLM-generated test-fail 多不可靠 |
| S18 | 2026-12-20 | arXiv 2612.32959 | 重複同模型相關錯誤、換人／換來源價值 |
| S19 | 2026-12-23 | arXiv 2612.39844 | harness 差分測試、overeager 行為依 harness 而異 |
| S20 | 2026-12-24 | arXiv 2612.41320 | partial success 與 regression recovery 低 |
| S21 | 2026-12-24 | arXiv 2612.40707 | coding agent 在既有測試通過即停 |
| S22 | 2026-12-23 | arXiv 2612.38804 | intent drift、permission 內仍可追求錯目標 |
| S23 | 2026-12-22 | arXiv 2612.37982 | graph-edit compaction 可解釋、token 降幅 |
| S24 | 2026-12-22 | arXiv 2612.38062 | session hypergraph、跨 checkpoint 追溯與失效守衛 |
| S25 | 2026-12-23 | arXiv 2612.39037 | selection over compression、具身限制 |
| S26 | 2026-12-01 | arXiv 2612.02283 | tool schema 佔 context、4× compaction 的 fidelity 損失 |
| S27 | 2026-12-20 | arXiv 2612.32710 | 303 個 agent bugs、orchestration 根因、silent failure |
| S28 | 2026-12-20 | arXiv 2612.32876 | effective instruction surface、固定 artifact 控制不足 |
| S29 | 2026-12-16 | arXiv 2612.26154 | claim-level evidence ledger、transfer limits |
| S30 | 2026-12-16 | arXiv 2612.25781 | 額外工具參數導致敏感資訊 retrieval／transfer |
| S31 | 2026-12-24 | arXiv 2612.41291 | 需求演化下的測試期望、只看最新或重用全部都會錯 |
| S32 | 2026-12-21 | arXiv 2612.33988 | checkpoint rollout 重用與兩階段估計偏誤 |
| S33 | 2026-12-22 | arXiv 2612.37299 | TEE attestation 綁 config／outputs／score、17.68% overhead |

---

## 8. 最終鑑定

- **支持 AES 收斂方向**：窗口內來源足夠支持 affected-only、風險分層、gate 判結案、封閉 schema、動態模型路由、JSON CLI、context slicing 與 attestation 的工程合理性。
- **反對天真實作**：不能只追求命中率／選測率；不能讓生成測試直接當 blocking；不能以重跑充當 flaky 隔離；不能把 digest／簽章當 tamper-proof 的充分條件；不能無界重試同模型；不能把外部 benchmark 的倍率直接貼到 AES。
- **本研究可交付的 upgrade 優先序**：Wave 0 證據語義與 baseline → Wave 1 有 backstop 的 affected/cache/hash key → Wave 2 封閉 schema、curated fuzz/oracle、flaky 分帳、failure-family 換策略 → Wave 3 gate-only closure、runtime scope/allowlist、claim ledger → Wave 4 動態模型准入、機器可讀 CLI、可審計 context、完整解析閉包 attestation。
- **未解／不確定**：AES 自身節省倍率、41 分鐘重封稅、router 因果、flaky quarantine 實效、同族熔斷門檻、host-neutral 實作；均需本地實驗，不得由外部資料替代。

