# CKRS 深研／長程／RLM／專業研究工具 — 獨立 Fit-Gap 研究備忘

**版本**：`2026.12.14-r1`｜**範圍**：r1 §4、§5.1–5.9、§7；Owner 五輪原意；薄 EXECPLAN M03–M08（研究收斂）｜**性質**：唯讀研究候選，不構成產品驗收、採納或施工授權。
**作者角色**：fresh-context 研究子代理（獨立於 Main 的規格撰寫）；本備忘僅為 SUPPORT。

## 1. 定位與 Owner 原意對齊

Owner 對 FAR→CKRS 的核心原意可歸為五條：完整研究能力不得為求輕薄而裁減；重構須「最小自建、最大既有 Runtime 復用」；能支援 PA-ASES 的設計選型與「研究→RCA」，亦可獨立泛用；須能接不同使用者的現有 KB／Session 文件／指定資料夾；兩產品共用工具不得重複同時運行。r1 據此裁決為「可組合 Stack＋單一 Native 宿主」，拒絕純 Router（無來源覆蓋與成果整合保證）與固定全量 Stack（治理過重），也拒絕第二通用 Research Runtime。本備忘認同該架構方向，但把「工具存在」與「CKRS 已具備該能力」嚴格分開：r1 §4 全數為外部技術 `SUPPORT`／具體版本與平台適配 `UNVERIFIED`，任何 CKRS 工作行為僅屬設計候選。

## 2. 逐項 Fit-Gap

| 工具 | 角色 | 採用條件 | 證據 | 不可用時降級 |
|---|---|---|---|---|
| **Hyperresearch** | CORE 深研整合：scoped pipeline、原生 run artifacts、持久 Vault、引用核證 | isolated 研究根、精確 pin/license；Stop Hook 只在 scope 內且 diff 讀回；Vault 路徑隔離；resume 實測；不接管全域 AGENTS/Hook | **UNVERIFIED**（repo/CHANGELOG 一手為 SUPPORT；Windows 相容、Hook 行為、完整 claim 機制缺第二獨立證據，CR04） | Native Subagents 多源限域深研；成果標 LIMITED；不宣稱 Hyperresearch 已跑 |
| **Native Subagents** | 並行拆分來源／假設／獨立實驗；Main 唯一整合與 canonical writer | 真平行委派可讀回；互斥候選寫域；取消與 budget 紀錄；父權限探針 | **SUPPORT**（官方介面存在；W05 記錄子代理繼承父權限、部分 per-agent config 不生效，真隔離須宿主強制） | 降級單線序列研究；不得以 worker 回報當驗證；能力不足不稱多代理 PASS |
| **RLM** | 大語料外部化＋程序化選取＋真遞迴上下文研究 | 具真 recursive call/讀回 trace、固定大 corpus oracle、sandbox/OS effect、token 與資源上限、與宿主 scheduler 不衝突；Prime 未資格前停用 | **UNVERIFIED**（W14 僅研究方向索引，非特定 provider 實測；CR08） | 第一路徑：corpus 切片＋程式化選片＋有界子代理回讀＋原文定位；有價值但**不通過 REQ16** |
| **last30days** | 近期社群／GitHub／新聞的近時研究 specialist | 精確 pin（r1 引 v4.10.0 左右）、真 engine 入口、來源日期可補足；任意 44 天窗不得偷換固定 30 日 | **UNVERIFIED**（上游 repo/版本為 SUPPORT；無本案實跑，CR10） | Native web search 限定時間窗；報表標日期快照，不冒充趨勢即時動能 |
| **ARIS** | 精選文獻／實驗／review／citation／meta 研究方法庫 | 只選具名 skill，不裝完整科研 runtime；逐 skill 版本、license、安全掃描、外部 Reviewer 依賴須核；不取得 CKRS 最終裁決權 | **UNVERIFIED**（原 repo 11/24 更新為 SUPPORT 方向；第三方索引有安全警告；CR10） | Matt Pocock／Superpowers 既有 research 與 systematic-debugging 方法；文獻集合可改 PaperQA2 類工具評估 |
| **Context7** | 版本化 API／函式庫文件查詢 | 先匹配庫與版本，再回官方原文；認證、配額、費用、資料外送另授權 | **UNVERIFIED**（官方安裝/release 為 SUPPORT；4.9.9 與費率僅第三方記載，CR05/10） | 官方文件站直讀＋本地版本文件；缺原文核對的結論標單源 |
| **Firecrawl** | 網頁提取 specialist（搜尋、抓取、解析） | 安全政策前置；公開通道仍受 U1 GET-only／無 credential／30s／256KB／allow roots 約束，隱式 POST/auth/重導差量須 CR05 批准 | **UNVERIFIED**（官方 plugin 與整合頁為 SUPPORT；無同版本獨立實跑） | 本機 Trafilatura／受控 httpx；仍不合 policy 則 Web SKIPPED，不宣三通道完整 |

## 3. 跨項 Gap 判讀

- **能力真值**：Hyperresearch、last30days、ARIS、Context7、Firecrawl 皆無 PA-ASES 已用證據；r1 明言不預設衝突，但也不得因「安裝成功」推論「研究品質合格」。
- **證據語義**：工具回傳成功、cite 字串、worker 回報均不直接證真；重大技術主張需兩獨立真來源，同源 mirror／聚合轉述不計第二源。本次備忘自身即屬單一研究視角。
- **父權限風險**：子代理繼承父權限使「讀-only 研究」不能靠 prompt 保證；若宿主無法限權，必須降級單線或隔離 Session，而非假設 worker 安全。
- **長程與背景**：真正可恢復性需中斷／重啟後原狀讀回、無重送外部效果；「Chat 會在背景自行執行」不得作為承諾。

## 4. 本次不可宣稱

1. **真背景研究**：未在宿主觀測到背景連續執行、cancel、資源上限即不得宣稱。
2. **真 RLM／真遞迴**：分塊搜尋、摘要聚合、長 context 均不等於 recursive execution。
3. **Windows 相容**：Hyperresearch、last30days、QMD 等 Windows 實跑未證，不得以 repo 支援宣告。
4. **Hook 真生效與 scope 隔離**：Stop/SessionStart Hook 未做 isolated diff 前不得宣稱載入。
5. **專業工具已接入 CKRS**：七項皆無本案 Loader／工具調用／版本讀回，不得稱「已整合」。
6. **研究品質合格**：CKRS 未跑 DRBench 或任何 benchmark，不得以外部數字代填。
7. **完整三通道研究**：Web SKIPPED／KB NOT_CONFIGURED 時不得宣 COMPLETE。
8. **正式採納／產品完工**：CR04/08/09/10 未閉合，任何結論僅為候選。

## 5. 後續驗證步驟（本次不施工）

1. **CR04｜Hyperresearch 隔離實證**：在獨立研究根以精確 tag 安裝，執行一次真研究；diff AGENTS/Hook/設定前後、讀回 Vault 與 run artifacts、驗證 resume 與子代理父權限，附 license 與安裝收據。
2. **CR08｜RLM 資格閘**：以固定大語料 oracle（答案跨段、單次 context 不足）跑候選 provider，保留完整 recursive call trace、sandbox/OS effect 與 token 上限紀錄；無 trace 即判 NOT_RUN 並停用。
3. **CR09｜長程與中斷矩陣**：對目標宿主執行長任務 → kill → restart → reconcile，核對原狀、剩餘預算、無重送外部效果與 cancel 可停止；不能背景時記錄限制並移除宣稱。
4. **CR10｜Specialist 逐項接線核對**：對 last30days／ARIS／Context7／Firecrawl 各取上游 commit/tag/checksum、license、安全掃描與官方入口實跑；驗證日期窗、版本匹配、費率與 credential policy，取得第二獨立證據。
5. **CR04/05/10｜共存與權限負測**：在 CKRS 與 PA-ASES 同時啟用情境下，證明共用工具單次運行、無重複呼叫與治理互鎖；並以負測確認 worker 寫入、未准 POST/auth、越界 roots 與超權 Hook 均被真拒。

## 6. 三行摘要

- **可立即採用**：Native Subagents 作有界並行研究＋Main 唯一整合；外部化 corpus 分切片程序化檢索；官方文件與原生 web search 作一般與近時研究備援。
- **需 HOLD**：Hyperresearch 深研整合、last30days／ARIS／Context7／Firecrawl 接線、真背景與 resume，均待 CR04/09/10 實證閉合。
- **絕不可冒充**：真 RLM 遞迴、Windows 相容、Hook 已生效、專業工具已整合、完整三通道 COMPLETE、產品驗收或正式採納。
