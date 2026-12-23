# PLAN — AI教程_1208 全冊可用內容抽取 R0 研究計畫

- 版本：`AES-R0-AI-TUTORIAL-1208-EXTRACT-RESEARCH-2026.12.23`
- 狀態：**`LIMITED`**；研究抽取與交付已完成；正式研究／施工／Release 仍 `FAIL-CLOSED`／未授權；`claim_ceiling=PLAN_ONLY`
- 主要語料：`source/AI教程_1208/AI教程_1208_vol-01.md`..`vol-10.md`（10 卷、137,106 行、4,683,839 bytes、242 SRC records；10 卷各自 SHA256）
- 主要參考：《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》（R0-16 要求全 242 教材 inventory／semantic applicability／adopt-reject；R0-18 合併）；全域藍圖、AES-CKRS／Compiler／FDE／Command-Review 藍圖與前五回合 R0
- 唯一 canonical writer：Main；5 個原生唯讀子代理分兩波（max 3 active）；未修改 AES、PA-ASES、CKRS、`source`、歷史 tags／evidence

## 1. Goal 與非目標

**Goal**：依 AES v1.0.0 微重構規劃，對 10 卷／242 SRC records 的全冊教程做完整機械盤點、來源定位、候選方法／schema／測試／工具選型抽取、AES 不變量 screen 與反證，交付 58 條 curated extraction、可用內容矩陣、DAG、PLAN/TASKS、證據與限制，並推送 GitHub。

**非目標**：不把教程升格 Owner 原意／正式 REQ/AC/Oracle；不安裝 OpenSpec/Spec Kit/Superpowers/LangChain/LangGraph/LlamaIndex/Langfuse/DeepAgents/OpenClaw/MinerU/Semantica；不建第四 runtime/planner/scheduler/terminal；不改 AES/PA/CKRS/source；不清 dirty、不發 CR/AMBP/ABAR/Grant/FSAR/Release。

## 2. 執行方法與收據

1. 建立 131 檔參考 inventory、10 卷 source inventory（bytes/lines/SHA256）與 242 SRC records 全機械映射（volume、SRC-ID、title/folder、section line range、declared bytes）。
2. 機械關鍵詞矩陣（35 terms × 10 volumes）；來源 family heuristic（sdd 83、fde 12、knowledge 103、agent 44）與 disposition（CANDIDATE_METHOD 166、DEFER_TOOL_EVAL 76）；僅為檢索 triage，不是語義通過率。
3. 5 個原生唯讀子代理、2 波（3+2，max 3 active）：vol01–03、vol04–06、vol07–08、vol09–10、AES blueprints/5 prior R0；子代理全結構化掃描所有 SRC metadata/標題＋全卷關鍵詞＋高訊號定向閱讀；不寫 canonical。
4. CKRS exhaustive brief→jit-init O0–O8；2 exact search ledgers：`OpenSpec` 1,813 hits、`LLM Wiki` 635 hits；只 lexical surface、非語義／全網。
5. 2026-11-01 至 2026-12-23 web_search：OpenSpec/Spec Kit/Superpowers、RAG/GraphRAG/LLM Wiki/Ontology、Codex Skills/AGENTS、LangGraph/MCP、SDD 反證、verification；全部 SUPPORT，無 DIRECT_U1。
6. 整理 58 條 `tutorial-extractions.csv`；對照 AES 不變量與前五回合限制；列反證／衝突／gaps。
7. 建 report、strict audit、evidence-verify、challenge、gap closure、ledger/manifest；O4 4 gaps 觸發 O1b/O3b。

## 3. 全冊基線與主要發現

| 項目 | 本輪實測／整理 |
|---|---|
| 全冊 corpus | 10 卷、137,106 行、4,683,839 bytes、242 SRC records；10 卷 SHA256 各自獨立；last write time 多為 2026-12-07；來源日期 2026-09 至 2026-12-06 |
| 課程家族（mechanical） | sdd_fde_review_workflow 83；fde_workflow_delivery 12；knowledge_rag_ontology 103；agent_orchestration_tooling 44 |
| 機械 disposition | CANDIDATE_METHOD 166；DEFER_TOOL_EVAL 76（非語義判定） |
| Keyword 熱點 | `RAG` 1961、`Ontology/本体` 728/1469、`MCP` 779、`Skills` 526、`LangGraph` 496、`LangChain` 481、`OpenSpec` 399、`Superpowers` 292、`LLM Wiki` 352、`GraphRAG` 253、`多智能體` 278；`Reviewer` 0、`Worktree` 0、`Subagent` 16 |
| 重複性 | vol01–03 85 SRC records→約 65 份唯一正文；vol04–06 多組近重複；242 records 不是 242 independent origins |
| 精編抽取 | `tutorial-extractions.csv` 58 條（ADOPT_CANDIDATE / SUPPORT / DEFER / REJECT）；覆蓋 vol01–10 全部主題 |
| 核心可用模式 | SDD delta-spec/verify/session handoff；FDE 文件/Evals/交付；CKRS Wiki schema/EvidenceSpan/檢索選型/ACL/HITL；Agent state/tool-call/HITL/skill/MCP/cache/trace；安全供應鏈負例 |
| 核心反證 | heavy SDD 多花 token、非每功能必要；prompt-only 不可靠；thread_id 非 ACL；in-memory 重啟失、cache config 漂移、skill/MCP供應鏈風險；Demo 可跑仍破鏈；LlamaIndex「最強」/70% skill/95%場景無數據 |
| 前案 P0 延續 | RRR/ABAR missing、RoundGuard 第二 ACCEPTED、plan revise 全量撤銷、review persisted invalidation 缺、無真 host raw、CKRS binding mismatch、BC/FDE version/ZIP 錯位、PA dirty compiler |
| Evidence | strict audit 352 locators / 208 distinct / source coverage 1.0；evidence-verify 2 claims / 9 records / 1 origin / 2 INSUFFICIENT；challenge 4 candidates RESISTED；2 ledgers / 2,448 hits |

## 4. 抽取工作 DAG（`core-extraction-dag.json`）

| 包 | 目的 | 本輪狀態 |
|---|---|---|
| EXT-01 | 10 卷/242 SRC 全冊機械 inventory + keyword matrix | DONE_LOCAL |
| EXT-02 | SDD/FDE/Commander/PLAN/Reviewer 抽取 | PARTIAL（TX-01..20 等） |
| EXT-03 | CKRS/AIKD/RAG/GraphRAG/LLM Wiki/Ontology 抽取 | PARTIAL（TX-03, 21..45 等） |
| EXT-04 | Agent/JIT/tooling/security 抽取 | PARTIAL（TX-47..58 等） |
| EXT-05 | AES invariant mapping / counterevidence / conflicts | PARTIAL |
| EXT-06 | 2026-11-01+ external search/cross-check | SUPPORT_ONLY |
| EXT-07 | evidence/audit/challenge/manifest delivery | DONE_LOCAL |
| EXT-08 | 242×semantic disposition + official source verification + AES consumer gates | NOT_RUN |

## 5. 處置規則與限制

- `ADOPT_CANDIDATE`：可直接映射到 AES 能力域的方法/schema/程序/負例；只為設計候選，需正式 SBB/CR/consumer 才可施工。
- `SUPPORT`：背景、方向或案例，無可實作 schema、或含未驗數字；不作 Gate/Oracle/SLO。
- `DEFER`：工具候選（OpenSpec 以外 SDD、Spec Kit、Superpowers、LangGraph/LangChain/Langfuse、MinerU、LlamaIndex、Semantica 等）；需官方 release/license/ABI/probe/consumer/rollback 與 SBB/TRC。
- `REJECT`：直接衝突（第二 runtime/planner/terminal、prompt-only 安全、bypass permissions、auto code→spec write、auto conflict overwrite、thread_id=ACL、state-only cache、unbounded retry、未驗行銷數字、把教程當正式 ABAR）。

4 個 O4 gaps：`TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT`、`QUANTITATIVE_AND_INDEPENDENT_EVIDENCE_ABSENT`、`SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED`、`AES_CONSUMER_IMPLEMENTATION_GATES_OPEN`；均保留 OPEN／NOT_RUN，見 `gap-closure.md`。

## 6. 後續階段

- **A｜本輪（完成）**：全冊機械盤點、5 子代理抽取、58 條 candidate matrix、外部交叉、反證/衝突/gaps、strict audit/challenge/manifest、GitHub 推送。`LIMITED`。
- **B｜研究閉合（下一步）**：官方 primary source/版本/命令核對；242×1 source semantic disposition；去重 hash/cluster；每條 adoption claim 取得兩獨立 origin＋語義對齊；CEE matched benchmark 設計。Owner CR 才可執行更多。
- **C｜工程准入（未授權）**：候選 schema/tests 經 SBB/TRC → Owner CR → 唯一 AMBP → fresh ABAR → Grant。
- **D｜施工／交付（未授權）**：只由正確權威走 FDE/RRR/FSAR/release；本輪不改碼、不安裝。

## 7. 交付物

`research-report.md`、`PLAN.md`、`TASKS.md`、`tutorial-inventory.csv/json`、`tutorial-keyword-counts.csv/totals.json`、`tutorial-extractions.csv`、`core-extraction-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`external-research.md`、`gap-closure.md`、`source-inventory.json`、`source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`、`evidence/*`、`challenges/o6/*`、`native-plan/*`。
