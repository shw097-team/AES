# T02 — Owner Intent Anchors 與原意證據報告

- **Lane / Task：** `intent` / `T02`
- **工作區：** `C:\Projects\Agent_Workspace\AES_Workspace`
- **產物目錄：** `research/aes-ambp-r16-upgrade-2026-12-24/lanes/intent/`
- **主證據：** `owner_intent_anchors.json`
  - SHA-256：`5ccaf639aa11767a80717df6c8dce85e9cabdd81e25af283e518a94d4907a1ec`
  - 擷取快照時間（UTC）：`2026-12-24T11:32:17Z`
- **重現腳本：** `extract_owner_intent.py`
- **Claim ceiling：** `TEST_ENV_ONLY`；`host_authenticity_verified=false`
- **邊界：** 本 lane 只唯讀兩個原始 rollout 與既有研究檔；只寫入 `lanes/intent/`；未修改產品、`AMBP/r16` 或歷史 `AMBP/r14`。

---

## 1. 摘要

1. **前次修復方案 session（`01a2a598-8c8b-7962-a368-3ea4ab0cd0a3`）共有 7 則真實 Owner-authored user messages，全部 7 則已抽出。**
   - 時間為 `01:11:04Z`、`02:15:19Z`、`03:10:10Z`、`03:11:59Z`、`03:15:57Z`、`05:02:03Z`、`09:48:41Z`。
2. **本次 r16 session（`01a2a774-4b45-7ec1-a860-ef85989263eb`）在擷取快照時共有 2 則真實 Owner-authored task/objective user messages，全部 2 則已抽出。**
   - 時間為 `09:53:21Z`、`11:21:49Z`。
3. **合計：** 兩個 rollout 的 `role=user` 候選共 **33** 筆；判定為 Owner-authored **9** 筆；抽出 **9** 筆（覆蓋率 9/9）。
4. **非 Owner 排除：24 筆**，其中 `environment_context` 2 筆、`subagent_notification` 22 筆；`AGENTS.md` 注入、approval-review/agent-history transcript、空白訊息各 0 筆。逐筆行號見 §3 與 JSON 的 `excluded_user_role_messages`。
5. **`O-R15-01`、`O-R15-02`、`O-R15-03` 不是這兩個 rollout 中的 Owner 原文。**
   - 三者出自前次 rollout `2026-12-24T03:18:45.298Z`、line `2486`、ordinal `2485` 的 `spawn_agent` `function_call` 參數，是 Main 寫給 `ambp-spec` 子代理的任務提示。
   - 前次 r15 的 `sources.json:206-221` 卻將三者寫成 `speaker="Owner"`、`role="explicit"`；`build_r15_candidate.py:517-531` 直接硬編此錯標；PACK01 `01-intent-outcomes.md:146-148` 再印成 `[explicit]`。
   - 本次以子字串比對檢查全部 9 個 Owner anchors，`r15_text_exactly_present_in_any_owner_anchor=false`。
6. **前次 `05:02:03Z` 的「只能提方案；AMBP 成果只能是候選並凍結」是前次 session 的 Owner 邊界；本次 `11:21:49Z` 的 Owner 已明示要對目前最新版 AMBP 作完整升級、修補、擴充與自檢修補。**
   - 不能把前次的 plan-only/freeze 邊界誤套成「本次不得編制 r16」。
   - 但本次 Owner 亦明示「不可直接縮小施工範圍或切片」；分階段施工只是 loop 內安排，最終仍須全量落地。T02 只取證，不代替 Main/T04 施工。

---

## 2. 來源 rollout 快照與總數

快照以穩定讀取取得；`current_r16_session` 在擷取當下仍可能被 Main 持續附加，因此 `rollout_file_sha256`、bytes、lines 是**快照值**。每個 anchor 另存 `source_line_sha256`；若 rollout 只在尾端成長，已抽取行的 line hash 與 locator 仍可穩定重驗。

### 2.1 前次修復方案 session

- **Session ID：** `01a2a598-8c8b-7962-a368-3ea4ab0cd0a3`
- **Rollout：** `rollout-2026-12-24T09-09-27-01a2a598-8c8b-7962-a368-3ea4ab0cd0a3.jsonl`
- **快照 SHA-256：** `228f4b1511656d33b66bc98229052fb4ec83b7c5ef0d254f2a45519d6992e774`
- **大小／行數：** `13,364,745` bytes／`5,388` lines
- **`role=user` 候選：** 25
  - Owner-authored/extracted：**7**
  - excluded：**18**（`environment_context` 1、`subagent_notification` 17）
- **Owner 時間範圍：** `2026-12-24T01:11:04.425Z` 至 `2026-12-24T09:48:41.260Z`

### 2.2 本次 r16 session

- **Session ID：** `01a2a774-4b45-7ec1-a860-ef85989263eb`
- **Rollout：** `rollout-2026-12-24T17-49-06-01a2a774-4b45-7ec1-a860-ef85989263eb.jsonl`
- **快照 SHA-256：** `41ef8c330c36c1fca966bbc214ad2eae8af0567342de0fa010c6edf65e2095fe`
- **大小／行數：** `5,475,354` bytes／`1,713` lines
- **`role=user` 候選：** 8
  - Owner-authored/extracted：**2**
  - excluded：**6**（`environment_context` 1、`subagent_notification` 5）
- **Owner 時間範圍：** `2026-12-24T09:53:21.561Z` 至 `2026-12-24T11:21:49.798Z`

---

## 3. Filter 規則、非 Owner 排除與去敏

### 3.1 Filter 規則

只納入同時滿足下列條件者：

1. JSONL record `type == "response_item"`；
2. `payload.type == "message"`；
3. `payload.role == "user"`；
4. text 來自 `payload.content[*]` 中 `type == "input_text"` 的 block，依序串接；
5. 再排除以下 synthetic / non-Owner 類型：
   - `<environment_context>` 注入；
   - `<subagent_notification>`（子代理完成／狀態通知）；
   - `AGENTS.md`／`<user_instructions>` 注入；
   - approval-review 或 agent-history transcript；
   - 空白 user-role payload。

`assistant`、`developer`、`system`、tool、`function_call`、`function_call_output` 等 record 不在 `role=user` 候選內，不列為 Owner。子代理派工訊息即使含看似指令的內容，只要位於 `function_call` 參數或 `subagent_notification`，都不會進入 anchors。

### 3.2 排除明細

**前次 rollout（18 筆非 Owner）：**

- `environment_context`：line `4`
- `subagent_notification`（17 筆）：lines `667, 697, 698, 887, 1100, 1783, 1799, 1885, 1991, 2181, 2706, 2714, 2874, 2904, 3270, 4516, 5077`

**本次 rollout（6 筆非 Owner）：**

- `environment_context`：line `4`
- `subagent_notification`（5 筆）：lines `464, 535, 666, 907, 1346`

`AGENTS.md` 注入、approval-review transcript、空白 user-role：兩個 rollout 均為 **0** 筆。JSON 內仍完整記錄每筆 excluded 的 line、ordinal、timestamp、classification、reason、raw-text sha256/bytes、line sha256；不複製通知全文。

### 3.3 去敏與 hash 定義

- `verbatim_text` 是**去敏後**的原始 Owner payload 文字；本次共 4 則 Owner 訊息含有本機憑證檔路徑，均已替換為 `<REDACTED_CREDENTIAL_FILE_PATH>`：
  - `O-PREV-01`（1 次）
  - `O-PREV-02`（1 次）
  - `O-PREV-05`（1 次）
  - `O-CUR-02`（1 次）
- 其餘 5 則 `redaction_applied=false`。
- **未輸出任何 credential value 或原始 credential/API-key 檔路徑。** 去敏規則亦涵蓋常見 token、Bearer、private-key block、key=value secret 型態；本次實際只觸發 credential file path 規則。
- `redacted_text_sha256`：對存檔的 `verbatim_text`（去敏後）UTF-8 bytes 計算 SHA-256。
- `source_raw_text_sha256`／`source_raw_text_bytes`：對**去敏前**由 JSONL 抽取的 Owner payload 文字 UTF-8 bytes 計算；原始敏感文字不落盤。
- `source_line_sha256`：對原始 JSONL line bytes（不含換行）計算 SHA-256。
- `locator`：`session:<session_id>/<timestamp_utc>/line:<line_no>`。

---

## 4. Anchor 清單

> 表中「分析標籤」只是本 lane 的導讀，不是 Owner 原話；逐字證據以 JSON 的 `verbatim_text` 與 rollout locator 為準。所有 raw hash / redacted hash / line hash 已重算驗證通過。

| Anchor | Session | Line / Ordinal | Timestamp (UTC) | Raw bytes | Redaction | 分析標籤 |
|---|---|---:|---|---:|---|---|
| `O-PREV-01` | 前次 | L8 / o7 | `2026-12-24T01:11:04.425Z` | 1,944 | 憑證路徑×1 | 首次 AES/CKRS/Compiler/FDE RCA 任務 |
| `O-PREV-02` | 前次 | L1421 / o1420 | `2026-12-24T02:15:19.368Z` | 2,040 | 憑證路徑×1 | 延續深度 RCA：真升級或只改版號 |
| `O-PREV-03` | 前次 | L2377 / o2376 | `2026-12-24T03:10:10.386Z` | 126 | 無 | 問是否修 AMBP、如何防再發 |
| `O-PREV-04` | 前次 | L2389 / o2388 | `2026-12-24T03:11:59.783Z` | 124 | 無 | 問是否有新 SESSION 可執行的完整方案 |
| `O-PREV-05` | 前次 | L2401 / o2400 | `2026-12-24T03:15:57.045Z` | 1,820 | 憑證路徑×1 | 可執行解決方案＋七維度＋全部問題缺口 |
| `O-PREV-06` | 前次 | L4606 / o4605 | `2026-12-24T05:02:03.923Z` | 152 | 無 | 只能提方案；AMBP 成果須列候選並凍結 |
| `O-PREV-07` | 前次 | L5229 / o5228 | `2026-12-24T09:48:41.260Z` | 473 | 無 | 查升格/上推/本地、衛生整理、CLOSEOUT/HANDOFF |
| `O-CUR-01` | 本次 | L8 / o7 | `2026-12-24T09:53:21.561Z` | 1,645 | 無 | RCA 原意保存缺口＋完整報告＋升級方案 |
| `O-CUR-02` | 本次 | L1498 / o1497 | `2026-12-24T11:21:49.798Z` | 2,374 | 憑證路徑×1 | 整合前回合、全量升級 AMBP＋自檢修補＋驗收 |

---

## 5. 前次 session 的 Owner 真正要求

依時間順序，7 則各別內容如下（關鍵 qualifiers 以原詞保留；完整文字見 JSON anchor）：

1. **`O-PREV-01`（01:11:04Z）— 首次 RCA 範圍與執行框架**
   - 要對「歷史原始意圖／原意／討論／方案／報告／藍圖」及 Codex AES 專案內全部編制 AMBP 的 session，做 RCA、交叉比對與鑑定。
   - 具體研究問題：「CKRS、Compiler、FDE」相關升級是否都被窄化成升級「AES主體」。
   - 必須使用新版「AES、AES-CKRS」外掛＋工具鏈，先設 Goal/PLAN/TASKS，使用多子代理＋JIT orchestration＋HARNESS＋LOOP＋動態 DAG 自動執行至全部完成。
   - 授權使用本機憑證（路徑已遮罩）推送至執行目標 REPO；交付須歸位 `AES_Workspace`。
2. **`O-PREV-02`（02:15:19Z）— 深度 RCA 與根因＋解法**
   - 延續前回合，對歷史意圖與各版本 AES-CKRS、AES-PA-ASES Compiler、FDE 的**實質內容**做 RCA。
   - 核心判斷：是否真的有對應且真實內容的實質升級，而非只有改版本號？或大部分實質升級都被窄化到 AES 主體？
   - 明確要求研究整個事件根因及對應解決方案；沿用 Goal/PLAN/TASKS、多子代理、JIT/HARNESS/LOOP/動態 DAG 與推送/本地歸位要求。
3. **`O-PREV-03`（03:10:10Z）— AMBP 修補與防再發追問**
   - 「依照本SESSION的研究結果，是否要對AMBP進行對應修補?該如何防止類似事件再度發生?」
4. **`O-PREV-04`（03:11:59Z）— 可交給新 SESSION 的完整方案追問**
   - 「你前輪的研究結果，是否已經有完整解決方案，可讓新SESSION使用AES執行解決方案?」
5. **`O-PREV-05`（03:15:57Z）— 可執行方案的正式任務**
   - 研究角度轉為「可執行的解決方案」。
   - 必須整合歷史藍圖/討論文件與本 session 全部研究報告，依七維度：**用戶現況、原始意圖、設計/升級原意、需求/痛點、技術選型、目標、要求**。
   - 必須針對「目前最新的AMBP和AES全棧全內鏈套件的實際內容」，產出可解決「全部問題、缺口」並「防範以後再度發生」的「完整可執行方案」。
   - 保留 Goal/PLAN/TASKS、多子代理＋AES全棧＋完整工具鏈、JIT orchestration/HARNESS/LOOP/動態 DAG、推送與本地歸位要求。
6. **`O-PREV-06`（05:02:03Z）— Owner 邊界更正**
   - 原文：「注意，你只能提出「**完整可執行方案**  」  ，若是已經動到AMBP或進行新AMBP的編製，那必須把成果列為候選並凍結」。
   - 這確立前次 session 的 plan-only／candidate-freeze 邊界：不能自行把新編 AMBP 升格為 canonical 或宣告已施工。
7. **`O-PREV-07`（09:48:41Z）— 結案三要求**
   - 查核過審方案是否已「從候選升格為主用」且「上推和本地指定資料夾」。
   - 做本 session 完整本地工程衛生整理：相關檔案歸位，或依生命週期刪除。
   - 完成結案、移交，產出完整 `CLOSEOUT` 和 `HANDOFF`，使 Owner 可在全新 session 續作未完項目。

**前次 Owner 沒有明示的具體設計：** 固定版本號（例如 `1.1.0/0.8.0/0.6.0/0.5.0`）、固定配額（16 REQ／17 tasks／48 AC／25 Oracle／15 mutants／16 CUs）、特定雙閘門 token 名稱、特定 schema 欄位名與 harness 實作。Owner 明示的是研究問題、七維度、全部問題/缺口、防再發、完整可執行方案、執行框架、推送/歸位與候選凍結。

---

## 6. 本次 r16 session 的 Owner 真正要求

本次 rollout 在快照時有 2 則真實 Owner task/objective messages：

1. **`O-CUR-01`（09:53:21Z）— 原意分析/保存缺口的 RCA 任務**
   - 以 RCA 角度研究：「AES 全棧／全內鏈 RCA 後續的完整可執行修復方案」session 所發現的內鏈瑕疵/缺口，是否由目前 AES 全棧相關內鏈套件在「分析、保存用戶原意」功能上的缺口或瑕疵所導致。
   - 要求完整報告與對應的 AES 全棧內鏈套件升級修補方案。
   - 要求先設 Goal/PLAN/任務清單；啟用原生多子代理、指定外掛與相關工具鏈；以 JIT orchestration＋HARNESS＋LOOP＋動態 DAG 進行「研究→審查/檢查/測試→再研究→RCA→修補→驗收」，直到完成。
   - 明確要求網路搜索 `2026-11-01` 以後最新資料（技術社群論壇如 GitHub、arXiv、網站、專業研究），並將搜索資料、Owner 原意/需求/痛點/要求/目標及全部相關資料做研究分析＋交叉比對＋評估/鑑定/規劃。
   - 交付須妥善放置 `AES_Workspace`。
2. **`O-CUR-02`（11:21:49Z）— AMBP 完整升級、修補、擴充與自檢修補**
   - 必須整合前回合 RCA 研究報告與前次「完整可執行修復方案」session 的修復方案，整合全部問題、瑕疵、缺口。
   - 必須依「用戶現況、原始意圖、設計原意、需求、目標」及 AES 全棧/全內鏈的原意分析/保真能力，對目前最新版 AMBP 進行**完整升級、修補、擴充**，並進行自檢修補。
   - 要求先設 Goal/PLAN/任務清單；明示「新版AMBP不可直接縮小施工範圍或切片」，可在施工 LOOP 內分階段，但**最終必須完整全量版本落地實作施工**。
   - 要求多子代理＋「AES、AES-CKRS、AES-PA-ASES Blueprint Compiler」＋完整工具鏈；以 JIT orchestration＋HARNESS＋LOOP＋動態 DAG 自動化「編制升級AMBP→檢測/審查/檢查→研究→RCA→修補→回歸→驗收」。
   - 明列交付前必須做的檢查/修補項目：
     - 破壞性缺漏測試；
     - 來源反向檢查；
     - 整合/升級回歸審查；
     - 飄移審查；
     - 需求覆蓋審查；
     - 原意保真審查；
     - 全部工具/技術/選型/工作流/開源項目的覆蓋度、具名、防降級審查；
     - 可行/可達成性檢查；
     - 全系統單一單人 Owner；
     - Native E2E 自主執行閉環；
     - 適合無人值守高自動化執行；
     - 內部衝突、各種阻斷、鏈路問題、治理過重。
   - 要求收到獨立審查通知、沒問題才可結案；授權使用本機憑證（路徑已遮罩）推送至執行目標 REPO；交付置於 `AES_Workspace`。

**本次 Owner 沒有明示的具體設計：** 預期總數 `156 REQ / 235 DAG / 306 AC`、`10` 條新原意保真 REQ、`16` 條繼承 REQ、`IC-01..IC-08`、`R-INTENT-*`、`trusted evidence pin`、具體 fail codes、6 baseline probes/19 mutants、特定 schema 類名與欄位名。這些是研究/規劃模型依 Owner 目標提出的設計，不得回寫成 Owner 原話。

---

## 7. 哪些是 AI 提案／錯標，不是 Owner 明示

### 7.1 `O-R15-01..03` 的錯標證據鏈

| 檢查 | 結果 |
|---|---|
| 前次 rollout 真實 Owner 訊息數 | **7**（`O-PREV-01..07`） |
| `O-R15-01..03` 是否存在於任一 Owner anchor 原文 | **否**；精確子字串比對為 0 命中 |
| 三者實際來源 | 前次 rollout line `2486` / ordinal `2485` / `2026-12-24T03:18:45.298Z`，`response_item` 的 `function_call`，tool=`spawn_agent`，為派給 `ambp-spec` 的子代理任務提示 |
| 前次 r15 的錯誤標記 | `sources.json:206-221` 標成 `speaker="Owner", role="explicit"`；`build_r15_candidate.py:517-531` 硬編寫入；PACK01 `01-intent-outcomes.md:146-148` 印成 `[explicit]` |
| 下游影響 | `traceability-additive.tsv:2-17` 的 16 條 additive REQ 均以 `O-R15-01/02/03`＋報告＋GOAL 為來源，形成「子代理任務冒充 Owner explicit」的 authority laundering |
| 真實 Owner 現行指令是否進入 r15 `sources.json` | **否**：對 r15 `sources.json` 搜尋 `你只能提出`、`若是已經動到AMBP`、`可執行的解決方案`、`目前最新的AMBP` 均為 0 命中；r15 只有 35 turns＝r14 的 32 turns＋3 條錯標 O-R15 |

具體而言：

- **`O-R15-01`**（保留 r14 130/208/228、additive `REQ-AES-131..`、PA runtime packaging、child_runtime cache、CKRS CLI/version、write_scope exclusivity、CR closure、mirror sync、binding_v1 receipt、installed-only E2E、child publication、docs sync、anti-regression、CEE/JIT/prefab、release gate 等）是**子代理任務設計**，不是 Owner 原話。
- **`O-R15-02`**（dirty WIP 不可當完成、addendum 吸收未提交工作、committed HEAD 才是基線）是子代理任務文字；不在前次 rollout 的 7 則 Owner 訊息中。
- **`O-R15-03`**（Owner authorization draft 限制語義：可施工、不得自動 release、不得改歷史）亦為子代理任務文字；不在前次 rollout 的 7 則 Owner 訊息中。

> 注意：這只證明三者不是**該 rollout 的 Owner 原文**，不主張它們在世界上從未由 Owner 以其他方式表達；若其他歷史 session 有類似 Owner 原話，必須另附該 session 的原始 locator/hash 才能作為 Owner anchor，不能沿用 r15 的錯標。

### 7.2 其他 AI／工程提案（不得冒充 Owner explicit）

| 項目 | 出處示例 | 判定 |
|---|---|---|
| r15 固定配額：16 REQ（`REQ-AES-131..146`）、17 tasks（`T209..225`）、48 AC（`AC-AES-229..276`）、25 Oracle cases、15 mutants、16 change units | 前次交付 `CANDIDATE-FREEZE.md`、`CLOSEOUT.md`、r15 bundle/validation | **AI 設計／工程化配額**，Owner 未指定這些數字 |
| 固定版本列車 `AES 1.1.0 / CKRS 0.8.0 / Compiler 0.6.0 / FDE 0.5.0` | 前次 `deliverable` 自標「建議」；後被寫入 DAG/AC/Oracle | **AI 提案**；Owner 只說「目前最新的實際內容」 |
| `AMBP_AUTHORIZED_FOR_CONSTRUCTION` 與 child `release-grant.json` 雙閘門、sealed HOLD 等 token 流程 | 前次 `OWNER-AUTHORIZATION-DRAFT.md`、`RUNBOOK.md` | **AI 設計**；Owner 只要求「候選並凍結」與不得自動升格 |
| `FROZEN_CANDIDATE_FOR_HANDOFF` 狀態名、r15 mirror sync 政策、exact set sha 等實作細節 | 前次 freeze/handoff/validation | **AI 工程標籤**（用來落實 Owner freeze 語意，但不是 Owner 原詞） |
| 本次 r16 預期 `156 REQ / 235 DAG / 306 AC`、10 條新原意保真 REQ＋16 條繼承 REQ、`IC-01..IC-08`、`IntentAnchor/IntentAtom/IntentProjection/SemanticDelta`、trusted evidence pin、具體 fail codes、6 baseline probes/19 mutants | 本次 `GOAL.md`、`PLAN.md`、`INTENT_FIDELITY_UPGRADE_PLAN.md` | **AI 研究/施工設計**；Owner 給的是 RCA/保真/全量/自檢/獨立審查目標，不是這些特定識別碼或數字 |
| 保留三個既有 runtime/plugins、不新增第四 runtime/第二 scheduler/第二 planner | 本次 `GOAL.md`／PLAN | 屬研究基線／歷史架構約束的繼承與 AI 規劃；**不在此 9 則 Owner anchors 的明示文字中**。若需升格 Owner-explicit，應另引歷史 Owner anchor |
| `TEST_ENV_ONLY`、`host_authenticity_verified=false` | 研究治理設定 | 研究 claim ceiling，不是 Owner 任務原話 |
| 具體檔案路徑、函式名、函式簽名、test case 名、rollout/manifest 結構 | 前次與本次研究/施工方案 | **AI 技術設計**，非 Owner 明示 |

### 7.3 真正由 Owner 明示、不可被誤升格抵銷的 qualifiers

- 「**全部**問題、缺口／**全部**研究報告／**目前最新**的實際內容」；
- 「**只能**提出完整可執行方案」與「**必須**列為候選並凍結」（前次）；
- 「**不可**直接縮小施工範圍或切片」與「**最終必須**完整全量落地」（本次）；
- 七維度框架（用戶現況、原始意圖、設計/升級原意、需求/痛點、技術選型、目標、要求）；
- 本次的檢查清單（破壞性缺漏、來源反向、回歸、飄移、需求覆蓋、原意保真、工具/技術/選型/工作流/開源覆蓋/具名/防降級、可行/可達成、單一單人 Owner、Native E2E 自主閉環、無人值守、內部衝突、阻斷、鏈路、治理過重）；
- 獨立審查後才可結案；推送與產物歸位 `AES_Workspace`。

---

## 8. 驗證與重跑

- JSON 已檢查：9 anchors、33 role-user candidates、24 excluded、無 secret 或原始 credential path；所有 `source_raw_text_sha256`、`source_raw_text_bytes`、`source_line_sha256`、`redacted_text_sha256` 均已重算吻合。
- `r15_synthetic_owner_marker_check.r15_text_exactly_present_in_any_owner_anchor` 為 `false`；r15 `sources` 中三條仍為 `speaker="Owner"` 的錯標事實已記於 JSON 供下游修補。
- 重跑方式：

```powershell
python research\aes-ambp-r16-upgrade-2026-12-24\lanes\intent\extract_owner_intent.py
```

重跑會重新讀取兩個 rollout 的當時快照；若本次主 session 已繼續增長，`current_r16_session` 的快照 bytes/lines/sha 可能更新。本次交付以 JSON 記載的 `2026-12-24T11:32:17Z` 快照與各 anchor line hash 為準。
