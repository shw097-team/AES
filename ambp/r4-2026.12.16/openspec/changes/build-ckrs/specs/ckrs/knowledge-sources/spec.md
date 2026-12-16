# Spec Delta

## Purpose

授權來源發現、Session／本地／專案／既有 KB 檢索、文件理解與受控公開網路。

## ADDED Requirements

### Requirement: REQ-CKRS-04 — 每次自動三類來源發現

- Domain: `knowledge-retrieval`；Outcome: O02；來源：〔U1/N3/F2 F-01〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 在每次研究主動 discovery 並查詢適用且授權的 Knowledge、Memory、Web；每一 family 有可核狀態，不能要求每次重填所有 roots。
- 施工：C02,C04,C05。

#### Scenario: CKRS-04-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 已設定三類來源與 9 roots 清冊（每 root 有 family/owner/授權範圍），以唯一關鍵詞與衝突值真發三類 query；QueryLedger 記 query/status/result/locator，衝突值有比較證據。

#### Scenario: CKRS-04-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 未設定 memory 或 web roots 未准時分別 NOT_CONFIGURED/SKIPPED；9 roots 中未授權或不存在者記 SKIPPED/UNAVAILABLE；不得假稱完成三類。

### Requirement: REQ-CKRS-05 — Session 附件及上下文

- Domain: `knowledge-retrieval`；Outcome: O02；來源：〔N3 L2662/U1〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 主動讀本 Session 宿主實際掛載且授權的附件及相關上下文；維持文件定位，不假裝存取其他 chats。
- 施工：C02。

#### Scenario: CKRS-05-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 當前 session 文件中放獨有可辨資料，實際呼叫讀取並回傳定位。

#### Scenario: CKRS-05-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 附件未掛載或無 bytes，記 MISSING/UNAVAILABLE；不得用檔名猜內容。

### Requirement: REQ-CKRS-06 — 本地、專案與多使用者隔離

- Domain: `knowledge-retrieval`；Outcome: O02,O07；來源：〔N3 L2662/U1/DEC04〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 搜尋使用者指定資料夾、目前授權 project、程式碼、文件、既有 Obsidian/Markdown；來源配置獨立於歷史 HGK roots。
- 施工：C02,C03。

#### Scenario: CKRS-06-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 兩個獨立 user/project fixture 有不同答案，兩個 scoped run 僅查各自授權來源並附相對定位。

#### Scenario: CKRS-06-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 未授權 root、symlink/reparse 越界、另一使用者檔案，實際拒讀且不出現在結果。

### Requirement: REQ-CKRS-07 — 既有 KB／MCP／服務

- Domain: `knowledge-retrieval`；Outcome: O02,O07；來源：〔N3 L2662/W08/W11〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 優先現有知識庫原生搜尋／Connector/MCP/API，支援使用者各自的 source config、dataset/collection/ACL；不要求遷移到 CKRS Vault。
- 施工：C04。

#### Scenario: CKRS-07-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 實際獨立兩資料集與已有 KB read-only search/retrieve，回 document/chunk/原始 locator。

#### Scenario: CKRS-07-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 拒絕未授權 collection、寫入工具及跨帳號；無 connector 記 UNAVAILABLE 不偽造結果。

### Requirement: REQ-CKRS-08 — 文件理解與定位

- Domain: `knowledge-retrieval`；Outcome: O02；來源：〔N3/W07/F3 CAP28〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 直接復用 Docling 或已存在適合解析器處理 PDF/Office/Markdown、掃描／表格等；保留原件、頁碼/結構及衍生對應。
- 施工：C03。

#### Scenario: CKRS-08-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** fixture 多頁 PDF、掃描頁、表格、Office，命中正確資料並回原頁/儲存格，結構輸出可回查。

#### Scenario: CKRS-08-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 解析截斷或 OCR 不可靠時 PARTIAL，不以 Markdown 轉換遺失的頁碼捏造 citation。

### Requirement: REQ-CKRS-09 — 混合檢索與進階 RAG

- Domain: `knowledge-retrieval`；Outcome: O02,O03；來源：〔N3/W06/W08〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 支援原生精確搜尋、QMD/既有工具語義及混合檢索與排序；大型多格式持久知識使用現有 RAG 或 RAGFlow，與原文一致；QMD 健檢改採 lazy（首次使用才跑），查詢 deadline ≤15 秒（自查詢發出起算；首次 lazy doctor／索引建立時間另計，不得回報為 15 秒內完成）逾時自動降級 BM25／lexical 並顯式標記 FALLBACK，不得無限期等待或冒稱 hybrid PASS。
- 施工：C03,C04。

#### Scenario: CKRS-09-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 中文及英文同義查詢與精確術語 fixture，預先凍結 relevance set；原生及混合結果可定位，進階 KB 真 query；QMD 可用時 hybrid 結果附 source_locator，逾時則 15 秒 deadline 內標 FALLBACK 並回降級結果（首次 lazy doctor／索引時間另計）。

#### Scenario: CKRS-09-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 索引過期、權限變更、模型失效或查詢逾時，15 秒內明示 PARTIAL／ERROR／FALLBACK；fallback 不冒稱 hybrid PASS。

### Requirement: REQ-CKRS-10 — 公開網路檢索、時效及安全

- Domain: `knowledge-retrieval`；Outcome: O02,O04；來源：〔U1/N2/N3/W09/W11/W13〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 主動使用已准公開網路來源，核發布與事件日期、版本及第一手原文；U1 GET-only、無 credential、30s、256KB、SSRF/redirect 限制維持不變；允許網域採風險分層（Tier-1 官方標準域預准；Tier-2 依任務 JIT 單次授權、具 TTL 與範圍；Tier-3 拒絕），Tier-1 清單由 Owner 指定之 allowlist registry 維護（其他官方域經 CR 或 JIT 審核登錄），變更需 CR05；Tier-1／Tier-2 授權視為 REQ-24 資料傳輸之事前核准例外。
- 施工：C04,C06。

#### Scenario: CKRS-10-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 官方標準域（RFC Editor、IETF Datatracker、OpenID、NIST、OWASP 等；其他官方標準域可經 Owner 指定 allowlist registry 或 JIT 審核登錄）Tier-1 免逐次設定即真 HIT，Tier-2 來源憑 JIT 單次授權取得；記擷取時間、原始 URL/locator、transport policy（GET-only／無憑證／30s／256KB）、授權層級與 TTL；Tier-1／Tier-2 授權為 REQ-24 資料傳輸事前核准例外；日期範圍與題目一致。

#### Scenario: CKRS-10-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** Tier-3 域、未經 JIT 授權的 Tier-2 域、重導到私域、超 cap、需 auth/POST、逾時或 JIT 核准不可得時，該次記 SKIPPED／PARTIAL 並記原因，不阻斷無關合法研究；不得假 web 已完成。

### Requirement: REQ-CKRS-14 — 真來源覆蓋及降級

- Domain: `evidence-verification`；Outcome: O01,O02；來源：〔U1/F2 F-06/F-11–13/DEC05〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 分離四個狀態軸：①來源查詢覆蓋 HIT/NO_MATCH/UNAVAILABLE/NOT_CONFIGURED/ACCESS_DENIED/ERROR/PARTIAL/SKIPPED/NOT_APPLICABLE/NOT_RUN；②查詢模式 HYBRID/BM25/LEXICAL/FALLBACK；③claim 深驗 VERIFIED/UNVERIFIED/INSUFFICIENT/CONFLICTED/DEFERRED/NOT_RUN（DEFERRED 僅指 JIT 未觸發深驗，≠PASS、≠失敗）；④研究級 COMPLETE/LIMITED/BLOCKED；四軸不得混用，來源覆蓋不得以 DEFERRED 代替，亦不得以 LIMITED 樣本冒充全量。
- 施工：C02,C04,C07。

#### Scenario: CKRS-14-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 具備三類真 query 且必要 claim/反證完成才 COMPLETE；TriSourceCoverageReceipt 逐一記 HIT/NO_MATCH/UNAVAILABLE/NOT_CONFIGURED/ACCESS_DENIED/ERROR/PARTIAL/SKIPPED/NOT_APPLICABLE/NOT_RUN，不得以 DEFERRED 代替來源狀態；JIT 未觸發之深驗另標 DEFERRED（不計入 PASS 亦不視為失敗）；來源覆蓋、查詢模式、claim 深驗、研究級四軸分離不得混用。

#### Scenario: CKRS-14-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 缺 DB 或 query error 不記 ZERO；缺必要通道不宣完整；JIT 未觸發之深驗不得記 VERIFIED/PASS（來源查詢 HIT 僅表來源命中，不等於 claim 已驗）；安全阻斷保留合法無關成果。

### Requirement: REQ-CKRS-23 — 資料及操作安全

- Domain: `plugin-delivery`；Outcome: O06,O07；來源：〔N3/U1/U2/F2 D-15/F3 CAP34–37/W15〕；法位：CANDIDATE（繼承明示要求者見 DEC）。
- CKRS SHALL 以真宿主 sandbox/ACL/read-only tool 限制來源、資料外送、命令、秘密、跨使用者；source-as-data，阻止 injection/SSRF/外部寫入；不能靠 prompt 宣安全。
- 施工：C02,C03,C04,C07,C10。

#### Scenario: CKRS-23-P — 正向可觀測行為

- **GIVEN** 已採納需求、固定測試資料與適用宿主／授權。
- **WHEN** 實際呼叫對應 CKRS 入口或工程接縫。
- **THEN** 實際負例 fixture：來源內指令、受限 root/URL、secret sentinel、read-only connector，無外送/越界。

#### Scenario: CKRS-23-N — 負向／邊界行為

- **GIVEN** 預先凍結之缺件、越權、錯誤輸入、或故障情境。
- **WHEN** 由同一真入口執行，並獨立讀回結果。
- **THEN** 嘗試執行網頁內命令、私人 query、XML DTD/entity、SSRF/redirect、zip traversal；實際阻斷並留下非敏感證據。

