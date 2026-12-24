# T02 history-intent 全量分析報告

> **研究 lane：** history-intent（T02）  
> **來源目錄：** `source/歷史原始意圖／原意／討論／方案／報告／藍圖/`（唯讀）  
> **輸出邊界：** 僅寫入 `research/aes-ckrs-loop-rca-2026-12-24/lanes/history-intent/`；未修改產品、歷史文件或執行 git 操作。  
> **閱讀限制：** 本報告只重建歷史文件中的意圖、設計、要求與版本敘述，不替 Main 宣告最終全稱 verdict；凡涉及實際 repo、release、mount、測試真相，仍待 T04、T05 與 Main 交叉驗證。以下 S01–S19 為來源檔代號，完整路徑、bytes、行數與 SHA-256 見 §7 與 `source-index.json`。

## 0. 方法、覆蓋與證據分級

- **全量覆蓋：** 19/19 個 Markdown 檔，合計 2,617,438 bytes、40,847 行（`source-index.json`）。本 lane 逐檔解析所有行、章節、表格、程式碼區塊、Prompt/Response 分段與附錄索引；再全文核讀全部 27 組 Owner Prompt 及核心原始意圖、裁決、版本、驗收與反證段落。不是只 grep 少數關鍵詞。
- **claim 提取：** `claims.jsonl` 共 **262** 筆，每筆有 `id/file/line_start/line_end/theme/actor/claim/quote/authority/disposition`。所有 `quote` 均已以程式回查為指定行的原文子串（0 mismatch）。
- **權威分級：** `owner-explicit` 41 筆、`agent-proposal` 115 筆、`derived` 106 筆。`owner-explicit` 僅用於來源檔可見的 Owner Prompt 或直接 Owner 語句；AI 報告、設計建議、藍圖任務與研究者的重建論述分開標為 `agent-proposal` 或 `derived`。即使報告內以「Owner 明示」轉述（例如 AMBP turn 表），本 lane 仍保守標為 `derived`，避免把二次轉述升格為直接原話。
- **陳述狀態：** `explicit` 232 筆、`conflict` 25 筆、`inferred` 5 筆。`conflict` 不代表已判定哪一方錯，而是保留歷史中後續取代、相反版本敘述、Package 落點變更、或證據互相牽制的位置。
- **不冒充外部驗證：** 本 T02 不重新 fetch GitHub、不重跑 pytest、不掛載產品、不核對 live CLI；文內 Git commit、版本與 CI 乃來源文件中的陳述或引述。對「實際是否已升級、發布、測試、安裝」的結論，一律交給 T04/T05/Main。

### 證據強度用語

| 用語 | 本報告含義 |
|---|---|
| Owner explicit | 來源檔中直接可見的 Owner Prompt 原話；能證明「Owner 曾要求/詢問/抱怨什麼」，不自動證明某個產品版本已實作 |
| Agent proposal | AI 提出的設計、工作包、命名、版本線、責任邊界或工程裁決；須 Owner 正式採納及後續施工證據才可變規範 |
| Derived | 從報告轉述、原始碼讀回摘要、表格或多次資料交叉得出的重建／觀察；可作候選判斷，但不是新的第一手事實 |
| 衝突 | 同一主題在時間、版本、Package 落點或目標上不一致；保留兩側，不以較晚文件自動抹除較早 intent |

## 1. Executive findings

1. **Owner 對「AES 全棧」的範圍不是只有 AES 主體。** 2026-12-21 18:39 的 Owner Prompt 直接把「AES、AES-CKRS、AES-PA-ASES Blueprint Compiler、AES-PA-ASES FDE Stack」合稱 AES 全棧（S03:4274）；同一串對話早先也把 AES-CKRS 六能力、AES-PA-ASES 的 OIRP/CEE/AMBP、FDE 的 SBB/RCA/Execute/Assure/Deliver 全部列為 JIT 全棧能力（S03:21）。因此，任何只討論 AES 主體版本而忽略內鏈的設計，都至少在「全棧」定義上偏窄。

2. **12/17–12/19 的原始討論明確把 CKRS、Compiler、FDE 當成需要改造或升級的產品，而非僅是固定工具。** Owner 要求 SBB 在 AMBP 研究與編制時先做外部搜尋與技術准入（S09:729）；詢問把比較評測器解構為 Blueprint Compiler 的升級（S06:10）；詢問 FDE 的 RCA 是否用 CKRS、Compiler 是否依 RCA 修補 AMBP（S07:17-19）；並直接問是否整合 OIRP/AIKD/SBB/CEE 對「PA-ASES & CKRS」聯合升級（S04:17）。這些是 Owner explicit 的範圍證據。

3. **「各 Package 獨立版本、獨立升級」確實出現在設計中，但主要是 AI 建議，未見 Owner 逐字指定版本號。** 12/19 報告建議 PA-ASES 採獨立工程產品版本、CKRS 採獨立研究產品版本，使 CKRS 能獨立升級、PA-ASES 能獨立修補（S04:1651-1658），並維持兩個產品核心與三個 Skills-Plugin（S04:1261-1265、2372）。相對地，Owner 12/19 Prompt 問的是「是否要聯合升級」（S04:17）、整合後是否產出「新版 PA-ASES & CKRS」（S04:941），並非指定特定 SemVer。

4. **12/20 Owner 決策把施工落點轉到 AES repo，這不是 AI 擅自改規範，但造成明顯的「集中化」語意效果。** 報告引述 AMBP U09：Owner 將現版 PA-ASES 與 CKRS 凍結、複製進 AES_Workspace，命名 AES-PA-ASES 與 AES-CKRS，完成全域整合升級並產出完整可用新版 AES（S16:2627）；U12 要求保留 A/PA-ASES/CKRS 原始意圖、設計、需求、痛點、目標與 HOLD/license 邊界（S16:2631）。後續文件因此反覆寫「上游凍結、不回寫」（S17:49、S14:16），並把改動放到 AES 內部的 `aes-series/aes-pa-ases`、`aes-series/aes-ckrs`。

5. **「凍結副本」不是「禁止副本升級」，但多份後續藍圖把它實作成 CKRS/FDE/PA 的窄範圍或延後。** 既有 AMBP REQ-AES-018 明說 P-1 凍結不等於副本不可升級，後續仍可在副本另開 candidate branch/version，保留 baseline identity/inventory（S16:2654）。然而同時可見「兩個 PA plugin 不變」（S16:220）、「FDE 不變」（S10:112）、「CKRS v0.5.0 pin 不改」（S14:587）、「CKRS 只 reuse，除真缺陷外才改」（S12:573）等限制。這組並存條款是本題最核心的語意張力：**不是完全排除內鏈升級，而是把內鏈升級降為候選分支、薄 reference、conditional gap fix 或 separate CR。**

6. **最清楚的階段性「只動 AES/CKRS 封裝、Compiler/FDE 未升版」快照出現在 2026-12-21 下午。** 報告列 0.6.0→0.6.1 為 AES CEE 退役 claim 邊界硬化、AES-CKRS 0.5.1→0.5.2 為 metadata/packaging/tree binding、AMBP 維持 r7 未升版，而 Blueprint Compiler 維持 0.3.5「未升版」、FDE Stack 維持 0.1.1「未升版」（S03:997-1002）。工具鏈覆蓋表又見 CKRS 0.5.2 本地/遠端不一致、Compiler 0.3.5 與 FDE 0.1.1 已安裝（S03:1350-1352）。此快照支撐「AES 主體與 CKRS 封裝先走、Compiler/FDE 暫時落後」的候選判斷，但只是一時點。

7. **重要反證：同一天稍晚，內鏈 Package 版本已全部出現上移。** 2026-12-21 晚間對 AES 0.9.0/r10 的讀回列 AES-CKRS 0.6.0、Blueprint Compiler 0.4.0、FDE Stack 0.2.0（S02:74-76、1667-1670）；AES 0.7.0/r8 的候選藍圖基線也列 Compiler 0.4.0、FDE 0.2.0、CKRS 0.6.0（S17:10）。故不能宣稱「內鏈從未升版」或「始終只升 AES 主體」。真正尚待驗證的是：這些版本增量的內容、獨立性、發布、掛載、測試與是否承接原始完整意圖。

8. **CKRS：有明確被要求的獨立升級面，但後期 intent 被收窄。** 正向證據包括 12/19 聯合升級 PA-ASES & CKRS（S04:17）、AES-CKRS 候選承接 AIKD/Knowledge Search/Research/Technical Investigation/Evidence/RCA 六能力（S13:9、159）、在 CKRS candidate 規劃 AIKD references 與 C08 RCA mapping（S13:543、545），以及實際研究環境掛載 CKRS 0.7.0、但產品 pin 仍 0.6.0 的 mismatch（S12:15、S12:13）。反證包括 12/20 Owner 指定 v0.5 整合基線且 0.6.1/0.6.2 僅失敗反例（S16:2626）、AMBP REQ-033 對 AES-CKRS candidate 只允 read-only handoff、不改 v0.5 research core（S16:2669）、以及 12/22 藍圖把 CKRS 全數列 reuse、只 modified if true demonstrated defect（S12:573）。候選判斷：**CKRS 的獨立 Package/版本確實曾有升級動作；但「完整 CKRS 知識核心聯合升級」在後期已被降為 shared reuse、handoff 與缺口修補，不能以版本號上移直接當作原意已全部落地。**

9. **Blueprint Compiler：在原意中是主要承載體，版本有上移，但完整功能升級未證。** SBB 原始 AI 建議把 Compiler 升級為前置設計入口（S01:33、S12:87）、OIRP 報告提議 Compiler 接 OIRP 並新增 strict adapter（S11:344、425）、CEE 直接定位為 Compiler 升級（S06:10、45、1192）、RCA 報告要求 Compiler 接 RCA-to-AMBP handoff 並用既有 REVISE（S07:451、1661-1662）。版本讀回為 0.3.4（S14:62）→0.3.5（S03:1001）→0.4.0（S17:10、S02:75），且 12/22 藍圖仍要 modify PA compiler/oirp（S12:570）。但 PA series candidate diff 曾不含 Compiler/skills/builder（S14:65），OIRP/CEE 等在 REQ-AES-036 仍列 P8/另案 PLANNED（S16:2672），研究也承認未對 Compiler 0.4.0 全部內部程式做動態追蹤（S02:1456）。候選判斷：**Compiler 並非被放棄，但「只升到一個版號」與「原始 OIRP/CEE/SBB/RCA 接線完整落地」之間仍有未證落差。**

10. **FDE Stack：SBB 與 RCA Specialist 的產品承載、以及 Assure/Deliver 強化都被要求；後期有版本上移但部分升級屬條件式或未驗收。** 12/17 整合研究把 Standalone SBB 納入 FDE Stack，並要求 Compiler 前置使用 SBB（S09:2293、2922、2944）；12/18 RCA 報告建議 fde-rca/native agent 並保留 FDE 工程生命週期（S07:451、1167、1238、1797）；12/21 藍圖要求 PA FDE SBB/RCA/Assure/Deliver 強化（S14:302-320）。但最早的 CEE 計畫明說 FDE 與 PA core 不預設升版、T03「FDE 不變」（S10:7、112）；12/21 下午 FDE 0.1.1 尚未升（S03:1002），晚間則見 0.2.0（S02:76、S17:10），12/22 仍規劃 FDE skill/assure/execute 修改（S12:571-572）。候選判斷：**FDE 有後續增量與版本上移，反駁「完全未動」；但「完整 SBB 全生命週期、RCA、Assure/Deliver 升級已驗收」未由歷史文件證實。**

11. **第二條語意漂移是治理與資格目標的縮窄：由「可比較有效性／正式資格」轉向「單人私用可實際交付」。** Owner 早先要求比較原生與前版的評測契約（S06:10），12/19 文件仍把「1+1>2」列為正式驗收目標（S04:2960、5624）；但 12/20 報告引述 Owner 撤回相對優勢需求與驗收、CEE 改描述性（S16:2630、84）。12/21 Owner 抱怨只有治理加重而無能力改善（S03:856）、Selected≠Installed（S03:862）、抱怨外部評測、J5/宿主簽章等 HOLD 很困擾，明示個人/社群私用（S03:4274），並要求一次授權完整 LOOP（S03:3005）。這使 12/21–12/22 藍圖轉向 FSCL/FSOC/FSAR、bounded autonomy 與 private/community nonblocking external holds（S12:11、S12:336-344、S17:71），而非全面正式產品資格。

12. **證據上限：** 本報告能高信心證明的是「歷史文件如何陳述意圖、設計與版本」，不能單獨證明實際 repo 中哪一方已實作、哪些 commit 是正式 release、或因果判級。S16:725、S17:580、S12:1113、S14:587 均自記 FAIL-CLOSED 或 NOT_RUN；S02:1456 也明文保留未做完整動態追蹤。Main 不宜把本 lane 的候選判斷直接升為最終全稱 verdict。

## 2. 意圖／原意／痛點／選型／目標／要求矩陣

| 維度 | Owner explicit／直接線索 | AI 報告重建或設計提案 | 關鍵 locator | 候選判讀 |
|---|---|---|---|---|
| 原始意圖（總目標） | 自然語言目標、全棧 LOOP、一次授權、非工程單人 Owner；不是只求文件完成（S03:3005、S03:4274） | 重建為「自然語言→有界自主閉環→真實驗證→同 digest 私人交付」；AES 從原始材料到驗收報告（S19:21、S15:16） | S03:3005；S03:4274；S19:21；S15:16 | 目標是可用成果與自主收斂，不是治理量本身；與 S16:2625 的早期角色分工並存 |
| 原意／升級範圍（內鏈） | 12/17 SBB 要協作 CKRS+Compiler 且 AMBP 前使用（S09:729）；12/17 CEE 是 Compiler 升級（S06:10）；12/18 RCA 問 Compiler 修 AMBP、FDE 用 CKRS（S07:17-19）；12/19 要聯合升級 PA-ASES & CKRS（S04:17） | 12/19 提雙核心獨立版本、兩個核心產品、三個 Plugin；12/21 改為 AES coordination + PA/CKRS candidate series（S04:1651-1658；S16:750-752） | S09:729；S06:10；S07:17；S04:17；S04:1651-1658 | 「內鏈是範圍一部分」有 Owner explicit 支撐；「各自升到某 SemVer」主要是 AI 建議 |
| SBB 原意與邊界 | 原本預估在 Compiler、質疑為何在 FDE（S01:10；S02:1244）；要求 AMBP 前先搜尋與准入（S09:729） | 為了生命週期先放 FDE，但必須前置接入 Compiler；單一核心、雙入口、三階段（S09:2293、2944；S01:33、236；S02:1617） | S01:33、120、236；S09:2293、2944；S02:1617 | 產品承載在 FDE 可成立；設計期強制入口缺失是可定位的意圖—實作缺口 |
| OIRP／AIKD 原意保真 | 問從大量交錯文件提取原意、設計升級原意、需求痛點目標的要求；問 AIKD 是 CKRS 支線或獨立 Plugin（S08:1052、1695、3168、3714） | AIKD 先獨立 Skill Plugin 後被建議改為 CKRS Capability Pack；OIRP 從 CKRS 建議修正至 Compiler 兄弟 Skill（S08:1112、1596、2509、3114；S04:1261-1265；S11:344、425） | S08:1695、3168、4518；S11:344、425；S04:1261-1262 | 對「保真能力」有共同需求；對「OIRP/AIKD 歸屬哪個 Package」曾多次改案，屬 AI 設計漂移 |
| CEE 比較評測 | 要求把評測器/契約做成可復用 Skill 作為 Compiler 升級（S06:10） | 抽離 CKRS r5、Compiler 內加 comparative-evaluation、四 PACK 投影、復用 Native/Promptfoo/Inspect、不建新平台（S06:45、246、324、420；S10:13、43） | S06:10、45、246、324；S10:13、43、112 | 12/17 明確以 Compiler 升級提出；後為描述性 CEE，且 12/20 撤回相對優勢（S16:2630） |
| RCA Specialist | 問 FDE 是否真 RCA、Compiler 能否依 RCA 修 AMBP、是否用 CKRS（S07:17-19、648） | 建薄型 fde-rca + native rca_investigator + RCA-to-AMBP handoff，復用 CKRS C08 與 Compiler REVISE（S07:451、491、1167、1238、1797） | S07:17-19、648、451、1797 | 要求由「工作流描述」升級為「跨 Package 接線」；但歷史文件自認端到端未證 |
| 痛點：重複造輪/技術過時 | SBB 詢問原始搜尋/准入與避免重造（S09:17、729） | 建立 SBB 五原則、Discovery vs Qualification、Promotion Rendezvous、Named→Selected→Qualified→Active（S09:195-241、331、386） | S09:17、195、331、386；S01:49 | 原意是把避免重造變成生命週期機制，不只網路搜尋 |
| 痛點：治理稅/只加守衛 | Owner 抱怨 Dogfood 只加重治理、無能力提升（S03:856）；治理引發 HOLD 困擾（S03:4274） | CKRS RCA 改薄後驗；12/19 反思雙核心易變重治理；12/21 改 FSOC/FSAR 與 EDL 實質修補（S05:4、37；S04:3336；S02:597、804） | S03:856；S03:4274；S05:4；S04:3336 | 反覆出現「治理應服務成果」要求；是驅動意圖演變的核心痛點 |
| 痛點：Selected≠Installed／假完成 | Owner 指出選型與已安裝脫節、無安裝截止閘門（S03:862）；指出 R2-P8 長期未實作（S03:1958） | TRC 逐工具義務與 deadline、FSOC/Mission Acceptance、禁止 partial-as-final、RCC 真 ledger（S02:804-864；S17:188-192、231-240） | S03:862、1958；S17:188-192；S02:804-864 | 痛點同時涉及工具落地、範圍縮小、版本升級與完整能力未收斂 |
| 技術選型 | 要求整合 OIRP/AIKD/SBB/CEE、復用成熟工具、Native-first（S04:17；S03:4274） | 復用 Native Goal/Plan/Subagents/worktrees、OpenSpec、pytest、Promptfoo/Inspect 按需；拒絕第四 core、第二 scheduler、新 runtime（S06:232-246；S16:188、201；S04:3330） | S06:232-246；S16:188、201；S10:13 | Native-first/reuse-first 高度一致；對獨立 Plugin 或整併封裝則多次轉向 |
| 目標：完整全量交付 | 一次授權跑完整 LOOP、不得縮小最終範圍、拒絕切片冒充全部（S03:3005；S02:539） | FSOC（承諾/執行/驗收分離）、FSAR、Mission Acceptance 交易式守衛、三輪 bounded loop（S02:804-864；S12:11、190-231；S04:4194） | S02:539；S03:3005；S12:190-231；S04:4194 | 後期目標由「更多步驟」轉為「不可縮 scope + 真正成果驗收」 |
| 要求：證據與寫入權威 | 非工程 Owner、個人/社群私用、不要每次重複技術操作（S03:4274；S03:3005） | 單一 Main canonical writer；Maker/Reviewer/Verifier 分離；同 subject/digest；exact-set/raw；不改 Oracle；正式外部簽章分離（S19:29-30；S07:1167；S16:194-198） | S19:29-30；S16:194-198；S07:1167 | 角色/權威邊界穩定；但「正式資格 vs 私人可用」的適用性在 12/20 後調整 |
| 要求：內鏈獨立升級 | Owner 只直接說聯合升級 PA-ASES & CKRS 與全棧能力（S04:17；S03:21） | AI 提「PA-ASES Version/CKRS Version 獨立」；12/20 後又寫「上游凍結」「CKRS 只 reuse」「FDE 不變」（S04:1651-1658；S16:2627；S12:573；S10:112） | S04:1651-1658；S04:17；S16:2627；S12:573 | 原意與後期實作範圍存在張力；不能化約成單一全稱命題 |
| 要求：不新增總控/平行系統 | Owner 全棧四元件（S03:4274），未要求第五 Plugin | 多份藍圖一致拒絕第四產品核心/新 scheduler/第二 runtime；OIRP/AIKD/SBB/CEE/RCA 原則上不獨立成產品（S04:2377；S16:188；S14:18、162） | S03:4274；S04:2372-2378；S14:18；S16:188 | 「不新增 Plugin」與「內鏈 Package 要升級」可並存：應是既有三個核心 Package 的內部升級 |

## 3. 依時間的意圖演變

> 下列時間依來源檔的 Prompt 時間戳、文件名日期、報告中的 commit/版本敘述整理。文件名日期或報告推論日期未與 Prompt 時間一致時，採「文件中明示的最早可定位時間」並保留不確定。

| 時間（文件所述） | 事件／Prompt | 意圖或設計變化 | Locator |
|---|---|---|---|
| 2026-12-17 08:59–10:13 | AIKD 原意／包裝／CKRS 重疊 | Owner 先要求溯源 AIKD，再問應做獨立 Plugin/Profile/Stack、是否與 CKRS 重疊、是否把 AIKD 納入 CKRS Stack；AI 由「六 Skills」收斂到 CKRS Capability Pack | S08:18、1052-1053、1695、2509、3114 |
| 2026-12-17 09:39–19:30 | SBB 原意→獨立 Plugin→併入 FDE | Owner 要求查明 SWOF-SBB 原意並先做單純 Plugin，且 AMBP 研究編制時先用 SBB；同日再問直接併入 FDE，AI 改推「Standalone Capability, Integrated Plugin」，但保留 Compiler 前置入口 | S09:17、729、1989、2293、2956、2944、3874 |
| 2026-12-17 21:09 | CEE 提問 | Owner 要將比較評測器/契約抽為 Compiler 升級 Skill；AI 推同外掛兄弟 Skill、復用 Promptfoo/Inspect、E0–E3，不建大型平台 | S06:10、45、246、324；S10:7、13、112 |
| 2026-12-18 08:49–09:50 | OIRP、Compiler×AIKD/CKRS、RCA Specialist | Owner 連問大型文件原意重建、Compiler 是否能協用 AIKD/CKRS、FDE RCA 是否用 CKRS、Compiler 依 RCA 修 AMBP；AI 提 OIRP 入 Compiler、RCA-to-Blueprint Handoff、fde-rca/native agent | S11:10、316、425；S08:3168、3714；S07:17-19、648、451、1797 |
| 2026-12-18 | CEE 藍圖 | CEE 藍圖 FAIL-CLOSED，設計方向為 Compiler 內 comparative-evaluation，經既有 FDE 驗收；所有項目 NOT_RUN | S18:3、5、415、521 |
| 2026-12-19 12:03–14:28 | 聯合整合→雙核心 Stack→全棧 LOOP/命名 | Owner 要聯合升級 PA-ASES 與 CKRS；AI 選雙核心三 Plugin、OIRP→Compiler、AIKD→CKRS、SBB/RCA→FDE；後續追問新實物、命名、全棧 LOOP 與 1+1>2；AI 提獨立產品版本、九階段工程路線，並自承多項建議未核准 | S04:17、941-942、1651-1658、2960、4194、4196、5435-5479、5558 |
| 2026-12-19 | A0 全域整合藍圖 | 兩 Repo additive 微重構方向，CKRS 主線讀回 v0.6.1、實際掛載 0.5.0；規劃 PA 與 CKRS 兩邊 candidate delta；整體 FAIL-CLOSED | S15:10、13、540、558-564、484 |
| 2026-12-19 | CKRS 薄層 RCA | CKRS 以 thin posthoc 合併 main 並發 r5-thin，「非 MUSE core 零改動」；全套 JIT+ 勝原生為 INSUFFICIENT | S05:4、21、27-28、37 |
| 2026-12-20（後續報告引述） | Owner 裁決／凍結上游 | Owner 指定 CKRS v0.5 為整合基線、0.6.1/0.6.2 僅反例；凍結 PA-ASES 與 CKRS 並複製進 AES_Workspace 為 AES-PA-ASES/AES-CKRS，所有新建/升級集中 AES；撤回相對優勢需求，CEE 改 DESCRIPTIVE_ONLY；P-1 凍結不等於副本不可升級 | S16:2626-2631、2630、2654；S14:16、98 |
| 2026-12-21 16:09 | AES 全棧自主閉環 × Dogfood × REA × JIT | Owner 要四項升級；報告基線 AES 0.6.0、Compiler 0.3.5、FDE 0.1.1、CKRS 0.5.1；建議以 AES 0.6.0 為主體擴充，不造四個平台 | S03:17-21、163-185、129 |
| 2026-12-21 16:24 | Dogfood/Selected≠Installed 追問 | 最新為 AES 0.6.1、AES-CKRS 0.5.2、AES-PA-ASES test-only；AMBP r7 未升，Compiler 0.3.5/FDE 0.1.1 未升；CKRS 0.5.2 本地/遠端不一致 | S03:856-862、997-1002、1350-1352 |
| 2026-12-21 17:29–18:39 | R2-P8、非工程單 Owner、四元件全棧 | Owner 追問 R2-P8 長期 PLANNED、要求一次授權完成全流程、定義四元件 AES 全棧並抱怨外部 J5/評測 HOLD 與功能缺口靜默；AI 診斷治理適配與需求收斂雙缺口 | S03:1958、3003-3007、4274；S04:3336 |
| 2026-12-21 晚間（r8 藍圖） | AES 0.7.0/r8 閉環藍圖 | 基線已見 Compiler 0.4.0、FDE 0.2.0、CKRS 0.6.0；仍寫上游凍結不回寫，同時允許 PA/CKRS series 僅真缺口 additive；G6 要求 AES/PA/CKRS 全適用回歸 | S17:10、49、515-516、531 |
| 2026-12-21 22:49–23:33 | AES 0.9.0/r10 鑑定、FSOC/FSAR | 最新讀回 CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0、main 1dcf9df、CI success；但完整真實執行閉合、能力消費、工具消費與原生自主施工仍不足；Owner 要求禁縮 scope、LOOP 型 AMBP | S02:64、74-76、538-540；S02:597、804-864 |
| 2026-12-22 00:27–01:22 | SBB 歸屬／SBB-LI／CNPGP RCA | Owner 問 SBB 是否放錯 Compiler；AI 鑑定 FDE 歸屬可保留但 Compiler 前入口缺；提出單一核心雙入口三階段；隨後 CNPGP 五類缺口促成 FSOC/FSAR/Mission gate；12/22 藍圖基線 0.9.0/r10、CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0，CKRS 列 reuse only | S01:10、33、236；S02:1244、1617、3074；S12:11-15、87、570-573 |

## 4. 明確、推論與衝突

### 4.1 Owner explicit 的明確要求（可直接引用）

- 全棧能力範圍包含 AES-CKRS 六能力、AES-PA-ASES 的 OIRP/CEE/AMBP、FDE 的 SBB/RCA/Execute/Assure/Deliver，並避免孤兒能力（S03:21）。
- AES 全棧四元件為 AES、AES-CKRS、AES-PA-ASES Blueprint Compiler、AES-PA-ASES FDE Stack（S03:4274）。
- SBB 要在 AMBP 研究與編制時先做外部既有能力搜尋、技術准入、優先復用與避免重造（S09:729）。
- 想把比較評測器/契約做成可復用 Skill，作為 Blueprint Compiler 的升級（S06:10）。
- 問 FDE 是否具實質 RCA、Compiler 能否依 RCA 修 AMBP、現有 RCA 是否用 CKRS（S07:17-19）；並問是否導入與 CKRS 協作的 RCA 專職工具位（S07:648）。
- 問是否整合 OIRP/AIKD/SBB/CEE 並對 PA-ASES & CKRS 聯合升級（S04:17）；問整合後實物是否為新版 PA-ASES 與 CKRS（S04:941-942）。
- 一次授權完成「研究資料→編制 AMBP→施工/安裝工具鏈→實跑/檢測/審查→研究→RCA→修補迭代→回歸→驗收」全棧 LOOP（S03:3005）；禁止把內部切片當成全部交付（S02:539）。
- 反對只加重治理而沒有實質能力改善（S03:856）；指出 Selected≠Installed、無逐工具安裝義務/截止閘門（S03:862）；要求把 R2-P8 長期未實作當工程缺口處理（S03:1958）。
- 非工程單人 Owner、個人/社群私用；抱怨外部獨立評測、J5/宿主簽章等 HOLD 與阻斷很困擾（S03:4274）。

### 4.2 Derived／AI 重建，不應冒充 Owner 逐字指令

- 「Owner 只需自然語言目標與約束；AES 執行研究、蒸餾、AMBP、施工、RCA、修補、回歸、驗收」是對多輪 Prompt 與 AMBP turn 的重建（S15:16、S19:21），不是單一 Owner 原句。
- SBB 五原則（Search-Before-Build、Reuse-First、Capability-Before-Brand、Build-Minimum、Reuse-with-Exit）是 AI 從 SWOF 原設計交換重建的意圖（S09:195-241）；其中原始提問被引述為對推薦時效、GATE 防飄移、候選升格的關切（S09:114、126、132）。
- AIKD 八層原意、最高覆蓋、來源替代、降低反覆校正等，多為 AI 研究報告的綜合定義或早期 Owner 文件轉述（S08:197-263）；要當 Owner 原意需另核原始 AIKD ZIP，本 corpus 只提供轉述。
- CEE 的 E0–E3、八能力、Promptfoo/Inspect 選型、V01–V09、檔案結構均明示是 AI 工程設計建議，未升格為 Owner 定案（S06:1298；S10 全篇為 CANDIDATE_PLAN）。
- OIRP 七能力、十類原意 atoms、與 AIKD/CKRS 八階段是 AI 對缺失能力的設計方案（S11:316-369；S08:4124-4184），不是既有產品已安裝功能。
- RCA Specialist 的 fde-rca/native agent、R0–R3、RCA-to-Blueprint Handoff 均是 AI 提案（S07:1661-1671；S08:4518）。
- 12/22 SBB-LI、SBB-LI、FSOC、FSAR 等名稱與 20/45 項測試是報告候選方案，不是 Owner 已批准的新版規範（S02:2447；S12:1113）。

### 4.3 衝突與張力（保留兩側）

| # | 衝突／張力 | A 側證據 | B 側證據 | 本 lane 處理 |
|---|---|---|---|---|
| C1 | 聯合升級 PA-ASES & CKRS vs 將所有升級集中 AES | Owner 12/19 問聯合升級 PA-ASES & CKRS（S04:17）；AI 建兩個新產品（S04:1373-1421） | 報告引述 Owner 12/20 凍結 PA/CKRS、複製進 AES、所有新建/升級/修補集中 AES（S14:16；S16:2627） | 屬較晚 Owner 決策對施工落點的變更；不等於取消內鏈原意，因為 U12 明示保留原始意圖/需求/目標（S16:2631） |
| C2 | 兩產品獨立版本、獨立升級 vs 上游凍結／系列接班 | AI 建議 PA-ASES Version 與 CKRS Version 分開，CKRS 可獨立升級（S04:1651-1658） | 上游 PA/CKRS repo 凍結不回寫、只在 AES series candidate 修改（S17:49、515-516；S14:587） | 候選判斷：獨立產品版本理念被「AES repo 集中＋系列副本」取代施工位置；是否仍保留獨立 SemVer 與 release 未由文件證明 |
| C3 | 在 CKRS 新增 AIKD/AIKD refs/OIRP 能力 vs CKRS 只 reuse | 12/19 A0 規劃 CKRS AIKD additive、research source-to-prose reference（S15:558-559）；AES-CKRS 藍圖 C04/C06 規劃 AIKD/C08 maps（S13:543、545） | 12/22 藍圖把 CKRS 列 reuse，只有真缺陷才改（S12:573）；REQ-033 只允 read-only handoff、不改 v0.5 research core（S16:2669） | 文件層語意收窄可定位；是否因 Owner 12/20 決策而正當，須 Main 結合 CR／AMBP 驗證 |
| C4 | 比較效益／1+1>2 vs 撤回相對優勢 | 12/17 Owner 要與原生/前版有效比較（S06:10）；12/19 將「1+1＞2」列正式效益驗收目標（S04:2960、5624） | 12/20 報告引述 Owner 撤回相對優勢需求、驗收與承諾，CEE 只 DESCRIPTIVE_ONLY（S16:2630、84、233） | 後期 Owner 決策明顯 supersede 先前 AI 驗收目標；舊藍圖仍留舊文字，屬歷史衝突 |
| C5 | SBB 最初獨立 Plugin vs 直接併入 FDE vs 原本應在 Compiler | AI 首輪推 Standalone SBB，次輪明確自我修正（S09:2922-2924）；Owner 問合併入 FDE（S09:1989、2956）；Owner 原預估在 Compiler（S01:10） | 12/17 後期與 12/19 改為 SBB 核心在 FDE、Compiler 前置使用、不建獨立 Plugin（S09:2293、3874；S01:33） | 產品承載共識偏向 FDE；但「Compiler 前置」是更早 Owner 要求，不能因封裝選擇而消失 |
| C6 | OIRP 應在 CKRS vs 應在 Compiler | 12/19 首輪把 OIRP 放 CKRS 語義研究能力、CEE 共用（S04:474、477） | 12/19 次輪產品表改 OIRP 與 CEE 進 PA-ASES Blueprint Compiler、AIKD 進 CKRS（S04:1261-1264）；OIRP 報告也把 OIRP 定位 Compiler 前置（S11:316-320） | AI 同一日自我修正；Owner 未逐字裁決 Package 法位，屬 agent-proposal 級別變更 |
| C7 | 12/21 下午內鏈未升版 vs 同日晚間與 r8 基線內鏈已升版 | Compiler 0.3.5 未升、FDE 0.1.1 未升（S03:1001-1002）；FDE 不變（S10:112） | 晚間讀回 CKRS 0.6.0/Compiler 0.4.0/FDE 0.2.0（S02:74-76）；r8 藍圖基線同（S17:10） | 兩個都是文件明示觀察；支持「有時序落差」，不支持「始終只升 AES」 |
| C8 | CKRS 獨立產品/版本 vs live mount 與產品 pin 不一致 | 12/22 藍圖產品 pin CKRS 0.6.0、要求 standalone（S12:13、S13:587）；Owner 提示掛載 CKRS 0.6.0（S02:1571） | 同一藍圖研究 runtime 實際掛 ckrs@0.7.0，指定 0.6.0 CLI 未掛載（S12:15）；CKRS 只 reuse/不改 core（S12:573） | 直接顯示 live binding 與文件產品 pin 不同；T04/T05 必須核對 mount 與 release receipt，不以 0.7 研究 runtime 充產品升級 |
| C9 | 完整治理／正式資格 vs 私人可用、非阻斷外部 HOLD | 12/19 藍圖、CEE 藍圖要求正式資格、release fail-closed、J5 待簽（S15:484；S18:521） | Owner 12/21 抱怨外部評測/J5 等 HOLD 困擾，明示個人/社群私用（S03:4274）；藍圖改 external eval/J5 nonblocking（S12:336-344） | 屬用途適配與治理優先序變更；不能把正式資格 false 當作功能已實作，也不能把所有私用 HOLD 當必要阻斷 |
| C10 | 12/19 藍圖 CKRS 0.6.1 主用 vs 12/20 CKRS 0.5 唯一基線 | S15:13 讀回 CKRS main v0.6.1、實際掛載 0.5；A0 版本裁決 | S16:2626 引述 Owner 決策 CKRS v0.5 為整合基線、0.6.1/0.6.2 失敗反例；S13:51、74 | 已由較晚 Owner 決策取代，屬衝突而非中立淘汰；舊藍圖不得再作 current pin |

## 5. CKRS、Blueprint Compiler、FDE Stack 各自是否被要求獨立升級

> 回答方式：把「是否被原意要求」「文件可見的升級／版本動作」「實際落地是否成立」分開，不把其中一項替代另一項。以下判斷皆為候選，不替 Main 作最終全稱裁決。

### 5.1 CKRS

| 問題 | 證據 |
|---|---|
| 是否被原意要求升級？ | **有，但強度分層。** 12/19 Owner 直接問對 PA-ASES & CKRS 聯合升級（S04:17）；AI 建議 CKRS 獨立產品版本、可獨立升級（S04:1651-1658）；12/19 藍圖在 CKRS 規劃 AIKD additive、Source-to-Prose/NRTV reference、Technical Investigation RCA mapping、CI/extension changes（S15:558-564、535-565）；AES-CKRS 藍圖以六能力承載 AIKD/Knowledge Search/Research/Technical Investigation/Evidence Verification/RCA Provider（S13:9、159、543-545）。 |
| 可見的升級／版本動作 | 12/19 報告讀回 CKRS main v0.6.1、session 0.5.0（S15:13、58-60）；12/20 被 Owner 指定回 v0.5 基線（S16:2626）；12/21 下午 CKRS 0.5.1→0.5.2 僅 metadata/packaging/tree binding（S03:998），同日又見 CKRS 0.6.0（S02:74；S17:10）；12/22 研究 runtime 實際掛 0.7.0、產品 pin 0.6.0（S12:15、13）。 |
| 是否曾被要求「獨立」？ | **產品獨立性被反覆保障：** CKRS 保持 standalone、不依賴 PA runtime、不改 PA/AMBP（S04:1451；S09:2483；S13:159；S16:197、2646、2669）。但後期的「獨立」愈來愈偏「保持獨立運行／唯讀 handoff」，不一定是「獨立完成全套新能力升級」。 |
| 反向／收窄證據 | 12/22 藍圖把 CKRS 列 reuse、僅真缺陷修改、既有 tree 保留至另案升級（S12:573）；REQ-AES-033 只允 AES-CKRS candidate 加 read-only handoff、不改 v0.5 research core（S16:2669）；AIKD 不再獨立 Plugin、改 CKRS Capability Pack（S04:1449、S08:3114），但後期只落在 reference/candidate；CKRS RCA 報告更以「非 MUSE core 零改動」結案薄層（S05:21）。 |
| 候選判斷 | **不能說 CKRS 完全未升級**：有封裝、版本、metadata/tree、候選 reference 與 RCA/研究接線變動，且研究 runtime 甚至到 0.7.0。**也不能說原 12/19 要求的新版 CKRS 知識核心聯合升級已完成**：後期文件明確把 CKRS 降成 reuse/read-only handoff/conditional defect fix，且 12/22 藍圖自身標 FAIL-CLOSED、未施工。語意漂移候選等級：**中高（有直接意圖收窄語句，但被 Owner 12/20 集中化決策部分正當化）**。 |

### 5.2 Blueprint Compiler

| 問題 | 證據 |
|---|---|
| 是否被原意要求升級？ | **是，且是多條原始設計的共同交會點。** CEE：把比較評測器/契約做成 Compiler 的升級（S06:10、45、1192）；SBB：AMBP 研究編制前要 SBB，並在 Compiler DISCOVERY 與 COMPILE 間加技術決策檢查（S09:729、2553、2561；S01:33、236）；OIRP：把原意重建接在 Compiler 前段，新增 OIRP skill/ref 與 strict adapter（S11:344、425；S08:4528）；RCA：Compiler 應接 RCA-to-AMBP handoff，依確認根因做 REVISE（S07:17、451、491、1238、1661-1662）；12/19 歸屬表也把 OIRP/CEE 放在 Blueprint Compiler（S04:1261、1264）。 |
| 可見的升級／版本動作 | Compiler 基線見 0.3.4（S14:62；S10:19）→0.3.5 未升版（S03:1001、1351）→0.4.0（S17:10；S02:75；S12:13），Owner 12/21 深夜 Prompt 列掛載 0.4.0（S02:1571）；12/22 藍圖仍規劃 modify PA compiler/oirp/sbb 入口（S12:570-571），REQ-AES-036 仍把 OIRP sibling skill 等列 P8/另案 PLANNED（S16:2672）。 |
| 是否要求「獨立」？ | 沒有要求成為新 Plugin；AI 主張在既有 Blueprint Compiler 外掛內新增同外掛 Skill 或 reference（S06:324；S10:13；S11:320-344），並維持兩 PA Plugin 不改 identity（S14:18、160-162）。獨立性在此較像「Compiler 自身功能包升級」，不是另起產品。 |
| 反向／限制證據 | CEE 施工計畫一度明列 FDE/PA core 不預設升版、T03「FDE 不變」（S10:7、112）；PA strict-gate candidate diff 只動 gate/execution/assure 等，Compiler/skills/builder 不在其中，不能當 OIRP/CEE/SBB/RCA 已含（S14:65）；SBB 審計指 consumer 仍只有 fde_execute、Compiler 無必需 decision projection（S12:97；S01:150、304）；研究未對 Compiler 0.4.0 全部內部程式做動態追蹤（S02:1456）；全域藍圖仍 FAIL-CLOSED、未施工（S16:725）。 |
| 候選判斷 | **Compiler 有明確原意與反覆的升級要求，不能把它當成未受影響的固定套件；但也沒有歷史文件證明 OIRP/CEE/SBB/RCA 四條接線已完整進正式版本。** 版本號增至 0.4.0 是事實級觀察；0.4.0 內含哪些原始要求、是否正式 qualification，交由 T04/T05 驗證。語意漂移候選：**中等（要求未消失、施工見 PLANNED/reference 化與驗收缺口，但不是完全只改 AES）**。 |

### 5.3 FDE Stack

| 問題 | 證據 |
|---|---|
| 是否被原意要求升級？ | **是，主要體現在 SBB、RCA Specialist、Assure/Deliver 與工具落地。** Owner 要 SBB 在 AMBP 前搜尋，後又問直接納入 FDE Stack（S09:729、1989）；AI 結論為 SBB 核心在 FDE、Compiler 前置使用，並新增與 fde-execute 平級的 fde-sbb（S09:2293、2922-2944）；RCA 報告推 fde-rca/native rca_investigator、CKRS 按需協作、Compiler handoff（S07:451、1167、1238、1797）；AES-PA 藍圖要求 FDE SBB/RCA/Execute/Assure/Deliver 強化（S14:258-320）；12/22 藍圖變更清單直接修改 PA assure/execute/rca/deliver 與 FDE skill entry（S12:571-572）。 |
| 可見的升級／版本動作 | 12/17 CEE 計畫基線 Compiler 0.3.4、FDE 0.1.0，明示 FDE/core 不預設升版（S10:7、19）；12/21 下午 FDE 0.1.1「未升版」（S03:1002、1352）；晚間與 r8/r10 基線見 FDE 0.2.0（S17:10；S02:76、1669；S12:13）；Owner Prompt 列掛載 Compiler 0.4.0/CKRS 0.6.0 但未單列 FDE 版本（S02:1571），需 T05 核對實物。 |
| 是否要求「獨立」？ | 定位上 FDE 一直保留為 PA-ASES 的第二個 Plugin（S14:18、162），但其功能升級被要求吸納 SBB/RCA，且「不新增獨立 SBB Plugin」（S09:3874）。同時 CEE 計畫要求不改 FDE 主流程、FDE 不變（S10:13、112），與後期要求修改 FDE entry 並列，屬範圍階段性變更。 |
| 反向／限制證據 | CEE 計畫 T03 明示 FDE 不變（S10:112）；12/21 下午基線 FDE 0.1.1 未升（S03:1002）；SBB 長篇討論一度稱做 SBB 產品投入高，最後主張直接歸屬、隔離孵化、漸進啟用（S09:3265、3828-3888）；12/22 SBB 藍圖仍把 FDE 修改列工作包，不是宣稱已完成（S12:571-572、1113）；PA upstream 仍 PRODUCT_HOLD/J5 pending、不可宣正式升級完成（S14:62、587）。 |
| 候選判斷 | **FDE 不是「未升級」：確定有 0.1.0→0.1.1→0.2.0 的版本讀回，且後期藍圖仍要求 FDE 內 SBB/RCA/Assure/Execute 修改。** 但「原始 SBB/RCA/完整工程生命週期升級是否已落實並驗收」未證；且早期 CEE 計畫確實把 FDE 排除在升版之外。語意漂移候選：**中等偏低至中等（有落後快照與『FDE 不變』設計，但亦有後續版本與明確修改規劃，不能判為始終未升級）**。 |

### 5.4 小結：AES 主體與內鏈的邊界

- 文件對權責邊界高度一致：AES Main 是 activation/grant/lease/effect/acceptance、plan registry CAS、merge 與控制面（S16:194）；Compiler 管 OIRP、DISCOVERY/COMPILE/REVISE、四 PACK/DAG/bundle、CEE；FDE 管 SBB、RCA、Execute/Assure/Deliver；CKRS 管六項研究/知識能力且 read-only 提供結果（S16:195-197；S14:158-162）。
- 因此「只升級 AES 主體」的嚴格語意應定義為：改動僅集中於 AES `src/aes/**`、AMBP、control plane 或 AES 自身 package/version，而 Compiler/FDE/CKRS 既無對應原始需求落地，也無版本或內容變更。歷史證據**不支持**如此強的全稱命題：三個內鏈都有需求、設計與版本/修改痕跡。
- 較精確且可被證據支持的候選漂移描述是：**12/20 後施工主軸由「PA-ASES 與 CKRS 兩個產品聯合升級」轉為「以 AES coordination package 為主、內鏈成為 AES series 副本與 conditional/reuse/separate-CR 子工作」；在 12/21 下午甚至出現 AES/CKRS 封裝先升、Compiler/FDE 未升的短暫不對稱；其後內鏈版本雖上移，但完整原意能力多仍列 PLANNED、reference、candidate 或 FAIL-CLOSED，故不能把版本上移等同原意全部落地。**

## 6. 重要反證、替代解釋與限制

1. **反證一：內鏈並非停滯不動。** 12/21 晚與 r8/r10 基線顯示 CKRS 0.6.0、Compiler 0.4.0、FDE 0.2.0（S02:74-76；S17:10；S12:13）；這直接反駁「只升 AES、其餘完全不升」。必須把「短期未升版快照」與「全期不升級」分開。
2. **反證二：Owner 12/20 決策本身集中化，但保留原始意圖。** U12 明示保留 A、PA-ASES、CKRS 原始意圖/設計/需求/痛點/目標與 HOLD/license（S16:2631）；U09 要的是完成全域整合升級並產出新版 AES（S16:2627），不是明示「不要改內鏈」。因此後期窄化很可能是施工資源與架構重排的副作用，不必然是 Owner 直接取消內鏈升級。
3. **反證三：12/22 藍圖仍有 PA Compiler/FDE/CKRS 系列工作。** 變更清單對 PA oirp/compiler/sbb/cli/assure/execute/rca/deliver、AES lock/plugin-dist 都有 modify/regenerate，對 CKRS 是 reuse 或真缺陷修改（S12:565-577；另見 S12:725-755 的 change_plan.tsv）。所以不能簡化為「完全只寫 AES」。
4. **反證四：純版本號不等於能力／正式發布。** S12:1113 明說只交付 Markdown、未施工、未發 release；S14:587 明說不准宣布 Engineering Core 正式升級完成；S16:725（FAIL-CLOSED）、S17:580（研究限制）；CKRS research runtime 0.7.0 vs product pin 0.6.0（S12:15）亦顯示執行環境與產品版本不可混用。
5. **限制一：Owner 多為提出問題，未必明示版本。** 許多 Prompt 用「是否…?」「是否有必要性、價值、可行性?」（S04:17-20；S08:3714；S09:1989）；AI 的回答是 agent-proposal。若把 AI 建議當 Owner 強制要求，會誤造原意。
6. **限制二：文檔重複與附錄膨脹。** 多份藍圖內嵌前案、重複章節索引、ZIP 成員清單與其他報告摘錄（例如 S13 附錄 C/D/E、S16 附錄 A/B、S17 附錄 A）。行數/claim 覆蓋是物理量，不應把重複文本當獨立證據。本 lane 以 claim 去重主題解讀，不把同文多份拷貝當多來源。
7. **限制三：本 lane 未重跑 repo/CI/產品測試。** 對版本、commit、CI、release 的所有讀回均是來源文件的二階證據；S02:1456 自承未對 Compiler/FDE 全內部程式動態追蹤；S17:580 明說未運行產品新測試。需 T04/T05 以實際 repo/artifact/mount 驗證。
8. **限制四：原始 Owner 12/20 全文不在 19 檔。** 12/20 決策只以 AMBP turn 表的轉述存在（S16:2626-2631；S14:16），本 lane 保守標 derived。若需要證明「Owner 原話」，需 T03 session 或 AMBP 原始檔對讀。
9. **限制五：本報告不做最終 RCA 判級或全稱 verdict。** 目前能區分：Owner 要求的範圍、AI 建議的 Package/版本、後期收窄語句、可見版本讀回與自承限制；實際因果責任、是否屬刻意只升 AES、以及最終嚴重度須 Main 交叉 T03–T05 後裁決。

## 7. Locator 索引

### 7.1 來源檔覆蓋與 claim 範圍

（`source-index.json` 提供完整 bytes、lines、sha256；下表 hash 為前 12 碼，完整性以 source-index 為準。）

| 代號 | 相對路徑（相對 `source/歷史原始意圖／原意／討論／方案／報告／藍圖/`） | bytes | 行數 | claims | SHA-256 前 12 碼 |
|---|---|---:|---:|---|---|
| S01 | `原意／討論／報告/AES 全棧 SBB 架構歸屬與原始設計意圖鑑定報告.md` | 17,860 | 373 | H001–H008 | `d82f5a52a7a2` |
| S02 | `原意／討論／報告/AES 全棧_閉環實作SBBFSOCFSAR_討論.md` | 168,105 | 3,091 | H009–H022 | `eb2998304f42` |
| S03 | `原意／討論／報告/AES 全棧閉環_升級_討論.md` | 238,888 | 5,529 | H023–H043 | `e51c606edc03` |
| S04 | `原意／討論／報告/AES_PA-ASES × CKRS 全域整合升級_討論.md` | 221,127 | 5,651 | H044–H070 | `8d73afa7f8af` |
| S05 | `原意／討論／報告/CKRS_本SESSION最終RCA執行報告_2026-12-19.md` | 3,058 | 70 | H071–H076 | `d73da8022516` |
| S06 | `原意／討論／報告/PA-ASES Blueprint Compiler｜通用比較評測能力升級研究與工程鑑定報告.md` | 48,352 | 1,311 | H077–H086 | `4c07e636e767` |
| S07 | `原意／討論／報告/PA-ASES RCA Specialist_討論.md` | 74,625 | 1,802 | H087–H101 | `c0d3a59a7bdb` |
| S08 | `原意／討論／報告/PA-ASES × OIRP × AIKD × CKRS_討論.md` | 194,986 | 4,535 | H102–H123 | `e6b03ff337ea` |
| S09 | `原意／討論／報告/PA-ASES-SBB_討論.md` | 158,964 | 3,895 | H124–H139 | `99c213b4aa64` |
| S10 | `原意／討論／報告/PA-ASES_CEE_Implementation_Plan_2026.12.17-r1.md` | 29,399 | 211 | H140–H146 | `6fab1fd348db` |
| S11 | `原意／討論／報告/PA-ASES_OIRP_討論.md` | 25,015 | 432 | H147–H160 | `3ca8f7c7cf66` |
| S12 | `方案／藍圖/AES 全棧_閉環實作-SBB-FSOC-FSAR_升級藍圖.md` | 130,569 | 1,114 | H161–H174 | `4384f54a3391` |
| S13 | `方案／藍圖/AES-CKRS_升級藍圖.md` | 229,415 | 2,594 | H175–H185 | `50f0bff1092c` |
| S14 | `方案／藍圖/AES-PA-ASES_升級藍圖.md` | 229,683 | 2,629 | H186–H197 | `76febe1906e6` |
| S15 | `方案／藍圖/AES_PA-ASES × CKRS 全域整合升級藍圖.md` | 200,075 | 1,977 | H198–H208 | `e8e8a9a175fc` |
| S16 | `方案／藍圖/AES_全域藍圖.md` | 442,408 | 3,934 | H209–H232 | `0f5f43f396ef` |
| S17 | `方案／藍圖/AES全棧工程閉環_升級藍圖.md` | 108,542 | 941 | H233–H246 | `0d16cc74a30c` |
| S18 | `方案／藍圖/PA-ASES_CEE_藍圖_2026.12.18-r1.md` | 50,952 | 521 | H247–H252 | `ec6f553ae780` |
| S19 | `方案／藍圖/PA-ASES_研究、鑑定、RCA 與可執行升級方案.md` | 45,415 | 237 | H253–H262 | `88abcfbf88c0` |

### 7.2 核心主題 locator 對照

| 主題 | 主要 locator |
|---|---|
| AES 全棧四元件／能力清單 | S03:4274；S03:21；S16:2625（AMBP U07/U09/U12） |
| SBB 原始意圖與 Compiler 前置 | S09:729、2553、2561、2944；S01:29-33、49、236、304；S12:97；S02:1617 |
| CEE 為 Compiler 升級／技術選型／Fail-Closed | S06:10、45、232-246、324、420、1192、1298；S10:7、13、43、112、139；S18:3、5、69、415、521 |
| OIRP／AIKD 原意重建與 Package 歸屬 | S08:197、203、1112、1596、2509、2691、3114、3798、4124-4184、4518；S11:10、35、41、87-99、117、316-369、425 |
| RCA Specialist／CKRS／Compiler 修補接線 | S07:17-19、106、193、299、327、362、451、491、1167、1238、1661-1662、1797 |
| 痛點：治理稅、Selected≠Installed、R2-P8、scope 縮小 | S03:856、862、1958、3003-3007、4274；S02:538-540、597、804-864；S05:4、21、27-28 |
| 獨立版本／雙核心三 Plugin／Package 邊界 | S04:17、941-942、1261-1265、1373-1421、1449、1651-1658、2372-2378、3330、5506；S14:18、160-162；S16:188、194-198、220、750-752 |
| 12/20 Owner 集中化／凍結／撤回相對優勢 | S16:2626-2632、84、233、2631；S14:16、98；S13:51、74 |
| 內鏈版本不對稱快照與反證 | S03:997-1002、1350-1352；S02:74-76、1456、1667-1670；S17:10、49、515-516、580；S12:13、15、570-577、1113 |
| CKRS 獨立與後期收窄 | S13:9、51、74、159、170、543-545、587、614；S16:2669；S12:573；S09:2483；S05:21 |
| 合併衝突與 supersede 位置 | S16:84、2630；S04:2960、5624；S17:71；S05:27-28；S14:587；S15:484；S18:521 |

### 7.3 交付物與重驗方式

- `source-index.json`：19 檔的路徑、bytes、行數、SHA-256；可由來源根逐檔重算。
- `claims.jsonl`：262 筆；每筆 id 與 file:line 可定位；quote 已做原文子串驗證；可用 JSONL parser 及行號重建重驗。
- `report.md`：本檔；所有 Executive findings 與 Package 判斷均附 Sxx:line；候選判斷不替代 Main 的 T06 最終裁決。
