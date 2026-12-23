# Lane C — Reverse / Tutorial / Adversarial Audit

- Lane：唯讀研究子代理 C（reverse / tutorial / adversarial audit）
- 日期：2026-12-23
- 工作目錄：`C:/Projects/Agent_Workspace/AES_Workspace`
- 寫入範圍：僅本檔與 `lane-reverse-tutorial-audit.json`
- 法位：R0 研究輸入，不是 Owner CR、AMBP、Grant、Oracle、ABAR、FSAR 或 Release 證據
- 狀態：`LIMITED` / `READ_ONLY_LANE_REPORT`；未修改 repo、source、歷史 evidence，未 push

## 0. 讀取範圍與統計

### 0.1 六組研究收斂目錄

來源清冊均為本地 `source-inventory.json`；六組的 `report-audit.json` 均為 `ok=true`、`errors=[]`、11/11 requested dimensions，但這只是 deterministic coverage heuristic，不是語義真偽或 host attestation。

| 研究組 | source-inventory 檔數 | source-manifest 檢讀 | 主要報告狀態 | report-audit |
|---|---:|---|---|---:|
| `aes-v1.0.0-fullstack-microrefactor-2026-12-23` | 23 | `sources=33`（含外部來源；本地 23） | `LIMITED`，246 行 | ok，locators=26 |
| `aes-ckrs-microrefactor-2026-12-23` | 61 | 本地 `files=61` | `LIMITED`，267 行 | ok，locators=31 |
| `aes-command-plan-lanes-microrefactor-2026-12-23` | 142 | `entries=142` | `LIMITED`，390 行 | ok，locators=95 |
| `aes-paases-blueprint-compiler-microrefactor-2026-12-23` | 102 | 本地 `files=102` | `LIMITED`，293 行 | ok，locators=26 |
| `aes-paases-fde-stack-microrefactor-2026-12-23` | 78 | `entries=78` | `LIMITED`，359 行 | ok，locators=48 |
| `aes-ai-tutorials-extract-microrefactor-2026-12-23` | 131 | `entries=131` | `LIMITED`，338 行 | ok，locators=352 |

- 六份 inventory 合計 537 筆（含重疊），去重後 **225 條唯一本地路徑**。
- 本 lane 親讀六份 main reports、全部 `reverse-audit.md`、相關 `coverage-matrix.csv`、清冊/主要 Findings/Requirements/Gaps/Recommendations；未重算 225 檔的全部 SHA。
- 教程目錄另檢讀：`tutorial-extractions.csv`、`coverage-matrix.csv`、`source-inventory.json`、`reverse-audit.md`、`research-report.md`，以及 `tutorial-inventory.csv/json`、`source-manifest.json` 作機械基線覆核。

### 0.2 教程機械覆蓋基線（不是語義 PASS）

| 指標 | 值 | 本 lane 覆核 |
|---|---:|---|
| 教程卷數 | 10 | 10/10 檔存在 |
| 每卷 bytes / SHA256 | 10 卷 | 親算 bytes 與 SHA256：**10/10 相符** |
| 總 bytes / lines | 4,683,839 / 137,106 | 與 `tutorial-inventory.json` 一致 |
| `tutorial-inventory.csv` records | **242**（242 唯一 SRC-ID） | 機械列皆有 volume/SRC/locator |
| 每卷 SRC 數 | 31,28,26,27,26,26,25,14,18,21 | 合計 242 |
| 規則式 family | sdd 83 / FDE 12 / knowledge 103 / agent 44 | `tutorial-inventory.json` |
| 規則式 disposition | `CANDIDATE_METHOD` 166 / `DEFER_TOOL_EVAL` 76 | **不是** 242 條語義採用率 |
| curated `tutorial-extractions.csv` | **58** rows | 44 `ADOPT_CANDIDATE`、12 `SUPPORT`、2 `REJECT`、0 `DEFER` |
| curated 引用 SRC | **110** 唯一 SRC-ID | 全部落在 242 個 SRC-ID 內，缺失 0 |
| `coverage-matrix.csv` | 93 rows | 10 `tutorial_volume=COVERED`、58 curated rows、8 package、4 core gaps、11 dimension、external/evidence 各 1 |
| 核心缺口狀態 | 4 項 | `OPEN` / `INSUFFICIENT` / `PARTIAL` / `BLOCKED` 各 1 |

**硬性口徑**：`10/10 卷、242/242 SRC records` 只證明**機械索引/定位覆蓋**；不能寫成「242/242 語義 PASS」。`tutorial-extractions.csv` 的 58 條是高訊號 curated seed，不是全部可用內容，也不是 242 條正式 disposition。教程抽取包的四個核心缺口仍是：

1. `TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT`（OPEN）：無原課程影音/PPT/官方 skill bundle/repo commit，全是二次 ASR 逐字稿。
2. `QUANTITATIVE_AND_INDEPENDENT_EVIDENCE_ABSENT`（INSUFFICIENT）：無原始分數/分母/baseline/held-out/獨立第二 origin；同課重錄不是第二來源。
3. `SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED`（PARTIAL）：未對 137,106 行/242 段逐句語義裁決。
4. `AES_CONSUMER_IMPLEMENTATION_GATES_OPEN`（BLOCKED）：無 code/consumer/exact node/106 mapping 的正式消費收據。

## 1. 教程內容分診：可合理採用、需再驗證、拒絕或不適用

### 1.1 可進入 v1.0.0 AMBP 的候選（ADOPT_CANDIDATE / SUPPORT）

以下 5 個群組覆蓋全部 **56 條非 REJECT curated rows**（44 ADOPT_CANDIDATE + 12 SUPPORT）。共同條件：只可作為 schema、程序、checklist、negative fixture 或 SBB/TRC 輸入；需經正式 OIRP/SBB/CR/consumer 才可成為 REQ/AC/Oracle。

| 群組 | TX rows（含 disposition） | 可合理採用內容 | AMBP 必須保留的邊界 |
|---|---|---|---|
| TUT-A1 Compiler / PLAN / review workflow | TX-01,04,05,12,13,14,15,16,17,18,19,30（ADOPT）；TX-06,07（SUPPORT） | FDE 五階段文件驅動交付與先寫 Evals；OpenSpec delta-spec/changes/archive/新增修改刪除；逐階段 review、三維 Verify（正確性/完整性/一致性）、完成三查；Spec Kit versioned constitution/amendment 與 clarify/plan/tasks gate；session handoff；L0–L2 complexity routing；≤3 children/disjoint scope/同檔並寫 negative；demo 可跑但破鏈/404/無 lint 的 FSAR negative；API contract test | 不建第二 scheduler/planner/CLI；不採「憲法鎖死」；不自動 code→spec 洗白；不把教程 Verify/Evals/159 等數字當正式 Oracle 或 benchmark；小任務仍保留 implement test/code review |
| TUT-A2 交接與 JIT context 衛生 | TX-10（ADOPT）；TX-11（SUPPORT） | 交接含 git 分支/未提交狀態/已完成與未完成證據/決策與坑/freshness；skills/MCP 過量膨脹 context、description 衝突、CLAUDE.md 精簡、壓縮陷阱、權限模式 negative | 提示詞不是 canonical state；新鮮度綁 PlanRevision CAS/git raw；不另建交接帳本；REJECT bypass permissions；改由 Grant/TRC/runtime gate 承載 |
| TUT-A3 FDE 現場、架構、UI 與 delivery | TX-02,20（ADOPT）；TX-08,09,41（SUPPORT） | 四模組拆分與 feature-vs-module 接口 checklist；現場工作要求→驗收標準→整合→試點→評估；REA render 參數/原版 diff/可見入口→事件→狀態→結果；範圍/責任/資料權限與 POC→試點→上線；人工審核後外發與 partial-completion negative | GitHub 有/案例存在不是 SBB 證據；UI 僅授權且必要的 E2E；案例指標無分母，不作成效/SLO；不自動逆向他人產品 |
| TUT-A4 CKRS / ontology / RAG / Evidence / Wiki | TX-03,21,22,23,24,25,26,27,29,31,32,33,35,36,37,38,40,42,43（ADOPT）；TX-28,34,39,44,45（SUPPORT） | Ontology schema/三階段建模/結構查詢＋圖多跳＋向量＋規則推理並回來源頁；Ontology＋RAG＋HITL checkpoint/partial completion negative；PDF→Markdown 圖文保真與多模態 chunk；BM25+dense→RRF、rerank/adaptive router、hard cap/ablation；Wiki raw/schema/index/log 三層與 EvidenceSpan 原文字元座標；baseline-first/四維 heuristic/五大失效分類；ontology/RAG/GraphRAG/Wiki 比較；API mock→real/輸入驗證 negative；MinerU/LangExtract ComponentContract、四問 probe、docs-vs-local 差異；ACL 前濾/tenant/team/user、高風險 update/delete middleware/人工核准/audit；config provenance；cache/checkpoint state 語義 negative | Raw 必須 immutable，禁止 LLM 自動覆寫/刪舊事實；`raw/` 不是 ACL；ACL 前濾＋tenant/scope；thread_id 非 ACL；state-only cache 不行，cache key 要含 tenant/user/config/model/version；8 輪/50MB/座標精度等只是教程示例，需預算/實測；不引進第二 runtime/store/vector DB；Wiki/GraphRAG/LlamaIndex 不宣稱必然更準更省 |
| TUT-A5 Agent / JIT / tools / security / observability | TX-47,48,49,50,51,52,53,54,55,56,57（ADOPT） | typed StateGraph/node/edge/reducer 契約；Human→AI tool_calls→ToolMessage 與 model/tool/token metadata；Supervisor whitelist 非法路由負例；HITL interrupt/resume（approve/reject/edit/respond）與 memory tier；MCP discovery/call schema；SKILL.md manifest/progressive disclosure；PII/secret redaction、ToolMessage 錯誤正規化；Agentic RAG relevance gate＋hard stop；Langfuse span/trace schema；cache cross config/tenant、skill/MCP supply chain、secret out-of-band negative | 全部只借 schema/偽代碼，不作第二 scheduler/Plan/terminal；無授權簽章/lease/fence/TTL/防重放/Audit 前不稱安全隔離；MCP STDIO 需 sandbox/allowlist；Skill 要 signed manifest/digest/trust/ABI；Langfuse trace 非不可竄改證據；PII middleware 非 ACL/sandbox |

來源：`research/aes-ai-tutorials-extract-microrefactor-2026-12-23/tutorial-extractions.csv`（逐 TX 列）；`research/aes-ai-tutorials-extract-microrefactor-2026-12-23/research-report.md:128-170`（B1–B3）；`research/aes-ai-tutorials-extract-microrefactor-2026-12-23/research-report.md:78-85`（Requirements）。

### 1.2 需再驗證（DEFER）、拒絕（REJECT）或不適用（NOT_APPLICABLE）

`tutorial-extractions.csv` 本身只有 2 個 `REJECT`（TX-46、TX-58），其餘工具候選多已標 ADOPT_CANDIDATE/SUPPORT 的「方法/schema」；下列 7 類必須在 AMBP/SBB/TRC 邊界再驗或拒絕，不得把行內升格誤讀為工具可安裝。

| 群組 | 對象 | 處置 | 理由與必要證據 |
|---|---|---|---|
| TUT-D1 SDD / workflow 工具 | Spec Kit、Superpowers、REA+Codex、OpenSpec 新命令 | **DEFER 工具 / METHOD_ONLY**；OpenSpec 既有 2.4.1 只 KEEP | ASR 命令名失真；workflow engine/hooks/presets 可能成第二 scheduler；需官方 release/license/ABI、去重、舊 reader 相容、UI IP/ToS；不直接安裝 |
| TUT-D2 Agent runtime / observability 框架 | LangChain、LangGraph、Langfuse、DeepAgents、OpenClaw | **REJECT 作 AES runtime/scheduler/Plan/terminal；DEFER 作 SBB 候選**；Langfuse 只可抽 trace schema | 直接引入是第四 runtime/第二狀態；無 matched A/B/C 效能/安全數據；需官方版本/license/supply-chain/redaction/raw hash；選型≠安裝 |
| TUT-D3 知識/工具管線 | MinerU、PaddleOCR、DeepSeek OCR、LlamaIndex、Semantica、Neo4j、NetworkX、GraphRAG、QMD | **DEFER_TOOL_EVAL** | 需 license/版本/install/rollback、API key/資料主權、表格/公式/閱讀順序多樣本驗收、probe/consumer；QMD 模型 missing 時只能 `FALLBACK_LEXICAL`；不可宣稱 hybrid/tool PASS |
| TUT-D4 MCP / skill 套件 | 第三方 MCP server、STDIO server、skill bundle | **介面 schema ADOPT_CANDIDATE；套件 DEFER** | STDIO 可執行本地程式；skill 可 prompt injection/供應鏈事故；需 allowlist/sandbox/signed digest/trust level/secret out-of-band；`thread_id` 或 UI approval 不是授權 |
| TUT-D5 供應商/runtime 壓倒性宣稱 | TX-46 LlamaIndex「最強/秒殺」、TX-58 框架分層/harness 作平台，以及 3×、95%、70%、79,528 tokens 等 | **REJECT 作 SBB/Oracle/SLO 證據** | 無版本/資料集/baseline/分母/held-out/獨立 origin；只列 `NOT_MEASURED` 或待測工具候選；不得復活相對優勢 Release Gate |
| TUT-D6 不安全自動化/邊界替代 | prompt-only gate、bypass permissions、code 反寫 spec/自動 archive、LLM 自動 compare-choose/覆寫/刪 raw、thread_id=ACL、state-only cache、UI approval=Grant、密鑰入檔/聊天框、第二 scheduler/planner/terminal | **REJECT / NOT_APPLICABLE** | 直接違反 Single Owner/Main、唯一 ACTIVE Plan、唯一 terminal、Grant/lease/fence、raw immutable、Oracle 不自改、CEE 描述性；僅保留 negative fixtures |
| TUT-D7 教程示例常數與 ASR 產物 | 8 輪、50MB、埠/路徑、chunk size、ASR 拼字（OpenSpec→open stack、Spec Kit→SPECKET 等）、單一案例 159/40+ 題等 | **NOT_APPLICABLE 作 AES 規範常數/Gate** | 需官方 primary source 或本地實測才可採；目前只可作 seed/negative；教程不是 Owner 原話或 AMBP |

### 1.3 教程限制清單（AMBP 必須明示）

- 只到 mechanical inventory + keyword scan + high-signal targeted read；**無 242/242 逐條語義採納矩陣**，R0-16 仍 OPEN。
- 242 records 不是 242 個獨立 origin；vol-01–03 的 85 records 近似僅約 65 份唯一正文，vol-04–06 也有重錄/插值；重錄不可計雙源。
- 全為二次教學 ASR 逐字稿；無原課程影音/PPT/skill bundle/repo commit；命令/旗標/版本/檔名須對官方文件再核。
- 教程/外部網頁只 `SUPPORT` / `SEARCH_SURFACED + ATTACHMENT_CITED`，非 `DIRECT_U1`/`VERIFIED`；本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。
- 未安裝/未實跑 OpenSpec、Spec Kit、Superpowers、LangGraph/LangChain/Langfuse、MCP、MinerU、LlamaIndex、Semantica 等；效能/安全/成本/準確率宣稱全 `NOT_MEASURED`。
- `Reviewer` 出現 0 次、`Worktree` 0 次、`Subagent` 僅 16 次（機械子字串計數），不能作獨立 review/worktree/並行實證。
- 58 curated 不是全部可用內容；不能以 58/242 質量代表全冊，也不能關閉 R0-16 或正式 Gate。
- 抽列沒有連到 AES exact node/106 outcomes/consumer receipt；仍是 PLAN_ONLY、construction_authorized=false。

## 2. Reverse Coverage Backlog（藍圖有提及、待 REQUIREMENTS 反向核對）

以下 24 項不是宣稱它們已被 REQUIREMENTS 證實缺漏，而是**反向核對清單**：若 AMBP 僅有高階需求標題（例如「支援 SBB」「有 RRR」「r12 相容」）而無下列名詞/欄位/負例，即屬表面覆蓋。A–F 為雙向核對時的必要證據。

路徑縮寫：`G` = `source/AES v1.0.0 全棧全域面微重構升級/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`；`K` = `.../AES-CKRS_微重構升級藍圖.md`；`B` = `.../AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`；`F` = `.../AES-PA-ASES FDE Stack_微重構升級藍圖.md`；`C` = `.../指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`。`RFS/RCK/RCP/RBC/RFDE/RTUT` = 六個研究收斂目錄的 `research-report.md`，`TUT` = `aes-ai-tutorials-extract-microrefactor-2026-12-23`。

| ID | 類別 | 反向核對項與必要 acceptance | blueprint_ref | 前序研究風險/來源 |
|---|---|---|---|---|
| RC-01 | Source/OIRP | OIRP-01..07、atom types、角色 `OWNER_DIRECT/OWNER_DELEGATED_VALID/ASSISTANT_SUGGESTION/INFERENCE/EXTERNAL/UNKNOWN/CONFLICT`、`supersedes/retired/rejected/active_from`；缺 Owner source、Assistant 升格或覆寫撤回必 HOLD | B:307-377 | RBC:58,63,197；要求 owner→atom→REQ 雙向 |
| RC-02 | Source/Compiler | OIRP 三路徑（Targeted / Full Corpus Distillation / Delta Reconstruction）＋AMBP 五路徑（Native Direct / Contract Projection / Delta Revision / Full Compile / RCA Recompile）；source/CR/scope/tool/oracle 變更逆推 affected closure，不能只重用舊 PASS | B:349-377,521-550 | RBC:58,61；G:374-377 |
| RC-03 | Source/Traceability | 反向覆蓋 Owner Source→REQ 且涵蓋 Non-goals、revoked decisions、Tool permissions、Release obligations；每條新 REQ 要有可觀察 expected/case；不得把沒 Case 降稱 doc-only；orphan/cycle/未變節點漂移必拒 | B:573-590；G:129 | RBC:63；RFS:74,205 |
| RC-04 | 驗收分母 | 106 committed universe＝14 active＋92 inherited；22 required cases、36 Core TT candidates、54 FDE test IDs、36 BC tests、242 tutorial rows 不可互代；候選 exact node/raw/exit 才能 PASS | G:424-441；F:516-688；C:344-419 | RFS:64,74；RFDE:125,240；RTUT:15,100 |
| RC-05 | CKRS/AIKD | 六能力＋三 Skills；S1–S7、DOC-00 九欄、5 routes、12-slot/8-capsule、來源/語義/正文三分母、size/shard 上限、consent/no-mimicry、NRTV 簽章與 replacement HOLD | K:225-299,349-410 | RCK:46-47,72-75,106,120 |
| RC-06 | 檢索/U1 | 6 路 retrieval；QMD `qmd-doctor`/15s deadline/`FALLBACK_LEXICAL`；`HIT/NO_MATCH/NOT_CONFIGURED/ACCESS_DENIED/PARTIAL` 分離；Tier-2 U1 的 approval actor/delegation/scope/TTL、GET-only、SSRF/size/timeout/no-credential | K:309-345,665-692 | RCK:49,61；區分能力 wiring 與真模型/索引/ACL |
| RC-07 | Evidence | `claim_id/scope/type/source_refs/raw_sha`；四軸 provenance/independence/semantic_alignment/challenge；claim enum 與 source_access/retrieval_mode/transport/host_authenticity/trust_anchor 分欄；同 origin 折疊、challenge `tested_candidates>0`、negative QueryLedger/ClaimLedger 保留 | K:473-508 | RCK:50,112,157；RFS:182-190 |
| RC-08 | PKW/Code KG | AES-KB × PKW × Code Knowledge Graph 五層/單一來源、PKW 候選目錄、ACL/locator、Code Intelligence SBB（tree-sitter/SCIP/GitNexus）；刪源/越權/無定位 negative | G:319-342 | RFS R0-08；RCK:117；RBC:114（前序較少明列，需補） |
| RC-09 | 審查/ABAR | ABAR 12 軸（Intent Fidelity、Source Authority、Full-Scope Outcome、CKRS Evidence、SBB Before Build、Architecture Feasibility、Tool Version/Authorization、DAG/Write Scope、Oracle Discriminating、Recovery/Effects、Versions/Compatibility、Delivery/Install）；`BlueprintAdmissionReceipt` digest 欄位；grant 前置與 stale invalidation | B:684-750；G:420-424 | RCP:85-87,253；RBC:65,183,290 |
| RC-10 | 審查/RRR | RRR 十軸（authority/coverage/provenance/independence/semantics/contradiction/applicability/outcome use/data safety/cost）、四 Profile verdict namespace（保留 FSAR ACCEPT 相容）、風險分級 RRR 不得默默降級 | K:445-470；C:146-155,1186-1254 | RCK:168；RFS:95；RCP:85-87 |
| RC-11 | 審查/失效 | 共用 ReviewerReceipt 欄位（profile/subject/scope/criteria/context/raw/blocking/advisory/verdict/invalidation）；`reviewer_receipts` 與 `acceptance_bindings` 的 persisted stale/invalidated 與 affected re-review queue | C:1269-1293 | RCP:20,160,244,255 |
| RC-12 | SBB/TRC | S0–S5 選型階梯；`DECISION_REUSABLE/RECHECK_REQUIRED/BLOCKED`；TRC `RESOLVED→INSTALLED→WIRED→QUALIFIED→INTEGRATED→ACTIVE→CONSUMED`；八種 tool mode，SBB 只決策不安裝 | B:437-486 | RBC:60,112,183；RFDE:98 |
| RC-13 | AMBP bundle | `schema_version=1` 精確六 payload（packs01..04、dag.tsv、discovery.json）＋control `bundle.json`；PathGuard 防 traversal/absolute/symlink/reparse/case-insensitive duplicate；canonical-json digest；舊五 member/unknown/第七 member negative | B:489-570；G:357-369 | RBC:47,61,113,143,184,289 |
| RC-14 | AMBP domain | 通用 core 與條件領域：GENERAL_CLI、WEB_API、RAG/AIKD、WINDOWS_DESKTOP、BROWNFIELD、PLUGIN/AGENT；官方 MUST/SHOULD/MAY；五 domain fixture；不強制不適用工具 | B:510-520；F:373-378 | RBC:80,114；RFS 強調不准降級必要義務 |
| RC-15 | FDE/RCA | RCA-01..08；R0 Direct/R1 Repro/R2 Cross-Component/R3 High-Risk；typed trigger `known_local_failure/unknown_root_cause/cross_component_failure/effect_unknown` 與 legacy `engineering_fault` 相容；≥2 competing hypotheses、single-variable；SPEC 根因回 Compiler | F:254-289 | RFDE:66-78,241-242,354 |
| RC-16 | FDE/Effect | stable effect_id 與 attempt_id、durable authorized intent、APPLIED idempotent、UNKNOWN readback、NOT_APPLIED 至多一次、lease fence conflict、stop 同步、lane active unique/monotonic clock；3 rounds/2 strategies | F:324-344；G:412 | RFDE:96-104,241-242；RCP:89 |
| RC-17 | Assure/Advisories | Assure 九硬閘（A1–A9：frozen Oracle、exact set、真 raw、subject、parser、reviewer 分離、TRC consumer、real behavior、claim ceiling）；另列 r12 A1–A7 advisory（A1/A2 pytest parser 正反例、A3 docs drift、A4 ESC bytes safe read、A5 labels、A6 inventory arithmetic、A7 local independence）；避免兩個 A1/A2 命名碰撞 | F:351-378；G:109-122 | RFDE:101,119,207,236；RCP:87 |
| RC-18 | Deliver/Release | D0 Preflight→D1 Build→D2 Package/secret_scan→D3 Install→D4 real entrypoint/version/consumer readback→D5 LKG rollback drill→D6 separate Owner release authority；`candidate/scoped/full` 不可混稱；no-force tag；Windows locked-file/reparse/long path/data restore | F:379-399；G:426-441,517-523 | RFDE:103,241-242；FDE-C02 no-force 衝突 |
| RC-19 | Prefab/JIT | 六類 Prefab（Intent/Research/Architecture/Task-Workflow/Verification/RCA Repair）；`OBSERVED→CANDIDATE→QUALIFIED→ADOPTED→CONSUMED→EXPIRED/RETIRED`；同類正例/變體負例/pin/expiry/consumer/rollback；self-evolving spec 禁止 | B:621-643 | RFDE:122；RFS R0-14 |
| RC-20 | JIT/Context/Skill | Core 與 Global 兩套七職責 mapping（不得同號互換）；Context 十欄不可漏（authority/non-goals/AMBP/FSOC/plan/TaskRef/AC/architecture/SBB/TRC/write_scope/grant/lease/fence/safety/rollback/raw refs）；Skill 先 name/description 後 body，admission 需 trigger→provenance→consumer→outcome impact→negative→rollback | C:157-159,1294-1345；G:184-215；B:591-620 | RCP:184-188；RFDE:98,241 |
| RC-21 | Native Host | Host qualification matrix：Codex/provider/model/version/ABI、child spawn/join IDs、session/timestamps/time overlap、worktree base/head、sandbox/permission、`AES_HOST_RAW_ROOT`；上限 3 active children，CKRS 2–4 lanes 用 3+1；M1/`PORTABLE_LIMITED` 降級 | F:320-323 | RCP:17,20,84,125,161,227,256；RFDE:18,125,149 |
| RC-22 | CEE/Convergence | E0–E3；matched Native/r12/candidate 同 task/model/budget/host/seed/held-out；總成本含 planning/tool setup/review/repair/rework/package/install/CI；wall/tokens/retries/accepted、zero accepted 比率未定義、缺漏 `null`；三種收斂 cost/recovery/architecture | G:404-416；F:397-405 | RBC:64,117；RFDE:104,345；RCK:261,276-281 |
| RC-23 | 治理/防膨脹 | 風險分級 RRR；canonical gate namespace（R0-K/BC/FDE/CORE、RG/Release、BC-G/FDE-G）與 CR ledger crosswalk；full risk register 與摘要 `open_p0` 子集分離；J5/外部評測/作品授權 nonblocking；不改 GitHub ruleset/required checks | C:1186-1254；G:420-442 | RFS:95,203；RBC:190,196；RFDE:224,240；RCK:166,168 |
| RC-24 | 工具/標準候選 | 工具/標準 register 與 qualification matrix：OpenSpec 2.4.1 KEEP、QMD 2.9.0 條件、Promptfoo/Inspect/DeepEval METHOD_ONLY、Docling/MinerU/tree-sitter/SCIP/GitNexus、Playwright/Pact/Hypothesis/Schemathesis/ast-grep、REA；每項 license/pin/probe/consumer/rollback/no-install | B:213-233,437-486；C:1416-1434；F:165-184,310-319 | RTUT:170-182；RCK:117,157 |

## 3. Adversarial Findings（最易被表面覆蓋掩蓋的破壞性缺口）

以下 16 項均要求 `source_ref` 與 fail-closed 修補方向；完整機器格式見同名 JSON。

| ID | 嚴重度 | 破壞性缺口 | 核心 source_ref | 修補方向 |
|---|---|---|---|---|
| ADV-01 | P0 | **來源反向不足**：正向 `REQ→AC` 綠燈可掩蓋 Owner Source/Intent/Non-goal/Revoked/Tool permission→REQ 無覆蓋；assistant 文字可被升格 Owner；orphan/cycle/未變節點漂移漏抓 | G:129,587；B:573-590；RBC:63；RFS:74,203,205 | 建 canonical reverse-ref closure artifact；強制反查 owner atom universe、non-goals/revoked/tool/release obligations；缺 case 不得 doc-only；移除/降權 source、spoof role、orphan/cycle 負例必阻斷；不以 hash 代替語義抽核 |
| ADV-02 | P0 | **工具/能力防降級**：QMD models missing 時可能被寫 hybrid；`capabilities=AVAILABLE` 只是 wiring；doctor 綠不查 PA live semver；無 Grant 可能安裝或把 METHOD_ONLY 當 ACTIVE；缺 telemetry 被填 0/節省率 | K:323-345,437-486；RCK:61,117,139,157；RFDE:98,103-104；G:661-678 | 逐工具建 SBB/TRC 狀態機與 fail-closed 降級表；selected≠installed；無 Grant 不安裝；未知 license/probe/consumer 一律 HOLD；QMD 僅 `FALLBACK_LEXICAL`；doctor 加 live plugin/ABI probe；missing=null；負例覆蓋 `//latest`、orphan consumer、skip/rerun 冒充綠 |
| ADV-03 | P0 | **單一 Owner/唯一 terminal 被 dual-state 碎片化**：RoundGuard.finish 在 `outcome=ACCEPTED` 寫自身 `missions.state=ACCEPTED`，未檢查 `terminal=true` 或 `acceptance_scope=MISSION`；另有 `missions/effects` 與 `mission_states/effect_attempts` 兩狀態家族，`stop` 不一併同步 | C:118-135,161-174；RCP:17,69-70,77-79,156-157,242,254,381-382；G:92,203-215 | 在 `round_guard.finish` 寫入前硬 guard `terminal is True && acceptance_scope=='MISSION'`，或統一 transition authority；補雙表 ACCEPTED/STOPPED/UNKNOWN 一致性與第二 ACTIVE/lease active tests；不能靠回傳 `mission_terminal=false` 自我證明 |
| ADV-04 | P0 | **Native host 證據缺失/偽陽性**：`AES_HOST_RAW_ROOT` UNSET；`host_adapter` 上限 `TEST_ENV_ONLY_NOT_ATTESTATION`；`probe_host` 多數旗標來自 caller token、reviewer 的 fresh/read_only 是自報 boolean；無真 child/session/time overlap/sandbox/worktree raw | RCP:17,20,84,125,161,227,256,295,356,359,371；RFDE:18,125,149；G:92；C:155 | 需 real host raw export/env-pinned root、provider/model/version、child/session IDs/timestamps/worktree base-head、sandbox/permission；建立 host matrix，不滿足只能 M1/`PORTABLE_LIMITED/LOCAL_NOT_HOST_ATTESTED`；新增 caller-token spoof、TOML 非 sandbox、fake overlap 負例 |
| ADV-05 | P0 | **版本 label vs bytes 不一致**：CKRS profile 0.7 vs product pin 0.6；BC local plugin/ZIP 0.4 vs AES label 0.5；FDE local 0.2 vs label 0.4；lock ZIP hash 指向舊 bytes；mounted cache 只 metadata；`RELEASE-STATUS` 仍有 stale bytes/files/SHA；dirty compiler.py +6 行 | RBC:17-21,99,125,157,179-187；RFDE:16-20,149,218,241；RCK:20,142-148；RCP:21,196,204 | 六欄 version-resolution（expected product/artifact/ZIP SHA/runtime tree/mounted cache/AES consumer binding）任一不一致即 fail-closed；已驗 bytes 不得被新 label 覆寫；dirty diff 只作待審 CR；doctor 檢查 live semver；新版本重新 build/tests/repack/evidence |
| ADV-06 | P0 | **SBB 雙消費者未證**：`capability_routing.pa_sbb.consumer` 只有 `fde_execute`；PACK03/04/readme 與 consumer 記載有落差；dirty +6 行無 decision_id/digest/consumer/tests；選中≠install≠qualified≠consumed | B:420-486；G:355,433；RBC:60,112,166,183,288；RFDE:51,98,207,330 | 版本化 `consumers`/`consumer_bindings` 保 legacy reader；SBB producer 一份 decision_id/digest，於 PACK03 ADR、PACK04 Task/Tool、FDE TRC 三處同 digest readback；無 grant/未 qualify 只能 `TOOL_HOLD/NO_INSTALL`；補分叉 decision、orphan、selected-only、license missing、//latest 負例 |
| ADV-07 | P0 | **ABAR/RRR/FSAR 分層失真/缺件**：repo 無 `ABAR`/`RRR`/`ADMITTED_FOR_*`；只有 FSAR TOML/`AES_FULL_SCOPE_REVIEW`；`tests/test_core_lane_admission.py` 不存在；r12 FSAR 是舊 subject 且施工後，不可作 v1 ABAR；三種 verdict 不可同稱 PASS | RCP:19,50,85-87,106-108,158,231,240,253,381；RBC:65,145,190,290；RFS:42,64；G:92,257-260 | 先建 RRR/ABAR/Task-Phase/FSAR 四 Profile schema/evaluator/verdict enum（保留 FSAR ACCEPT），各綁不同 subject/authority/criteria；ABAR 必須 pre-grant 且 Reviewer 不發 Grant/terminal；fresh raw/invalidated state；未實作前 G05/G06 維持 MISSING/HOLD |
| ADV-08 | P0 | **A1/A2 pytest parser 未修且命名碰撞**：r12 advisory A1 會把非摘要尾行/假失敗納入而誤收；A2 拒合法 decorated summary；現有 `pytest` 綠/摘要可掩蓋。另有 Assure 九閘的 A1–A9 與 r12 advisory A1/A2 同名，需求若只寫 A1/A2 會指涉不明 | G:109-114；F:351-368；RFDE:20,66,77-78,101,119,207,331 | 在既有 full_scope reporter/parser 做最小修補，不只另寫競爭 parser：summary 必須是最後非空行 grammar、整份 transcript 不得含 failed/error/crashed/skipped-required；同時保留 A2 decorated valid 正例；A1/A2 命名用 `R12-ADV-A1/A2` vs `ASSURANCE-A1..A9`；保存 r12 既有 deselected/rerun/ANSI policy 與舊 cases |
| ADV-09 | P0 | **六 member bundle 相容風險**：r12 `bundle.json.files` 是六 payload（packs01..04、dag.tsv、discovery.json），`bundle.json` 只是 control manifest；舊五 member reader/bridge 可能把 discovery 當 optional/漏掉，或把 `revision.json` 當第七 member；PathGuard 未全測 | B:489-570；G:357-369；RBC:47,61,113,143,167,184,269,289 | 凍結 schema1 六 payload exact set；bundle.json 不列入六 member；舊五 reader 相容遷移與 unknown/extra/missing member 顯式 reject；PathGuard traversal/absolute/symlink/reparse/case duplicate；tamper/hash/舊 hash 覆蓋負例；不得硬升 schema2 或暗加第七 member |
| ADV-10 | P0 | **CEE 不可宣稱**：無 matched Native/r12/candidate 三臂、無 host telemetry/held-out；外部論文與教程 3×/95%/70%/79,528 是 SUPPORT/講者說法；CEE 固定 `DESCRIPTIVE_ONLY`，相對優勢硬門檻已撤回；106 不能寫成全本輪逐項新測 | RFS:64,74；RCP:90,229；RFDE:53,104,236,345；RBC:50,64,170,202；RCK:54,276-281；RTUT:13,22,210-215 | 建 E0–E3 測量契約與預註冊：同 task/model/host/budget/seed/held-out；分母含 accepted outcomes 與 reviewer/rework/token/wall/retry；缺資料 `null`、不得填 0、zero accepted 未定義；只做 diagnostic/descriptive，不設 Superiority Release Gate；所有教程數字標 `NOT_MEASURED` |
| ADV-11 | P1 | **治理過重 / 重複審查與帳本膨脹**：Owner 要求研究 LOOP 別過度稽核，RRR 卻可能要求所有來源雙源/fresh independent；四套 G 編號與多套 CR 帳本同號不同義，summary open_p0 只是完整風險表子集，易造成形式全綠或全體重審 | RFS:74,95,203；RCK:166,168；RBC:190,196；RFDE:224,240,335；RCP:38,133,267；C:1186-1254；G:420-442 | 以風險分級 review matrix：格式/digest/schema 用 deterministic check，重大/高風險/正式 AMBP 才 full fresh semantic/RRR；低風險 lean RRR 仍記 `LIMITED`；統一 namespace/CR crosswalk，以 full risk register 為 canonical（e.g. FDE 27 P0/13 P1/1 nonblocking，非摘要 13）；J5/外部評測/作品授權保持 nonblocking；避免無 consumer 的重複 receipt |
| ADV-12 | P0 | **隱性刪 scope / 分母縮水**：把 242 機械列或 58 curated、45/32 歷史列當語義完成；把 106=14+92 縮成 14 active/22 cases；context 投影刪掉安全/rollback/AC；缺 case 被改稱 doc-only；reviewer 只讀 maker 裁剪 subset；舊 r12 receipt 重用 | RFS:64,74,149,205；RCK:62,107,120,176,239；RBC:61,63,80,202；RFDE:201-210,226,328-333；RCP:89,95；RTUT:250,255,319 | 建不可變 outcome/case universe 與 exact-set closure；任何新增/修改走 CR mapping，不縮分母、不以 skipped/partial 補綠；Context 十欄與 full Outcome Universe 不可少；缺 case 不得 doc-only；舊 receipt 以 subject/scope/digest 隔離；242 只 mechanical，另立 242 semantic ledger，58 只 seed |
| ADV-13 | P0 | **教程證據膨脹**：10/10 卷與 242/242 機械索引被寫成語義 PASS；58 curated 被說成全冊 quality；同課重錄被當多 origin；ASR 命令與教程數字被升格 SLO/Oracle | RTUT:15,22-23,100,250,255,301-324；RTUT:reverse-audit.md:1-14；TUT:coverage-matrix.csv 的 EXT-08 `NOT_RUN` | AMBP 禁用「242 semantic complete」字樣；R0-16 維持 OPEN/HOLD；每個 source disposition 需 quote/locator/role/consumer；重錄先依文本/課程去重；ASR 命令需官方 primary 核對；58 列只作 backlog，不可降 formal gate；所有量化 `NOT_MEASURED` |
| ADV-14 | P1 | **同源/外部證據被誤升**：五藍圖同源；外部只搜尋表面/附件引用；官方 repo 存在≠本機 CLI/ABI/probe；`challenge RESISTED` 不能當全網證明；`report-audit PASS` 只是 coverage heuristic | RFS:182-190；RCK:50,112,157,239；RTUT:41,301-312；RCP:293-348 | 每 material claim 記 `origin_count`、quote、semantic_alignment、challenge tested_candidates；同組織/repo/mirror 只算一 origin；external 限 SUPPORT/ATTACHMENT_CITED，需 direct U1 bytes hash 才可 VERIFIED；report-audit/manifest 只結構 checks；negative INSUFFICIENT 保留 |
| ADV-15 | P1 | **測試/計數替代**：279 `--collect-only` 被當 PASS；675/750 歷史 PA 測試、277 passed 舊 subject 不能證明 v1；36 Core TT 候選檔不存在、54 FDE/36 BC 候選 nodes 非現存 pytest；risk summary 13 P0 掩蓋 27 個 P0 | RCP:16,119-134,253,263,370；RFDE:95,125,224,240,335；RBC:15,196；RFS:64 | 建 exact-node registry：`test node id + subject digest + oracle + raw + exit`；collect-only/舊測試/文件數不計 PASS；每個 summary count 從 canonical ledger 生成；補 full risk crosswalk 與候選到實作 node 的 mapping，缺 node 即 NOT_RUN/BLOCKED |
| ADV-16 | P1 | **PKW/Code KG 與領域驗收的隱形空洞**：藍圖 §10 PKW/Code KG/ACL/locator、FDE 7.5 CLI/API/Web/RAG/Windows/Brownfield/plugin 領域驗收與 BC07 五 domain fixture 在前序報告多只一句帶過或 partial，易被高階「全棧」掩蓋 | G:319-342；F:373-378；B:510-520；RBC:80,114；RCK:117 | 正式 REQUIREMENTS 增列 PKW/Code KG 與六 domain 條件式條款；各有 exact fixture、ACL/越權/刪源/無 locator negative、官方 MUST/SHOULD/MAY mapping、不強制不適用工具；無 evidence 不得以「通用核心」省略 |

## 4. 回報統計與結論

- 六研究目錄：6；本地清冊 entries 537（重疊），唯一路徑 225；main reports 6/6 均 `LIMITED`；report-audit 6/6 僅 heuristic `ok`。
- 教程：10 卷、242 SRC（242 唯一）、137,106 行、4,683,839 bytes；親算 bytes+SHA 10/10 相符；機械 triage 166 CANDIDATE_METHOD / 76 DEFER_TOOL_EVAL。
- Curated：58 rows = 44 ADOPT_CANDIDATE + 12 SUPPORT + 2 REJECT；`admissible` 5 群覆蓋 56 rows；`defer_or_reject` 7 群；引用 110 唯一 SRC-ID，缺 0；coverage matrix 93 rows，10/10 卷 mechanical COVERED。
- Reverse backlog：**24** 項（source/OIRP 4、CKRS/evidence/PKW 4、review/SBB/AMBP/JIT 8、FDE/Assure/Deliver/CEE/治理/tools 8）。
- Adversarial findings：**16** 項（P0 12、P1 4），涵蓋來源反向、工具防降級、單一 Owner/唯一 terminal、Native host、版本 label/bytes、SBB 雙消費者、RRR/ABAR/FSAR、A1/A2、六 member、CEE、治理過重、隱性刪 scope。
- 結論：**HOLD** 將教程或六 R0 報告當作 v1.0.0 正式驗收；可把它們作為 REQUIREMENTS 反向核對與 negative fixtures 的輸入。所有本地證據維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`、CEE `DESCRIPTIVE_ONLY`，不得宣稱 J5/Release。
