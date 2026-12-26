# L1 唯讀子代理｜2026-12-26 Codex Session 實況量化

> 範圍：只讀 `C:\Users\user\.codex\sessions\2026\12\26\*.jsonl`，輸出只寫本 lane。  
> 資料快照：**2026-12-26 20:33:45（Asia/Taipei，UTC 12:33:45Z）**。此後活躍 thread 仍可能追加，故活躍 session 的主代理工具數均視為**下限**。  
> 對應機器資料：`metrics.json`；重跑腳本：`analyze_sessions.py`。

## 1. 摘要

- **總盤點**：當日目錄 139 個 JSONL；以 `session_meta.source` 判斷，**10 個 top-level rollout 檔代表 9 個唯一 main session**，其餘 **129 個非 top-level rollout 全數排除**於主代理工具數。CMITP R4 因 20:27:13 另開同 `session_id` 的續寫檔，需把兩段合併計算。`[E1/E2]`
- **08:39 AES 修補／r20 升階 session**（`01a2afc9-…`）：**1,819 次**主代理工具呼叫；牆鐘 **11:25:54**，扣除明示 pause 後 **09:19:48**；**3 次 compaction**；`spawn_agent` 16 次、成功 15、失敗 1；檔案 **25.143 MiB**。`[E2]`
- **雙 AMBP 全量編譯**（`01a2afe2-…`）：**203 次**工具呼叫，牆鐘 **01:17:04**，0 compaction，5 次 spawn 全成功，**4.685 MiB**。`[E2]`
- **雙 AMBP 再審計＋目前 20:xx R21 活躍 thread**（`01a2b033-…`）：**至少 1,029 次**工具呼叫；牆鐘 **09:54:11**，扣除 pause 後 **07:47:06**；**2 次 compaction**；`spawn_agent` 37 次、成功 36、失敗 1；**16.911 MiB**。截至快照有 **R1–R20** 標籤／blocking 線索，**R21** 已於 20:22:21 啟動兩位審查者但尚無結果；本 thread **沒有** `update_goal complete` 或結案宣稱。`[E1/E2]`
- **CMITP R1/R2/R3 研究**（`01a2b1c2-…`）：**402 次**工具呼叫；牆鐘 **02:21:18**；0 compaction；7 次 spawn 全成功；**6.871 MiB**。18:38:16 首次宣稱完成後仍有 **179 次**呼叫、持續 **01:35:42**（R2 128 次、R3 51 次）。`[E1/E2]`
- **目前 20:18 AES 收斂研究 parent**（`01a2b249-…`，即本 L1 所屬 thread）：快照時 **76 次**呼叫，**4** 個子代理成功，0 compaction，**1.393 MiB**；仍 active，數字為下限。`[E2]`
- **CMITP R4 相鄰 thread**（`01a2b242-…`）：快照時合併兩段 rollout 後 **136 次**呼叫，6 次 spawn 成功，**3.668 MiB**；不是本任務指定的 R1/R2 主 thread，但列作校準。`[E2]`

[E1]＝直接 raw JSONL 行／欄位；[E2]＝全檔可重算彙總；[E3]＝研究判讀或限制，不是原始事實。

## 2. 關鍵 Session 總表

時間皆由記錄 timestamp 轉 **Asia/Taipei（UTC+8）**；非檔名推估。

| 代號 | 角色 | Session ID | 起訖（台北） | 牆鐘 / 扣 pause | 主代理工具呼叫 | Compaction | Spawn 嘗試 / 成功 | 檔案大小 / 行數 |
|---|---|---|---|---:|---:|---:|---:|---:|
| S0 | 08:39 AES 修補、v1.1.2/r20 升階 | `01a2afc9-6dab-70a0-8766-c994fa359d16` | 08:39:44–20:05:38 | 11:25:54 / **09:19:48** | **1,819** | **3** | 16 / **15**（1 fail） | 25.143 MiB / 11,922 |
| S1 | 雙 AMBP 全量編譯 | `01a2afe2-15f2-7d01-ba00-72e2c90009f9` | 09:09:15–10:26:19 | 01:17:04 / 01:17:04 | **203** | 0 | 5 / **5** | 4.685 MiB / 1,352 |
| S2 | 雙 AMBP 再審計＋活躍 R21 | `01a2b033-5c3f-72c2-af77-cc16d849f7a5` | 10:38:11–20:32:21（active） | 09:54:11 / **07:47:06** | **1,029（≥）** | **2** | 37 / **36**（1 fail） | 16.911 MiB / 7,309 |
| S3 | CMITP R1/R2/R3 研究 | `01a2b1c2-14cd-7bc3-8ca4-a02eac367162` | 17:52:23–20:13:41 | 02:21:18 / 02:21:18 | **402** | 0 | 7 / **7** | 6.871 MiB / 2,745 |
| S4 | 20:18 AES 收斂研究 parent | `01a2b249-bffb-7320-a84a-1b78964ddfea` | 20:18:56–20:32:57（active） | 00:14:01 / 00:14:01 | **76（≥）** | 0 | 4 / **4** | 1.393 MiB / 533 |
| S5 | CMITP R4 相鄰 thread（2 段） | `01a2b242-7fd9-71e3-b888-0b2432e4f6bb` | 20:12:07–20:33:41（active） | 00:21:34 / 00:21:34 | **136（≥）** | 0 | 6 / **6** | 3.668 MiB / 830（478+352） |

### 2.1 來源檔

| 代號 | 來源檔（皆在 `C:\Users\user\.codex\sessions\2026\12\26\`） |
|---|---|
| S0 | `rollout-2026-12-26T08-39-03-01a2afc9-6dab-70a0-8766-c994fa359d16.jsonl` |
| S1 | `rollout-2026-12-26T09-05-59-01a2afe2-15f2-7d01-ba00-72e2c90009f9.jsonl` |
| S2 | `rollout-2026-12-26T10-34-45-01a2b033-5c3f-72c2-af77-cc16d849f7a5.jsonl` |
| S3 | `rollout-2026-12-26T17-50-16-01a2b1c2-14cd-7bc3-8ca4-a02eac367162.jsonl` |
| S4 | `rollout-2026-12-26T20-18-27-01a2b249-bffb-7320-a84a-1b78964ddfea.jsonl` |
| S5 | `rollout-2026-12-26T20-10-32-01a2b242-7fd9-71e3-b888-0b2432e4f6bb.jsonl`；續段 `rollout-2026-12-26T20-27-13-01a2b242-7fd9-71e3-b888-0b2432e4f6bb_01a2b251-c7b2-7342-825c-d9c9e74ea78c.jsonl` |

### 2.2 工具類別分佈（主代理、去重後）

| Session | 終端程序 (`exec_command`/`write_stdin`) | 檔案編輯 (`apply_patch`) | 子代理協調 (`spawn`/`wait`/`close`/`send`) | Goal 控制 | 網路研究 (`web_search`) | 合計 |
|---|---:|---:|---:|---:|---:|---:|
| S0 | 1,474（1,231+243） | 252 | 85 | 8 | 0 | **1,819** |
| S1 | 192（191+1） | 1 | 8 | 2 | 0 | **203** |
| S2 | 642（589+53） | 232 | 152 | 3 | 0 | **1,029** |
| S3 | 264（263+1） | 107 | 28 | 2 | 1 | **402** |
| S4 | 61（60+1） | 7 | 7 | 1 | 0 | **76** |
| S5 | 107（106+1） | 15 | 12 | 2 | 0 | **136** |

原始名稱分佈也在 `metrics.json` 的 `tool_calls.exact_name_counts`。S3 若漏算 `web_search_call` 會由 402 變 401。

## 3. `08:39` 修補 Session（S0）細節

- **主代理呼叫數＝1,819**。其中 `exec_command` 1,231、`write_stdin` 243、`apply_patch` 252、`spawn_agent` 16、`wait_agent` 51、`close_agent` 15、`send_input` 3、`create_goal` 2、`get_goal` 3、`update_goal` 3。`[E2]`
- **六個使用者回合／phase**：
  1. 08:39:44–14:58:35：1,202 calls，首次 AES 全棧修補並完成 AES 1.1.1/r19（14:58:35 宣稱完成）。
  2. 15:04:06–16:33:02：346 calls，轉為 CKRS 0.9.0／AES 1.1.2／r20 升階，16:31:38 goal `paused`。
  3. 18:37:44–19:45:06：218 calls，續跑升階；19:45:06 宣稱「任務已結案」並對應 `update_goal complete`。
  4. 19:52:55–19:53:49：7 calls，回答「尚未安裝最新版」。
  5. 19:54:54–19:59:48：34 calls，安裝 v1.1.2/r20 marketplace。
  6. 20:03:17–20:05:38：12 calls，解除舊版 marketplace。
- **Compaction（3 次）**：raw L3678（11:13:52，window 1）、L7971（15:05:39，window 2）、L10407（18:56:59，window 3）。`[E1]`
- **Spawn**：16 次 `spawn_agent`，15 次成功、1 次 `agent thread limit reached` 失敗；直接 child rollout 庫存為 20 檔＝15 個 `thread_spawn` ＋ 5 個系統 `guardian`，後者不是主代理 `spawn_agent`。`[E1/E2]`

## 4. 結案宣稱後活動

這裡把「結案宣稱」分成兩層：**機械錨點**是 `update_goal(status=complete)` 呼叫列；**可見宣稱**是其後帶「完成／結案」的 `task_complete`。單看一般 `task_complete` 會把歡迎語、追問回覆、暫停訊息或 R3 交接誤算成正式結案。`[E1/E2]`

| Session | 錨點 | 時間（台北） | 宣稱後工具呼叫 | 後續 task_started / task_complete | 至最後記錄 | 判讀 |
|---|---|---|---:|---:|---:|---|
| S0 首次 | goal complete raw L7846 / 宣稱 L7923 | 14:55:57 / 14:58:35 | **626** | 5 / 6 | 05:09:41 | 並非整條 thread 結束；期間另起 CKRS 0.9／r20 新目標，不能全算成同一 goal 失控 |
| S0 第二次 | goal complete raw L11572 / 宣稱 L11582 | 19:44:48 / 19:45:06 | **53** | 3 / 4（goal 錨點後） | 00:20:50 | 正式宣稱後仍有 3 個使用者回合：查安裝 7、安裝 34、清舊版 12 calls |
| S1 | goal complete raw L1214 / 宣稱 L1224 | 10:15:09 / 10:15:37 | **17** | 1 / 1 | 00:10:42 | 之後是升格／manifest／遠端 readback 的交接稽核 |
| S2 | 無 `update_goal complete` | — | — | — | — | 快照仍 active，最後明示「尚未完成、不可結案」；R21 尚未回覆 |
| S3 | goal complete raw L1411 / 宣稱 L1424 | 18:37:59 / 18:38:16 | **179** | 7 / 8（goal 錨點後） | 01:35:42 | 首次任務完成後才發生 R1 意圖糾偏、R2 128 calls、R3 51 calls；佔全 session 44.5% calls |
| S4 | 無 | — | — | — | — | 快照 active |

**判讀 `[E3]`**：S0 與 S3 的「完成」是**階段性交付錨點**，不是可據以停止整個 thread 的最終狀態；S0 第二次「已結案」後仍被 3 個追問帶出 53 calls。營運上應把「交付完成」與「使用者是否還有 follow-up／新 goal」分開記錄，不宜僅用第一次 `goal complete` 當總耗時終點。

## 5. 雙 AMBP Blocking 輪次線索（S2）

### 5.1 初始四 Lane 再審計

- raw L283（10:45:23）：Lane L2 **REJECT**，`4 BLOCKING / 4 MAJOR`。
- raw L476（10:57:28）：Lane L1 **REJECT**，`11 findings / 9 blocking`。
- raw L490（10:58:20）：Lane L4 `REPAIR_REQUIRED`，1 HIGH／6 MEDIUM／3 LOW。
- raw L491（10:58:20）：Lane L3 **BLOCKED**，`7 blocking / 6 nonblocking`。

### 5.2 後續標籤輪次（notification-level；不是正式輪數上限）

下表是**通知列**證據；同一輪可能有 designated reviewer 與 parallel adversarial verifier 分別回報，主代理也可能合併信箱，因此「列數」不能直接當成獨立 reviewer 數。`[E1/E2]`

| 輪次線索 | 時間（台北） | raw 行 | Verdict | 該輪明示 blocking 線索 |
|---|---|---:|---|---|
| R1 | 11:29:09 | L1079 | REJECT | 7 個 generic `BLK-01..` ID |
| R2 | 11:50:40 | L1334 | REJECT | 4 |
| R3 | 12:17:05 | L1576 | REJECT | 6 |
| R4 | 12:35:18 | L1817 | REJECT | 6 |
| R5 | 12:53:37 | L2084 | REJECT | 7 |
| R6 | 13:09:44 | L2279 | REJECT | 5 |
| R7 | 13:32:47 | L2864 | REJECT | 2 個新 R7 ID（另引 R6 殘留） |
| R8 | 13:46:50 | L3152 | REJECT | 3 個新 R8 ID（另引 R7 殘留） |
| R9 | 13:58:32 | L3380 | REJECT | 2 個新 R9 ID（另引 R8 殘留） |
| R10 | 14:12:23 | L3587 | REJECT | 4 |
| R11 | 14:28:55 | L3856 | REJECT | 3 個新 R11 ID（另引 R10） |
| R12 | 15:07:04 / 15:11:47 | L4461 / L4476 | REJECT ×2 | 5 ＋ parallel adversarial 7 generic |
| R13 | 15:35:34 / 15:35:45 | L4770 / L4778 | REJECT ×2 | 1 個新 R13＋1 個 R12 殘留；adversarial 5 |
| R14 | 15:55:35 / 16:11:58 | L5067 / L5420 | REJECT ×2 | 2；adversarial 3 |
| R15 | 16:29:01 / 16:29:46 | L5592 / L5621 | REJECT ×2 | 1；adversarial 2 |
| **暫停** | 16:31:35–18:38:40 | L5652 / L5691 | paused → active | 2 次 compaction 中第 2 次亦在恢復後（L6708） |
| R16 | 18:55:47 / 18:59:17 | L5883 / L5891 | **ACCEPT 0 / REJECT 3** | 同一 digest `942ec5f4…` 一位 ACCEPT、adversarial REJECT；不是乾淨 ACCEPT |
| R17 | 19:20:01 / 19:20:34 | L6180 / L6188 | REJECT ×2 | adversarial 2 / 另一則 1 |
| R18 | 19:34:36 / 19:38:19 | L6365 / L6462 | REJECT ×2 | 2 / 2 |
| R19 | 19:52:41 | L6540 | REJECT | adversarial 3 |
| R20 | 20:09:45 | L6695 | REJECT | adversarial 3 |
| **R21** | 20:22:21 | L7108 | 已啟動、尚無 verdict | 文中稱 R21 frozen subject `22c6a635…`、308 files，啟動兩位 fresh-context reviewer |

**結論 `[E3]`**：

1. 至少 **20 個已標籤輪次**留下 blocking 或 adversarial reject；R1–R15 連續 reject，R16 是「一接受一拒絕」分裂而非共識，R17–R20 又 reject。
2. 快照時 R21 只到「已啟動兩位審查者」，所以 **R21 不能計為已通過**；S2 的 `closure_claims=0`，最後 RAW L6705 也明示「尚未完成、不可 update_goal complete」。
3. 「快在哪裡失速」不是本 lane 的工具數能直接證明；可證的是：**每次修補後都重建 subject 並再送審**，S2 已累積 1,029 calls、36 次成功 spawn、2 次 compaction，仍停在 R21 待審，這是 LOOP 成本與輪次耗損的直接量化線索。

## 6. 目前 20:xx 活躍 Session 辨識

- **指定「目前 20:xx r21 活躍 session」＝S2 `01a2b033-…`**，不是 20:18 才建立的 S4。理由是 S2 原文 raw L6705（20:12:30）仍是 R20 修補中續跑，L7015（20:18:51）開始套用 R20 修補與 R21 狀態同步，L7108（20:22:21）已啟動 R21 兩位獨立審查。S2 最後記錄 20:32:21，快照 20:33:45 未結束。`[E1]`
- **S4 `01a2b249-…`** 是 20:18:56 新開的「本 AES 工程收斂研究」parent；它 spawn 了 4 個研究 lane（包含本 L1），快照時 76 calls、4 個 child spawn 成功，不能和 R21 AMBP thread 混算。
- S4 在 20:18 後的 76 calls 已包含大量 read-only 盤點與 plan/harness 初建；資料為活躍期間快照，後續會增加。

## 7. JSONL 解析方法（可重跑）

腳本：`analyze_sessions.py`，僅標準庫、只讀來源、只寫 `--output`。重跑：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'
python -B .\analyze_sessions.py
```

1. **主／子代理辨識**：枚舉 `*.jsonl`，讀每個檔第一段可解析 `session_meta`。若 `payload.source` 是 dict 且含 `subagent`（含 `thread_spawn`、`guardian`、其他）→ 子代理 rollout，整檔不計入任何 main session 工具數。`source` 為 `vscode` 字串者才是本分析 main sessions。另以 child metadata 的 `parent_thread_id`／`source.subagent.thread_spawn.parent_thread_id` 建 direct-child 庫存，區分 `spawn_agent` 成功子代理與系統 `guardian`。`[E1]`
2. **同一 session 多段合併**：S5 在 20:27:13 新增第二個 top-level rollout 檔，`session_meta.id` 仍是同一個 `01a2b242-…`；兩段 timestamp 連續（12:27:11Z → 12:27:13Z），故以 `meta_timestamp` 排序後合併，否則會把同一 thread 的低估一半。`[E1]`
3. **工具呼叫主投影**：只在 `type=="response_item"` 且 `payload.type` 為 `function_call`、`custom_tool_call`、`web_search_call` 時計一次；名稱取 `payload.name`，`web_search_call` 以 `id` 當投影 ID；同呼叫用 `call_id` 去重。**不計** `function_call_output`、`custom_tool_call_output`、`reasoning`、`message`。`[E1]`
4. **第二投影交叉檢查**：`event_msg.item_completed` 的 `CommandExecution`／`FileChange`／`CollabAgentToolCall`／`McpToolCall`／`DynamicToolCall`／`WebSearch` 是同一批工具呼叫的第二份投影。把它和 response_item 直接相加會重複計數；腳本另報 `naive_projection_sum` 與 `deduped_union_across_projections`。本快照六個 key session 全部 `deduped_union == unique_calls`，`duplicate_response_call_ids=[]`、`json_parse_errors=[]`。`[E2]`
5. **牆鐘／pause**：`wall_clock_seconds = last record timestamp - first record timestamp`。明示 pause 由 `event_msg.thread_goal_updated.goal.status` 的 `paused → active` 區間加總；只有明示狀態才扣除。`wait_agent`、工具執行、審查等候與一般模型延遲仍保留在「active wall clock」，不能當成有效算力或人類操作時間。`[E2/E3]`
6. **compaction**：`type=="compacted"` 逐列計數；保留 raw 行號與 window number。`[E1]`
7. **spawn**：只把主代理的 `spawn_agent` function_call 當嘗試；配對同 `call_id` 的 `function_call_output`，JSON 有 `agent_id` 才計成功，其餘計失敗／在途。child rollout 數另報，不能拿 child 檔數回推 `spawn_agent` 次數（有 guardian 檔）。`[E1/E2]`
8. **結案後活動**：以主代理 `update_goal` 呼叫且 arguments JSON `status=="complete"` 為機械錨點；統計 raw ordinal 大於該列的工具呼叫、task 邊界、訊息與距最後記錄秒數；另取其後第一個帶完成／結案語句的 `task_complete` 作可見宣稱錨點。`[E1/E2]`
9. **blocking 通知**：只解析 user message 內的 `<subagent_notification>…</subagent_notification>` JSON；`verdict`／`verdict_recommendation` 或明示 REJECT/BLOCKED 字樣判定；`R<n>-BLK-<m>` 與 generic `BLK-<m>` 分開抽 ID；不把正文引用舊輪次的 residual ID 當成本輪新 finding。`[E1/E2]`
10. **去重投影公式**：
    - `main_agent_tool_calls = |unique(call_id or id) over {function_call, custom_tool_call, web_search_call}|`
    - `naive_projection_sum = raw_response_call_records + event_item_completed_tool_records`
    - `deduped_union = |response_ids ∪ item_completed_ids|`
    - `active_wall = wall_clock - Σ(goal_active_ts - preceding_goal_paused_ts)`
    以上公式也存入 `metrics.json.formulas`。

### 7.1 去重／投影交叉證據

| Session | response_item 原始呼叫 | `item_completed` 工具投影 | 天真相加 | 去重 union | response-only |
|---|---:|---:|---:|---:|---:|
| S0 | 1,819 | 1,559 | **3,378** | **1,819** | 260 |
| S1 | 203 | 200 | 403 | **203** | 3 |
| S2 | 1,029 | 965 | **1,994** | **1,029** | 64 |
| S3 | 402 | 392 | 794 | **402** | 10 |
| S4 | 76 | 73 | 149 | **76** | 3 |
| S5 | 136 | 131 | 267 | **136** | 5 |

若直接相加，S0 會多報 **1,559 calls（+85.7%）**，S2 會多報 **965 calls（+93.8%）**；故本報告一律用 response_item 去重主投影。

## 8. 原始行號抽查

以下已用獨立 raw-line 抽取核對；`metrics.json.raw_line_spot_check_anchors` 有同一批 timestamp 錨點。

| Session | raw 行 | 時間（UTC） | 直接觀察 |
|---|---:|---|---|
| S0 | L3678 | 03:13:52Z | `compacted`, window 1 |
| S0 | L7846 / L7923 | 06:55:57Z / 06:58:35Z | `update_goal complete` / 首次完成宣稱 |
| S0 | L10087 / L10120 / L10123 | 08:31:38Z / 08:33:02Z / 10:37:44Z | goal paused / 暫停 task_complete / goal active |
| S0 | L11572 / L11582 / L11922 | 11:44:48Z / 11:45:06Z / 12:05:38Z | 第二次 goal complete / 「任務已結案」/ 最後舊版解除安裝 |
| S1 | L1214 / L1224 / L1352 | 02:15:09Z / 02:15:37Z / 02:26:19Z | goal complete / 完成宣稱 / 交接稽核完成 |
| S2 | L2371 | 05:14:04Z | `compacted`, window 1 |
| S2 | L5883 / L5891 | 10:55:47Z / 10:59:17Z | R16 `ACCEPT` / 同 digest adversarial `REJECT` |
| S2 | L6705 / L7015 / L7108 | 12:12:30Z / 12:18:51Z / 12:22:21Z | R20→R21 handoff / 套用 R20 修補與 R21 同步 / R21 啟動兩位 reviewer |
| S2 | L7309 | 12:32:21Z | 快照時 S2 最後記錄（`token_count`） |
| S3 | L1411 / L1424 / L2745 | 10:37:59Z / 10:38:16Z / 12:13:41Z | goal complete / 首次完成宣稱 / R3 結案移交 |
| S3 通知 | L1079、L1334、L1576、…、L6695 | 03:29:09Z–12:09:45Z | R1–R20 的 REJECT／blocking 通知鏈（見 §5） |
| S4 | L1 / 快照 L533 | 12:18:56Z / 12:32:57Z | session_meta / 快照最後記錄（active） |

## 9. 限制、不可歸因與反證點

### 9.1 必須明示的限制

1. **下限而非終值**：S2、S4、S5 在快照時仍 active；S2 等待 R21 回覆，S4 正等待各研究 lane（含本 L1），S5 仍續寫。任何後續新工具呼叫都會增加數字；要對齊最新狀態需重跑腳本並比較 `generated_at_taipei`。`[E2/E3]`
2. **主代理工具數不是有效工作量**：`wait_agent`、`exec_command` 卡住、`write_stdin` 輪詢、被拒絕的核准（若工具呼叫仍留列）、重試、空查詢都可能計入。故不能把 1,819／1,029 直接稱「有效工程動作」或「模型推理步數」。`[E3]`
3. **牆鐘含等待**：JSONL 只有記錄 timestamp，沒有可靠的忙碌／閒置標籤；扣除的只有明示 `goal paused → active` 區間。其餘 `wait_agent`、API 延遲、使用者思考空檔、子代理執行時間都留在牆鐘。`[E3]`
4. **不能由 child 檔數回推 spawn 數**：系統 `guardian` rollouts 有 `parent_thread_id` 但沒有對應主代理 `spawn_agent`；例如 S0 20 個 direct child 檔中 5 個是 guardian，S2 40 個中 4 個是 guardian。`[E1]`
5. **通知不等於正式輪次**：同一輪可能有兩位 reviewer、合併通知、按輪制重送；§5 以明示 R 編號與通知行做「線索」，不主張 20 是精確 formal round 總數。R1 的 generic `BLK-*` 是依序推定為首輪，R12–R15、R16 的雙通知也要分成主／adversarial。`[E3]`
6. **compaction 非失敗**：S0/S2 的 `type=compacted` 只證有 context window 替換；不能單憑次數證明品質下降，需另對照交接品質與漂移。`[E3]`
7. **`:active` 是檔案層證據**：S2/S4 最後有記錄且檔案在讀取前後大小一致，不等於程序仍活著；需看 Codex thread 狀態。本報告的 active 指「快照前仍在寫入、無結案且時間戳已近快照」。`[E3]`
8. **快照一致**：每個 session 讀取前後 bytes 相同（`file_stable_during_read=true`）；但不同 session 非同一原子快照，跨 session 的時間差以各自最後 timestamp 為準。`[E2]`

### 9.2 反證點／若你的數字不同先檢查這裡

- **漏 `web_search_call`**：S3 會少 1（402→401）；`web_search_call` 是合法工具呼叫投影，不可只數 function/custom。
- **把 `event_msg.item_completed` 跟著 response_item 相加**：S0 會從 1,819 膨脹到 3,378，S2 從 1,029 到 1,994；請看 §7.1。
- **只計 top-level 檔不按 session id 合併**：S5 會被拆成兩條 thread（478+352 行），主代理呼叫數只會看到其中一段；本報告已合併為 136。
- **把 `task_complete` 一律叫結案**：S2 的 L2293 是「尚未完成、不得結案」，S0 的 L10120 是「暫停」；只有 `update_goal complete` + 完成文字才是 §4 的結案錨點。
- **把第一次 `goal complete` 當整條 thread 結束**：S0 第一次後仍有 626 calls 且另起新目標；S3 首次後仍有 179 calls（R2/R3）。若比較前後期成本，必須先切 phase（`turn_phases`）。
- **把 R16 的 18:55 `ACCEPT` 當通過**：同一 digest 18:59 被 parallel adversarial 以 3 blocking 反駁；S2 無 closure，且 L6705 明示不可結案。
- **用檔名時刻當內容時刻**：檔名是本地時間；本報告全部換算自 JSONL `timestamp`，且 UTC 與台北欄位都保存在 `metrics.json`。
- **把 guardian 當主代理 spawn**：S0 spawn 成功 15 而非 child 檔 20；S2 成功 36 而非 child 檔 40。

## 10. 建議下游如何使用（只屬研究判讀 `[E3]`）

1. 對 AES/SESSION 工程收斂，應把 **S0「首次完成後又做 626 calls」與 S3「首次完成後又做 179 calls」**列為「closure 定義過早」與「交付後 follow-up 未計入營運成本」的直接案例；不要把 `goal complete` 與 thread 終止混為一談。
2. 對雙 AMBP R21 過度輪轉，量化證據是「20 輪以上 blocking 通知、36 成功 spawn、2 compaction、1029 calls、仍未 closure」；這是 LOOP 成本與重新送審代價的入口，不是對單一缺陷的因果證明。
3. 對 session 欄位治理，必須保留「去重後的 response_item 主投影」「segment 合併」「pause 扣除」「spawn attempt/success/guardian 分離」這四個口徑；否則同一 thread 會因投影重複或檔段拆分而得到 2 倍或 1/2 的錯誤數字。

## 11. 交付清單與自檢

| 檔案 | 內容 |
|---|---|
| `REPORT.md` | 本報告 |
| `metrics.json` | 機器可讀；含 6 個指定 key session full id（另含全目錄 9 個 top-level session id inventory）、source file、公式、時間、工具分佈、compaction、spawn、closure、blocking notifications、raw line anchors |
| `analyze_sessions.py` | 只用 Python 標準庫；重跑會重寫 `metrics.json` |

自檢：所有 key session `main_agent_unique_calls == Σ exact_name_counts == Σ category_counts == deduped_union`；6/6 `json_parse_errors=[]`、`duplicate_response_call_ids=[]`；S0/S1/S3 的 raw line 與事件 timestamp 逐一對齊；快照檔案前後 bytes 全部一致。
