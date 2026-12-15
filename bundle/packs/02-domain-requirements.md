# PACK02 · 領域與需求索引（CKRS-NATIVE-CONSTRUCTION）

本檔只索引唯一 OpenSpec delta；不另立行為規格。

- REQ-CKRS-01 — 產品獨立與完整交付：Domain: `plugin-delivery`；Outcome: O01,O06,O07；來源：〔N2/N3/DEC02〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 為獨立通用 Codex private plugin；不將 PA-ASES、Fabric、HGK、Hermes 或 PA-ASES 升級當 Runtime 依賴，支援非 PA-ASES 專案。
- REQ-CKRS-02 — 原生宿主及成熟工具復用：Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N2/N3/F0d/W01/W02〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 優先現有 Codex Runtime、上游 Skills/MCP/Plugins；能力先行，僅補必要接縫，不設第二通用 Runtime/scheduler/router/knowledge platform。
- REQ-CKRS-03 — 自然語言研究規劃：Domain: `research`；Outcome: O01,O04；來源：〔N2/F0a/F0c/F2 E-02〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 將研究目標轉為 scope、時間窗、預算、深度、問題拆分、輸出及完成條件；簡單任務不強制完整重型流程。
- REQ-CKRS-04 — 每次自動三類來源發現：Domain: `knowledge-retrieval`；Outcome: O02；來源：〔U1/N3/F2 F-01〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 在每次研究主動 discovery 並查詢適用且授權的 Knowledge、Memory、Web；每一 family 有可核狀態，不能要求每次重填所有 roots。
- REQ-CKRS-05 — Session 附件及上下文：Domain: `knowledge-retrieval`；Outcome: O02；來源：〔N3 L2662/U1〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 主動讀本 Session 宿主實際掛載且授權的附件及相關上下文；維持文件定位，不假裝存取其他 chats。
- REQ-CKRS-06 — 本地、專案與多使用者隔離：Domain: `knowledge-retrieval`；Outcome: O02,O07；來源：〔N3 L2662/U1/DEC04〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 搜尋使用者指定資料夾、目前授權 project、程式碼、文件、既有 Obsidian/Markdown；來源配置獨立於歷史 HGK roots。
- REQ-CKRS-07 — 既有 KB／MCP／服務：Domain: `knowledge-retrieval`；Outcome: O02,O07；來源：〔N3 L2662/W08/W11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 優先現有知識庫原生搜尋／Connector/MCP/API，支援使用者各自的 source config、dataset/collection/ACL；不要求遷移到 CKRS Vault。
- REQ-CKRS-08 — 文件理解與定位：Domain: `knowledge-retrieval`；Outcome: O02；來源：〔N3/W07/F3 CAP28〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 直接復用 Docling 或已存在適合解析器處理 PDF/Office/Markdown、掃描／表格等；保留原件、頁碼/結構及衍生對應。
- REQ-CKRS-09 — 混合檢索與進階 RAG：Domain: `knowledge-retrieval`；Outcome: O02,O03；來源：〔N3/W06/W08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 支援原生精確搜尋、QMD/既有工具語義及混合檢索與排序；大型多格式持久知識使用現有 RAG 或 RAGFlow，與原文一致。
- REQ-CKRS-10 — 公開網路檢索、時效及安全：Domain: `knowledge-retrieval`；Outcome: O02,O04；來源：〔U1/N2/N3/W09/W11/W13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 主動使用已准公開網路來源，核發布與事件日期、版本及第一手原文；U1 GET-only、無 credential、30s、256KB、roots 與 redirect 限制維持，變更需 CR05。
- REQ-CKRS-11 — 來源紀錄、獨立性與重複：Domain: `evidence-verification`；Outcome: O01,O02；來源：〔U1/F2 F-17/F-19/W03〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 保存每個使用來源的 origin_key、定位、日期、版本/摘要及必要 hash，辨識相同來源／鏡像／衍生索引，截斷不得支持完整否定。
- REQ-CKRS-12 — 重大主張核證：Domain: `evidence-verification`；Outcome: O01,O04；來源：〔N6/U1/F1 trisource L80–110/W03〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 對重大主張綁定可讀原文及實際支持關係，兩獨立支持來源才能 VERIFIED；不足標 UNVERIFIED/INSUFFICIENT，矛盾標 CONFLICTED。
- REQ-CKRS-13 — 反證、矛盾與實驗：Domain: `evidence-verification`；Outcome: O01,O03；來源：〔U2/F2 E-08/F1 trisource L117–138〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 對重大主張查 counterevidence/alternative；適用假設使用可逆診斷或科學實驗，未跑 NOT_RUN，保留異議不得投票消除。
- REQ-CKRS-14 — 真來源覆蓋及降級：Domain: `evidence-verification`；Outcome: O01,O02；來源：〔U1/F2 F-06/F-11–13/DEC05〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 區分 HIT/NO_MATCH/UNAVAILABLE/NOT_CONFIGURED/ACCESS_DENIED/ERROR/PARTIAL/SKIPPED/NOT_APPLICABLE/NOT_RUN；研究級 COMPLETE/LIMITED/BLOCKED 不混用。
- REQ-CKRS-15 — 多代理及單一 Writer：Domain: `research`；Outcome: O03,O07；來源：〔U2/F0c/W05〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 預設多子代理，簡單可單線；Native 分來源／假設／獨立實驗，預算有界、互斥候選輸出、無 canonical 並行寫及多數決。
- REQ-CKRS-16 — RLM／程序化大上下文：Domain: `research`；Outcome: O03；來源：〔F0c L5/F0d/F3 CAP03/12/W14/CR08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 支援大量語料外部化、程序化選取、遞迴上下文研究及可定位合併；真 RLM 能力以具實際遞迴執行紀錄的成熟 provider 或等效原生實現達成，不預設 Prime。
- REQ-CKRS-17 — 長程、背景及恢復：Domain: `research`；Outcome: O03；來源：〔F0c/U2/F3 CAP05/44/45/G3/CR09〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 支援有界長程工作、真背景持續研究（宿主具能力時實際啟用）、原生 resume/checkpoint、取消、剩餘預算與 UNKNOWN 對帳。
- REQ-CKRS-18 — 通用與專業研究：Domain: `research`；Outcome: O01,O03；來源：〔N2/F0c/W04/W09/W10/W11/W13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 提供一般、深度、文獻、Repo、近期社群、科學／假設實驗等研究，合理選用 Hyperresearch、last30days、ARIS、Context7、Firecrawl 或等效既有能力。
- REQ-CKRS-19 — 工程全生命週期研究：Domain: `technical-investigation`；Outcome: O04；來源：〔N2 L1365/D2 §8〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 為 PA-ASES 及其他工程提供需求、領域、選型、架構、實作、流程、測試、交付、回復及 REVISE 的研究材料。
- REQ-CKRS-20 — Research → RCA：Domain: `technical-investigation`；Outcome: O04；來源：〔N2/N3/W12/G3〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 從真實錯誤/repro/version，查本地與外部資料、列假設、隔離鑑別、形成證據根因及修正/回歸建議；正式產品修補由合法工程主控。
- REQ-CKRS-21 — 研究成果與持久知識：Domain: `evidence-verification`；Outcome: O01,O05；來源：〔F0a/F0c/U1/F2 A-09/DEC09〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 輸出可追溯研究報告、知識 note、RCA、改善提案等適用成果；候選保存至授權 Vault/既有 store，後續主動查閱並重驗 freshness。
- REQ-CKRS-22 — 持續改善及自我精煉：Domain: `research`；Outcome: O05；來源：〔F0a/F0c/F3 CAP07/08/42/P08 §9〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 以真研究／執行軌跡分析、對照試驗及可追溯 Improvement Proposal 支援自學習、自進化、workflow/skill refinement；不自行提升候選權威。
- REQ-CKRS-23 — 資料及操作安全：Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N3/U1/U2/F2 D-15/F3 CAP34–37/W15〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 以真宿主 sandbox/ACL/read-only tool 限制來源、資料外送、命令、秘密、跨使用者；source-as-data，阻止 injection/SSRF/外部寫入；不能靠 prompt 宣安全。
- REQ-CKRS-24 — 資源、費用、部署和失敗控制：Domain: `plugin-delivery`；Outcome: O03,O06；來源：〔U1/U2/F3 CAP45/G3〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 在有效 budget、時限、並行額度、成本、平台能力內執行；新付費、認證、資料傳輸、服務部署需適用批准；同根因有界修補，局部 HOLD 不擴張。
- REQ-CKRS-25 — 共存、單一主流程及 Hook 隔離：Domain: `plugin-delivery`；Outcome: O07；來源：〔N3/D3 §3–5/W04/W05/W12〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 共用現有上游而非兩份同名主用；單一研究/RCA 工作單元一個 owner，Hyperresearch scoped Hook 不阻斷無關 PA-ASES Session。
- REQ-CKRS-26 — 官方私人封裝、版本及安裝：Domain: `plugin-delivery`；Outcome: O06；來源：〔N2/W01/G5/G7/P12〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 以單一官方 manifest、Marketplace、固定依賴、license/NOTICE 合法封裝，真裝載、啟用、正確版本、繁中自然入口。
- REQ-CKRS-27 — 回復、同件交付與變更：Domain: `plugin-delivery`；Outcome: O06；來源：〔G4/G5/P12/N6〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 保留上一合法 LKG、原始研究工件與配置、版本差量；變更重驗受影響需求、install readback、rollback/reinstall 及 same subject evidence。
- REQ-CKRS-28 — 候選與正式權威邊界：Domain: `plugin-delivery`；Outcome: O05,O06；來源：〔U2/N6/G4/G5/G6/P08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 保持研究候選、local test、私人候選安裝、正式 release 分離；無有效批准/同件驗收/必要獨立權面，不宣正式產品資格。
- REQ-CKRS-29 — 可比較研究品質與成本：Domain: `research`；Outcome: O01,O03,O05；來源：〔N2/F0d/W03/D1 §12/15〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS SHALL 以固定需求、來源與 oracle 的代表性研究集，評估來源核真、重大 claim coverage、知識廣度/深度、反證、錯誤自信、耗時/成本及人工介入。
- REQ-CKRS-30 — 藍圖、唯一規格與工程可施工：Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N4/N6/G1/G2/P12〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS 工程 SHALL 以實際來源、OpenSpec、四 PACK 投影、合法 DAG 及 PA-ASES native compiler；同件、無未定義 Task、無佔位、缺件 fail closed。
- REQ-CKRS-31 — 真實產品驗收及施工接縫：Domain: `plugin-delivery`；Outcome: O06；來源：〔N6/G3/G4/G5/P12〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS 工程 SHALL 使用 Native Codex/PA-ASES FDE 的真實實作及原生測試，project-specific task registry 按需，不把 APPLIED、格式通過或 readme 當成產品成功。
- REQ-CKRS-32 — Dogfood、產品改善與 PA-ASES 自舉分離：Domain: `technical-investigation`；Outcome: O04,O05,O07；來源：〔N1/N3/P08 §9/G3–G6〕；法位：CANDIDATE（繼承明示要求者見 DEC）。 CKRS 工程 SHALL 使用現版 PA-ASES 觀察實際 Dogfood；真缺陷才另立 PA-ASES vN→vN+1 改善，CKRS 不依賴升級完工；有意義效益分離歸因。

## 領域概念

- **Research Brief**：問題、範圍、授權、資源、成果；舊 ResearchRequest／WorkOrder 意圖；不自建 WorkOrder
- **Knowledge Source**：授權來源；舊 Knowledge Root、SharedSpine、固定來源 ID 改用通用定位
- **Source Discovery / Federated Retrieval**：發現及跨來源檢索，不要求資料搬遷，不等同建立新 RAG
- **Research Memory**：可實際讀回的歷史研究、筆記、已授權 Memory Store；非模型自稱記得
- **Evidence / Claim / Counterevidence**：可定位來源、重大主張、反證；Evidence Matrix 取代歷史多帳本的最小共通投影
- **Research Report / Knowledge Note / Improvement Proposal**：舊 CandidateResearch/CandidateKnowledge/ProposedEvolution 語義映射；皆候選，不自行成 authority
- **Technical Investigation / RCA**：調查及可驗證根因；不是搜到相似 Issue 就證明因果
- **Composable Research Stack**：現有工具及工作流能力組合；Router 是能力選擇而不是產品全貌
- **Native Subagents / Research Workflow**：舊 Swarm／Lane／R0–R8 的能力目標，不繼承固定生命周期與 dispatcher
- **Scope / Effect / Subject**：授權來源與操作範圍／真實副作用／本次產品版本及內容 digest
- **Gate / Check / Test**：Gate 是最小判定，Check 是真實報告者，Test 是用例；不以名稱冒充權威
