# HANDOFF — L3 艦隊第二席（Claude Code）簡易基礎

- **Seat ID**：`seat2-claude-code`
- **收據狀態**：`SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN`（`receipts/TRIAL-RECEIPT.json`，run_id `seat2-20261228T124249Z`）
- **宣稱上限**：`LOCAL_TRIAL_EVIDENCE_ONLY`；AES 元件維持 `TEST_ENV_ONLY`、`host_authenticity_verified=false`
- **停點**：本次只交付第二席基礎與隔離試跑收據；未擴張艦隊、未接 GENIE、未結 P0 案、未產出 P0 判定；下一階段待 Owner 授權。

## 0. 一眼看懂（現況／唯一卡點）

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

### 1.2 Orca 派工（待 Owner 開啟 Orca 後；目前 `BLOCKED_OWNER_MUST_OPEN`）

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

## 4. 已知限制（含 context 200K）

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

## 7. 殘餘清單（Owner 待辦／後續授權）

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

