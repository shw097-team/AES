# CKRS 0.3.0 完整升級修補方案

> 日期：2026-12-18（Asia/Taipei）  
> 對象：`<CKRS_WORKSPACE>` 現版 CKRS **v0.3.0**（`product/CKRS-c01`）  
> 方法：CKRS 0.3.0 `brief`／`search`／版本讀回＋現版原始碼與評測證據唯讀審查＋2026-12-18 網路資料交叉比對。  
> 邊界：本方案只是**升級修補提案**；不修改現版產品、不改 `v0.3.0` tag／Release、不改凍結的 v2 證據、不變更 License。所有 runtime／發布宣稱均為設計目標，不是已通過驗收。

---

## 0. 執行裁決

### 0.1 總裁決

**CKRS v0.3.0 的核心方向正確，不應該重做；下一版應從「有 citation／ledger 的研究插件」升級為「證據治理自適應研究系統」。**

建議版本：**v0.4.0 — Evidence-Governed Adaptive Research**。  
必要時先出 **v0.3.1 安全性／相容性修補**，把 Windows 搜尋、budget schema 與誤導性狀態標籤先修正，再進 v0.4.0。

### 0.2 四項主裁決

| 編號 | 裁決 | 證據 |
|---|---|---|
| V1 | **CKRS 的真實強項是 provenance／evidence locator，不是全面正確性優勢。** | Office A/B：證據定位 3.96 vs 2.42，但 correctness、completeness、uncertainty 同為 4.00；CKRS 並無正確性增益，成本 group mean tokens 2.56×、wall 1.78×，最大 token 7.13×。 |
| V2 | **v0.3.0 在「模糊長篇研究」仍可能過早收斂成薄報告。** | SBB A/B：同模型，CKRS 11.5 分／1 檔；NATIVE 32.4 分／8 檔。兩盲評皆判 NATIVE 較完整，主要缺口是前史／後期演進／治理張力／逐條證據帳本。 |
| V3 | **v0.3.0 原始碼仍有三個可重現的工程缺陷。** | `knowledge-search/ckrs_module.py:161–166` 固定 200 檔 argv chunk；`brief.py:85–98,143–155` 靜態 budget 與弱 completion criteria；`ckrs_module.py:522–539` 固定 `LIMITED`。 |
| V4 | **下一個關鍵不是「再加 prompt」，而是把研究模式、覆蓋義務、成本上限與交付 manifest 變成機器可檢查契約。** | Formal Evaluation v2 已證明固定規則能提升，但 cost／judge／長篇完整性仍需 v3 分開驗證；不能靠改 prompt 無上限重跑。 |

### 0.3 不重複造輪原則

保留並重用 CKRS 已有的 `ripgrep`、QMD、成熟 parser、native subagent、RCA、evidence ledger、U1 web 與 budget 概念；**不新增一套 research OS、vector DB、observability 平台或 judge 平台**。只補：

1. 小範圍 CLI 契約修補；
2. 研究 skill 的模式／交付規範；
3. 一套 machine-readable evidence manifest／claim graph；
4. 標準化 telemetry 輸出（可由外部工具消費）。

---

## 1. 現版基線與證據盤點

### 1.1 版本、工作區狀態與已凍結證據

- 正式發布：v0.3.0，`main` commit `03642c3557d071148fef7626def52ec7bc1310fe`，tag `v0.3.0`；正式評測 v2 = `UPGRADE_EFFECTIVE`。
- `product/CKRS-c01` 目前實際 checkout 在 `research/office-ab-eval-2026.12.18`（HEAD `5466e29`），比 `main` 多 416 檔／148,695 行辦公室 A/B 研究證據；須在下次產品修改前併回或切回 `main`／新 worktree，避免把研究證據混入產品 release。
- `research/evidence-v2-2026.12.18/` 是已發布凍結證據：**不可改 target、judge、分數或覆寫原檔**。下一版必須建立新的 pre-registration 與新 evidence package。
- License 仍 Pending／All rights reserved；本方案不改 License 決策。

### 1.2 三組現有實證的交叉判讀

| 證據來源 | 任務型態 | 結果 | 對升級方案的意義 |
|---|---|---|---|
| **Formal Evaluation v2** | 48 RFC／技術規範題 × 2 repeats × 3 arms；common 3-judge | v0.3.0 相對 current-0.2.2：correctness +0.0326、breadth +0.0424、depth +0.0426、overall +0.0425、usability +0.0500；task-level cost mean 1.08×、p90 1.67×、max 1.79× | 規範掃描、clause closure、citation binding 是有效改進；但此套件偏 RFC 結構，不能代表模糊探索型研究。 |
| **Office Brief-prompt A/B** | 6 題 × 2 arms × 2 repeats，辦公多文件定位 | CKRS 證據定位 3.96 vs 2.42；correctness／completeness 同 4.00；token 群均 2.56×、wall 1.78×、工具呼叫 2.55× | CKRS 應專注放大 locator／auditability；不應為簡單查詢濫用完整工具鏈，需 quick／lean 模式。 |
| **SBB Long-form A/B** | 同一長篇歷史設計研究，CKRS vs NATIVE | 兩盲評均選 NATIVE 較完整；CKRS 核心事實正確、精煉，但缺 DOC-20/21 前史、0904 吸收、PD/MVP 演進、治理張力、106 條證據帳本 | 模糊題需 exhaustive mode、來源廣度／時間軸義務、subagent lanes、package manifest 與 reverse audit。 |

### 1.3 2026-12-18 同日相關評測的限制

- `work/convergence-research-2026.12.18/ENGINEERING_CONVERGENCE_REPORT.md` 指出舊 v1 評測曾有 judge 波動（單 judge hit rate 0.938–0.990）與 96-run extreme-value cost gate 問題；後續 v2 已用共同 3-judge＋dev split＋凍結 target 修正。
- 新升級不得重啟「改一句 prompt → 全量重跑 → 換 judge」的舊迴圈；必須以 v3 獨立方法、先 dev split、再單次正式矩陣。
- Office A/B 是 6 題小樣本、合成語料、單模型，不能外推全產品；SBB A/B 是 n=1 對照。本方案把三者當「互補風險訊號」，不是統計定論。

---

## 2. 現版 0.3.0 原始碼已確認的缺陷與張力

### 2.1 P0 真實缺陷：Windows 全根目錄 `search` 命令列爆長

- 位置：`plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py:161–170`。
- 現行：每批固定 200 個 path 直接展開成 `rg` argv；2,182 份長路徑觸發 `[WinError 206]`。
- 影響：全目錄搜尋降級為人工挑核心檔；直接導致 SBB 樣本證據廣度縮小。
- 修補：改用 manifest／stdin 路徑清單（例如 `rg --files-from <manifest>`；需依 ripgrep 實測版本確認）或依總 UTF-8 長度自適應切批；加 Windows 長路徑、空白、CJK、UNC／junction 拒絕測試。

### 2.2 P0 契約不一致：`brief` 的 budget 欄位不是強制上限

- 位置：`scripts/ckrs_runtime/brief.py:85–98,143–155`、`builtin.py:180–208`。
- 現行：`_budget_categories` 只讀 `BUDGET_KEYS=("wall","token","cost","retry","subagent","experiment")`；未知 key（如 `time_seconds`／`sources`）默默忽略；`used=0` 是靜態值，`brief` 不建立 `BudgetLedger`，不 charge、不 enforce。
- 影響：使用者以為有上限，實際上沒有；Agent 也可能被 `used=0`／預設 token 100k 誤導。
- 修補：未知 budget key fail-closed 或明確 alias deprecation；`brief` 區分 `budget_projection`／`budget_enforcement=ADVISORY|HOST_ENFORCED`；需要強制時才建立持久化 `BudgetLedger`，並輸出 `enforced_by`、`remaining`、`stop_rule`。

### 2.3 P1 標籤問題：C02 search 固定 `status="LIMITED"`

- 位置：`knowledge-search/ckrs_module.py:522–539`。
- 現行：即使全部命中成功也固定 `LIMITED`；容易讓 Agent 誤以為結果受時間／預算限制，並降低後續研究抱負。
- 修補：拆成 `operation_status`（`SUCCESS/PARTIAL/ERROR`）、`retrieval_mode`（`exact_lexical/QMD_HYBRID/FALLBACK`）、`scope_coverage`、`mode_limitations`；為兼容保留 `legacy_status` 一段時間。

### 2.4 P1 行為錨定：`least-friction` 與弱 completion criteria

- 位置：`skills/research/SKILL.md:23–26` 寫 `Choose the least-friction admitted method`；`:147–155`（程式端 `brief.py:147–155`）只要求 report／evidence／counterevidence／limitations，未要求 exhaustive evidence package。
- 影響：模糊任務傾向選單檔薄報告；subagent 只被說成「complex work use ...」但未強制，亦無最低來源數／時間軸涵蓋檢查。
- 修補：改為 `Choose the least-cost method that still satisfies the selected research mode's mandatory coverage and deliverable manifest`；新增 quick／standard／exhaustive／audit 四模式及 hard closure。

### 2.5 P1 輸出肥大與 context 長尾成本

- `QueryLedger` 把全部 findings＋800 字 excerpt 塞進單一 JSON（SBB 三個查詢 ledgers 合計可達數百 KB 至 MB）；Office A/B 顯示 CKRS token 可達 Native 7.13×。
- 修補：`--summary-first`（預設）、`--max-findings`、`--spill-full-findings`；同一 source family 去重；把 full snippets 放 artifact，ledger 只留 top hits／refs。研究 skill 禁止為查 CLI 欄位反覆整檔讀 plugin source。

### 2.6 P1 工作區狀態漂移

- `ACTIVE-CKRS-AMBP.json` 指向 current release `main 03642c3`，但 `product/CKRS-c01` 目前 HEAD 是 `research/office-ab-eval-2026.12.18` `5466e29`。產品碼本身無 diff，但 checkout 非 release 分支；新升級應建新 worktree／branch，並在 preflight assert release branch／hash。

---

## 3. 2026-12-01 後外部資料的共同工程訊號

> 搜索說明：以 2026-12-18 現況檢索「2026 年 12 月／近期 agent research」；結果中有明確 2026-12 頁面，也有 2026-10／11 或未標日期但被搜尋收錄的資料。**未公開日期者不冒稱 12 月 1 日後一手來源**；以下只作趨勢交叉，不作規範性外部 VERIFIED 依賴。

| 來源類別 | 代表結果 | 對 CKRS 升級的含義 |
|---|---|---|
| Agent skills／tooling 實務 | Anthropic Agent Skills、OpenAI skills docs、GitHub awesome-copilot、SkillOpt（Microsoft/community）、Microsoft Learn 2026-12 agent build 頁 | 技能應以漸進揭露、可重用 compact workflow 呈現；CKRS 應把 skill 改成「模式卡片＋硬交付契約」，不可把所有深研究規則塞成過長通用 prompt。 |
| MCP 與工具互通 | MCP Blog「Release Candidates：2026-11-21」（11 月下旬 release candidate，進入 12 月 rollout／驗證視窗）、Microsoft MCP docs、Dec-2026 企業 agent platform 討論 | MCP 協議與工具 schema 將持續演進；CKRS 需版本 pin／capability negotiation／schema validation，不應綁死單一 MCP server 或自造協議。 |
| 評測與可觀測性 | Arize AX／AI agent tools、Pydantic AI 評測指南、Salesforce Agentforce 360 2026 observability 宣稱 | 只輸出 citation 不足，需標準 telemetry：tool calls、rounds、tokens、latency、source coverage、fatal errors；優先輸出 JSON／相容 OpenTelemetry，必要時接外部 observability，不自建大平台。 |
| 長篇／瀏覽研究評測 | LiveResearchBench（最新瀏覽研究）、Manus-style long-horizon architecture、CAPRA（2026）、Gartner「Show Your Work」agent audit | 長篇研究需 coverage rubric、freshness/window、claim-level provenance、human-auditable evidence；SBB 類任務應進 v3 測試集。 |
| Context／compaction | CompactionBench（2026-10）、LongHorizon-Harness 研究 | 工具輸出不可無限制堆入 context；需要 output spill、capsule summary、階段 checkpoint、必要時分離 subagent context。 |
| 記憶／知識平台 | Mem0 vs Zep vs Letta benchmarks（2026 工程比較） | 不新增 memory subsystem；CKRS 只保留 session artifact／ledger，memory 若未配置仍標 NOT_CONFIGURED，不把 memory 當 canonical truth。 |
| 搜尋／QMD | CKRS v0.3.0 已 pin QMD 2.9.0、15s deadline、RRF no-rerank 與 explicit fallback | 重用現有 QMD；不自造 vector DB／search engine；只補 cost budget、結果摘要與 stale-index receipt。 |

**外部共識整合結論：** CKRS 不需要再加一個大型平台；需要把已經有的 skills、MCP、ripgrep、QMD、native subagents、citation、eval 轉成一條**模式可控、證據可驗、成本有上限、輸出可交付**的閉環。

---

## 4. 目標架構：Evidence-Governed Adaptive Research

### 4.1 四種研究模式（同一套核心，不自造四套系統）

| 模式 | 適用 | 必要輸出 | 強制深度 | 預設成本策略 |
|---|---|---|---|---|
| `quick` | 單檔／單欄位／快速定位 | 答案＋精確 locator；可選 1-page brief | 必要來源直接定位、不擴張全庫 | 禁完整 hybrid index、先 manifest search、max 2–4 tool rounds |
| `standard` | 一般跨文件研究 | brief、報告、source manifest、claim refs | 主要來源＋反證；必要時 1 bounded subagent | 預設模式；summary-first retrieval |
| `exhaustive` | 長篇設計／演進／多階段研究（SBB 類） | 上述＋證據帳本、覆蓋矩陣、原始意圖摘錄、reverse audit、未解 TT/CR | 全相關來源類、時間軸、矛盾、失敗模式、交付物 | 要求 native subagents lanes；有 token／wall soft cap 並記錄 |
| `audit` | 技術調查／版本比對／RCA | 重現、正反例、RCA、修補與回歸；可要求 failure artifact | 原檔 hash、命令輸出、可區分假設 | 唯讀、不改目標；subagent 分工 |

### 4.2 Brief 2.0 schema（新增最小欄位）

```yaml
research_mode: quick|standard|exhaustive|audit
question: ...
scope: ...
time_window: {start, end, source_cutoff_policy: STRICT|WARN|NONE}
deliverable_manifest:
  required_files: [...]
  required_sections: [...]
  coverage_obligations: [...]
  min_sources_by_class: {...}
  reverse_audit_required: true|false
budget:
  enforcement: ADVISORY|HOST_ENFORCED
  limits: {...only six canonical keys...}
stop_rules:
  - coverage_closed
  - budget_soft_limit
  - evidence_saturated
  - blocked_source
```

- 未知 key：`BAD_BUDGET_KEY`，不再默默忽略。
- `time_window`：如 `since=2026-12-01` 時，任何候選引用需記 `published_at`、`observed_at`、`date_status=VERIFIED|UNVERIFIED|BEFORE_CUTOFF`；`BEFORE_CUTOFF` 不得當「cutoff 後證據」，只能當背景／反證並明示。
- 若無必要，不開 exhaustive；避免把 `quick` 任務變成 7× token。

### 4.3 自適應流程（五個關卡）

```text
R0 Preflight
  git/branch/version/source hash + mode + budget enforcement + cutoff
R1 Plan
  question_clause closure → required source classes → deliverable manifest
R2 Retrieval
  manifest search → summary-first → optional QMD → parse-mature → SourceMap
R3 Synthesis / Gap Closure
  Evidence Ledger → Claim graph → gap-driven targeted FAR/search
  (standard/exhaustive: native subagent disjoint lanes; Main sole writer)
R4 Audit & Delivery
  reverse audit → citation range/shape check → coverage matrix → package
R5 Eval / Telemetry
  write trace + cost/source metrics; no self-promotion; release evidence separate
```

### 4.4 核心最小資料物件（重用既有概念）

1. `ResearchBriefV2`：mode、scope、deliverable manifest、time cutoff、budget enforcement、stop rules。
2. `SourceMap`／`SourceManifest`：source id、relative path、SHA-256、bytes/lines、role、published_at。
3. `EvidenceRecord`：source ref、locator（line/page/cell/section）、exact quote hash、supports/contradicts。
4. `ClaimRecord`：claim id、normalized statement、evidence refs、status、freshness、counterevidence refs。
5. `CoverageMatrix`：requirement／dimension → claim refs → status（FULL／PARTIAL／GAP）。
6. `ResearchBundleManifest`：files、hashes、mode、criteria pass/fail、limitations。

`claim graph` 與 `bundle manifest` 是 v0.3.0 已有 ledger／citation 的自然延伸，不是第二套 canonical research management 系統。

---

## 5. 分階段升級修補方案

### P0｜v0.3.1 相容與契約熱修（建議 3–5 工作日）

| ID | 修補 | 檔案 | 驗收 |
|---|---|---|---|
| P0-1 | 長路徑 manifest 化／length-aware batching | `plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py` | 2,182 檔、長路徑／CJK／空白路徑在 Windows 無 WinError 206；命中等於直接 rg；engine/error receipts 保留。 |
| P0-2 | QueryLedger schema 拆分與 summary-first | 同上 | `operation_status=SUCCESS/PARTIAL/ERROR`、`retrieval_mode=exact_lexical`、`scope_limitations` 分離；完整 findings spill 至 artifact；legacy `LIMITED` 只在相容視圖出現。 |
| P0-3 | Budget schema fail-closed 與標示 | `brief.py`, `builtin.py`, `core.py` | 未知 key 回 `BAD_BUDGET_KEY`；`brief` 顯示 `budget_projection` vs `budget_enforcement`；若持久化 ledger，used/remaining 每次寫入 readback，charge 超限 fail-closed。 |
| P0-4 | 改寫 research skill 第 4 條與 completion criteria | `skills/research/SKILL.md`, `brief.py` | 移除單獨 `least-friction`；改成「模式約束下最低成本」；四模式與 explicit deliverables 可由 brief 產生。 |
| P0-5 | 產品工作區 preflight 與 branch 對齊 | repo／workflow | 升級開始前 assert `git rev-parse HEAD` 或新 worktree branch；不得把未併入 main 的 eval 證據混入 release commit。 |

### P1｜v0.4.0 研究能力主升級（建議 7–12 工作日）

| ID | 修補 | 內容 | 驗收 |
|---|---|---|---|
| P1-1 | Research Bundle 模板／外向產物 | `skills/research/templates/` 或現有 delivery script：`ResearchBundleManifest`、`EvidenceLedger`、`CoverageMatrix`、`ReverseAudit`、`SourceManifest`；預設 standard 可用單檔/少量檔；exhaustive 強制 6 件。 | SBB 類重跑不只 1 檔摘要；所有核心 claim 可由 source hash＋locator 回查。 |
| P1-2 | Native subagent coverage closure | exhaustive/standard 在 brief plan 中決定並記錄 lanes（history/core、下游整合、外部／反證、audit）；Main 是唯一 canonical writer；lane receipts 與 token 記錄回 manifest。 | subagent 使用有 receipt，不是虛構；未使用時必須有 `SINGLE_AGENT_JUSTIFIED` 或標 `LIMITED`。 |
| P1-3 | Claim-level Evidence Graph + quote validation | 對 material claim 記 exact locator、verbatim quote hash、supports/counterevidence；工具驗證行號範圍、quote 是否在允許容差內（機械 bound）。 | 100% material claims 連到 evidence；缺來源者標 UNVERIFIED，不裝成已證。 |
| P1-4 | Freshness／as-of／cutoff | `time_window` 進 brief 與 RetrievalLedger；web source 需 `published_at_observed`／`date_status`；undated 或 pre-cutoff 不能填 post-cutoff 證據欄。 | 以 2026-12-01 門檻 fixture 測試 pre-cutoff／undated／post-cutoff 三分類。 |
| P1-5 | 成本自適應與 context 控制 | quick/standard/exhaustive 不同工具預設；summary-first；full findings 導到 artifact；禁止 querying CLI source unless documented needed；length-aware output caps；subagent output capsule。 | Office 類短題成本顯著降；不得為了省成本犧牲 locator 精度；exhaustive 成本上限透明。 |
| P1-6 | 外部工具相容治理 | MCP capability negotiation／schema pin；QMD version smoke；mature parser output contract；必要時 OTel／JSON trace exporter；不新增平台。 | 無支援 protocol 版本時 fail-closed／SKIPPED，不冒稱 live scope；評測可重放。 |

### P2｜v0.4.0 Evaluation v3 與發布決策（建議 5–10 工作日）

1. **另開 branch／worktree 與 v3 pre-registration**，不碰 v2 凍結證據。
2. **評測套件拆三層**：
   - `Normative`：沿用／擴充 RFC clause closure 類型，確認不退化。
   - `Office Locator`：保留精確 cell／page locator 題，但增加更長文件和無答案問題，降低 ceiling effect。
   - `Long-form Research`：加入至少 12–16 題 SBB／歷史演進／多階段設計研究，指定交付 manifest 與 Coverage Matrix；不得只比字數。
3. **計分與成本**：
   - 3-judge median／majority；先 dev split 校正，再單次 formal；
   - 主報表同時列 group mean／median／p90／max；成本 gate 用 group mean ≤2.0× native、p90 ≤3.0× native，單題 extreme outlier 只按預先登錄政策處理，不因一題翻盤；
   - exhaustive mode 可另列絕對 token／wall soft cap；quick 模式要求成本接近 native。
4. **發布 gate 建議**：
   - v2 凍結證據不動，新 v3 需自己 pre-register；
   - 品質：correctness 不退化、critical errors=0、exhaustive completeness／traceability 有可重複增益；
   - 成本：quick 模式不得比 Native 顯著更貴；office locator 優勢保留；
   - 可靠性：P0 全部回歸通過；無新 P0/P1；歷史 v2 仍可重現；
   - 獨立 fresh review / Owner release 授權另計，不由本方案自簽。

---

## 6. 測試與回歸清單

| 限制 | 測試 | 期望 |
|---|---|---|
| Windows 長路徑／2,182 檔 | 長檔名＋CJK path fixture 執行 `search` | 無 WinError 206；結果集合與直接 rg 相同；ledger 記錄 batch count／engine。 |
| 未知 budget key | scope `budget.time_seconds=300` 或 `sources=10` | 回 `BAD_BUDGET_KEY` 或明確 alias deprecation；不得靜默應用預設值偽裝。 |
| Budget enforcement | 建 ledger，charge 超 soft/hard | soft pause 可請求擴額、hard `BUDGET_EXHAUSTED`；輸出 used/remaining；不能自簽擴額。 |
| QueryLedger status | 成功 exact search | `operation_status=SUCCESS`；`retrieval_mode=exact_lexical`；`scope_limitations` 分離；legacy field 兼容。 |
| Summary-first | 大結果集 | Ledger 小於設定 cap；full findings 存 artifact；top-k 與 total_count 一致。 |
| Mode manifest | brief quick vs exhaustive | exhaustive 要求 evidence ledger／coverage matrix／reverse audit；quick 不會多產空殼檔。 |
| Citation quote bound | 刪改 quote 或錯行號 | 機械驗證 FAIL；不得以模糊 paraphrase 冒充 verbatim。 |
| Cutoff | 三組來源 dated/undated/pre-cutoff | 正確分類，不把 old/undated 當新證據。 |
| Subagent lane | 多來源長題 | 有 lane receipts 與 token；Main 單一寫手；不假造 receipt。 |
| Cost long-tail | Office A/B 重跑、quick mode | 設定成本預算內；locator 分數不降低。 |
| Release boundary | 升級前後 `git diff`／frozen hashes | v0.3.0 tag、v2 證據、歷史 AMBP receipts 完全不變。 |

---

## 7. 風險與反例

| 風險 | 反例／控制 |
|---|---|
| 加太多模式反而增加 prompt 負擔與混亂 | 只做 4 模式；模式 schema 從 CLI brief 產生；SKILL.md 保持短，詳細模板放 reference。 |
| 強制 exhaustive 使所有題變慢變貴 | quick 為預設；只有使用者要求或題目分類命中 multi-source/historical/audit 才升 exhaustive；成本 gate 分模式。 |
| Evidence bundle 變成另一套 canonical spec | 定位為 research outputs/projections；不取代來源檔、不取替產品 spec／oracle，不自我宣稱 canonical PASS。 |
| Claim graph 自行造重複 policy | 只用現有 evidence contract 欄位＋JSON schema；與 `evidence-r5-verify`／citation validator 對齊。 |
| Subagent 增加幻覺／多方投票 | strictly read-only candidates；Main 唯一 writer；不以多數投票定真相，爭議留 `DISPUTED`。 |
| Cost gate 用 max 造成 extreme-value 失敗 | 主 gate 用 group mean/p90；max 為 diagnostic，outlier 政策事先登錄。 |
| 硬塞外部 framework | 只接標準 JSON／OTel trace、現有 ripgrep/QMD/MCP；不引入 web-muse 以外的大型 runtime 依賴，不造 dashboard。 |
| 改壞既有 v2 證據 | v3 全部新目錄；hash readback before/after；v0.3.0 tag 不可動。 |

---

## 8. 優先級與最小必要版本

### v0.3.1 最小安全熱修

1. 修 Windows search 長路徑；
2. 修 budget 未知 key／enforcement 標示；
3. 修 QueryLedger 狀態拆分與 summary-first；
4. 修 research skill `least-friction` 與 weak completion criteria；
5. 對齊產品 checkout branch。

### v0.4.0 完整升級

1. 四模式與 deliverable manifest；
2. Research Bundle（Evidence Ledger／Source Manifest／Coverage Matrix／Reverse Audit）；
3. Claim graph＋verbatim quote validation＋cutoff／freshness；
4. Native subagent coverage lanes＋lane receipts；
5. Context/cost adaptive controls；
6. v3 評測與 Owner 發布決策。

**不建議 Now 做：** 新 OS、新 vector DB、新 judge platform、新 memory engine、新 web crawler、第二套 canonical writer、全面重寫所有 legacy commands。這些違反「重用既有輪子、低複雜度」。

---

## 9. 最終評估

**對現版 CKRS 0.3.0 的總評：**

- **保留：** 3 skills、U1/evidence/budget 邊界、QMD 15s 與 explicit fallback、mature parser、native subagent 架構、v2 的 clause closure／citation 綁定、source-as-data、no self-signed receipts。
- **必改：** Windows search 路徑分批、budget schema 與 enforcement 誤導、固定 `LIMITED`、least-friction 錨定、弱 completion criteria、缺 exhaustive deliverable manifest、context／cost 長尾。
- **不要做：** 為 SBB 單一事件全面否定 CKRS；也不要把一次 v2 `UPGRADE_EFFECTIVE` 當成所有研究型態都已最優。應以 **v0.3.1 reliability hotfix → v0.4.0 evidence-governed adaptive research → v3 controlled evaluation** 三階段修補。

**建議 Owner 下一步批准：** 先批 P0 v0.3.1 熱修與 v3 評測設計；P1 v0.4.0 功能只在 P0 回歸通過後施工；所有正式發布仍走獨立 fresh review，不由本研究自簽。

---

## 10. 來源與證據定位

### 本地授權來源／現版程式

- `product/CKRS-c01/plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py`: L153–175、L522–556
- `product/CKRS-c01/plugin-dist/ckrs/scripts/ckrs_runtime/brief.py`: L85–98、L143–155
- `product/CKRS-c01/plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py`: L180–208
- `product/CKRS-c01/plugin-dist/ckrs/skills/research/SKILL.md`: L15–38、L150–155 等（現版 logic）
- `product/CKRS-c01/research/evidence-v2-2026.12.18/report/EVALUATION_V2_REPORT.md`
- `product/CKRS-c01/research/office-ab-native-vs-ckrs-2026.12.18/05_report/FINAL_REPORT.md`
- `work/sbb-ab-eval-2026.12.18/03_audit/judging/judge-1.json`、`judge-2.json`
- `work/convergence-research-2026.12.18/ENGINEERING_CONVERGENCE_REPORT.md`
- `SESSION_CLOSEOUT_2026.12.18.md`、`SESSION_HANDOFF_2026.12.18.md`、`ACTIVE-CKRS-AMBP.json`
- CKRS CLI audit：`CODEX研究/.ckrs_upgrade_audit/brief`、`search_least_friction`、`search_chunk_200`、`search_c02_limited`（三查皆 knowledge HIT，皆 C02 LIMITED）。

### Web／2026 年末訊號（以 2026-12-18 查詢；部分精確日期未公開，不列為硬性規範）

- MCP Blog, “Release Candidates: 2026-11-21” — MCP release cadence／演進風險：[modelcontextprotocol.io](https://blog.modelcontextprotocol.io/)
- Arize AX, “Top Tools for AI Agents” — eval／observability 統一需求：[arize.com](https://arize.com/blog/best-ai-agent-tools/)
- LiveResearchBench（Hugging Face community）— live web 研究評測／freshness：[huggingface.co](https://huggingface.co/)
- Gartner, “Show Your Work: Auditing Agentic AI”（2026-10-01）— claim-level provenance／audit：[gartner.com](https://www.gartner.com/en/gartner-research)
- CompactionBench（2026-10-12）— long-context compaction／eviction：(https://compactionbench.com/)
- Anthropic, “Equipping Agents for the Real World with Agent Skills”；OpenAI skills docs／GitHub awesome-copilot — progressive disclosure、compact reusable workflows。
- 搜尋日期限制：搜尋結果含 2026-10、2026-11 與未標日期頁；本方案未把未標日期者宣稱為 2026-12-01 後一手證據。所有外部趨勢只作為工程設計輸入，非高風險法律／安全／帳務依賴。

