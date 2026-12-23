# Evidence Ledger — AI教程_1208 全冊可用內容抽取 R0

> 本地收據全部 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；教程與外部資料全部 `SEARCH_SURFACED + ATTACHMENT_CITED`／`SUPPORT`，非 DIRECT_U1、非 `VERIFIED`。研究狀態 `LIMITED`、`claim_ceiling=PLAN_ONLY`。

| ID | 主張 | 證據／定位 | 類型 | 狀態／上限 |
|---|---|---|---|---|
| E01 | 主語料 10 卷、137,106 行、4,683,839 bytes、242 SRC records；10 卷各有 SHA256 | `tutorial-inventory.json`、`tutorial-inventory.csv`、`source-inventory.json` | LOCAL_INVENTORY | 機械盤點；非 242 語義驗證 |
| E02 | 僅有 ASR 逐字稿；無官方原課件/影片/PPT/skill bundle/commit | `tutorial-inventory.csv` section/title/metadata；lane-1..5 | LOCAL_SOURCE | 命令/版本需官方核對 |
| E03 | 同課重錄/近似內容：vol01–03 約 65 唯一/85 records；vol04–06 亦有近重複 | lane-1; lane-2; `tutorial-inventory.csv` | SUBAGENT_ANALYSIS | 242 records ≠ 242 origins |
| E04 | 關鍵詞分布 MCP 779、RAG 1961、Ontology 728、OpenSpec 399、Superpowers 292、Reviewer 0、Worktree 0 等 | `tutorial-keyword-counts.csv`、`tutorial-keyword-totals.json` | LOCAL_MECHANICAL | 子字串計數，非質量分數 |
| E05 | 教程自承 SDD 可能多花數倍 token、非每功能都要 SDD、MCP/skills 狂裝浪費 context、測試綠≠需求完成 | `file:AI教程_1208_vol-03.md:1795-1848`、`file:AI教程_1208_vol-03.md:6224-6245`、`file:AI教程_1208_vol-04.md:11996-12076` | TUTORIAL_TEXT | 講者說法，非 local benchmark |
| E06 | 教程自承 prompt 無法消除不確定性、thread_id 非 ACL、in-memory 重啟失去、node cache config 漂移 | `file:AI教程_1208_vol-10.md:8904-8953`、`file:AI教程_1208_vol-10.md:12838-12843`、`file:AI教程_1208_vol-10.md:13172-13243`、`file:AI教程_1208_vol-09.md:11037-11220` | TUTORIAL_TEXT | 不採為安全邊界；需 runtime 實證 |
| E07 | 教程 skill/MCP 供應鏈事故、API key 聊天框不安全；70% claim 無來源 | `file:AI教程_1208_vol-10.md:4287-4406`、`file:AI教程_1208_vol-10.md:2677-2698`、`file:AI教程_1208_vol-10.md:4038-4094`、`file:AI教程_1208_vol-09.md:9418-9490` | TUTORIAL_TEXT | 只作負例；不能引用 70% 統計 |
| E08 | 高價值候選：SDD delta-spec/verify/handoff；Wiki schema/EvidenceSpan；ACL/HITL；Agent state/tool-call/skill/MCP/trace | `tutorial-extractions.csv` TX-01..58；`file:AI教程_1208_vol-01.md:708-792`、`file:AI教程_1208_vol-08.md:3150-3420`、`file:AI教程_1208_vol-08.md:4945-5020`、`file:AI教程_1208_vol-10.md:3570-3730` | SOURCE＋CURATION | ADOPT_CANDIDATE／SUPPORT，非正式 REQ/AC |
| E09 | 外部 2026-11-01+ 搜尋：OpenSpec/Spec Kit/Superpowers、RAG/GraphRAG/LLM Wiki/Ontology、Codex skills、SDD 反證、LangGraph/MCP | `external-research.md` | WEB_SEARCH_SURFACED | 無 DIRECT_U1、無日期/URL 者不捏造 |
| E10 | 外部附件引用：HarnessTax、More Agents、SkillRSI、SpecBench、Process、LLM Wiki vs Raw、Passing Checks、Feedback、Mutation 等 | `external-research.md`；前五回合 external docs | ATTACHMENT_CITED | 全部 SUPPORT；HarnessFlow ID 不一致待核 |
| E11 | 58 條 curated rows 覆蓋 vol01–10，含 disposition/risk/next verification | `tutorial-extractions.csv`、`core-extraction-dag.json` | LOCAL_ARTIFACT | 高訊號 seed，非全部 242 語義 |
| E12 | 5 個原生唯讀子代理，2 波（3+2，max3 active），agent IDs/prompt hashes | `native-plan/native-plan.json`、`native-plan/lane-1..5.md` | HOST_SUBAGENT | 子代理研究候選；Main 整合 |
| E13 | CKRS summary-only 搜尋 2 ledgers：OpenSpec 1,813 hits；LLM Wiki 635 hits | `searches/openspec/query-ledger.json`、`searches/llmwiki/query-ledger.json`、`query-summary.json` | LOCAL_SEARCH | lexical surface，非 semantic/hybrid |
| E14 | 131 檔參考 source inventory（10 教程、11 藍圖/計畫、AES/PA/CKRS、5 前案） | `source-inventory.json`、`source-manifest.json` | LOCAL_INVENTORY | 路徑/SHA/bytes；非逐句閱讀 |
| E15 | Strict audit：ok true、11/11 dimensions、10/10 tutorial source coverage、352 locators/208 distinct/0 errors | `report-audit.json` | LOCAL_COMMAND | deterministic heuristic，非真偽 |
| E16 | evidence-verify：2 material claims、9 records→1 origin、2/2 INSUFFICIENT、research_status LIMITED | `evidence-case.json`、`evidence/evidence-result.json` | LOCAL_COMMAND | 無 VERIFIED；全部同教程 corpus |
| E17 | challenge query `ADMITTED_FOR_AMBP`、4 candidates、0 match、RESISTED、非 vacuous | `challenge-case.json`、`challenges/o6/challenge-result.json` | LOCAL_COMMAND | 本地掃描；非全網/語義 |
| E18 | 教程內容不能升格；SBB/TRC 工具未驗；前案 RRR/ABAR/RoundGuard/version/dirty P0 仍 OPEN | `research-report.md` Conflicts/Gaps；`current-state-gap-matrix.csv`；前五回合報告 | SYNTHESIS | `LIMITED`，未授權施工/Release |
| E19 | 交付 manifest 只證相對路徑/bytes/hash，不證研究真偽 | `delivery-manifest.json` | LOCAL_TOOL | 結構完整≠語義/授權 |
| E20 | 本輪未修改 AES/PA/CKRS/source、未安裝工具、未跑 benchmark | git status/遞交收據；body scope | LOCAL_STATE | 只寫 run dir 與 push 研究交付 |
