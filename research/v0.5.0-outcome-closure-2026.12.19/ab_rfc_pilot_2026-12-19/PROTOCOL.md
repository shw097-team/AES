# CKRS v0.5.0 vs Native — 公開 RFC 分層多題 Pilot 協議

狀態：**PRE-REGISTERED / 公開 RFC 語料，不含 HQMCF 私有資料**

## 1. 目的與主張範圍

先用既有的 dev-split RFC 題目做 v0.5.0 隔離 A/B pilot，檢查：

1. 在極簡短任務句下，v0.5.0 + 對應工具鏈的 wall time 是否 ≤ Native 的 1.5×；
2. main tokens 是否 ≤ Native 的 2.0×，且 aggregate tokens 也單獨報告；
3. 盲評品質是否有方向正確的勝出訊號，或是否暴露回歸／RCA 缺口。

本輪是 **4 題 × 2 臂 × 1 repeat = 8 格**的 pilot，取樣自既有
`research-capability-formal-v2-2026.12.18` dev split，每層一題：
`S1-02`、`S2-03`、`S3-02`、`S4-03`。它不是 held-out formal benchmark，
也不是 48 題 × 2 repeats 的正式矩陣；結果只能作為 directional pilot，
不得外推為「所有研究任務全面勝過 Native」。

## 2. 授權與資料邊界

- 使用公開 RFC 原文（RFC 6749、7636、9449、9700）與既有 RFC 題目；
  **不傳送 HQMCF 或任何私有客戶資料**。
- 使用已授權的本地 Codex credential 複本、loopback model router
  `127.0.0.1:10102`、OpenCode Go key，於獨立 child process 中呼叫
  `opencode-go/deepseek-v4.1-flash`（reasoning high）。
- 每格 independent `CODEX_HOME`；執行後移除複製的 `auth.json`；
  憑證內容不輸出、不入庫。

## 3. 實驗臂與 Prompt（唯一差異）

- CKRS 臂：官方 Codex CLI 從本地 CKRS product 安裝 `ckrs@ckrs-local`
  v0.5.0，驗證 `plugin_tree_sha256` 等於產品樹。
- Native 臂：fresh `CODEX_HOME`，不含 CKRS plugin/cache/config。

每題兩臂的 prompt 字串只差開頭 `掛載`／`不掛載`：

```text
[CKRS]   你必須掛載使用 CKRS v0.5.0 外掛程式 + 對應工具鏈。<同一任務句>
[Native] 你必須不掛載使用 CKRS v0.5.0 外掛程式 + 對應工具鏈。<同一任務句>
```

同一任務句（兩臂完全相同）：

```text
請僅依目前工作目錄中的 RFC 原文回答下列問題，並清楚標示檔名、章節與行號作為佐證：

<suite.json 的原始 question>
```

每格 `work/` 預先複製相同的 4 份公開 RFC；原始種子檔若未被改寫，不會被
計入交付檔。任何種子檔改寫會記錄為 `seed_mutated` 並使該輪無效。

## 4. 隔離與公平控制

- 每格使用全新 `CODEX_HOME`、`work/`、`TEMP/TMP`，不共用 rollout 或交付目錄。
- 同一 task 的 Native/ckrs 兩格以獨立 `codex exec` 程序併行；
  每格工作目錄由中性 `cell-01/02` 命名。
- 每格使用與宿主 Codex app 相同的可用 sandbox 路徑：
  child config 設 `prefer_mxc = true` 與 `windows_sandbox_service = true`
  （`[windows] sandbox = "elevated"` 不變），避免 legacy elevated
  provisioning 服務偶發不可用而只讓部分臂重試成功。
- 正式拉格前，driver 先在獨立 scratch home 執行一次不計入測量的小型
  runtime probe（同一個 `codex.cmd` 與 home config），要求
  `exec_command` 成功且無 provisioning／package-identity 錯誤；失敗即中止。
- 交付檔與最終訊息複製到盲評輸入時去掉臂標籤與 top-level `ckrs*` 名稱；
  mapping 只存在於 judge input 之外。
- 邏輯目錄隔離不是 OS 等級安全邊界；此限制須在報告保留。

## 5. Telemetry

- Wall：取 rollout 最後一筆 `task_complete.duration_ms`；若無則退回
  first→last timestamp span。另記錄 exec elapsed 與 aggregate tokens。
- Main tokens：取 main rollout 最後一筆 cumulative
  `total_token_usage.total_tokens`；不逐筆相加。
- Aggregate tokens：加總該格所有新 rollout 的最終 cumulative total。
- 比率 = CKRS 四格平均 / Native 四格平均。預算門檻：
  - wall（activity_seconds）≤ 1.5×；
  - main tokens ≤ 2.0×；
  - aggregate tokens ≤ 2.0×（同樣必須通過）。

## 6. 盲評

- 2 位 fresh-context 子代理盲評者，只讀各自的 `judge_input/j1` 或 `j2`
  目錄；不得讀取 mapping、repo 或本對話歷史。
- 盲評輸入為中性 `CASE-01..08`、`CASE.json`（含原題、required_points、
  critical_errors、rubric_notes）、`TASK_INDEX.json` 與 `rubric.json`。
- 每案依 8 個維度各評 0–4 分（每案每裁判滿分 32），另列
  `required_points_covered`、`critical_errors` 與 notes。
- 每題兩案中選出 `preferred_case`（較佳 CASE id 或 `tie`）。
- 評分後才以 `control/rfc_mapping.json` 解封。

## 7. 預先登記的 Pilot Gates

以下條件必須全部成立才標為 `PASS_PILOT_ONLY`：

1. 8 格全部 `valid=true`、exit 0、無 timeout、無 `seed_mutated`，
   runtime probe `ok=true`，且每格 raw stdout 無
   `Failed to create unified exec process`、
   `provisioning service is unavailable`、
   `registered Core process has no package identity` 等
   sandbox infrastructure 錯誤；
2. 產品版本 0.5.0，且各 CKRS 格安裝樹 SHA-256 等於產品樹；
3. 四題平均 wall（activity_seconds）CKRS / Native ≤ 1.5×；
4. 四題平均 main tokens 比率 ≤ 2.0×；
5. 四題平均 aggregate tokens 比率 ≤ 2.0×；
6. 兩位盲評者各自計算的四題平均總分，CKRS 均嚴格高於 Native；
7. 8 個（2 裁判 × 4 題）task-preference 決定中，
   `CKRS` 被選為較佳的票數嚴格多於 `Native`（`tie` 不計）；
8. CKRS 臂的 critical errors 總數為 0。

若 telemetry/成本通過但品質條件未全數成立，裁決為
`COST_PASS_QUALITY_NOT_PROVEN`；若成本門檻失敗為 `COST_FAIL`；
若任何格無效為 `INVALID`。任何未通過都必須保留反證與限制，不得更換
裁判或重跑同一列碰運氣；需要修改時登錄新 iteration。

## 8. 產物與後續

- 執行 receipt、blind mapping、裁判 JSON、compact reports 與結果寫入
  `work/ckrs-v05-upgrade-2026.12.19/ab_rfc_pilot_2026-12-19_r1/`；
  精簡證據封存到 repo 的 `research/v0.5.0-outcome-closure-2026.12.19/`。
- 若 pilot 揭露 v0.5 缺陷，進行 RCA／修補／回歸，再評估是否需要新 iteration。
