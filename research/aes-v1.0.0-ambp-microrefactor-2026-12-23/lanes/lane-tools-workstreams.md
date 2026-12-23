# Lane B｜Tools / Workstreams 研究報告（AES v1.0.0 AMBP 升級）

- **Lane**：B（tools/workstreams），唯讀研究子代理。
- **輸出範圍**：只新增 `lane-tools-workstreams.md` 與 `lane-tools-workstreams.json`；未修改其他檔案，未安裝、未 push、未執行新測試或修改 canonical state。
- **資料結構**：`JSON = {kind, tools[], workstreams[], anti_degradation_rules[], not_covered[]}`；所有工具項含 `id,name,category,disposition,why,consumer,required_by,anti_degradation_rule,source_refs`。

## 1. 總結與統計

- **去重工具／技術／方法 registry**：**189** 項（無重複 id；每項均有 consumer、required_by、防降級規則與來源引用）。
- **Workstreams**：**78** 個（R0-01..18＝18；K/BC/FDE/CORE 各 12＝48；E01..12＝12）。
- **Anti-degradation rules**：**30** 條（ADR-01..ADR-30）。
- **Not covered / open gaps**：**10** 項。
- **來源覆蓋**：5 藍圖＋5 研究計劃（10 份主體）＋討論（E 依賴與歷史工具決策佐證）＋6 份 research-report＋6 份 external-research；共 **23** 份來源檔位。

### 1.1 Disposition 統計

| Disposition | 筆數 | 含義／判讀 |
|---|---:|---|
| `ACTIVE_REQUIRED` | 67 | 已掛載／必要工具鏈與必要方法 |
| `JIT_ON_DEMAND` | 56 | JIT 按需工具／條件式方法 |
| `CANDIDATE_EVAL` | 36 | 候選評估（CANDIDATE_EVAL） |
| `SUPPORT_ONLY` | 18 | SUPPORT_ONLY（方法／研究／標準參考，非採納授權） |
| `REJECTED` | 9 | REJECTED（禁止作為預設 runtime 或替代） |
| `NOT_APPLICABLE` | 3 | NOT_APPLICABLE（不適用於全案預設） |
| **合計** | **189** | |

### 1.2 Category 統計

| Category | 筆數 |
|---|---:|
| `governance_method` | 13 |
| `methodology` | 13 |
| `tool` | 12 |
| `testing_tool` | 11 |
| `agent_framework` | 9 |
| `workflow` | 8 |
| `research_study` | 7 |
| `code_intelligence` | 5 |
| `evaluation_tool` | 5 |
| `internal_capability` | 5 |
| `internal_platform` | 5 |
| `knowledge_method` | 5 |
| `standard` | 5 |
| `document_parser` | 4 |
| `framework` | 4 |
| `review_profile` | 4 |
| `security_standard` | 4 |
| `security_tool` | 4 |
| `standard_method` | 4 |
| `supply_chain_standard` | 4 |
| `packaging_tool` | 3 |
| `search_tool` | 3 |
| `graph_rag_framework` | 2 |
| `library` | 2 |
| `runtime` | 2 |
| `search_engine` | 2 |
| `service` | 2 |
| `signing_service` | 2 |
| `architecture_method` | 1 |
| `artifact_service` | 1 |
| `automation_shell` | 1 |
| `benchmark_method` | 1 |
| `ci_service` | 1 |
| `datastore` | 1 |
| `delivery_service` | 1 |
| `environment_tool` | 1 |
| `evaluation_method` | 1 |
| `external_agent_host` | 1 |
| `governance_service` | 1 |
| `graph_database` | 1 |
| `graph_library` | 1 |
| `graph_rag_method` | 1 |
| `graph_rag_service` | 1 |
| `host_model` | 1 |
| `knowledge_tool` | 1 |
| `model_dependency` | 1 |
| `multi_agent_pattern` | 1 |
| `native_capability` | 1 |
| `native_host` | 1 |
| `observability_standard` | 1 |
| `observability_tool` | 1 |
| `ocr_model` | 1 |
| `ocr_tool` | 1 |
| `ontology_service` | 1 |
| `package_manager` | 1 |
| `packaging_format` | 1 |
| `platform` | 1 |
| `protocol` | 1 |
| `release_automation` | 1 |
| `report_format` | 1 |
| `skill_framework` | 1 |
| `skill_mechanism` | 1 |
| `skill_pack` | 1 |
| `standard_package` | 1 |
| `test_framework` | 1 |
| `toolkit` | 1 |
| `workflow_artifact` | 1 |
| `workflow_engine` | 1 |

### 1.3 來源清單與法位

| 類別 | 路徑／範圍 | 用途 |
|---|---|---|
| 5 藍圖＋5 研究計劃 | `source/AES v1.0.0 全棧全域面微重構升級/{全棧、AES-CKRS、Blueprint Compiler、FDE Stack、CORE} × {藍圖、研究計劃}` | Main 藍圖／研究計劃主體 |
| 討論佐證 | `source/AES v1.0.0 全棧全域面微重構升級/AES v1.0.0 全棧全域面微重構升級_討論.md` | 尤其 E01–E12 主要依賴、工具選型歷史決策 |
| 6 份研究報告 | `research/aes-{ai-tutorials-extract,ckrs,command-plan-lanes,paases-blueprint-compiler,paases-fde-stack,v1.0.0-fullstack}-microrefactor-2026-12-23/research-report.md` | 六域 R0 收斂與限制 |
| 6 份 external-research | `同六目錄 external-research.md` | SUPPORT／反證與 SEARCH_SURFACED 邊界 |
| AMBP 計畫基線 | `research/aes-v1.0.0-ambp-microrefactor-2026-12-23/PLAN.md、GOAL.md、TASKS.md` | 本次 lane 範圍、階段、禁止事項 |

> 外部論文／雷達／案例均只作 `SUPPORT_ONLY`；工具存在、官方 repo 或熱度不等於已 Qualified。教程 242 條只機械索引／定向抽取，非 242 逐條語義採用。

## 2. 工具與方法 Registry（依 disposition）

完整 `why`、`anti_degradation_rule`、`source_refs` 見同名 JSON；下表提供 id、名稱、類別、consumer 與 required_by。

### 2.1 `ACTIVE_REQUIRED`（67）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `codex-native` | Codex Native（Goal / Plan / Tasks / Tools / Skills） | `native_host` | Main；CORE；BC；FDE；E02/E03 | R0-03；R0-04；CORE-02；CORE-04；BC02；FDE-02；E02；E03 |
| `native-subagents` | Native Subagents / Custom Agents | `native_capability` | Main；PLAN；CKRS Research；FDE Execute；Reviewer | R0-03；R0-04；CORE-05；CORE-09；BC08；FDE-05；E03；E11 |
| `git-worktree` | Git worktree | `tool` | Main；FDE Execute；Reviewer；E01/E03/E08/E11 | R0-04；R0-13；R0-18；CORE-05；CORE-12；BC02；BC08；FDE-02；FDE-05；FDE-12；E02；E03；E11 |
| `codex-skills` | Codex Skills / Plugin Skills | `skill_mechanism` | Codex Host；CKRS；AES；PA-ASES；FDE | R0-03；R0-13；CORE-09；BC08；E03；E11 |
| `skill-progressive-disclosure` | Skill Progressive Disclosure | `methodology` | JIT-02 Skill；CKRS Skills；BC08 | R0-13；CORE-09；K06；BC08；FDE-05 |
| `agents-md` | AGENTS.md | `workflow_artifact` | Main；All plugins；E01/E11 | R0-01；R0-02；E01；E11 |
| `deepseek-v4.1-flash-1214` | DeepSeek V4.1 Flash 1214 + Codex Host | `host_model` | R0-03；CORE-05；FDE-05；CEE | R0-03；R0-04；R0-17；CORE-05；CORE-11；FDE-05 |
| `openspec` | OpenSpec 2.4.1 | `tool` | Compiler；PLAN LANE；FDE；CKRS | R0-02；R0-09；R0-13；BC06；BC07；E01；E06；E11 |
| `mise` | mise 2026.12.14 | `tool` | AES Toolchain；E01；E07；E11 | R0-02；R0-10；E01；E07；E11 |
| `rea` | REA 7.2.0 | `tool` | FDE RCA；CKRS；OIRP research input | R0-02；R0-06；R0-10；FDE-03；FDE-07；E07；E08 |
| `zizmor` | zizmor 1.33.1 | `security_tool` | CI Security；E11；E12 | R0-02；R0-10；BC12；E11；E12 |
| `nodejs` | Node.js 24.24.0 | `runtime` | AES Toolchain；CI；Release tooling | R0-02；E01；E11；E12 |
| `python` | Python 3.11.9 | `runtime` | AES Core；CKRS；Compiler；FDE；Tests | R0-02；R0-18；CORE-12；BC12；FDE-12；E01；E11 |
| `pytest` | pytest 9.1.1 | `testing_tool` | FDE Assure；Oracle/FSAR；CI；E11 | R0-02；R0-11；R0-15；BC10；FDE-08；E11 |
| `git` | Git 2.53.0 | `tool` | AES；E01；E11；E12 | R0-02；R0-10；FDE-01；FDE-03；FDE-10；E01；E11；E12 |
| `sqlite` | SQLite / AES state DB | `datastore` | Orchestrator；PlanRegistry；RoundGuard；TRC | R0-02；R0-09；CORE-03；CORE-04；BC06；FDE-04；E02；E03；E09 |
| `python-stdlib` | Python stdlib / unittest / ast | `toolkit` | CKRS；Compiler；FDE；Tests | R0-02；R0-07；R0-11；BC01；BC10；FDE-01；FDE-03；E01 |
| `powershell` | PowerShell | `automation_shell` | Main；FDE Deliver；E01/E11/E12 | R0-02；FDE-01；FDE-10；E01；E11；E12 |
| `github-actions` | GitHub Actions | `ci_service` | CI；E11；E12；Release | R0-02；R0-15；BC12；FDE-12；E11；E12 |
| `secret-scan` | secret_scan（AES 既有 secret scan） | `security_tool` | Deliver；E11；E12；Release | R0-02；R0-11；FDE-10；E11；E12 |
| `github-releases-tags` | Git Tags / GitHub Releases | `delivery_service` | E12；Release；Delivery | R0-02；E01；E11；E12 |
| `github-artifacts` | GitHub Actions workflow artifacts / JUnit XML | `artifact_service` | FDE Assure；CI；E11 | R0-11；R0-15；FDE-08；E11 |
| `github-rulesets` | GitHub Branch Protection / Ruleset / Required Checks | `governance_service` | Release Governance；CI；E11/E12 | R0-02；E11；E12 |
| `sdd` | Spec-Driven Development (SDD) | `methodology` | OIRP；Compiler；PLAN；FDE | R0-09；BC06；BC07；E06；E11 |
| `unittest` | stdlib unittest / 現有 fixtures | `testing_tool` | FDE Assure；CI；E11 | R0-02；R0-11；FDE-08；E11 |
| `github-secure-use` | GitHub Actions Secure Use | `security_standard` | CI/Security；E11/E12 | R0-02；R0-10；BC12；E11；E12 |
| `setuptools` | setuptools | `packaging_tool` | Python packaging；E01；E12 | R0-02；E01；E11；E12 |
| `semver` | Semantic Versioning 2.0.0 (SemVer) | `standard` | Release/versioning；AES/CKRS/PA/FDE | R0-02；R0-09；E01；E11；E12 |
| `aes-thin-control` | AES Thin Control Plane | `internal_platform` | Main；E02；E03；E09 | R0-02；R0-04；CORE-02；CORE-04；E01；E02；E03 |
| `aes-ckrs` | AES-CKRS Knowledge & Research Core | `internal_platform` | Main；OIRP/Compiler；FDE RCA；E04/E05；K-series | R0-06；R0-08；K01；K12；E04；E05 |
| `blueprint-compiler` | AES-PA-ASES Blueprint Compiler | `internal_platform` | Main；OIRP/Compiler；E06；BC-series | R0-09；BC01；BC12；E06 |
| `fde-stack` | AES-PA-ASES FDE Stack | `internal_platform` | Main；FDE；E08；E11；FDE-series | R0-11；R0-12；FDE-01；FDE-12；E08；E11 |
| `ambp` | Agent-Ready Master Blueprint Package (AMBP) | `governance_method` | Owner；Compiler；PLAN；FDE；E01/E06 | R0-01；R0-09；R0-18；BC06；BC11；E01；E06 |
| `ambp-four-pack-six-payload` | AMBP 2.0 Four PACK + dag.tsv + discovery.json + bundle.json（六 payload） | `standard_package` | Blueprint Compiler；OIRP；BC06；E06 | R0-09；BC06；BC07；E06；E11 |
| `oirp` | OIRP（Adaptive Incremental Owner Intent Reconstruction） | `governance_method` | Blueprint Compiler；BC03；E06 | R0-01；R0-09；BC03；BC04；E06 |
| `sbb` | SBB（Search-Before-Build / Strategic Build-or-Buy） | `governance_method` | Blueprint Compiler；SBB Decision；BC05；FDE TRC；E07 | R0-10；BC05；FDE-06；E07；E11 |
| `trc` | TRC（Tool Realization Contract） | `governance_method` | FDE Execute；AES tool_realization；E07 | R0-10；BC05；FDE-06；E07；E11 |
| `aikd` | AIKD（四層 Raw→Structural→Semantic→JIT） | `knowledge_method` | AES-CKRS；AES-KB；OIRP/Compiler；E04/E05 | R0-07；R0-08；K03；K04；K06；K11；BC04；E05 |
| `knowledge-search` | CKRS Knowledge Search（lexical / QMD / ACL / locator） | `internal_capability` | CKRS；K05；K06 | R0-06；R0-08；K05；K06 |
| `ckrs-research-o0-o8` | CKRS Research O0–O8 Dynamic DAG | `workflow` | CKRS；K07；K09；R0-06；R0-18 | R0-06；R0-18；K07；K09；K12 |
| `technical-investigation` | CKRS Technical Investigation | `internal_capability` | CKRS；FDE RCA；K10；FDE-03 | R0-06；R0-12；K10；FDE-03 |
| `evidence-verification` | CKRS Evidence Verification（evidence-r5 四軸） | `internal_capability` | CKRS；RRR/ABAR/FSAR；K09 | R0-06；R0-15；K09；BC11；FDE-09 |
| `rca-research-provider-c08` | CKRS C08 RCA Research Provider | `internal_capability` | CKRS；FDE RCA；K10；FDE-03 | R0-06；R0-12；K10；FDE-03；FDE-11 |
| `pkw` | PKW（Project Knowledge Workspace） | `knowledge_method` | AES-KB；CKRS；E04；R0-08 | R0-08；R0-13；K11；E04 |
| `aes-kb` | AES-KB | `internal_platform` | AES；CKRS；Compiler；FDE；E04/E10 | R0-08；K11；BC04；E04；E10 |
| `edl` | EDL（Experience / Dogfood Learning） | `governance_method` | AES-KB；E10；FDE-11；JIT-04/07 | R0-14；R0-17；FDE-11；E10 |
| `rcc` | RCC（Review/Readiness Closure Contract，以來源名詞保留） | `governance_method` | AES Review/Gate；Compiler/FDE handoff | R0-05；R0-15；BC11；FDE-09；E11 |
| `fsoc` | FSOC（Full Scope Outcome Contract） | `governance_method` | FSAR；Oracle Lock；Compiler；FDE Assure；E11 | R0-05；R0-15；CORE-08；FDE-08；E11 |
| `oracle-lock` | Oracle Lock / Independent Expected | `governance_method` | FDE Assure；FSAR；Compiler | R0-15；BC10；FDE-08；FDE-09；E11 |
| `mission-gate` | Mission Gate / Sole Mission Acceptance | `governance_method` | AES Orchestrator；FSAR；Main；E11 | R0-05；R0-15；CORE-03；CORE-08；FDE-09；E11 |
| `cee` | CEE（Comparative Engineering Evaluation，DESCRIPTIVE_ONLY） | `evaluation_method` | R0-17；BC10；FDE-11；CORE-11 | R0-17；K02；BC10；FDE-11；CORE-11 |
| `rrr` | RRR（Research Readiness Review） | `review_profile` | Reviewer Capability；CORE-06；K09；R0-18 | R0-05；R0-18；CORE-06；BC11；K09 |
| `abar` | ABAR（Blueprint Assurance Review） | `review_profile` | Reviewer Capability；Compiler；BC11；FDE-09 | R0-05；R0-15；BC11；FDE-09；E01 |
| `fsar` | FSAR（Full Scope Acceptance Review） | `review_profile` | Reviewer Capability；AES Orchestrator；E11 | R0-05；R0-15；CORE-08；FDE-09；E11 |
| `task-phase-review` | Task / Phase Review Profiles | `review_profile` | Reviewer Capability；FDE Assure；CORE-08 | CORE-08；CORE-09；FDE-09；E11 |
| `rca-specialist` | RCA Specialist（FDE 四職責之一） | `internal_capability` | FDE Stack；FDE-03；FDE-09；E09 | R0-11；R0-12；FDE-03；FDE-08；FDE-11；E09 |
| `rca-r0-r3` | RCA R0–R3 有條件根因深度 | `workflow` | FDE RCA Specialist；FDE-03；FDE-11 | R0-12；FDE-03；FDE-07；FDE-11 |
| `bounded-repair` | Bounded Repair / Repair Convergence Loop | `workflow` | RoundGuard；FDE；CORE；E09 | R0-12；R0-17；CORE-10；FDE-11；E09 |
| `engineering-convergence` | Engineering Convergence（Cost / Recovery / Complexity） | `governance_method` | R0-17；CORE-11；FDE-11；BC10 | R0-17；CORE-11；BC10；FDE-11 |
| `jit-capability-routing` | JIT Capability Routing | `governance_method` | AES routing；CORE-09；TRC；E02 | R0-04；R0-13；CORE-09；E02；E07 |
| `jit-seven-responsibilities` | JIT-01..07 七個共用邏輯職責 | `governance_method` | AES/CKRS/BC/FDE/CORE；E10 | R0-13；R0-14；CORE-09；BC08；FDE-05；E10 |
| `adaptive-triple-loop` | Outcome-Driven Adaptive Triple-Loop（R / B / E） | `workflow` | Main；CORE；Compiler；FDE | R0-05；R0-09；R0-11；CORE-03；BC11；FDE-09 |
| `dual-loop` | Dual-LOOP（LOOP A Blueprint / LOOP B Construction） | `workflow` | Owner；Main；Compiler；FDE | R0-05；CORE-03；CORE-12；E01；E11 |
| `evidence-axes` | Evidence Axes（provenance / independence / semantic / challenge） | `methodology` | CKRS Evidence Verification；RRR/ABAR；K09 | R0-15；K09；BC11；FDE-09 |
| `grant-lease-fence-effect` | Grant / Lease / Fence / Stable Effect 流程 | `workflow` | orchestrator；effects_v2；FDE Execute；E02/E09 | R0-05；R0-11；R0-12；CORE-03；CORE-10；FDE-04；E02；E09 |
| `plan-cas` | PlanRevision CAS / Single ACTIVE Plan | `workflow` | Main；PLAN LANE；PlanRegistry；E03 | R0-04；CORE-04；CORE-10；E03 |
| `verified-prefab-lifecycle` | Verified Prefab Lifecycle | `governance_method` | AES-KB；EDL；JIT-04/07；E10 | R0-14；K08；BC09；FDE-11；E10 |

### 2.2 `JIT_ON_DEMAND`（56）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `ears` | EARS（Easy Approach to Requirements Syntax） | `standard_method` | AMBP PACK02；OIRP/Compiler；BC07 | R0-09；BC06；BC07；E06 |
| `bdd-gherkin` | BDD / Gherkin | `standard_method` | AMBP PACK02/PACK04；BC07；FDE Assure | R0-09；BC07；FDE-08 |
| `decision-tables` | Decision Tables | `methodology` | AMBP PACK02；Compiler；FDE Assure | R0-09；BC03；BC07；FDE-08 |
| `c4` | C4 Model | `architecture_method` | AMBP PACK03；Compiler；BC07 | R0-09；BC06；BC07 |
| `madr` | MADR（Architecture Decision Records） | `standard_method` | AMBP PACK03；Compiler SBB；BC07 | R0-09；BC05；BC07 |
| `adr` | Architecture Decision Record (ADR) | `methodology` | Blueprint Compiler PACK03；BC05 | R0-09；BC05；BC07 |
| `structurizr` | Structurizr | `tool` | AMBP PACK03 domain | R0-09；BC07 |
| `mermaid` | Mermaid | `tool` | AMBP docs；Blueprint review | R0-09；BC07；E06 |
| `openapi` | OpenAPI | `standard` | AMBP PACK03；FDE API Assure | R0-09；BC07；FDE-06；FDE-08 |
| `asyncapi` | AsyncAPI | `standard` | AMBP PACK03 domain | R0-09；BC07 |
| `json-schema` | JSON Schema | `standard` | AMBP PACK03；BC06；validator | R0-09；BC06；BC07 |
| `protocol-buffers` | Protocol Buffers | `standard` | AMBP PACK03 domain | R0-09；BC07 |
| `jsonschema-python` | jsonschema（Python） | `library` | AMBP/PACK validator；CI | R0-09；BC06；BC10；E06 |
| `sphinx-needs` | Sphinx-Needs | `tool` | Docs/requirements domain | R0-09；R0-10；BC12 |
| `pytest-xdist` | pytest-xdist | `testing_tool` | FDE Assure；CI | R0-11；R0-15；FDE-08 |
| `hypothesis` | Hypothesis | `testing_tool` | FDE Assure；Oracle design | R0-11；R0-15；BC10；FDE-06；FDE-08 |
| `schemathesis` | Schemathesis | `testing_tool` | FDE API Assure | R0-11；BC07；FDE-08 |
| `pact` | Pact | `testing_tool` | FDE API/Integration Assure | R0-11；BC10；FDE-08 |
| `playwright` | Playwright | `testing_tool` | FDE UI Assure；Native E2E | R0-11；R0-15；FDE-07；FDE-08；FDE-12 |
| `mutmut` | mutmut | `testing_tool` | FDE Assure；Oracle quality | R0-11；R0-15；FDE-11 |
| `stryker` | Stryker | `testing_tool` | FDE Assure；Oracle quality | R0-11；R0-15；FDE-11 |
| `mutation-testing` | Mutation Testing | `methodology` | FDE Assure；Oracle quality | R0-15；R0-17；BC10；FDE-08；FDE-11 |
| `junit-xml` | pytest JUnit XML / 結構化測試報告 | `report_format` | FDE Assure；CI；FSAR | R0-11；R0-15；FDE-08；E11 |
| `oasdiff` | oasdiff | `testing_tool` | API compatibility check | BC07；FDE-06；FDE-08；E11 |
| `griffe` | Griffe | `testing_tool` | API compatibility check | BC07；FDE-11；E11 |
| `promptfoo` | Promptfoo | `evaluation_tool` | CEE descriptive diagnostics | R0-17；BC10；FDE-11；CORE-11 |
| `inspect-ai` | Inspect AI | `evaluation_tool` | CEE descriptive diagnostics | R0-17；BC10；FDE-11；CORE-11 |
| `deepeval` | DeepEval | `evaluation_tool` | CEE descriptive diagnostics；CKRS evaluator candidate | R0-17；BC10；FDE-11 |
| `qmd` | QMD 2.9.0 | `search_tool` | CKRS Knowledge Search；K05；K06 | R0-08；R0-13；K01；K05；K06；K11 |
| `qmd-model-stack` | QMD models：embeddinggemma / qmd-query-expansion / qwen3-reranker | `model_dependency` | QMD Hybrid；CKRS K05 | K01；K05；K11 |
| `ripgrep` | ripgrep | `search_tool` | CKRS Knowledge Search；FDE RCA；OIRP/Code search | R0-08；R0-11；K05；FDE-03；E11 |
| `fd` | fd | `search_tool` | CKRS search candidate | R0-08；K05 |
| `rag` | RAG（Retrieval-Augmented Generation） | `methodology` | CKRS Knowledge Search；AES-KB | R0-08；K03；K05；K09 |
| `hybrid-retrieval` | Hybrid Retrieval（BM25 + dense + RRF） | `methodology` | CKRS retrieval router | R0-08；K05；K06 |
| `docling` | Docling | `document_parser` | CKRS parse pipeline；FDE docs domain | R0-07；R0-10；K03；K05；FDE-06 |
| `mineru` | MinerU | `document_parser` | CKRS parse pipeline | R0-07；R0-10；K03；K05；FDE-06 |
| `markitdown` | MarkItDown | `document_parser` | CKRS parse pipeline | R0-07；R0-10；K03；K05 |
| `unstructured` | Unstructured | `document_parser` | CKRS parse pipeline | R0-07；R0-10；K03；K05 |
| `tree-sitter` | tree-sitter | `code_intelligence` | FDE Code Intel；CKRS code search | R0-08；R0-10；BC08；FDE-03；FDE-06 |
| `scip` | SCIP | `code_intelligence` | FDE Code Intel；CKRS code search | R0-08；R0-10；BC08；FDE-03；FDE-06 |
| `ast-grep` | ast-grep | `code_intelligence` | FDE RCA；CKRS Code Search；Core tooling | R0-08；R0-11；CORE-09；FDE-03；FDE-07；E08 |
| `openssf-scorecard` | OpenSSF Scorecard / Scorecard Action | `security_tool` | CI/Security SBB | R0-10；BC12；FDE-06；E11 |
| `osv-scanner` | OSV / OSV Scanner | `security_tool` | Security/Supply-chain SBB | R0-10；BC12；FDE-06 |
| `owasp-asvs` | OWASP ASVS | `security_standard` | Security requirements profile | R0-10；BC07；BC12 |
| `owasp-genai` | OWASP GenAI Security / LLM Top 10 | `security_standard` | Security profile；AI domain | R0-10；BC07；BC12 |
| `owasp-cicd` | OWASP CI/CD Security Guidance | `security_standard` | CI Security | R0-10；BC12；FDE-06 |
| `sbom` | SBOM | `supply_chain_standard` | Deliver/Package；Supply Chain | R0-11；BC12；FDE-10；E11；E12 |
| `cyclonedx` | CycloneDX | `supply_chain_standard` | Package/SBOM | R0-11；BC12；FDE-10；E12 |
| `spdx` | SPDX | `supply_chain_standard` | Package/SBOM | R0-11；BC12；FDE-10；E12 |
| `slsa` | SLSA Provenance | `supply_chain_standard` | Release/Delivery provenance | R0-11；R0-15；BC12；FDE-10；E12 |
| `devcontainers` | Dev Containers | `environment_tool` | Environment/Delivery candidate | R0-10；E11；E12 |
| `winget` | Winget | `package_manager` | FDE Deliver Windows candidate | FDE-10；E12 |
| `python-wheel` | Python wheel | `packaging_format` | FDE Deliver/Package | FDE-10；E12 |
| `pypa-build` | PyPA build | `packaging_tool` | Python packaging | FDE-10；E12 |
| `npm` | npm / Node package tooling | `packaging_tool` | Node packaging；E12 | R0-02；E12 |
| `rsi-trajectory` | Trajectory Compilation / RSI | `methodology` | JIT-04；E10；FDE-11 | R0-14；R0-17；FDE-11；E10 |

### 2.3 `CANDIDATE_EVAL`（36）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `mcp` | Model Context Protocol (MCP) | `protocol` | JIT Tool Integration；CKRS；FDE | R0-10；R0-13；CORE-09；BC08 |
| `superpowers` | Superpowers | `skill_framework` | Skills SBB；CORE/BC method reference | R0-10；R0-16；R0-13；BC08 |
| `matt-pocock-skills` | Matt Pocock Skills | `skill_pack` | Skills SBB；R0-16 | R0-10；R0-16；BC08 |
| `agent-spec` | Agent-spec 1.4.0 | `tool` | OIRP/AMBP SBB research | R0-09；R0-10；BC05 |
| `ajv` | Ajv | `library` | AMBP/Node validator | R0-10；BC06 |
| `strictdoc` | StrictDoc | `tool` | Requirement traceability SBB | R0-09；R0-10；BC12 |
| `doorstop` | Doorstop | `tool` | Requirement traceability SBB | R0-09；R0-10；BC12 |
| `openfasttrace` | OpenFastTrace | `tool` | Requirement traceability SBB | R0-09；R0-10；BC12 |
| `ragas` | Ragas | `evaluation_tool` | CKRS evaluation candidate | R0-17；K02；K09；BC10 |
| `trulens` | TruLens | `evaluation_tool` | CEE/CKRS eval candidate | R0-17；K09；BC10 |
| `sqlite-fts5` | SQLite FTS5 | `search_engine` | CKRS retrieval candidate | R0-08；K05；K11 |
| `whoosh` | Whoosh | `search_engine` | CKRS retrieval candidate | R0-08；K05 |
| `llama-index` | LlamaIndex | `framework` | CKRS/retrieval SBB candidate | R0-08；R0-10；K05；K11 |
| `ragflow` | RAGFlow | `platform` | CKRS/AES-KB SBB candidate | R0-08；R0-10；K05；K11 |
| `obsidian` | Obsidian | `knowledge_tool` | Knowledge authoring candidate | R0-08；K05；K11 |
| `lightrag` | LightRAG | `graph_rag_framework` | CKRS conditional retrieval | R0-08；K05；K11 |
| `graphrag` | GraphRAG | `graph_rag_framework` | CKRS/AES-KB conditional retrieval | R0-08；R0-10；K05；K11 |
| `raptor` | RAPTOR | `graph_rag_method` | CKRS graph retrieval candidate | R0-08；K05；K11 |
| `knowledge-graph` | Knowledge Graph / Code Knowledge Graph | `knowledge_method` | AES-KB；CKRS；FDE Code Intel | R0-08；R0-13；K05；K11；BC08 |
| `ontology` | Ontology / OWL / 本體 | `knowledge_method` | CKRS schema candidate；Domain knowledge | R0-08；K05；K11 |
| `llm-wiki` | LLM Wiki / agent-native compiled wiki | `knowledge_method` | AES-KB；CKRS AIKD candidate | R0-07；R0-08；K03；K04；K11 |
| `semantica` | Semantica | `ontology_service` | Knowledge/Ontology SBB candidate | R0-08；R0-16；K05 |
| `neo4j` | Neo4j | `graph_database` | Knowledge Graph candidate | R0-08；K05；K11 |
| `networkx` | NetworkX | `graph_library` | Knowledge Graph candidate | R0-08；K05 |
| `trustgraph` | TrustGraph | `graph_rag_service` | R0-16 research candidate | R0-16；K05 |
| `paddleocr` | PaddleOCR | `ocr_tool` | Document OCR candidate | R0-16；K04；K05 |
| `deepseek-ocr` | DeepSeek OCR | `ocr_model` | Document OCR candidate | R0-16；K04；K05 |
| `gitnexus` | GitNexus | `code_intelligence` | FDE Code Intel SBB candidate | R0-08；R0-10；BC08；FDE-03 |
| `serena` | Serena | `code_intelligence` | FDE Code Intel SBB candidate | R0-08；R0-10；BC08；FDE-03 |
| `sigstore` | Sigstore | `signing_service` | Release provenance candidate | R0-11；R0-15；E12 |
| `github-artifact-attestations` | GitHub Artifact Attestations | `signing_service` | Release provenance candidate | R0-11；R0-15；FDE-10；E12 |
| `opentelemetry` | OpenTelemetry | `observability_standard` | Observability/CEE candidate | R0-17；CORE-11；BC10；E11 |
| `release-please` | release-please | `release_automation` | Release automation candidate | R0-11；E12 |
| `libraries-io` | libraries.io | `service` | R0-10/BC05/BC12 research | R0-10；BC05；BC12 |
| `dspy` | DSPy | `agent_framework` | External framework SBB | R0-04；R0-10；BC02 |
| `langfuse` | Langfuse | `observability_tool` | Observability/CEE candidate | R0-17；CORE-11；BC10 |

### 2.4 `SUPPORT_ONLY`（18）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `spec-kit` | GitHub Spec Kit | `framework` | OIRP/Compiler method reference | R0-09；BC05；BC07 |
| `codexspec` | CodexSpec | `framework` | SBB research | R0-10；BC05；BC07 |
| `bmad` | BMAD Method | `framework` | SBB research | R0-10；BC05；BC07 |
| `kiro` | Kiro / Kiro Subagent | `service` | SBB research；R0-16 | R0-10；R0-16；BC12 |
| `spec-lens` | SpecLens / Spec Validator | `methodology` | R0-16；Compiler/Assure research | R0-10；R0-16；BC12；FDE-11 |
| `prd-product-spec-chain` | PRD→Product Spec→Architecture→Feature Spec/Plan/Tasks | `workflow` | R0-16；BC03/BC08 method input | R0-09；R0-16；CORE-09 |
| `evals-first` | Evals-first / Evals before implementation | `methodology` | FDE Assure；CEE | R0-15；R0-17；FDE-08；FDE-11 |
| `review-checkpoints` | 五階段 Review / 三維 Verify / 完成三查 | `methodology` | RRR/ABAR/FSAR checklist；CORE/BC | R0-05；R0-15；BC11；FDE-09 |
| `thoughtworks-specbench` | Thoughtworks SpecBench | `methodology` | R0-17；CEE design reference | R0-17；BC10；CORE-11 |
| `specengineeringbench` | SpecEngineeringBench | `benchmark_method` | R0-17；CEE；FDE Assure | R0-15；R0-17；BC10 |
| `process-requirements-study` | Coding Agents (Don't) Adhere to Process Requirements | `research_study` | Gate/RRR design；Runtime enforcement | R0-05；R0-15；CORE-06；CORE-07；BC11 |
| `specbench-repo-generation` | SpecBench Repository Generation | `research_study` | CEE/Assure research | R0-15；R0-17；R0-16 |
| `termination-lag` | Termination Lag | `research_study` | LOOP/stop design；FSAR | R0-05；R0-15；CORE-10；FDE-09 |
| `when-passing-checks-study` | When Passing Checks Do Not Establish Completion | `research_study` | FDE Assure/Deliver；FSAR | R0-15；R0-17；FDE-08；FDE-10 |
| `when-feedback-helps` | When Does Feedback Help? | `research_study` | RoundGuard；FDE RCA | R0-12；R0-17；FDE-11；CORE-10 |
| `verification-guidance-study` | From Verification Failures to Reusable Guidance | `research_study` | Prefab/RSI research | R0-14；R0-17；FDE-11；E10 |
| `mutation-llm-study` | Rethinking Mutation Testing for the LLM Era | `research_study` | Oracle/Assure research | R0-15；R0-17；FDE-11 |
| `keepachangelog` | Keep a Changelog | `standard_method` | Release docs | E12；FDE-12 |

### 2.5 `REJECTED`（9）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `langgraph` | LangGraph | `agent_framework` | External framework SBB | R0-04；R0-10；R0-13；BC02；FDE-02 |
| `langchain` | LangChain | `agent_framework` | External framework SBB | R0-04；R0-10；R0-13；BC02；FDE-02 |
| `crewai` | CrewAI | `agent_framework` | External framework SBB | R0-04；R0-10；BC02；FDE-02 |
| `autogen` | AutoGen | `agent_framework` | External framework SBB | R0-04；R0-10；BC02；FDE-02 |
| `temporal` | Temporal | `workflow_engine` | External workflow SBB | R0-04；R0-10；BC02；FDE-02 |
| `openai-agents-sdk` | OpenAI Agents SDK | `agent_framework` | External framework SBB | R0-04；R0-10；BC02；FDE-02 |
| `strands` | AWS Strands / Strands Harness | `agent_framework` | External harness SBB | R0-04；R0-10；R0-17；BC02 |
| `deepagents` | DeepAgents | `agent_framework` | External framework SBB | R0-04；R0-10；BC02；FDE-02 |
| `openclaw` | OpenClaw | `agent_framework` | External framework SBB | R0-04；R0-10；BC02；FDE-02 |

### 2.6 `NOT_APPLICABLE`（3）

| ID | Name | Category | Consumer | Required by |
|---|---|---|---|---|
| `cucumber-runtime` | Cucumber Runtime（強制全案使用） | `test_framework` | 一般 AMBP 專案 | R0-09；BC07 |
| `claude-code` | Claude Code | `external_agent_host` | R0-16 tutorial reference only | R0-16；BC08 |
| `agent-teams` | Agent Teams（5–10 人大型常駐團隊） | `multi_agent_pattern` | CORE/BC/FDE delegation policy | R0-04；R0-13；CORE-09；FDE-05 |

## 3. 跨域整合順序（不允許的替代見 §5）

整合順序不是固定 barrier，而是依 DAG ready／subject 影響閉包解鎖；任何 `OPTIONAL/DEFER/NOT_APPLICABLE` 不得刪除必要套件。

1. **S0 基線與凍結（W1 入口）**：Owner 授權與現行 commit/profile/lock/AMBP 基線（R0-01、R0-02、BC01、FDE-01、CORE-01；K01 先釘版本）。
2. **S1 真實宿主與責任邊界**：R0-03、CORE-05、CORE-02/03、R0-04、BC02、FDE-02；先證明 Native overlap/真 host 能力，禁止先用第四 runtime 補洞。
3. **S2 研究／知識／意圖／選型收斂**：R0-05..17、K01..K12、BC03..BC12、FDE-03..FDE-12、CORE-04..CORE-11；共用 Owner intent/source manifest/SBB/CR/canonical report，不造第二 Mission/Plan/AMBP。跨域顯式前提包含 `BC04←K03,K09`、`BC08←K06`、`BC09←K08`、`BC10←K02`、`BC11←K09`；`FDE-03←K08,BC11`、`FDE-05←BC08`、`FDE-06←BC05`、`FDE-08←BC06`、`FDE-09←CORE-07,BC11`、`FDE-11←K10`、`FDE-12←CORE-12,K12,BC12`。
4. **S3 唯一研究出口與 RRR**：R0-18 匯合 R0-09/10/11/12/14/15/16/17 與 K12/BC12/FDE-12/CORE-12 → fresh RRR → single canonical research handoff；未通過不得進入正式 AMBP。
5. **S4 正式 AMBP 與 ABAR**：Compiler 以四 PACK＋六 payload 產出唯一 AMBP → fresh ABAR（BC11/CORE-07）與 Owner CR；CKRS/SBB 消費、同 digest、Oracle/Plan 綁定後才能發施工 Grant。
6. **S5 工程施工（E-series，DAG 依賴）**：E01 基線/遷移 → E02 Thin Commander 與 E04 Shared knowledge → E03 Native PLAN/Review 與 E05 CKRS/AIKD → E06 OIRP/AMBP vNext → E07 SBB/Tool → E08 FDE Execute/Assure/Deliver → E09 RCA/Recovery → E10 Prefab/RSI。
7. **S6 E2E／FSAR**：E11 Native E2E/Full Regress（依賴 E01..E10）＋ fresh FSAR，維持 106 committed outcomes（14 active＋92 inherited）與真實 host/LIMITED claim ceiling。
8. **S7 Release／交付**：E12 Packaging/Release（依賴 E11、G01–G11、Owner release grant）→ clean install/invocation/rollback/CI/remote readback → 新 immutable tag；不得覆寫歷史 v0.11/r12 bytes。

## 4. Workstreams（78 包）

### 4.1 R0（18）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `R0-01` | Owner chronology/authorization | `W1` | — | source-authority-intent register | 逐條 Owner chronology，分離舊新衝突與撤回；缺必要 raw 或錯 subject 不得 PASS | R0-04；R0-09；R0-12；Compiler |
| `R0-02` | AES v0.11 full tree/ABI/AC | `W1` | — | current capability/contract inventory | 固定 SHA tree、API、tests、ruleset、106 outcomes、七 advisory；缺 raw 或錯 subject 不得 PASS | R0-04；R0-06；R0-10；BC01；FDE-01；E01 |
| `R0-03` | Codex+Flash 1214 local capability | `W1` | — | actual host/model/provider matrix with raw receipts or LIMITED | 真 host/model/provider/version 與 native Goal/Plan/Tasks/Subagent/ACL/receipt probe；缺 raw 不得 PASS | R0-04；R0-06；R0-17；CORE-05；FDE-04 |
| `R0-04` | Commander/Plan/Reviewer overlap | `W2` | R0-01；R0-02；R0-03 | native-overlap and responsibility decision | 責任矩陣與 native overlap；移除重複權威反例；缺必要 raw 或錯 subject 不得 PASS | R0-05；R0-13；CORE-02；CORE-04；BC02；FDE-02 |
| `R0-05` | Triple-Loop/RRR/ABAR/FSAR | `W2` | R0-04 | stage admission/invalidation graph | 三成果依賴、適用性、stale propagation、RRR/ABAR/FSAR；缺必要 raw 不得 PASS | R0-09；R0-11；R0-15；CORE-03；CORE-06；CORE-07；FDE-09；BC11 |
| `R0-06` | CKRS six capabilities | `W2` | R0-02；R0-03 | reuse/invoke/discard matrix | 六能力 inventory、CLI version/plugins、真 invocation、fallback；缺必要 raw 不得 PASS | R0-07；R0-08；R0-12；R0-13；K01；K07；K12 |
| `R0-07` | AIKD original intent + incremental | `W2` | R0-01；R0-06 | 45 REQ/32 drift/source semantic closure | 45 REQ/32 drift、raw/structural/semantic/JIT、增量與刪除；缺必要 raw 不得 PASS | R0-08；R0-09；R0-16；K03；K04；BC04 |
| `R0-08` | AES-KB/PKW/Code KG | `W2` | R0-07；R0-06 | knowledge architecture+ACL/locator | PKW ACL、code graph 對 exact search 的增益、source lineage；缺必要 raw 不得 PASS | R0-13；R0-16；K05；K11 |
| `R0-09` | OIRP/AMBP 2.0 | `W3` | R0-01；R0-05；R0-07 | four PACK compatibility/standards | 四 PACK、六 payload、domain profiles、delta、OIRP source mapping；缺必要 raw 不得 PASS | R0-10；R0-18；BC03；BC06；BC07 |
| `R0-10` | SBB design+TRC | `W3` | R0-02；R0-09 | shared technology decision + actual consumer | 設計 SBB 與 TRC consumer、工具版本/安全/成本比較；缺必要 raw 不得 PASS | R0-11；R0-16；R0-18；BC05；FDE-06；E07 |
| `R0-11` | FDE all stages | `W3` | R0-05；R0-10 | execute/assure/deliver plan | Execute/Assure/Deliver、安裝實測、rollback；缺必要 raw 不得 PASS | R0-12；R0-15；R0-18；FDE-07；FDE-10 |
| `R0-12` | RCA/invalidation/recovery | `W3` | R0-11；R0-06 | bounded root-cause contract | 同 repro 鑑別實驗、unknown effect、bounded repair；缺必要 raw 不得 PASS | R0-15；R0-18；K10；FDE-08；FDE-11；CORE-10 |
| `R0-13` | JIT Context/Skill/Harness | `W4` | R0-04；R0-06；R0-08 | applicability/composition/no-overlap | JIT mandatory context、skill progressive disclosure、native lane；缺必要 raw 不得 PASS | R0-14；R0-17；CORE-09；BC08；FDE-05；K06 |
| `R0-14` | Trajectory/RSI | `W4` | R0-13 | qualified prefab lifecycle | verified prefab lifecycle、expiry、negative applicability；缺必要 raw 不得 PASS | R0-17；R0-18；K08；BC09；E10 |
| `R0-15` | Evidence/FSOC/Oracle/FSAR | `W4` | R0-05；R0-11；R0-12 | positive/negative/full scope contracts | exact oracle、FSOC、A1/A2、independent fresh review；缺必要 raw 不得 PASS | R0-17；R0-18；CORE-08；FDE-09；FDE-10；BC11 |
| `R0-16` | 全部教材及外部工具 | `W4` | R0-07；R0-08；R0-10 | all SRC inventory/semantic applicability/adopt-reject | 全 242 語義採用矩陣、社群/官方雙源、反證；缺必要 raw 不得 PASS | R0-18；BC12；CORE-12；K04 |
| `R0-17` | Engineering Convergence/CEE | `W4` | R0-03；R0-13；R0-14；R0-15 | measurement plan/benchmark baseline | 預註冊 CEE descriptive、cost/recovery/complexity、held-out；缺必要 raw 不得 PASS | R0-18；K02；BC10；FDE-11；CORE-11 |
| `R0-18` | 最終 SBB、反證、Fresh RRR | `W5` | R0-09；R0-10；R0-11；R0-12；R0-14；R0-15；R0-16；R0-17 | one canonical research report→single AMBP handoff | 合併 claims/CR、fresh RRR、單一 AMBP handoff；缺必要 raw 不得 PASS；正式 AMBP 唯一研究入口 | Compiler/OIRP/ABAR；K12；BC12；FDE-12；CORE-12；E01 |

### 4.2 CKRS K01–K12（12）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `K01` | Baseline/Intent/Version | `W0` | — | version-matrix.json | CKRS capability map、Owner-intent/five-version matrix、SHA、真 0.6.0 runtime inventory；版本及原文法位/歷史 0.5+0.6.1+.2 語義不混淆 | K02；K03；K05；K07；BC01；FDE-01 |
| `K02` | Native/Cost RCA | `W0` | K01 | cee-raw.jsonl | v0.5 COST_FAIL reproduction plan、tool roundtrip metrics baseline、Native fastpath criteria；不以歷史成本推導新版；prereg 4 strata × 2 repeats | K07；K12；BC10；FDE-05 |
| `K03` | AIKD Incremental | `W1` | K01 | aikd-obligations.tsv | Raw/structural/semantic/JIT 四層契約、DOC-00、source lineage；歷史 45/32 tracked；三分母 exact negative | K04；K06；K11；BC04 |
| `K04` | Huge Corpus/AIKD Evaluation | `W1` | K03 | corpus-coverage.tsv | sharding/merge map、NRTV absence/admission、ten-volume provenance；source partial/nonblinded/source-back negative | K12 |
| `K05` | Adaptive Knowledge Routing | `W1` | K01 | retrieval-trials.jsonl | lexical/QMD hybrid/handoff source ACL mode、scope/freshness tests；NO_MATCH/NOT_CONFIGURED/ACCESS_DENIED distinct | K06；K07；K11；R0-13 |
| `K06` | JIT Context and Skills | `W1` | K03；K05 | context-contract.json | minimal context contract exact mandatory constraints with original refs；移除 constraint 或版本 stale blocks；無 second Plan | K08；K11；BC08；CORE-09 |
| `K07` | Dynamic JIT Research | `W2` | K01；K02；K05 | jit-state.json | O0–O8 adaptive gap/challenge triggers, no static full-on overhead；O4 真 gap 才 O1b/O3b；O6 有觸發才跑 | K08；K09；K10；K12 |
| `K08` | Research Prefab/Trajectory | `W2` | K06；K07 | prefab-eval.json | scope-bound prefab、negative applicability、version、consumer；one success not universal；source update invalidates | K12；BC09；FDE-03 |
| `K09` | Evidence/RRR | `W2` | K07 | claim-ledger.jsonl | four-axis quote-bound claims、origin de-dupe、RRR review schema；single/mirror/op-fed cannot VERIFIED | K10；K11；BC04；BC11；FDE-03；FDE-09 |
| `K10` | C08 RCA Specialist | `W2` | K07；K09 | rca-handoff.json | failure/repro/hypothesis/discriminator/repair handoff；same-repro experiment otherwise UNVERIFIED | K12；FDE-11 |
| `K11` | AES-KB/Dual-core/Chat Host | `W3` | K03；K05；K06；K09 | consumer-receipts.jsonl | same-digest CKRS→OIRP/Compiler/FDE receipt and Chat limitations；no cross-host cached PASS；no second SSOT | K12；BC04；BC08；BC11；FDE-05 |
| `K12` | Integration & Convergence | `W3` | K02；K04；K08；K10；K11 | research-handoff.json | all change/tests/artifact/ABI/CR and v1 release closure；106 outcomes preserved、CI、fresh FSAR；真 host raw 僅 strict claim | R0-18；FDE-12；E11；E12 |

### 4.3 Blueprint Compiler BC01–BC12（12）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `BC01` | Baseline & contract/version baseline | `W1` | — | 每能力/版本/API inventory；line-exact map 與 P0 清單 | 對應真 AES series Blueprint Compiler 0.5.0 / freeze upstream / r12 AMBP / Owner intent | BC02；BC03；BC05；BC12 |
| `BC02` | Native overlap / HarnessTax / existing Orchestrator/Plan | `W1` | BC01 | Responsibility Audit、KEEP/REUSE/EXTEND/REJECT register | 審核 Native overlap 與重複責任；不新增第四 runtime/scheduler | BC03；BC08；BC12 |
| `BC03` | OIRP incremental intent | `W2` | BC01；BC02 | Incremental Intent Contract＋negative corpus | OIRP 七能力/role/source case；全部 mandatory atom 有 disposition，衝突 HOLD | BC04；BC06；BC12 |
| `BC04` | CKRS/AIKD consumption | `W2` | BC03；K03；K09 | Knowledge-to-Intent mapping＋source quality/consumer | AIKD/CKRS handoff/semantic provenance；真 consumer，無 cross-core skip | BC05；BC06；BC12 |
| `BC05` | SBB design + two consumers | `W2` | BC01；BC04 | 一份 design-time SBB_DECISION＋兩 consumer 契約 | Existing SBB Decision/Fit-Gap/Version/Tool；decision ID/digest 供 Compiler+FDE | BC06；BC12；FDE-06 |
| `BC06` | AMBP incremental compilation | `W3` | BC03；BC04；BC05 | Incremental Compilation＋backwards migration design | 四 PACK/六 payload/schema/delta/impact；無 orphan、未變節點穩定 | BC07；BC08；BC11；BC12；FDE-08 |
| `BC07` | Universal AMBP & domain standards | `W3` | BC06 | Core/Conditional Profile & standard mapping | 保留通用核心，依 domain 選標準，不漏 mandatory/不強制不適用標準 | BC08；BC12 |
| `BC08` | JIT Context/Skills/Native Plan | `W3` | BC02；BC06；BC07；K06 | projection contract／zero second Plan | 十欄 context 與 Skills progressive disclosure；必要約束零遺失；唯一 Plan | BC09；BC10；BC11；BC12；FDE-05 |
| `BC09` | Trajectory/Blueprint/Verification Prefabs | `W4` | BC08；K08 | versioned qualification & fallback | Prefab 有 scope/version/negative applicability/consumer/fallback；單次成功不自升 | BC10；BC12 |
| `BC10` | CEE / Eval Oracle | `W4` | BC08；BC09；K02 | descriptive EvaluationContract and missing telemetry policy | E0–E3、缺值 null、描述性不作 superiority gate；真 oracle 分離 | BC12；FDE-11；CORE-11 |
| `BC11` | ABAR / RCA / RSI convergence | `W4` | BC06；BC08；K09 | fresh review/admission/stale invalidation | ABAR 12 軸、pre-grant same digest；施工前准入，不替代 FSAR | BC12；FDE-03；FDE-09 |
| `BC12` | Integration / microdiff / handoff | `W4` | BC01；BC02；BC03；BC04；BC05；BC06；BC07；BC08；BC09；BC10；BC11 | one canonical AES-R0 handoff／microdiff／final proposed REQ/AC | 整合外部輪子、法務/安全/架構簡化與全部 P0；不直接施工 | R0-18；FDE-12；CORE-12；E06 |

### 4.4 FDE FDE-01–FDE-12（12）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `FDE-01` | Baseline & provenance | `W1` | — | fde-source-map.tsv；baseline-pin.json；source-locator-ledger.jsonl | API/function/Task/Skill/source pins、current vs legacy diff；缺 0.4 本體 FAIL | FDE-02；FDE-03；FDE-04；FDE-06；FDE-12 |
| `FDE-02` | Native overlap & harness tax | `W1` | FDE-01；CORE-02 | native-overlap.tsv；duplicate-authority-negative.jsonl | Simplification register，無第二 Executor/Planner/scheduler | FDE-05；FDE-12 |
| `FDE-03` | RCA duties / R0–R3 routing | `W2` | FDE-01；K08；BC11 | rca-routing-contract.json；case-studies/；rca-counterevidence.tsv | RCA 8 duties/R0–R3 + CKRS C08；known vs unknown negative | FDE-07；FDE-11；FDE-12 |
| `FDE-04` | Grant/lease/effect/UNKNOWN | `W2` | FDE-01；CORE-03 | effect-state-machine.json；crash-matrix.tsv；raw-negative/ | AES-only single authority + stale/UNKNOWN matrix；crash/reconcile 負例 | FDE-05；FDE-07；FDE-08；FDE-12 |
| `FDE-05` | JIT Task/Context/Native lane | `W3` | FDE-02；FDE-04；BC08 | task-context-contract.json；native-host-receipts/ | 完整但精簡 Task Context 與真 Native worktree/child receipt | FDE-07；FDE-12 |
| `FDE-06` | SBB→TRC authorized tool | `W3` | FDE-01；BC05 | trc-qualification-matrix.tsv；tools-register.json | 同一 design decision digest，tool pin/probe/qualify/consumer；無 grant 不安裝 | FDE-07；FDE-12；E07 |
| `FDE-07` | Native execute business behavior | `W3` | FDE-03；FDE-04；FDE-05；FDE-06 | execute-case-ledger.jsonl；behavior-readback/ | Working end-to-end business behavior + minimum safe harness；真實 effect | FDE-08；FDE-10；FDE-11；FDE-12 |
| `FDE-08` | Assure exact-set & parser A1/A2 | `W4` | FDE-04；FDE-07；BC06 | assurance-tracking.tsv；parser-fix-proposal.diff；raw-attacks/ | current subject exact-set；A1/A2 full positive/negative regression | FDE-09；FDE-10；FDE-12 |
| `FDE-09` | Fresh review / ABAR / FSAR | `W4` | FDE-08；CORE-07；BC11 | review-handoff.json；review-attacks.jsonl | fresh independent reviewer receipt/false-skip deny；ABAR 前置、FSAR 施工後 | FDE-10；FDE-12 |
| `FDE-10` | Deliver install / LKG / rollback | `W4` | FDE-07；FDE-08；FDE-09 | delivery-trace.jsonl；install-readback.json；rollback-receipt.json | 真已安裝入口 invocation + rollback/LKG raw；package-only 不合格 | FDE-11；FDE-12；E11；E12 |
| `FDE-11` | Verified prefab / bounded repair / CEE | `W5` | FDE-03；FDE-07；FDE-10；K10 | prefab-validity.jsonl；cee-descriptive-ledger.json | 正/負/expiry/consumer prefab；bounded repair；CEE 描述性 ledger | FDE-12；E10 |
| `FDE-12` | Whole-stack research handoff | `W5` | FDE-01；FDE-02；FDE-03；FDE-04；FDE-05；FDE-06；FDE-07；FDE-08；FDE-09；FDE-10；FDE-11；CORE-12；K12；BC12 | canonical-fde-research.md；risk-register.tsv；handoff-manifest.json | single AMBP handoff + 106 outcomes preservation + remote readback 邊界；完整研究整合 | R0-18；Compiler/ABAR；E08；E11；E12 |

### 4.5 CORE CORE-01–CORE-12（12）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `CORE-01` | Authority/Capability inventory | `W1` | — | Authority/Capability inventory | source refs + consumer + negative case；缺失 HOLD | CORE-02；CORE-03；CORE-05；CORE-12 |
| `CORE-02` | Native overlap register | `W1` | CORE-01 | Native overlap register / KEEP-MERGE-RETIRE register | 比對 Commander call site、native 對應與 deterministic 替代；反證+consumer | CORE-04；CORE-09；CORE-12；FDE-02 |
| `CORE-03` | Lifecycle contract | `W1` | CORE-01 | Lifecycle contract / state transition table + sole terminal proof | 追蹤 Goal/Plan/Grant/Lease/Effect/Mission；每邊 guard/raw；負例 direct accept/resume reset | CORE-04；CORE-06；CORE-07；CORE-10；CORE-12；FDE-04 |
| `CORE-04` | Planning boundary | `W2` | CORE-02；CORE-03 | Planning boundary decision / single PlanRevision contract | 讀 plan_registry import/revise/activate，測 stale CAS、DAG cycle、scope overlap、局部 invalidation | CORE-09；CORE-10；CORE-12 |
| `CORE-05` | Host qualification | `W2` | CORE-01 | Host qualification matrix / raw hash | 記錄 Codex/provider/model/version、child spawn/join、sandbox、worktree overlap | CORE-06；CORE-08；CORE-09；CORE-11；CORE-12 |
| `CORE-06` | RRR profile | `W3` | CORE-03；CORE-05 | Research Review Profile / ADMITTED_FOR_AMBP 或 HOLD | research subject/criteria/authority/evidence binding，缺來源/反證/consumer/feasibility 反例 | CORE-07；CORE-12 |
| `CORE-07` | ABAR profile | `W3` | CORE-03；CORE-06 | Blueprint Review Profile / construction pre-admission | Compiler 四 PACK/六 payload、OIRP、SBB、DAG、Oracle、rollback 與 stale receipt | CORE-08；CORE-12；FDE-09 |
| `CORE-08` | FSAR/Task consolidation | `W3` | CORE-05；CORE-07 | Review consolidation decision；Task/Phase 與 FSAR 分層 | full outcome universe、raw footer A1/A2、maker separation 與共用 reviewer profile | CORE-10；CORE-12 |
| `CORE-09` | JIT composition | `W4` | CORE-02；CORE-04；CORE-05 | 七職責適用矩陣、consumer receipt、退場條件 | 比 context/skill/prefab/trajectory/TRC；測 stale prefab、漏約束、無 consumer | CORE-11；CORE-12 |
| `CORE-10` | Recovery/invalidation | `W4` | CORE-03；CORE-04；CORE-08 | 最早受影響 stage graph／minimal recovery contract | 追蹤 round_guard/effects；模擬 UNKNOWN/NOT_APPLIED/crash/resume/三輪兩策略 | CORE-11；CORE-12 |
| `CORE-11` | Convergence register | `W4` | CORE-05；CORE-09；CORE-10 | CEE descriptive ledger；cost/recovery/complexity register | 同 host/model/task/budget 比較 Native/r12/candidate，計全 token/calls/wall/retries/accepted；缺 telemetry=null | CORE-12 |
| `CORE-12` | SBB/fresh review/AMBP handoff | `W5` | CORE-01；CORE-02；CORE-03；CORE-04；CORE-05；CORE-06；CORE-07；CORE-08；CORE-09；CORE-10；CORE-11 | 唯一 canonical report section＋AMBP candidate requirements；Final Engineering Decision | 整合 CJ40/18 gates/36 tests/反證/CR；提交 R0-10 decision 與全域 fresh RRR | R0-18；FDE-12；E11；E12 |

### 4.6 Engineering E01–E12（12）

| ID | Name | Wave | Depends on | Outputs | Exit／PASS | Downstream |
|---|---|---|---|---|---|---|
| `E01` | Baseline+Migration | `E-DAG-L0` | — | AGENTS.md；core；AES.lock.json；AMBP | 106 outcomes / historical bytes preserved；new CR active；基準/相容遷移完成 | E02；E04；E11；E12 |
| `E02` | Thin Commander | `E-DAG-L1` | E01 | src；aes；orchestrator.py；capability_routing.py | no second scheduler；deterministic routing rejects invalid input | E03；E08；E09；E11 |
| `E03` | Native PLAN & Review | `E-DAG-L2` | E02 | plan_registry.py；delegation.py；.codex；agents | one active plan；PLAN proposal not writer；fresh reviewer readonly | E08；E09；E11 |
| `E04` | Shared knowledge | `E-DAG-L1` | E01 | AES-KB；PKW existing approved location | source hash/version/ACL + raw retained；無第二 KB/DB | E05；E06；E11 |
| `E05` | CKRS/AIKD | `E-DAG-L2` | E04 | AES-CKRS sanctioned candidate copy；ckrs_bridge.py | 6 capabilities + provenance/invalidation + no fake QMD；source binding 一致 | E06；E10；E11 |
| `E06` | OIRP/AMBP vNext | `E-DAG-L3` | E04；E05 | AES-PA-ASES Compiler sanctioned candidate copy | four PACK exact；delta、two-way trace、backward import；六 payload 相容 | E07；E08；E11 |
| `E07` | SBB/Tool | `E-DAG-L4` | E06 | SBB existing implementation + tool_realization.py | Design Decision→TRC real qualified/consumed；同 digest 雙 consumer | E08；E11 |
| `E08` | FDE Execute/Assure/Deliver | `E-DAG-L5` | E03；E06；E07 | AES-PA-ASES FDE sanctioned candidate copy | true task effects/tests/install/rollback；A1/A2 與真入口證據 | E09；E10；E11 |
| `E09` | RCA/Recovery | `E-DAG-L6` | E03；E08 | round_guard.py；plan_registry.py；full_scope.py | no reset、reconcile、minimal invalidation；UNKNOWN blocked | E10；E11 |
| `E10` | Prefab/RSI | `E-DAG-L7` | E05；E08；E09 | approved AES-KB；skills refs；loop_audit.py | qualified reuse、expired refusal、negative applicability、rollback、consumer | E11 |
| `E11` | Native E2E/Full Regress | `E-DAG-L8` | E01；E02；E03；E04；E05；E06；E07；E08；E09；E10 | tests；real raw evidence；new fresh FSAR | representative tasks + 106 inherited closure + real host raw 或誠實 LIMITED；fresh FSAR | E12 |
| `E12` | Packaging/Release | `E-DAG-L9` | E11 | plugin-dist；release；gpt-upgrade-*；manifest | clean install/CI/readback/new authorized tag；remote readback 同 SHA；另行 release grant | Owner / delivery receipt |

> `E-DAG-L*` 是由討論 §28.1 明列的 E01–E12 主要依賴推導之拓撲深度（討論未指定固定施工 wave；不是 delivery round 或硬 barrier）。FDE 藍圖 W1–W5 與 FDE 研究計劃 W0–W4 的 alias 保留在 JSON。

## 5. Anti-Degradation Rules（ADR-01..ADR-30）

| ID | 規則 | 不允許的降級／替代 | 執行點 |
|---|---|---|---|
| `ADR-01` | 不得把必要範圍、套件或義務降級為 OPTIONAL/DEFER/NOT_APPLICABLE；任何例外須具名證據與 Owner CR，且最終 AMBP 不得遺漏任何必要套件。 | 以 MVP、切片或研究稿代替完整 AMBP；未經 Owner CR 刪除必要義務 | G01/G02、ABAR、Owner CR |
| `ADR-02` | 唯一權威：Main 是唯一 canonical writer；同一時間只有一個 ACTIVE Native Plan；唯一終態是 orchestrator.verify_accept(MISSION)。 | Child/Reviewer/Commander 直寫 canonical state；第二 ACTIVE Plan 或第二終端 | PlanRegistry CAS、orchestrator、FSAR |
| `ADR-03` | 不得新增第四 Runtime、第二 Planner/Scheduler、第二 Mission/Effect/Evidence DB 或第二 SSOT；外部框架只能借模式或經 SBB/TRC 授權作為條件式工具。 | 以 LangGraph/CrewAI/AutoGen/Temporal/Agents SDK 取代 Native 執行；新建常駐 Commander/Planner/Reviewer Runtime | SBB、TRC、複雜度收斂 |
| `ADR-04` | RRR、ABAR、FSAR 是不同主體、時點與判準，不可互相代簽；必須 fresh、獨立、同 digest、唯讀快照；Reviewer 只能出 receipt 不能自修或宣告終態。 | 以 FSAR 替代施工前 ABAR 或研究 RRR；同作者、stale digest、自簽 PASS | RRR/ABAR/FSAR profiles、fresh reviewer |
| `ADR-05` | 施工 Grant 必須同時綁定有效 Owner 授權、current AMBP digest、CKRS/SBB 消費、fresh ABAR、exact Oracle 與 current Plan；缺任一項即 HOLD/BLOCK_CONSTRUCTION。 | 文件存在即放行；跳過 CKRS/SBB 或 ABAR 直接發 Grant | orchestrator grant、PlanRegistry |
| `ADR-06` | 保留 106 個 committed outcomes 分母（14 active＋92 inherited）；v1 新 REQ/AC 只能 additively mapping，不可縮分母、重複計數或以 14/舊 22 cases 冒充全部。 | 以子集或舊 r12 結果證明 v1 全部完成；刪除歷史 outcomes 以取得綠燈 | FSOC、Oracle Lock、FSAR |
| `ADR-07` | Native 子代理與 worktree 必須真存在；最多 3 個 active children，4 lane 按 3+1 分波；TOML、Python thread、同進程並列不得冒充原生隔離或時間重疊。 | 以 fixture/thread/TOML 文字假裝 Native child 或唯讀 ACL；超額 fan-out 或同檔並寫 | host_adapter、delegation、CORE-05 |
| `ADR-08` | Host evidence 必須誠實：本地證據為 TEST_ENV_ONLY、host_authenticity_verified=false；無真 host/model/provider/version/raw 時只能 LIMITED 或 PORTABLE_EXECPLAN_FALLBACK_LIMITED，不得宣稱 host attested 或 Native E2E PASS。 | fixture 冒充 host raw；local ACCEPT 升格 host signature 或 J5 | host_adapter、FSAR、release claim ceiling |
| `ADR-09` | Effect/UNKNOWN 必須 fail-closed：穩定 effect ID，UNKNOWN=BLOCK_RECONCILE，先對賬；只有確定 NOT_APPLIED 才允許一次重試，禁止盲重送或重放 APPLIED。 | UNKNOWN 盲重試；以新 attempt ID 掩蓋未知副作用 | effects_v2、RoundGuard、FDE-04 |
| `ADR-10` | 有限預算不得被 reset/改名繞過：max_delivery_rounds=3、同根因 max strategies=2、reset_on_resume=false；每輪達標即早停，超限保留 LKG/checkpoint 並 BLOCKED/LIMITED。 | 改名 Mission 或 resume 重置輪數/策略數；以重複 review/retry 假裝新根因 | RoundGuard、FDE bounded repair |
| `ADR-11` | SBB 只做設計期選型，不安裝；TRC 真安裝/啟用需 Grant/lease/fence，且有 pinned version/license/security/probe/consumer/rollback/exit；缺任一即 NAMED/SELECTED/HOLD，不得自動升級 @latest 或以 stars 決策。 | selected=true 當 installed/qualified；安裝未經 SBB/TRC/Grant 的新工具 | SBB、TRC、FDE Execute |
| `ADR-12` | 一份 SBB decision 只允許同一 immutable decision ID/digest 給 Compiler design（PACK03/04）與 FDE TRC 雙消費；FDE 不得自行二次選型或替換，legacy reader 須相容。 | Compiler 與 FDE 各自重選不同工具；dirty 文字投影冒充 SBB_DECISION | Blueprint Compiler、FDE TRC |
| `ADR-13` | Raw 原文/證據不可被摘要或編譯知識取代；保留 Raw→Structural→Semantic→JIT 四層與 source/合格群/正文三分母；未有 replacement 資格不得宣告 AIKD/LLM Wiki 可替代 raw。 | 以 AIKD 摘要或 LLM Wiki 取代 raw；把 Raw/Semantic/正文分母混算 | CKRS/AIKD、AES-KB、OIRP |
| `ADR-14` | Material claim 需兩個真獨立 origin、精確原句、版本/日期與語義對齊；同源鏡像、轉載、教程重錄不算雙源；高風險/決策翻轉須 O6 challenge，缺失記 INSUFFICIENT/CR_OPEN。 | 同源鏡像/重錄充當第二獨立來源；單一引用或搜尋命中冒充 VERIFIED | Evidence Verification、RRR/ABAR |
| `ADR-15` | QMD/embedding/index 未真配置或超時不得宣告 hybrid PASS：缺模型/未配置為 NOT_CONFIGURED，逾 15s deadline 回 FALLBACK_LEXICAL；lexical、fallback、true no-match 必須區分。 | capabilities configured 當 QMD ready；timeout 後標 HYBRID PASS 或把未配置寫 NO_MATCH | CKRS Knowledge Search、K05 |
| `ADR-16` | 不得以 242/242 標題索引、45/45 REQ 數、report-audit 結構 PASS、pytest 綠燈或 manifest 檔數宣稱語義完成／研究完成／正式版完成。 | 結構稽核 PASS 冒充 semantic VERIFIED；REQ/檔案數或綠燈冒充完整成果 | CKRS evidence/RRR、BC01、FDE Assure |
| `ADR-17` | Oracle Lock 與 independent expected 不可為取得綠燈而修改；exact-case set、negative/edge、raw/exit/subject 同件；修 A1/A2 parser 時同時保留 false-accept 與 false-reject 負例，不得縮分母或 skip。 | 改 expected、省略 fail/skip 或只收 success 摘要；用窄 regex 掩蓋 A1/A2 任一方 | FSOC、Oracle Lock、FDE Assure |
| `ADR-18` | CEE 只能 DESCRIPTIVE_ONLY；缺 telemetry 記 NOT_MEASURED/null 不可補 0；不得將相對優勢、外部 benchmark 或作者自報 % 當 release superiority gate。 | 以 CEE 或外部 benchmark 設相對優勢硬門檻；缺測填 0/宣稱節省倍數 | CEE、R0-17、Release Gate |
| `ADR-19` | AMBP CREATE/REVISE 必須有 CKRS+SBB 適用性與被 Compiler 消費的收據；僅同 scope/version/digest 的有效研究可重用，無新技術時允許 REUSE_NATIVE/NO_NEW_TOOL，但不得略過適用性判定或每次強制 full research。 | 無研究/無 SBB 直接凍結架構；沿用 stale research 或強制 all-on full R0 | OIRP/Compiler、capability routing、CORE-06/07 |
| `ADR-20` | Verified Prefab/RSI 僅限有 version、scope、negative applicability、expiry、ACL、consumer、rollback 的可驗證程序；一次成功不通用，來源/環境變更必須失效，不得無界自我改寫 Oracle/Skill/規範。 | 單次成功升格通用 Prefab；無界自我改寫自動升 Skills 或覆寫 Oracle | AES-KB、EDL、JIT-04/07、E10 |
| `ADR-21` | 重型工具不得預設全開：GraphRAG/LLM Wiki/向量或 Graph DB/tree-sitter/SCIP/Docling/MinerU/Playwright 等只在真實缺口、domain/consumer、SBB/TRC 資格成立時 JIT 啟用；QMD/ripgrep/native exact 先行。 | 因熱度或教學推薦預裝服務/套件；無 layout/API/UI 缺口仍安裝 parser/Playwright/GraphRAG | SBB、TRC、JIT Routing |
| `ADR-22` | CI/供應鏈邊界不得放寬：既有 job/required check identity 與 SHA-pinned Actions、contents:read 保留；不得為工具導入/行銷自動改 ruleset、加 token、洩漏 secret、push/tag/release；私有 repo Scorecard 或 optional provenance 不強制。 | 改名/覆寫 required check 或自動 push/tag/release；為 Scorecard/attestation 加權限或洩漏秘密 | GitHub Actions、zizmor、secret_scan、E11/E12 |
| `ADR-23` | 真唯讀/隔離需要 host、sandbox、OS/ACL、worktree、child ID 與 raw receipts 證據；TOML 描述、UI 同意、thread_id 命名空間或 prompt 都不能取代 Grant/ACL/fence；stale review/grant 必須失效。 | TOML 文字或 thread_id 當 OS ACL；不改受影響 Grant/Plan 仍沿用舊 PASS | host_adapter、delegation、PlanRegistry、review receipts |
| `ADR-24` | 歷史 tag/bytes/evidence 不可覆寫或 force-move；新版本用新 immutable tag/identity 與 additive schema；失敗只回退 candidate 到 LKG，rollback 也要有 Oracle/readback，不以 git reset 代替產品恢復。 | 改寫舊 v0.11/r12 證據、tag 或 bundle bytes；在 dirty tree 直接跑正式驗收 | E01/E11/E12、Release/rollback |
| `ADR-25` | 外部 benchmark、CVE/license 摘要、Thoughtworks Radar、GitHub Stars 或單一案例都只 SUPPORT，不得當本地效能/安全/採納證明；候選必須經官方 release/commit/license/安裝/卸載/consumer/負例。 | 以作者 %、雷達或 stars 取代本地 Qualification；以單一產業案例證明 AES 全棧有效 | R0-16、SBB、BC05/BC12 |
| `ADR-26` | 教程、ASR 與工具文件中的 token/精度/成本說法均 NOT_MEASURED，不得升為 SLO/Oracle/Gate；教程只用於 schema/checklist/negative seed，且重錄不重複計來源。 | 引用教程 3x/95%/70% 等無分母數字當驗收；以 ASR 命令/版本直接當 ABI | R0-16、AI 教程抽取、CEE |
| `ADR-27` | 變更按依賴與 subject 影響閉包失效：Owner/source/AMBP/Oracle/tool/host 變更會令受影響 claim、Plan/Task、grant、ABAR/FSAR、prefab 失效；只重做受影響部分，保留無關有效成果，禁止 stale 重用或無差別全域重審。 | source 已變仍沿用舊 PASS；每次變更全量重跑或直接沿用全部舊結果 | PlanRegistry、RRR/ABAR/FSAR、Prefab lifecycle |
| `ADR-28` | J5/宿主簽章、外部獨立評測、作品授權為 nonblocking optional；不得偷偷升為 release 阻斷，但也不得在缺證據時對外宣稱已驗 host attestation、正式 qualification 或 J5。 | 把 optional 外部評測/J5 當新硬 gate；無簽章卻聲稱 host attested | Release/claim ceiling、R0-15 |
| `ADR-29` | 不得建立第二通用 Evidence DB、Task Tracker、Oracle Registry 或探查 DB；新欄位/型別以現有 schema additive 擴充並保留 legacy reader/rollback，不能任意新增第七 Bundle member 或自建 DSL。 | 為新功能另建 state/evidence/oracle 資料庫；任意新增 AMBP bundle member 或無遷移強升 schema_version=2 | Compiler/BC06、AES state、CORE/CKRS |
| `ADR-30` | Prompt、AGENTS.md、Skill 文字與 UI 核准不是執行時 Gate/Grant；不得 bypass permissions、繞過 ACL/沙箱或以自我宣告 PASS 終結流程，必要流程必須有 schema/negative tests/raw receipts。 | prompt-only 或 bypass 權限當工程管制；以 Reviewer/Model 自認完成取代 receipt | policy/runtime gates、host adapter、FSAR |

重點硬門檻：
- **不減範圍**：R0-01..18、E01..12、K01..12、BC01..12、FDE-01..12、CORE-01..12 全部必要；任何 `OPTIONAL/DEFER/NOT_APPLICABLE` 須具名證據與 Owner CR。
- **單一權威**：Main 唯一 canonical writer、唯一 ACTIVE Plan、唯一 `verify_accept(MISSION)` 終態；RRR/ABAR/FSAR 不可互代或自審。
- **Native-first**：不新增第四 Runtime/Planner/Scheduler/DB；LangGraph、CrewAI、AutoGen、Temporal、Agents SDK 等不得作第二 scheduler；真 subagent/worktree 需 raw，≤3 active children、4 lane 3+1。
- **Grant/TRC**：SBB 只選型不安裝；同一 SBB digest 給 Compiler＋FDE TRC；Grant/lease/fence 前置，UNKNOWN 先 reconcile，穩定 effect ID。
- **證據/誠信**：Raw 不可被摘要/Wiki 取代；兩真獨立來源＋原句＋語義對齊；缺 model 的 QMD 只能 FALLBACK；CEE 描述性、缺測 null；106 分母保留 14＋92；無真 host raw 不得宣稱 host attested。
- **歷史/交付**：不改寫歷史 tag/bytes/證據；新 immutable tag；rollback 也要 Oracle/readback；不得為工具或熱度改 required checks/ruleset。

## 6. Not Covered／Open Gaps

| ID | Scope | State | Reason | Next gate |
|---|---|---|---|---|
| `NC-01` | R0-16 全 242 AI 教程逐條語義採用矩陣 | OPEN / LIMITED | 現有研究只完成 242 條機械索引、關鍵詞掃描與 58 條高訊號抽取；未完成逐 SRC disposition、官方/雙源/exact locator 語義裁決。 | R0-16；先補 4 條缺少子義務映射，再由 R0-18 fresh RRR 審查。 |
| `NC-02` | AIKD 原始 ZIP、45 REQ、32 drift、NRTV 原件與真實替換資格 | OPEN / MISSING | 原始 AIKD ZIP/NRTV/獨立人類抽核原件未掛載；結構 PARTIAL_PREVIEW 不等於語義 replacement。 | R0-07 / K03 / K04 / K12；不得以摘要重建原件。 |
| `NC-03` | 真 Codex + DeepSeek V4.1 Flash 1214 host raw、native child/worktree/time overlap、CEE telemetry | NOT_RUN / LIMITED | 本輪無真 host raw、provider token/cost trace、matched Native/r12/candidate 或 held-out telemetry；全部 NOT_MEASURED。 | R0-03/R0-17、CORE-05/CORE-11、FDE-05/FDE-11；真 host 證後才可升 claim。 |
| `NC-04` | v1 RRR/ABAR/FSAR、Release、clean install/rollback、remote readback | NOT_RUN | 研究藍圖與計畫為候選；v1 ABAR/FSAR/runtime 尚未實施，無新 Owner CR/Grant/Release，r12 FSAR 不可借作 v1。 | R0-18 fresh RRR→Compiler AMBP→ABAR→E11/E12→Owner release grant。 |
| `NC-05` | PA Blueprint 0.5.0 / FDE 0.4.0 exact source/runtime/tests/ZIP 與版本標籤一致 | OPEN P0 / INSUFFICIENT | 本地可驗 bytes 為 Blueprint 0.4.0、FDE 0.2.0；mounted 0.5.0/0.4.0 僅 metadata；lock label 與 ZIP hash 不一致；compiler.py 仍 dirty。 | BC01/FDE-01：先釘 exact source/commit/tree/tests/ZIP；不得在 dirty tree 跑正式驗收。 |
| `NC-06` | CKRS product pin 0.6.0 vs mounted 0.7.0 binding、QMD 三模型、Evidence/RRR runtime | OPEN P0 / BLOCKED_DEPENDENCY | AES doctor 回 BINDING_MISMATCH；QMD binary probe 成功但 embeddinggemma/qmd-query-expansion/qwen3-reranker missing；RRR/ABAR profile 未實作。 | K01/K05/K09/K11、CORE-06/07；修 pin/contract tests/真 consumer 後重驗。 |
| `NC-07` | Windows path/symlink/TOCTOU、封裝安裝、規則集/CI 遠端讀回 | OPEN | 現有研究未取得遠端 ruleset/required checks 完整 readback，且 Windows 隔離/路徑/TOCTOU 與新版本 release 尚待 E11/E12 實證。 | R0-02、CORE-05、FDE-10、E01/E11/E12；保留既有 validate job identity。 |
| `NC-08` | 第三方工具（QMD/Docling/MinerU/MarkItDown/GraphRAG/tree-sitter/SCIP/Playwright/SLSA/Scorecard 等）的 official release、license、CVE、90 日修復速度、Windows install/uninstall 與本地 probe | NOT_MEASURED / EXTERNAL_HOLD | 來源多為搜尋表面/附件引用（SEARCH_SURFACED + ATTACHMENT_CITED）；未取得完整官方 bytes/pin/probe/consumer。 | R0-10/R0-16、BC05/BC12、FDE-06；依 SBB→TRC Named→Selected→Qualified→Active→Consumed 逐項處理。 |
| `NC-09` | 歷史研究論文/基準之外的完整參考文獻庫 | SUPPORT_ONLY / OUT_OF_TOOL_REGISTRY | 本 lane 只把直接影響工具/方法/標準處置的具名研究與基準納入 SUPPORT_ONLY；未把所有參考書目、新聞與轉載列為工具項，且未將其提升為本地驗證。 | R0-16 全來源語義矩陣與官方 primary-source 核對；不得以 SUPPORT_ONLY 作 Gate/Oracle。 |
| `NC-10` | 本 lane 的寫入邊界與未執行工作 | READ_ONLY_RESEARCH | 只新增本 lane 的 Markdown 與 JSON 兩個檔案；未修改 AES/AES-CKRS/AES-PA-ASES/其他研究檔，未安裝、未 push、未執行新測試或修改任何 canonical state。 | 交 Main 整合到 AMBP registry/requirements 與後續 reviewer。 |

## 7. 機器驗證摘要

- JSON parse：OK；頂層 keys＝`kind, tools, workstreams, anti_degradation_rules, not_covered`。
- Tools：189；重複 id 0；空 source_refs 0；未宣告 disposition 0。
- Workstreams：78；R0 18／CKRS 12／BC 12／FDE 12／CORE 12／ENGINEERING 12；重複 id 0；depends_on 均指向已列工作包。
- Rules：30；工具所引用 ADR 均存在。
- 產物：`lane-tools-workstreams.json`、`lane-tools-workstreams.md`。
