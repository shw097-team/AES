# PACK01 · 原意、成果與非目標（AES）

## 原意 ledger（逐輪，不升格推論）
- `U01` [explicit] 你必須整合前輪「AES × PA-ASES × CKRS 全域整合升級：鑑定、交叉比對與可執行方案」，用戶授權你執行『可執行的「AES」方案與計畫』，最終目標是『完成首版可用的AES』。
- `U02` [explicit] 必須為AES編制完整可行的AMBP(Agent-Ready Master Blueprint Package)。使用「原生多子代理併行協作+ PA-ASES + CKRS + 對應完整工具鏈 + CODEX原生能力」。
- `U03` [explicit] 以「對相關原生能力做貼合性的優化加強，而非修改重作原生研究能力」為原意；以原生功能設置「goal、PLAN、任務清單」。
- `U04` [explicit] 以「JIT orchestration +HARNESS + LOOP+動態DAG」進行執行 → 審查 / 檢查 /測試→ 研究 → RCA → 修補 → 回歸 → 驗收；全棧 LOOP 最多迭代5次就先停止，最後提出報告。
- `U05` [explicit] 本次任務過程的產物，必須妥善放在「C:\Projects\Agent_Workspace\AES_Workspace」。本次任務執行，不可更改原CKRS_Workspace & PA-ASES_Workspace資料夾的東西(僅可讀取)，必須以全新專案的方式執行，方便未來回推。
- `U06` [explicit] 用戶授權你使用本地「C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt」憑證，在 shw097-team 建立全新REPO「AES」，將執行過程的內容、證據、產物和交付上推到REPO，供外部AI和工程團隊參照REPO進行後續開發。
- `R01` [inferred] 依前輪鑑定：CKRS 0.6.1 required tool groups 為 goal/spawn/send/wait/close，native plan 非必要；缺 native plan 時 portable ExecPlan fallback 合法且須標 LIMITED。閘門以 --local-test-env-only 成功屬 STRUCTURAL_ONLY_LOCAL_TEST（TEST_ENV_ONLY），host_authenticity_verified=false。
- `R02` [inferred] 架構採 3 個既有 plugin（pa-ases-blueprint-compiler 0.3.4、pa-ases-fde-stack 0.1.0、ckrs 0.6.1）加 1 個薄 aes-joint profile 與 AES 編排 CLI；無第 4 plugin、無 scheduler、無第二 canonical writer。
- `R03` [inferred] CKRS full 宣告 2–4 read-only lanes，共享同時 active children 不超過 3（分波 spawn）；worktree/AC08 證據另計，不以 CKRS receipt 冒充真並行。三輪上限、early stop、同根因最多兩策略。
- `U07` [explicit] 用戶授權執行升級施工+全棧 LOOP：以 CKRS + PA-ASES Blueprint Compiler + 對應工具鏈研究/編制/升級執行目標（AES v0.1.0）的 AMBP 並自檢修補；以 PA-ASES FDE Stack 落地實作；以原生 GOAL、PLAN、唯讀多子代理並行協作、JIT orchestration + HARNESS + LOOP + 動態 DAG 執行實作→真跑/檢測/審查→研究→RCA→修補→回歸→驗收，全棧 LOOP 最多迭代 3 次。最大化重用既有工具鏈、只做必要最小自建；測試以非商業個人/社群使用平衡成本與可用性；產物置於 AES_Workspace 並授權使用本地憑證推送 shw097-team/AES。
- `U08` [explicit] Owner 決策 2026-12-20：CKRS 用 v0.5.0 為整合基線；v0.6.1 與 v0.6.2 是失敗版本的反例，不得作主用、升級基線或部署候選；歷史 tags/ZIP/證據保留但隔離。
- `U09` [explicit] Owner 授權 2026-12-20：將現版 PA-ASES 與 CKRS 凍結並複製進 AES_Workspace，命名為 AES-PA-ASES 與 AES-CKRS；完成 AES × PA-ASES × CKRS 全域整合升級，產出完整可用的新版 AES；全棧 LOOP 最多 5 次，成功即停。
- `U10` [explicit] 必須掛載 AES + CKRS + PA-ASES FDE Stack + PA-ASES Blueprint Compiler；以 Blueprint Compiler 研究、編制、自檢修補 AMBP，再以 FDE Stack 實作；原生多子代理並行、貼合原生能力不重作、JIT/HARNESS/LOOP/動態 DAG、施工→審查/測試→研究→RCA→修補→回歸→驗收；產物置 AES_Workspace；授權憑證上推 shw097-team/AES 並讀回。
- `C01` [conflict] 2026-12-19 藍圖/舊計畫的 CKRS 0.6.1 基線已被 Owner 2026-12-20 決策取代：CKRS v0.5.0 唯一基線，0.6.1/0.6.2 僅失敗反例；任何舊 0.6.1 pin、bridge 或部署建議不得再生效。
- `U11` [explicit] Owner 2026-12-20 追加授權：直接刪除前版關於相對優勢比較之需求與原始意圖；此後不得列為 AMBP 需求、驗收、profile claim_status、CEE 目標或現行文件之限制，CEE 僅保留描述性比較。
- `U12` [explicit] 必須以《AES_PA-ASES × CKRS 全域整合升級藍圖》與 r2 整合方案為主角度，對 AES 現行 AMBP 進行完整升級、自檢與修補；新版 AMBP 經 Owner 預授權直接升格為「主用＋可執行施工」定案；保留 A、PA-ASES、CKRS 原始意圖／設計原意／需求／痛點／目標與所有 HOLD／license 邊界；授權以本機憑證推送成果至 shw097-team/AES。
- `U13` [explicit] 依 AES AMBP v0.5.0（2026.12.20-r5）以 AES + CKRS + PA-ASES FDE Stack + Blueprint Compiler 進行完整實作施工，實作 R2-P0..R2-P7、修補必要的 AMBP、最多 3 次全棧 LOOP、完整測試與 fresh review、commit/push/readback 至 shw097-team/AES；R2-P7-PG 與 R2-P8 另行處理，不以文件冒充實作。
- `U14` [explicit] 使用 CKRS 依《AES_PA-ASES × CKRS 全域整合升級藍圖》交叉比對現版 AES 是否為 Thin Joint Collaboration Profile、AES-PA-ASES 是否為 Engineering Core、AES-CKRS 是否為 Knowledge & Research Core、外部工具鏈是否正常安裝並能協作。
- `U15` [explicit] 整合《AES_全域藍圖》《AES-CKRS_升級藍圖》《AES-PA-ASES_升級藍圖》與本 SESSION 研究，對現版 AES 提出完整全域升級、修補研究報告與可執行方案。
- `U16` [explicit] 以三藍圖與本 SESSION 全部 AES 研究深度整合，對 AES 現版 AMBP 進行完整升級、修補、擴充與自檢修補，產出可直接進入實作施工的新版 AMBP，直接升格為主用＋可執行施工，並授權以本地憑證推送 shw097-team/AES。
- `U21` [explicit] 整合 AES R2-P8 RCA，完成缺口解決方案研究與實作，修補 AES AMBP／AES／AES-PA-ASES／AES-CKRS，使 R2-P8 全部 runtime 能力實際可執行、測試、驗收與交付，消除候選、PLANNED 與 runtime 缺口，完成版本化 install/readback 並推送 GitHub；作品授權、外部獨立評測、J5／宿主簽章僅列可選待辦，不作為阻斷。
- `U22` [explicit] 2026/12/21 下午4:09:49

你必須掛載使用「[$ckrs](app://Plugin_5cb5e4e6d76081918e13ef5d085f7c27) 」外掛程式+對應工具鏈，再執行以下研究任務。\
\
任務目標：\
你必須對「[https://github.com/shw097-team/AES](https://github.com/shw097-team/AES)」，進行以下項目的「研究分析 + 交叉比對 + 鑑定評估」：\
"
是否要對AES的功能，以「全系統單一單人Owner」為前提，增加以下新增升級：\
1.AES全功能的全棧LOOP 能力，譬如「JIT orchestration 、 HARNESS LOOP 、 動態DAG 、 AES+CODEX Native E2E 自主執行閉環、適合無人值守高自動化執行」；\
2\. DOGFOOD ：AES蒐集每次執行的過程證據，進行自動化「研究 → RCA → 修補 / 升級/ 迭代 / RSI → 回歸 → 驗收/交付」。\
3\. REA＋Codex  逆向工程：依用戶需求，配合SBB，尋找現有既成目標進行 逆向工程並學習作法，節省從零自設計/自建造。\
4\. 優化AES全棧LOOP執行的 JIT orchestration 各能力調用(AES-CKRS ：AIKD、Knowledge Search、Research、Technical Investigation、Evidence Verification、RCA Research Provider；AES-PA-ASES ：OIRP、CEE、AMBP；FDE Stack：SBB、RCA Specialist、Execute、Assure、Deliver)，並每次執行AES都以「預設能力啟用，除非有不須開啟的理由」為優化治理的方向，增強執行任務的效率、速度、品質，並且避免出現孤兒能力，或某能力始終被繞過、被認為不需要啟用。

以上這些項目，是否有高可落地性和高價值?\
目前外部是否有相關不須重複"自造&設計" 的現成可用輪子/開源/方案/方法論?\
你是否有符合用戶目前「設計原意、需求、痛點、目標、要求」，並符合目前外界最新「AI AGENT CODING、全系統單一單人Owner、Native E2E 自主執行閉環、 適合無人值守高自動化執行 」實務做法共識的最佳工程規劃方案? \
"\
\
任務要求：\
\
任務要求：

你必須針對以上項目，進行網路搜索"2026年11月1日"以後的最新資料，搜索相關主題的「技術社群論壇(例如：GitHub 、ARXIV)、網站、影片、教學、專欄、部落格、專業研究」，並對「搜索資料」、「用戶原意、需求、痛點、要求、目標」、「本篇對話上傳的全部相關資料」進行「研究分析+交叉比對」，再對任務目標進行符合「技術社群成熟技術者共識、不自己重複造外部現有可用輪子、整合導入近2個月討論熱度高的開源工具/方案/教學」的工程評估 / 鑑定 / 規劃。
\
你必須針對任務目標，對全部相關資料進行「研究分析+交叉比對」，再進行客觀公正、不帶預設立場的鑑定、評估、高信心度裁決，不可用"如果、可能、須測試"的角度回答，最後以文字提出完整報告。
- `U23` [explicit] 2026/12/21 下午4:24:38

你必須掛載使用「**[$ckrs](app://Plugin_5cb5e4e6d76081918e13ef5d085f7c27)**   」外掛程式+對應工具鏈，再執行以下研究任務。\
\
任務目標：\
你必須整合前回合的「 鑑定、分析、評估、規劃 」，再對REPO在今天下午最新上推的分支內容，進行研究和確認 "進行以下項目的「研究分析 + 交叉比對 + 鑑定評估」：\
"\
1\. 但是目前以AES進行**Dogfood，時常發生一直加重治理、守衛、證據，卻對實質能力、表現、效率 沒啥升級修補。**

## DOGFOOD 的完整閉環是：**用自己產品做真任務 → 暴露缺陷 → 修復 → 回歸 → 再跑一次 → 量測有沒有變好**

但AES經常只完成了前兩步，這是 **evidence dogfood**（證明 AES 能記錄、封頂、拒絕），不是 **evolution dogfood**（證明 AES 能因使用而變好）。後者至今是否有其他證據?

2.目前AES製作AMBP，經常出現討論/藍圖所出現的欲整合使用的工具鏈，出現「選型分類」與「Selected ≠ Installed」，但**沒有**逐工具的安裝義務／截止閘門  。

以上項目該如何解決和升級修補?你必須提出有效的完整可行解決方案。

"\
\
任務要求：\

你必須針對以上項目，進行網路搜索"2026年11月1日"以後的最新資料，搜索相關主題的「技術社群論壇(例如：GitHub 、ARXIV)、網站、影片、教學、專欄、部落格、專業研究」，並對「搜索資料」、「用戶原意、需求、痛點、要求、目標」、「本篇對話上傳的全部相關資料」進行「研究分析+交叉比對」，再對任務目標進行符合「技術社群成熟技術者共識、不自己重複造外部現有可用輪子、整合導入近2個月討論熱度高的開源工具/方案/教學」的工程評估 / 鑑定 / 規劃。\
\
你必須針對任務目標，對全部相關資料進行「研究分析+交叉比對」，再進行客觀公正、不帶預設立場的鑑定、評估、高信心度裁決，不可用"如果、可能、須測試"的角度回答，最後以文字提出完整報告。
- `U24` [explicit] 2026/12/21 下午5:29:45

你必須掛載使用「**[$ckrs](app://Plugin_5cb5e4e6d76081918e13ef5d085f7c27)**   」外掛程式+對應工具鏈，再執行以下研究任務。\
\
任務目標：\
你必須整合前回合的「 鑑定、分析、評估、規劃 」& REPO在今天下午最新上推的分支內容，進行研究和確認 "進行以下項目的「研究分析 + 交叉比對 + 鑑定評估」：\
"\
1\. 目前AES再進行自舉升級，為何經過數輪的「AMBP & 自舉施工」的升級和修補，卻還是出現「R2-P8 未實作能力」?這是「AMBP & 自舉施工」的缺口嗎?目前最新版還存在嗎?你必須對REPO在今天下午最新上推的分支進行研究和確認 。

2.以上所述的情況，屬正常嗎?或屬非AES可歸責的項目?你必須進行鑑定和確認?

3.以上所述的情況，對於AES在「AMBP & 自舉施工」的編制、施工、升級和修補的執行，會出現這種缺口、瑕疵、HLOD的狀況，?所述的情況，該如何有效解決?

以上項目，你必須詳細讀取REPO的最新版AMBP、主MAIN和分支，以RCA的角度， 進行深度研究分析+交叉比對+鑑定評估，再提出完整有效的可執行方案。

"\
\
任務要求：\
你必須針對任務目標，對全部相關資料進行「研究分析+交叉比對」，再進行客觀公正、不帶預設立場的鑑定、評估、高信心度裁決，不可用"如果、可能、須測試"的角度回答，最後以文字提出完整報告。
- `U25` [explicit] 2026/12/21 下午5:49:58

你必須掛載使用「[$ckrs](app://Plugin_5cb5e4e6d76081918e13ef5d085f7c27) 」外掛程式+對應工具鏈，再執行以下研究任務。\
\
任務目標：\
你必須整合前回合的「 鑑定、分析、評估、規劃 」，再進行以下項目的「研究分析 + 交叉比對 + 鑑定評估」：\
"\
但非工程用戶不懂啥是「**分階段施工、部分能力延後交付，本身是正常工程做法**  」，用戶只知道明明叫CODEX 用AES把相關規劃編製成AMBP，再依照AMBP實作完成，結果出現沒實作完成的狀況，這不就是在欺負非工程用戶嗎?

該如何讓非工程用戶，能以下達一次授權執行「研究資料→編制AMBP→施工實作/安裝規劃工具鏈→實跑/檢測/審查/檢查 → 研究 → RCA → 修補/迭代 → 回歸 → 驗收」的AES 全棧 LOOP，就能夠完成規畫的全部項目實作，並有效解決以下問題：

1. **AMBP 將部分重要能力定義為可選、各自 CR、不阻塞核心施工。**
2. **自舉施工選擇了局部、低風險、可快速驗收的修補切片，卻沒有完整消化既有未完成能力。**
3. **AMBP 主用、產品版本提升、局部施工完成與全域能力完成，分屬不同狀態，但缺少有效的跨版本收斂機制。**

以上這些問題項目和狀況，外界是否有高可落地性和高效的解決方案和技術?\
目前外部是否有相關不須重複"自造&設計" 的現成可用輪子/開源/方案/方法論?\
你是否有符合用戶目前「設計原意、需求、痛點、目標、要求」，並符合目前外界最新「AI AGENT CODING、全系統單一單人Owner、Native E2E 自主執行閉環、 適合無人值守高自動化執行 」實務做法共識的最佳工程規劃方案?&#x20;

"\
\
任務要求：\

你必須針對以上項目，進行網路搜索"2026年11月1日"以後的最新資料，搜索相關主題的「技術社群論壇(例如：GitHub 、ARXIV)、網站、影片、教學、專欄、部落格、專業研究」，並對「搜索資料」、「用戶原意、需求、痛點、要求、目標」、「AES的REPO最新內容」進行「研究分析+交叉比對」，再對任務目標進行符合「技術社群成熟技術者共識、不自己重複造外部現有可用輪子、整合導入近2個月討論熱度高的開源工具/方案/教學」的工程評估 / 鑑定 / 規劃。

\
你必須針對任務目標，對全部相關資料進行「研究分析+交叉比對」，再進行客觀公正、不帶預設立場的鑑定、評估、高信心度裁決，不可用"如果、可能、須測試"的角度回答，最後以文字提出完整報告。
- `U26` [explicit] 2026/12/21 下午6:39:48

你必須掛載使用「[$ckrs](app://Plugin_5cb5e4e6d76081918e13ef5d085f7c27) 」外掛程式+對應工具鏈，再執行以下研究任務。\
\
任務目標：\
你必須整合前回合的「 鑑定、分析、評估、規劃 」，再進行以下項目的「研究分析 + 交叉比對 + 鑑定評估」：\
"\
用「AES、AES-CKRS、AES-PA-ASES Blueprint Compiler、AES-PA-ASES FDE Stack 」(以下稱"AES全棧")，每次都會發生一些非用戶現況和需求的HOLD或阻斷，譬如：「作品授權、外部獨立評測、外部蓋章（J5／宿主簽章）、相關測試...等等」，但我都只是「非工程背景用戶、全系統單人OWNER、個人&社群私用」而已，所以這些HOLD或阻斷很困擾我，反而是前輪有關功能面、**能力面的相關缺失AES都悶不作聲**  ，這該如何處理?\
\
以上這些問題和項目，是否外姐已經有高效、高可落地性的解法?\
目前外部是否有相關不須重複"自造&設計" 的現成可用輪子/開源/方案/方法論?\
你是否有符合用戶目前「設計原意、需求、痛點、目標、要求」，並符合目前外界最新「AI AGENT CODING、非工程背景用戶、全系統單一單人Owner、Native E2E 自主執行閉環、 適合無人值守高自動化執行 」實務做法共識的最佳工程規劃方案? 
"\
\
任務要求：\
你必須針對以上項目，進行網路搜索"2026年11月1日"以後的最新資料，搜索相關主題的「技術社群論壇(例如：GitHub 、ARXIV)、網站、影片、教學、專欄、部落格、專業研究」，並對「搜索資料」、「用戶原意、需求、痛點、要求、目標」、「本篇對話上傳的全部相關資料」進行「研究分析+交叉比對」，再對任務目標進行符合「技術社群成熟技術者共識、不自己重複造外部現有可用輪子、整合導入近2個月討論熱度高的開源工具/方案/教學」的工程評估 / 鑑定 / 規劃。

最後你必須直接以文字提出完整報告。\
\
你必須針對任務目標，對全部相關資料進行「研究分析+交叉比對」，再進行客觀公正、不帶預設立場的鑑定、評估、高信心度裁決，不可用"如果、可能、須測試"的角度回答，最後以文字提出完整報告。
- `U27` [explicit] 用戶授權你進行「AES全棧 LOOP」任務：必須掛載使用新版 AES、AES-CKRS、AES-PA-ASES Blueprint Compiler、AES-PA-ASES FDE Stack 外掛程式＋對應工具鏈；跨 SESSION 讀取 AES 0.7.0 HANDOFF，以《AES全棧工程閉環_升級藍圖》為主參考藍圖，整合《AES 全棧閉環_升級_討論》對 AES 全棧的升級規劃，依用戶現況、原始意圖、設計原意、需求、目標對現版 AMBP 完整升級、修補、擴充並自檢修補；設置 goal/PLAN/任務清單，以多子代理並行＋JIT orchestration+HARNESS+LOOP+動態 DAG 進行編制升級→檢測/審查→研究→RCA→修補→回歸→驗收；涵蓋破壞性缺漏測試、來源反向檢查、整合/升級回歸、飄移、需求覆蓋、工具/技術/選型/工作流/開源覆蓋度具名防降級、落地可行性、單一 Owner、Native E2E、無人值守、內部衝突阻斷鏈路治理過重；產出可執行施工的升級新版定案 AMBP 並升格主用；授權使用本地憑證 GITHUB-REPO_SHW097-4.txt 推送至執行目標 REPO。
- `U28` [explicit] 用戶授權進行 AES全棧 LOOP：以《AES全棧工程閉環_升級藍圖》為主藍圖，把新版 AES AMBP 完整落地，對 AES 全棧完整實作施工+升級+擴充；安裝並鑑定工具鏈（OpenSpec/mise/REA/zizmor 等）；以 JIT orchestration+HARNESS+LOOP+動態 DAG 自動化施工/升級/安裝工具鏈→實跑/檢測/審查→研究→RCA→修補→回歸→驗收；不可留下候選、未實作能力、PLANNED、runtime 缺口、HOLD；授權以本機憑證推送執行目標 REPO；外部獨立評測、J5/宿主簽章不影響全功能，列可選待辦不阻斷不提醒。
- `U29` [explicit] 用戶授權 AES 全棧 LOOP：整合 SBB-FSOC-FSAR 升級藍圖與討論，跨 SESSION 讀 aes-0.9.0 執行與 HANDOFF，以新版 AES、CKRS、Blueprint Compiler 掛載與完整工具鏈，升級修補全量 AMBP；先設 Goal/PLAN/清單，多子代理、JIT orchestration+HARNESS+LOOP+動態 DAG，完成 FSOC/Oracle Lock/FSAR/SBB-LI/真消費/Mission Gate/EDL/DF 回歸、破壞性與覆蓋審查，推送執行目標 REPO 並升格主用可執行施工。
- `U30` [explicit] 授權新一輪 AES全棧 LOOP：以 SBB-FSOC-FSAR 藍圖、新版 AMBP 與討論為權威，完整檢查/審查前回合 AES 全棧並修補所有真實缺口；Goal/PLAN/清單、多子代理、JIT/HARNESS/LOOP/動態 DAG、破壞性/來源反向/回歸/飄移/覆蓋/防降級/可行性/Owner/衝突/阻斷/鏈路審查；授權憑證推送目標 REPO。
- `U31` [explicit] 你必須先對本次任務設置可用的 goal、PLAN、任務清單。新版AMBP不可直接縮小施工範圍或切片，而是要求在施工LOOP內分施工階段，但最終必須要求是完整全量的版本被落地實作施工。
- `U32` [explicit] 你必須啟用多子代理併行協作＋AES、AES-CKRS、AES-PA-ASES Blueprint Compiler＋完整對應工具鏈；以JIT orchestration＋HARNESS＋LOOP＋動態DAG自動化施工、RCA、修補、回歸、驗收；對新版AMBP執行完整破壞性/來源反向/回歸/飄移/覆蓋/具名防降級/可行性/Owner/Native E2E/無人值守/衝突/阻斷/鏈路/治理過重自檢修補，並推送執行目標REPO。
- `O-R15-01` [explicit] 設計真正可執行的 additive AMBP r15 remediation candidate：保留 r14 130 REQ/208 DAG/228 AC 全部，additive 追加 REQ-AES-131..，覆蓋 PA runtime packaging、child_runtime deterministic resolution/cache、CKRS production CLI consumption/__version__、PA CLI canonical v1 consumption、AMBP write_scope exclusivity + v1/tests scope、CR closure evidence 改指 child、active root/r15 mirror sync with immutable r14 snapshot、binding_v1 installed cache/runtime hash/receipt、installed-only nonworkspace E2E、child remote publication/readback、docs sync、anti-regression tests、CEE/JIT/prefab shared-owner formalization、release gate anti-substance-bypass。
- `O-R15-02` [explicit] 不能用目前工作區 dirty WIP 當已完成；必須說明 addendum 如何吸收已在途但未提交工作，committed HEAD 才是基線。
- `O-R15-03` [explicit] Owner authorization draft 限制語義：可施工，但不得自動 release、不得改歷史。

## 已記錄衝突／取代

- `C01` 取代 ['R02']: 2026-12-19 藍圖/舊計畫的 CKRS 0.6.1 基線已被 Owner 2026-12-20 決策取代：CKRS v0.5.0 唯一基線，0.6.1/0.6.2 僅失敗反例；任何舊 0.6.1 pin、bridge 或部署建議不得再生效。

## 非目標

- 不建第 4 個 plugin、不建第二 runtime／scheduler／常駐 daemon／第二 canonical writer 或第二 Goal/Plan ledger
- 原始 PA-ASES_Workspace、CKRS_Workspace、AES_Workspace/source 永遠唯讀；AES-PA-ASES／AES-CKRS 副本只可在保留 baseline 下另開 candidate branch／version 升級，不公開散布
- 不重作 Codex 原生 Goal／Plan／Plan mode／subagent／worktree 能力；AES 只做貼合式 thin execution control plane
- 不修改 PA-ASES 291/226 分母、expected、Oracle、trust-root、PRODUCT_HOLD/J5；CKRS v0.6.1／v0.6.2 只作失敗反例
- 不把已撤回的相對優勢比較／1+1>2／品質成本優勢重新列為需求、限制、claim 或驗收；CEE 固定 DESCRIPTIVE_ONLY
- 不宣稱 host attestation、無限制 Native Plan E2E 已通過、正式 qualification、release 或解除 HOLD/license；R2-P7-PG 與 R2-P8 仍 PLANNED
- 不捏造 telemetry、raw event、child agent ID、worktree、許可證或簽章；缺值保留 UNKNOWN/MISSING/NOT_RUN
- 不新增第四 plugin/runtime/scheduler/daemon/第二 canonical writer；不改 GitHub ruleset/required check；不量測或恢復已撤回之相對優勢比較 claim；外部獨立評測不下載不執行（僅可選待辦）
- r10 不新增第四 plugin/runtime/scheduler/daemon；不改 GitHub ruleset/required check；不執行外部獨立評測、不要求 J5/宿主簽章；作品授權維持現狀；CEE 固定 DESCRIPTIVE_ONLY
- r11 不新增第四 plugin/runtime/scheduler/daemon；不把 J5/外部評測/作品授權列為阻斷；不改 ruleset/required checks
- AES 不硬編 CNPGP 85/75/80 或任何領域專屬門檻；無目標環境的領域項目保持 scoped NOT_RUN
- 不以 v1 AMBP 名義修改已發布 tags / 歷史 release ZIP bytes / r8-r12 evidence
- 不新增第四外掛、第二 planner/scheduler/daemon 或第二 canonical writer
- 不把 r12 FSAR、pytest 綠燈或 STRUCTURAL_PASS_ONLY 當 v1 正式驗收
- 不以 MVP、sample、P0-only 或後補方式縮小 v1 最終施工範圍
- r15 candidate 不自動 release、不建立或移動 release tags、不 push 到遠端；child remote publication 需另行 Owner release grant。
- 不改寫 r14 130 REQ/208 DAG/228 AC、歷史 tags、已發布 ZIP bytes、r12/r14 evidence 或 CR 歷史列。
- 不把工作區 dirty/untracked WIP、pytest 綠燈、版本字串、metadata-only cache 或 AES-only 自報視為 completed/accepted/released。
