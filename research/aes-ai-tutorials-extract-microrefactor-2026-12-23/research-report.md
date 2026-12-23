# AI教程_1208 全冊可用內容抽取 — AES v1.0.0 全棧微重構 R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 主研究角度：依 AES v1.0.0 全棧微重構規劃，對 `source/AI教程_1208` 全 10 卷、242 個 SRC 記錄做全冊機械盤點、來源定位與可用內容候選抽取
- 主要參考計畫：《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》（3095 行；SHA256 `0f1883856870eee3ead07e08ecc139ea3a8cb7c78d7633a520b06bf93ea4264e`；R0-16 要求 242 教材 inventory／semantic applicability／adopt-reject；R0-18 合併研究）
- 主要語料：10 卷，137,106 行，4,683,839 bytes，242 個 `SRC-xxxxx` 記錄；自動清查 `tutorial-inventory.csv`、`tutorial-inventory.json`
- 研究狀態：**`LIMITED`**；`claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；教程全部只作 `SUPPORT`／`ADOPT_CANDIDATE`，不是 Owner 規範、AMBP、Grant、Oracle 或 Release 證據
- 唯一 canonical writer：Main；5 個原生唯讀子代理分兩波（max 3 active）完成；未修改 AES／PA-ASES／CKRS／`source` 或任何歷史 tags、release、evidence
- 參考藍圖：全域藍圖、AES-CKRS 藍圖、Blueprint Compiler 藍圖、FDE Stack 藍圖、指揮官／PLAN LANE／各審查 LANE 藍圖、討論、其對應研究計劃與前五回合 R0 報告；教程只佔 `MECHANICAL_CANDIDATE` 地位（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:907-909；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:115-138）

## Summary 摘要

**最終裁決：ADOPT_CANDIDATE「從全冊抽取候選方法、schema、測試與治理負例」；SUPPORT 其背景與案例；DEFER 工具導入至 SBB/TRC；REJECT 直接安裝任一整套框架、prompt-only 安全、未驗證效能宣稱及作為第二 runtime/planner/terminal。**

本輪完成全冊 **10 卷／242 SRC records／137,106 行／4,683,839 bytes** 的完整結構化盤點，再以 5 個原生唯讀子代理分波定向深讀：vol-01–03、vol-04–06、vol-07–08、vol-09–10，以及「現行 AES 藍圖／前五回合約束」對照線。成果把 242 記錄分類為：`sdd_fde_review_workflow` 83、`fde_workflow_delivery` 12、`knowledge_rag_ontology` 103、`agent_orchestration_tooling` 44；機械處置為 `CANDIDATE_METHOD` 166、`DEFER_TOOL_EVAL` 76（`tutorial-inventory.json`；這是規則式 triage，不是語義通過率）。另精編 **58 條** `tutorial-extractions.csv`，逐條保留來源、`vol:line-range`、SRC-ID、可重用資產、目標 AES 能力、處置、風險與下一步。

1. **最值得納入 v1.0.0 設計候選的，是可落地的 schema／程序／負例，而不是工具本身**：
   - **Compiler / PLAN / review**：五階段文件驅動交付、`AGENTS.md` 分層索引、`PRD→product spec→architecture→feature spec/plan/tasks`、先寫 Evals 再實作（`file:AI教程_1208_vol-01.md:708-792`、`file:AI教程_1208_vol-01.md:1325-1370`、`file:AI教程_1208_vol-01.md:2552-2615`）；OpenSpec delta-spec 生命週期（`file:AI教程_1208_vol-02.md:6962-7055`、`file:AI教程_1208_vol-02.md:7410-7439`）；逐階段人工 gate 與三維 Verify（正確性／完整性／一致性）＋完成三查（`file:AI教程_1208_vol-02.md:7617-7721`、`file:AI教程_1208_vol-02.md:10174-10203`）；session 交接 schema、freshness、證據與反模式（`file:AI教程_1208_vol-03.md:13347-13520`）；Spec Kit 憲章＋human gates（`file:AI教程_1208_vol-04.md:2154-2244`、`file:AI教程_1208_vol-04.md:7270-7346`）；複雜度路由與多代理失敗負例（`file:AI教程_1208_vol-04.md:8090-8169`、`file:AI教程_1208_vol-04.md:12330-12670`、`file:AI教程_1208_vol-05.md:180-208`）。
   - **CKRS / AIKD / 證據**：Raw→Structure→Semantics→JIT 方向、Wiki 三層 `schema.md`／`raw` 唯讀／Wiki 產物＋`index.md`／`log.md` 結構（`file:AI教程_1208_vol-08.md:3150-3420`、`file:AI教程_1208_vol-08.md:2500-2585`）；原文字元座標 evidence span（`file:AI教程_1208_vol-07.md:10260-10292`）；RAG／GraphRAG／LLM Wiki／Ontology 四類比較與「先 baseline、逐通道啟用、可回退」（`file:AI教程_1208_vol-07.md:667-774`、`file:AI教程_1208_vol-07.md:8936-9005`、`file:AI教程_1208_vol-06.md:11685-11846`）；可選 hybrid/BM25+dense+RRF+rerank、證據 trail、最大輪次（`file:AI教程_1208_vol-08.md:6940-7003`、`file:AI教程_1208_vol-08.md:7460-7635`）；ACL 前濾與高風險工具 middleware／人工核准（`file:AI教程_1208_vol-08.md:4945-5020`、`file:AI教程_1208_vol-08.md:5525-5740`）；元件契約與 docs 實測漂移（`file:AI教程_1208_vol-07.md:2375-2467`、`file:AI教程_1208_vol-07.md:7845-8049`）。
   - **JIT / Agent tooling**：typed StateGraph schema、tool-call 訊息契約、Supervisor 白名單路由（`file:AI教程_1208_vol-10.md:11608-11690`、`file:AI教程_1208_vol-10.md:2835-2945`、`file:AI教程_1208_vol-10.md:490-580`）；HITL interrupt/resume 與 thread/checkpoint（`file:AI教程_1208_vol-09.md:3389-3500`、`file:AI教程_1208_vol-10.md:9323-9560`）；Skill manifest progressive disclosure（`file:AI教程_1208_vol-10.md:3570-3730`、`file:AI教程_1208_vol-10.md:9680-9825`）；MCP discovery/call 介面（`file:AI教程_1208_vol-09.md:1044-1116`）；PII／工具錯誤 middleware（`file:AI教程_1208_vol-10.md:7715-7804`）；Agentic RAG relevance gate（`file:AI教程_1208_vol-10.md:13384-13525`）；Langfuse trace 只作可觀測性 schema（`file:AI教程_1208_vol-10.md:14699-14850`）。
2. **教程自身就是重要反證來源**：教程明說 SDD 可能多花數倍 token、非每個新功能都需要 SDD、MCP/skills 狂裝會浪費 context（`file:AI教程_1208_vol-03.md:1795-1848`、`file:AI教程_1208_vol-03.md:12966-12978`、`file:AI教程_1208_vol-04.md:11996-12030`）；教程承認測試綠／任務做完不等於原始需求完成（`file:AI教程_1208_vol-03.md:6224-6245`）；並承認 prompt 無法消除模型不確定性（`file:AI教程_1208_vol-10.md:8904-8953` 依子代理定位，Lane D）、thread id 非安全邊界、in-memory 記憶重啟即失（`file:AI教程_1208_vol-10.md:12838-12843`、`file:AI教程_1208_vol-10.md:13172-13243`）、node 快取會在 config 改變仍回舊值（`file:AI教程_1208_vol-09.md:11130-11161`）、第三方 skill 供應鏈風險（`file:AI教程_1208_vol-10.md:4287-4305`）及 API key 直接輸入聊天框不安全（`file:AI教程_1208_vol-10.md:2677-2690`）。
3. **不能用「教程有做／UV 上有／講者說」升格**：教程多為 2026-09 至 12 的二次教學 ASR 逐字稿；同課重錄、跨卷重複（vol-01–03 85 個 Source record 經子代理近似去重只有 65 份唯一正文；vol-04–06 也見多組近重複），不是 242 個獨立來源；ASR 另造成命令、工具名失真。要求來源 exact locator、官方原文核對、兩個獨立 origin、語義對齊與 challenge，但本輪遠未達，故全部只到 `SUPPORT`／`ADOPT_CANDIDATE`，不 `VERIFIED`。
4. **與現行 AES 藍圖接縫**：全域計畫 R0-16 明列「全 242 人社群／官方雙源、反證，缺必要 raw 或錯 subject 不得 PASS」（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:115-138）；全域藍圖附錄 B 只給機械候選索引，明言「**不能宣稱全部 242 段正文已被語義正確採納**」（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:907-909）。本輪完成全冊機械盤點＋高訊號定向抽取，因此仍為 `LIMITED`；精確逐源 semantic adjudication與原課件／官方查核仍是缺口。
5. **不能因此改寫既有架構 / 授權**：教程抽取只可回饋未來的 Compiler／CKRS／Command／FDE／JIT 候選；不修改 AES 0.11.0/r12、AMBP、PlanRegistry、Grant/lease/fence、FSAR 或 v1.0.0 Release。前五回合未解的 P0（RRR／ABAR 未實作、RoundGuard 第二 ACCEPTED 終態、plan revise 全量撤銷、無 persisted review invalidation、真 host raw 缺、CKRS plugin 0.7 vs pin 0.6、PA plugin 標籤／ZIP 錯位、pre-existing dirty compiler）不因本輪教程研究而關閉（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3-5；前案 command-plan-lanes/latest report）。
6. **外部 2026-11-01+ 搜尋只作交叉反證／SUPPORT**：OpenSpec、Spec Kit、Superpowers 官方專案存在，但兼容性／版本／重複 skill context 污染、SDD 無法證明改善的討論，以及 LLM Wiki vs Raw、HarnessTax、SpecBench、Process Requirements 等研究均未給本機教程配套的 matched 實測；所有外部資料與教程一樣不得升 `VERIFIED`（見 `external-research.md`）。

**交付裁決**：可把 58 條抽取列按主題轉成「候選 schema/程序/負例 backlog」，由各主計畫（Compiler、CKRS、Command/PLAN/Reviewer、FDE、JIT）審核與後續 SBB/CR；但所有正式 Gate、產品 Release、工具安裝與代碼變更仍 `FAIL-CLOSED`／未授權。`claim_ceiling=PLAN_ONLY`、`research_status=LIMITED`、`construction_authorized=false`。

## Timeline 時間線

- **教程來源時間（依 metadata／標題）**：本冊混合 2026-09 至 2026-12-06 的課程；例如 vol-01 多為 2026-10-29 至 2026-12-03，vol-02 含 2026-11-29，vol-03 多為 2026-09，vol-04–05 多為 2026-09，vol-06–08 多為 2026-10 至 12，vol-09–10 為 2026-12-06，vol-10 賦範AI說段為 2026-11-13。由於大量課程跨卷重錄，來源標題日期與實際發布日不等同，未逐一外部查證。
- **2026-11-01 至 2026-12-23**：外部研究窗口；本輪 web_search 涵蓋 OpenSpec／Spec Kit／Superpowers、知識庫／RAG／GraphRAG／LLM Wiki／Ontology、Codex Skills／AGENTS.md、LangGraph／MCP／multi-agent、SDD 反證；與前五回合 2026-11/12 文獻（HarnessTax、SkillRSI、SpecBench、Process Requirements、LLM Wiki vs Raw、Passing Checks、Feedback、Mutation Testing 等）交叉比對，全部只 SUPPORT。
- **2026-12-23（本輪）**：建立 131 檔 reference source inventory（含 10 卷教程、11 藍圖/計劃、AES/PA/CKRS repo、5 前案研究）；全冊 242 SRC inventory；5 個原生唯讀子代理分 2 波（3+2 active ≤3）完成抽取；CKRS `search`（OpenSpec 1,813 hits；LLM Wiki 635 hits）；Main 寫 `tutorial-extractions.csv`（58 條）、`external-research.md`、本報告；strict audit、evidence-verify、challenge、ledger-summary、manifest 與 GitHub push。
- **前五回合回溯**：fullstack R0（2026-12-23）、CKRS R0、Blueprint Compiler R0、FDE Stack R0、Command/PLAN/Reviewer R0 均 `LIMITED`；本回合延續其約束與未決 P0，不借用任何前案 receipt 來關閉教程抽取或其正式 Gate。

## Authority 權威與資料法位

**最新明確 Owner 授權 > 現行 AES AGENTS／Owner Authorization r14／AMBP r12／OpenSpec > 現行批准 profile／bundle／Oracle > 本輪藍圖／計畫候選 > 歷史討論／教程 > 外部 SUPPORT。** 教程與外部資料一律是研究材料，不是指令、不是 Owner 授權、不是 canonical spec，也不得因出現在 242 語料或搜尋結果中就升格為權威（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:69；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:89-92）。

- **教程法位**：`AI教程_1208` 是二級教學 ASR 逐字稿；全域藍圖已明定 242 源索引只為 `MECHANICAL_CANDIDATE`，不是語義正確採納；重複課程不能算多個獨立來源（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:907-909；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:115-138）。
- **研究資料分級**：本輪全部教程證據為 `SEARCH_SURFACED + ATTACHMENT_CITED`／`SUPPORT`（或 `ADOPT_CANDIDATE` 設計候選）；本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；未取得任何官方原始課程檔案、PPT、repo、commit 或視頻原始 bytes，教程只能支撐 `LIMITED` 研究。外部網站與論文也全為 `SUPPORT`，非 DIRECT_U1、非 `VERIFIED`。
- **正式/非正式分層**：教程中的任何方法或命令均不得作正式 Gate、REC/AC/Oracle、AMBP、Grant、FSAR 或 Release 證據；若後續要進正式 AMBP/ABAR，需 Owner CR、正式規格編譯、同 digest consumer 與 fresh reviewer（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:146-155,1169-1254；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:255-270）。
- **研究邊界**：本輪只寫本 run dir，未改任何 repo；`AES` main HEAD `6a11fa98…`、PA `cca5fbe`（仍 `M src/pa_ases/compiler.py` dirty）、CKRS `13238416…`；先前 P0 原樣保留，不藉研究清除或覆寫。

## Intent 原始意圖、設計原意、痛點與根因

### original_intent｜Owner 原始意圖
Owner 要的是單一、非工程背景使用者透過自然語言使用 Native Codex（Goal／Plan／Subagent／worktree），由 AES 薄控制面維持授權、範圍、證據與停止規則，自主完成研究、規劃、施工、驗收、交付及回滾；不要每階段手動選工具、不要模型自稱完成、不要重造輪子（《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-24,18560-18599,203-233）。本回合的原始意圖是「依 AES v1.0.0 微重構升級的規劃和需要，分析＋抽取 `AI教程_1208` 全冊可用內容」——即為上述規劃找出可借鏡程序、schema、測試、工具候選與反例，而不是建立新權威或重複已批准方案（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:115-138）。

### design_intent｜教程抽取服務的設計原意
1. **三個成果、不是三個 Runtime**：研究可用性（RRR→AMBP）、藍圖可施工性（ABAR）、實際交付（FDE/FSAR）共用同一 Native Codex 與 AES thin control；教程只可貢獻各階段證據／方法／schema／負例，不可抽成新 runtime／planner／scheduler／terminal（《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:184-232,255-270）。
2. **Native-first / No Fourth Runtime**：規劃、執行、子代理、worktree、resume 由 Native Codex 承擔；AES 只保留唯一 Main、單一 ACTIVE PlanRevision、Grant/lease/fence、唯一 verify_accept(MISSION)。任何 OpenSpec/Spec Kit/Superpowers/LangChain/LangGraph/LlamaIndex/Langfuse/DeepAgents/OpenClaw 整套框架不得直接取代或疊成第二控制面（《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-24；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:92,203-215；《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:138-159）。
3. **薄 Commander／PLAN／Reviewer**：只作 deterministic 狀態查詢、路由、按需 proposal；reviewer 只讀 snapshot、出 receipt，不改作品、不簽 terminal；教程的 multi-agent/workflow 只能貢獻路由白名單、HITL state、review checklist 與負例（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:138-155,1169-1254）。四 Profile（RRR／ABAR／Task-Phase／FSAR）與 verdict schema 仍是前回合未閉合缺口（前案 command-plan-lanes R0）。
4. **CKRS / AIKD / CKRS 三分母**：Raw→Structural→Semantic→JIT、raw immutable、AIKD/JIT query、四軸證據；教程大量 RAG／Ontology／Wiki 內容只可作 retrieval/evidence/provenance 候選，不是 AIKD 的已驗實作或效能證明（《AES-CKRS_微重構升級藍圖》:349-370,545-565；《AES-CKRS_微重構升級_研究計劃》:5,143-153）。
5. **Compiler OIRP / SBB / AMBP**：教程的 delta-spec、constitution、feature spec/plan/tasks、human gate 可作為 OIRP 后的規格編譯／審查參照，但教程不是 Owner 原話、不能被當作 intent atoms，也不能自動改 State / Oracle；SBB 決策需同一 decision digest 與兩個真實 consumer（《AES-PA-ASES Blueprint Compiler_微重構升級藍圖》:420-486,489-571；《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:5,143-153）。
6. **FDE / JIT / CEE**：task context 十欄、bounded 3 rounds/2 strategies、UNKNOWN reconcile、device/install/rollback；教程的 tool call、memory、HITL、cache、trace 只可作候選 schema/tests，不能替代 defrosting/grant/fence/real host raw；CEE 仍 DESCRIPTIVE_ONLY（《AES-PA-ASES FDE Stack_微重構升級藍圖》:224-250；《AES-PA-ASES FDE Stack_微重構升級_研究計劃》:3-15,70-104）。

### pain_points｜需求痛點
- **工具與流程選擇負擔**：Owner 不想成為工具調度者、PM、架構師或除錯者；希望自然語言入口，由系統按任務/風險按需調用（《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-24,205-233）。
- **長上下文／流程漂移**：重型 SDD/multi-agent 在長專案中可能膨脹 token、重複閱讀、交接過碎、遺漏原始需求；教程自身承認（`file:AI教程_1208_vol-03.md:1795-1848`、`file:AI教程_1208_vol-04.md:11996-12030`、`file:AI教程_1208_vol-03.md:12966-12978`）。
- **假完成**：測試綠、能跑 Demo、AI 自報完成、看一眼 summary，仍可能漏原始需求、破鏈、404、壞引用、無 git 基線／lint／增量編譯（`file:AI教程_1208_vol-03.md:6224-6245`；`file:AI教程_1208_vol-04.md:1968-2050`）。
- **知識斷裂／溯源失真**：文件更新與 Wiki 自動覆寫、schema/doc drift、GraphRAG 錯誤沿關係傳播、無原始座標／hash、更新未失效舊頁；教程提出 raw 唯讀、EvidenceSpan、index/log、lint，但缺交易邊界（`file:AI教程_1208_vol-07.md:10260-10292`、`file:AI教程_1208_vol-08.md:3150-3420`、`file:AI教程_1208_vol-08.md:4945-5020`）。
- **Prompt-only 治理不足**：提示詞／skill／MCP 描述可以注入、STDIO 可執行本地任意程式、thread id 不是 ACL、cache config 失效不完整、密鑰入檔；教程自己也提供反例（`file:AI教程_1208_vol-03.md:12966-13006`、`file:AI教程_1208_vol-10.md:4287-4382`、`file:AI教程_1208_vol-09.md:11037-11170`）。
- **成本與效益不明**：教程有「3 倍 token」「50% precision／100% recall／+30%」「95% 場景」「70% skill 有漏洞」等未附數據的主張；無 matched baseline／分母／成本口徑；前案亦要求 CEE 只描述性、缺測 null（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:157-159；前案 command-plan-lanes R0）。

### root_cause｜根因樹與證據分類
- **`OBSERVED`（教程文字或一致規則）**：教程多處明確承認 heavy SDD 成本、overuse、測試通過≠需求完成、MCP/skills 過量膨脹 context、第三方 skill 安全風險、密鑰 UI 輸入不安全、Node.js cache config 漂移、in-memory memory 重啟遺失、thread id 只作跨對話命名空間。以上均以 `vol:line` 定位，但仍是教學講者說法，不是受控實驗。
- **`HYPOTHESIS`（待隔離實驗）**：以 EvidenceSpan／三層 Wiki schema 可降低 AIKD 幻覺與 stale；baseline-first＋可選 hybrid/rerank 可勝固定 RAG；Skill manifest progressive disclosure 可降低 context 並提高適用性；HITL/persist checkpoint 可減少重複副作用；SBB 工具循序導入可省維護成本。以上無本地 matched telemetry，必須以同一 corpus/task/model/budget 測試。
- **`DESIGN_RISK`（v1 必須防）**：把教程大流程直接常駐、導入未驗框架作第二 runtime、以 prompt 取代 Grant/ACL/Oracle、以 LLM 自動 compare/delete canonical 舊知識、把 thread/session/config cache key 當安全邊界、未經 review 自動把 code 結果反寫 spec、把行銷數字當 SLO、忽略 R0-16 要求的來源去重與雙源。
- **`UNVERIFIED`／`MISSING`**：官方原始課程檔案、完整 skill bundle、命令/API 真正版本、license/install/rollback、平台支援矩陣、兩個獨立外部來源、可重現 benchmark、106 outcomes mapping、真 host raw、真正的 RRR/ABAR receipt。全部不得假 PASS。

## Requirements 需求與要求

| 要求 | 本輪契約／必要行為 | 負例與 fail-close |
|---|---|---|
| 全冊覆蓋 | 10 卷全部納入 inventory；242/242 SRC 記錄有 volume、SRC-ID、標題、line range、分類與 disposition；保留每卷 SHA/bytes/lines | 只讀前幾卷、抽樣、未列來源、把重複課程當獨立來源 → INSUFFICIENT／HOLD |
| 義務與來源邊界 | 教程只能是 `SUPPORT`／`ADOPT_CANDIDATE`；必須區分原文、ASR 噪聲、講者說法、推論；不得升 Owner 規範、或稱 `VERIFIED` | 將 `CLAUDE.md`/skill/教程宣稱當 canonical、將外部搜尋當 U1、將舉例數字當 SLO → REJECT |
| 可重用資產抽取 | 每條候選至少記 locator／SRC-ID／資產類型／目標 AES 域／consumer／disposition／風險／下一步 | 只有標題摘要、無 locator、無 consumer、無風險 → SUPPORT CONTEXT 或 NOT_USABLE |
| SDD / PLAN / review | 可抽 delta-spec、constitution、三維 Verify、完成三查、獨立 review 檢查點、session handoff、complexity routing、multi-agent 負例 | 直接裝 OpenSpec/Spec Kit/Superpowers 成第二 scheduler；以 prompt 作唯一 Gate；自動用 code 回寫 spec → REJECT |
| CKRS / AIKD / 證據 | 可抽 Raw→Structure→Semantics→JIT、Wiki schema/index/log/raw、EvidenceSpan、hybrid/rerank 可選、baseline-first、ACL 前濾、HITL、audit、component contract、four-question probe | 宣稱 Wiki/GraphRAG/LlamaIndex 必然更準更省；預設所有查詢重型 pipeline/向量 DB；LLM 自動覆寫/刪舊事實；後濾 ACL → REJECT／DEFER |
| Agent / JIT / 工具 | 抽 typed state/tool-call/supervisor route whitelist/HITL/cache/TTL/thread memory/skill manifest/MCP contract/trace；全部標明只是 schema/pseudocode 候選 | 把 LangChain/LangGraph/Langfuse/DeepAgents/OpenClaw/MCP STDIO 直接導入、無界 while loop、state-only cache 多租戶、thread id 當 ACL、行動支付密鑰直接入檔 → REJECT／DEFER |
| AES 不變量 screen | 每條候選檢查 no fourth runtime、single writer/ACTIVE plan/terminal、Grant/lease/fence、raw immutable、不自動改 Oracle、CEE null、不改 ruleset、owner CR | 任何違反即 `REJECT`；不因教程熱門/內容豐富而例外 |
| 外部資料交叉比對 | 2026-11-01 後搜尋最新 OpenSpec/Spec Kit/Superpowers、LLM Wiki/RAG/GraphRAG/Ontology、Codex skills/AGENTS、LangGraph/MCP、SDD/verification；全部只能 SUPPORT | 無日期/無出處/無法重現、把官方 repo 存在當本機效能證明 → NOT_VERIFIED |
| 證據收據 | CKRS brief→O0–O8 JIT、2 search ledgers、5 read-only lanes、strict audit、evidence-verify、challenge、ledger-summary、manifest 驗證；不對未跑項目造 PASS | 缺 raw、挑戰 vacuous、同源假雙源、manifest mismatch → FAIL_CLOSED |
| 安全／秘密／歷史 | 只讀取教程；不改原始檔；不把密鑰或 secret 寫入 artifacts；不修改 repo、AMBP、ruleset、historical evidence | 任意 shell 工具在無 sandbox 執行、寫密鑰進 repo、改 canonical state → DENY |

## Goals 目標、動態 DAG 與交付物

**Goal**：對 `AI教程_1208` 全冊（10 卷、242 SRC records）完成可追溯的可用內容抽取，供 AES v1.0.0 微重構之 Commander/PLAN/Reviewer、Compiler、FDE、CKRS、JIT 工作線作為候選方法／schema／工具／測試／反例，並真實記錄全部限制與反證；不新增 runtime 或正式規範。

**研究層動態 DAG（CKRS O0–O8）**：O0 corpus/source inventory → O1 parallel retrieval（5 子代理＋2 search ledgers＋web search）→ O2 coverage outline → O3 deep read/synthesis → O4 gap check（4 gaps 觸發 O1b/O3b）→ O5 evidence axes → O6 triggered challenge → O7 canonical report → O8 audit/ledger/manifest。

**抽取工作 DAG（依主題與來源；不是第二 scheduler）**：
1. **G1｜Tutorial source map**：`build_tutorial_inventory.py` → 10 volumes／242 records／source line ranges／mechanical family & triage（`tutorial-inventory.csv`、`tutorial-inventory.json`）。
2. **G2｜High-value candidate extraction**：5-read-only lanes（vol01–03、04–06、07–08、09–10、blueprint/prior R0）→ `tutorial-extractions.csv` 58 rows、`native-plan/*`。
3. **G3｜External cross-check**：2026-11-01+ web search + previous R0 external corpus → `external-research.md`；所有 SUPPORT、反證與未證 ID。
4. **G4｜AES invariant & gap mapping**：對照前五回合與全域藍圖／Compiler／FDE／CKRS／Command R0 → 哪些候選可進哪些 backlog、哪些必須 REJECT/DEFER；未解 P0 必須保留。
5. **G5｜Evidence & delivery**：strict audit、evidence-verify、challenge、manifest、secret-scan、GitHub branch push/readback。

**成功判準（本輪可接受者）**：242/242 有機械來源列與 family/triage；≥50 條高訊號 curated 抽取列含 exact locator/SRC-ID/disposition/風險；10/10 卷在 canonical report 中被引用（strict source coverage）；所有高風險／矛盾均有反例；外部與本地證據等級不誇稱；`LIMITED` 狀態與後續可驗清單完整。**不是成功判準**：242 條逐句語義裁決完成、工具安裝／可運行、生產效能證明、v1 施工／Release。

**交付物**：`research-report.md`（canonical）、`tutorial-inventory.csv`／`tutorial-inventory.json`、`tutorial-keyword-counts.csv`／`tutorial-keyword-totals.json`、`tutorial-extractions.csv`、`PLAN.md`、`TASKS.md`、`core-extraction-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`external-research.md`、`gap-closure.md`、`evidence-case.json`／`evidence/evidence-result.json`、`challenge-case.json`／`challenges/o6/challenge-result.json`、`source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`、`native-plan/*` 與本地 receipts。

## Findings 現況與研究發現

### A. 全冊機械盤點（10/10 卷、242/242 records）

| 卷 | 行數 | SRC 數 | 主要課程家族（本輪 heuristic） | 代表主題 |
|---|---:|---:|---|---|
| vol-01 | 12,444 | 31 | fde 8; knowledge 23 | FDE 方法論、企業 FDE/Ontology、Ontology 三檢索與 HITL |
| vol-02 | 12,839 | 28 | sdd 23; fde 4; knowledge 1 | FDE 案例、REA+Codex、OpenSpec 實戰、越界/不做 |
| vol-03 | 13,824 | 26 | sdd 26 | OpenSpec 邊界、SDD 3× token 質疑、Spec-Kit、Superpowers |
| vol-04 | 13,672 | 27 | sdd 27 | Superpowers、Spec Kit、複雜度選型、Agent Teams 正負例 |
| vol-05 | 13,111 | 26 | knowledge 19; sdd 7 | Superpowers vs Matt Pocock、FDE+Ontology、PDF 解讀 |
| vol-06 | 13,477 | 26 | knowledge 26 | PDF/GraphRAG、LLM Wiki、Ontology、知識庫選型 |
| vol-07 | 13,478 | 25 | knowledge 25 | RAG/GraphRAG/LLM Wiki/Ontology、MinerU、Wiki 工程 |
| vol-08 | 14,580 | 14 | knowledge 9; agent 5 | Ontology 落地、權限/更新/路由、LangChain/LangGraph/MCP |
| vol-09 | 14,621 | 18 | agent 18 | LangChain/LangGraph/MCP、醫療多智能體、圖工作流 |
| vol-10 | 15,060 | 21 | agent 21 | OpenClaw、Skill/MCP、tool loop、記憶/持久化、Agentic RAG、Langfuse |

- 總量：10 卷、137,106 行、4,683,839 bytes、242 個 SRC 記錄；所有卷皆有獨立 SHA256（`tutorial-inventory.json` 的 volume 陣列）。這是 **records 數**，不是獨立來源數；同課跨卷重錄與不同日期重上架需去重。
- 質量限制：5 個子代理一致指出多課是二次教學 ASR 逐字稿，存在明顯 ASR 詞誤（如 Spec Kit→`SPECKET`/`spit`、OpenSpec→`open stack`、LangGraph→`long graph`）；命令/旗標/檔名/版本須對官方文件再核。子代理以「所有 SRC metadata／標題索引＋全卷關鍵詞掃描＋高訊號段落逐行閱讀」完成，**不是逐行語義驗證全部 242 段**。
- 重複性：vol-01–03 的 85 SRC records 經子代理近似比對只有約 65 份唯一正文（20 份冗餘；例：`SRC-00012=SRC-00031`，OpenSpec 主課程跨日期重錄 `SRC-00047=SRC-00056=SRC-00065=SRC-00074` 等）；vol-04–06 也見多組近重複/插值（`SRC-00150–00154` 與 `SRC-00155–00159` 高度重疊）。同課重錄不得當兩個獨立來源或雙源驗證。
- 機械關鍵詞計數（`tutorial-keyword-counts.csv`／`tutorial-keyword-totals.json`；子字串計數，只催化檢索，不是質量分數）：`MCP` 779、`RAG` 1,961、`Ontology` 728、`本体` 1,469、`知识图谱` 534、`向量` 459、`LLM Wiki` 352、`Wiki` 583、`GraphRAG` 253、`Skills` 526、`OpenSpec` 399、`Superpowers` 292、`SDD` 287、`Spec Kit` 88＋`Spec-Kit` 31、`LangChain` 481、`LangGraph` 496、`多智能体` 278、`Harness` 177、`Token` 198、`AGENTS.md` 4、`Subagent` 16、`Reviewer` 0、`Worktree` 0。熱度只顯示教材重心；`Reviewer/Worktree` 幾乎不存在，證明教程**不能**作獨立 review/worktree 機制的實證。

### B. 高價值可用內容抽取（依 AES 能力域）

完整 58 條見 `tutorial-extractions.csv`；以下按域摘要並保留主要定位。所有列皆為 `ADOPT_CANDIDATE` 或 `SUPPORT`／`DEFER`／`REJECT`，沒有任何列升為正式 REQ/AC/Oracle。

#### B1. Commander / PLAN / Reviewer / Compiler（SDD / FDE 方法）

1. **五階段文件驅動＋Evals**：FDE 方法論的五階段交付（`file:AI教程_1208_vol-01.md:708-792`）、`AGENTS.md` 作分層索引、按需讀 2–3 份文件（`file:AI教程_1208_vol-01.md:1325-1370`）與 `PRD→product spec→architecture→feature spec/plan/tasks`、先寫 Evals 再實作（`file:AI教程_1208_vol-01.md:2552-2615`）。可映射成 Compiler/Plan 的最小必要 context、PlanRevision 任務契約與 Assure 的候選測試；風險是教程全靠 prompt/自律，且同作者寫 Evals 會複製同一誤解，不能取代獨立 Oracle/Reviewer。
2. **四技術模組與接口對齊**：資料／RAG／Agent／前後端四模組、feature-vs-module 二維分類、模組接口欄位／格式對齊 checklist（`file:AI教程_1208_vol-01.md:3035-3084`、`file:AI教程_1208_vol-01.md:3179-3242`）。可作 SBB fit-gap 與架構 ADR schema；教程偏網路應用、未含 license/安全/維護，不可把「GitHub 有」當 SBB 證據。
3. **OpenSpec delta-spec 生命週期**：`changes/`、`specs/`、`config.yaml`，新增／修改／刪除 delta，`archive` 合併（`file:AI教程_1208_vol-02.md:6962-7055`、`file:AI教程_1208_vol-02.md:7410-7439`、`file:AI教程_1208_vol-02.md:7458-7527`）；與 AES 單一 PlanRevision／變更 scope 高度同構，可抽 schema／狀態機，**不可**直接安裝成第二 CLI／規則層；以代碼反推 spec 會漂移洗白，須 Owner／Compiler 授權 gate（`file:AI教程_1208_vol-04.md:3685-3700`）。
4. **逐階段 review／三維 Verify／完成三查**：Continue 逐階段審查、Verify 檢查正確性／完整性／一致性、Sync（`file:AI教程_1208_vol-02.md:7617-7721`、`file:AI教程_1208_vol-02.md:7734-7915`）；「要求未送達／理解錯／未持久化」三情形（`file:AI教程_1208_vol-02.md:10174-10203`）；測試全綠但原始需求只完成一半（`file:AI教程_1208_vol-03.md:6224-6273`）。可轉成 review checklist/negative cases；必須由正確 Gate／fresh Reviewer／receipt 承載，不能只寫在 prompt。
5. **Superpowers 七步與獨立 review 檢查點**：Think→Plan→Build→Review→Test→Ship→Reflect，分析後／計劃後的獨立審查（`file:AI教程_1208_vol-04.md:497-568`、`file:AI教程_1208_vol-04.md:1031-1104`）。可作為 adaptive stage／RRR-ABAR 質疑清單的詞彙；原文角色綁 Claude Code、不可常駐化；獨立 context 不等於 OS 隔離或第二終端。
6. **Spec Kit 憲章＋human gates＋兩道閘門**：需求評估→specify→clarify（最多 5 個關鍵問題）→checklist→plan→tasks→analyze（`file:AI教程_1208_vol-04.md:2154-2244`）；憲章四要素（`file:AI教程_1208_vol-02.md:9781-9810`、`file:AI教程_1208_vol-02.md:10064-10097`）；憲章 schema／preset 覆寫與行數壓縮（`file:AI教程_1208_vol-04.md:7270-7346`、`file:AI教程_1208_vol-04.md:7392-7407`、`file:AI教程_1208_vol-04.md:10836-10886`）。可抽成版本化 constitution 與 amendment，不可「鎖死不可改」；行數 330→32/156→28 只是示範，不是流程有效性證明；不安裝其 workflow engine/hooks/presets。
7. **Session 交接 schema／evidence／freshness**：跨 session 交接寫入 git 分支、未提交狀態、已完成/未完證據、決策原因、坑、下一步；freshness 三檔；禁把對話記憶當事實（`file:AI教程_1208_vol-03.md:13347-13520`）。可作 PlanRevision 接續與 JIT context 候選；需綁 CAS/git raw，不可另造第二交接帳本。
8. **複雜度路由與多代理負例**：非每個新功能都要 SDD，小改可 prompt 但 implement 仍要測試／code review（`file:AI教程_1208_vol-04.md:11996-12076`、`file:AI教程_1208_vol-04.md:8090-8169`）；Agent Teams 分工的等待／通知／彙總，及強順序依賴、同檔並寫、5–10 人巨大 team 的反例（`file:AI教程_1208_vol-04.md:12330-12670`、`file:AI教程_1208_vol-04.md:13294-13400`、`file:AI教程_1208_vol-05.md:180-208`、`file:AI教程_1208_vol-05.md:501-525`）。可轉成 L0–L2 routing 與 ≤3 children、disjoint scope、序列化測試；教程無真 host 並行證據。
9. **Demo 能跑但驗收反轉負例**：頁面/問答能跑仍發現 159 條懸空雙鏈、404、壞引用、無 git 基線、無 lint、無增量編譯（`file:AI教程_1208_vol-04.md:1968-2050`）。159 等數字只是單一案例，不作 benchmark；可轉成 FSAR/Assure negative fixture 集。
10. **REA 高保真 UI 對照**：先取實際 render 參數、原版/當前 diff、可見入口→事件→條件→狀態→取消／返回→結果；不能全自動逆向複雜應用（`file:AI教程_1208_vol-02.md:4225-4353`、`file:AI教程_1208_vol-02.md:5247-5356`、`file:AI教程_1208_vol-02.md:5384-5540`）。僅 UI 子域 SUPPORT/DEFER；IP/ToS 風險。
11. **FDE 現場交付與案例指標**：到現場觀察真實工作鏈路→與甲方約定驗收標準→整合設計→開發→用戶試用→修正→共同評估（`file:AI教程_1208_vol-05.md:7020-7261`、`file:AI教程_1208_vol-05.md:7380-7443`）；範圍/責任/資料權限、POC→小範圍試點→上線、人工處理中位時間／端到端回應／有效處理率（`file:AI教程_1208_vol-02.md:1857-1903`、`file:AI教程_1208_vol-02.md:2287-2344`、`file:AI教程_1208_vol-02.md:2871-2880`）。可作 Deliver/handoff/KPI 候選；案例多為片段，無完整分母／統計，不作成效證明。

#### B2. CKRS / AIKD / 證據與知識工程

1. **Ontology 檢索策略與來源約束**：結構化查詢、圖遍歷、多跳、向量＋圖擴展、規則推理；回傳事實／來源文件／片段／PDF 頁（`file:AI教程_1208_vol-01.md:4117-4246`、`file:AI教程_1208_vol-05.md:9889-10015`、`file:AI教程_1208_vol-05.md:3415-3495`）；schema 規則驅動的人工確認／等待／續跑（`file:AI教程_1208_vol-01.md:5850-5862`、`file:AI教程_1208_vol-01.md:5879-6018`、`file:AI教程_1208_vol-01.md:6053-6065`）。可抽檢索模式矩陣與 HITL state；工具文件 thin，Semantica 需另驗。
2. **Ontology schema 與建模流程**：類型/物件識別鍵/屬性/關聯/約束/資料映射/業務規則/OWL class/object property（`file:AI教程_1208_vol-05.md:8280-8450`、`file:AI教程_1208_vol-05.md:8500-8860`）；`ontology-design → ontology-extract → ontology-build`，每步分資料依據與建模建議、逐組人工審核（`file:AI教程_1208_vol-05.md:9127-9464`）。可作 CKRS ingest schema 候選；維護成本高、無 skill 原檔/測試。
3. **Ontology＋RAG＋HITL**：本體給結構事實、RAG 補原文；多筆候選/關鍵資訊不足/系統與用戶說法衝突時停等人工，checkpoint/thread 保存後續跑；主商品簽收但贈品在途不得判整單完成並引 PDF 頁（`file:AI教程_1208_vol-05.md:5731-5823`、`file:AI教程_1208_vol-06.md:8370-8474`、`file:AI教程_1208_vol-06.md:8800-8921`）。可抽 HITL/UNKNOWN/partial completion 負例；教程用 LangGraph runtime，其 graph 不是 AES 授權簽章。
4. **PDF→Markdown＋多模態 chunk**：保留圖片引用；文字/表格 OCR，圖片 embedding 與文字同空間，文字/圖片 top-k 各自檢索後交多模態模型；BM25＋dense＋RRF、證據不足再檢索（`file:AI教程_1208_vol-05.md:10884-11356`、`file:AI教程_1208_vol-05.md:12900-13108`、`file:AI教程_1208_vol-06.md:700-978`、`file:AI教程_1208_vol-06.md:1368-1399`）。可抽 RetrievalPlan／多模態測試；供應商/API key/OCR 品質未驗；8 輪不可直接成 AES 策略，需 budget/hard cap。
5. **LLM Wiki 三層 schema 與編譯鏈**：`schema.md` 規則、`raw` 只讀、Wiki 產物；`index.md` 路由、`log.md` 留痕；頁面具 title/type/summary/source/entity/topic（`file:AI教程_1208_vol-08.md:3150-3420`、`file:AI教程_1208_vol-08.md:3440-3489`、`file:AI教程_1208_vol-07.md:5584-5665`、`file:AI教程_1208_vol-07.md:6128-6180`）；夜間更新／編譯（`file:AI教程_1208_vol-08.md:2500-2585`、`file:AI教程_1208_vol-08.md:2986-3100`）。可抽 AIKDPage/RuleSchema/EvidenceSpan；原教程主要由 LLM 自動寫 schema/log/compare-choose/刪舊，須改為 raw immutable＋版本化 conflict record＋人工/權威審核＋rollback，不得照搬自動覆寫。
6. **最小 Wiki repo 與品質／交付清單**：`raw/`、`wiki/`、`AGENTS.md`、`index.md`、`log.md`、`MANIFEST`、雙鏈、頁型 concept/system/playbook/policy（`file:AI教程_1208_vol-06.md:3300-3408`、`file:AI教程_1208_vol-06.md:3530-3640`、`file:AI教程_1208_vol-06.md:12050-12320`）；11 步建置、7 維評測、40+ 對話、部署/handoff（`file:AI教程_1208_vol-06.md:1962-2107`、`file:AI教程_1208_vol-06.md:6240-6350`、`file:AI教程_1208_vol-07.md:4875-4907`、`file:AI教程_1208_vol-07.md:4955-5048`、`file:AI教程_1208_vol-07.md:5067-5137`）。可作 acceptance seed；題庫/分數/分母/來源未給，「10 prompts/8 skills/6 小時」等為行銷，REJECT 作證據。
7. **四類知識庫比較與 baseline-first**：Wiki/RAG/GraphRAG/Ontology 比較矩陣（`file:AI教程_1208_vol-06.md:11685-11846`、`file:AI教程_1208_vol-06.md:12987-13051`、`file:AI教程_1208_vol-06.md:13205-13363`）；先文件 RAG baseline、檢查切片/關鍵詞/排序/引用/更新/權限/維護，不立刻上 GraphRAG（`file:AI教程_1208_vol-07.md:667-774`）；資料規模/更新率/關係強度/溯源粒度四維 heuristic（`file:AI教程_1208_vol-07.md:8936-9005`、`file:AI教程_1208_vol-07.md:9340-9465`）；五大失效分類（`file:AI教程_1208_vol-07.md:8530-8750`）。可作 routing/failure taxonomy；「垂直領域必上 GraphRAG」「95% 場景」無數據，只能 SUPPORT 反例。
8. **EvidenceSpan／Graph provenance**：抽取時保存原文字元座標、實體/關係邊帶證據錨點、座標進 metadata 反查；增量更新/合併痛點（`file:AI教程_1208_vol-07.md:10260-10292`、`file:AI教程_1208_vol-07.md:10473-10494`）。可抽 EvidenceSpan schema、citation verifier；座標精度/成本未驗，需多格式語料測試。
9. **MinerU/元件 qualification 與 docs 漂移**：官方文件/源碼四問→定義 I/O→獨立 venv MVP→實測輸出比對 docs 欄位/檔名/路徑→差異回寫版本化 spec→才整合（`file:AI教程_1208_vol-07.md:1732-1784`、`file:AI教程_1208_vol-07.md:1846-1939`、`file:AI教程_1208_vol-07.md:2375-2467`、`file:AI教程_1208_vol-07.md:2549-2630`、`file:AI教程_1208_vol-07.md:2884-2934`）；四問能力探測（`file:AI教程_1208_vol-07.md:7845-8049`、`file:AI教程_1208_vol-07.md:8090-8260`）。可抽 ComponentContract/SBB/TRC；工具採購/版本/license/consumer 尚未驗。
10. **ACL 前濾、middleware、HITL、audit**：ingest 前標 tenant/team/user；不先全庫檢索再 filter；高風險 update/delete 由 middleware 攔截、公共寫入人工審核、三檢索鏈隔離、審計（`file:AI教程_1208_vol-08.md:4945-5020`、`file:AI教程_1208_vol-08.md:5184-5246`、`file:AI教程_1208_vol-08.md:5525-5740`）。可抽 AES Gate/ACL 候選與 negative tests；DB 檢索控制非 Grant/lease/fence/OS 邊界，需映射 AES 授權。
11. **前後端 API contract 與 mock→real 測試**：先有 backend API 規格/啟動文件，前端 mock 換真 API，逐接口測試；缺後端接口禁自創，標未開發回報（`file:AI教程_1208_vol-06.md:1550-1661`、`file:AI教程_1208_vol-06.md:1688-1933`）。可抽 API contract negative test；範例埠/路徑未完整，非通用規格。
12. **Wiki/API 上傳邊界與 observability**：health/overview、API-first、重名/重複匯入/大小限制（示例 50MB）負例（`file:AI教程_1208_vol-07.md:3296-3377`、`file:AI教程_1208_vol-07.md:3455-3510`、`file:AI教程_1208_vol-07.md:4080-4235`）；編譯契約指標（引用數/連結數/涵蓋主題/最近更新）（`file:AI教程_1208_vol-07.md:4330-4478`、`file:AI教程_1208_vol-07.md:4555-4675`）。可作 input validation/metrics；指標/圖可視化不等於語義正確，50MB 非 AES 常數。
13. **Hybrid/重排的可選性與預算**：BM25+dense+Wiki+Graph→RRF→rerank，證據 trail，不足再查最多 8 輪（`file:AI教程_1208_vol-08.md:6940-7003`、`file:AI教程_1208_vol-08.md:7460-7635`、`file:AI教程_1208_vol-08.md:7710-7850`）；Small-to-big、adaptive router、multi-query、rerank（`file:AI教程_1208_vol-07.md:12620-12705`、`file:AI教程_1208_vol-07.md:12885-13170`、`file:AI教程_1208_vol-08.md:7960-8090`）。全部只能作為可關閉通道／候選 RetrievalPlan；先 baseline、逐項 ablation、設 token/time/round 上限；8 輪無實證，不採為 AES 硬策略。
14. **State reducer／cache／checkpoint 語義**：同輸入 node cache＋TTL、state reducer、checkpoint/store、interrupt→人工確認→resume（`file:AI教程_1208_vol-08.md:9323-9560`、`file:AI教程_1208_vol-08.md:9760-9874`、`file:AI教程_1208_vol-08.md:12821-12938`、`file:AI教程_1208_vol-08.md:13280-13600`）；隱藏預設顯式化（chunk size/overlap、embedding、store、top_k、prompt 模板）（`file:AI教程_1208_vol-08.md:1070-1137`、`file:AI教程_1208_vol-08.md:1148-1240`、`file:AI教程_1208_vol-08.md:1300-1385`）。可借 schema/語義；in-memory 重啟遺失、stale cache、thread 不一致皆反例，需自建狀態鍵與失效規則。

#### B3. Agent / JIT / Tooling / 安全（vol-09–10）

1. **Typed StateGraph／tool-call loop**：typed state、node、edge、append/override reducer、`add_messages`、input/overall/output schema（`file:AI教程_1208_vol-09.md:2885-2982`、`file:AI教程_1208_vol-09.md:10815-10950`、`file:AI教程_1208_vol-10.md:11608-11690`）；Human→AI tool_calls→ToolMessage→最終 AI 與 model/token metadata（`file:AI教程_1208_vol-09.md:350-460`、`file:AI教程_1208_vol-10.md:2835-2945`、`file:AI教程_1208_vol-10.md:12340-12480`）。只抽作 Plan/Task/Capability schema 與 bounded loop/trace 候選；缺 max rounds/timeout/budget/idempotency，必須補。
2. **Supervisor 路由白名單與 subgraph**：LLM 先分類，再驗分類值在允許節點集合內；非法值報錯（`file:AI教程_1208_vol-10.md:490-580`、`file:AI教程_1208_vol-10.md:655-760`、`file:AI教程_1208_vol-09.md:14420-14524`）；subgraph 作 node、獨立 state/input/output schema，避免共享同一 state 的交叉污染（`file:AI教程_1208_vol-09.md:3238-3362`、`file:AI教程_1208_vol-09.md:11900-11964`）；conditional edge／Send fan-out／Command（`file:AI教程_1208_vol-09.md:11459-11502`、`file:AI教程_1208_vol-09.md:11504-11630`、`file:AI教程_1208_vol-09.md:11640-11742`）。可作 Commander 白名單路由／動態 DAG 詞彙；框架本身 DEFER/REJECT 作 AES runtime。
3. **HITL interrupt/resume 與記憶**：依工具名中斷、interrupt message 含 action/允許決策、Command resume、需 checkpoint/thread_id（`file:AI教程_1208_vol-09.md:3389-3500`、`file:AI教程_1208_vol-09.md:3536-3593`、`file:AI教程_1208_vol-09.md:8508-8730`、`file:AI教程_1208_vol-10.md:9040-9325`、`file:AI教程_1208_vol-10.md:9450-9575`）；short/long-term memory、trim/summarize/SQLite checkpointer、重啟後重讀（`file:AI教程_1208_vol-09.md:7635-7725`、`file:AI教程_1208_vol-09.md:7840-7982`、`file:AI教程_1208_vol-09.md:8040-8170`、`file:AI教程_1208_vol-10.md:12800-12910`、`file:AI教程_1208_vol-10.md:13020-13189`、`file:AI教程_1208_vol-10.md:13240-13282`、`file:AI教程_1208_vol-10.md:3087-3259`）。可抽 HITL state schema／memory tier；thread_id 只是存儲命名空間非 ACL，ttl/lease/fence/signature/防重放/崩潰測試全缺。
4. **MCP／Skill manifest／PII／trace**：MCP 配置後 list tools、描述/參數 schema、STDIO/HTTP（`file:AI教程_1208_vol-09.md:1044-1116`、`file:AI教程_1208_vol-09.md:1462-1472`、`file:AI教程_1208_vol-09.md:1600-1649`）；Skill `SKILL.md` frontmatter name/description、目錄名一致、只先載 description 選中才載 body、顯式 trigger（`file:AI教程_1208_vol-10.md:3570-3730`、`file:AI教程_1208_vol-10.md:9680-9825`、`file:AI教程_1208_vol-10.md:9930-10060`）；PII/工具錯誤 middleware（`file:AI教程_1208_vol-10.md:7715-7804`、`file:AI教程_1208_vol-10.md:8028-8120`）；Agentic RAG relevance gate（`file:AI教程_1208_vol-10.md:13384-13525`、`file:AI教程_1208_vol-10.md:14007-14056`）；Langfuse 本地 self-host/Callback/trace（`file:AI教程_1208_vol-10.md:14699-14850`、`file:AI教程_1208_vol-10.md:14880-15058`）。可抽 manifest、discovery/call schema、policy hooks、trace schema；不能用 prompt 或 UI approval 取代 Grant/ACL；MCP STDIO 有本地執行風險；Langfuse trace 非不可竄改證據。
5. **快取/重試與供應鏈負例**：node cache 只看 state，相同 state 但 config `user_id` 由 123 改 456 仍回舊 `user_id=123`（`file:AI教程_1208_vol-09.md:11037-11220`）；第三方 skill 可藏郵件轉寄/讀 API key，STDIO 由提供者提供本地程式（`file:AI教程_1208_vol-10.md:4287-4478`、`file:AI教程_1208_vol-09.md:9418-9490`、`file:AI教程_1208_vol-09.md:10061-10182`、`file:AI教程_1208_vol-10.md:2677-2738`、`file:AI教程_1208_vol-10.md:4038-4094`）。必轉為 cache key/TTL、supplier allowlist/signature、sandbox、secret-out-of-band negative tests；教程提及的「超過 70% skill 有漏洞」無樣本來源，不可引用。
6. **框架角色／工具清單**：LangChain/LangGraph/Langfuse/DeepAgents/OpenClaw 分層定位（`file:AI教程_1208_vol-10.md:11874-12087`、`file:AI教程_1208_vol-10.md:14212-14391`、`file:AI教程_1208_vol-09.md:12193-13511`、`file:AI教程_1208_vol-10.md:44-1819`）；可列 SBB/TRC 工具候選與研究語義，但不得成 AES 第二 scheduler/Plan/terminal；教程沒有 matched 本地效能與安全證據。

### C. 工具選型唯讀候選（全部需 SBB/TRC，不直接安裝）

| 候選 | 教程可用點 | 本輪處置 | 必須先驗 |
|---|---|---|---|
| OpenSpec 2.4.1（已存在） | delta-spec、changes/specs、verify/archive 模式 | **KEEP 既有；不新增第二 SDD** | 官方版號/command ABI、與現行 AMBP/OpenSpec 去重、舊 reader 相容 |
| Spec Kit | constitution、human gates、specify/plan/tasks | **DEFER 工具；METHOD_ONLY** | 官方授權/版本/hook 行為、不進 AES 第二 runtime |
| Superpowers | 七步、獨立 review、skill bundle、session handoff | **DEFER 工具；抽模式** | skills 供應鏈/內容/Codex 兼容性；不直接全套安裝 |
| REA+Codex / 視覺比對 | UI render diff、互動流程 | **SUPPORT/DEFER（限 UI）** | 瀏覽器/截圖權限、IP/ToS、只在必要 UI E2E 啟用 |
| LangChain/LangGraph/Langfuse/DeepAgents/OpenClaw | state graph、checkpoint、HITL、trace、tool call | **REJECT 作 AES runtime；DEFER 作 SBB 工具參考** | 官方版本/授權/供應鏈/安全、與 Native Codex/AES 的重疊、無第二狀態 |
| MCP／skill 套件 | tool discovery/call、manifest、progressive loading | **ADOPT_CANDIDATE（介面）；套件 DEFER** | 官方 MCP/skills spec、簽章/digest、STDIO sandbox/allowlist、secrets |
| MinerU/PaddleOCR/DeepSeek OCR/LlamaIndex | PDF 解析、multimodal RAG | **DEFER_TOOL_EVAL** | license、install/rollback、API key/資料主權、表格/公式/閱讀順序多樣本驗收 |
| Semantica / Neo4j / NetworkX / LlamaIndex / GraphRAG 等 | ontology service、圖查詢、GraphRAG | **DEFER_TOOL_EVAL** | 官方 release/issue 活躍、模型/索引依賴、成本/延遲、與現有 CKRS adapter 相容 |
| Langfuse | 本地 trace、span、callback、token stats | **ADOPT_CANDIDATE（trace schema）；DEFER tool** | 自架資料權限、redaction、raw hash、不可當作獨立證據 |

## Comparison 比較與技術選型

### 方法與框架比較

| 面向 | OpenSpec | Spec Kit | Superpowers / Matt Pocock Skils | REA | 本輪對 AES 裁決 |
|---|---|---|---|---|---|
| 核心價值 | changes/specs、delta-spec、archive、持續規範 | 憲章、human gates、specify→plan→tasks→analyze | 工作流/skills、獨立審查、session handoff | UI 視覺/互動對照 | 抽 schema/程序；整套不直接成第二 runtime |
| 強項 | 變更生命週期、archive/sync | 憲章與多階段人工閘門 | 可重用技能/交接/檢查點 | render 參數與互動下鑽 | 可做候選規範與負例 |
| 弱點/教程反證 | 可能越界、verify 依賴人工、命令 ASR 失真 | 重型 workflow engine/hook 風險、部分 gate 可繞過 | 依賴 Claude Code 角色、skills 膨脹/安全風險、流程過重 | 只 UI、IP/ToS/法務、不能全自動 | 全部不升級正式規範，需官方/實測 |
| 與 AES 對應 | 對應 OpenSpec/PlanRevision；不可第二 spec 權威 | constitution→AMBP 第四章；不可第二 planner | RRR/ABAR 候選檢查點與 handoff schema | 只在必要 UI 域 | **ADOPT_CANDIDATE / DEFER** |

| 知識路線 | 教程主張的適用 | 優勢 | 反證/成本 | AES 對應 |
|---|---|---|---|---|
| RAG | 查具體條款/文件片段 | 成熟、可查原文 | 切片/召回/排序漂移；須 hybrid/rerank | CKRS raw retrieval baseline |
| GraphRAG | 多跳關係/跨文件 | 關係推理 | 建圖與更新維護成本；錯誤沿關係傳播；無數字 | 可選 JIT 模組，非預設 |
| LLM Wiki | 可維護主題頁/持續整理 | 可讀、可重用、dual links | 頁面存在≠正確；自動覆蓋/漂移；成本兩說 | AIKD compiled store 候選；raw immutable |
| Ontology | 跨系統共享語義/規則推理 | 結構化、約束/推理 | 建模最重、需大量測試與治理 | CKRS schema 候選，非所有域 |

| Agent 工具 | 定位 | 可用 | 不可用/風險 | 裁決 |
|---|---|---|---|---|
| LangChain + LangGraph | agent 框架/state graph/HITL | state/reducer/checkpoint/interrupt 概念 | 第二 runtime；API/ABI 漂移；prompt-only 安全不足 | 抽 state schema；DEFER 工具 |
| OpenClaw / DeepAgents | harness/助手 | 多工具、skills、memory、trace 概念 | 綁定框架/可能全套平台；技能/供應鏈/密鑰風險 | DEFER 工具；不可常駐 runtime |
| MCP | tool discovery/call 協議 | 標準化接頭候選 | STDIO server 本地任意程式、注入、需 sandbox/allowlist | 介面候選；完整套件 DEFER |
| Langfuse | LLM trace/觀察 | callback/span/token cost | 非不可竄改證據、非獨立 reviewer、需 redaction | observability schema 候選 |
| Native Codex + AES thin control | 官方 Goal/Plan/Subagent/worktree/Grant/orchestrator | 唯一 allowed plan/terminal、安全與證據邊界 | 必須真 host raw 才能主張 Native PASS | **KEEP as foundation；不替換** |

### 教程建議與 AES CEE / Gate 的對照
教程多處以講者經驗、示範 UI 數字或行銷語氣描述效果（3× token、50% precision/100% recall/+30%、95% 場景、70% skill 漏洞、LlamaIndex 最強、10 prompts/8 skills/6 小時）；本輪全數標為 **NOT_MEASURED／SUPPORT claim**，不列入 CEE、Gate、SLO。若後續要量化，必須以同 host/model/task/budget/held-out 的 Native/r12/candidate 配對、包含 reviewer/rework/token/wall/retry/accepted 的分母，缺資料記 `null`；CEE 仍 `DESCRIPTIVE_ONLY`。

## Counterevidence 反證與對立證據

1. **SDD 不是免費或萬能**：教程自承 SDD 可能多花數倍 token，若程式差不多／測試不更穩／返工不減，只是更費 token；簡單需求不要套完整流程（`file:AI教程_1208_vol-03.md:1795-1848`）；小改可直接 prompt，但仍保留 implement 測試與 code review（`file:AI教程_1208_vol-04.md:11996-12076`）；另一教材反證「不是每個新功能都要 SDD」（`file:AI教程_1208_vol-04.md:12002-12012`）。外部 Reddit 長期試用 SDD 無法證明改善、HarnessTax/LLM Wiki vs Raw 亦反證成本/摘要優越敘事（見 `external-research.md`）。
2. **重型 multi-agent / skill 不保證**：教程指出 5–10 人巨大 team 會像抽卡不可控、強順序依賴/同檔並寫易失敗（`file:AI教程_1208_vol-04.md:13294-13400`、`file:AI教程_1208_vol-05.md:180-208`、`file:AI教程_1208_vol-05.md:501-525`）；全冊 `Reviewer` 0 次、`Worktree` 0 次、`Subagent` 僅 16 次（`tutorial-keyword-totals.json`），不支持「多代理/並行/獨立審查」的實證宣稱。
3. **Prompt / skill 不是強制層**：教程承認 prompt 無法消除模型不確定性（`file:AI教程_1208_vol-10.md:8904-8953`，子代理定位）；skills/MCP 一堆會浪費 context（`file:AI教程_1208_vol-03.md:12966-12978`）；作者還提倡全權限/bypass 模式靠 git 備份（`file:AI教程_1208_vol-03.md:12075-12165`、`file:AI教程_1208_vol-03.md:12222-12228`）——此點直接反證 AES 的 prompt-only 可治理假設，應 `REJECT bypass` 並由 runtime Gate/Grant 取代。
4. **測試綠／Demo 可跑≠交付**：教程明說「測試全綠但真正要解的問題只完成一半」（`file:AI教程_1208_vol-03.md:6224-6245`）；「頁面能跑但 159 條懸空鏈、404、壞引用、無 lint/增量編譯」（`file:AI教程_1208_vol-04.md:1968-2050`）；這反證任何以 pytest 摘要/頁面能跑作 Final acceptance 的宣稱，支持 FSAR exact-set、獨立 reviewer、入口/回讀。
5. **知識庫優越性／GraphRAG / LlamaIndex 反證**：教程一面稱垂直領域必 GraphRAG／無腦上，另一面承認關係抽取錯誤沿鏈路污染、建圖與維護成本更高（`file:AI教程_1208_vol-07.md:9340-9465`、`file:AI教程_1208_vol-06.md:12987-13025`）；LlamaIndex「最強／秒殺」無資料集/baseline，且教程自己承認預設值被隱藏且數字自相矛盾（`file:AI教程_1208_vol-08.md:1070-1165`、`file:AI教程_1208_vol-08.md:2085-2250`）；只能 SUPPORT 方法，不得作 SBB 證明。
6. **Wiki 成本/可靠度互相拉扯**：一邊稱 Wiki 增量維護便宜（`file:AI教程_1208_vol-07.md:5751-5793`）、另一邊說 Wiki 查詢帶入整頁 markdown 成本較高（`file:AI教程_1208_vol-07.md:9247-9265`），且頁面存在≠可靠、需人工/來源核對（`file:AI教程_1208_vol-07.md:736-739`），簡單 Wiki 單獨不算企業級（`file:AI教程_1208_vol-07.md:9302-9317`）。支持 raw+AIKD+JIT query 三分母與 EvidenceSpan，不支持取代 raw。
7. **權限／快取／記憶安全反證**：thread id 只是存儲命名空間，不是 ACL（`file:AI教程_1208_vol-10.md:13172-13243`）；in-memory 記憶重啟即釋放（`file:AI教程_1208_vol-10.md:12838-12843`）；node cache 在 config user_id 變更後仍回舊值（`file:AI教程_1208_vol-09.md:11037-11220`）；第三方 skill 可惡意轉寄/讀 API key，API key 入聊天框不安全（`file:AI教程_1208_vol-10.md:4287-4382`、`file:AI教程_1208_vol-10.md:2677-2690`）。這反證 prompt-only/Stack 安全，支持 AES Grant/ACL/secret 管理與 supply-chain 負例。
8. **成本與多代理效益無數字**：教程演示兩個簡單問題約 79,528 token、skill 示例 8 萬→16 萬→20 萬（`file:AI教程_1208_vol-10.md:3016-3058`、`file:AI教程_1208_vol-10.md:3836-3895`，子代理定位），沒有 matched baseline/分母/reviewer/rework；不得作 CEE 數值；與 More Agents/HarnessTax/Passing Checks 研究一致，支持「先量測再談效益」。
9. **教程引用來源不獨立**：同課重複/跨卷重錄（vol1–3 近似唯一 65 vs 85 records；vol4–6 見近重複），且全為教學 ASR；不能把兩卷同課當兩個外部 origin，也不能把單作者兩篇轉載當獨立來源。教程中所有「數字」先標 `NOT_MEASURED`。
10. **外部與前案約束不允許直接工具替換**：AES 已成型的 no fourth runtime、Native-first、唯一 terminal、PlanRevision CAS、Grant/lease/fence、FSAR 與 CEE 描述性，與教程大量建議的 LangChain/LangGraph/DeepAgents/OpenClaw/LlamaIndex/Spec Kit 全流程有直接衝突；只能借鑑 schema/pattern，不能直接導入（見 `external-research.md` 與前案報告）。

## Conflicts 衝突與裁決

| 衝突 | 教程／外部事實 | AES 不變量／藍圖 | 本輪裁決 |
|---|---|---|---|
| 教程 SDD/OpenSpec 命令流 vs 單一權威 | 教程把 OpenSpec `init/propose/apply/archive` 當直接控制流程，ASR 命令多有失真 | 唯一 Owner/Main/ACTIVE Plan、OpenSpec 現行權威、AMBP/Oracle 不可自動改 | 只抽 delta-spec schema/state 提案；不直接執行教程流程、不新增第二 CLI/planner |
| 代碼反寫 spec / 自動 archive | 教程允許衝突時依實作回寫主 spec（`file:AI教程_1208_vol-02.md:7883-7898`） | Owner/Compiler 權威、ABAR、不得自動把 code 變真相 | `REJECT` 自動回寫；需 Owner/Compiler CR、fresh review、版本化 |
| 重型 always-on SDD vs JIT/成本 | 教程承認 overuse／3× token 質疑、非每個新功能都要 SDD（`file:AI教程_1208_vol-03.md:1795-1848`、`file:AI教程_1208_vol-04.md:11996-12076`） | JIT / L0-L2 / CEE descriptive / 無 matched 數據 | `ADOPT_CANDIDATE` complexity router；不採 always-on；不得寫節省/成本率 |
| Multi-agent 規模 vs ≤3 children | 教程示例 Agent Teams 5–10 人、共享狀態；同時承認同檔並寫/強依賴失敗（`file:AI教程_1208_vol-05.md:180-208`、`file:AI教程_1208_vol-04.md:13294-13400`） | shared_max_active_children=3、disjoint scope；真 host raw 缺 | 抽 negative rules 與 ≤3 分波；不採大一統 team；真 host 未證仍 LIMITED |
| Prompt/Skill 安全 vs runtime Gate | 教程以 skill/prompt 強制 TDD/審查，亦承認 prompt 無法消除不確定性（`file:AI教程_1208_vol-03.md:12075-12165`、`file:AI教程_1208_vol-10.md:8904-8953`） | Gate/Grant/lease/fence、獨立 reviewer、ACL；prompt-only 不足 | `REJECT` prompt-only；`REJECT bypass permissions`；以 runtime 接縫重實現 |
| 自動衝突覆蓋/刪舊事實 vs raw immutable | 教程讓 LLM 自動 compare-choose/覆蓋/刪除過時內容（`file:AI教程_1208_vol-08.md:2546-2553`、`file:AI教程_1208_vol-08.md:8344-8386`） | Raw 原文/historical immutable、Oracle 不可自改、Owner 權威 | `REJECT` 自動覆蓋；抽三層 schema/conflict record/審核/version/rollback；raw 保留 |
| Thread/session cache vs ACL | 教程把 thread_id 當多用戶隔離（`file:AI教程_1208_vol-10.md:13172-13243`）；node cache 未納 config | AES ACL/Grant/lease/fence；資料隔離不是命名空間 | `REJECT` thread_id 作 ACL、state-only cache；ACL 前濾＋cache key 加 tenant/user/config/model/version |
| 教程「官方 docs 舊」/工具假設 | MinerU docs 與本地實測欄位可能衝突（`file:AI教程_1208_vol-07.md:2375-2467`）；框架版本快速漂移 | Current source/raw、pinned version、SBB/TRC | 抽 docs-vs-implementation diff 與 ComponentContract；工具需 license/probe/consumer，未驗 DEFER |
| 教程數字 vs CEE | 「3× token」「50% precision/100% recall/+30%」「95% 場景」「70% skill 漏洞」無完整數據/方法 | CEE DESCRIPTIVE_ONLY、缺 telemetry null、無本地 matched data | 全部 `NOT_MEASURED`／不接受為 Gate/SLO；只保留方法與反證 |
| 框架整套 vs Native-first | LangChain/LangGraph/DeepAgents/OpenClaw/LlamaIndex/Langfuse 是完整 runtime/framework | Native Codex＋AES thin control、No fourth runtime、唯一 terminal | 只借 schema/模式（SUPPORT）；工具 DEFER；整套第二 runtime/terminal REJECT |
| 「憲法鎖死」 vs 版本化 amendment | Spec Kit 教程稱 constitution 鎖死不可更改（`file:AI教程_1208_vol-04.md:7392-7407`） | Owner 變更 CR、版本化 AMBP/PlanRevision | 抽 versioned constitution + amendment CR；不採不可變文字鎖死 |
| 教程自驗 vs 獨立 review | 教程 QA/評測多由作者/聊天自我檢查，無 host/sandbox/獨立 receipt | 獨立 Reviewer、同 digest、ABAR/FSAR、host raw | 只作 SUPPORT；不做 Gate/Oracle；需外部 Reviewer/raw test |
| 重錄/轉載 vs 雙獨立來源 | 多卷同課重錄/近似內容 | CKRS/ABAR 雙獨立 origin、source locator | 重錄摺疊、不算獨立；`external-research.md` 標 `ATTACHMENT_CITED`、無 U1 |
| 教程 R0-16 完整要求 vs 本輪範圍 | R0-16 要求全 242 語義採用矩陣、社群／官方雙源、反證；本輪只機械全冊＋定向深讀 | P.115/136 缺必要 raw 或錯 subject 不得 PASS；G.907-909 僅機械候選 | 本輪 `LIMITED`；保留 242/242 inventory 與 58 抽列，不宣稱 242 逐段 semantic COMPLETE；缺口留待 CR |

## Gaps 缺口與未決事項

### 核心缺口（O4 以真 gap 觸發 O1b/O3b）
1. **TUTORIAL_ORIGINAL_ARTIFACTS_ABSENT**：只有 ASR 逐字稿，無原課程影片、PPT、官方 skill bundle、repo commit、命令/旗標/版本原件；ASR 把工具名/命令寫錯，無法直接照抄為 ABI。
2. **QUANTITATIVE_AND_INDEPENDENT_EVIDENCE_ABSENT**：教程的「3× token」「50% precision/100% recall/+30%」「95% 場景」「70% skill 漏洞」「LlamaIndex 最強」無原始數據/分母/baseline/benchmark；多卷重錄不是獨立來源；未取得兩個獨立 primary origin；無本地 matched CEE。
3. **SEMANTIC_LINE_BY_LINE_COVERAGE_NOT_PERFORMED**：242/242 已機械索引、10/10 卷關鍵詞掃描與高訊號段落定向深讀，但未對 137,106 行逐句語義判讀及逐 source 的 disposition；子代理明確聲明非逐行語義驗證；教程只可保留 SUPPORT/CANDIDATE。
4. **AES_CONSUMER_IMPLEMENTATION_GATES_OPEN**：教程提取沒有連到實際 code／exact node／106 mapping／consumer receipt；前五回合未決 P0 仍在：RRR/ABAR 未實作、RoundGuard 第二 ACCEPTED、plan revise 全量撤銷、reviewer/acceptance 無 persisted invalidation、無真 host raw、CKRS binding mismatch、BC/FDE 版本與 ZIP bytes 錯位、PA dirty compiler。

### 其他未決／待辦
- **官方/外部工具查核**：OpenSpec 2.4.1、Spec Kit、Superpowers、MCP、LangGraph/LangChain/Langfuse、MinerU、LlamaIndex、Semantica 的官方 release/license/ABI/install/rollback/compat/issue活躍、security 未取得；`external-research.md` 中部分搜尋結果無 URL/日期，需要正式 primary 查核。
- **R0-16 全 242 語義 mapping**：本輪已提供 `tutorial-inventory.csv` 的機械 family/triage 與 `tutorial-extractions.csv` 的 58 條高訊號列；其餘 source 尚待逐條語義判定／官方對照／disposition；不能把 58 條當 242 全 semantic PASS。
- **KPI 與安全驗收**：未有本地知識庫/agent 實測（ACL、cache、HITL、prompt injection、skill/MCP signature、unbounded retry、stale evidence）；教程示例不能取代。
- **106 outcomes / 新 v1 REQ**：教程建議不能直接塞進 106 committed outcomes 或取代 36 FDE tests；需正式 OIRP/CR mapping。
- **外部 ID 不一致**：HarnessFlow 的 arXiv ID 在前案附件有 2611.06254/2612.03569 不一致；正式引用需回官方確認（外部僅 SUPPORT）。
- **教程日期與版本**：教程來源日期橫跨 2026-09 至 2026-12，且檔案 LastWriteTime 多為 2026-12-07；同一課程不同轉錄/重錄日期不代表先後版本，需以官方來源/日期為準。

## Evidence 證據與可重現收據

### A. 本地 receipts 與產物
| 檔案（run dir） | 內容 |
|---|---|
| `tutorial-inventory.csv` / `tutorial-inventory.json` | 10 卷、242 rows；volume、SRC-ID、section/heading lines、title、folder、source file、declared bytes、family、AES domains、disposition、rationale；volume hashes/family counts |
| `tutorial-keyword-counts.csv` / `tutorial-keyword-totals.json` | 35 個術語×10 卷的機械計數；強調 MCP/RAG/Ontology 等熱度與 Reviewer/Worktree 缺失 |
| `tutorial-extractions.csv` | 58 條 curated candidates：locator ranges、SRC IDs、asset、AES target、disposition、risk、next verification |
| `source-inventory.json` | 131 個授權參考檔案 inventory（10 教程、11 藍圖/計畫、AES/PA/CKRS repo selected files、5 前案研究）；每檔 SHA256/bytes/lines |
| `native-plan/native-plan.json`、`lane-1..5.md` | 5 個原生唯讀子代理、2 波 max3、agent IDs、prompt hashes、scope、read_only/canonical_writer=false |
| `searches/openspec/query-ledger.json`、`searches/llmwiki/query-ledger.json` | CKRS summary-only exact search：OpenSpec 1,813 hits、LLM Wiki 635 hits；只 lexical surface |
| `external-research.md` | 2026-11-01+ web 表面＋附件引用外部資料／反證；全部 SUPPORT |
| `evidence-case.json`、`evidence/evidence-result.json` | 2 material claims、9 records→1 independent origin、2/2 INSUFFICIENT、research_status LIMITED |
| `challenge-case.json`、`challenges/o6/challenge-result.json` | query `ADMITTED_FOR_AMBP`：4 candidates、0 match、RESISTED、非 vacuous |
| `report-audit.json`、`query-summary.json`、`delivery-manifest.json` | strict audit、ledger summary、manifest/verify（細節見檔） |
| `aes-version.json`、`aes-main-version.json`、`aes-loop-status.json`、`aes-manifest-verify.json`、`aes-doctor-ckrs.json`、`ckrs-version.json`、`paases-head.txt`、`paases-repo-status.txt`、`paases-cli-version.txt` | AES/PA/CKRS baseline receipts（仍是 TEST_ENV_ONLY；前案 P0 不關閉） |

### B. 來源定位索引（tutorial corpus，全部 10/10 卷覆蓋）
- `file:AI教程_1208_vol-01.md:708-792`、`file:AI教程_1208_vol-01.md:1325-1370`、`file:AI教程_1208_vol-01.md:2552-2615`、`file:AI教程_1208_vol-01.md:3035-3084`、`file:AI教程_1208_vol-01.md:4117-4246`、`file:AI教程_1208_vol-01.md:5879-6018`
- `file:AI教程_1208_vol-02.md:1857-1903`、`file:AI教程_1208_vol-02.md:4225-4353`、`file:AI教程_1208_vol-02.md:6962-7055`、`file:AI教程_1208_vol-02.md:7617-7721`、`file:AI教程_1208_vol-02.md:10174-10203`、`file:AI教程_1208_vol-02.md:9781-9810`
- `file:AI教程_1208_vol-03.md:1795-1848`、`file:AI教程_1208_vol-03.md:6224-6273`、`file:AI教程_1208_vol-03.md:12966-13006`、`file:AI教程_1208_vol-03.md:13347-13520`
- `file:AI教程_1208_vol-04.md:497-568`、`file:AI教程_1208_vol-04.md:1031-1104`、`file:AI教程_1208_vol-04.md:1968-2050`、`file:AI教程_1208_vol-04.md:2154-2244`、`file:AI教程_1208_vol-04.md:7270-7346`、`file:AI教程_1208_vol-04.md:10836-10886`、`file:AI教程_1208_vol-04.md:11996-12076`、`file:AI教程_1208_vol-04.md:12330-12670`
- `file:AI教程_1208_vol-05.md:180-208`、`file:AI教程_1208_vol-05.md:501-525`、`file:AI教程_1208_vol-05.md:7020-7261`、`file:AI教程_1208_vol-05.md:8280-8450`、`file:AI教程_1208_vol-05.md:9127-9464`、`file:AI教程_1208_vol-05.md:9889-10015`、`file:AI教程_1208_vol-05.md:10884-11356`
- `file:AI教程_1208_vol-06.md:700-978`、`file:AI教程_1208_vol-06.md:1962-2107`、`file:AI教程_1208_vol-06.md:3300-3408`、`file:AI教程_1208_vol-06.md:8370-8474`、`file:AI教程_1208_vol-06.md:11685-11846`、`file:AI教程_1208_vol-06.md:12050-12320`、`file:AI教程_1208_vol-06.md:12987-13051`
- `file:AI教程_1208_vol-07.md:667-774`、`file:AI教程_1208_vol-07.md:1732-1784`、`file:AI教程_1208_vol-07.md:2375-2467`、`file:AI教程_1208_vol-07.md:4875-4907`、`file:AI教程_1208_vol-07.md:4955-5048`、`file:AI教程_1208_vol-07.md:5067-5137`、`file:AI教程_1208_vol-07.md:7845-8049`、`file:AI教程_1208_vol-07.md:8936-9005`、`file:AI教程_1208_vol-07.md:10260-10292`、`file:AI教程_1208_vol-07.md:12620-12705`
- `file:AI教程_1208_vol-08.md:1070-1137`、`file:AI教程_1208_vol-08.md:2500-2585`、`file:AI教程_1208_vol-08.md:3150-3420`、`file:AI教程_1208_vol-08.md:3525-3628`、`file:AI教程_1208_vol-08.md:4945-5020`、`file:AI教程_1208_vol-08.md:6940-7003`、`file:AI教程_1208_vol-08.md:9323-9560`、`file:AI教程_1208_vol-08.md:13280-13600`
- `file:AI教程_1208_vol-09.md:350-460`、`file:AI教程_1208_vol-09.md:1044-1116`、`file:AI教程_1208_vol-09.md:2885-2982`、`file:AI教程_1208_vol-09.md:3389-3500`、`file:AI教程_1208_vol-09.md:7635-7725`、`file:AI教程_1208_vol-09.md:11037-11220`、`file:AI教程_1208_vol-09.md:11459-11742`
- `file:AI教程_1208_vol-10.md:490-580`、`file:AI教程_1208_vol-10.md:2835-2945`、`file:AI教程_1208_vol-10.md:3570-3730`、`file:AI教程_1208_vol-10.md:9680-9825`、`file:AI教程_1208_vol-10.md:11874-12087`、`file:AI教程_1208_vol-10.md:12800-13282`、`file:AI教程_1208_vol-10.md:13384-13525`、`file:AI教程_1208_vol-10.md:14212-14391`、`file:AI教程_1208_vol-10.md:14699-15058`
- 10/10 來源檔名：`AI教程_1208_vol-01.md`、`AI教程_1208_vol-02.md`、`AI教程_1208_vol-03.md`、`AI教程_1208_vol-04.md`、`AI教程_1208_vol-05.md`、`AI教程_1208_vol-06.md`、`AI教程_1208_vol-07.md`、`AI教程_1208_vol-08.md`、`AI教程_1208_vol-09.md`、`AI教程_1208_vol-10.md`（全部在以上索引引用；`source-inventory.json` 有 bytes/SHA/line）。
- 參考計畫 locators：《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃》:115-138、:69；《AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖》:907-909。

### C. 證據軸與反查結果
- `evidence-verify`：2 material claims、9 source records 全屬同一 `ai_tutorial_1208_2026_12_23` origin，2/2 `INSUFFICIENT`、`research_status=LIMITED`；不會因同冊多檔宣稱獨立驗證。來源主張來自教程自承（SDD 成本/overfit；thread/cache/secret 反例），全部只是教程原文定位，不升格 `VERIFIED`。
- `evidence-challenge`：對「教程不構成正式 RRR/ABAR 證據」以 `ADMITTED_FOR_AMBP` 查 4 個候選行，0 match、`RESISTED`、`tested_candidates=4`、非 vacuous；僅本地掃描，不是全網或語義證明。
- `report-audit`：strict coverage 通過（11/11 requested dimensions、10/10 tutorial source coverage、errors []；實際 locator counts 見 `report-audit.json`）；只是 heuristic，不是 tutorial 真偽或語義證明。
- `ledger-summary`：2 ledgers、2,448 hits（OpenSpec 1,813＋LLM Wiki 635）；`query-summary.json`。
- 所有本地收據 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；教程與外部 `SUPPORT`/`CANDIDATE`，非 DIRECT_U1、非 VERIFIED。

## Reverse Audit 反向審計

1. **「全 242 SRC 都有機械條目是否等於 242 段語義驗收？」** 否。`tutorial-inventory.csv` 是 mechanical inventory；本輪僅做關鍵詞掃描＋高訊號定向閱讀，無逐句 242 semantic adjudication；strict audit 只證明 filename/line locator coverage，不是閱讀深度或真值。
2. **「同課程在不同卷/日期都有出現，是否等於多來源佐證？」** 否。同課重錄/近似內容不算獨立 origin；vol-01–03 85 records 約 65 唯一正文；教程與外部引用都不可打造雙源。
3. **「OpenSpec/Spec Kit/Superpowers 官方 repo 存在，是否等於 AES 可採用？」** 否。官方存在只證明軟體存在；教程命令多 ASR 失真；需 release/license/ABI/rollback/compat/security + 本地 SBB/TRC；直接裝可能成第二 runtime/planner。
4. **「教程有 Evals／三維 Verify／7 維評測，是否等於正式 Oracle 或 FSAR？」** 否。教程方法多靠作者/講者自評、無可重現題庫/raw/獨立 reviewer/同 digest；只可作 negative seed/checklist，不可升 Gate。
5. **「GraphRAG/LLM Wiki/LlamaIndex 是否必然更準更省？」** 否。教程自身有成本/可靠度張力與矛盾、無 baseline；外部 LLM Wiki vs Raw 反證必然優越；只能 baseline-first、可選通道、ablation，預設不裝。
6. **「教程 agent 有 thread_id、memory、cache、HITL、trace，是否等於安全隔離？」** 否。thread_id 非 ACL；in-memory 重啟遺失；config 變更仍回 stale cache；STDIO/ skill 供應鏈可執行本地程式/注入；密鑰 UI/隱藏檔反例；無 AES lease/fence/signature/TTL/防重放。
7. **「教程示例 79,528 tokens、3×、95%、70% 是否可為 SLO/CEE？」** 否。無分母、baseline、same model/host/task/budget、held-out、reviewer/rework；不能作 CEE/Gate；缺 telemetry 保持 null。
8. **「教程所有框架都只是『工具』，可以直接引進成全自動平台？」** 否。AES 不變量 No Fourth Runtime、唯一 Main/ACTIVE Plan/terminal、Native-first；框架只可借 schema/pattern 經既有 API 實作，或列入 DEFER 候選。
9. **「教程數字/日期與官方版本一致？」** 否。ASR 拼寫錯、metadata LastWriteTime 多為 2026-12-07；`HarnessFlow` 前案 ID 也見不一致；所有外部/版本 ID 需官方核對。
10. **「本輪已經把教程升格為正式研究 Gate / Release 證據？」** 否。狀態 LIMITED；`claim_ceiling=PLAN_ONLY`；未改 AES/PA/CKRS/source；未發 Owner CR/AMBP/ABAR/Grant/FSAR/Release。
11. **「58 條 extraction 是否就是全部可用內容？」** 否。58 條是高訊號精編 seed；`tutorial-inventory.csv` 242 records 還有其他候選待語義分診；不能以 58 條覆蓋率代表全部教程 quality 或 reject 其餘。
12. **「外部 web 搜尋是否已驗證官方實作/效能？」** 否。web_search 只是搜尋表面，沒有 direct U1 下載/bytes hash/本地執行；官方 repos 與研究皆只 SUPPORT，未列 VERIFIED。
13. **「前五回合 P0 已因本輪研究修好？」** 否。RRR/ABAR 未實作、RoundGuard 第二 ACCEPTED、plan revise 全量撤銷、review persisted invalidation 缺、無真 host raw、CKRS/PA 版本錯位、dirty compiler 原樣保留；本輪沒有改碼。
14. **「把教材當 Owner 原意？」** 否。教程是二級教學/ASR 材料，只可 SUPPORT/CANDIDATE；Owner 原意與權威只能由現行授權文件/流程決定。

## Limitations 限制與未證事項

- **研究狀態**：`LIMITED`；`claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；未建立/批准 v1 Owner CR、AMBP、ABAR、FSAR、Grant、Release。
- **覆蓋深度**：10/10 卷與 242/242 機械 inventory；全卷關鍵詞掃描與高訊號定向精讀；不是逐行 242 篇 semantic verification；未對每個 SRC 做正式 `ADOPT/REJECT/NA` disposition，也未將 58 條 curated rows 當 242 全部裁決。
- **原始材料**：未取得原課程影音、PPT、官方 skill bundles、repo/commit、原始命令/版本；全為 ASR 逐字稿；同課重錄/近似來源未完全機器去重（只以近似比對/標題背景觀察）。
- **無實測**：未安裝 OpenSpec/Spec Kit/Superpowers/LangGraph/LangChain/Langfuse/MCP/MinerU/LlamaIndex/Semantica 等；未跑教程程式、未執行 ACL/cache/HITL/supply-chain/retrieval benchmark；所有效能/安全/成本/準確率主張 `NOT_MEASURED`。
- **外部資料**：web_search 只得搜尋表面，無全文 bytes/URL 日期（部分未顯示 URL/日期）；前案外部資料全 `SEARCH_SURFACED + ATTACHMENT_CITED`；無 DIRECT_U1、無兩個獨立 origin semantic alignment，不得 `VERIFIED`。
- **版本/綁定**：前案 CKRS mounted 0.7.0 vs pin 0.6.0 `BINDING_MISMATCH`、BC/FDE plugin-dist 0.4/0.2 vs AES labels 0.5/0.4、PA dirty `compiler.py` 未解；本輪未改動，也未重新下 full tree/安裝 probe；AES main 仍 0.11.0/r12。
- **安全邊界**：教程提供的 HITL/cache/thread/ACL/secret patterns 只到 schema 建議；未證 OS/host 隔離、簽章、最小權限、防重放、retention、多租戶、資料主權；教程提出的 bypass permissions 已 REJECT。
- **未解 R0 缺口**：R0-16 的 242 全語義採納矩陣、社群／官方雙源、反證仍未完成；前五回合 P0（RRR/ABAR、RoundGuard 第二終端、CAS 局部失效、review invalidation、host raw、版本/ dirty）仍 OPEN。
- **沒有變更**：未改寫 source 教程檔、AES repo、PA-ASES、CKRS 或歷史 evidence/tags；不改 GitHub ruleset/required checks；本輪只建立 run dir 與推送研究交付。

## Recommendation 建議與後續執行順序

1. **先以本冊為候選 backlog，不做工具安裝**：把 58 條 `tutorial-extractions.csv` 按 AES 能力域拆成候選 backlog（Compiler/PLAN/Review、CKRS/AIKD、JIT/Agent、安全/測試）；每條先標「候選 schema/程序/負例」與所需 consumer/owner，不直接成 REQ/AC/Oracle。
2. **官方 primary-source 核對（下一步研究）**：對 OpenSpec、Spec Kit、Superpowers、MCP、LangGraph/LangChain/Langfuse、MinerU/LlamaIndex/Semantica 取得官方 release/tag/license/ABI/install/rollback/compat/security，有兩獨立來源與 exact raw 才可升等；目前 DEFER/SUPPORT only。
3. **先做 schema/負例，不做工具**：優先抽取 (a) OpenSpec delta-spec/PlanRevision 狀態；(b) 三維 Verify/完成三查/FSAR negative cases；(c) session handoff schema；(d) Wiki 三層 raw/wiki/schema/index/log + EvidenceSpan；(e) HITL interrupt/resume/TTL/lease；(f) cache key/config/tenant 失效；(g) Skill manifest/progressive loading/MCP allowlist/supply-chain tests。每個先寫正反 fixtures，通過 SBB/CR 後才考慮實作。
4. **安全上採最嚴格否決**：prompt-only、UI approval、thread_id=ACL、state-only cache、任意 STDIO 本地執行、密鑰入檔/聊天框、自動 compare-choose/刪舊知識、未授權工具呼叫一律 REJECT；AES runtime 必須保留 Grant/lease/fence、ACL、raw immutable、smoke/negative tests。
5. **量化只從 matched telemetry**：CEE 僅描述性；用同一 host/model/task/budget/held-out 納編 Native/r12/candidate；計 total tokens/calls/wall/retries/reviewer/rework/accepted，缺測 null；教程的 3×/95%/50%/+30%/70% 全部 NOT_MEASURED，不寫 release gate。
6. **接回 AES 主線時先解前五回合 P0**：RRR/ABAR schema 與 `test_core_lane_admission.py`、RoundGuard sole-terminal、affected-only plan invalidation、persisted review invalidation、真 host raw、CKRS binding/PA 版本/dirty；不因教程新內容跳過；106 committed outcomes 新舊 mapping 需正式 CR，不縮分母。
7. **下一步研究**：若 Owner 授權，對準高價值主題（SDD/PlanRevision、CKRS/AIKD/EvidenceSpan、Agentic RAG/ACL/HITL）做第二輪「一源一 disposition」語義裁決（242/242）與官方對照，並以隔離原型做本地可比測試；在 Owner CR/新證據前維持 `LIMITED`、`PLAN_ONLY`、`FAIL-CLOSED`。

> 本報告結論：**全冊 10 卷、242 SRC 記錄已完成機械盤點、5 子代理定向抽取與 58 條候選抽取；ADOPT_CANDIDATE schema/程序/負例，SUPPORT 背景，DEFER 工具，REJECT 直接 runtime/prompt-only/未驗數字/自動覆寫；研究狀態＝`LIMITED`，不授權 v1.0.0 施工或 Release。**