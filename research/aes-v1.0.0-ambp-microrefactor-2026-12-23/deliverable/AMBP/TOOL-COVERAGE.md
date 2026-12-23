# Tool / Technology / Workflow Coverage & Anti-Degradation

- Registry: `TOOLCHAIN-REGISTRY.json` (229 named items).
- Mandatory toolchain: OpenSpec 2.4.1, mise 2026.12.14, REA 7.2.0, zizmor 1.33.1, Node 24.24.0, Python 3.11.9, pytest 9.1.1, Git 2.53.0. Required target: 8/8 qualified+consumed or CR replacement; **current v1 receipts: pending/absent (only r12 baseline evidence exists; not a v1 qualification claim)**.
- JIT_ON_DEMAND: no preinstall; trigger + grant + probe + consumer receipt + rollback.
- CANDIDATE_EVAL: SBB + scope + authorization + objective evaluation; never silently mandatory.
- REJECTED anti-patterns are fail-closed negative tests.

| ID | Name | Category | Disposition | Consumer | Req | Rule |
|---|---|---|---|---|---|---|
| codex-native | Codex Native（Goal / Plan / Tasks / Tools / Skills） | native_host | ACTIVE_REQUIRED | Main; CORE; BC; FDE; E02/E03 | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-122 | ADR-02；ADR-03；ADR-07 |
| native-subagents | Native Subagents / Custom Agents | native_capability | ACTIVE_REQUIRED | Main; PLAN; CKRS Research; FDE Execute; Reviewer | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-122 | ADR-07；ADR-08；ADR-23 |
| git-worktree | Git worktree | tool | ACTIVE_REQUIRED | Main; FDE Execute; Reviewer; E01/E03/E08/E11 | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-112,REQ-AES-119 | ADR-07；ADR-23；ADR-24 |
| codex-skills | Codex Skills / Plugin Skills | skill_mechanism | ACTIVE_REQUIRED | Codex Host; CKRS; AES; PA-ASES; FDE | REQ-AES-108,REQ-AES-109,REQ-AES-119,REQ-AES-122 | ADR-03；ADR-19；ADR-21 |
| skill-progressive-disclosure | Skill Progressive Disclosure | methodology | ACTIVE_REQUIRED | JIT-02 Skill; CKRS Skills; BC08 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-21；ADR-26；ADR-30 |
| agents-md | AGENTS.md | workflow_artifact | ACTIVE_REQUIRED | Main; All plugins; E01/E11 | REQ-AES-107,REQ-AES-108,REQ-AES-109 | ADR-30；ADR-26 |
| mcp | Model Context Protocol (MCP) | protocol | CANDIDATE_EVAL | JIT Tool Integration; CKRS; FDE | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-21；ADR-22；ADR-30 |
| deepseek-v4.1-flash-1214 | DeepSeek V4.1 Flash 1214 + Codex Host | host_model | ACTIVE_REQUIRED | R0-03; CORE-05; FDE-05; CEE | REQ-AES-108,REQ-AES-111,REQ-AES-122,REQ-AES-123 | ADR-08；ADR-18；ADR-23 |
| openspec | OpenSpec 2.4.1 | mandatory_toolchain | ACTIVE_REQUIRED | Compiler; PLAN LANE; FDE; CKRS | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-112,REQ-AES-119 | ADR-02；ADR-03；ADR-21 |
| mise | mise 2026.12.14 | mandatory_toolchain | ACTIVE_REQUIRED | AES Toolchain; E01; E07; E11 | REQ-AES-107,REQ-AES-108,REQ-AES-111 | ADR-11；ADR-24 |
| rea | REA 7.2.0 | mandatory_toolchain | ACTIVE_REQUIRED | FDE RCA; CKRS; OIRP research input | REQ-AES-107,REQ-AES-108,REQ-AES-110,REQ-AES-111 | ADR-11；ADR-21；ADR-25 |
| zizmor | zizmor 1.33.1 | mandatory_toolchain | ACTIVE_REQUIRED | CI Security; E11; E12 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-22；ADR-11 |
| nodejs | Node.js 24.24.0 | mandatory_toolchain | ACTIVE_REQUIRED | AES Toolchain; CI; Release tooling | REQ-AES-107,REQ-AES-108 | ADR-11；ADR-22 |
| python | Python 3.11.9 | mandatory_toolchain | ACTIVE_REQUIRED | AES Core; CKRS; Compiler; FDE; Tests | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-11；ADR-21；ADR-25 |
| pytest | pytest 9.1.1 | mandatory_toolchain | ACTIVE_REQUIRED | FDE Assure; Oracle/FSAR; CI; E11 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-16；ADR-17 |
| git | Git 2.53.0 | mandatory_toolchain | ACTIVE_REQUIRED | AES; E01; E11; E12 | REQ-AES-107,REQ-AES-108,REQ-AES-111 | ADR-11；ADR-24 |
| sqlite | SQLite / AES state DB | datastore | ACTIVE_REQUIRED | Orchestrator; PlanRegistry; RoundGuard; TRC | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-02；ADR-29；ADR-03 |
| python-stdlib | Python stdlib / unittest / ast | toolkit | ACTIVE_REQUIRED | CKRS; Compiler; FDE; Tests | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-110,REQ-AES-111,REQ-AES-118 | ADR-03；ADR-21 |
| powershell | PowerShell | automation_shell | ACTIVE_REQUIRED | Main; FDE Deliver; E01/E11/E12 | REQ-AES-107,REQ-AES-108,REQ-AES-111 | ADR-08；ADR-22；ADR-24 |
| github-actions | GitHub Actions | ci_service | ACTIVE_REQUIRED | CI; E11; E12; Release | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-115 | ADR-22；ADR-24；ADR-25 |
| secret-scan | secret_scan（AES 既有 secret scan） | security_tool | ACTIVE_REQUIRED | Deliver; E11; E12; Release | REQ-AES-107,REQ-AES-108,REQ-AES-111,REQ-AES-118 | ADR-22；ADR-24 |
| github-releases-tags | Git Tags / GitHub Releases | delivery_service | ACTIVE_REQUIRED | E12; Release; Delivery | REQ-AES-107,REQ-AES-108 | ADR-22；ADR-24 |
| github-artifacts | GitHub Actions workflow artifacts / JUnit XML | artifact_service | ACTIVE_REQUIRED | FDE Assure; CI; E11 | REQ-AES-108,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-16；ADR-17 |
| github-rulesets | GitHub Branch Protection / Ruleset / Required Checks | governance_service | ACTIVE_REQUIRED | Release Governance; CI; E11/E12 | REQ-AES-107,REQ-AES-108 | ADR-22；ADR-24 |
| sdd | Spec-Driven Development (SDD) | methodology | ACTIVE_REQUIRED | OIRP; Compiler; PLAN; FDE | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-02；ADR-19；ADR-18 |
| spec-kit | GitHub Spec Kit | framework | SUPPORT_ONLY | OIRP/Compiler method reference | REQ-AES-109,REQ-AES-112 | ADR-03；ADR-21；ADR-25 |
| codexspec | CodexSpec | framework | SUPPORT_ONLY | SBB research | REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| bmad | BMAD Method | framework | SUPPORT_ONLY | SBB research | REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| kiro | Kiro / Kiro Subagent | service | SUPPORT_ONLY | SBB research; R0-16 | REQ-AES-109,REQ-AES-110,REQ-AES-111 | ADR-21；ADR-25；ADR-26 |
| superpowers | Superpowers | skill_framework | CANDIDATE_EVAL | Skills SBB; CORE/BC method reference | REQ-AES-109,REQ-AES-110,REQ-AES-111,REQ-AES-119 | ADR-21；ADR-22；ADR-25 |
| matt-pocock-skills | Matt Pocock Skills | skill_pack | CANDIDATE_EVAL | Skills SBB; R0-16 | REQ-AES-109,REQ-AES-110,REQ-AES-111 | ADR-21；ADR-22；ADR-25 |
| agent-spec | Agent-spec 1.4.0 | tool | CANDIDATE_EVAL | OIRP/AMBP SBB research | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-25；ADR-21 |
| ears | EARS（Easy Approach to Requirements Syntax） | standard_method | JIT_ON_DEMAND | AMBP PACK02; OIRP/Compiler; BC07 | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-01；ADR-21；ADR-19 |
| bdd-gherkin | BDD / Gherkin | standard_method | JIT_ON_DEMAND | AMBP PACK02/PACK04; BC07; FDE Assure | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-19 |
| cucumber-runtime | Cucumber Runtime（強制全案使用） | test_framework | NOT_APPLICABLE | 一般 AMBP 專案 | REQ-AES-109,REQ-AES-112 | ADR-01；ADR-21 |
| decision-tables | Decision Tables | methodology | JIT_ON_DEMAND | AMBP PACK02; Compiler; FDE Assure | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-19；ADR-21 |
| c4 | C4 Model | architecture_method | JIT_ON_DEMAND | AMBP PACK03; Compiler; BC07 | REQ-AES-109,REQ-AES-112 | ADR-21；ADR-19 |
| madr | MADR（Architecture Decision Records） | standard_method | JIT_ON_DEMAND | AMBP PACK03; Compiler SBB; BC07 | REQ-AES-109,REQ-AES-112 | ADR-12；ADR-21 |
| adr | Architecture Decision Record (ADR) | methodology | JIT_ON_DEMAND | Blueprint Compiler PACK03; BC05 | REQ-AES-109,REQ-AES-112 | ADR-12；ADR-29 |
| structurizr | Structurizr | tool | JIT_ON_DEMAND | AMBP PACK03 domain | REQ-AES-109,REQ-AES-112 | ADR-21；ADR-25 |
| mermaid | Mermaid | tool | JIT_ON_DEMAND | AMBP docs; Blueprint review | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-21；ADR-16 |
| openapi | OpenAPI | standard | JIT_ON_DEMAND | AMBP PACK03; FDE API Assure | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-19 |
| asyncapi | AsyncAPI | standard | JIT_ON_DEMAND | AMBP PACK03 domain | REQ-AES-109,REQ-AES-112 | ADR-21；ADR-19 |
| json-schema | JSON Schema | standard | JIT_ON_DEMAND | AMBP PACK03; BC06; validator | REQ-AES-109,REQ-AES-112 | ADR-21；ADR-17 |
| protocol-buffers | Protocol Buffers | standard | JIT_ON_DEMAND | AMBP PACK03 domain | REQ-AES-109,REQ-AES-112 | ADR-21；ADR-19 |
| jsonschema-python | jsonschema（Python） | library | JIT_ON_DEMAND | AMBP/PACK validator; CI | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-11；ADR-21 |
| ajv | Ajv | library | CANDIDATE_EVAL | AMBP/Node validator | REQ-AES-109,REQ-AES-111 | ADR-11；ADR-21 |
| spec-lens | SpecLens / Spec Validator | methodology | SUPPORT_ONLY | R0-16; Compiler/Assure research | REQ-AES-109,REQ-AES-110,REQ-AES-111 | ADR-25；ADR-26；ADR-18 |
| strictdoc | StrictDoc | tool | CANDIDATE_EVAL | Requirement traceability SBB | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-29 |
| doorstop | Doorstop | tool | CANDIDATE_EVAL | Requirement traceability SBB | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-29 |
| openfasttrace | OpenFastTrace | tool | CANDIDATE_EVAL | Requirement traceability SBB | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-29 |
| sphinx-needs | Sphinx-Needs | tool | JIT_ON_DEMAND | Docs/requirements domain | REQ-AES-109,REQ-AES-111,REQ-AES-112 | ADR-21；ADR-29 |
| prd-product-spec-chain | PRD→Product Spec→Architecture→Feature Spec/Plan/Tasks | workflow | SUPPORT_ONLY | R0-16; BC03/BC08 method input | REQ-AES-108,REQ-AES-110,REQ-AES-112 | ADR-21；ADR-26；ADR-30 |
| evals-first | Evals-first / Evals before implementation | methodology | SUPPORT_ONLY | FDE Assure; CEE | REQ-AES-111,REQ-AES-115,REQ-AES-123 | ADR-17；ADR-26；ADR-18 |
| review-checkpoints | 五階段 Review / 三維 Verify / 完成三查 | methodology | SUPPORT_ONLY | RRR/ABAR/FSAR checklist; CORE/BC | REQ-AES-109,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-04；ADR-30；ADR-26 |
| unittest | stdlib unittest / 現有 fixtures | testing_tool | ACTIVE_REQUIRED | FDE Assure; CI; E11 | REQ-AES-107,REQ-AES-108,REQ-AES-111,REQ-AES-118 | ADR-16；ADR-17 |
| pytest-xdist | pytest-xdist | testing_tool | JIT_ON_DEMAND | FDE Assure; CI | REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-17 |
| hypothesis | Hypothesis | testing_tool | JIT_ON_DEMAND | FDE Assure; Oracle design | REQ-AES-109,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-21；ADR-17 |
| schemathesis | Schemathesis | testing_tool | JIT_ON_DEMAND | FDE API Assure | REQ-AES-109,REQ-AES-111,REQ-AES-118 | ADR-11；ADR-21；ADR-17 |
| pact | Pact | testing_tool | JIT_ON_DEMAND | FDE API/Integration Assure | REQ-AES-109,REQ-AES-111,REQ-AES-118 | ADR-11；ADR-21；ADR-17 |
| playwright | Playwright | testing_tool | JIT_ON_DEMAND | FDE UI Assure; Native E2E | REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-21；ADR-17 |
| mutmut | mutmut | testing_tool | JIT_ON_DEMAND | FDE Assure; Oracle quality | REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-17；ADR-25 |
| stryker | Stryker | testing_tool | JIT_ON_DEMAND | FDE Assure; Oracle quality | REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-11；ADR-17；ADR-25 |
| mutation-testing | Mutation Testing | methodology | JIT_ON_DEMAND | FDE Assure; Oracle quality | REQ-AES-109,REQ-AES-111,REQ-AES-115,REQ-AES-123 | ADR-17；ADR-25；ADR-18 |
| junit-xml | pytest JUnit XML / 結構化測試報告 | report_format | JIT_ON_DEMAND | FDE Assure; CI; FSAR | REQ-AES-108,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-16；ADR-17 |
| oasdiff | oasdiff | testing_tool | JIT_ON_DEMAND | API compatibility check | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-11；ADR-21；ADR-17 |
| griffe | Griffe | testing_tool | JIT_ON_DEMAND | API compatibility check | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-11；ADR-21；ADR-17 |
| promptfoo | Promptfoo | evaluation_tool | JIT_ON_DEMAND | CEE descriptive diagnostics | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-18；ADR-11；ADR-21 |
| inspect-ai | Inspect AI | evaluation_tool | JIT_ON_DEMAND | CEE descriptive diagnostics | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-18；ADR-11；ADR-21 |
| deepeval | DeepEval | evaluation_tool | JIT_ON_DEMAND | CEE descriptive diagnostics; CKRS evaluator candidate | REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-18；ADR-11；ADR-21 |
| ragas | Ragas | evaluation_tool | CANDIDATE_EVAL | CKRS evaluation candidate | REQ-AES-107,REQ-AES-109,REQ-AES-123 | ADR-18；ADR-21；ADR-25 |
| trulens | TruLens | evaluation_tool | CANDIDATE_EVAL | CEE/CKRS eval candidate | REQ-AES-107,REQ-AES-109,REQ-AES-123 | ADR-18；ADR-21；ADR-25 |
| thoughtworks-specbench | Thoughtworks SpecBench | methodology | SUPPORT_ONLY | R0-17; CEE design reference | REQ-AES-108,REQ-AES-109,REQ-AES-123 | ADR-18；ADR-25；ADR-26 |
| specengineeringbench | SpecEngineeringBench | benchmark_method | SUPPORT_ONLY | R0-17; CEE; FDE Assure | REQ-AES-109,REQ-AES-115,REQ-AES-123 | ADR-16；ADR-17；ADR-25；ADR-18 |
| process-requirements-study | Coding Agents (Don't) Adhere to Process Requirements | research_study | SUPPORT_ONLY | Gate/RRR design; Runtime enforcement | REQ-AES-108,REQ-AES-109,REQ-AES-113,REQ-AES-115 | ADR-30；ADR-25；ADR-16 |
| specbench-repo-generation | SpecBench Repository Generation | research_study | SUPPORT_ONLY | CEE/Assure research | REQ-AES-110,REQ-AES-115,REQ-AES-123 | ADR-25；ADR-16；ADR-18 |
| termination-lag | Termination Lag | research_study | SUPPORT_ONLY | LOOP/stop design; FSAR | REQ-AES-108,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-08；ADR-16；ADR-25 |
| when-passing-checks-study | When Passing Checks Do Not Establish Completion | research_study | SUPPORT_ONLY | FDE Assure/Deliver; FSAR | REQ-AES-111,REQ-AES-115,REQ-AES-123 | ADR-16；ADR-17；ADR-25 |
| when-feedback-helps | When Does Feedback Help? | research_study | SUPPORT_ONLY | RoundGuard; FDE RCA | REQ-AES-108,REQ-AES-111,REQ-AES-118,REQ-AES-123 | ADR-10；ADR-25；ADR-18 |
| verification-guidance-study | From Verification Failures to Reusable Guidance | research_study | SUPPORT_ONLY | Prefab/RSI research | REQ-AES-108,REQ-AES-111,REQ-AES-119,REQ-AES-123 | ADR-20；ADR-25；ADR-21 |
| mutation-llm-study | Rethinking Mutation Testing for the LLM Era | research_study | SUPPORT_ONLY | Oracle/Assure research | REQ-AES-111,REQ-AES-115,REQ-AES-123 | ADR-17；ADR-25 |
| qmd | QMD 2.9.0 | search_tool | JIT_ON_DEMAND | CKRS Knowledge Search; K05; K06 | REQ-AES-107,REQ-AES-119,REQ-AES-128 | ADR-15；ADR-11；ADR-21 |
| qmd-model-stack | QMD models：embeddinggemma / qmd-query-expansion / qwen3-reranker | model_dependency | JIT_ON_DEMAND | QMD Hybrid; CKRS K05 | REQ-AES-107 | ADR-15；ADR-11 |
| ripgrep | ripgrep | search_tool | JIT_ON_DEMAND | CKRS Knowledge Search; FDE RCA; OIRP/Code search | REQ-AES-107,REQ-AES-108,REQ-AES-111,REQ-AES-118,REQ-AES-128 | ADR-15；ADR-21；ADR-13 |
| fd | fd | search_tool | JIT_ON_DEMAND | CKRS search candidate | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-11 |
| sqlite-fts5 | SQLite FTS5 | search_engine | CANDIDATE_EVAL | CKRS retrieval candidate | REQ-AES-107,REQ-AES-128 | ADR-15；ADR-21 |
| whoosh | Whoosh | search_engine | CANDIDATE_EVAL | CKRS retrieval candidate | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-25 |
| llama-index | LlamaIndex | framework | CANDIDATE_EVAL | CKRS/retrieval SBB candidate | REQ-AES-107,REQ-AES-111,REQ-AES-128 | ADR-03；ADR-21；ADR-25 |
| ragflow | RAGFlow | platform | CANDIDATE_EVAL | CKRS/AES-KB SBB candidate | REQ-AES-107,REQ-AES-111,REQ-AES-128 | ADR-03；ADR-21；ADR-25 |
| obsidian | Obsidian | knowledge_tool | CANDIDATE_EVAL | Knowledge authoring candidate | REQ-AES-107,REQ-AES-128 | ADR-13；ADR-21；ADR-29 |
| lightrag | LightRAG | graph_rag_framework | CANDIDATE_EVAL | CKRS conditional retrieval | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-13；ADR-25 |
| graphrag | GraphRAG | graph_rag_framework | CANDIDATE_EVAL | CKRS/AES-KB conditional retrieval | REQ-AES-107,REQ-AES-111,REQ-AES-128 | ADR-21；ADR-25；ADR-18 |
| raptor | RAPTOR | graph_rag_method | CANDIDATE_EVAL | CKRS graph retrieval candidate | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-13；ADR-25 |
| knowledge-graph | Knowledge Graph / Code Knowledge Graph | knowledge_method | CANDIDATE_EVAL | AES-KB; CKRS; FDE Code Intel | REQ-AES-107,REQ-AES-109,REQ-AES-119,REQ-AES-128 | ADR-21；ADR-13；ADR-29 |
| ontology | Ontology / OWL / 本體 | knowledge_method | CANDIDATE_EVAL | CKRS schema candidate; Domain knowledge | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-13；ADR-25 |
| rag | RAG（Retrieval-Augmented Generation） | methodology | JIT_ON_DEMAND | CKRS Knowledge Search; AES-KB | REQ-AES-107,REQ-AES-128 | ADR-13；ADR-14；ADR-18 |
| hybrid-retrieval | Hybrid Retrieval（BM25 + dense + RRF） | methodology | JIT_ON_DEMAND | CKRS retrieval router | REQ-AES-107,REQ-AES-128 | ADR-15；ADR-21；ADR-18 |
| llm-wiki | LLM Wiki / agent-native compiled wiki | knowledge_method | CANDIDATE_EVAL | AES-KB; CKRS AIKD candidate | REQ-AES-107,REQ-AES-110,REQ-AES-128 | ADR-13；ADR-18；ADR-25 |
| semantica | Semantica | ontology_service | CANDIDATE_EVAL | Knowledge/Ontology SBB candidate | REQ-AES-107,REQ-AES-110,REQ-AES-128 | ADR-21；ADR-25；ADR-26 |
| neo4j | Neo4j | graph_database | CANDIDATE_EVAL | Knowledge Graph candidate | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-29；ADR-13 |
| networkx | NetworkX | graph_library | CANDIDATE_EVAL | Knowledge Graph candidate | REQ-AES-107,REQ-AES-128 | ADR-21；ADR-29 |
| trustgraph | TrustGraph | graph_rag_service | CANDIDATE_EVAL | R0-16 research candidate | REQ-AES-107,REQ-AES-110 | ADR-21；ADR-25 |
| docling | Docling | document_parser | JIT_ON_DEMAND | CKRS parse pipeline; FDE docs domain | REQ-AES-107,REQ-AES-110,REQ-AES-111 | ADR-11；ADR-21；ADR-13 |
| mineru | MinerU | document_parser | JIT_ON_DEMAND | CKRS parse pipeline | REQ-AES-107,REQ-AES-110,REQ-AES-111 | ADR-11；ADR-21；ADR-25 |
| markitdown | MarkItDown | document_parser | JIT_ON_DEMAND | CKRS parse pipeline | REQ-AES-107,REQ-AES-110,REQ-AES-111 | ADR-11；ADR-21；ADR-25 |
| unstructured | Unstructured | document_parser | JIT_ON_DEMAND | CKRS parse pipeline | REQ-AES-107,REQ-AES-110,REQ-AES-111 | ADR-11；ADR-21；ADR-13 |
| paddleocr | PaddleOCR | ocr_tool | CANDIDATE_EVAL | Document OCR candidate | REQ-AES-107,REQ-AES-110 | ADR-21；ADR-25；ADR-26 |
| deepseek-ocr | DeepSeek OCR | ocr_model | CANDIDATE_EVAL | Document OCR candidate | REQ-AES-107,REQ-AES-110 | ADR-21；ADR-25；ADR-26 |
| tree-sitter | tree-sitter | code_intelligence | JIT_ON_DEMAND | FDE Code Intel; CKRS code search | REQ-AES-109,REQ-AES-111,REQ-AES-128 | ADR-11；ADR-21；ADR-25 |
| scip | SCIP | code_intelligence | JIT_ON_DEMAND | FDE Code Intel; CKRS code search | REQ-AES-109,REQ-AES-111,REQ-AES-128 | ADR-11；ADR-21；ADR-25 |
| gitnexus | GitNexus | code_intelligence | CANDIDATE_EVAL | FDE Code Intel SBB candidate | REQ-AES-109,REQ-AES-111,REQ-AES-128 | ADR-21；ADR-25；ADR-13 |
| ast-grep | ast-grep | code_intelligence | JIT_ON_DEMAND | FDE RCA; CKRS Code Search; Core tooling | REQ-AES-108,REQ-AES-111,REQ-AES-118,REQ-AES-128 | ADR-11；ADR-21；ADR-25 |
| serena | Serena | code_intelligence | CANDIDATE_EVAL | FDE Code Intel SBB candidate | REQ-AES-109,REQ-AES-111,REQ-AES-128 | ADR-21；ADR-25；ADR-11 |
| openssf-scorecard | OpenSSF Scorecard / Scorecard Action | security_tool | JIT_ON_DEMAND | CI/Security SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-22；ADR-11；ADR-25 |
| osv-scanner | OSV / OSV Scanner | security_tool | JIT_ON_DEMAND | Security/Supply-chain SBB | REQ-AES-109,REQ-AES-111 | ADR-11；ADR-21；ADR-25 |
| owasp-asvs | OWASP ASVS | security_standard | JIT_ON_DEMAND | Security requirements profile | REQ-AES-109,REQ-AES-111 | ADR-21；ADR-25 |
| owasp-genai | OWASP GenAI Security / LLM Top 10 | security_standard | JIT_ON_DEMAND | Security profile; AI domain | REQ-AES-109,REQ-AES-111 | ADR-21；ADR-25 |
| owasp-cicd | OWASP CI/CD Security Guidance | security_standard | JIT_ON_DEMAND | CI Security | REQ-AES-109,REQ-AES-111 | ADR-22；ADR-25 |
| sbom | SBOM | supply_chain_standard | JIT_ON_DEMAND | Deliver/Package; Supply Chain | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-118 | ADR-21；ADR-22；ADR-25 |
| cyclonedx | CycloneDX | supply_chain_standard | JIT_ON_DEMAND | Package/SBOM | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-118 | ADR-21；ADR-25 |
| spdx | SPDX | supply_chain_standard | JIT_ON_DEMAND | Package/SBOM | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-118 | ADR-21；ADR-25 |
| slsa | SLSA Provenance | supply_chain_standard | JIT_ON_DEMAND | Release/Delivery provenance | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-28；ADR-22；ADR-21 |
| sigstore | Sigstore | signing_service | CANDIDATE_EVAL | Release provenance candidate | REQ-AES-108,REQ-AES-115,REQ-AES-118 | ADR-28；ADR-22；ADR-25 |
| github-artifact-attestations | GitHub Artifact Attestations | signing_service | CANDIDATE_EVAL | Release provenance candidate | REQ-AES-108,REQ-AES-111,REQ-AES-115,REQ-AES-118 | ADR-28；ADR-22；ADR-25 |
| github-secure-use | GitHub Actions Secure Use | security_standard | ACTIVE_REQUIRED | CI/Security; E11/E12 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-22；ADR-11 |
| opentelemetry | OpenTelemetry | observability_standard | CANDIDATE_EVAL | Observability/CEE candidate | REQ-AES-108,REQ-AES-109,REQ-AES-123 | ADR-18；ADR-21；ADR-23 |
| devcontainers | Dev Containers | environment_tool | JIT_ON_DEMAND | Environment/Delivery candidate | REQ-AES-108,REQ-AES-111 | ADR-11；ADR-21 |
| winget | Winget | package_manager | JIT_ON_DEMAND | FDE Deliver Windows candidate | REQ-AES-108,REQ-AES-111 | ADR-11；ADR-21；ADR-22 |
| python-wheel | Python wheel | packaging_format | JIT_ON_DEMAND | FDE Deliver/Package | REQ-AES-108,REQ-AES-111 | ADR-21；ADR-08 |
| setuptools | setuptools | packaging_tool | ACTIVE_REQUIRED | Python packaging; E01; E12 | REQ-AES-107,REQ-AES-108 | ADR-24；ADR-11 |
| pypa-build | PyPA build | packaging_tool | JIT_ON_DEMAND | Python packaging | REQ-AES-108,REQ-AES-111 | ADR-11；ADR-24 |
| npm | npm / Node package tooling | packaging_tool | JIT_ON_DEMAND | Node packaging; E12 | REQ-AES-107,REQ-AES-108 | ADR-11；ADR-22 |
| release-please | release-please | release_automation | CANDIDATE_EVAL | Release automation candidate | REQ-AES-108,REQ-AES-118 | ADR-22；ADR-24；ADR-11 |
| keepachangelog | Keep a Changelog | standard_method | SUPPORT_ONLY | Release docs | REQ-AES-108,REQ-AES-111 | ADR-24；ADR-25 |
| semver | Semantic Versioning 2.0.0 (SemVer) | standard | ACTIVE_REQUIRED | Release/versioning; AES/CKRS/PA/FDE | REQ-AES-107,REQ-AES-108,REQ-AES-112 | ADR-24；ADR-01；ADR-08 |
| libraries-io | libraries.io | service | CANDIDATE_EVAL | R0-10/BC05/BC12 research | REQ-AES-109,REQ-AES-111 | ADR-25；ADR-11 |
| langgraph | LangGraph | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-03；ADR-21；ADR-29 |
| langchain | LangChain | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-03；ADR-21；ADR-25 |
| crewai | CrewAI | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| autogen | AutoGen | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| temporal | Temporal | workflow_engine | REJECTED | External workflow SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| openai-agents-sdk | OpenAI Agents SDK | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| dspy | DSPy | agent_framework | CANDIDATE_EVAL | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| strands | AWS Strands / Strands Harness | agent_framework | REJECTED | External harness SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-03；ADR-21；ADR-25 |
| deepagents | DeepAgents | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| openclaw | OpenClaw | agent_framework | REJECTED | External framework SBB | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-03；ADR-21；ADR-25 |
| langfuse | Langfuse | observability_tool | CANDIDATE_EVAL | Observability/CEE candidate | REQ-AES-108,REQ-AES-109,REQ-AES-123 | ADR-18；ADR-23；ADR-21 |
| claude-code | Claude Code | external_agent_host | NOT_APPLICABLE | R0-16 tutorial reference only | REQ-AES-109,REQ-AES-110 | ADR-08；ADR-25；ADR-26 |
| agent-teams | Agent Teams（5–10 人大型常駐團隊） | multi_agent_pattern | NOT_APPLICABLE | CORE/BC/FDE delegation policy | REQ-AES-108,REQ-AES-111,REQ-AES-119 | ADR-07；ADR-03；ADR-23 |
| aes-thin-control | AES Thin Control Plane | internal_platform | ACTIVE_REQUIRED | Main; E02; E03; E09 | REQ-AES-107,REQ-AES-108 | ADR-02；ADR-03；ADR-23 |
| aes-ckrs | AES-CKRS Knowledge & Research Core | internal_platform | ACTIVE_REQUIRED | Main; OIRP/Compiler; FDE RCA; E04/E05; K-series | REQ-AES-107,REQ-AES-108,REQ-AES-110,REQ-AES-128 | ADR-02；ADR-13；ADR-14 |
| blueprint-compiler | AES-PA-ASES Blueprint Compiler | internal_platform | ACTIVE_REQUIRED | Main; OIRP/Compiler; E06; BC-series | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-02；ADR-12；ADR-29 |
| fde-stack | AES-PA-ASES FDE Stack | internal_platform | ACTIVE_REQUIRED | Main; FDE; E08; E11; FDE-series | REQ-AES-108,REQ-AES-111,REQ-AES-118 | ADR-02；ADR-05；ADR-17；ADR-23 |
| ambp | Agent-Ready Master Blueprint Package (AMBP) | governance_method | ACTIVE_REQUIRED | Owner; Compiler; PLAN; FDE; E01/E06 | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-05；ADR-19；ADR-29 |
| ambp-four-pack-six-payload | AMBP 2.0 Four PACK + dag.tsv + discovery.json + bundle.json（六 payload） | standard_package | ACTIVE_REQUIRED | Blueprint Compiler; OIRP; BC06; E06 | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-29；ADR-24；ADR-19 |
| oirp | OIRP（Adaptive Incremental Owner Intent Reconstruction） | governance_method | ACTIVE_REQUIRED | Blueprint Compiler; BC03; E06 | REQ-AES-108,REQ-AES-109,REQ-AES-112 | ADR-19；ADR-02；ADR-14 |
| sbb | SBB（Search-Before-Build / Strategic Build-or-Buy） | governance_method | ACTIVE_REQUIRED | Blueprint Compiler; SBB Decision; BC05; FDE TRC; E07 | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-11；ADR-12；ADR-25 |
| trc | TRC（Tool Realization Contract） | governance_method | ACTIVE_REQUIRED | FDE Execute; AES tool_realization; E07 | REQ-AES-108,REQ-AES-109,REQ-AES-111 | ADR-11；ADR-12；ADR-05 |
| aikd | AIKD（四層 Raw→Structural→Semantic→JIT） | knowledge_method | ACTIVE_REQUIRED | AES-CKRS; AES-KB; OIRP/Compiler; E04/E05 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-110,REQ-AES-128 | ADR-13；ADR-16；ADR-14 |
| knowledge-search | CKRS Knowledge Search（lexical / QMD / ACL / locator） | internal_capability | ACTIVE_REQUIRED | CKRS; K05; K06 | REQ-AES-107,REQ-AES-110,REQ-AES-128 | ADR-15；ADR-14；ADR-13 |
| ckrs-research-o0-o8 | CKRS Research O0–O8 Dynamic DAG | workflow | ACTIVE_REQUIRED | CKRS; K07; K09; R0-06; R0-18 | REQ-AES-107,REQ-AES-110,REQ-AES-112 | ADR-14；ADR-16；ADR-26 |
| technical-investigation | CKRS Technical Investigation | internal_capability | ACTIVE_REQUIRED | CKRS; FDE RCA; K10; FDE-03 | REQ-AES-107,REQ-AES-110,REQ-AES-111,REQ-AES-118 | ADR-14；ADR-09；ADR-25 |
| evidence-verification | CKRS Evidence Verification（evidence-r5 四軸） | internal_capability | ACTIVE_REQUIRED | CKRS; RRR/ABAR/FSAR; K09 | REQ-AES-107,REQ-AES-109,REQ-AES-110,REQ-AES-111,REQ-AES-115 | ADR-14；ADR-16；ADR-18 |
| rca-research-provider-c08 | CKRS C08 RCA Research Provider | internal_capability | ACTIVE_REQUIRED | CKRS; FDE RCA; K10; FDE-03 | REQ-AES-107,REQ-AES-110,REQ-AES-111,REQ-AES-118 | ADR-14；ADR-09；ADR-02 |
| pkw | PKW（Project Knowledge Workspace） | knowledge_method | ACTIVE_REQUIRED | AES-KB; CKRS; E04; R0-08 | REQ-AES-107,REQ-AES-108,REQ-AES-119,REQ-AES-128 | ADR-13；ADR-29；ADR-21 |
| aes-kb | AES-KB | internal_platform | ACTIVE_REQUIRED | AES; CKRS; Compiler; FDE; E04/E10 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-128 | ADR-13；ADR-29；ADR-03 |
| edl | EDL（Experience / Dogfood Learning） | governance_method | ACTIVE_REQUIRED | AES-KB; E10; FDE-11; JIT-04/07 | REQ-AES-108,REQ-AES-111,REQ-AES-119,REQ-AES-123 | ADR-20；ADR-03；ADR-18 |
| rcc | RCC（Review/Readiness Closure Contract，以來源名詞保留） | governance_method | ACTIVE_REQUIRED | AES Review/Gate; Compiler/FDE handoff | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-04；ADR-05；ADR-29 |
| fsoc | FSOC（Full Scope Outcome Contract） | governance_method | ACTIVE_REQUIRED | FSAR; Oracle Lock; Compiler; FDE Assure; E11 | REQ-AES-108,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-06；ADR-17；ADR-29 |
| oracle-lock | Oracle Lock / Independent Expected | governance_method | ACTIVE_REQUIRED | FDE Assure; FSAR; Compiler | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-115 | ADR-17；ADR-05；ADR-14 |
| mission-gate | Mission Gate / Sole Mission Acceptance | governance_method | ACTIVE_REQUIRED | AES Orchestrator; FSAR; Main; E11 | REQ-AES-108,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-02；ADR-04；ADR-17 |
| cee | CEE（Comparative Engineering Evaluation，DESCRIPTIVE_ONLY） | evaluation_method | ACTIVE_REQUIRED | R0-17; BC10; FDE-11; CORE-11 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-18；ADR-25；ADR-16 |
| rrr | RRR（Research Readiness Review） | review_profile | ACTIVE_REQUIRED | Reviewer Capability; CORE-06; K09; R0-18 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-112,REQ-AES-113 | ADR-04；ADR-05；ADR-14 |
| abar | ABAR（Blueprint Assurance Review） | review_profile | ACTIVE_REQUIRED | Reviewer Capability; Compiler; BC11; FDE-09 | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-04；ADR-05；ADR-06 |
| fsar | FSAR（Full Scope Acceptance Review） | review_profile | ACTIVE_REQUIRED | Reviewer Capability; AES Orchestrator; E11 | REQ-AES-108,REQ-AES-111,REQ-AES-113,REQ-AES-115 | ADR-04；ADR-06；ADR-17 |
| task-phase-review | Task / Phase Review Profiles | review_profile | ACTIVE_REQUIRED | Reviewer Capability; FDE Assure; CORE-08 | REQ-AES-108,REQ-AES-111 | ADR-04；ADR-17；ADR-03 |
| rca-specialist | RCA Specialist（FDE 四職責之一） | internal_capability | ACTIVE_REQUIRED | FDE Stack; FDE-03; FDE-09; E09 | REQ-AES-108,REQ-AES-111,REQ-AES-118 | ADR-09；ADR-10；ADR-27 |
| rca-r0-r3 | RCA R0–R3 有條件根因深度 | workflow | ACTIVE_REQUIRED | FDE RCA Specialist; FDE-03; FDE-11 | REQ-AES-111,REQ-AES-118 | ADR-09；ADR-10；ADR-25 |
| bounded-repair | Bounded Repair / Repair Convergence Loop | workflow | ACTIVE_REQUIRED | RoundGuard; FDE; CORE; E09 | REQ-AES-108,REQ-AES-111,REQ-AES-118,REQ-AES-123 | ADR-09；ADR-10；ADR-27 |
| engineering-convergence | Engineering Convergence（Cost / Recovery / Complexity） | governance_method | ACTIVE_REQUIRED | R0-17; CORE-11; FDE-11; BC10 | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-123 | ADR-18；ADR-03；ADR-10 |
| jit-capability-routing | JIT Capability Routing | governance_method | ACTIVE_REQUIRED | AES routing; CORE-09; TRC; E02 | REQ-AES-108,REQ-AES-119 | ADR-07；ADR-19；ADR-21 |
| jit-seven-responsibilities | JIT-01..07 七個共用邏輯職責 | governance_method | ACTIVE_REQUIRED | AES/CKRS/BC/FDE/CORE; E10 | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-03；ADR-20；ADR-21 |
| adaptive-triple-loop | Outcome-Driven Adaptive Triple-Loop（R / B / E） | workflow | ACTIVE_REQUIRED | Main; CORE; Compiler; FDE | REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-112,REQ-AES-113,REQ-AES-118 | ADR-02；ADR-04；ADR-05 |
| dual-loop | Dual-LOOP（LOOP A Blueprint / LOOP B Construction） | workflow | ACTIVE_REQUIRED | Owner; Main; Compiler; FDE | REQ-AES-108,REQ-AES-113 | ADR-02；ADR-04；ADR-05 |
| evidence-axes | Evidence Axes（provenance / independence / semantic / challenge） | methodology | ACTIVE_REQUIRED | CKRS Evidence Verification; RRR/ABAR; K09 | REQ-AES-107,REQ-AES-109,REQ-AES-111,REQ-AES-115 | ADR-14；ADR-16 |
| grant-lease-fence-effect | Grant / Lease / Fence / Stable Effect 流程 | workflow | ACTIVE_REQUIRED | orchestrator; effects_v2; FDE Execute; E02/E09 | REQ-AES-108,REQ-AES-111,REQ-AES-113,REQ-AES-118 | ADR-05；ADR-09；ADR-10 |
| plan-cas | PlanRevision CAS / Single ACTIVE Plan | workflow | ACTIVE_REQUIRED | Main; PLAN LANE; PlanRegistry; E03 | REQ-AES-108 | ADR-02；ADR-27；ADR-29 |
| verified-prefab-lifecycle | Verified Prefab Lifecycle | governance_method | ACTIVE_REQUIRED | AES-KB; EDL; JIT-04/07; E10 | REQ-AES-107,REQ-AES-108,REQ-AES-109,REQ-AES-111,REQ-AES-119 | ADR-20；ADR-27；ADR-21 |
| rsi-trajectory | Trajectory Compilation / RSI | methodology | JIT_ON_DEMAND | JIT-04; E10; FDE-11 | REQ-AES-108,REQ-AES-111,REQ-AES-119,REQ-AES-123 | ADR-20；ADR-18；ADR-25 |
| T-Codex-Native | Native Codex Goal/Plan/subagent/worktree/resume/sandbox/auto-review | native_platform | ACTIVE_REQUIRED | AES; Commander; PLAN LANE | REQ-AES-108,REQ-AES-114,REQ-AES-122 | 不得被第四 runtime/第二 planner 取代；真 receipt 非自報 |
| T-AES | AES thin control plane 1.0.0 | core | ACTIVE_REQUIRED | Owner/Main | REQ-AES-108,REQ-AES-115,REQ-AES-117 | No fourth runtime；Main 唯一 writer |
| T-CKRS | AES-CKRS v1.0.0 | core | ACTIVE_REQUIRED | RRR; Compiler; FDE | REQ-AES-110,REQ-AES-128 | 0.6.0/0.7.0 pin 由 CR-V1-01 裁決；不得 metadata cache 代 runtime |
| T-Compiler | PA-ASES Blueprint Compiler v1.0.0 | core | ACTIVE_REQUIRED | Main; FDE | REQ-AES-109,REQ-AES-111,REQ-AES-112 | 必須 canonical source/tree/tests/ZIP；dirty tree 不 canonical |
| T-FDE | PA-ASES FDE Stack v1.0.0 | core | ACTIVE_REQUIRED | Main; AES | REQ-AES-111,REQ-AES-118 | 無真執行器取代 Native；A1/A2 必關 |
| W-OIRP | OIRP / Adaptive Incremental Owner Intent Reconstruction | method_workflow | ACTIVE_REQUIRED | Compiler | REQ-AES-109 | 不得把模型建議升 Owner；缺件 HOLD |
| W-SBB | Shared SBB Design/Execution Selection | method_workflow | ACTIVE_REQUIRED | Compiler; FDE TRC | REQ-AES-111,REQ-AES-120 | 不得第二 registry；不得無 grant 安裝 |
| W-AMBP | AMBP 2.0 Four PACK + 6 payload + Delta + OpenSpec | method_workflow | ACTIVE_REQUIRED | Main | REQ-AES-112,REQ-AES-125 | 不得第二行為規格或縮 scope |
| W-RRR | Research Readiness Review | review_workflow | ACTIVE_REQUIRED | Fresh Reviewer | REQ-AES-110,REQ-AES-113 | 不得與 ABAR/FSAR 混同或作者自審 |
| W-ABAR | Blueprint Assurance Review (12 axes) | review_workflow | ACTIVE_REQUIRED | Fresh Reviewer | REQ-AES-113 | 不是 Grant；不得用 FSAR 替代 |
| W-FSAR | Full-Scope Acceptance Review | review_workflow | ACTIVE_REQUIRED | Fresh Reviewer | REQ-AES-113,REQ-AES-126 | 不得持 terminal；不得修補後自審 |
| W-FDE | FDE RCA Specialist→Execute→Assure→Deliver | method_workflow | ACTIVE_REQUIRED | Main/FDE | REQ-AES-118 | 不得越權；缺真 install/readback 不 delivered |
| W-JIT7 | JIT 7: Context/Skill/Harness/Trajectory/ToolRealization/Verification/Evolution | method_workflow | ACTIVE_REQUIRED | AES | REQ-AES-119 | 不得每工作包常駐 Agent；不得缺失 receipt |
| W-TRC | Tool Realization Contract | method_workflow | ACTIVE_REQUIRED | FDE/AES | REQ-AES-111,REQ-AES-120 | Qualified≠Consumed；不得 alias/fixture 假裝 |
| W-Oracle | Oracle Lock / FSOC / exact outcomes | method_workflow | ACTIVE_REQUIRED | Main/Reviewer | REQ-AES-112,REQ-AES-118,REQ-AES-124,REQ-AES-126 | metric schema 分離；未全覆蓋不 ACCEPT |
| W-EDL | Evidence-Driven Loop (red→repair→same oracle→green) | method_workflow | ACTIVE_REQUIRED | Main | REQ-AES-118,REQ-AES-123 | 缺值 NOT_MEASURED；不得降級 oracle |
| W-CEE | Engineering Convergence / CEE descriptive | method_workflow | ACTIVE_REQUIRED | Main | REQ-AES-123 | DESCRIPTIVE_ONLY；不得建立 superiority gate |
| W-RCA | RCA R0–R3 bounded root cause | method_workflow | ACTIVE_REQUIRED | FDE | REQ-AES-118 | 同根因≤2 策略；不得無界重試 |
| W-Knowledge | Knowledge Search / AIKD Raw→Structure→Semantics→JIT | method_workflow | ACTIVE_REQUIRED | CKRS | REQ-AES-110,REQ-AES-128 | Raw 不可被摘要取代；機械索引≠語義 PASS |
| W-Reviewer | Shared Reviewer capability with RRR/ABAR/FSAR profiles | method_workflow | ACTIVE_REQUIRED | Fresh Reviewer | REQ-AES-113,REQ-AES-115,REQ-AES-130 | 不得新增常駐 Super-Agent 或第二 planner |
| W-JITOrch | JIT orchestration + HARNESS + LOOP + dynamic DAG | method_workflow | ACTIVE_REQUIRED | AES/Main | REQ-AES-122,REQ-AES-124,REQ-AES-130 | 不得固定 barrier/假 DONE；resume 不重置 |
| T-MCP | MCP APIs / servers | conditional_tool | JIT_ON_DEMAND | FDE/CKRS | REQ-AES-119,REQ-AES-128 | 以授權+最小權限+實際消費為準 |
| T-DevContainer | Dev Container | conditional_tool | JIT_ON_DEMAND | FDE | REQ-AES-117,REQ-AES-122 | 不新增 runtime；需 host 證據 |
| T-QMD | QMD 2.9.0 / semantic model cache | conditional_tool | JIT_ON_DEMAND | CKRS | REQ-AES-110,REQ-AES-128 | 3 models missing/ready=false；未授權不安裝、不宣稱 semantic PASS |
| T-GraphRAG | GraphRAG / Neo4j | candidate_tech | CANDIDATE_EVAL | CKRS（若觸發） | REQ-AES-110,REQ-AES-120,REQ-AES-128 | 不得預裝或升必要；先 SBB+真實需+評測 |
| T-LLMWiki | LLM Wiki | candidate_tech | CANDIDATE_EVAL | CKRS | REQ-AES-128 | 與 Raw 並存；不得取代 Raw/AIKD semantic proof |
| T-LangGraph | LangChain 1.3 / LangGraph / LangSmith | candidate_tech | CANDIDATE_EVAL | JIT 評估 | REQ-AES-120,REQ-AES-128 | 不新增第四 runtime；未授權不安裝；不得取代 Native |
| T-Semantica | Semantica / Ontology | candidate_tech | CANDIDATE_EVAL | CKRS 評估 | REQ-AES-120,REQ-AES-128 | 不得強制所有領域；需適用性/ACL/consumer |
| T-MinerU | MinerU / PDF parser | candidate_tech | CANDIDATE_EVAL | CKRS/AIKD | REQ-AES-110,REQ-AES-120 | 需輸入品質/授權/成本驗證；不得當必裝 |
| T-SpecKit | Spec Kit | candidate_tech | CANDIDATE_EVAL | Blueprint Compiler | REQ-AES-109,REQ-AES-112,REQ-AES-120 | 不可取代現行 OpenSpec canonical 或重複 SSOT |
| T-AIKD-Corpus | AIKD 原始 ZIP / NRTV 45 REQ / 32 drift | input_asset | CANDIDATE_EVAL | CKRS K03/K04 | REQ-AES-110,REQ-AES-128 | 原 bytes 未取得→保留 OPEN；不得補造 |
| T-Tutorials | AI教程_1208（10 卷 242 SRC） | input_asset | CANDIDATE_EVAL | CKRS/R0-16 | REQ-AES-110,REQ-AES-128 | 只 SUPPORT/候選；非 Owner 明示；242 機械索引≠語義 PASS |
| X-Runtime4 | 第四 plugin/runtime/planner/scheduler/daemon/第二 writer | anti_pattern | REJECTED | All | REQ-AES-108,REQ-AES-114 | 任何包裝/別名均拒絕 |
| X-ScopeShrink | MVP/sample/P0-only/後補切割最終範圍 | anti_pattern | REJECTED | All | REQ-AES-124 | 階段只排序，不縮 v1 全量 |
| X-ReplaceRaw | 摘要/Wiki 取代 Raw，或 45/242 全量當語義 PASS | anti_pattern | REJECTED | CKRS/AIKD | REQ-AES-110,REQ-AES-128 | Raw 必須保留；語義需逐源證據 |
| X-CallerAuth | caller-supplied authorized_by / fixture / ZIP hash 冒充授權、host、安裝 | anti_pattern | REJECTED | FDE/AES | REQ-AES-117,REQ-AES-118,REQ-AES-122 | 必須獨立讀 current authoritative store 並驗真 raw |
| X-SilentTool | 未授權下載/安裝或靜默 alias 替代必要工具 | anti_pattern | REJECTED | TRC/Main | REQ-AES-120,REQ-AES-127 | fail-closed + CR/rollback |
| X-Unbounded | 無界巡檢/固定 barrier/重試超過 3 rounds 或同根因 2 策略 | anti_pattern | REJECTED | AES | REQ-AES-115,REQ-AES-122,REQ-AES-123 | resume 不重置；UNKNOWN reconcile |
| X-GovernanceBloat | 新增常駐角色/daemon/重複 SSOT 以增加治理感 | anti_pattern | REJECTED | Governance | REQ-AES-121 | 共享 Reviewer + 單一 CR registry；overhead 量化 |
| X-Overclaim | 把 r12 綠燈/STRUCTURAL_PASS_ONLY/研究報告當 v1 Release/host attested/CEE superiority | anti_pattern | REJECTED | All | REQ-AES-126,REQ-AES-129 | claim ceiling + raw + exact node 才可說 PASS |

## Explicit not-covered / OPEN rows

- **NC-01** — R0-16 全 242 AI 教程逐條語義採用矩陣：OPEN / LIMITED；現有研究只完成 242 條機械索引、關鍵詞掃描與 58 條高訊號抽取；未完成逐 SRC disposition、官方/雙源/exact locator 語義裁決。（next: R0-16；先補 4 條缺少子義務映射，再由 R0-18 fresh RRR 審查。）
- **NC-02** — AIKD 原始 ZIP、45 REQ、32 drift、NRTV 原件與真實替換資格：OPEN / MISSING；原始 AIKD ZIP/NRTV/獨立人類抽核原件未掛載；結構 PARTIAL_PREVIEW 不等於語義 replacement。（next: R0-07 / K03 / K04 / K12；不得以摘要重建原件。）
- **NC-03** — 真 Codex + DeepSeek V4.1 Flash 1214 host raw、native child/worktree/time overlap、CEE telemetry：NOT_RUN / LIMITED；本輪無真 host raw、provider token/cost trace、matched Native/r12/candidate 或 held-out telemetry；全部 NOT_MEASURED。（next: R0-03/R0-17、CORE-05/CORE-11、FDE-05/FDE-11；真 host 證後才可升 claim。）
- **NC-04** — v1 RRR/ABAR/FSAR、Release、clean install/rollback、remote readback：NOT_RUN；研究藍圖與計畫為候選；v1 ABAR/FSAR/runtime 尚未實施，無新 Owner CR/Grant/Release，r12 FSAR 不可借作 v1。（next: R0-18 fresh RRR→Compiler AMBP→ABAR→E11/E12→Owner release grant。）
- **NC-05** — PA Blueprint 0.5.0 / FDE 0.4.0 exact source/runtime/tests/ZIP 與版本標籤一致：OPEN P0 / INSUFFICIENT；本地可驗 bytes 為 Blueprint 0.4.0、FDE 0.2.0；mounted 0.5.0/0.4.0 僅 metadata；lock label 與 ZIP hash 不一致；compiler.py 仍 dirty。（next: BC01/FDE-01：先釘 exact source/commit/tree/tests/ZIP；不得在 dirty tree 跑正式驗收。）
- **NC-06** — CKRS product pin 0.6.0 vs mounted 0.7.0 binding、QMD 三模型、Evidence/RRR runtime：OPEN P0 / BLOCKED_DEPENDENCY；AES doctor 回 BINDING_MISMATCH；QMD binary probe 成功但 embeddinggemma/qmd-query-expansion/qwen3-reranker missing；RRR/ABAR profile 未實作。（next: K01/K05/K09/K11、CORE-06/07；修 pin/contract tests/真 consumer 後重驗。）
- **NC-07** — Windows path/symlink/TOCTOU、封裝安裝、規則集/CI 遠端讀回：OPEN；現有研究未取得遠端 ruleset/required checks 完整 readback，且 Windows 隔離/路徑/TOCTOU 與新版本 release 尚待 E11/E12 實證。（next: R0-02、CORE-05、FDE-10、E01/E11/E12；保留既有 validate job identity。）
- **NC-08** — 第三方工具（QMD/Docling/MinerU/MarkItDown/GraphRAG/tree-sitter/SCIP/Playwright/SLSA/Scorecard 等）的 official release、license、CVE、90 日修復速度、Windows install/uninstall 與本地 probe：NOT_MEASURED / EXTERNAL_HOLD；來源多為搜尋表面/附件引用（SEARCH_SURFACED + ATTACHMENT_CITED）；未取得完整官方 bytes/pin/probe/consumer。（next: R0-10/R0-16、BC05/BC12、FDE-06；依 SBB→TRC Named→Selected→Qualified→Active→Consumed 逐項處理。）
- **NC-09** — 歷史研究論文/基準之外的完整參考文獻庫：SUPPORT_ONLY / OUT_OF_TOOL_REGISTRY；本 lane 只把直接影響工具/方法/標準處置的具名研究與基準納入 SUPPORT_ONLY；未把所有參考書目、新聞與轉載列為工具項，且未將其提升為本地驗證。（next: R0-16 全來源語義矩陣與官方 primary-source 核對；不得以 SUPPORT_ONLY 作 Gate/Oracle。）
- **NC-10** — 本 lane 的寫入邊界與未執行工作：READ_ONLY_RESEARCH；只新增本 lane 的 Markdown 與 JSON 兩個檔案；未修改 AES/AES-CKRS/AES-PA-ASES/其他研究檔，未安裝、未 push、未執行新測試或修改任何 canonical state。（next: 交 Main 整合到 AMBP registry/requirements 與後續 reviewer。）
