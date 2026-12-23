# 指揮官／PLAN LANE／各審查 LANE R0 — 2026-11-01 至 2026-12-23 外部研究增量

> 全部外部資料狀態為 **`SEARCH_SURFACED + ATTACHMENT_CITED`**，不是 CKRS U1 `DIRECT_U1_GET`，沒有直接取得全文 bytes／SHA 或本地實驗。只可作 **SUPPORT／反證線索**，不得升為 `VERIFIED`，不得當成 AES／Flash／Codex host 的效能、獨立性或安全證明。

## 1. 本輪 Web Search 所見（2026-11-01 後）

| 所見日期 | 來源／標題 | 可用內容 | 對本案的裁決 |
|---|---|---|---|
| 2026-11 | **Beyond Division of Labor: How Roles Shape Feedback and Recovery in Multi-Agent Systems** | 搜尋摘要指出角色分工會影響 feedback 與 failure recovery；研究問題包含何時角色分化有助於恢復、何時只增加協調成本 | **SUPPORT** 角色分離與 recovery routing；**REJECT** 「角色越多／代理越多越好」與把多重複審當獨立性 |
| 2026-12-11 | **Typed Plans, Lightweight Judges: A Type System for AI Workflow Generation** | 搜尋摘要聚焦以 typed plans／較輕量 judge 約束 workflow 生成與驗證 | **SUPPORT** plan schema、applicability、typed contract 與相對輕量的 RRR；不是現行 AES 已具備 RRR 的證明 |
| 2026-11-18 | **Intent Contracts: Taking Tools Away from Agents** | 搜尋摘要指向以 contract 界定意圖與可用工具；支持 contract-first、工具權限縮減方向 | **SUPPORT** 意圖／scope／tool authorization；不可解讀為可移除 Owner authority 或已替換 FSAR |
| 2026-11-12 | **Rethinking Verification in Agent Harnesses** | 搜尋摘要聚焦 agent harness 中的 verification 設計；支持不只看 pass 文字，而要獨立證據與驗證脈絡 | **SUPPORT** fresh reviewer、raw evidence、stale review invalidation；無本地 matched benchmark |
| 2026-12-11 | **From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework** | 搜尋摘要以 graph/scheduler 理論分析 loops 與結構化工作流 | **SUPPORT** DAG／依賴／恢復分析；**REJECT** 作為另建 Scheduler／Runtime 的充分理由，必須先證現有 Native Plan/Registry 不足 |
| 2026-12-02 | **Agent Workflows: Architecture, Frameworks, and Optimization**（arXiv:2612.03811） | 搜尋摘要為 agent workflow 架構、框架與最佳化綜述 | **SUPPORT** workflow 分層與觀測；不是產品採納或框架安裝授權 |

本輪平台搜尋另見與需求相關的技術社群／網站討論線索；摘要層面均未被當作已直接驗證的全文。未見任何來源提供 AES r12、FDE 或候選 Commander/PLAN/Reviewer 的 matched 本地 telemetry，故全部只進 SUPPORT 欄。

## 2. 本地附件引用、前回合已見之 2026-11-01 後研究

| 日期 | 附件所引來源 | 可支持方向 | 限制／反證 |
|---|---|---|---|
| 2026-12-03 | **HarnessTax** — https://arxiv.org/abs/2612.05657 | 控制面／多代理 harness 成本可能抵消收益；支持 thin Commander、成本量測、不要常駐 Overhead | 紙上結果非 Flash/AES 實測；不能把文中倍數外推到本地；外圍轉載不計第二獨立源 |
| 2026-11 | **More Agents, More Samples, or More Thinking?** — https://arxiv.org/abs/2611.17610 | 控制相同取樣／算力後，多代理未必有普遍收益；支持「獨立性靠資料、權限、context、Oracle、實際審查，不靠 Reviewer 數量」 | 不支持一律刪 reviewer，只反對無條件疊 agent |
| 2026-12-04 | **SkillRSI** — https://arxiv.org/abs/2612.07398 | 重複控制、規劃結構、審查程序可編譯成 Verified Prefab；支持有 lifecycle 的經驗重用 | 只可編譯可驗證程序；不可硬編未知語義、Owner 原意或重大例外；沒有 AES held-out 數據 |
| 2026-11 | **HarnessFlow** — https://arxiv.org/abs/2611.06254 | 有界、可評估的 harness 改善循環；支持有限迭代與回歸評測 | 不等於允許無限自我改寫、常駐進化服務或越過硬 Gate |
| 2026-12-08 | **SpecBench** — https://arxiv.org/abs/2612.13254 | 支持獨立 Oracle、exact cases 與 spec-derived checks；提醒 Agent 可能漏掉跨模組介面 | 不可因模型自寫測試就省略 Oracle 或 FSAR |
| 2026-12-08 | **Coding Agents (Don't) Adhere to Process Requirements** — https://arxiv.org/abs/2612.12229 | 文字流程規範遵守有限，支持 runtime Gate／Grant／Receipt／CAS；為 RRR/ABAR 的阻斷設計提供支持 | 不可用外部數字代替本地 raw、exact node 或 host receipt |
| 2026-12-21 | **LLM Wiki vs Raw** — https://arxiv.org/abs/2612.35420 | 反證「編譯摘要必然較省／較好」；支持保留 raw、AIKD 與按需查詢 | 不代表 FDE/Ckrs 已實作完成或已證效益 |
| 2026-11 | **Thoughtworks Technology Radar Vol.35** | 工程觀察支持 verification、guardrail 與 AI-assisted coding 的 trust gap | 企業觀點非 AES 實驗；不決定工具安裝 |
| 2026-12-08 | **AWS SpecLens production case** | 規格驅動驗證與具體案例方向；支持 spec-derived negative / validation | 單一案例非 FDE/AES 功效證明，不能變成安裝義務 |
| 2026-11-04 | **OpenSpec Radar Trial** — https://www.thoughtworks.com/en-de/radar/tools/openspec | 既有 OpenSpec 2.4.1 可作正式變更／任務載體；不需增第二 SDD | 不證明 RRR/ABAR schema 已編譯，也不否定既有 OpenSpec |

## 3. 反證、負面條件與禁止外推

1. **常駐 Commander／第二 Planner／多個 Reviewer Runtime**：HarnessTax、More Agents 與 Core 藍圖的架構收斂一致反對無條件疊加角色；本輪 ADOPT 的是薄契約介面、唯一 Native Plan、一個 reviewer capability 的多 profile，不是新 daemon／scheduler。
2. **多審不等於獨立**：同一 snapshot／同一 session 重複判 PASS 不增加獨立性；產生 RRR/ABAR/FSAR 要 fresh context、可定位 snapshot、分離 maker/reviewer、blocking/advisory 與 stale invalidation。
3. **計畫或 receipt 存在不等於已採用**：Web 論文、藍圖結構、TOML 與 schema 命名都不能代替 `G01..G18` 的 exact test node／raw／consumer。本輪 `tests/test_core_lane_admission.py` 不存在、`G01..G18` 與 `TT` 全部仍 `NOT_RUN`。
4. **外部 benchmark 不證明效益**：沒有同一 host/model/task/budget/held-out 的 Native／r12／candidate 配對；CEE 只可 `DESCRIPTIVE_ONLY`，缺測為 `null/NOT_MEASURED`。
5. **隔離與 host 真偽**：VM/container 中多 worktree 只證工作樹不相交，不證 Codex child/session 真並行或 host attestation；本地收據仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
6. **工具選型不靠熱度**：OpenSpec、pytest、Git worktree、Codex Native 是 KEEP／REUSE 候選；LangGraph／CrewAI／Temporal 等不得因外部熱度直接引入，除非先證現有 plan_registry／RoundGuard 不足並有 SBB 決策與 TRC 資格證據。
7. **治理不可越權**：外部研究不得覆蓋 Owner 最新授權／AGENTS／AMBP／OpenSpec；不修改 GitHub Ruleset、required check identity、歷史 evidence/tags。

## 4. 與本地實測的交叉比對（摘要）

- **已存在且可讀的基礎**：`plan_registry.py` 以單一 ACTIVE PlanRevision、CAS revise 與受影響 task/grant/lease 失效；`orchestrator.py` 有 `REVIEWER_RECEIPT` 與唯一 `verify_accept(MISSION)`；`round_guard.py` 有 1–3 輪、2 策略、UNKNOWN reconcile 與 NOT_APPLIED 單次重試；`capability_routing.py` 有 14 能力路由；`host_adapter.py`/`delegation.py` 有 raw/worktree/time overlap 檢查。以上是 **source 事實**，不是 v1 host PASS。
- **尚未實作或未閉合**：整個 `src/tests/.codex/core` 搜不到 `ABAR`/`RRR`/`ADMITTED_FOR_AMBP`；`.codex/agents` 只有 `aes_scope_reviewer.toml`（FSAR）；`orchestrator.verify_accept` 只分 TASK/PHASE/MISSION，`full_scope` 只認 `AES_FULL_SCOPE_REVIEW`；`tests/test_core_lane_admission.py` 不存在。因此 Blueprint 的四 Profile 設計仍是候選，不能說 RRR/ABAR 已實作。
- **版本／跨核心殘留**：AES 0.11.0/r12 本機與 mounted metadata 一致；但 CKRS mounted 0.7.0 vs product pin 0.6.0 仍 `BINDING_MISMATCH`，PA plugin-dist 0.4.0/0.2.0 vs AES profile/lock 0.5.0/0.4.0 仍不一致；`compiler.py` pre-existing dirty +6 行未提交。這些前回合 P0 在本輪仍存在，不能借新研究遮蔽。

## 5. 綜合建議

- **ADOPT**：薄 Commander 契約介面；唯一 Native PlanRevision CAS；有界研究／設計／施工分層；共用 Reviewer capability 的四 profile 候選；plan/criteria/subject 變更時只失效受影響階段；JIT composition 與 14 能力路由；RoundGuard 有界 recovery；FSAR 完整 outcome universe；CEE descriptive。
- **HOLD**：把 RRR／ABAR 標為已實作、把現有 FSAR 當 ABAR、將 task/phase PASS 當 mission ACCEPT、依賴未驗 RRR/ABAR schema 或 `test_core_lane_admission.py`、宣稱真 host 並行、加新 scheduler／常駐 Commander、安裝未 qualification 的工具、宣告 v1 施工或 Release。
- **證據邊界**：本檔僅為 2026-11-01 後搜尋表面與附件引用的 SUPPORT 清單；需在 CORE-01/05/06/07/08/11/12 以 exact source locator、雙獨立來源、正反 raw、consumer 與 challenge 才能進一步升格；本地所有收據均 `TEST_ENV_ONLY`。
