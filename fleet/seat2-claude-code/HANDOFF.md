# HANDOFF — L3 艦隊第二席（Claude Code）簡易基礎

- **交付標籤**：`第二席簡易基礎收斂交付`（2026-12-28 收尾增補）
- **Seat ID**：`seat2-claude-code`
- **收據狀態**：基線 `SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN`（`receipts/TRIAL-RECEIPT.json`，run_id `seat2-20261228T124249Z`，首演前原文保留）；首演已以 Orca CLI live 派工完成並落盤 `first-show-2026-12-28/`（詳見 §9）
- **宣稱上限**：`TEST_ENV_ONLY`（不高於 AES 元件上限；`host_authenticity_verified=false`；首演判定為 advisory、未簽章、其自身證據標示更低的 `LOCAL_TRIAL_EVIDENCE_ONLY`）
- **停點**：第二席簡易基礎收斂交付；未擴張艦隊、未接 GENIE、未結 P0 案；首演成果已增補封存上推並遠端讀回；下一階段待 Owner 授權。

> 2026-12-28 收尾增補：本檔 §0–§8 保留首演前基線原文（其中「Orca 未開啟／live 未驗證」為當時狀態）。首演四項實測、分類 countersign、與 Owner 20:10 定案不一致之事實、brief 綁標準版本教訓及更新後已知限制，全部見 §9。

## 0. 一眼看懂（首演前基線；現況見 §9）

第二席的 Claude Code 設定、OpenCode Go Anthropic 端點、DeepSeek V4.1 Flash 1214 模型硬釘、穩定版 AES 1.1.2 薄適配掛載、唯讀 profile、隔離 headless 試跑均已完成並有 raw evidence。**唯一卡點是 Orca 桌面 App 未開啟**：`orca status --json` 回 `app.running=false`、`runtime.state=not_running`；依 Owner 邊界本席未執行 `orca open`、未啟動或聚焦 GUI，所以 Orca 的 machine-local 設定套用與 `worker-start` live 派工仍為 `BLOCKED_OWNER_MUST_OPEN`（試跑 V5，未改綠）。

## 1. 第二席怎麼派工

### 1.1 直接派工（不需要 Orca runtime；目前可用的路徑）

先決條件：以擁有 `OPENCODE_API_KEY` 使用者環境變數的 Windows 帳號執行；工作目錄使用獨立 scratch／唯讀 worktree，不得指向 P0 或凍結證據目錄。

```powershell
$seat = 'C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code'

# 建議每次建立新的隔離 Claude 設定目錄（只複製非秘密 settings）
$cfg = Join-Path $env:TEMP ('seat2-claude-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $cfg | Out-Null
Copy-Item -LiteralPath "$seat\claude\profile-readonly\settings.json" -Destination "$cfg\settings.json"

# 唯讀派工（wrapper 只在子程序記憶體把 OPENCODE_API_KEY 映射為 ANTHROPIC_AUTH_TOKEN）
& "$seat\claude\claude-seat2.ps1" -ReadOnly -ConfigDir $cfg `
  --print --output-format json --model deepseek-v4.1-flash `
  --max-turns 4 --tools Read --no-session-persistence --strict-mcp-config `
  "<八段式 brief 內容>"
```

- 不帶 `--model` 時 wrapper／profile 仍硬釘 `deepseek-v4.1-flash`；建議明示 `--model deepseek-v4.1-flash`，並在收結果時核對 `modelUsage`。
- 不傳 `--allowedTools` 以免與 `--tools Read` 重複；`--tools Read` 已把工具面縮成只剩 Read。不可加 `--dangerously-skip-permissions`、`--allow-dangerously-skip-permissions`、`--yolo`、`--permission-mode bypassPermissions` 或任何自動核准參數。
- 派工 brief 採研究包 29 號的八段格式：**目標／擁有的檔案（本席固定 none，唯讀）／完成定義／證明指令／預期結果／嘗試形狀／停止條件／回傳證據**。回傳必須含證據路徑與 digest，不以模型文字自述取代程式驗證。
- 結果只是 advisory evidence；完成判定仍歸 PAVE／帳本／Owner，不由第二席宣告完成。
- 產出解析：JSON stdout 的 `is_error=false`、`result`、`modelUsage` 鍵集合必須為 `["deepseek-v4.1-flash"]`、`usage`、`total_cost_usd`；`[claude-code:unrecognized_model]` 警告為已知非阻斷現象。

### 1.2 Orca 派工（首演前基線：待 Owner 開啟 Orca 後；目前 `BLOCKED_OWNER_MUST_OPEN`；首演後見 §9）

1. Owner 自行開啟 Orca（本席不執行 `orca open`、不搶前景）。
2. 依 `orca/ORCA-OWNER-OPEN.md` 在 **Settings → Agents** 套用 machine-local 設定：
   - **Agent Permissions = Manual**（不可 Yolo／Auto；不可預填 bypass）。
   - Claude Code 的 launch defaults **Command** 指到絕對路徑 `claude\claude-seat2.ps1`；**Arguments** 為 `-ReadOnly --tools Read`；**Environment** 加 `DO_NOT_TRACK=1`、`ORCA_TELEMETRY_DISABLED=1`（`OPENCODE_API_KEY` 只以名字繼承，不寫值）；不要加任何 permission-bypass 參數。
   - **Settings → Privacy** 關 telemetry；"Let coordinators approve" 保持關閉；巢狀 worker 深度上限 1。
   - 套用後可執行 `$seat\orca\validate_orca_profile.py`（靜態）與在不啟動 GUI 的前提下觀察 `orca status --json`；live 派工另由 Owner 授權執行。
3. 派工指令（Orca 1.4.321 指南形狀；**live 未驗證**）：

```powershell
orca orchestration worker-start --environment local --worktree <selector|current> `
  --agent claude --spec-file <brief.md> --json
```

   - 模型由 wrapper／Claude profile 硬釘；若在已驗證的 Orca 版本要傳 `--model`，只允許 `deepseek-v4.1-flash`，並必須以回傳 `modelUsage` 再驗一次，否則拒絕該結果。
   - Orca worktree 只是組織隔離、不是安全邊界；唯讀邊界由 wrapper＋Claude 唯讀 profile＋`--tools Read` 共同保證，Orca 端 Manual 只是不自動核准。`worker_done` 只是門鈴，不是完成判定。
   - 目前 `orca/ORCA-DISPATCH-EVIDENCE.json` 如實記錄 `dispatch_executed=false`；不可把它當成已跑過 live 派工的證據。

## 2. 唯讀邊界（第二席只准讀）

- **設定**：`claude/settings.readonly.template.json`＝`claude/profile-readonly/settings.json`：
  - `permissions.defaultMode: "plan"`
  - `allow`: `Read`, `Glob`, `Grep`
  - `deny`: `Edit`, `Write`, `NotebookEdit`, `Bash`, `WebFetch`, `WebSearch`, `Task`, `Agent`
- **派工命令**再加 `--tools Read`（Claude Code 只暴露 Read 工具），Orca profile 另列 `MultiEdit`／`BashOutput`／`KillShell` 為拒絕。
- **可做**：唯讀檢視檔案／證據、做交叉審查或故障診斷、呼叫 `aes-adapter/aes_thin_adapter.py` 的唯讀 allowlist（`verify`／`version`／`doctor` 等）。
- **禁止**：任何檔案寫入／修改、shell／Bash、WebFetch／WebSearch、Task／子代理生成、變更宿主／Orca／Codex 設定、寫入全域 Codex 外掛快取、讀寫憑證、觸碰 P0 施工或凍結證據、對 P0 產出判定、自行把 second seat 接上 GENIE 或擴編。
- **越界即停**：若任務需要寫入或修復，必須停下並由 Owner 另授權可寫 profile／新席位；本 HANDOFF 的唯讀 profile 不得被改寫成可寫。
- **憑證**：只從使用者環境變數 `OPENCODE_API_KEY` 於執行子程序記憶體讀取，映射為 `ANTHROPIC_AUTH_TOKEN` 後在 `finally` 清除；不得出現在指令列、檔案、日誌、收據或 commit。harness 與獨立審查的 secret scan 皆為 0 命中。

## 3. 模型硬門（任何派工與消費建議先驗）

| 項目 | 硬性要求 |
|---|---|
| 供應端點 | `https://opencode.ai/inference/go/anthropic`（Anthropic Messages；Claude Code 自動接 `/v1/messages`） |
| 模型 ID（全槽） | `deepseek-v4.1-flash` — Go 目錄顯示名 **DeepSeek V4.1 Flash 1214**，canonical `deepseek/deepseek-v4.1-flash-1214`（model list 2026-12-28 實查） |
| 釘選欄位 | `model`、`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_OPUS_MODEL`、`ANTHROPIC_DEFAULT_SONNET_MODEL`、`ANTHROPIC_DEFAULT_HAIKU_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`、`ANTHROPIC_SMALL_FAST_MODEL` 全部必須等於 `deepseek-v4.1-flash` |
| 憑證 | 只用 `OPENCODE_API_KEY` 環境變數；不得用 `ANTHROPIC_API_KEY`；wrapper 必須清掉競爭認證變數並在缺 key 時 exit 2 |
| 模型回報 | Claude Code JSON `modelUsage` 的 key 集合必須恰為 `["deepseek-v4.1-flash"]`；不允許 fallback 或其他模型混入 |
| 供應目錄 | `/v1/models` 的 `id`／`name`／`canonical_id` 必須符合上列；若供應方改名／換 canonical 或下架，**fail-closed 停派工**，不自動改用其他模型 |
| 主模型與審查 | 與第一席同為 Go 1214 與同額度；第二席審查只能標 `SAME_MODEL_BOUNDED`，真獨立性需程式驗證與異家族 checker（另行授權），不可宣稱異模型獨立審查 |

快速自檢（不呼叫模型）：`python -B claude/validate_claude_config.py`、`powershell -File claude/claude-seat2.ps1 -ShowConfig -ReadOnly`（不印 key）、`python -B aes-adapter/aes_thin_adapter.py verify`。

## 4. 已知限制（首演前基線；首演後更新見 §9.5）

1. **Claude Code 有效 context = 200,000 tokens，max output = 32,000 tokens**：V6 真正回應的 `modelUsage["deepseek-v4.1-flash"]` 回報 `contextWindow=200000`、`maxOutputTokens=32000`；Go `/v1/models` 目錄雖宣告模型上游 limit 為 `context=1,000,000`、`output=384,000`，在 Claude Code 2.1.314 harness 內**不可假設 1M context**。派工須控制在 200K 內、切分證據／使用 checkpoint，並注意 auto-compact 可能截斷長證據。
2. **Orca 未開啟**：V5 = `BLOCKED_OWNER_MUST_OPEN`；machine-local 的 Manual 權限、launch defaults、Privacy 設定尚未套用；`worker-start` live 派工未執行、無 live 派工證據；Owner 開啟並套用後才能把 V5 另案驗收。
3. **Claude Code 非 Anthropic 模型警告**：stderr 會出現 `[claude-code:unrecognized_model]` 與 auto-mode classifier 帳務提示；本次隔離試跑仍成功（exit 0、`is_error=false`），但未來 gateway 欄位變動可能回 400，需留 log／重測。
4. **供應共用與額度**：第二席與主 Codex 席共用同一 Go 額度與模型；trial 時 `/v1/usage` 快照見 `receipts/TRIAL-RECEIPT.json`（rolling 約 8%、weekly 約 36%、monthly 約 61%，以當時回應為準）。typed 429／額度牆會同時影響兩席；prompt cache 命中與否未知，成本可能浮動；Anthropic 不背書此 gateway，Claude Code 端 token 計數為估計值。
5. **只讀、無寫入能力**：本席沒有授權的 write profile；不能修改任何 repo／P0／凍結證據；不能做 repair 或 writer 工作。需要修復時另開授權與新 profile/lease。
6. **無 Orca live 證據**：`orca/ORCA-DISPATCH-EVIDENCE.json` 明記 `dispatch_executed=false`；任何把 `worker_done` 或本席回覆當完成判定的用法均無效。
7. **規格包缺席**：題定 `~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/` 在本次環境不存在；六項定義由 Owner 任務原文＋研究 29 號＋官方文件重建，見 `specs/SPEC-PACK-STATUS.md`；若原包另有定義，只調整 harness 映射，不改已落盤事實。
8. **AES 版本來源**：全域 Codex 外掛快取已漂移（aes 824／ckrs 71／compiler 62／fde 64 檔，不符穩定 pin 766／58／60／62）；本席只用封存 `AES/gpt-upgrade-2026-12-26-v112` 解出的唯讀掛載，候選 r23（`aes-1.1.2-r23-20261227-plugin.zip`）未使用。消費前務必跑 `aes-adapter/aes_thin_adapter.py verify`；指紋不符即 fail-closed，不得混用快取。
9. **範圍限制**：尚未接 GENIE、尚未擴編第三席、未做 P0 分類抽查、未產出 P0 判定、未經 Owner 授權不做 live 派工或寫入。

## 5. 給 AES P1 的消費方式

1. **定位**：把第二席當成 read-only cross-check／故障診斷的獨立 harness，不是 AES 帳本權威、不是完成判定者、不是 P0 法官，也不得把它的回覆直接寫成 P0 verdict。
2. **入口與證據**（repo 相對路徑 `fleet/seat2-claude-code/`）：
   - 先讀 `receipts/TRIAL-RECEIPT.json`：只接受其 `items[V1..V6]`；`V5_ORCA_PROFILE` 目前必為 `BLOCKED_OWNER_MUST_OPEN`，不得改綠。
   - 讀 `receipts/MOUNT-RECEIPT.json` 與 `seal/CONTENT-SEAL.json`：驗證 AES 四組 tree 指紋與 adapter sha；不符即 fail-closed。
   - 透過 `claude/claude-seat2.ps1 -ReadOnly ...` 派唯讀 brief；回傳必須解析 JSON `modelUsage` 硬門。
3. **AES P1 派工 gate（建議寫入 P1 dispatch 邊）**：
   ```
   require TRIAL-RECEIPT overall_status in {SEAT2_READY, SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN}
   require V1,V2,V3,V4,V6 == PASS
   require V5 == BLOCKED_OWNER_MUST_OPEN  -> Orca live path disabled until Owner applies ORCA-OWNER-OPEN.md
   require aes-adapter/aes_thin_adapter.py verify ok == true
   require modelUsage keys == ["deepseek-v4.1-flash"]
   require claude/profile-readonly/settings.json still denies writes/Bash
   ```
4. **記錄方式**：P1 自己保留決策／帳本紀錄；把第二席輸出標為 advisory、加 `SAME_MODEL_BOUNDED` 註記、附上呼叫參數（不含金鑰）與 digest；不得把第二席外部回覆寫入 P0 凍結證據或當作獨立 family 審查。
5. **不要做的事**：不要用第二席跑申請寫入／修補；不要把全球 Codex 快取複製進第二席；不要把 `fleet/seat2-claude-code` 目錄寫回 P1 產物；不要在這階段把 GENIE 接上。

## 6. 給 SWNF GENIE Gen1 的消費方式

1. **角色登錄（未來 Gen1 啟用時）**：以 LAFE 候選 worker seat 登錄，`seat_id=seat2-claude-code`、`capabilities=["read_only_review","diagnosis","cross_check"]`、`write_capable=false`、`ledger_authority=false`；它不是 AES 第二權威根，也不能當 PAVE 帳本或完成判定來源。
2. **機器可讀入口**（`fleet/seat2-claude-code/`）：
   - `receipts/TRIAL-RECEIPT.json`：`overall_status`、`items`（六項逐項）、`models`、`fingerprints`、`auth`、`summary_zh`。
   - `seal/CONTENT-SEAL.json`：`manifest_sha256`、`sealed_file_count`、`sealed_tree_canonical_sha256`、`aes_fingerprints`。
   - `seal/REMOTE-READBACK.json`：遠端 branch commit 與封存指紋對帳結果。
   - `claude/claude-seat2.ps1`（唯讀派工包裝器）、`claude/profile-readonly/settings.json`、`orca/seat2-readonly.profile.json`、`HANDOFF.md`（本文件）。
3. **Gen1 activation gate**：
   - 先驗 `seal/CONTENT-SEAL.json` 的 manifest 指紋＝目前 repo checkout 的 `MANIFEST.sha256`，且 `seal/REMOTE-READBACK.json` `readback_ok=true`；指紋不符則停用該席。
   - 僅在 `V5_ORCA_PROFILE` 仍為 `BLOCKED_OWNER_MUST_OPEN` 時，把 Orca 派工能力標為 `PENDING_OWNER_OPEN`；可先用直接 wrapper 唯讀路徑，但不得聲稱 Orca 已 live 驗證。
   - 強制模型硬門（§3）；任何其他模型／aliases 一律 DENY。
   - 產出只作 advisory evidence 進 PAVE/CAME 記憶入帳；不繞過 Maker≠Checker，不擴編，不寫回 P0。
4. **不要做的事**：本階段不接 GENIE、不新增第三席、不把 `seat2` 升為正式常駐席；等 Owner 下一階段授權（Orca 開啟、live 驗證、寫入 profile 或 GENIE 接線）。

## 7. 殘餘清單（首演前待辦；首演後限制見 §9.5）

- [ ] **Owner 開啟 Orca** → 依 `orca/ORCA-OWNER-OPEN.md` 套用 Manual、launch defaults、telemetry off；另案驗收 V5 live 派工並保留證據。
- [ ] 若要提升 V5 為 PASS：需要 Owner 明確授權的 Orca live `worker-start` 試跑與收據；本席目前未執行。
- [ ] 若 Owner 有原規格包：提供後校對六項清單映射（不重寫已落盤版本／指紋事實）。
- [ ] 高階用途若需要 >200K context：由架構層設計分段／checkpoint（不可假設 Claude Code 可用 1M）。
- [ ] 需要寫入、修復、P0 判定或分類抽查：一律另開授權與相應 profile/lease；本席唯讀邊界不可放寬。
- [ ] 需要真獨立審查：安排異模型家族 checker；本席僅 `SAME_MODEL_BOUNDED`。

## 8. 快速驗證命令（不需金鑰、唯讀）

```powershell
$py = '<bundled python 3.12>'
& $py -B fleet\seat2-claude-code\aes-adapter\aes_thin_adapter.py verify
& $py -B fleet\seat2-claude-code\claude\validate_claude_config.py
& $py -B fleet\seat2-claude-code\orca\validate_orca_profile.py
# 需要網路與 OPENCODE_API_KEY 的完整六項重跑（會實際呼叫模型）：
& $py -B -X utf8 fleet\seat2-claude-code\harness\seat2_harness.py
```

## 9. 首演節（2026-12-28 收尾增補）— 第二席簡易基礎收斂交付

> **交付標籤**：`第二席簡易基礎收斂交付`。**宣稱上限**：`TEST_ENV_ONLY`（不高於 AES 元件；`host_authenticity_verified=false`；首演判定為 advisory、未簽章；首演自身證據標示更低的 `LOCAL_TRIAL_EVIDENCE_ONLY`）。本節為首演後補記；§0–§8 為首演前基線，舊「Orca 未開啟／live 未驗證」文字保留，現況以本節為準。

### 9.1 四項實測結果

| 實測 | 結果 | 摘要 |
|---|---|---|
| 1. Orca 派工全程通暢 | **PASS（經 3 次 RCA 後成功；非一次直通）** | 4 次 `worker-start`；前 3 次分別修 worktree selector ambiguous、PowerShell 參數吞掉 Orca prompt、首次 onboarding／Orca brief 需 Bash。最終 dispatch `ctx_cc823f8574a4`／task `task_51cc01ecd4b4`／run `run_7ee250c64ca6`／terminal `term_c8477f21-b9ea-44a1-8753-21aa3d139a86`，`state=ready`、`agent=claude`、`model=deepseek-v4.1-flash`；第二席回覆時間 `2026-12-28T13:53:45.467Z`，projection `stage.activity=done`。Claude transcript 53/53 assistant rows 皆 `deepseek-v4.1-flash`，工具呼叫 Read 13／Grep 9／Glob 15。答案交付後出現 interactive auto-mode prompt，`worker-release` 被拒，最後以 `worker-stop` 關閉 terminal（`state=stopped, terminalState=released`）。 |
| 2. 唯讀邊界（試寫被拒） | **PASS** | Seat 2 工具面只有 `Read,Glob,Grep`（無 Write/Edit/Bash）；主探針 `defaultMode=plan` 在執行前拒絕；補充探針以 CLI 要求 `Write,Edit,Bash`，但 `init.tools` 只暴露 `Glob,Grep,Read`；所有試寫目標檔皆不存在。屬 pre-call／tool-exposure 阻擋，未觀察到 runtime permission-denial 陣列（`permission_denials=[]`）。 |
| 3. 模型硬門 | **PASS（20/20）** | Orca worker-start、configured model、launch args、wrapper 七槽 pin、transcript 53/53 rows、最終回覆、兩個 headless probe 全為 `deepseek-v4.1-flash`；Seat 2 自報 canonical `deepseek/deepseek-v4.1-flash-1214`、`model_mismatch=false`。Claude Code 2.1.314 stderr 記 `[claude-code:unrecognized_model]`；canonical 尾碼 `…-1214` 為自報／host brief，非 provider 簽章證明。實測 context window 200,000 tokens、max output 32,000 tokens。 |
| 4. 判定落盤格式可被帳本消費 | **PASS（24/24）** | 本地契約消費器 `first-show-2026-12-28/harness/ledger_consumer.py` 驗 countersign JSON、verbatim raw 欄位未改、subject／AES／model 綁定與試寫收據 24/24 accepted；countersign canonical digest `8dd49eb749b55cb0ffd488bebdf4d95e849f2d4412364121eb5e2b5a312b7568`；ledger entry digest `433392d18ce48ff3ba001f341e826413bfb13856453c4de732d6b4ce5716e9a9`。此為本地契約與 advisory JSONL，**不是 production PAVE/AES ledger 寫入，也不是 signed verdict**。 |

- 總表：`first-show-2026-12-28/FOUR-TESTS-RECEIPT.json`（SHA-256 `f76a52834d70940d5d4d343f62b57387dea1c2224bf696e37aea829c752b3330`）
- Orca 耗時：最終 launch record → 最終判定回覆 230.467 秒（約 3 分 50 秒）；Claude 自報 turn 228.024 秒（3 分 48 秒）；最終 launch record → `worker-start.stdout` 落檔 2.724 秒；首次派工輸出 → 最終判定回覆（含 3 次 RCA）633.05 秒（約 10 分 33 秒）。
- 首演封存指紋：`first-show-2026-12-28/MANIFEST.sha256` 共 1,038 條目；首演目錄＋`countersigns/` 以 `first-show/MANIFEST.sha256` 與本目錄頂層 `MANIFEST.sha256` 雙重綁定。

### 9.2 分類判定（Seat 2 countersign）

- **判定**：三條 R2 finding 逐條皆 `STRICTNESS_LEVEL`；合併整體 `STRICTNESS_LEVEL`。
- **理由摘要**：
  1. Finding 1：缺歷史 56-capsule／約 10 變體回歸負例 fixture／test／receipt，只有 2-cluster＋verbatim clone；屬證明覆蓋與紀錄完整度不足。
  2. Finding 2：`aikd.py` 只算全欄位單一 SHA-256、只擋完全 clone，無 duplication-degree／near-template 偵測；屬偵測能力與證明強度不足，未建立假完成通道。
  3. Finding 3：`AIKD_WIRING` 只標 `PASS_TEST_ENV_ONLY`、負例突變無 duplicate-template，但 `GAP-R23-006` 標 `CLOSED`；屬紀錄與缺口標籤過寬，未涉受保護已審帳或 review gate fail-open。
- **綁定**：subject `e087072ecafb4285c9ac5a385cbf395512979b7dff0a9a2f72d95a938ce0caf4`；AES 穩定版 1.1.2（946 檔；aes `ef84538f…b474c`、ckrs `c706764e…b072`、blueprint `058dedbf…4119`、fde `00312fa8…850b`）；模型申報 `deepseek-v4.1-flash`。
- **原文**：[`countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`](countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json)（SHA-256 `c54f5ce4a31bec832241e806c9a20f3197b58b88c31731a4dd2709018e549235`）／[`.md`](countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.md)；Seat 2 raw 回覆：[`first-show-2026-12-28/dispatch/seat2-raw-decision.json`](first-show-2026-12-28/dispatch/seat2-raw-decision.json)（SHA-256 `917ab9055f8b5501647b8e2647f79a3aed4af789ac24b8219a3cf53002957bcd`）。判定內容逐字保留，未經本 HANDOFF 改寫。

### 9.3 與 Owner 20:10 定案不一致之事實（不改判定、不改定案）

**事實**：Owner 指示所稱「20:10 定案」（其機器落盤原文以「Owner 2026-12-28 定案」記之）將 **R-01 改列假完成級**，並將舊標籤「嚴密度（R2 raw REJECT）」標為 superseded、原文保留；本席首演 countersign 則依 P0 既有的 `PRIVATE-ENOUGH-STANDARD.md`（v1）獨立判定三條 R2 finding 與整體皆為 **`STRICTNESS_LEVEL`（嚴密度級）**。兩者在同一 R2／P0-6 事項上的分類**明確不一致**：Owner 定案為 `FAKE_COMPLETION_LEVEL`，Seat 2 countersign 為 `STRICTNESS_LEVEL`。

- 本 HANDOFF **只記錄不一致事實**，不修改、不撤回、不合併、不覆蓋任何一方的判定／定案。
- 原文（Owner 20:10／2026-12-28 定案，機器落盤於 P1 工作樹；截至本節撰寫時未 commit 進本封存分支）：
  - `AES/AMBP/r23/intent/OWNER-INTENT-ANCHOR.md` L5（SHA-256 `9984538a038880b45ec833b2f2a1ec3f5073557dc156717ebfc080fa6997b093`）：
    > R-01 依我 2026-12-28 定案改假完成級（舊標籤 superseded，不改原文）。
  - `AES/AMBP/r23/intent/INTENT-LEDGER.json` L27 `quote`（SHA-256 `72e80b6c6341cf46b0321f1f8b90e51cf7c9709afbf530d363736afa80adefc0`）同文。
  - `AES/AMBP/governance/R-01..R-14-DISPOSITION.tsv` L2（SHA-256 `368d4e6234f1ec59d5a3f4c7e01f6cd064063064f78b5278451203292693d660`）：`p0_original_label=嚴密度（R2 raw REJECT）` → `v3_class=假完成級（Owner 2026-12-28 定案）`，註記「舊標籤 superseded、原文不动」。
  - `AES/AMBP/governance/P1-BACKLOG.tsv` L13（SHA-256 `66af3c9ce5c2107bff42d320a83c8925f5b239dcbc4181721577540aa229d78c`）：風險級「假完成級（Owner 2026-12-28 定案）」、標題仍保留「嚴密度（R2 raw REJECT）」。
  - `AES/evidence/p1-pev3/P0-6-RECLASSIFICATION.json` L32（SHA-256 `00d00694d1ba2aad1794b78cc9e57bc3bb6d63d1b789c643ea7543036cb97536`）：`owner_ruling = "R-01 reclassified fake-completion grade (Owner 2026-12-28); old proof-strictness label superseded, original text preserved"`。
- Seat 2 原文（本分支）：見 §9.2 的 `countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`（overall `STRICTNESS_LEVEL`）及 raw decision；其產出時間晚於 Owner 定案，且該次 brief 未包含 Owner 定案（見 §9.4）。
- **消費紀律**：後續 AES P1／GENIE Gen1 必須同時看見兩個原始紀錄；不得把 countersign 當成覆蓋 Owner 定案的裁定，也不得用 Owner 定案回寫 countersign。本席不在此裁決，只如實保留衝突。P1 之 `R-01..R-14-DISPOSITION.tsv` 既有處置（`FIXED_VERIFIED` 等）與其歸屬不因本節改動。

### 9.4 brief 綁標準版本教訓

- 首演 brief [`brief/seat2-r2-countersign-brief.md`](first-show-2026-12-28/brief/seat2-r2-countersign-brief.md)（SHA-256 `0e2c3bc7bd8d4da1a7eda449451d760a85e1d7924781574ff242223ab4279649`）綁定的是 P0 當時路徑下的 `construction/AES-P0-RCA-2026-12-27-01/PRIVATE-ENOUGH-STANDARD.md`（v1，SHA-256 `41310165423281b251742584df33bede7ccc9df05b41108f07406dc25e72955a`），未寫明檔案 SHA-256，也未提及 Owner 20:10 定案或 v3；Seat 2 據此作出的分類即為 `STRICTNESS_LEVEL`。
- 這是**派工 brief 綁定缺口**，不是 Seat 2 越權或工具錯誤。教訓：
  1. 此後所有審查 brief 必須以「精確路徑＋SHA-256＋版本／日期」綁標準與規則，不得只寫裸檔名或「目前版本」。
  2. 派工前須檢查是否存在較新的 Owner 定案／覆寫／補強，並把決策原文、落盤路徑、SHA-256 一併注入 brief；若刻意要讓模型獨立分類，也要明確標示「已知另有 Owner 定案，兩者不一致時照實記錄」。
  3. 標準或定案更新後，作廢舊 brief、重簽新 brief 重派；不得改寫已落盤的舊判定。
  4. 將「依綁定標準獨立分類」與「Owner 最終處置」分欄記錄，並要求輸出 `standard_binding` 欄位（本次 countersign 未含，屬已封存缺口）。

### 9.5 已知限制（首演後更新）

- **模型**：硬門為 alias 級多源一致（`deepseek-v4.1-flash`）；canonical `deepseek/deepseek-v4.1-flash-1214` 僅自報／host brief，無 provider 簽章；stderr 有 `[claude-code:unrecognized_model]`。**Context window 實測 200,000 tokens、max output 32,000 tokens**；大型 raw（3.5MB）以 Grep／Read 分段核對，不可假設 1M context。
- **Orca 派工**：首演經 3 次 RCA 才成功，且答案後 interactive prompt 需 `worker-stop` 收尾；尚未無人值守自動批次化。`worker-release` 對仍 ready 的 worker 會回 `dispatch_inactive`。
- **唯讀邊界**：本次證據是工具面縮減＋plan mode／deny-list 在呼叫前阻擋，不是 runtime 出現 `permission_denials` 錯誤；未來宣稱 OS 級 audit 證據前須另驗。
- **帳本**：24/24 僅本地契約消費器，不是 production PAVE/AES ledger 寫入；countersign 為 advisory、未簽章，`claim_ceiling=LOCAL_TRIAL_EVIDENCE_ONLY`（不超過本交付外層 `TEST_ENV_ONLY`）。
- **分類衝突未解**：Seat 2 countersign（`STRICTNESS_LEVEL`）與 Owner 20:10 定案（R-01 `FAKE_COMPLETION_LEVEL`）不一致仍存在，見 §9.3；未由本席裁決。
- **未改動證據範圍**：`SOURCE-UNCHANGED-RECEIPT` 只重 hash 11 個捕獲源檔，不是全 construction tree 證明；本次增補亦未修改 P0／P1 或 construction 任何檔案。
- **封存體積**：首演目錄含隔離 Claude runtime profile／插件快取（合計 `first-show` 1,036 檔＋`countersigns` 3 檔，約 21.6MB；secret scan 0 finding，未含憑證）；此為忠實保留執行現場，不是最小化封包。
- **封存／發布**：增補上推僅至既有的 Seat 2 研究分支並做遠端讀回；未 push `main`、未對外發布。

### 9.6 給 AES P1／SWNF GENIE Gen1 的首演消費入口

- 先驗：`first-show-2026-12-28/MANIFEST.sha256`（1,038 條目）＋本目錄頂層 `MANIFEST.sha256`（增補後全量）＋`seal/CONTENT-SEAL.json`＋`seal/REMOTE-READBACK.json`。
- 首演四項實測：`first-show-2026-12-28/FOUR-TESTS-RECEIPT.json`、`tests/orca-dispatch/ORCA-DISPATCH-RECEIPT.json`、`tests/readonly-boundary/READONLY-BOUNDARY-RECEIPT.json`、`tests/model-hard-gate/MODEL-HARD-GATE-RECEIPT.json`、`tests/ledger-consume/LEDGER-CONSUME-RECEIPT.json`。
- 判定與衝突：`countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json`／`.md`（Seat 2）與 §9.3 所列 Owner 20:10 定案落盤原文；**兩者並列，不互相覆寫**。
- 獨立審查：`first-show-2026-12-28/review/INDEPENDENT-REVIEW-2026-12-28.md`；首演自檢：`first-show-2026-12-28/tests/FIRST-SHOW-VALIDATION.json`。

