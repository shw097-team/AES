# AIKD 45 REQ / 32 drift disposition (candidate reference; provenance: AES-CKRS blueprint appendix D/E)

> 本檔自《AES-CKRS_升級藍圖》附錄 D/E 擷取，作 AIKD candidate reference 的 disposition 對照；歷史狀態僅 provenance。R2-P8 已提供 `aikd-preview` / `aikd-evaluate` / `aikd-replacement-check` 的 bounded 結構契約 runtime（見 `AIKD.md`、`AIKD-RUNTIME.md`）；歷史獨立 NRTV 驗證、正式 qualification 與 replacement 核准仍 NOT_RUN／需另案，不得把本表或本地 runtime `PARTIAL_PREVIEW` 當成 PASS_TESTED 或 replacement 證明。

## 附錄 D｜45 項 AIKD 歷史需求逐項定位與設計處置

K2::02_AIKD_需求基線與驗收矩陣.md，原研究候選而非全部已核准。每列源狀態僅歷史，當前實作 NOT_RUN。
| ID | 原定位 | 主題與原報告判準（原附件） | 本藍圖處置（未實測） |
|---|---|---|---|
| REQ-001 | L10 | 使命；對全部來源資料做最高覆蓋度的工程性全量分析、清洗、整合、提取，形成可獨立閱讀的專業技術文檔體系。；來源清單、章節正文、無孤兒來源；抽查可回答來源設計問題。；方向已落地；內容覆蓋待真 corpus 驗證。 | §5.4/T13：來源 disposition 與可讀正文 |
| REQ-002 | L11 | 定位；必須是萬用/泛用型，能處理任意專業領域，不固定套用 AIKD/KD/Skill/Prompt 架構。；非 AIKD 領域 smoke test 不得注入 AIKD 專有詞。；已寫入 instructions；缺跨領域實測。 | §5.4/T12：非 AIKD domain smoke |
| REQ-003 | L12 | 優先級；內容覆蓋優先，治理/審計/包裝只是護欄，不得反壓正文。；正文:治理約 8:2 或 7:3；治理只出現在 sidecar/audit mode。；規則已落地；v3 仍重度依賴 sidecar。 | §5.4/T13：body-first |
| REQ-004 | L13 | 來源；字幕/電子書/逐字稿/OCR/PDF 等髒來源，必須先 sanitation 與 parse_status 標記。；parsed.md/chunks.jsonl/meta.json/repair_log/parse_status；parse_partial 不得 final。；規則已保留；v3 無獨立 sanitation 實作證據。 | §5.3/T11：parse status/sanitation |
| REQ-005 | L14 | 抽取；抽出術語、概念、方法、案例、流程、例外、衝突、需求、章節候選、驗收條件等語意單元。；semantic item 表；每項有 source locator 與 disposition。；Source Capsule 有 schema；內容仍偏模板。 | §5.4/T13：semantic obligations |
| REQ-006 | L15 | 架構；建立核心貫穿主軸、樹狀延伸主題、系統性閉環的專業技術架構。；AAA 主軸、DDD 重要主題、EEE 一級章節；章節樹可追溯。；方法已定義；未見完整 corpus 實例。 | §5.4/T12：AAA/D/EEE tree |
| REQ-007 | L16 | 文檔家族；DOC-01~DOC-AA 動態規劃；AA 由總藍圖後用戶確認，不固定冊數。；每冊有 owner_scope/non_owner_scope/route-out；AA 經用戶確認。；已寫入；v3 用 DOC-FF 示例，需避免污染。 | §5.4/T12：動態 AA、Owner pending |
| REQ-008 | L17 | 命名；AAA/BBB/CCC/DDD/EEE 命名層；EEE 是一級章節保護條件。；命名表與舊名 alias；EEE 不被降級或壓平。；v2.0 藍圖曾刪除；v3 未完整繼承。 | §5.4/T12：原名與別名 |
| REQ-009 | L18 | 防壓平；重要主題與一級章節不得被合併、降級、壓平成附屬項。；EEE body gate；每個 EEE 有定義/機制/流程/案例/風險。；規則已定義；未見 corpus 驗證。 | §5.4/T12：EEE body gate |
| REQ-010 | L19 | 術語治理；先術語考古、命名動機裁決、術語凍結，再做架構整合。；DOC-00 先於總藍圖；高風險詞先攔截。；v2.0 藍圖曾刪除；v3 未見 DOC-00 實體。 | §5.4/T12：DOC-00 first |
| REQ-011 | L20 | 雙層語義；每個高風險詞需有 original_design_motivation、source_semantic_axis、engineering_projection、anti_flattening_rule 與 non-definition。；DOC-00 四欄齊全；抽查可說出來源原義與工程投影。；方法已定義；未見完整詞表。 | §5.4/T12：dual semantics |
| REQ-012 | L21 | 校正；風險觸發的校正問答，最多 10 題；命中術語爆炸/版本/映射/衝突/AAA/DDD/EEE 無法裁決時必須問。；問題≤10；回答後建立專案內裁決口徑；外部可行性另標 TT。；已寫入；未見實際執行記錄。 | §5.4/CR-03：校正衝突不問本輪 |
| REQ-013 | L22 | 案例；問題案例只作 regression/failure-mode library，不得把案例詞彙硬套新領域。；案例庫有 failure_mode/expected_signal；新領域 smoke test 不注入案例詞。；規則已落地；案例仍集中在 Kagura。 | §5.4/T12：案例庫不污染 |
| REQ-014 | L23 | 產線；S1~S7 任務鏈；以章節/模組/DDD 群為批次，先正文、再修補、最後證據/打包。；每 stage 有 input/output/body/evidence/package/failure/TT 契約。；S1~S7 已定義；Batch 只有零散提及。 | §5.4/T13：S1–7 版本映射 |
| REQ-015 | L24 | 正文先行；正文未閉合不得做 evidence PASS、masterbook PASS 或 replacement claim。；Body Closure gate；sidecar 不得替代正文。；規則已落地；v3 仍以 KP/Builder patch 為主。 | §5.4/T13：body closure |
| REQ-016 | L25 | 替代級；每個 adopted source cluster 需 Source Capsule + 可讀正文；PASS_REPLACEMENT 需 closed-book 可答。；No Return-to-Vol ≥90%；無 capsule/prose 不得 PASS。；方法已定義；v3 56 capsule 多為模板，NRTV 未執行。 | §5.4/T14/CR-11：NRTV |
| REQ-017 | L26 | 章節模板；章節採 12-slot body template。；12 槽齊全；缺槽需寫「來源中未提及」或 TT。；已寫入 KP-06/KP-13；未見完整章節樣本。 | §5.4/T13：12 slots |
| REQ-018 | L27 | 動態派生；DDD/EEE 數量由 corpus 推導，不硬編；示例數字標 EXAMPLE_ONLY。；每個 DDD/EEE 有推導依據；不得沿用上一個專案數字。；已寫入；v3 仍用 DDD-01~N/EEE-00~M 示例。 | §5.4/T12：corpus dynamic |
| REQ-019 | L28 | 覆蓋審查；審查總藍圖、各冊藍圖、vol corpus、DDD、EEE 是否全量落地；輸出 coverage/missing/conflict/patch。；三層 coverage board；不得只宣告 PASS。；規則已定義；198/198 全 PASS 顯示執行不足。 | §5.4/T13：三板 |
| REQ-020 | L29 | 獨立驗收；PASS_REPLACEMENT 需獨立 evaluator，不得由產出者自評。；獨立 NRTV 報告；source-comeback rate 可重放。；TT-NRTV-INDEPENDENT-001 OPEN。 | §5.4/T14：independent |
| REQ-021 | L30 | 狀態；狀態分級：PASS_REPLACEMENT/PASS_BODY_PARTIAL/PASS_STRUCTURE_ONLY/PASS_EVIDENCE_ONLY/FAIL_REPLACEMENT/TEMP_CLOSED_WITH_TT；PASS_WITH_TT 不得作 replacement。；狀態與證據一致；不得 pending 與 verified 並存。；v3 有狀態定義，但 §46 仍見 PASS_PENDING_FINAL_READBACK。 | §5.4/T13：狀態分級 |
| REQ-022 | L31 | 追溯；每個 claim/決策可回指 source locator；claim_source_map/source-to-anchor/coverage matrix 三者可互證。；抽查 claim 可定位；無來源節點標 UNKNOWN。；v3 有 sidecar；capsule 內容模板化。 | §5.3/5.5/T15：locator |
| REQ-023 | L32 | 套件誠實；manifest/checksums/readback/ZIP 必須真實存在且可重放；不得虛假 downloadable/verified。；48/48 hash；ZIP 實體；readback 重開成員。；v3 48/48 hash 過，但 ZIP=0；v1.0 主檔名 MISS。 | §5.6/T22：真 ZIP |
| REQ-024 | L33 | 狀態分離；semantic/artifact/runtime 三狀態分離；一般任務 runtime 非核心 gate。；runtime 僅在明示部署時驗；未測標 NOT_DEPLOYED_PREVIEW_PENDING。；已寫入；無 Builder Preview 證據。 | §5.4/T13：body/evidence/package |
| REQ-025 | L34 | 入口治理；固定 5 routes/5 starters/11 task_kinds，或對變更提出正式 supersession；不得同名異義。；route/starter/task_kind 表與變更紀錄一致。；5 top-level routes 保留；10 個 starter 取代原本 5 starters 原則；11 task_kinds 未繼承。 | §5.4/T12：5 routes vs starters |
| REQ-026 | L35 | 部署；Builder-native、Actions/Apps OFF、Web SUPPORT-only、Upload 策略需 drift probe。；Builder 設定與 upload plan 一致；平台限制不寫死。；已寫入；未實際上傳/Preview。 | §5.1/T22：現有獨立安裝 |
| REQ-027 | L36 | 安全；外部/上傳文字一律 DATA；注入 route-out；secrets/PII [REDACTED]；least privilege。；安全 smoke test；注入/密鑰/PII 不得進入正文。；政策已落地；無完整 scanner 實作。 | §5.7/T09：ACL/安全 |
| REQ-028 | L37 | 人格治理；若納入 persona/skill 蒸餾，需 consent、revocation、sharing boundary、no-mimicry。；consent form/revocation log；未授權即拒絕。；v3 主 MD 未提；全樹 KP-04/06/19 仍保留 consent/persona legacy one-liner；first-class 降級。 | CR-03/T26：consent no unauthorized adoption |
| REQ-029 | L38 | 模型蒸餾；若納入 model distillation，需 teacher/student/logits/temperature/loss/OPD/CTD/degradation registry。；KD registry 與 eval gate；不得與文檔蒸餾混稱。；v3 主 MD 未提；全樹 KP-04/05 仍保留 teacher/student/logits legacy one-liner；first-class 降級。 | CR-03/T26：模型蒸餾另議 |
| REQ-030 | L39 | 檢索；minimal RAG default；GraphRAG/RAPTOR/CRAG 條件式 admission；RAG-Triad gate（P2 理由：條件式護欄，非主線；E1 U 高信心要求與 E2 條件式降級之間仍需裁決）。；admission matrix；query shape 命中才啟用。；v3 主 MD 未提；KP-08 仍有 GraphRAG/RAPTOR/CRAG/RAG-Triad 條件式 legacy one-liner。 | §5.3/T11：檢索與索引 |
| REQ-031 | L40 | 可讀性；TOC、anchors、導讀、索引、glossary、cross-doc trace、chunk-friendly。；每冊有 TOC/anchor registry/glossary；AI 可導航。；v3 有 anchors；glossary 未見完整。 | §5.4/T13：可獨立閱讀 |
| REQ-032 | L41 | 深審查；全量掃描/覆蓋/偏離原意/交叉比對時，跑 Audit SOP 1–7 並逐步輸出。；SOP 1–7 ledger；不得只宣告已審查。；v3 有 audit_sop_trace；深度待抽查。 | §5.5/T15：deep review |
| REQ-033 | L42 | 人工抽核；高風險章節需 ≥20% 人工 domain spotcheck。；抽核記錄與差異修補。；TT-HUMAN-SPOTCHECK-001 OPEN。 | §5.4/T14/CR-03：人類抽核候選 |
| REQ-034 | L43 | 版本治理；版本號、檔名、supersedes、狀態、權威層級必須一致；不得同名異義或缺失父檔。；版本表與 supersedes 鏈完整；缺失來源列 TT。；v2.0/v3.0 多義；v3 父檔/SSOT/audit 缺失。 | §3.1/T08：版本不同 artifact |
| REQ-035 | L44 | 交付；交付 MD、KP、Builder fields、manifest、checksums、readback、ZIP（若宣稱）。；每個 artifact 有 path/bytes/hash；ZIP 不含自身。；v3 49 檔 manifest；ZIP 缺。 | §5.4/T22：交付包 |
| REQ-036 | L45 | 驗收；不得 overclaim；所有 OPEN TT 必須可見，PASS 不得與 OPEN TT 矛盾。；acceptance matrix 有 FAIL/TT 列；狀態與 TT 一致。；198/198 PASS + 2 OPEN TT；矛盾。 | §6.2/T13-T14：驗收 |
| REQ-037 | L46 | 讀取全量；每個上傳檔案都要有讀取紀錄、章節/行號覆蓋與未讀原因；不得只說「已全量讀取」。；per-file read log；未讀檔列 TT；不得用 row count 代替。；v3 source_inventory 55 筆 READ_LOCAL 中 46 筆不存在；讀取全量未被證明。 | §2/CR-01：全來源逐義未證 |
| REQ-038 | L47 | 100% 確定；用戶回答校正問答後，專案內術語/內容/項目要達到 100% 裁決；外部可行性另標 TT。；DOC-00 裁決紀錄；每個高風險詞有 final_adjudication；外部不確定另列。；v3 無 DOC-00 實體；助手曾把 100% 縮成「本專案內部」。 | §5.4/CR-03：內部裁決非外部真理 |
| REQ-039 | L48 | 3–10 問；遇到不確定、模糊、疑似衝突時，視情況提出 3~10 個問題；不是固定十問。；問題數 3–10；問題命中裁決核心；回答後建立口徑。；用戶原話 3~10；助手版「風險觸發、最多 10 題」是 A 的替代方案。 | §5.4/CR-03：歷史問數，本輪不問 |
| REQ-040 | L49 | 外部查核；以 2026-04 後外部資料做交叉比對、勘誤；外部只作 SUPPORT。；external register 有日期、來源、conflict、next_probe。；v3 有 external register，但日期格式與單源問題仍存。 | §4/CR-09：雙源不足明標 |
| REQ-041 | L50 | 工程鑑定；交付要包含專業工程鑑定、評估、規劃、補充、勘誤，不是只給方案。；報告含 finding、證據、修補、殘餘風險。；本研究即以此格式交付。 | §4/5.5/T20：工程 test |
| REQ-042 | L51 | 方法層評估；評估 DOC-01~06 能否支撐文檔編譯；7 份模板是否整合進同一個 GPT。；方法層 adoption/route-out 表；模板整合方案。；E2 已做，但 E1 章節未完整納入。 | §4/6.2/T20：方法評估 |
| REQ-043 | L52 | 術語權威；助手不得自行凍結 Phoetrix/TRICAP/Power/語意膜等術語；用戶只授權「先做 DOC-00」時，裁決需逐詞確認或標 DRAFT。；DOC-00 每詞有 user_adjudication；未確認標 DRAFT。；助手曾自行列棄用/降格，超出授權。 | §5.4/T12：術語權威 |
| REQ-044 | L53 | 命名分層；方法層 DOC-01~06 與產物層 DOC-01~AA 必須分層命名（METHOD_DOC / ARTIFACT_DOC）或用 alias。；命名表；路由/覆蓋/Builder 引用不混淆。；E2 曾提 METHOD_DOC/ARTIFACT_DOC；v3 未完整繼承。 | §5.4/T12：命名層與映射 |
| REQ-045 | L54 | 入口變更；任何 route/starter/task_kind 變更都要有 supersession；10 個 starter 不是 10 個 top-level route。；route/starter 表；top-level 5 routes 不變。；v3 10 個 ROUTE-* 是 starter/stage，不是 10 個 top-level routes；但文件未說清。 | §5.4/T12/CR-03：入口不得暗改 |

## 附錄 E｜32 項歷史漂移逐項定位與設計處置

K2::04_AIKD_代際演變與語意飄移審查.md，原研究候選而非全部已核准。每列源狀態僅歷史，當前實作 NOT_RUN。
| ID | 原定位 | 主題與原報告判準（原附件） | 本藍圖處置（未實測） |
|---|---|---|---|
| D-01 | L10 | 產品類別；Knowledge Distillation（模型+人格/skill 雙軌，first-class）；Source-to-Prose 主線；模型/人格/RAG 降為 KP legacy one-liner；v3 主 MD 對模型蒸餾/人格/同意/台股 0 命中；全樹 teacher 4、logit 2、persona 20+、consent 28+、GraphRAG/RAPTOR/CRAG 各 2；UNAUTHORIZED_DEMOTION | CR-03 保留 KD/persona 原意、另 CR |
| D-02 | L11 | 成功定義；可審計、可追溯、可封裝；來源覆蓋 → 正文替代（closed-book）；R1/R2 被判定骨架+審計；NRTV 成為 replacement gate；NECESSARY_EVOLUTION | §5.4 採 body coverage+NRTV 而非只審計 |
| D-03 | L12 | 全量定義；語意內容全量覆蓋；用可計數工件替代語意覆蓋（跨代模式）；E2 21890 rows（0505）與 E4 198/198、56/56（v3）是不同代、不同機制，不能混成同一事件；QUANTIFICATION_PATTERN | §3 R2 數量不等語義 |
| D-03a | L13 | E2 量化；語意採納；21890 semantic rows / 553 ledger rows；P1 clause board 每份只套 5 個固定 clause；row count 不是語意覆蓋；P1 clause 首條指向 header；QUANTIFICATION_DRIFT | §3 R2 E2 不據計數 |
| D-03b | L14 | E4 量化；語意採納；198/198 requirement PASS_PATCHED；56/56 capsule PASS；capsule 只有 10 種 definition/mechanism；198/198 與 2 個 OPEN TT 矛盾；QUANTIFICATION_DRIFT | §3 R2 E4 2 OPEN TT 阻 replacement |
| D-04 | L15 | 治理比重；success 主體之一；護欄/sidecar；正文:治理 8:2/7:3；治理不得反壓正文；NECESSARY_CORRECTION | §5.4 body-first |
| D-05 | L16 | 高維；量子啟發式語義狀態/觀察坍塌的中性命名；多維治理框架；助手承認超譯；應保留 original_design_motivation；CORRECTED_BUT_NOT_INSTITUTIONALIZED | §5.4 DOC-00 高維原義 |
| D-06 | L17 | 演化；系統軟體史+生物生命史雙重映射；版本迭代/lifecycle；助手承認不完整；需 dual-lineage definition；CORRECTED_BUT_NOT_INSTITUTIONALIZED | §5.4 DOC-00 雙系譜 |
| D-07 | L18 | 5 routes；DESIGN/IMPORT/SEARCH_ONLY/EVAL/DRIFT_PROBE；5 top-level routes 保留；10 個 ROUTE-* 是 starter/stage，不是 10 個 route；入口語意混淆；KP-01 仍說 5 routes；10 starter 被誤讀成 10 route；LABEL_CONFUSION | §5.4 5 route vs starters |
| D-08 | L19 | S1~S7；S5 章節、S6 單冊、S7 合冊；S5 DOC 正文、S6 masterbook、S7 evidence/ZIP；階段語意改變；舊進度不可直接沿用；SEMANTIC_SHIFT | §5.4 stage migration |
| D-09 | L20 | v2.0/v3.0；單一版本；多義標籤：SSOT v2.0=05.05_r2；AIKD v2.0=05.16；v3.0=KP包/缺失SSOT R3；同一版本號指多個世代；VERSION_LABEL_COLLISION | §3.1 version+hash |
| D-10 | L21 | TT/TEMP_CLOSED；未完成、待處理；可接受的條件通過/quarantine；TEMP_CLOSED_WITH_TT/QUARANTINE 常被讀成 PASS；STATUS_SLIDE | §5.4 status split |
| D-11 | L22 | NORMATIVE；用戶原話/外部權威；助手藍圖也自稱 P1/P2 NORMATIVE；權威層級膨脹；U/A 混用；AUTHORITY_INFLATION | §3.1 authority |
| D-12 | L23 | AIKD 範圍；AIKD 主題（模型/人格蒸餾）；通用專業文檔編譯器；萬用化是使用者要求，但品牌仍叫 AIKD；SCOPE_REPOSITION | §5.1 source-to-prose candidate；CR-03 |
| D-13 | L24 | Evidence 順序；evidence-first；body-first/evidence-after-body；修正正確；但舊 acceptance 未遷移；NECESSARY_CORRECTION | §5.4 body first |
| D-14 | L25 | 套件；manifest/checksums/readback 真實；自我宣告/ZIP 缺失/主檔改名；v3 48/48 hash 過，但 ZIP=0；v1.0 主檔名 MISS；HONESTY_GAP | §2 G8/CR-02 真工件 |
| D-15 | L26 | KP；kp_01~20 owner modules；20 KP + KP-21+；KP-11~KP-18 relation_to_legacy 編號後移；KP-15 承載 S5 章節規則；KP-11~18 的 legacy 對位呈 SHIFT；KP-19 是 legacy KP-19+KP-20 的刻意 MERGE，不是錯位；MAPPING_DRIFT | §5.4 KP 內容/模板分離 |
| D-16 | L27 | 案例；Kagura/高維/演化案例；AIKD 通用需求；案例詞彙曾污染通用欄位；后要求抽象；CASE_LEAKAGE | §5.4 regression not domain |
| D-17 | L28 | RAG；GraphRAG/RAPTOR/CRAG 要求 + RAG-Triad；KP-08 legacy one-liner；非 first-class；v3 主 MD 0 命中；KP-08 仍有條件式 admission 一行；GraphRAG/RAPTOR/CRAG 各 2；CAPABILITY_DEMOTION | §4 existing QMD，RAG candidate CR |
| D-18 | L29 | 人格治理；consent/revocation/no-mimicry；KP-06/18/19 legacy one-liner；非 first-class；v3 主 MD 人格/同意 0 命中；全樹 persona 20+、consent 28+；GOVERNANCE_DEMOTION | CR-03 consent no deletion |
| D-19 | L30 | Runtime；Builder-native 部署/readback 是交付語境；runtime 非核心；只作條件式；修正合理；但 Builder Preview 從未執行；BOUNDARY_CLARIFICATION | §5.1 native no scheduler |
| D-20 | L31 | Upload；10 檔保守包 → 18 檔 → 20 檔；20 KP baseline；容量假設變了，風險評估未同步；CAPACITY_DRIFT | §2 actual bytes＋scope；CR-01 |
| D-21 | L32 | 100% 確定；用戶要求回答 10 問後 100% 確定所有術語/內容；助手縮成「本專案內部 100%」；外部可行性另標 TT；語意縮窄；SEMANTIC_NARROWING | §5.4 internal only |
| D-22 | L33 | DOC-AA；用戶指定 DOC-AA；助手改成 DOC-FF；未經授權改 token；TOKEN_DRIFT | §5.4 dynamic AA pending |
| D-23 | L34 | 5 starters；固定 5 個；10 個 ROUTE-* starters；與固定 5 個原則衝突；EXPANSION | §5.4 starters not routes |
| D-24 | L35 | 正文:治理；8:2 或 7:3；不固定；70~85% 正文；助手把近似比例改成區間；需用戶確認；RATIO_REINTERPRETATION | §5.4 8:2/7:3 historical direction |
| D-25 | L36 | DOC-06；正向樣本；failure regression case；助手先誤判後撤回；需保留為 regression；CORRECTED | §5.4 version-specific document ID；CR-16 |
| D-26 | L37 | 非目標強度；不是只做模型蒸餾/只做人格（兩種『只做』都淘汰）；報告初稿曾寫成『不是做模型蒸餾』；把『只做』的禁項過度修正為『不要做』；已改回；SELF_CORRECTION | §3.1 原義保留，非目標變更 CR-03 |
| D-27 | L38 | 10 starters；固定 5 個 starters；10 個 ROUTE-* starters/stage；10 個是 starter/stage，不是 10 個 top-level routes；KP-01 仍說 5 routes；文件未說清；LABEL_CONFUSION | §5.4 10 starters not routes |
| D-28 | L39 | 章節模板；E2 15 欄（12 正文 + 3 gate）；E4 12-slot（後 3 欄外移）；v2.0 15 欄 → v3 12 欄；Source Capsule landing/Body Closure/Replacement seeds 外移到 KP-04/06/15；RELOCATION | §5.4 12 slots and origin |
| D-29 | L40 | L0~L7；E1 P2 NORMATIVE 骨架；v3 未繼承；不是 P0 使命被刪；是 P2 骨架未落地；P2_SKELETON_DROPPED | §5.4 version-layer map CR-16 |
| D-30 | L41 | SSOT v1.0；E1 末期基線；E1 抽取未納入 17 檔包；SSOT v1.0 的 consent/authority/package 由 E4 交叉讀取，不是 E1 原子抽取；SCOPE_BOUNDARY | §3.1 original version authority; CR-02 |
