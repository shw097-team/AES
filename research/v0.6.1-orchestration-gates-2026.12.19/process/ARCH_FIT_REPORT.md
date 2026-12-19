# CKRS v0.6 架構貼合裁決：薄接縫重構，不重作 Native

## Summary｜結論

**裁決：不進行深度架構重寫；進行一次有界的「控制面接縫重構」。** CKRS 的既有本體是 Native-first 的單一 Plugin／Runtime 組合層，負責研究紀律、證據、JIT 缺口收斂與交付閘門，不是第二個 Agent OS、scheduler、planner 或子代理執行器。v0.6 的失誤不是核心架構選錯，而是新加的 orchestration 契約放錯入口、沒有在 dispatch 層強制，導致 0/6 CKRS cells 真正呼叫 Native Goal／Plan／spawn；因此該次 A/B 測到的是「Native 對部分 CKRS 檢索輔助」，不是「Native 對 Native+CKRS」。

要把「1+1>2」變成可實證的產品性質，正確施工是保留 Native 執行面，僅在四個接縫補強：**入口契約一致化、dispatch 生命週期閘門、宿主能力探針與 receipt 綁定、工具預算硬閘門**；另把評測 harness 的 treatment gate 與盲化審計改成 fail-closed。JIT 核心、證據軸、QMD／解析器、manifest 與單一 canonical writer 不重寫。

## 1. Original Intent｜原始意圖

原始意圖明定 Native Codex 是唯一通用 Agent 宿主，成熟工具是可組合專業能力，CKRS 是獨立產品，且不在 Runtime 依賴 PA-ASES（`MASTER-BLUEPRINT.md:7`）。其優先序是 **Native-first、Reuse-first、完整能力先行、重型工具可用、避免純 Router**（`MASTER-BLUEPRINT.md:110`）。非目標明列不建新的全域 Agent OS／Runtime、Provider registry engine、scheduler、第二 Tracker、第二 RAG 平台或第二 Compiler（`MASTER-BLUEPRINT.md:175`）。

這表示原始設計從來不是要 CKRS 取代 Codex 的 Goal、Plan、subagent 或工具迴圈；CKRS 的價值是補上研究任務所需的來源授權、證據定位、反證、成本與交付治理。

## 2. Design Intent｜設計原意

設計把 Native Subagents／Research Workflow 定義為「繼承舊 Swarm／Lane／R0–R8 的能力目標，不繼承固定生命周期與 dispatcher」（`MASTER-BLUEPRINT.md:189`）；工作流是 **Native composition，不是永久狀態機**（`MASTER-BLUEPRINT.md:339`）。REQ-CKRS-02 要求優先現有 Codex Runtime、Skills／MCP／Plugins，能力先行，只補必要接縫，不設第二通用 Runtime／scheduler／router／knowledge platform（`MASTER-BLUEPRINT.md:444`）。PACK03 的組件表也把 Native Codex 列為唯一通用 Agent 宿主，Parser、QMD、Docling、RAGFlow、specialists 各自是被組合的能力，而非 CKRS 自建執行引擎（`packs/03-architecture-contracts.md:5`）。

**與最新需求的張力：** 原設計同時寫「多子代理預設開、簡單單線合法」（`MASTER-BLUEPRINT.md:350`；REQ-CKRS-15 見 `MASTER-BLUEPRINT.md:678`），而 v0.6 契約要求每個 research mode 都要 Native Goal、ExecPlan 與至少 2 條唯讀 lane（`V0.6-CANDIDATE.md:15`）。兩者只有在清楚切分責任時相容：**研究任務**必須走 Native Goal／ExecPlan／2–4 唯讀 lanes；**非研究的原子檢索**（例如單一授權檔案的精確查詢）標為 `NON_RESEARCH_ATOMIC`，不得冒充完整研究，也不應付費 spawn lane。若把原子查詢也硬套完整研究契約，成本會先超過 1+1>2 的門檻，並違反「簡單任務只用必要步驟」。

## 3. Functions｜功能責任分層與所需接縫

### 3.1 應保留的責任分層

| 平面 | 持有者 | 不可搬到 CKRS 的責任 |
|---|---|---|
| 執行平面 | Native Codex | Goal 終止條件、Plan 狀態、subagent 排程／上下文隔離、工具呼叫、權限與取消 |
| 研究治理平面 | CKRS Plugin | 三入口路由契約、Brief／OutcomeContract、JIT 研究缺口迴圈、來源與證據軸、唯讀 lane 邊界、預算、manifest／closeout |
| 評測平面 | Harness + 盲評者 | 能力探針、工具事件 treatment 檢查、盲化清單、task-level 統計與成本分布 |

### 3.2 必須修補的四個接縫

1. **唯一契約藏在 `research` body。** mandatory 區塊只在 `plugin-dist/ckrs/skills/research/SKILL.md:12`；`knowledge-search` 的入口說明只教 resolution、授權路徑與檢索，沒有 orchestration gate（`plugin-dist/ckrs/skills/knowledge-search/SKILL.md:8`）；`technical-investigation` 同樣沒有（`plugin-dist/ckrs/skills/technical-investigation/SKILL.md:8`）。這與 R1 的 5/6 未讀 `research/SKILL.md`、6/6 未載入 mandatory body 相符。修補是「三份 SKILL 共用同一個 compact guard 區塊＋frontmatter 描述明示」，不是重寫 Skill 系統。
2. **Runtime 沒有 deny-by-default 的入口閘門。** `cli.py` 解出 command 後直接呼叫 handler，沒有 bootstrap／activation 前置檢查；`research-bootstrap` 只寫 receipt 並回 `host_capability=HOST_RECEIPT_REQUIRED`，不是實際探測（`plugin-dist/ckrs/scripts/ckrs_runtime/orchestration.py:148`）。修補是在既有 dispatcher 加 `run-dir` 綁定的 `research-gate`；研究命令在 `ACTIVE` 前拒跑，lane actor 禁寫 canonical／final artifact，Main 仍是唯一 canonical writer。
3. **預算仍是 advisory。** Budget profile 自述 `ADVISORY_UNLESS_HOST_BUDGET_LEDGER_ENFORCED`（`plugin-dist/ckrs/scripts/ckrs_runtime/brief.py:449`），現有 `BudgetLedger` 雖有超額拒絕能力，但 search／engineering-research 未接入。修補是以既有 `core.py` ledger 樣式加輕量 `tool-budget.json` 與原子扣款，只記 runtime 真正觀測到的 query／gated CLI call，不偽造 token 或 wall telemetry；profile 初始值在 E0 校準後凍結，soft 回 `SEARCH_BUDGET_SOFT_LIMIT`，hard 回 `SEARCH_BUDGET_EXHAUSTED`，不得靜默降級 PASS。
4. **設計已明示不做第二 Runtime。** v0.6 自己寫明「without adding a second runtime」（`openspec/changes/native-orchestration-v060/proposal.md:26`）。現有 Runtime 僅 11 個 Python 模組、4,980 行，JIT／evidence／manifest／audit 已 modular；並無高耦合到必須重建的證據。真正缺口是控制面在入口沒有執行，而非資料面或演算法架構失效。

### 3.3 對「深度重構 vs 貼合式優化」的高信心裁決

- **否決深度重構：** 重寫或另建 orchestrator 會把 Native 已有的 Goal／Plan／subagent 再做一次，直接違反 Native-first、Reuse-first 與非目標清單，並增加第二狀態源、雙重 cancellation、重複預算與版本漂移。
- **採用貼合式薄接縫重構：** 變更集中在入口 Skills、`cli.py` dispatch 中介層、`orchestration.py` gate／probe、`core.py` 輕量 ledger，加上 harness 評測閘門。這是控制面契約的結構性修正，不是表面修補；但不動 JIT O0–O8 核心、證據引擎、檢索適配器與交付 manifest。
- **1+1>2 的必要條件：** Native 提供平行研究與上下文隔離，CKRS 提供來源覆蓋、反證、證據軸、JIT 缺口收斂與預算／交付閘門；兩者責任不重疊，且 CKRS 必須在實際 rollout 中可觀測地被啟動。現有 R1 的 0/6 原生 orchestration 呼叫證明加法尚未發生，故「1+1>2 已失敗」的推論不成立；「已證成功」同樣不成立。可高信心裁決的是架構選型與失效層級，不是未執行的效果。

## 4. Evidence｜本地證據與交叉比對

- R1 結果：12/12 cells 有效、CKRS 6/6 CLI 有呼叫，但 CKRS 6 格 orchestration 工具呼叫皆為 0；5/6 未讀 `research/SKILL.md`，6/6 未讀 mandatory 區塊；`search-batch` 僅 2/6 有使用。與上面三個 Skill 的可見契約完全一致。
- R1 品質：兩位裁判合併分齡 CKRS 376 vs Native 375；J1 為 31.333 對 31.333；J2 為 31.333 對 31.167。偏好票 Native 6／CKRS 4／tie 2，但 7/12 judge×task 為 tie 或同分、5/10 非 tie 偏好是在雙方 32–32 下選出；17/24 judge×case 為滿分 32/32，179/192 維度分數為 4。分差僅 0.0833/32（0.26%），屬天花板且不具方向性結論。
- 盲化：5/6 CKRS judge inputs 殘留 `.ckrs*` 產物，Native 0/6；故只能稱部分遮罩敏感度結果，不是嚴格雙盲。此缺陷不改變 `QUALITY_NOT_PROVEN`，但禁止把偏好票當成 Native 優於 CKRS 的證據。
- 成本：pooled wall 1.2782×、elapsed 1.2771×、main tokens 2.7596×、aggregate tokens 2.8280×；分題 token 比 S3-07 達 13.0328×、S3-02 為 0.196×。這與 advisory 預算及缺少跨 call 硬上限一致。成本尾部是產品控制面缺陷的次級症狀，不能靠重寫檢索核心解決。

## 5. Limitations｜限制與未證邊界

- 本追加研究以本地原意藍圖、v0.6 設計與凍結 R1 資料為授權來源；不做新的 Native A/B，也不宣稱已證品質增益。
- `codex exec` rollout 可證實的是「實際 orchestration 呼叫為 0」；宿主在該 runner 中究竟未暴露工具或已暴露但模型未選用，rollout 本身不提供 router 內部決策，列為 `UNVERIFIED_HOST_EXPOSURE`。因此 v0.6.1 上線前必須先跑 host capability probe；缺能力時回 `BLOCKED_HOST_CAPABILITY`，不得再花整批 A/B 製造不可解釋結果。
- CKRS 的 report-audit 是確定性結構／定位啟發式，不等於語意真值或完整閱讀證明；本結論另以原始 R1 cell 與裁判 JSON 交叉核對。
- **施工觸發線：** 只有在 Codex 宿主不提供可依賴的 Goal／Plan／subagent 工具與事件，且 Owner 明確改變產品定位時，才重新評估是否自建 orchestration；現階段證據不支持此路線。否則依「入口守衛→dispatch gate→能力探針→預算硬限→harness treatment／盲化→E0 微試→E1 held-out」順序落地，任何一跳未通過即停在對應 `BLOCKED_*`／`INVALID_*`，不得改寫現有 R1 證據或把候選版升格。
