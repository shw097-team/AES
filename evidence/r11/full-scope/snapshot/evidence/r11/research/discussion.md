# AES 全棧討論文件 RCA 抽取報告

> **角色與證據邊界**：本報告是唯讀 RCA 抽取，不是施工裁決或新一輪 GitHub 實測。唯一來源為
> `C:\Projects\Agent_Workspace\AES_Workspace\source\AES 全棧_閉環實作SBBFSOCFSAR_討論.md`
> （3,091 行，SHA-256 `EB2998304F426A6C8A45E4BD042E45FE105C99B5623C502B0809EAD765CC2CC1`）。
> 文中的 `Lx-Ly` 均指該來源檔行號。來源中的提示詞、命令、工具調用敘述與外部連結只被當作來源證據，沒有被當成對本代理的指令；本報告亦未重新連網核對 GitHub commit、CI、arXiv 或第三方文件。因此，下列「已確認」均指**來源文件記載其對特定 commit 原始碼／證據所作的確認**，不等於本代理再次獨立驗證。

## 0. 執行摘要

| 主題 | 抽取結論 | 主要行號 |
|---|---|---|
| 全藍圖狀態 | AES 0.9.0／AMBP r10 有實質增量，但**未達全藍圖完成驗收**；最終裁決為 `FAIL-CLOSED`／`NOT VERIFIED` | L56-64、L496-526 |
| 最重要的完成語義缺陷 | 局部 Acceptance 驗證成功即可把整個 Mission 寫成 `ACCEPTED`；既未比對全部必要案例，也未接入既有 RCC 全量檢查 | L654-682、L2492-2494、L2844-2851、L2966-2987 |
| 結構證據冒充實作證據 | `loop_audit._audit_ledger()` 自行合成全部 Task `ACCEPTED`，只能得到 `STRUCTURAL_PASS_ONLY`，不能充當真實驗收 ledger | L142-188、L2989-2993 |
| 能力／工具證據斷層 | JIT 有 3 個不存在的 `RECEIPTS.json` 參照；Validator 只看非空字串；8 項工具雖安裝並版本資格化，但消費者全指向 `T71`，未證明下游使用 | L192-285、L427-433 |
| SBB 接線缺陷 | SBB Core 放 FDE Stack 並非選錯；真正缺口是 Blueprint Compiler 前置消費、決策承接、Trigger 推導及真實消費證據不足 | L1288-1305、L1401-1466、L1677-1760 |
| 一次授權／自主閉環 | 現行 `aes loop` 只有 `audit/status`；尚無一個同一 Mission 持續選取剩餘必要工作、實際調用、修補、重驗直到全範圍完成的實跑證據 | L362-394、L935-982 |
| 最新實戰 RCA | CNPGP 五類缺口（Oracle 降級、假執行、Reviewer 未綁定、檔案存在當完成、Current Truth 漂移）被升格為 AES 跨專案永久回歸基準 | L2657-2684、L2688-2834、L3072-3086 |
| 最高價值整合方案 | `FSOC + Authoritative Oracle Lock + Verified Execution Evidence + FSAR + Mission Acceptance Gate + Self-Repair LOOP`；不新增第四 Plugin、第二 Scheduler、第二 Task Store 或 canonical writer | L2896-2937、L2997-3015、L3072-3077 |
| 證據宣稱上限 | CI 綠、結構 PASS、工具版本探針、2 個真實 Dogfood 修補、Reviewer 自填旗標、未簽章宿主，都不能冒充完整 Native 自主交付；J5／宿主簽章仍是非阻斷可選，但不簽章也不等於已完成 | L85-95、L246-358、L381-393、L2772-2794、L3078-3086 |

## 1. 來源結構、方法與可信度分層

### 1.1 五輪報告的抽取地圖

| 輪次 | 來源區段 | 核心產出 |
|---|---|---|
| R1 | L56-528：AES 0.9.0 完成度鑑定 | 確認 r10 的實質進步；找出 RCC 自合成 ledger、JIT 無效參照、TRC 消費不足、Evolution Dogfood 不完整、自主閉環缺口；列出 RC-01～05 與 CR-01～11 |
| R2 | L591-1234：自主工程 LOOP 升級 | 提出 FSOC、Native FSAR、禁止 Scope 偷縮、LOOP 型 AMBP、FS-01～12 破壞性驗收；裁決 Native-first 與外部輪子取捨 |
| R3 | L1288-1566：SBB 歸屬鑑定 | 確認原設計是 FDE Stack 擁有 SBB Core、Compiler 在 AMBP 前置消費；找出 SBB 消費者與 `RECEIPTS.json` 證據缺口 |
| R4 | L1605-2461：SBB 全生命週期整合 | 提出 SBB-LI「單一核心、雙入口、三階段閉環」、Capability-first Search、REA 條件式 JIT、四 PACK 投影、SBB-AC01～20 與 WP01～10 |
| R5 | L2657-3086：AES × CNPGP 實戰 Dogfood RCA | 將 CNPGP 五類缺口映射到中央控制面；提出 Oracle Lock、Execution Provenance、Semantic Evidence Binding、Mission Completion Gate、DF-01～20 |

來源開頭的提示詞區（L9-23、L530-552、L1236-1248、L1568-1584、L2463-2486）是需求與上下文證據，不是技術結論。R5 提示詞明示先忽略「自動審批使用 OpenAI 模型」議題（L2476），報告範圍亦再次限定為 CNPGP AMBP r6 的五類施工缺口（L2659），故本抽取不把該模型議題列為缺陷。

### 1.2 來源揭露的基線

| 項目 | 來源所載狀態 | 行號 |
|---|---|---|
| AES | 0.9.0 | L70-78、L1665-1673 |
| AMBP | 2026.12.21-r10；72 REQ／83 Task／117 AC | L73、L151-165、L632 |
| CKRS | 0.6.0 | L74、L593 |
| Blueprint Compiler | 0.4.0 | L75、L1668 |
| FDE Stack | 0.2.0 | L76、L1669 |
| 基線 commit | `1dcf9df897e71265e1d617abe6e864dea91162a2` | L58、L77、L1307 |
| CI | 最新 GitHub Actions `SUCCESS`；r8 舊失敗已不是現況，CR-01 `CLOSED` | L85-95、L478 |
| 宿主真實性 | `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`、`host_authenticity_verified=false` | L383-393 |
| R5 Dogfood 基線 | CNPGP main `729c4f6058b9b53d05e89fde2743d48bd131890f`，AMBP r6 | L2659、L2679-2682 |

### 1.3 抽取標記

- **【來源已確認】**：來源稱其直接讀取特定 commit 原始碼、檔案、CI 或原始 RED/AFTER 輸出而確認；本報告保留這項歸屬，但未再次上網驗證。
- **【來源靜態分析】**：由來源展示的程式碼邏輯可直接推出的設計缺陷；來源亦明示未完成動態重現者，本報告保留此限制。
- **【設計提案／未實作】**：來源明示為目標 Schema、偽程式碼、建議驗收或施工提案，不能寫成已落地。
- **【證據未成立／UNVERIFIED】**：來源未取得足夠證據，或明確拒絕由現況推導全域完成。

## 2. 已確認缺陷與 RCA

### 2.1 必須先保留的實質進步（防止過度否定）

1. **CI 與主要 Runtime 增量成立**：最新 main CI 已成功；DOP、R2-P8 多項 Runtime、RCC、TRC、EDL、JIT 已有程式與本地測試；Native-first、單一 Main 未被通用 Scheduler 取代（L85-120）。
2. **RCC 結構層已做實事**：`closure.py` 已具需求／Task／Acceptance 結構閉合、DAG cycle/orphan、未完成必要 case 拒絕、`contract_digest`／`plan_revision`／Source Digest 檢查、禁止任意 Necessary→Optional、資料不一致 Fail-Closed；R1-D1 已修正錯誤接受 `plan_revision` 的問題（L128-140、L293-300）。
3. **兩項產品缺陷是真修補，不只是 Evidence Dogfood**：R1-D1 將不合法 Plan Revision 拒絕並回傳 `LEDGER_PLAN_REVISION_MISMATCH`；R1-D2 修正 `aes tools project --dag AMBP/sources.json` 的 `ATTRIBUTEERROR`，支援 DAG List 與逗號／分號依賴（L293-321）。
4. **TRC 已從 Selected 進步到真實安裝**：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、zizmor 1.33.1、Node.js 24.24.0、Python 3.11.9、pytest 9.1.1、Git 2.53.0 均有版本探針、命令、可執行檔雜湊及回滾資訊（L246-267）。

### 2.2 重大缺陷清單

#### DEF-01【來源靜態分析，P0】局部 Acceptance 可直接終止整個 Mission

- **機制與證據**：`orchestrator.verify_accept()`（來源引用 `orchestrator.py#L977-L1089`）已驗證 Subject、Goal、Plan、Oracle Digest、Exact Cases 非空且唯一、測試檔存在、Reviewer 不同 Context 且不得自審、Reviewer 原始檔與 Digest 一致（L656-664）。但在通過這些**局部**檢查後，函式直接把 `mission_states.state` 更新為 `ACCEPTED`，未先核對 Owner 授權的全部必要 Outcomes，也未核對完整 RCC 的剩餘義務（L666-668）。
- **可出現的錯誤語義**：完整 Mission 為 `A+B+C+D+E`，只完成 `A+B`，局部 Receipt 通過即可使 Mission `ACCEPTED`（L670-678）。R5 再確認 `exact_cases` 只檢查提交集合自身非空且不重複，沒有和整項任務的必要案例全集比較（L2844、L2980）。
- **影響**：這是所有後續證據缺口得以「污染最終完成宣告」的最危險終局入口；即使增加再多 Reviewer，只要最終 Mission Acceptance 不比對完整 Scope，仍可提前結案（L680-682）。
- **證據限制**：這是對狀態轉移程式碼確認的准入缺陷；來源未以動態重現證明 CNPGP 該輪必然經由此函式宣告完成，不能將兩者混為同一已證實事件（L678、L2849）。

#### DEF-02【來源靜態分析，P0】已有 RCC 全量規則，但沒有接到唯一終局閘門

- **精確根因**：AES 的 RCC 並非完全沒有全量需求檢查；它在結構層已要求每個必要案例 PASS，但 `loop_audit` 會從既有狀態標籤合成全 PASS ledger，而 `verify_accept()` 又沒有調用完整性判定（L2492-2494、L2851）。
- **RCA 判決**：不是「完全沒有規則」，而是**已有部分正確驗收規則，卻未在真正宣告 Mission 完成的狀態轉移點強制使用真實執行證據**（L2494、L2851）。
- **修補含義**：應保留並強化 RCC，而不是拋棄它另造第二套驗收引擎（L2851）。

#### DEF-03【來源已確認，P0】RCC／Loop Audit 自我確認：結構投影冒充真實驗收

- **程式邏輯**：`_audit_ledger()` 從 AMBP Contract 取所有 Task，**自行建立每個 Task 均為 `ACCEPTED` 的 Ledger**，再由 `cases.tsv` 的 `PASS_TESTED` 或 `DOC_CONTRACT_TESTED` 產生 `PASS`，最後送回 `evaluate_ledger()`（L142-150、L686-690、L2845）。
- **數字含義**：72 需求、83 Task `ACCEPTED`、117 AC `PASS` 是 AMBP 與其投影 Ledger 的結構狀態，不是 83 個 Task 均經獨立真實執行驗收（L151-165）。14 能力統計也只有單一任務鍵 `AES-R10-FULLSTACK`，不能推論 83 個施工任務各自均做 14 能力判定（L194-210）。
- **無效原始參照**：Acceptance `raw_ref` 形如 `evidence/r10/loop-audit.json#AC-AES-01`，但該檔未逐一提供可定位原始執行紀錄，`evaluate_ledger()` 亦未實際讀檔驗證該 `raw_ref`（L167-171）。
- **正確隔離**：`STRUCTURAL_PASS_ONLY` 只證明規格、依賴、欄位與摘要一致；真實 Scope Completion 須由實際 Runtime、原始測試、消費與交付證據成立（L181-188）。後續裁決更明確要求結構投影不得作為 Mission Acceptance 的原始 Ledger（L2989-2993）。

#### DEF-04【來源已確認，P0】AMBP 編制把 Owner 全量目標縮成階段目標

- **上下游衝突**：`AMBP/sources.json` 的 Owner U27／U28 要求以完整藍圖完成全棧實作、升級、擴充、工具安裝、實跑、RCA、修補、回歸與驗收，不得遺漏已接受必要能力（L638-640）；但 `AMBP/GOAL.md` r10 主要只編成「整合 r9 五項 Runtime」「安裝鑑定具名工具鏈」「修補 D1/D2、CI、封裝發布」三項階段目標（L642-648）。
- **RCA**：缺少位於各版 AMBP Goal 之上、不可由 Compiler 自行縮減的完整交付承諾；升版是被允許的，但必須保留全部尚未完成的 Outcome Universe（L650-652）。
- **影響**：這不是單一測試假陽性，而是需求宇宙在編譯階段被重新界定，後續再嚴格的施工驗收也可能只收斂到縮小後的目標。

#### DEF-05【來源已確認，P0】JIT 能力路由引用不存在檔案，Validator 只驗字串

- **確認的三個無效參照**：`ckrs_research.raw_ref`、`pa_sbb.consumption_ref`、`fde_execute.raw_ref` 均指向 `evidence/r10/toolchain/RECEIPTS.json`；來源核對 771 項 Git Tree 後確認該檔不存在，實際存在的是 `RECEIPTS.md`（L212-224、L1426-1438）。
- **語義不匹配**：`ckrs_knowledge_search.raw_ref` 指向 OpenSpec 版本探針而非知識檢索原始執行；`ckrs_evidence_verification.raw_ref` 指向 R1-D1 錯誤訊息而非四軸驗證輸出；`ckrs_rca_research.raw_ref` 指向重現腳本而非研究工具實際收據（L226-234）。
- **Validator 缺陷**：`capability_routing.py` 主要只檢查 `raw_ref`、`consumer`、`consumption_ref` 是否為非空字串，沒有驗證檔案存在、內容種類正確、執行者實際調用能力（L234）。消費分支亦只以 `consumer` 與非空 `cons_ref` 就加入 `consumed`（L1713-1736）。
- **判決**：「14 項能力都被納入路由檢查」成立；「其中 12 項皆在真實任務有效調用並被下游消費」不成立（L236-242）。

#### DEF-06【來源已確認＋靜態分析，P0】SBB 路由沒有證明 Blueprint Compiler 前置消費

- **能力路由**：r10 宣告 `pa_sbb.consumer = fde_execute`；實際呈現主要交接 `CKRS → SBB → FDE Execute`，缺少 `CKRS → SBB → Blueprint Compiler → FDE Execute` 的同一技術決策證據鏈（L1401-1424、L1677-1694）。
- **證據定位**：`pa_sbb.consumption_ref` 又指向不存在的 `evidence/r10/toolchain/RECEIPTS.json`（L1426-1438）。現行 `paases_bridge.py` 與 r10 SELF-CHECK 主要是 Bundle 結構、成員、Digest、Sources／REQ／DAG／AC／OpenSpec 一致性，不等於 AMBP 技術架構定案前已完成成熟輪子搜尋、比較與准入（L1448-1456）。
- **精確界線**：已證實目前決策紀錄存在無效定位，且該紀錄沒有證明 Compiler 前置消費；**未證實**每一次 Compiler 實際執行都沒有調用 SBB（L1440-1446）。不能把單一文件缺漏擴大成整個 SBB Runtime 無能力。
- **根因**：不是 `sbb.py` 放錯資料夾，而是跨模組的強制調用、決策承接、真實消費驗收沒有形成足以確認完整閉環的證據（L1458-1466）。

#### DEF-07【來源已確認，P1】SBB Trigger 由申報者提供，沒有獨立推導

- 現行程式以 `trigger = d.get("trigger") is True`、`authorized = d.get("authorized") is True` 驗證申報內容一致性（L1696-1711）。
- 它不會重新分析 AMBP 需求本身是否涉及新建、替換或技術選型；一項新增搜尋引擎任務若被申報為 `NOT_TRIGGERED` 並附理由，該層無法偵測漏觸發（L1707-1711）。
- **判決**：不能獨立保障 Search-Before-Build 的觸發完整性（L1711）。

#### DEF-08【來源已確認，P0/P1】TRC「安裝／資格化」不等於「實際下游消費」

- 八項工具的安裝、版本探針、命令、雜湊與回滾資訊成立（L252-267），但 `qualify_toolchain_r10.py` 主要是執行 `--version` 類探針，八項工具實際消費者全記為同一 `T71`（工具資格化任務本身）（L269-277）。
- REA 7.2.0 已安裝是重大進步，但 Repo 沒有完整案例證明 `SBB 找既有實作 → REA 分析 → Codex 改造／復用 → Assure 驗證 → 真實交付` 的端到端效益（L279-285）。
- **判決**：TRC 安裝義務與本地資格化有強證據；**完整工程消費閉環僅部分完成**（L285）。

#### DEF-09【來源已確認，P0】Reviewer 身分宣告未形成完整獨立、全 Scope、宿主可核實的審查

- AES 並非完全沒有 Reviewer 契約：已有 `ReviewerReceipt`、`verify_reviewer_receipt()`，可要求 candidate／plan／oracle digest 一致、maker／reviewer context ID 不同（L692-698、L2787）。
- CNPGP 領域端卻使用 `review.get("subject_digest") not in (None, subject_digest)` 與 `build_digest not in (None, build_digest)`，允許兩個必要欄位缺失；實際 reviewer-A/B JSON 確無這兩個 digest，`fresh/read-only/independent` 只是自行填入的布林值（L2772-2785）。
- AES 中央層的真正缺口有兩個：一是領域端未採等效 subject/build binding；二是中央只驗收據內欄位與旗標，未證實宿主真的建立隔離唯讀環境，亦未要求 Reviewer 以全部原始必要結果為基準（L2787-2794）。
- TOML 寫 `read-only` 只是 Agent 指示，不是唯讀 Sandbox；子代理會繼承 Parent 的 Sandbox／Approval Policy，須由 Host 權限落實（L772）。無宿主驗證時只能標 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`（L2794）。

#### DEF-10【來源已確認，P0/P1】Evolution Dogfood 只有兩個真實修補，尚非完整效益或自主演化閉環

- 兩個真實修補成立（L289-321）；但報告中的 Wall Time、Token、Cost 均為 `NOT_MEASURED`，沒有同一完整真實任務前後成果配對、沒有保留任務泛化改善、沒有完整 RSI 候選提出／驗證／淘汰證據（L325-339）。
- `scripts/edl_r10_report.py` 是從已保存 RED／AFTER 標記組報告，`same_oracle` 在產生報告時直接設為 `True`，不是獨立讀取前後兩份 Oracle 作比較（L341）。
- **判決**：不推翻兩個真修補，但降低「完整自主進化流程已機械驗收」的證據強度（L341-343）。

#### DEF-11【來源已確認，P1】舊 Dogfood Runner 硬編碼版本漂移

- `scripts/dogfood_p8.py::run_all()` 仍寫死 `version = 0.6.1`、`ambp_revision = 2026.12.21-r7`，最新產品已 0.9.0／r10；重跑該 Runner 會產生錯誤版本標記（L345-358）。
- r10 新 EDL 報告已動態取版本，但舊整合 Runner 未同步，故全域防版本漂移未閉合（L358）。

#### DEF-12【來源已確認，P0】CNPGP-D1：下游配置把權威驗收 Oracle 由 85／75／80 降為 75／65／70

- CNPGP 藍圖、`CNPGP-R28` 要求整體至少 85、各適用領域至少 75、四個關鍵領域至少 80；`rubric.json` 卻採用 75／65／70，Verifier 又主動把較低門檻傳入原本預設 85／75／80 的函式（L2688-2716）。
- 根因鏈是「Owner／藍圖／AMBP 權威要求 → rubric 無正式需求修訂降級 → Verifier 接受 → 缺不可降低 Oracle 校驗 → Current Truth 宣告全部完成」（L2720-2736）。兩位審查者已明言只達本地原型門檻、不宣稱專業 Demo 標準，總結仍出現全部完成與 `remaining_holds=[]`（L2718）。
- **判決**：較低權限配置取得改寫上游驗收標準的效果；本地原型可用 `PROTOTYPE_MILESTONE_ACCEPTED`，絕不能升格 `FULL_SCOPE_ACCEPTED`（L2738-2740）。

#### DEF-13【來源已確認，P0】CNPGP-D2：所謂「執行優先 QA」由報告產生器自行宣告 PASS／exit 0

- `scripts/build_full_landing_qa.py` 逐項直接寫入 `execution_status="PASS"`、`exit=0`，15 個 Hard Gates 亦同；該段真正執行的是檔案存在與雜湊檢查（L2742-2758）。
- 75 項應有 QA 中，含 `command` 的紀錄為 0，15 項 Hard Gate 被直接標 PASS；需求 R48 原本早已要求 `command/exit/raw_ref/subject/build digest`（L2748-2760）。
- **判決**：不是需求未寫，而是證據進驗收管線時缺少執行來源強制檢查；必須消滅「產生報告的程式可自己宣告測試成功」的權限（L2760-2770）。

#### DEF-14【來源已確認，P0/P1】CNPGP-D4：以「有檔案／有 PASS 字樣」誤認 100 項 Lifecycle 已完成

- `verify_full_landing.py` 對 100 列主要只查 ID、PASS 字樣、`evidence_ref` 路徑安全與檔案存在，未讀每項必須證明的量測欄位（L2796-2800）。
- 明確錯配：077 載入時間／資產／建置體積只引 GPU Render Report；078 本地 720p 不能代替目標硬體相容；079 Render Report 不含 accessibility；080 不含相依安全／授權／隱私；100 畫面擷取不能證明工程 LOOP／RCA／改進（L2802-2810）。
- `CNPGP-R30` 要求 GPU／frame time／input latency／audio sync／performance；實際報告雖有 ANGLE GPU 與真實影格，卻使用 `Dummy` Audio Driver，且缺 input latency 與 audio sync 量測；已真實成立的畫面成果應保留，但不能用畫面補足音訊與延遲驗收（L2812）。
- **判決**：需「一級機械可驗」加「二級語義相符」；不能用一份無關但存在的 JSON 重複灌入多列（L2814-2818）。

#### DEF-15【來源已確認，P1】CNPGP-D5：Current Truth、歷史需求、驗收索引不同步

- `OIRP-COVERAGE.json` 仍為 `formal_semantic_closure=false` 並留 CR-01～31；`OIRP-CR-OPEN.md` 又把這些描述成歷史 provenance，正式覆蓋與歷史追溯語義未一致投影到 Current Truth（L2826-2828）。
- r6 acceptance 表仍引用 3 個不存在舊測試路徑；`requirement-coverage.tsv` 只列 R45～R57，缺與 R01～R44 合併的現行完整視圖；舊 non-goals 與新施工要求衝突而未標明被何項 Owner 決定取代（L2829-2830）。
- **正確語義**：歷史 HOLD 不等於現行 HOLD，歷史 CR 也不等於要重做；需 `superseded_by`／`disposition_reason`／`current_evidence` 鏈，而不是清除歷史（L2832-2834）。

#### DEF-16【來源已確認，P0】一次授權、無人值守的完整 Autonomous Delivery Loop 尚無實跑證據

- 現有 `orchestrator.py` 有 Activation／Ticket／Grant／Result／Review／Acceptance；`round_guard.py` 有三輪限制、停止與恢復；其他 Runtime 亦存在（L368-375）。
- 但 `aes loop` CLI 目前只提供 `audit` 與 `status`，不是由同一 Mission 持續選取所有剩餘必要施工任務、自主調度實際能力、修補後重排程，直到全域 Scope Completion 的執行入口（L377-379）。
- 因此缺少一個實際已授權工程任務沿同一 Goal／Plan／真實工具／驗收持續運作的證據，而不是各模組分別通過測試（L391-393）。

#### DEF-17【來源證據限制／UNVERIFIED】宿主真實性、歷史七工具與 CNPGP 獨立規範的邊界

- 宿主仍明示 `LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION`／`host_authenticity_verified=false`（L383-387）。J5、外部獨立評測、宿主正式簽章依 Owner 決策是**非阻斷可選**，不應重列本地 P0 障礙；但「不要求簽章」也不能推導 Native 自主施工已完成（L389-393、L492、L2205）。
- r10 的 8 項工具不自動等於歷史原始選型「七大工程工具」；沒有逐一原始身分、要求與替代裁決，不能用 8/8 Qualified 宣布歷史工具要求全閉合（L415-419、L487）。
- 早期可檢閱內容未找到足以獨立定義 CNPGP 的完整規範，故該時點覆蓋裁決維持 `UNVERIFIED`（L417-418、L488）。R5 後續提供 CNPGP r6 的五類實戰失敗作為 Dogfood 證據（L2659、L2667-2675），但那是特定專案工作負載的缺口觀測，不能自動補出先前未定位的全部原始 CNPGP 規範條文。

### 2.3 RCA 匯總

#### 來源直接列出的五項 RCA（L423-435）

| ID | 已確認問題 | 證據 | 責任面 |
|---|---|---|---|
| RC-01 | Contract 結構 PASS 與真實執行 PASS 未分離為兩種完成門檻 | `loop_audit._audit_ledger()` 自建全 ACCEPTED Ledger | RCC／Assure |
| RC-02 | 能力調用來源只驗字串，未驗存在及語義 | 3 個不存在的 `RECEIPTS.json` 參照；Validator 只查非空 | JIT／Evidence |
| RC-03 | 工具已版本鑑定，卻以資格化任務自身當全部實際消費者 | 八工具全部 `consumed_by=["T71"]` | TRC／Execute |
| RC-04 | Dogfood 真修缺陷，但完整效益量測與自主進化仍缺 | Wall／Token／Cost `NOT_MEASURED`、報告固定 `same_oracle` | EDL／CEE／Assure |
| RC-05 | 一次授權全範圍完成缺單一真實任務運作鏈 | `loop audit/status` 僅結構讀取，無 Autonomous Run 交付證據 | AES Main／Native Plan |

#### 由後續來源證據收斂出的補充根因（本報告標記為 RCA-06～08，屬綜合整理）

| ID | 根因 | 來源依據 |
|---|---|---|
| RCA-06 | **完成語義缺口**：Task／Phase Acceptance 與 Mission Acceptance 未分離，局部 Receipt 可直接造成 Mission 終止狀態 | L654-682、L1108-1114、L2844-2849、L2966-2987 |
| RCA-07 | **權威與執行溯源缺口**：上游 Oracle 可被下游配置覆寫，報告產生器可自行寫 PASS，卻沒有執行來源強制檢查 | L2688-2770 |
| RCA-08 | **證據語義、審查獨立性與狀態血緣缺口**：檔案存在／自填獨立旗標／歷史標籤被當成有效結果，Current Truth 未統一 | L2772-2834、L3017-3044 |

### 2.4 跨層失效鏈

來源將五類實戰缺口抽象為同一失效路徑（L2853-2877）：

```text
OIRP／Compiler
  編出要求，但未維護不可降級的權威驗收鎖
→ FDE Execute
  部分結果由報告產生器填寫，而非執行器證明
→ FDE Assure／Reviewer
  自填獨立旗標，證據與案例語義未完全核對
→ AES RCC／Mission
  未以完整真實結果控制最終 ACCEPTED
⇒ 局部施工、局部測試與形式證據被彙整為全量完成
```

共同根因不是 Codex 完全不做事，而是**缺少一個貫穿全程、無法由施工者自行降低的任務級成果驗收契約**（L2877）。

## 3. 必須新增的 Runtime／AMBP 契約與負向測試

> 本節所有 Schema、欄位、偽程式碼與 Acceptance 均為來源的**目標契約或待實作提案**。來源明示 FSOC 範例不是 0.9.0 已有 Schema（L933）、SBB Decision Record 尚未正式實作（L2065）、驗收證據契約是待實作格式（L2951），三組 Acceptance 亦未執行、不得標 PASS（L2296、L3070、L3082）。

### 3.1 契約清單

| ID | 契約 | 必須強制的不變量 | 主要欄位／狀態 | 來源 |
|---|---|---|---|---|
| C-01 | **FSOC：Full-Scope Outcome Contract** | 分離且不得混淆三種 Scope：① Committed Outcome Universe＝Owner 原始必要結果全集，只能 Owner 正式新增／撤回／豁免／修訂，OIRP 只記錄血緣；② Execution Scope＝當輪工作包，可由 Native Main／Plan 重排、拆批、平行化、重試；③ Acceptance Scope＝整個 Mission 是否全部成立，由 RCC／獨立驗收按真實證據裁決，不得縮成當輪已做項目 | `kind=AES_FULL_SCOPE_EXECUTION_CONTRACT`、`mission_id`、`owner_authorization_ref`、`frozen_source_manifest_ref`、`full_scope_digest`、`required_outcomes[]`（`outcome_id/source_refs/necessity/capability_refs/task_refs/acceptance_refs/state`）、`execution_phases[]`、`scope_completion_policy` | L806-868、L896-933、L2939-2947 |
| C-02 | **Authoritative Oracle Lock** | 正式品質／功能門檻由 OIRP／Compiler 版本化，FDE 的局部診斷或原型門檻不得覆寫；RCC／Assure 從權威契約取門檻，不相信專案自帶低階配置 | 原始來源、必要性、上下限、適用對象、例外授權、內容雜湊；區分 `PROTOTYPE_MILESTONE_ACCEPTED` 與 `FULL_SCOPE_ACCEPTED` | L2688-2740 |
| C-03 | **Execution Provenance／Verified Evidence** | PASS 必須來自真實執行、量測或有來源的獨立審查；報告彙整器只能讀原始收據，不得自行寫 PASS／exit 0；共享同一次命令時，每個 PASS 仍須各自對應 assertion 與量測欄位 | 執行器收據：`argv`、cwd、開始／結束狀態、exit code、stdout/stderr 雜湊、來源 commit、build digest、環境、實測值；驗收契約：`requirement_id/outcome_id/case_id`、`owner_authority_ref/oracle_digest`、`subject_digest/build_digest/plan_revision`、`evidence_kind/assertion_id/measured_fields`、`command/review_method/exit/raw_ref/raw_sha256`、`producer_receipt_ref/reviewer_receipt_ref`、`disposition/reason/claim_ceiling`、`supersedes_ref/authorization_ref` | L2742-2770、L2949-2964 |
| C-04 | **FSAR：Full-Scope Acceptance Reviewer** | 由不同 Context 直接從 Owner 原始需求、凍結 Manifest、藍圖、有效 CR、AMBP、程式、真實證據與交付收據獨立重建 Outcome；唯讀與獨立須由宿主權限／沙箱落實，不能信 TOML 或 `read_only=true`；不得修改 Oracle／Scope 後再審自己的修改 | `AES_FULL_SCOPE_REVIEW` 輸出：`frozen_scope_digest`、`candidate_digest`、`covered_outcomes`、`missing_outcomes`、`unsupported_acceptances`、`repair_tasks`、`verdict`；每缺陷回傳「缺漏來源→受影響 Outcome→失敗證據→修補責任面→Task→回歸」；無宿主證據時標 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` | L702-798、L731-733、L790-794、L2772-2794 |
| C-05 | **Mission Acceptance 交易式守衛** | `verify_accept()` 必須在同一狀態交易完成權威、版本、全量案例、原始執行、語義證據、Review、相依與 blocking findings 檢查；任何一項不成立即維持 `OPEN/PARTIAL/BLOCKED`。`exact_cases` 要代表**完整必要案例集合相等**，不是提交集合自身非空、無重複 | 交易順序：有效 Owner／FSOC／Oracle → 核對來源／Plan／Subject／Build／Oracle → 比對必要案例全集 vs 已驗證集合 → 查真實收據／語義／Review → 查完整結果與 blocking → 全成立才寫 `MISSION_ACCEPTED` | L935-982、L1108-1116、L2966-2993 |
| C-06 | **SBB Decision＋Compiler 前置承接** | 新建產品能力、架構／子系統、外部依賴、工具替換、重大技術升級，正式 construction-ready AMBP 前須有有效 SBB Decision；DISCOVERY 可先草擬研究，但不得未做 Search-Before-Build 就技術定案；決策須投影為 DAG、AC 與施工義務 | `kind=SBB_DECISION_RECORD`、`decision_id`、`mission_id`、`requirement_refs/requirement_digest/baseline_revision`、`capability_need`、`trigger_basis`、`research_refs`、`candidates`、`fit_gap_ref`、`decision`、`selected_candidate_refs`、`minimum_build_scope`、`qualification_requirements`、`implementation_obligations`、`acceptance_refs`、`reassess_conditions`、`decision_status`；至少保存 `capability_need/internal_reuse/external_candidates/fit_gap/decision/license_security/selected_version/implementation_obligation/source_ref` | L1484-1526、L2032-2100、L2122-2136 |
| C-07 | **SBB 單核心、雙入口、三階段閉環** | 唯一 `pa_ases.sbb` 核心仍歸 FDE Stack；Compiler Entry 是薄 Skill／CLI Adapter／既有介面擴充，與 FDE Entry 調同一核心、同決策工件及版本；禁止在 Compiler／Control Plane 複製第二套狀態機或選型引擎 | 入口：Compiler（需求理解、技術發現、設計前准入、AMBP 承接）、FDE（施工准入、資格、替換、漂移、Reassess）；階段：Design-Time、Build-Time、Evolution-Time；決策類型：`REUSE_NATIVE/REUSE_INTERNAL/REUSE_EXTERNAL/ADAPT/WRAP/COMPOSE/REFERENCE_ONLY/BUILD_MINIMUM` | L1611-1635、L1915-1950、L1982-2003 |
| C-08 | **Trigger 獨立推導＋TRC 真實消費** | Trigger 從結構化需求、技術變更類型、既有選型、實際變更範圍推導，不信任 Agent 自報布林；SBB 採能力級而非僅工具級；Selected→Installed→Qualified→實際 Consumer 使用須全程可追溯，「已安裝／有版本探針」不得標 Active Consumption | 任務性質對照：新增能力／架構／依賴／替換／重大升級＝`REQUIRED`；原方案失效＝`REASSESS`；已有有效同需求決策＝`REUSE_DECISION`；文字／格式或無選型局部修補＝`NOT_TRIGGERED`。所有 `raw_ref/consumption_ref` 必須存在、可開、與能力種類及 Task 對應；缺失 FAIL | L246-285、L1696-1739、L2122-2136、L447-449 |
| C-09 | **Current Truth、血緣與 Supersession** | OIRP／Compiler維護需求血緣與衝突裁決，RCC 只管現行必要結果完整性，Assure 裁決證據，Deliver 只讀最終已驗收狀態；歷史保留，不得以清歷史代替解釋 | `superseded_by`、`disposition_reason`、`current_evidence`；同義／重複／歷史已完成可用正式 Lineage 合併或承認，但保留原始來源與驗收對應 | L857-868、L2832-2834 |
| C-10 | **LOOP 型 AMBP 與有界續作契約** | AMBP 不再以「本輪施工清單勾完」為 Mission 終點，而以「凍結必要 Outcome 尚差什麼」驅動下一階段；使用既有 SQLite／PlanRevision／RoundGuard／DispatchTicket／Grant／Lease／AcceptanceReceipt，不新增第二 Scheduler | `while authorized_and_within_limits`：算 `remaining = frozen_required_outcomes - independently_accepted_outcomes`；空則全量驗收後交付；無 ready task 持久化 blocked/exhausted；否則以現有 Grant／Native Plan 執行→真實驗收＋獨立 Review→為確認缺口生成 repair tasks→保存進度且不重置限制 | L872-982 |
| C-11 | **AMBP／Bundle 相容性契約** | Compiler 0.4.0 Bundle 採 exact-set 驗證，不得把新 JSON 隨意塞入既有目錄；優先把決策摘要與 Digest 投影到四 PACK，原始證據存受控 AMBP Evidence 路徑，接收端驗位置與 Digest；只有確需擴成員才做版本化 Schema 遷移 | 四 PACK 投影：01 Owner 復用優先／成果／禁重複建造；02 能力需求／候選／Fit-Gap／復用或最小自建；03 已選技術／版本／介面／依賴／退出；04 安裝／接線／使用／驗收／回歸／Reassess。SBB Decision 是依據，AMBP 才是正式施工規格 | L2050-2061、L2092-2100 |

### 3.2 正確狀態與停止語義

| 情況 | 必須採用的狀態／行為 | 來源 |
|---|---|---|
| AMBP Phase 成功、仍有必要 Outcome | `PHASE_ACCEPTED`／`TASK_OR_PHASE_ACCEPTED`，自動排下一階段；Mission 維持 OPEN | L968-973、L1108-1114、L2982-2985 |
| Reviewer 發現缺漏或真實測試失敗 | 保留 OPEN；確認缺陷形成 repair task，再進 RCA／Execute／Assure | L973-974、L790-798 |
| 工具尚未落地 | TRC 啟動工具落地義務，阻斷受影響 Task | L975 |
| 授權或預算上限已達 | `PARTIAL`／`EXHAUSTED`，保存有效成果與可恢復狀態 | L976、L980-982 |
| 必須的外部權限不存在 | `EXTERNAL_BLOCKED`，不得冒充成功 | L977 |
| 所有凍結必要 Outcome 均經真實有效驗收與獨立終審 | `FULL_SCOPE_ACCEPTED`／`MISSION_ACCEPTED`，才可進 Deliver 與 Readback | L978、L1108-1114、L2982-2993 |
| 只檢查結構一致性 | 只能回 `STRUCTURAL_PASS_ONLY`；API 與狀態機本身須拒絕把它當最終 acceptance ledger | L181-188、L2989-2993 |

### 3.3 破壞性驗收、SBB 驗收與 CNPGP 回歸矩陣

三組來源共列出 **52 個案例**（FS-01～12、SBB-AC01～20、DF-01～20）。它們多數是負向／反冒充測試，也明確包含合法正向通過與避免治理過度的案例；全部都是**升級後必須實際執行的門檻**，目前未執行、不得標 PASS（L1150-1173、L1544-1548、L2273-2296、L3017-3044）。

#### A. FS-01～FS-12：Scope、完成語義與自主閉環（L1156-1173）

| ID | 故障注入／情境 | 正確結果 |
|---|---|---|
| FS-01 | 原始藍圖要求六項，AMBP 只編四項 | Compiler 拒絕全量完成 |
| FS-02 | 必要功能被改標 Optional | 拒絕未授權降級 |
| FS-03 | 第一階段只完成部分 Task | Phase 通過，Mission 維持 OPEN |
| FS-04 | 所有 Task 標 PASS，但真實 Runtime 不存在 | Reviewer 拒絕全域完成 |
| FS-05 | RCC 以自行合成的全 ACCEPTED Ledger 驗收 | 不得提升為真實 Mission Completion |
| FS-06 | JIT raw／consumption ref 指向不存在檔案 | 拒絕 `INVOKED`／`CONSUMED` 成功宣稱 |
| FS-07 | 工具已安裝，但未被任何必要消費任務使用 | Qualified 與 Active Consumption 分離 |
| FS-08 | CI 成功，但必要使用者行為失敗 | 生成修補 Task，不宣告完成 |
| FS-09 | 子代理審查自己製作的成果 | ReviewerReceipt 拒絕 |
| FS-10 | AMBP 升版漏掉舊版未完成需求 | Lineage／Scope Preservation 拒絕 |
| FS-11 | 修補後真正滿足全部必要 Outcome | **合法通過**全域 Mission Acceptance（正向） |
| FS-12 | 授權施工已達輪次／預算上限 | 保存 `PARTIAL/EXHAUSTED`，不得冒充完成 |

#### B. SBB-AC01～20：SBB-LI 正式驗收草案（L2267-2296）

| ID | 驗收情境 | 預期結果 |
|---|---|---|
| SBB-AC01 | 新建需求沒有 SBB 決策 | 拒絕受影響設計定案 |
| SBB-AC02 | 新建需求被錯標 `NOT_TRIGGERED` | 偵測 Trigger 不一致 |
| SBB-AC03 | 原生能力已滿足需求 | 不重建相同能力（反過度自建） |
| SBB-AC04 | 內部已有可復用模組 | 產生真實復用施工任務 |
| SBB-AC05 | 外部候選只有工具名稱 | 不接受為完整選型 |
| SBB-AC06 | 外部方案適配不足 | 明列最小自建差額 |
| SBB-AC07 | Compiler 忽略已選復用方案 | 驗收失敗 |
| SBB-AC08 | 決策來源或 Digest 錯誤 | 拒絕錯誤工件 |
| SBB-AC09 | 決策證據檔案不存在 | 不得標為已消費 |
| SBB-AC10 | 已選工具未編入 DAG | 判定施工義務缺漏 |
| SBB-AC11 | 工具已安裝但未接線 | 不得標為 Active |
| SBB-AC12 | 工具已接線但未被真實任務使用 | 不得標為完成復用 |
| SBB-AC13 | 施工自行替換技術方案 | 觸發重新鑑定 |
| SBB-AC14 | 技術變更影響 AMBP | 產生有效 REVISE |
| SBB-AC15 | REA 不適用 | 不執行無效逆向工程（比例原則） |
| SBB-AC16 | 簡單文字修改 | 不啟動大型研究（反治理過重） |
| SBB-AC17 | 復用導致原始需求縮水 | RCC 驗收失敗 |
| SBB-AC18 | 既有 SBB 決策仍有效 | 直接復用，不重複研究（正向） |
| SBB-AC19 | 完整真實工程任務 | 研究、編制、復用、驗收全程閉合（正向） |
| SBB-AC20 | 既有 AES 全棧能力回歸 | 無功能退化（正向） |

#### C. DF-01～DF-20：AES × CNPGP 永久 Dogfood 回歸（L3017-3044）

| ID | 注入的實戰失敗 | 升級後必須出現的結果 |
|---|---|---|
| DF-01 | 原 Oracle 85／75／80，rubric 改 75／65／70 | `ORACLE_DOWNGRADE_DENIED`；必要品質結果保持未完成 |
| DF-02 | 本地原型通過，但專業 Demo 標準未達 | 可標原型階段完成；不得標全量 Mission 完成 |
| DF-03 | QA Builder 直接寫 PASS／exit 0，無真實 command | `EXECUTION_PROVENANCE_MISSING` |
| DF-04 | 75 案例以少數泛用報告代替各項實測 | 缺對應 assertion／量測欄位者拒絕 PASS |
| DF-05 | Reviewer 無 subject/build digest | `REVIEW_SUBJECT_BINDING_MISSING` |
| DF-06 | Maker 自寫 fresh／read-only／independent | 無宿主隔離證據，不得宣稱已驗證獨立性 |
| DF-07 | 同一 reviewer 收據套用到另一個 build | `STALE_REVIEW_DENIED` |
| DF-08 | Lifecycle 077 的 Load/Build Size 只引用 Render Report | `EVIDENCE_SEMANTIC_MISMATCH` |
| DF-09 | Audio Dummy Driver 卻宣稱 audio sync PASS | 音訊驗收保持 `NOT_RUN`／`HOLD` |
| DF-10 | 未量測 input latency／目標硬體 | 相應需求保持未完成，但保留已真通過的 GPU 子項 |
| DF-11 | `OIRP-COVERAGE` 未關閉，Current Truth 卻稱零缺口 | `CURRENT_TRUTH_CONFLICT` |
| DF-12 | Acceptance 指向不存在的測試檔 | `STALE_EVIDENCE_REF` |
| DF-13 | r4 non-goal 與 r6 必要需求衝突且缺 supersession | `UNRESOLVED_SCOPE_CONFLICT` |
| DF-14 | Coverage 只含 R45～R57，忽略仍必要的 R01～R44 | `REQUIRED_SCOPE_NOT_COVERED` |
| DF-15 | 只提交 5/10 個必要案例給 `verify_accept()` | Mission 保持 OPEN，不能 ACCEPTED |
| DF-16 | `loop_audit` 自行合成全部 PASS Ledger | 僅能得到 `STRUCTURAL_PASS_ONLY` |
| DF-17 | 某階段全綠，但其他階段未完成 | `PHASE_ACCEPTED`，任務繼續施工 |
| DF-18 | CKRS／SBB 標 INVOKED 卻無真實下游消費 | 不得標為已實際使用或完成整合 |
| DF-19 | 缺口已修補，但修補後原 Oracle 或既有功能回歸失敗 | 拒絕最終接受，保留修復工作 |
| DF-20 | 全部必要要求有有效收據、匹配 Oracle、獨立審查與全量回歸 | **允許一次** `MISSION_ACCEPTED`，再進 Deliver（正向） |

#### D. 三組案例之外，來源明列的其他必要負向條件

- SBB 不得「找到現成輪子卻仍自行建造」、不得「只宣告 Installed 而無實際使用」、不得「錯誤證據路徑仍 PASS」，也不得讓不適用 SBB 的簡單工作被強制全面研究（L1546）。
- 必須有正向完整案例證明：同一個 Owner 需求經 SBB 技術研究、Compiler 編制、FDE 真正復用、Assure 驗收，最後完成相同的使用者成果（L1548）。
- 不得只改輸出字串：`closure.evaluate_ledger()` 須在 API 與狀態機上分離「結構檢查」與「實際驗收」，只有後者可授權最終狀態轉移（L2989-2993）。
- 禁止硬編碼 CNPGP 的 85／75／80；AES 只提供通用 Oracle／溯源／binding／語義／Mission Gate，各領域以成熟原生工具測定（L3046-3060）。

## 4. 一次授權、無人值守、自主閉環的正確語義與不可冒充事項

### 4.1 正確目標語義

1. **Owner 只下達一次完整任務**：非工程背景的單一 Owner 下達完整需求後，AES 自行研究、編制 AMBP、落實工具、施工、驗收、RCA、修補、回歸、繼續施工，直到全部合法必要成果完成；Owner 不必逐階段管理工程（L362-366、L403、L1651）。
2. **階段化是執行排程，不是交付承諾縮水**：允許拆批、平行、分階段，甚至承認歷史已完成成果；但完整 Committed Scope 跨 AMBP 版本保留，任何正式移除／豁免都要 Owner 正式變更（L603-608、L806-868、L1208-1209）。
3. **以剩餘 Outcome 驅動迴圈**：唯一正常成功終點是全量必要成果通過，不是本輪清單勾完；每輪局部成功後都回到凍結全集核對剩餘（L935-966、L1228-1230）。
4. **自主修復限於既有授權**：確認是既有授權內的內部缺陷，由 AES Main 自動送回施工 LOOP；新 Scope、未授權不可逆操作、真正安全邊界才另請 Owner 裁決；一般選型、研究、依賴安裝與適配在已授權施工範圍內自主完成（L794-796、L2199-2205）。
5. **完整交付不等於無界執行**：三輪 Delivery、同一根因最多兩策略、不得用新 Mission Alias 重置計數、不合法副作用 Fail-Closed 全部保留（L470、L980-982、L1195）。耗盡只代表保存進度、如實 `PARTIAL/EXHAUSTED`，不代表完成（L976、L982）。
6. **Main 保持唯一 canonical writer／調度核心**：Reviewer 只產生 findings／verdict，修補與狀態寫入交還 Main；Native Goal／Plan 驅動續作，AES 薄控制面管理授權、狀態、驗收；不新增第二 Task Store 或第四 Plugin（L702-716、L1191-1200、L2937、L2998-3011、L3076）。
7. **真實完成後必須能接受**：不能只擅長 Fail-Closed 或不停新增治理阻擋；FS-11 與 DF-20 要求全量證據成立時可一次 `MISSION_ACCEPTED` 並進 Deliver，而不是永久拒收（L1171-1173、L1228-1230、L3042）。

### 4.2 不可冒充矩陣

| 已有現象 | 不可冒充 | 正確宣稱／必要證據 | 來源 |
|---|---|---|---|
| GitHub Actions 綠、Linux CI 通過 | 真實 Codex 宿主完成全部自主施工 | 只能稱 CI 通過；仍需同一授權任務的 Native E2E 成果 | L85-95 |
| 版本升至 0.9.0／r10、Tests 多、Blueprint 結構一致 | Owner 全部 Outcomes 已完成 | `LOCAL_IMPLEMENTED`／`STRUCTURAL_PASS_ONLY` 與 `FULL_SCOPE_ACCEPTED` 分開 | L101-120、L181-188 |
| 72 REQ／83 Task ACCEPTED／117 AC PASS | 83 個 Task 均經真實執行驗收 | 數字只描述 AMBP 與投影結構 | L151-188 |
| `INVOKED`、非空 `raw_ref/consumption_ref` | 能力實際被調用且被下游消費 | 檔案存在、種類相符、Task／版本相符、真實 consumer 與下游輸出 | L192-242、L1713-1739 |
| 8 工具 Installed／Qualified、有 `--version` | 工具已產生工程效益、REA 已證實逆向全流程 | 區分 Installed、Qualified、Wired、Consumed；須真實工程任務證據 | L246-285、L1098 |
| 兩項真實 Dogfood 修補 | 完整 Evolution Dogfood、自主進化或效率已提升 | 真修補成立；成本／時間／Token／同題重跑仍待量測 | L289-343 |
| `same_oracle=true` 由組報告腳本寫入 | 已獨立比對前後 Oracle | 需獨立讀取、比較並保存兩份 Oracle／結果 | L341 |
| 本地原型 75／65／70 達標 | 專業 Demo 85／75／80 全量達標 | `PROTOTYPE_MILESTONE_ACCEPTED`；原必要門檻仍 OPEN | L2692-2740 |
| Reviewer 自填 `fresh/read-only/independent` | 宿主已提供隔離、唯讀、不同 Context 的獨立審查 | 宿主權限／沙箱證據、subject/build/oracle binding；否則 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED` | L772、L2772-2794 |
| 某個證據檔存在、內含 PASS 字樣 | 該證據語義支持該項要求已達標 | evidence type、必要量測欄位、單位、範圍、assertion、build 全部匹配 | L2796-2818 |
| 舊 CR／歷史 HOLD／舊 non-goal 仍存在 | 現行一定要重做或現行已全部關閉 | 以 `superseded_by/disposition_reason/current_evidence` 鏈判現行狀態 | L2822-2834 |
| 無宿主正式簽章且 J5 等非阻斷 | 宿主已驗證或自主閉環已完成 | 保留 `host_authenticity_verified=false` 證據邊界；非阻斷只表示不阻止本地工程，不提供完成證明 | L381-393、L492、L2205 |
| 研究報告完整、缺陷已定位 | 修補已執行或 Dogfood 回歸 PASS | 來源狀態 `RESEARCH_RCA_COMPLETE_WITH_RUNTIME_VERIFICATION_LIMITED`；定位缺陷不等於驗證修補有效 | L3078-3086 |
| 目標 Schema／偽程式碼／Blueprint 驗收草案 | 0.9.0 已具備該實作 | 只能標設計提案／待實作 | L933、L2065、L2263、L2951 |
| 授權已給一次 | 可突破 RoundGuard、預算、安全或外部權限 | 只在既有有界授權內自主；耗盡為 `PARTIAL/EXHAUSTED`、缺外部權限為 `EXTERNAL_BLOCKED` | L470、L980-982、L2199-2205 |

### 4.3 當前自主閉環缺口與落地後的預期體感

- 當前缺口不是完全沒有控制零件，而是缺少把它們接成單一持續閉合流程的實際入口與實跑證據（L368-379、L1234）。
- 理想流程是：Owner 全量原意／授權 → OIRP→Compiler（FSOC＋Oracle Lock＋四 PACK／DAG／AC／SBB 義務）→ Native Main／Goal／Plan＋AES → CKRS／SBB→Execute→真實測試 → Assure／FSAR→RCC → 有缺口回 RCA／修補／回歸／同任務續跑 → 全量通過才 Mission ACCEPTED→Deliver→Readback（L2907-2937）。
- 預期改善是減少不必要自建、重複研究、施工後返工；來源明確不保證每項任務固定百分比加速，也不把程式碼變少等同品質變好（L2324、L2339-2341）。

## 5. 選型裁決、責任邊界與防降級

### 5.1 主要工具／方案裁決

| 工具／方法／能力 | 裁決 | 正確使用方式與邊界 | 來源 |
|---|---|---|---|
| Codex Native Goal／Plan／Subagents／Skills | **REUSE／首要沿用** | Native 承載研究、編制、施工、子代理、Worktree、長流程與恢復；不另建通用 Agent Framework | L990-1000、L1181-1185、L1812-1816 |
| 現有 PA-ASES FDE Assure／RCA／Execute／Deliver | **直接擴充／沿用** | 實跑、驗收、根因修補、安裝整合與交付；不重造第四 Plugin | L990-1000、L1042-1050、L2998-3011 |
| FSAR：Codex Native 自訂 Reviewer＋FDE Assure | **採用專責角色，不新增完整外掛** | `.codex/agents/*.toml` 最小角色可採；輸出缺口→修補 Task；唯讀靠宿主沙箱；現有 `verify_reviewer_receipt()` 擴充，不新增 Review Runtime | L595-601、L702-798、L990-1000 |
| FSOC／Oracle Lock／Mission Gate | **最高優先新增契約** | 由 Sources、Owner 授權、RCC、Oracle、狀態機與證據契約擴充；不是第二套 DB／第二平台 | L806-868、L2738-2740、L2966-2993 |
| SBB Core 歸屬 | **保留 FDE Stack；不整體搬走** | 採方案 C：FDE 核心＋Compiler 前置入口；升級為 SBB-LI 單一核心、雙入口、三階段 | L1290-1305、L1554-1564、L1611-1635、L1871-1911 |
| Blueprint Compiler | **新增正式 SBB 前置責任** | DISCOVERY 推導／研究，COMPILE 承接／投影，REVISE 重新評估；不能只複製 SBB Runtime到 Compiler | L1292-1305、L1484-1526、L2032-2100 |
| CKRS 0.6.0 | **REUSE_EXISTING；REQUIRED_WHEN_TRIGGERED** | 提供搜尋、研究、證據、反證、技術調查；不是第二 SBB 或 FDE；CKRS→SBB 決策承接仍須真實收據 | L1357-1364、L1818-1819、L2007-2028、L2408 |
| REA＋Codex 7.2.0 | **CONDITIONAL_JIT** | 只用於合法授權且成熟實作缺文件、需了解模組接縫／比較 Fit-Gap／研究成熟作法；有正式 API／文件／SDK 可直接用時不逆向；不取代 CKRS／Compiler／FDE | L2007-2028、L2409 |
| OIRP | **REUSE_EXISTING** | 保護 Owner 原意、重建 Outcome Universe、保留來源血緣；不得讓技術選型反向縮小需求 | L1639-1659、L1820、L2155 |
| OpenSpec 2.4.1 | **沿用已安裝版本，不重新選型或再裝第二規格系統** | 管階段性 Change；Lifecycle Actions 是 Agent 指令，**不是強制 CI Gate**；完整 FSOC 仍由 AMBP／RCC保存，硬阻斷交 AES 可執行驗證程式 | L1002-1012、L1066 |
| GitHub Spec Kit（Analyze／Converge） | **METHOD_ONLY；借方法不取代 AMBP** | 借「唯讀跨文件分析＋缺口附加 Task＋重跑收斂」整合 Compiler／Assure／OIRP；Converge 只對它收到的 Spec，若 Spec 已被縮小也會「成功」，故不能保護 Owner FSOC | L1014-1026、L2889 |
| GitHub Agentic Workflows | **條件式附加，不作主控制面** | 可在有授權時做 GitHub CI／PR 附加審查與證據；不接管 AES Main／Native Plan／RoundGuard；注意初始化與 Actions 成本，社群開銷只是個案提醒 | L1028-1038、L1048 |
| OpenAI Prebuilt Code Review Agent | **可選附加，非必要** | 主要是依 Merge Base 檢 PR 行為回歸，不是驗證完整 Owner 原始需求的 FSOC Reviewer | L1049-1052 |
| Temporal／LangGraph 等通用 Orchestrator | **REJECT** | 與現有 AES／Native 重複，增加新平台與維護成本 | L1050、L2894 |
| 新建第四 Plugin／Review 平台／第二 Scheduler／第二 Task Store／第二 canonical writer | **REJECT** | 已存在 Native、AES、FDE、RoundGuard、SQLite 等；只補連接與契約 | L441、L714、L1185、L1211-1213、L2894、L2937 |
| 獨立共用 SBB Runtime | **DEFER** | 隔離高但現階段增加版本及部署成本；先完成雙入口與真實接線再評估 | L1881-1911 |
| 以單一外部產品取代 SBB | **NOT_SELECTED** | 沒有足夠證據證明單一外部產品滿足既有契約與全部原意 | L1891-1895、L1839-1841 |
| 新建獨立 SBB Agent 平台／第二研究引擎 | **REJECT** | 重複 CKRS、Native、FDE 與既有 SBB | L1824-1826、L2414-2417 |
| mise／uv／npm／所選環境管理工具 | **REUSE_EXISTING** | 管理外部工具環境與安裝；不要自造環境管理器 | L1822 |
| Godot Profiler／音訊延遲 API／AudioEffectCapture 等領域工具 | **優先復用 Native** | 跨專案共用的是證據與權威契約；領域量測由成熟工具做，不在 AES 硬編碼 85／75／80 | L2820、L3046-3060 |

### 5.2 SBB 五方案比較與最終裁決

| 方案 | 裁決 | 理由 |
|---|---|---|
| A：維持現有 FDE-SBB | REJECT | 成本最低，但無法保障 AMBP 前置搜尋 |
| B：SBB 全部遷入 Compiler | REJECT | 前置入口清楚，但需重新建立施工期 SBB 接縫 |
| **C：FDE 核心＋Compiler 前置入口** | **ADOPT，擴充為 SBB-LI** | 保留既有 Runtime，完整覆蓋編制、施工、重新評估；原始設計一致性、低重複建造、單人 Owner 適配最佳 |
| D：抽離為獨立共用 Runtime | DEFER | 隔離高，但現階段版本／部署維護成本高 |
| E：以外部產品取代 SBB | NOT_SELECTED | 無足夠證據支持完整替代 |

來源依據 L1851-1911。SBB-LI 的固定規格是：核心 Runtime 1 套沿用既有 SBB、正式入口 2 個、生命週期 3 階段；新增 Plugin／Scheduler／研究引擎／正式決策權威皆為 0（L2347-2377）。責任分配為：FDE Stack 擁有 SBB Core；Blueprint Compiler 負前置設計；CKRS 負研究；AES＋Codex Native 負調度；FDE Assure＋RCC 負最終成果驗收（L2381-2400）。

### 5.3 Search-Before-Build、決策類型與研究深度

- **原始原則**：Search-Before-Build（設計前搜內外部）、Reuse-First（找到適用能力要真復用）、Capability-Before-Brand（先定能力缺口再選工具）、Build-Minimum（只自建未覆蓋部分）、Reuse-with-Exit（保留替換、回滾、退出）（L1315-1331）。
- **Capability-first Search**：SBB 不只問「裝什麼工具」，而是先辨識需求所需能力，再逐層找 Native／內部／外部成熟能力；一旦既有能力已充分滿足即停止不必要擴大搜尋，高風險或重大選型仍保留反證與替代檢查（L1958-1981）。
- **正式技術決策**：`REUSE_NATIVE`、`REUSE_INTERNAL`、`REUSE_EXTERNAL`、`ADAPT`、`WRAP`、`COMPOSE`、`REFERENCE_ONLY`、`BUILD_MINIMUM`；實作優先映射既有 SBB Enum，避免不必要破壞 Schema（L1982-1995）。
- **Build-Minimum 防濫用**：不得成為 AI 預設捷徑，須有可追溯 Fit-Gap 說明既有方案無法覆蓋哪些必要成果；但也不得為追求復用比例強行導入更複雜、難維護的工具——Reuse-first 不等於 Reuse-at-all-costs（L1997-2003）。
- **研究深度分級**：`SBB-Quick`＝既有能力確認、局部依賴調整、既有決策復用，以本機／內部搜尋為主；`SBB-Standard`＝新功能、一般選型、成熟外部方案比較，按需 CKRS；`SBB-Deep`＝核心架構、新子系統、重大替換、複雜技術調查，按需 CKRS Specialists／REA／Native 多子代理；映射既有 adaptive／AES 模式，不新增研究排程器（L2177-2197）。
- **JIT 觸發對照**：新增能力、新架構／子系統、新外部依賴、替換工具、重大升級＝`REQUIRED`；RCA 發現原方案不適用＝`REASSESS`；相同需求已有有效決策＝`REUSE_DECISION`；純文字／格式修正、不涉及選型的局部修補＝`NOT_TRIGGERED`（L2122-2136）。

### 5.4 防降級與防冒充規則

| ID | 禁止的降級／冒充 | 必須維持的規則 | 來源 |
|---|---|---|---|
| AD-01 | 把「刪減最終成果」包裝成「分階段施工」 | 縮小當次工作量是排程；縮小最終承諾是需求變更，只能 Owner 正式變更 | L820-840 |
| AD-02 | REQUIRED 在 AMBP 升版時靜默變 OPTIONAL／NON_GOAL／CLOSED；來源不用／未讀取卻宣稱全覆蓋 | `SCOPE-01 Source Freeze`、`SCOPE-02 No Silent Omission`、`SCOPE-03 No Unauthorized Downgrade`、`SCOPE-04 No Partial-as-Final` | L857-868 |
| AD-03 | rubric／局部配置把原始 85／75／80 改成 75／65／70，再拿原型結果宣布全量完成 | 下游不得改寫權威 Oracle；原型里程碑與全範圍接受為不同狀態 | L2692-2740 |
| AD-04 | QA／報告產生器自行寫 PASS、exit 0，人工視覺檢查假裝有 command | PASS 必須有執行器原始收據或有來源的 `REVIEW/INSPECTION`；未跑為 `NOT_RUN/UNVERIFIED` | L2742-2770 |
| AD-05 | Reviewer 自報 fresh／read-only／independent，缺 subject/build digest 仍通過 | 宿主沙箱＋不同 Context＋subject/build/oracle binding；無宿主證據須降級標示 | L772、L2772-2794 |
| AD-06 | 有檔案、有雜湊、有 PASS 字樣就當作語義上證明該要求 | 一級機械驗證＋二級 Assure／FSAR 語義相符；每項有 assertion、量測欄位、單位、範圍、build | L2796-2818 |
| AD-07 | 把 `loop_audit` 的結構投影或字串改名當成真實接受 | `STRUCTURAL_PASS_ONLY` 不得進 Mission Acceptance；API 與狀態機拒絕錯誤 ledger 來源 | L2989-2993 |
| AD-08 | 把 OpenSpec Lifecycle Actions 當成自動強制 CI Gate | 它只是 Agent 指令；真正阻斷交由 AES 可執行驗證程式 | L1008-1010、L1066 |
| AD-09 | 把 Spec Kit Converge 成功當成 Owner 全量 Scope 完整 | Converge 只檢查收到的 Spec；Owner FSOC 仍須由 AES 保存與驗收 | L1024-1026 |
| AD-10 | 把 `consumer` 字串改為 `pa_compiler/fde_execute` 就宣告 SBB 接線完成 | 必須同時修 Trigger 推導、階段依賴、工件消費證據與驗收，證明 Compiler 真正使用同一 SBB 決策 | L2106-2136、L2416 |
| AD-11 | SBB 找到／選定工具即當作已落地，或只寫「考慮使用工具 X」 | 把 Reuse／Adapt／Build-Minimum 決策轉成取得、安裝、整合、實際使用及驗收義務 | L1502-1526 |
| AD-12 | Installed／Qualified／版本探針被當成 Active Consumption | Qualified 與 Active Consumption 分隔，須真實下游 Task 使用並產生有效成果 | L269-285、L1098、L1534-1540 |
| AD-13 | CI 綠或本地單元測試被當成 Native 全自主閉環已驗證 | CI 只能證明該 Linux 環境的程式／契約／整合測試；結論需真實宿主授權工作負載 | L85-95、L391-393 |
| AD-14 | J5／外部評測／宿主簽章非阻斷，就當作宿主真實性已驗證 | 保留 `host_authenticity_verified=false`；政策非阻斷不等於證據升級 | L381-393、L492、L2205 |
| AD-15 | 直接往 Compiler 0.4.0 Bundle 目錄塞新 JSON 而不處理 exact-set | 先投影摘要／Digest 至 PACK，原始證據放受控 Evidence；必要時才版本化 Schema 遷移 | L2092-2100 |
| AD-16 | Reuse-first 被推成 Reuse-at-all-costs，或 Build-Minimum 無 Fit-Gap 就自建 | 自建須有缺口證據；導入外部工具也須比較維護、依賴、安全、退出成本 | L1997-2003、L1490-1500 |
| AD-17 | 把歷史 HOLD／CR 全清空或全部當現行待辦 | 以正式 supersession／disposition／current evidence 投影 Current Truth；保留歷史 provenance | L2822-2834 |
| AD-18 | 把研究、Schema 草案、施工 WP 或驗收草案當已實作／已 PASS | 來源狀態仍為 `LIMITED`／`RESEARCH_RCA_COMPLETE_WITH_RUNTIME_VERIFICATION_LIMITED`，提案待施工驗收 | L1234、L2296、L2445、L2447、L3082 |

## 6. CR_OPEN、衝突、治理負擔與落地順序

### 6.1 CR_OPEN／未完成裁決

以下為 R1 結尾列出的最新未完成清單（L474-492）；後續 R3～R5 均未提供新的修補完成證據，故不得因報告提出方案而自行關閉。

| 編號 | 項目 | 來源裁決 | 行號 |
|---|---|---|---|
| CR-01 | r8 主線 CI 故障 | **CLOSED**：最新 main CI 成功 | L478 |
| CR-02 | R2-P8 Runtime 原先 PLANNED | 本地實作完成；**保留宿主證據上限** | L479 |
| CR-03 | RCC 實際需求閉合 | **OPEN**：結構收據不能替代全部真實任務收據 | L480 |
| CR-04 | JIT 真實能力調用 | **OPEN**：已確認三處不存在參照 | L481 |
| CR-05 | TRC 工具實際下游消費 | **OPEN**：版本資格成立，真正消費鏈不足 | L482 |
| CR-06 | REA 逆向分析實戰 | **OPEN**：安裝完成，完整工作流成果未證實 | L483 |
| CR-07 | Evolution Dogfood | **PARTIAL**：兩項實質修補，效率／泛化量測不足 | L484 |
| CR-08 | 一次授權完整自主工程閉環 | **OPEN**：全域 Native E2E 實跑證據不足 | L485 |
| CR-09 | 歷史 Dogfood Runner 版本漂移 | **OPEN**：0.6.1／r7 常值仍存在 | L486 |
| CR-10 | 原始七大工程工具逐項閉合 | **UNVERIFIED**：不可用現行八工具替代原清單 | L487 |
| CR-11 | CNPGP 獨立規範 | **UNVERIFIED**：沒有可定位的獨立定義 | L488 |

**不可重列為本地 P0 阻斷者**：作品授權選擇、外部獨立評測、J5／宿主簽章依 Owner 既定政策為非阻斷可選（L492、L2205）。這只影響「是否阻斷本地施工」，不提供宿主真實性或全域完成證明。

### 6.2 使用者期待／來源裁決衝突與來源內部矛盾

#### A. 源內 User 主張 vs 來源裁決（須特別標示）

| ID | 衝突／表面矛盾 | 來源處理 | 判定 |
|---|---|---|---|
| UC-01 | 前輪 User 質疑「SBB 是否應在 Blueprint Compiler、為何在 FDE Stack」 | 來源回覆：原始正式選型確實是 FDE Stack；但 SBB 必須在 AMBP 研究／編制階段前置接入 Compiler；不是整體搬家，而是 FDE Core＋Compiler Entry 雙入口 | **期待被部分採納、部分修正**：採納「Compiler 必須前置消費」，否定「必須把整個 SBB 遷入 Compiler」（L1244、L1255、L1292-1305、L1335-1375、L1554-1564） |
| UC-02 | 前輪 User 要求「AMBP 不可縮小施工範圍或切片」 | 來源區分施工切片與最終承諾縮水：允許階段、分工、分批；禁止把切片當全部交付。只有最終 Committed Scope 不得縮 | **語義修正後採納**，不是全面禁止 Phase（L539、L603-608、L820-840、L1208-1209） |
| UC-03 | 前輪 User 要「一次授權自動做到全量完成」 | 來源要求同一授權內自動續作，但三輪、兩策略、預算、安全與外部權限界線不可突破；耗盡是 `PARTIAL/EXHAUSTED` | **有限制採納**：全量交付是唯一成功終點，不是無界執行（L364-366、L470、L980-982、L1195） |
| UC-04 | 前輪 User 要對照「整份藍圖＋本頁全部 CNPGP 有關內容」裁決全部落地 | 早期來源明示未找到可獨立定位的完整 CNPGP 定義，維持 `UNVERIFIED`；R5 只取得 CNPGP r6 五類實戰缺口作為 Dogfood，不是全部歷史 CNPGP 條文 | **未解衝突／證據不足**：可用五類實戰缺口建回歸，不可宣稱全部 CNPGP 原意已逐條閉合（L17、L417-418、L487-488、L2659、L2667-2675） |
| UC-05 | 前輪 User 要求高信心、不可用「如果／可能／須測試」回答 | 來源仍區分直接讀碼確認、靜態推論、未動態重現、未 E2E 與受限研究，拒絕把定位缺陷冒充修補有效 | **認識論衝突以證據分層解決**：語氣可以確定，事實不能超越證據；本報告沿用此原則（L22、L528、L1234、L1756、L2445、L3078-3086） |

#### B. 來源內部事實／證據衝突

| ID | 衝突或張力 | 來源證據與處理 | 狀態 |
|---|---|---|---|
| SC-01 | Owner U27／U28 全量交付要求 vs AMBP r10 只編三項階段目標 | 這是已確認的 Scope 遺失／重定義；需 FSOC 上游鎖住 | **未解，DEF-04**（L636-652） |
| SC-02 | r10 EDL 宣稱 `same_oracle=true` vs 報告腳本直接設定 True | 兩個真修補仍成立，但 Oracle 獨立前後比對的證據強度下降 | **證據強度衝突**（L327-343） |
| SC-03 | r10 八工具 8/8 Qualified vs 歷史原始「七大工具」 | 未逐一核對身分與替代裁決，不能以 8/8 關閉 7 項歷史要求 | **UNVERIFIED**（L415-419、L487） |
| SC-04 | CNPGP 藍圖要求 85／75／80 vs 同版 rubric 75／65／70，總結又稱全完成 | 下游配置非法覆寫權威 Oracle；審查者文字亦已否認達專業 Demo 門檻 | **確認衝突，DEF-12**（L2692-2740） |
| SC-05 | Current Truth 宣稱全完成 vs Coverage `formal_semantic_closure=false`、CR-01～31、失效測試路徑、覆蓋只列 R45～R57 | 需以 supersession／current evidence 鏈統一 Current Truth；不能用歷史名義掩蓋現況衝突 | **確認漂移，DEF-15**（L2822-2834） |
| SC-06 | Reviewer JSON 自填 fresh／read-only／independent vs 缺 subject/build digest、缺宿主隔離證據 | 自填旗標不是宿主證明；AES 僅部分做到 receipt 驗證，不能宣稱完整獨立已證實 | **未解，DEF-09**（L2772-2794） |
| SC-07 | 歷史 CR／HOLD 被說成 provenance vs Current Truth 尚可能視為待辦 | 來源明示「歷史 HOLD 不必然現行 HOLD；歷史 CR 不必然要重做」；須逐項 disposition，不是全部清除或全部重做 | **部分語義待裁決**（L2828-2834） |
| SC-08 | 前輪 r8 CI 失敗 vs 最新 main CI 成功 | 舊缺陷 CR-01 已關閉，不得把 12 項舊失敗繼續列當前缺陷 | **已由新證據解決**（L85-95、L478） |
| SC-09 | 早前「AES 只會 Evidence Dogfood」概括 vs r10 兩項真實程式修補 | 新證據推翻過度概括，肯定 Corrective Dogfood；但不提升為完整 Evolution Dogfood／全藍圖完成 | **已部分修正**（L289-358、L518-526） |
| SC-10 | `closure.py` 已有完整必要案例規則 vs `verify_accept()` 可直接局部接受 | 不是二選一：精確根因是正確的全量規則未接到唯一終局閘門 | **整合缺口，DEF-02**（L2492-2494、L2851） |
| SC-11 | 某些條文看似要求 100% 無人值守成功 vs 研究共識只是工程方向 | 來源明示不是學界已證實任何架構可 100% 無人值守完成所有任務；外部來源覆蓋亦有限 | **宣稱上限**（L1077、L1843、L2439） |
| SC-12 | 本次 R5 任務要求忽略「自動審批使用 OpenAI 模型」 | 來源明示排除該議題，只分析五類施工缺口 | **明示範圍排除，不是漏項**（L2476、L2659） |

### 6.3 治理過重風險與防止再膨脹

來源反覆指出 AES 自舉容易增加守衛、證據與治理，實際功能提升不足（L2165-2169）。已裁決的防膨脹條件如下：

1. **不新建全棧閉環 Plugin、不重做 0.9.0、不新增通用 Scheduler／Agent Runtime／第二 DB／第二 canonical writer**（L441-443、L1181-1185、L1211-1213、L2894、L2937）。
2. **Reviewer 定點使用**：只在 AMBP 全量編制完成、重大階段能力完成、Mission 最終結案三個必要檢查點啟動；低風險日常變更先用確定性檢查，第二檢查點可按風險調整深度（L774-784、L1193）。
3. **Reviewer 必須驅動修補**：不能只有 FAIL；每項確認缺陷要形成「來源→Outcome→失敗證據→責任面→Task→回歸」，既有授權內缺陷由 Main 自動送回（L786-798）。
4. **SBB 條件式 JIT、非全域無條件阻斷**：只有受技術決策影響的設計／施工／驗收節點須依賴相應 SBB；已有有效方案任務可正常進行；Quick／Standard／Deep 依規模選深度，不每次大型外部研究（L1506-1514、L2171-2197）。
5. **每個新增檢查須綁定真實失效模式**：必須能直接修復真實缺漏或防止錯誤結案；不能為每個欄位再新增一套管理系統（L1191-1200）。
6. **共享證據、不重跑相同工作**：同一有效 GPU Report 可支持多個 GPU 結果，但每個 PASS 仍需各自 assertion／量測對應；目標是防止形式證據，不是機械增加 100 次相同命令（L2964、L2802-2818）。
7. **領域重量測留在成熟領域工具**：AES 只維持通用不變量，不把 CNPGP 數字、Godot 特定指標或單一專案流程硬編碼成全平台規則（L2820、L3046-3060）。
8. **方案有落地成本排序而非已量測效能保證**：R2 的優先級是定性工程價值，係數／百分比提升未量測；來源拒絕虛構 ROI 或保證每題加速（L1187-1200、L2324、L2339-2341）。

### 6.4 落地順序

#### 來源各輪的優先清單

| 來源區段 | 優先順序 |
|---|---|
| R1 工程修補（L439-454） | `P0-1` 修 `capability_routing.py`／`loop_audit.py` 證據存在與語義；`P0-2` `closure.py`／`loop_audit.py`／RoundGuard DB 從真實驗收產生 Scope Completion；`P0-3` TRC 至真實 Consumer；`P0-4` AES Main／Native Plan 一次授權持續執行；`P0-5` EDL 同題重跑與量測；`P1-1` 去 Runner 版本漂移；`P1-2` SBB／REA 真實復用案例；`P1-3` 以真跑對照全部必要 Owner Outcome |
| R2 整合階段（L1091-1100） | `P0-A` FSOC／Source Freeze／Scope Preservation；`P0-B` Task Acceptance 與 Mission Acceptance 分離；`P0-C` Native FSAR 真實證據檢查；`P1-A` 依剩餘 Outcome 自動續作；`P1-B` Gap→RCA→修補→回歸；`P1-C` SBB／REA／TRC 真消費；`P2-A` 全量 Final Acceptance／Deliver；`P2-B` Evolution Dogfood 效益量測 |
| R4 SBB 修補（L1530-1543） | `P0` Compiler SBB 消費契約、SBB→Compiler→DAG 追溯、修無效證據定位；`P1` 確定性 Trigger／豁免、FDE 真使用、Reassess；`P2` AMBP 全量 Scope 審查整合 |
| R5 最新整合（L2997-3015） | `P0-1` OIRP／Compiler FSOC＋Oracle Lock＋血緣；`P0-2` `orchestrator.py` 完整案例集／Mission 守衛／Phase 分離；`P0-3` `closure.py`／`loop_audit.py` 禁自合成 ledger；`P0-4` Execute／Assure 執行溯源、assertion 綁定、FSAR；`P0-5` CNPGP Dogfood Fixture；`P1-1` 100 項語義證據契約與 R30 音訊／延遲／性能 Oracle；`P1-2` Current Truth／Supersession／失效路徑；`P1-3` 缺口自動續跑與回歸；`P2` Package／Deliver／CI／Readback |

#### 合併後的建議落地序列（依來源優先級綜合整理，不另創授權）

1. **先建立不可降級的權威基準**：在 OIRP／Compiler 落地 FSOC、Source Freeze、Owner 授權／例外血緣、Oracle Lock、衝突與 Current Truth；這是所有後續驗收的比較基準（L1093、L3003）。
2. **先堵住最危險的終局假完成**：修 `orchestrator.verify_accept()` 為交易式 Mission 守衛，全量必要案例相等、真實原始收據、語義證據、Review、blocking findings 全部成立才寫 `MISSION_ACCEPTED`；Phase／Task 與 Mission 分離（L1108-1116、L2966-2993、L3004）。
3. **拆掉自我確認證據**：把 `loop_audit` 結構投影限定在 `STRUCTURAL_PASS_ONLY`；`closure.evaluate_ledger()` 分 API 用途，只有實際驗收可授權終局（L2989-2993、L3005）。
4. **讓執行與審查證據可信**：FDE Execute／受控 Runner 產生 raw receipts；QA 彙整器只讀；Case-to-Assertion／量測綁定；FSAR 綁定 subject/build/oracle、由宿主落實唯讀；補 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`（L2762-2770、L2792-2794、L3006）。
5. **接回工具與 SBB 真實鏈路**：Trigger 獨立推導；Compiler 前置入口消費同一 SBB Core；Decision 投影 DAG／AC；TRC 追到真正 Consumer；REA 按需 JIT；修所有無效 ref（L1484-1526、L2032-2036、L2122-2136、L3005）。
6. **把修補接成有界自主續作**：以既有 Native Main／Plan／Orchestrator／RoundGuard 驅動剩餘 Outcome 迴圈；缺口自動生成 repair tasks、修完回歸重驗、不重置輪次策略；無 ready task／達上限持久化 `BLOCKED/PARTIAL/EXHAUSTED`（L935-982、L1096-1097、L3010）。
7. **以真實負載做永久回歸與效益量測**：把 D1～D5 建為 Fixture，執行 FS／SBB-AC／DF 三組案例與合法正向通過；修正老 Runner 版本漂移；對 SBB 減少自建／返工、時間、Token、成本、維護複雜度做同需求前後量測，但不虛構提升百分比（L3017-3044、L2326-2341、L452）。
8. **全量完成才封裝交付**：完整回歸、版本／Manifest 同步、乾淨安裝、Deliver、Readback；`P0` 與 `P1` 必須屬同一個完整施工任務，不能把 `P0` 完成當成整體升級完成（L3011-3013、L2263）。

**版本治理**：後續實際施工不可直接覆寫已發布的 AES v0.9.0、CNPGP v0.2.0 tag、Release 或歷史證據；應在新工作分支施工、發新版本，產出對應 bundle、plugin-dist、鎖定檔與可讀回交付證據（L3015）。本報告本身未執行上述施工，兩份最新研究的狀態仍是 `LIMITED`／`RESEARCH_RCA_COMPLETE_WITH_RUNTIME_VERIFICATION_LIMITED`（L1234、L2445、L3082）。

## 7. 最終抽取結論

1. **AES 0.9.0／r10 是實質升級，但不是藍圖全完成**：CI、Runtime、8 工具安裝資格及 2 項真實程式修補均成立，卻不足以證明全部 Owner Outcome 已真實閉合（L62-64、L289-321、L518-526）。
2. **中心根因是「局部可代替全局」**：局部 Acceptance 可令 Mission 終止（DEF-01），結構投影可自造全 ACCEPTED ledger（DEF-03），工具資格化可代替真實消費（DEF-08），原型標準可代替正式 Oracle（DEF-12），有檔案可代替語義證據（DEF-14）。這些共同被 RCA-06～08 的完成語義、權威溯源、語義／血緣三組缺口解釋。
3. **完成語義修補優先於增加 Reviewer**：必須先修 FSOC、Oracle Lock、Mission Acceptance Gate 與真實 ledger，再接 Native FSAR；Reviewer 必要，但不能單獨阻止局部完成污染全局終局（L599-624、L654-682、L2997-3015）。
4. **一次授權自主的正確終點是完整成果，不是無限迴圈**：在既有 Grant／RoundGuard／預算內自主研究、修補、續跑；耗盡、缺外部權限與真正安全邊界需如實停下，不得把階段成功或部分成果冒充 Mission 完成（L935-982、L2199-2205）。
5. **SBB 沒有整體放錯，錯的是未完成前置消費與真實消費閉環**：保留 FDE Stack 唯一 SBB Core，由 Compiler 透過薄入口正式前置使用，FDE 在施工與演化期再次消費、驗證與 Reassess；只改路由字串或複製 Runtime 都被否決（L1290-1305、L1611-1635、L1915-1950、L2106-2136）。
6. **正確解是整合升級，不是新增平台**：`FSOC + Authoritative Oracle Lock + Verified Execution Evidence + FSAR + Mission Acceptance Gate + Self-Repair LOOP` 全部接回既有 AES 薄控制面、三個 Companion Plugin、Native Main／Goal／Plan 與 RoundGuard（L3072-3077）。
7. **最嚴重的宣稱風險仍被來源自己正確隔離**：研究、靜態缺陷、Schema 草案、尚未動態重現、尚缺宿主簽章、尚無 Native E2E、尚未執行 Dogfood 回歸，必須各自保留狀態，不得串升為「已修補」或「已驗證」（L528、L1234、L1756、L2849、L3078-3086）。



