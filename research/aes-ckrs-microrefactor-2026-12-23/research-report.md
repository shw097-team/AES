# AES-CKRS 微重構升級 — R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 主研究計畫：《AES-CKRS_微重構升級_研究計劃》（`AES-R0-CKRS plan.1`，1653 行，SHA256 `a04ab8ff86189844a96a7d9bfe7efb2e4815276c2135e6ade50380986f505145`）
- 承接基線：`research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/`（AES R0 full-stack；LIMITED）；AES main `6a11fa9870a674c336712f65616215bf11c6e196`；AES-CKRS main `1323841667cacc78aa30caf397e5c3415c32b1af`（v0.6.0）；mounted CKRS `0.7.0`（tree `5419ce27…`）
- 研究狀態：**`LIMITED`**（R0 研究整合完成；v1 施工／Release 未授權；`host_authenticity_verified=false`；本地證據 `TEST_ENV_ONLY`）
- 唯一 canonical writer：Main；3 個原生唯讀子代理並行；未修改 AES/AES-CKRS 原始碼或歷史證據

## Summary 摘要

**最終裁決：ADOPT 既有 CKRS 的微重構方向；HOLD AES-CKRS v1.0.0 施工與 Release。** 保留六項能力、三個 Skills、AIKD 四層、按需六路檢索、O0–O8 動態研究、四軸證據／RRR、Verified Prefab 與雙核心同 digest 交接；不建立第二研究 Mission、第四 runtime、第二 planner 或新的知識 SSOT。主計畫自述「不建立第二研究 Mission、第四 runtime 或新的權威資料庫」為候選，明示「FAIL-CLOSED（研究未執行、施工未授權）」。見 `AES-CKRS_微重構升級_研究計劃.md:3-5`、`:143-299`。

本輪把主計畫的 12 個 K 包逐包拆成依賴、工件與退出正負例，並以本地實測補上部分 K01/K05/K07/K09 的 runtime 結構證據；但未完成 K02 配對成本、K03/K04 原始 AIKD／NRTV 與 242 條逐項語義、K08 跨域預製件、K09 fresh RRR、K11 同 digest 真消費、K12 v1 驗收。**正確結論是 `LIMITED` 而非 `COMPLETE`。**

### 最重要的五個發現

1. **AES 0.11.0 與 mounted CKRS 0.7.0 仍不相容**：AES profile 同時寫 plugin binding `0.7.0` 與 product pin `0.6.0`；`aes doctor --ckrs-root` 實回 `BINDING_MISMATCH`（expected 0.6.0/tree `6ec12…`，observed 0.7.0/tree `5419c…`）。`AES/src/aes/research_adapter.py:19-21,53-69` 硬釘 0.6.0，會拒 mounted 0.7.0。這是 P0 版本／ABI CR，不是可用文件改名解決。
2. **CKRS 0.6.0 本體可用且有 122 passed，但文件有衝突副本**：AES-CKRS main `1323841` tag `v0.6.0`，plugin-dist 版本 0.6.0、tree `6ec12…`；實際 ZIP 為 255,955 bytes／56 files／SHA `47cdbbcc…`。`RELEASE-STATUS.md:25-26` 另一段仍寫 224,596 bytes／52 files／SHA `97cd70ca…`／tree `1ba016…`，與實際 artifact 及頂部 v0.6.0 宣告不一致，需 K01 修正不能拿舊段冒充現版。
3. **mounted 0.7.0 可跑 CLI 但不能當已合格新版**：`ckrs.py version` 得 0.7.0、tree `5419ce27…`；`capabilities` 為 `PARTIAL_BLOCKED_CAPABILITIES`（18 項能力，1 項 `native_subagent_orchestration` 需 host receipt）；`qmd-doctor` 得 QMD 2.9.0 binary probe OK、**models missing**（3 個模型皆缺，`ready=false`），只能 lexical fallback。逐檔比對顯示 runtime 模組清單相同，7 個 .codex-plugin 變更與測試目錄差異不能單獨證明功能升級；0.7.0 也無同 tree 回歸收據。
4. **AIKD 與語義證據仍未替代 Raw**：mounted `aikd.py` 明定預設 `PARTIAL_PREVIEW`，`PASS_REPLACEMENT` 需獨立 NRTV 簽章＋DOC-00/EEE/consent；前回合已確認三分母是來源／語義／正文分離，242 個標題只機械盤點、非逐條語義審查。`evidence-verify` 前回合 2 個 material claims 因同源全數 `INSUFFICIENT`。
5. **歷史成本反證必須保留**：CKRS v0.5 public-RFC dev pilot 是 `COST_FAIL`：wall 1.7285×、主 tokens 3.0561×、總 tokens 3.1428×，盲評偏好 4:4；0.6.1/0.6.2 標為 `DEPRECATED_COUNTEREXAMPLE`。新版沒有新的同模型、同任務、held-out 三臂 telemetry，不准宣稱比 Native 快、省或更優。

## Timeline 時間線

- **2026-12-18**：CKRS v0.3.0 formal primary（歷史）；v0.3.0 evaluation v2 為 frozen historical evidence。
- **2026-12-19**：v0.5.0 reactivated primary；v0.6.1／v0.6.2 因 `EVAL_INVALID_CEILING`／`INVALID` 與高成本降為 deprecated counterexample。
- **2026-12-21**：CKRS v0.6.0 R2-P8 remediation 發布 primary；AGENTS/RELEASE-STATUS/VERSION 主張 122 passed、ZIP 56 files／255,955 bytes／SHA `47cdbbcc…`。AES-CKRS HEAD `1323841`。
- **2026-12-22**：AES v0.11.0／AMBP r12 發布 main；pytest 277 passed／2 skipped；manifest 903 files verified；loop status `STRUCTURAL_PASS_ONLY`；r12 FSAR 本地 ACCEPT，106 committed universe（14 active＋92 inherited）。
- **2026-12-23**：出現《AES-CKRS_微重構升級_研究計劃》候選 R0 plan.1，自身 FAIL-CLOSED；本輪以 3 個原生唯讀子代理、2 個嚴格 CKRS 搜尋、QMD/doctor/capabilities 實測與 CKRS brief/jit-init 形成新 run。

## Authority 法位與來源角色

Owner 最新明確授權／撤回 > 已批准現行 AGENTS／AMBP／OpenSpec > 本輪指定候選藍圖及研究計劃（研究範圍，不自動升格）> 歷史討論與藍圖 > 外部 SUPPORT；衝突登 CR，不以較新文件自動覆蓋正式規範，Main 是唯一 canonical writer。`AES-CKRS_微重構升級_研究計劃.md:83-85`、`:1651-1653`。此研究以候選計畫為主研究視角，**不把任何計畫的 ADOPT 段或工具測試當 Owner 正式 CR、Grant 或 v1 驗收**。

## Intent 原始意圖與設計原意

**Owner 原始意圖**：針對單一、非工程背景 Owner，讓系統以 Native Codex 自主完成研究、理解、設計、實作、驗證、修復、交付與持續改善；不希望重造外部輪子，不想逐階段手動操作，也不接受 AI 自我宣稱完成。討論中 O-01～O-28 與「單人非工程 Owner、Native AI Agent Coding 為實際執行引擎、雙核心研究與工程能力」的定位，屬 Owner 意圖與候選規範材料；其中「不希望每次重新研究相同內容」與「希望長期知識可累積」直接導出本輪 CKRS 微重構主題（《AES v1.0.0 全棧全域面微重構升級_討論.md》:18560-18599；研究計劃:3-5）。

**CKRS 設計原意**：六能力（Knowledge Search、AIKD、Research、Technical Investigation、Evidence Verification、RCA Research Provider）＋三 Skills（`knowledge-search`、`research`、`technical-investigation`）；研究不是「多跑幾次搜尋」，而是 `Authorized Sources → Brief/OutcomeContract → O0–O8 → Evidence → RRR → Handoff`，並以 Raw 原件、語義軸與獨立審查抵抗摘要漂移（`AES-CKRS_微重構升級_藍圖.md:134-147`、`:225-299`、`:411-460`）。對文檔中助理的「ADOPT」段落只視為 SUPPORT，不自動成為 Owner 規範。

## Requirements 需求與要求

| 需求 | 必須保全 | 本次檢核／限制 |
|---|---|---|
| 單一權威 | 一個 Native Goal、Main 唯一 writer、AES 控制 Grant/Effect、CKRS 不修改 canonical、不自治 Mission 終態 | 以既有 AGENTS/invariants 驗；本輪無 code 修改 |
| 六能力＋三 Skills | Search／AIKD／Research／Technical Investigation／Evidence Verification／RCA Provider 不以任何一項被新 Runtime 取代 | mounted `capabilities` 18 項、三 skills 存在；版本仍 mismatch |
| AIKD 保真 | Raw→Structural→Semantic→JIT 四層；DOC-00/EEE/5 routes/12 slots/8 capsules；來源／語義／正文三分母不混；未授權不 mimicry | runtime 存在且預設 PARTIAL_PREVIEW；原件/NRTV 仍未齊 |
| 檢索 | 六路按題型；exact lexical 優先；QMD hybrid 只適用有模型/索引/ACL/配置；15 秒 deadline；fallback 標記；ACL/scope/新鮮度分離 | QMD 2.9.0 binary probe ok、models missing；本輪無真 hybrid PASS |
| 動態研究 | O0–O8；只有 O4 真 gap 開 O1b/O3b；只有反例/高風險/低支持/裁決翻轉開 O6；只輸出單一 canonical report | 本輪 O0–O8 動態狀態可追；既有 R0 run 已曝 4 gaps |
| 證據 | 四軸：provenance、independence、semantic alignment、challenge；material `VERIFIED` 需兩個真正獨立 origin＋原句語義對齊 | 前回合 same-origin 折疊；本輪不升格 |
| RRR | 十軸含 authority、coverage、provenance、independence、semantics、contradiction、applicability、outcome use、data safety、cost/status；缺 telemetry 不造數 | RRR 尚未由 fresh independent reviewer 執行 |
| 重用／Prefab | 版本、ACL、前提、正負例、有效期、實際 consumer；一次成功不是通用；來源變更即失效 | 只有方法與 vault 局部讀回；無跨域 held-out |
| 交接／RCA | same digest 的真 PACK03/04/consumer receipt；C08 只做研究與鑑別，不寫 canonical、不解除 effect UNKNOWN | 有結構 adapter/bridge；mounted 0.7 被 AES 拒絕；無真 OIRP/FDE 消費收據 |
| 有界與誠實 | 3 輪交付、同根因 2 策略、UNKNOWN reconcile-first；TEST_ENV_ONLY／host_authenticity_verified=false；CEE DESCRIPTIVE_ONLY | 維持；不得以 audit/manifest PASS 當語義或宿主 PASS |

## 痛點與問題點

主計畫列 11 個症狀（均為根因假說，不是已證）：版本混淆、研究成本高、AIKD 正文空洞、檢索誤判、Context 膨脹、研究靜態化、經驗污染、引用不等於支持、RCA 重疊、交接孤兒、完成幻覺（研究計劃:87-111）。本輪另以實測確認／列出以下可觀察現象：

- **版本／發布口徑漂移**：AES profile binding 0.7.0、product pin 0.6.0、mounted tree `5419c…`、AES 0.11 doctor 實拒、adapter 硬釘 0.6.0；`RELEASE-STATUS.md` 不同段落對同一 0.6.0 ZIP 給出不同 bytes/files/SHA。
- **能力表面可用 vs 真條件不足**：CKRS `capabilities` 18 項中 `native_subagent_orchestration` 只有 `HOST_RECEIPT_REQUIRED`；`aikd` 僅 `AVAILABLE_CANDIDATE_PARTIAL_PREVIEW`；`qmd` 雖 `AVAILABLE_CONFIGURED`，doctor 實際 `MODELS_MISSING`，無法跑真 hybrid；KB production endpoint 為 `WIRING_AVAILABLE_ENDPOINT_REQUIRED`，本機 fixture 不能當真 ACL。
- **知識分母混用風險**：242/242 是 title/index rows，45/32 是歷史待對帳清單，`PARTIAL_PREVIEW` 的槽位命中不是正文可得或 replacement 證明。使用者要「知識可累積」但得不到未授權／未經獨立評估的假知識。
- **成本風險**：CKRS v0.5 的 COST_FAIL 與 v0.6.1/.2 高成本反例已存在；若沒有新的配對三臂與 telemetry，任何「更省」都是宣稱。
- **交接風險**：若把 `research-report.md` 或 handoff JSON 的存在當成 OIRP/SBB/FDE 已消費，會形成孤兒證據；必須同 digest consumer receipt。

## Goals 目標與成果

主計畫的 12 個 K 包是**研究工作分類，非 12 個 Agent、12 個常駐服務或 12 份獨立報告**。各包目標、依賴與必要成果：

| 包（對應父 R0） | 依賴 | 必要成果／退出重點 |
|---|---|---|
| K01 → R0-06 | 無 | `version-matrix.json`：六能力、三 skills、bridges、Owner chronology、產品／包／tree／歷史版本分離；同域 SHA 一致才可接受 |
| K02 → R0-17 | K01 | `cee-raw.jsonl`：歷史 COST_FAIL 重現與 Native/current/candidate 配對；四 strata×2 repeats；缺測 `null`，不以歷史外推新版 |
| K03 → R0-07 | K01 | `aikd-obligations.tsv`：45 REQ／32 drift 逐列追／三分母／DOC-00/EEE/12 slots/8 capsules；新增/修改/刪除/撤權負例 |
| K04 → R0-07 | K03 | `corpus-coverage.tsv`：十卷 242 SRC 逐條 quote/locator/disposition、shard merge、NRTV 缺件與 partial 負例 |
| K05 → R0-08 | K01 | `retrieval-trials.jsonl`：lexical／QMD／native symbols 適用性、ACL、stale、15 秒 fallback、NO_MATCH/NOT_CONFIGURED/ACCESS_DENIED 分離 |
| K06 → R0-13 | K03,K05 | `context-contract.json`：最小充分 mandatory constraints＋原文 refs；移除約束、stale、錯 scope 必阻斷 |
| K07 → R0-06 | K01,K02,K05 | `jit-state.json`：真 O0–O8，O4 gap 才 O1b/O3b、風險/反證才 O6；無靜態全開 |
| K08 → R0-14 | K06,K07 | `prefab-eval.json`：trajectory/prefab 版本、到期、ACL、positive/negative applicability、held-out 跨域負例、真 consumer |
| K09 → R0-15 | K07 | `claim-ledger.jsonl`：四軸證據、雙 origin、原句 quote、challenge、fresh reviewer 同 digest RRR |
| K10 → R0-12 | K07,K09 | `rca-handoff.json`：凍結 repro、競爭假說、單變量鑑別、反證；未區辨 `UNVERIFIED`；不寫 canonical |
| K11 → R0-08 | K03,K05,K06,K09 | `consumer-receipts.jsonl`：AES-KB／雙核心／Chat 限制；同 digest 的 OIRP/SBB/FDE 真消費，拒孤兒收據與跨 host cached PASS |
| K12 → R0-18 | K02,K04,K08,K10,K11 | `research-handoff.json`：整合 claims/CR/SBB/ABI/變更/測試；fresh RRR；僅交 R0-18，**正式 FSAR 留施工後** |

來源：研究計劃:143-299；依賴與產物均在 machine_summary（研究計劃:543-691）重驗。注意 K02 先行幾何：K02 可先形成基線給 K07，但完整 R0-17 需 R0-03/13/14/15；不可要求 R0-17 全部先完成才開 K07，否則循環等待（研究計劃:299）。

## Findings 現況與研究發現

### 一、現行實測

| 項目 | 證據 | 判讀 |
|---|---|---|
| AES-CKRS repo | main `1323841667cacc78aa30caf397e5c3415c32b1af`，tag `v0.6.0`；plugin-dist `version=0.6.0`、tree `6ec12a4d…` | 現行 primary 0.6.0；repo clean |
| AES-CKRS artifact | `AES-CKRS/releases/ckrs-0.6.0-skills-plugin.zip`：255,955 bytes、56 files、SHA `47cdbbcc…`；pytest receipt 122 passed | 與頂部 AGENTS／VERSION 一致；`RELEASE-STATUS.md:25-26` 的 224,596/52/97cd 與 1ba016 為 stale 副本 |
| mounted CKRS 0.7.0 | `ckrs.py version`：0.7.0、tree `5419ce27…`；`capabilities` 18 項、`PARTIAL_BLOCKED_CAPABILITIES`；69 commands、9 extensions | 外掛可執行，但不具正式同 tree 回歸收據；native orchestration 仍需 host receipt |
| QMD | `ckrs qmd-doctor`：QMD 2.9.0 probe exit 0；embeddinggemma/qmd-query-expansion/qwen3-reranker 三模型 missing；`ready=false` | 真 semantic hybrid 未配置，不能把 lexical 當 QMD PASS |
| AES 0.11.0 | main `6a11fa987…`；version 0.11.0/r12；doctor expected CKRS 0.6.0 tree `6ec12…`、observed 0.7.0 tree `5419…`→`BINDING_MISMATCH`；`research_adapter.py:19-21` 硬釘 0.6.0 | mounted 與 adapter 不相容；P0 CR 未解前不能說「AES 已綁定 0.7.0 可用」 |
| AES 基線 | `pytest 277 passed, 2 skipped`；manifest 903 files verified；`loop status STRUCTURAL_PASS_ONLY`；r12 FSAR local ACCEPT（14 active＋92 inherited，7 advisory） | 僅歷史 subject／TEST_ENV_ONLY；不為 CKRS v1 或 v1.0.0 發放 PASS |

### 二、K01–K12 狀態矩陣（本輪研究）

| 包 | 本輪狀態 | 已取得／可查證據 | 仍 OPEN 的阻塞 |
|---|---|---|---|
| K01 | `PARTIAL_LOCAL` | 雙版本 CLI、tree、ZIP artifact、doctor 正反例、adapter 拒絕；實跑 version/capabilities/qmd-doctor | 單一 product pin、0.7.0 來源 commit／同 tree 回歸、RELEASE-STATUS stale 段修正、Owner CR |
| K02 | `NOT_RUN` | 歷史 COST_FAIL 事實可讀 | 無新三臂、盲評、真實 provider token/cost trace；不可由歷史推導新版 |
| K03 | `PARTIAL_LOCAL` | mounted AIKD 預設 PARTIAL_PREVIEW；DOC-00/EEE/12/8 欄與三分母在 code/文件；先前 R0-07 gap | 原始 AIKD ZIP／45 REQ／32 drift 逐條語義、consent、獨立 NRTV、刪除/撤權負例未完成 |
| K04 | `OPEN_GAP` | 10 卷／4,683,839 bytes／137,106 行／242 SRC index 機械盤點；本研究未完成逐 SRC 正文 adjudication | 242 條 quote/locator/disposition、shard merge、盲評與 partial 負例 |
| K05 | `PARTIAL_LOCAL` | exact search 可跑；QMD 2.9.0 binary 與 models 缺；capability 顯示 parser/KB wiring 有條件可用 | 真 QMD hybrid／15s/stale/ACL/server endpoint/Tier2 U1 raw 未跑；本輪無真 hybrid PASS |
| K06 | `PARTIAL_DESIGN` | brief／summary-first／context 方法與 mandatory 欄位見計畫與 runtime；no second planner | 實作 minimal vs full 同約束實驗、移除約束/過期/錯 scope 負例未跑 |
| K07 | `PASS_STRUCTURAL_LOCAL` | 本輪 brief/jit-init/status、O0–O8 狀態；前回合 O4 gap→O1b/O3b、O6 challenge 收據可查 | 動態 DAG 結構 PASS 不等於研究語義或 RRR PASS |
| K08 | `PARTIAL_DESIGN` | vault 讀回與 freshness 方法可查；Prefab 生命週期文件有 | 無 qualified prefab 同域正例/跨域負例/ACL 撤權/真 consumer；不得把一次成功當通用 |
| K09 | `PARTIAL_LOCAL` | evidence-verify 四軸與 challenge 命令已存在；前回合 2/2 同源 claims `INSUFFICIENT`；challenge 3 candidates RESISTED | 新主 Plan 下 fresh independent RRR、逐 material claim 雙真 origin 尚未完成 |
| K10 | `PARTIAL_DESIGN` | C08 technical-investigation 有隔離重現／假設歧異方法；prior run 無新 RCA 實驗 | 無同 repro 競爭假說與 FDE handoff consumer raw；`engineering_fault` 三路 routing overlap 需 K07/K10 驗 |
| K11 | `PARTIAL_STRUCTURAL` | AES 有 research_adapter／ckrs bridges；Chat/Codex 邊界文件明確；mounted 0.7 目前被 AES 拒 | 無同 digest OIRP/SBB/FDE 真消費收據、ablation consumer、跨 host 限制測試；adapter pin 待解 |
| K12 | `NOT_RUN_FOR_V1` | r12 歷史成果、prior R0 研究報告與 54 files manifest 存在；本輪報告整合 | Owner 正式 CR、同 subject RRR/ABAR、新 FSOC／Oracle、fresh FSAR、v1 真實安裝／回滾／release readback 全未做 |

### 三、技術選型與架構共識

- **唯一架構**：Native Codex Main／Goal／Plan／Tools／Worktree 為執行主體；AES Thin Control 做 Grant/Lease/Fence/Effect/FSOC；CKRS 六能力與三 Skills 做知識／研究；Compiler 做 OIRP/SBB design-time/AMBP；FDE 做 Execute/Assure/Deliver 與 RCA。CKRS 不把 GraphRAG、LangGraph、Strands 或其他 Agent Framework 變成第四 runtime（藍圖:225-300、545-569；計畫:139、299）。
- **AIKD 四層**：Raw（原件 SHA／locator）→Structural（解析／切片血緣）→Semantic（DOC-00/EEE/12 slots/8 capsules，正文欄）→JIT（最小充分 context）；5 routes `DESIGN/IMPORT/SEARCH_ONLY/EVAL/DRIFT_PROBE`；三分母：合格來源、採納群、正文槽，不能互相替代。見藍圖:349-407；計畫:169-192。
- **檢索除以題型 routing**：lexical（rg／git grep）、Markdown FTS、QMD hybrid、跨專案唯讀並讀、成熟 parser、授權公共網（U1 GET-only）；QMD 15 秒 deadline，逾時 `FALLBACK_LEXICAL` 不是 hybrid PASS；無授權／未配置／真零命中／拒讀分離（藍圖:309-345；計畫:195-205）。
- **研究 DAG**：brief→O0 範圍→O1 摘要優先檢索→O2 大綱→O3 深讀→O4 gap→條件式 O1b/O3b→O5 四軸證據→條件式 O6 challenge→O7 唯一報告→O8 audit/manifest。見藍圖:411-460；本輪 `jit-state.json` 為 O0–O8 狀態實測。
- **交接與可重用**：CKRS→ResearchHandoff（scope、digest、四軸、限制、來源）→OIRP / SBB design decision→AMBP→ABAR→FDE TRC；只有同 digest 的真正 consumer receipt 才算消費；Charts/Chat 平台不可假借 Codex CLI／QMD／subagent 能力（藍圖:545-569；計畫:273-283）。
- **C08**：只提供研究供應者／候選根因與鑑別建議；FDE 才擁有修補／effect 權，UNKNOWN effect 先 reconcile，不重送；規格根因回 Compiler REVISE（藍圖:514-529；計畫:260-270）。
- **外部技術選型**：Native lexical／rg 先行；OpenSpec／pytest／Git 等既有工具 KEEP；QMD 2.9.0 僅候選且有模型/授權/延遲條件；Docling/MinerU 僅 parser 缺口、tree-sitter/SCIP 僅符號、GraphRAG 僅跨關係收益且未證，不自動安裝；熱度未建立時間序列，不能宣稱「2026-11 後最熱最佳」（計畫:117-139）。

## Comparison 比較與對照

### 計畫、藍圖與前回合

| 面向 | 新 CKRS 主計畫 | CKRS 藍圖／前回合 R0 | 本輪裁決 |
|---|---|---|---|
| 包數 | 12 K 包（K01–K12）對映父 R0 | 總 R0 18 包；K 是 R0 子分類，不是 18 包替代；主計畫仍稱 R0-06 等 | 不可把 K 12 與 R0 18 或 48 子義務混數；K04 仍應補 R0-16 子義務 |
| Gate | K-G01–K18 共 18 研究 gate；checkrun K01–K12 | R0 主計畫 G01–G12、產品 Release G01–G12、CORE G01–G18、FDE G01–G18 | **命名碰撞**：Task 用 namespace `K-G / R0-G / B-G / E-G`，不可互認同號 |
| 風險帳本 | CR_OPEN-K01–K36 | 主計畫 CR-R0-01–15、藍圖 CR_OPEN-01–20、CORE 22 項 | 需要 1:1 crosswalk；本輪保留新 K CR 為主，不改舊 CR 編號 |
| 輸出範圍 | 12 工件（version-matrix…research-handoff）+ metadata preflight | 陳述式 R0 包、strict audit、manifest、54 files 交付 | machine_summary 只證明形狀（12 ids、NOT_RUN），不證明授權、DAG 或語義 |
| 來源數 | 計畫 §1 列 31 名稱／21 去重；藍圖稱 17 主要 MD | 本輪授權目錄遞迴 11 份主要檔 + 10 教程；前回合 23/54 files | 清點分母要固定；`KT-005` 的「all 17 files」需 expected manifest，不能用 17/11/31 混用 |
| 版本 | 0.6.0 product pin、mounted 0.7.0 plugin；0.5 歷史／0.6.1/.2 反例 | AES 0.11.0/r12 仍 NORMATIVE；0.7.0 非正式 release | 不可把 0.7.0 掛載當 v1 版本；K01 先做版本 ABI CR |
| AIKD | 強調 Raw→Semantic 與 NRTV、三分母；預設 PARTIAL_PREVIEW | 前回合已確認無原 ZIP/NRTV、242 只機械索引 | K03/K04 只能標 LIMITED；保留 Raw，不升 replacement |
| 外部研究 | HALT、cost-aware retrieval、claim verification、epistemic drift、QMD glossary、GitHub secure use | HarnessTax、SkillRSI/S-Code、HarnessFlow、LLM Wiki vs Raw、SpecEngineeringBench | 方向 SUPPORT；無 AES 新實測，不增加 Relative Advantage Release Gate |

### 版本身分對照（避免混稱）

- 產品版本：CKRS `0.6.0`（AES-CKRS repo `1323841`；plugin tree `6ec12…`；122 passed；ZIP 255,955 bytes/56 files/`47cdbbcc…`）。
- 套件／顯示：mounted CKRS `0.7.0`（tree `5419ce27…`）；plugin.json displayName 仍寫 `CKRS-0.6.0`；AES profile bindings 寫 `0.7.0`，product pin 寫 `0.6.0`。
- 契約族：`ckrs-v0.5.0` 是 handoff adapter contract family，不是產品版本；`0.5.x` 是歷史 baseline；`0.6.1/.2` 為 deprecated counterexample；`v0.5.2` 是 0.6.0 rollback LKG（歷史）。
- 規則：任何「0.7.0／0.6.0／0.5.0」引用都必須帶維度（產品版本、plugin tree、adapter contract、歷史 tag）與 exact receipt；禁止只寫「最新版」。

## Counterevidence 反證與反例

1. **重 Harness 未必更好**：HarnessTax（arXiv 2612.05657）顯示重 harness 成本可達較輕方案 2.1×，成功率未見顯著改善；CKRS 0.5 `COST_FAIL` 與 0.6.1/.2 deprecated 與此一致 → 拒絕「每題全 O0–O8 + 常駐多代理」與「工具膨脹」，採 JIT 條件升級。
2. **流程文字不等於遵守**：Process Requirements（arXiv 2612.12229）平均遵守率約 38.4%–52.5% → 支持 Evidence/RRR 需 runtime receipts，但也要求 receipt 真正有 event/hash，不可只靠文件。
3. **覆蓋/綠燈不等於揭露缺陷**：SpecEngineeringBench（arXiv 2611.32973）高測試覆蓋不保證缺陷揭露 → K09/RRR 不得只看 report-audit PASS 或 label 覆蓋。
4. **多代理不是免費增益**：More Agents, More Samples, or More Thinking?（arXiv 2611.17610）與 Parallel Subagents（arXiv 2611.33893）→ 2–3 唯讀 lane 有任務適合與成本條件，4 lane 需分波，不能把 Python threads/fixture 當原生子代理。
5. **Wiki/AIKD 不是天然替代 Raw**：LLM Wiki vs Raw（arXiv 2612.35420）品質不穩定、編譯成本可能超線性、長 context fact loss 7–25%；支持 AIKD 四層與 raw 回查，但拒絕「編譯 Wiki 必然省 token/更好」。SkillRSI（2612.07398）雖報作者自報增益，也不能外推 CKRS／Flash 或跨域通用。
6. **歷史成本反證**：CKRS v0.5 public-RFC `COST_FAIL`（wall 1.7285×、主 tokens 3.0561×、總 tokens 3.1428×、盲評 4:4）及 0.6.1/.2 `DEPRECATED_COUNTEREXAMPLE` 必須保留；無新三臂資料時所有改善為 `NOT_MEASURED`。
7. **明確拒絕的過度設計**：第四 runtime／第二 Planner／LangGraph/Strands 整包引入、預裝 GraphRAG/tree-sitter/Docling、AIKD 摘要代替 Raw、以 242/242 標題或 45/45 REQ 當語義完成、單次成功 Prefab 通用化、無界自我演化、跨 host cached PASS、用結構 run-audit 冒充真研究/宿主 attestation。

## Conflicts 衝突與裁決

| 衝突／漂移 | 事實 | 研究裁決／後續 CR |
|---|---|---|
| CKRS product 0.6.0 vs mounted 0.7.0 | AES profile bindings 0.7.0、product pin 0.6.0；doctor 實回 BINDING_MISMATCH；adapter 硬釘 0.6.0 | P0 CR-K01：先裁決單一 expected pin 與相容矩陣；同步 adapter、profile、tests、doctor；未解前不可宣稱 0.7 可用 |
| `RELEASE-STATUS.md` 雙段 artifact | 實際 ZIP 255,955/56/47cdbbcc 與頂部一致；:25-26 224,596/52/97cd + tree 1ba016 不一致 | 0.6.0 實際 artifact 以實檔 receipt 為準；文件修補屬 K01 研究 CR，不得覆寫歷史 |
| `capabilities` 說 QMD configured vs doctor 實際缺模型 | capabilities 是 wiring/配置探測；qmd-doctor 三模型 missing、ready=false | 真 hybrid 未成立；只可誠實 lexical fallback／NO_MATCH 分離；K05 |
| 12 K vs 18 R0 vs 18 K-G vs 18 Release G | 主計畫 K-G 與 R0/CORE/FDE/Core 同號不同義；K04 對 R0-16 缺子義務 | 建 namespace/crosswalk；不以同號 gate 互相關閉；K12 只交 R0-18 |
| 17 vs 11 vs 31 來源 | 藍圖 17 主要 MD、授權目錄 11 份、計畫列 31 名稱／21 去重 | 固定 expected manifest＋去重規則；所有 claim 依 source manifest 計不重複；K04 |
| RRR 嚴格雙源 vs Owner 輕薄治理 | 主計畫 K09 要雙真 origin/quote/fresh review；討論要求研究 LOOP 輕薄 | 依風險分級 RRR；高風險/重大/裁決翻轉必嚴；快路只標 LIMITED，不對外宣稱 CKRS COMPLETE |
| C08 與 `engineering_fault` 三路重疊 | `capability_routing.py:20-30` 同時列 CKRS research/C08/PA RCA；K10 要 RCA 隔離 | K10/K11 以 typed feature 與 strict routing tests 精化；不得以忽略 trigger 省成本 |
| CKRS 0.7 tree 與 0.6 tree 不同 | mounted 0.7 tree 5419（多 .codex-plugin、plugin.json display/version 不同，runtime 檔案相同） | 不以 tree 差異宣稱功能升級；需要來源 commit、member-level 對帳、同 tree 回歸與 release receipt |
| CKRS 0.6 文件有 deprecated 版本 | 0.6.1/.2 是 DEPRECATED_COUNTEREXAMPLE；0.5 歷史；0.6.0 R2-P8 primary | 拒絕把 0.6.1/.2 或歷史 v0.5 當新 v1 基線；不得覆寫舊 tag/bytes；K01 |

## Gaps 缺口與 K12 交接邊界

- **G1（K02）**：沒有新配對 Native/current/candidate telemetry、配對隨機順序、四 strata×2 repeats、盲評或 provider raw；所有成本/收益 `NOT_MEASURED`。
- **G2（K03/K04）**：無原始 AIKD ZIP／獨立 NRTV；45/32 只是待追歷史列；242 條教程僅標題索引；未做逐 SRC semantic disposition、shard merge 與自評負例。
- **G3（K05）**：QMD 2.9.0 binary probe 成功但三模型 missing；無真 hybrid 索引；production KB endpoint / Tier-2 U1 direct GET 未配置。
- **G4（K06）**：無 formal minimal context contract 對照與移除必要約束負測；只能標方法／設計。
- **G5（K08）**：無合格 Prefab lifecycle、跨域 held-out、ACL 撤權、到期失效、真 consumer。
- **G6（K09/K10/K11）**：無 fresh independent RRR；無同 repro C08 多假說實驗；無 OIRP/SBB/FDE same-digest 真消費；AES doctor 仍拒 mounted 0.7。
- **G7（K12）**：無 Owner CR、同 subject ABAR、新 FSOC/Oracle、fresh FSAR、真安裝／回滾與 remote release readback。
- **交接結論**：本輪唯一可交的是 `research-handoff.json` 層級的研究整合與 OPEN CR；**不得交成 v1 FSAR、Grant、Owner 核准或 Release**。K12 只交 R0-18，正式 FSAR 留施工後；既有 v0.11.0/r12 成果不被否決，也不可借來證明 v1。

## Evidence 證據與來源

- 收據：`brief.json`、`jit-state.json`、`source-inventory.json`（61 檔）、`plan-machine-summary.json`（12 K 包全 NOT_RUN）、`ckrs-version.json`、`ckrs-capabilities.json`（18 能力／PARTIAL_BLOCKED）、`ckrs-qmd-doctor.json`（models missing）、`ckrs-0.6.0-version.json`、`ckrs-0.6.0-artifact-check.json`、`aes-doctor-ckrs-0.7.0.json`、`aes-loop-status.json`、`aes-manifest-verify.json`。
- CKRS 嚴格搜尋 ledgers：`searches/k12/query-ledger.json`（85 hits）、`searches/aikd/query-ledger.json`（963 hits），精確 lexical query；非 semantic / 非 QMD hybrid。
- 外部搜尋：`external-research.md`（2026-11-01 至 2026-12-23；`SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1）。
- `evidence/evidence-result.json`：`evidence-verify` 實跑 2 個 material claims；7 個 source records 因同屬同一 workspace 設計／實作語料而折疊為 1 independent origin，2/2 均 `INSUFFICIENT`、`research_status=LIMITED`；未把同源材料硬升 `VERIFIED`。
- `challenges/o6/challenge-result.json`：O6 對「AES-CKRS v1 尚未取得施工／發布授權」執行具名 challenge（查詢 `"construction_authorized": true`），3 個 candidate lines 無反例 → `RESISTED`、`tested_candidates=3`；僅本地來源掃描，不是全網／語義證明。

### Locator Index（可查原始位置）

- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:3-5
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:83-85
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:117-139
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:143-153
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:156-166
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:169-179
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:182-192
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:195-205
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:208-218
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:221-231
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:234-244
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:247-257
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:260-270
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:273-283
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:286-299
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:374-393
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:469-508
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:543-691
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:1651-1653
- file:AES-CKRS_微重構升級藍圖.md:349-407
- file:AES-CKRS_微重構升級藍圖.md:411-460
- file:AES-CKRS_微重構升級藍圖.md:545-569
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:184-201
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:226-232
- 《研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:1-40

### 來源清單（主來源根目錄 11 檔；全部納入 source-manifest）
- `AES v1.0.0 全棧全域面微重構升級_討論.md`
- `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
- `AES-CKRS_微重構升級藍圖.md`
- `AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
- `AES-PA-ASES FDE Stack_微重構升級藍圖.md`
- `指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
- `研究計劃/AES-CKRS_微重構升級_研究計劃.md`
- `研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
- `研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`
- 另十卷 `source/AI教程_1208/AI教程_1208_vol-01.md` 至 `vol-10.md` 為 SUPPORT 機械盤點（242 SRC rows），未等同語義採納。

## Reverse Audit 反向審計

1. **若以為 0.7.0 已功能升級**：本輪只證 version/tree/CLI 可跑與部分 capability，未見來源 commit 與同 tree 回歸；mounted 與 0.6 runtime bytes 相近，不能外推。待 0.7.0 provenance 出現可反轉。
2. **若以為 0.6.0 文件全正確**：自己已發現 RELEASE-STATUS stale 段；以實際 ZIP hash、pytest receipt、plugin-dist version 與 current_release 欄交叉，才得 255,955/56/47cdbb；不能讀第一段就停。
3. **若以為 QMD configured 即能 hybrid**：doctor 實回 models missing；capabilities 的 AVAILABLE_CONFIGURED 是 wiring，不是 readiness。若未來補齊模型且通過可重驗時，才可改變這項判讀。
4. **若把 242/45/32 數量當語義完成**：只是索引／歷史對帳列；沒有逐條 quote/disposition/NRTV，不可說 AIKD 已替代 Raw 或 242 條已採納。
5. **若把 report-audit PASS 當研究品質**：audit 只檢查 requested dims、locator 合法性與檔案覆蓋 heuristic；不能證明本研究 citation 語義正確，更不能證明 CKRS runtime 合格。
6. **若把 source 內互相引用當獨立**：五藍圖／研究計劃／討論都源於同一 Owner 匯入 corpus；evidence-verify 已顯示同源會折疊成 1 independent origin；本輪不將它們算雙源。
7. **若把外部搜尋結果當 AES 實測**：所有 SkillRSI、LLM Wiki、HarnessTax 數字是他人設定；本輪沒有同 task model provider telemetry，無 held-out blind judge。
8. **若把 K-G01–G18 全部當 NOT_RUN**：主計畫的 machine_summary 是候選初始 shape，不能反過來說「已跑過」；本輪只能補 K01/05/07 部分 runtime/結構證據，不能宣稱 18 gate PASS。
9. **若以為 K12 交 research-handoff 就是可施工／可發布**：主計畫明言「K12 只交研究成果，正式 FSAR 留施工後」，ABAR/Grant 仍是另一階段；v1.0.0 不能由本報告直接發布。
10. **若本輪未能全跑 AIKD/NRTV 等**：這是 OPEN GAP 而不是 PASS；若有人用本報告「研究整合完成」冒充 K01–K12 全 DONE，屬超證據宣稱。

## Limitations 限制與未證事項

- 研究狀態 `LIMITED`；本次實際執行的是 R0 研究整合 + 本地結構／版本／QMD／capability／CLI 證據 + 外部搜尋；**不是** 12 個 K 包全部完成、不是 fresh RRR、不是 ABAR、不是 FSAR。
- 未取得：原始 AIKD ZIP／NRTV 與 10 卷 242 條逐句語義帳、真實 QMD models/index、production KB endpoint ACL、Tier-2 U1 direct receipt、matched Native/current/candidate telemetry、C08 同 repro 實驗、跨域 Prefab 負測、OIRP/SBB/FDE same-digest consumer receipts、v1 Owner CR/ABAR/FSAR/install/rollback/release readback。
- 未驗證：0.7.0 tree 的來源 commit／同 tree 回歸、0.6.0 文件 stale 修正後全文件一致性、所有 45 REQ／32 drift 的合法性（僅保留為歷史追蹤）、所有 material claim 的獨立雙源。
- 所有外部來源 `SEARCH_SURFACED + ATTACHMENT_CITED`，未做直接 U1 GET bytes；所有本地 receipt `TEST_ENV_ONLY`、`host_authenticity_verified=false`；CEE `DESCRIPTIVE_ONLY`；不構成 J5／host-signed／release。
- **CR_OPEN-K01–K36 均未關閉**（此為新專項帳本，與前回合 R0 CR 需 crosswalk）；本報告只能在 read-only scope 提出證據與建議，不替 Owner 關閉 CR。

## 建議與推薦方案

1. **優先修復 K01 身分與版本治理（P0，先於任何 v1 施工）**：
   - 以現行 0.6.0 實檔／receipt 作為唯一可宣稱產品基線；修正 stale RELEASE-STATUS 段與 AES profile 的雙重 pin 表述，不覆寫舊 tag／bytes。
   - 對 mounted 0.7.0 先補來源 commit、member-level tree 對帳、同 tree 回歸與 release receipt；在 Owner CR 前保留 `BINDING_MISMATCH` 並 fail-closed，不默改 adapter/tests 或繞 doctor。
   - 若要正式升 0.7.0，更新 `research_adapter.py`、bridge、profile、lock、doctor 測試與新 subject evidence；否則維持 0.6.0 pin 並使環境對齊 0.6.0。這是互斥路徑，不可口頭兼容。
2. **K02/K04 先做證據，不急著優化數字**：K02 以四 strata×2 repeats×3 arms（Native/current/candidate）同題、同預算、隨機順序；沒有 telemetry 全部 `NOT_MEASURED`，不以 v0.5 COST_FAIL 推新版本。K04 先完成原始 ZIP 取得與 242 行語義 ledger；NRTV/獨立盲評未齊前只 `PARTIAL_PREVIEW`，不升 replacement。
3. **K05/K06/K07 按條件硬閘**：QMD 無模型／無索引即 lexical fallback，不標 hybrid；ACL/scope/stale/timeout 各有負例；K06 以 mandatory constraints 移除負測；K07 保留 O0–O8 動態 gap/challenge receipts，不用靜態全開掩飾。
4. **K08–K11 走真生命周期**：Prefab 只收正負例＋版本/ACL/到期/consumer，跨域命中必拒；C08 只在同 repro 競爭假說隔離後交 FDE；K11 要 OIRP/SBB/FDE 真消費；K09 必須 fresh independent RRR 同 digest，不能 Maker self-review。
5. **K12 交 R0-18，不交 v1 FSAR**：K01–K11 必要證據齊、Owner CR 與 fresh RRR 後才進正式編譯；再由 ABAR＋Grant 進施工，於新 subject 保全 106 outcomes 與封裝/安裝/回滾/readback，才有資格談 AES-CKRS v1.0.0。
6. **不要採納**：把 Wiki/AIKD 摘要取代 raw、增加第四 runtime／常駐 planner／GraphRAG 整套下載、把 0.7.0 版本字串當功能升級、或把本報告的 LIMITED 結構 PASS 當發布成功。

> 本研究交付是 R0 研究整合與待決 CR 的輸入；不是 Owner 採納、正式 AMBP、ABAR、施工 Grant 或 v1.0.0 發布。
