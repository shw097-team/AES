# ORCA-READONLY-PROFILE — 第二席 Orca Manual＋唯讀 worker profile 規格與驗證

| 項目 | 值 |
|---|---|
| 文件 | `fleet/seat2-claude-code/specs/ORCA-READONLY-PROFILE.md` |
| 對應任務 | T3（Orca Manual＋唯讀 profile［靜態］＋Owner 開啟清單）、驗收 V5 |
| 作者 | subagent C（Orca 靜態 profile） |
| 日期 | 2026-12-28 |
| 寫入範圍 | `orca/**`、`specs/ORCA-READONLY-PROFILE.md`（未觸碰其他路徑） |
| 狀態 | **靜態完成並自測通過；live 套用／派工驗證 = `BLOCKED_OWNER_MUST_OPEN`**（Orca 未執行，待 Owner 親自開啟） |

---

## 1. 目的與範圍

本文件定義第二席（Claude Code）在 Orca 內的**唯讀 worker profile**：以機器可讀的 `orca/seat2-readonly.profile.json` 表達期望狀態，以 `orca/validate_orca_profile.py` 做靜態驗證，並以 `orca/ORCA-OWNER-OPEN.md` 交付 Owner 在開啟 Orca 後的手動套用步驟。

**本席只做靜態產物**：

- 沒有執行 `orca.exe`、`orca status`、`orca open` 或任何 Orca CLI（現況完全取自既有唯讀快照 `evidence/sources/`）。
- 沒有啟動或聚焦任何 GUI、沒有搶前景。
- 沒有讀寫 `~/.orca`、Orca AppData、Windows 登錄檔，也沒有修改任何 Orca 狀態或設定資料庫。
- 沒有套用 profile、沒有派工、沒有驗證 worker-start。

> 邊界依據：題目「Orca 需 Owner 開啟時停下明說，不搶前景」、`GOAL.md` 非目標、`PLAN.md` 硬邊界（Orca 未開啟時不呼叫 `orca open`、不啟動 GUI、不寫 Orca 狀態 DB）。

## 2. 證據來源（唯讀快照）

所有事實均取自 `evidence/sources/` 已落盤檔案（2026-12-28 觀測）：

| 檔案 | 關鍵內容 | 用途 |
|---|---|---|
| `observed-orca-status.json` | `ok:true`、`result.app.running:false`、`runtime.state:"not_running"`、`runtime.reachable:false`、`graph.state:"not_running"` | 判定 live 狀態＝`BLOCKED_OWNER_MUST_OPEN` |
| `observed-orca-cli-version.txt` | `orca_cli_version=1.4.321` | 釘選 Orca 版本 |
| `observed-tooling.json` | `orca_cli_version:"1.4.321"`、`claude_version:"2.1.314 (Claude Code)"`、`opencode_api_key_present:true`、`key_value_read_or_stored:false` | 版本交叉核對；金鑰存在性（未讀值） |
| `orca-settings-excerpt-2026-12-28.md` | `~/.orca/settings.json` 只放可攜偏好；accounts、secrets、folders、commands、environment variables、**permissions**、experimental features 留在本機且檔案中會被忽略；per-agent launch defaults 可改 Command／Arguments／Environment，且以執行該 workspace 的機器設定為準；Agent permissions 可選 Manual／Auto／Yolo | 為何不可用 settings.json template；為何需 Owner 在 UI 套用 |
| `orca-telemetry-excerpt-2026-12-28.md` | `DO_NOT_TRACK=1` 或 `ORCA_TELEMETRY_DISABLED=1` 停用產品遙測；Settings → Privacy 關閉「Share anonymous usage data」為持久偏好；環境變數只覆寫該次啟動 | 遙測 opt-out 設計 |
| `orca-supported-agents-excerpt-2026-12-28.md` | 新啟動預設預填各 CLI 的 bypass 旗標（Claude：`--dangerously-skip-permissions`；Codex：`--dangerously-bypass-approvals-and-sandbox`；其他多為 `--yolo`）；改在 Settings → Agents → Agent Permissions 選 Manual；若已自訂該 agent 啟動參數，Orca 不會用全域 preset 蓋掉 | Manual 必選、banned flags 清單 |
| `orca-claude-code-2026-12-28.md` | Claude Code 整合；Settings → Agents 可 Refresh；`claude` 不在 PATH 時在 Claude Code 列填完整路徑 Command；Orca 在 worktree 目錄啟動 agent | Command 絕對路徑與 worktree cwd 注意事項 |
| `observed-go-model-deepseek-v4.1-flash.json` | `id:"deepseek-v4.1-flash"`、`name:"DeepSeek V4.1 Flash 1214"`、`canonical_id:"deepseek/deepseek-v4.1-flash-1214"` | 模型釘選 |

另於施工期間**唯讀核對** T1（子代理 A）落盤的 `claude/claude-seat2.ps1`、`claude/settings.readonly.template.json`、`claude/profile-readonly/settings.json`、`specs/READONLY-PROFILE.md`（非本席產出，不在 `evidence/sources/`）：確認 `-ReadOnly` 參數存在、會把 `CLAUDE_CONFIG_DIR` 指向 `claude/profile-readonly`（`defaultMode:"plan"`、`allow:["Read","Glob","Grep"]`、`deny` 含題目指定 8 項），且 `$Rest` 參數原樣轉交 Claude Code 2.1.314（可用 `--tools Read` 把內建工具面縮到只剩 `Read`）。本席未修改任何 T1 檔案。

## 3. 釘選版本與模型

- **Orca**：釘選 `1.4.321`（`orca_version_pinned`）。驗證器要求 profile 釘選值＝`observed-orca-cli-version.txt` 解析值＝`1.4.321`；並以 `observed-tooling.json` 作資訊性交叉核對。CLI 安裝路徑（`C:\Users\user\AppData\Local\Programs\orca\resources\bin\orca.exe`）僅作觀測註記，本席未執行或探查。
- **Claude Code**：`2.1.314`（`observed-tooling.json`；由 T1／T5 負責設定與執行）。
- **模型**：`pinned_model.id = deepseek-v4.1-flash`、`pinned_model.canonical_id = deepseek/deepseek-v4.1-flash-1214`（＝DeepSeek V4.1 Flash 1214）。`pin_policy` 明定主模型、opus／sonnet／haiku／subagent 各槽位全釘 1214、無 fallback；實際釘選由 `claude/claude-seat2.ps1` 包裝器落實（T1）。Orca 這層只負責以該包裝器啟動 Claude Code。

## 4. 權限設計：為何是 Manual，不是 Auto／Yolo

依 `orca-supported-agents-excerpt`：Orca 對**新啟動**的支援 agent 會預填權限繞過旗標（Claude 為 `--dangerously-skip-permissions`）；`orca-settings-excerpt` 進一步說明 **Auto** 會讓 Claude／Codex「自行核准例行操作」、**Yolo** 完全不詢問。三者對唯讀 worker 的風險：

| 模式 | 行為 | 是否可用於本席 |
|---|---|---|
| Manual | 每次需要權限的動作都要人核准 | ✅ 唯一選擇 |
| Auto | Claude 自行核准例行操作 | ❌ 等於部分繞過 |
| Yolo | 預填並使用 bypass 旗標 | ❌ 絕對禁止 |

因此 `permissions` 宣告：`agent_permission_default:"Manual"`、`allow_yolo:false`、`allow_auto_permission:false`、`allow_permission_bypass_flags:false`、`let_coordinators_approve:false`、`coordinator_approval:false`、`nested_worker_max_depth:1`、`requires_owner_open:true`。

- **Let coordinators approve＝false**：不允許協調者代 worker 核准權限。
- **巢狀 worker 深度上限 1**：協調者（深度 0）可啟動第二席 worker（深度 1）；深度 1 的 worker 不得再派生 worker 或子協調者。
- **requires_owner_open＝true**：這些是 machine-local 設定，Orca 未開啟就無法套用或驗證。
- 文件提醒：若某 agent 的啟動參數已被自訂，Orca 的全域 preset 不會覆蓋它——這正是我們要的（自訂 `claude-seat2.ps1 -ReadOnly`），但也意味著**必須由 Owner 在 UI 親自核對 Manual 與自訂欄位**，不能假設檔存在即生效。

## 5. 遙測 opt-out

- 環境變數（文件明載，效果限該次啟動）：`DO_NOT_TRACK=1`、`ORCA_TELEMETRY_DISABLED=1`。
- 持久偏好（跨啟動保留）：**Settings → Privacy → 關閉「Share anonymous usage data」**。
- 兩者都做：UI 關閉是持久解；環境變數是 belt-and-suspenders。**必須讓 Orca 自身行程帶到環境變數**（使用者範圍環境變數或啟動 shell），所以另附 Owner 自行執行的 `orca/enable-telemetry-optout.ps1`：只呼叫 `[Environment]::SetEnvironmentVariable(..., 'User')` 設定這兩個變數，支援 `-WhatIf`，**不啟動、不開啟、不修改 Orca**。本席未執行它。
- `telemetry.env` 與 `launch.env` 都必須是 `DO_NOT_TRACK:"1"`、`ORCA_TELEMETRY_DISABLED:"1"`；`launch.env` 是給 Orca 啟動的 Claude Code 子行程用的 per-agent Environment，只含這兩個非機密值。

## 6. 啟動設定與路徑

`launch` 區塊：

| 欄位 | 值 | 說明 |
|---|---|---|
| `command` | `..\claude\claude-seat2.ps1` | 相對於 profile 檔所在目錄（`orca/`）→ 解析為 `fleet/seat2-claude-code/claude/claude-seat2.ps1`；`command_seat_relative` 另記 `claude/claude-seat2.ps1` |
| `arguments` | `["-ReadOnly", "--tools", "Read"]` | `-ReadOnly` 選唯讀 Claude profile；`--tools Read` 由 T1 包裝器原樣轉交 Claude Code，把內建工具面縮到只剩 `Read`；allowlist token 只允許 `-ReadOnly`／`--tools`／`Read`，且 `--tools` 後必須緊接 `Read` |
| `permission_bypass_args` | `[]` | 明確宣告無任何 bypass 參數 |
| `env` | `DO_NOT_TRACK:"1"`、`ORCA_TELEMETRY_DISABLED:"1"` | 只允許這兩個非機密 key |
| `env_inherit_from_host` | `["OPENCODE_API_KEY"]` | 僅名稱參照；值由使用者環境變數在行程啟動時繼承 |
| `secret_source` | `env:OPENCODE_API_KEY` | 必須符合 `^env:[A-Z][A-Z0-9_]*$` 且等於此值；file／明文／命令來源一律拒絕 |
| `allowed_tools`／`denied_tools` | 見 §7 | 唯讀工具合約 |
| `isolated_worktree` | `true` | 隔離 worktree |
| `write_scope`／`write_scope_paths` | `"none"`／`[]` | 無寫入範圍 |

**路徑注意**：JSON 依題目要求盡量用相對路徑（可移植、可掃描）；驗證器會拒絕絕對路徑、拒絕逃出 seat 根目錄的 `..`，並要求相對於 profile 目錄解析後必須等於 `<seat>/claude/claude-seat2.ps1`。但 Orca 執行時的工作目錄是 worktree，不是 seat 根目錄，所以 **Owner 在 UI 的 Command 欄要填解析後的絕對路徑**（或等價的 `pwsh -NoProfile -File "...\claude-seat2.ps1" -ReadOnly --tools Read`）；詳見 `orca/ORCA-OWNER-OPEN.md` 步驟 2。

**Arguments 設計說明**：T1 的唯讀 profile 本身 `allow` 為 `Read`／`Glob`／`Grep`（皆唯讀），若 Orca 只傳 `-ReadOnly`，工具面仍含 `Glob`／`Grep`，與本 profile 宣告的 `allowed_tools:["Read"]` 不完全一致；T1 文件明載 `--tools Read` 由呼叫端傳入、包裝器原樣轉交（Claude Code 2.1.314 `--help` 已確認此旗標）。因此本 profile 把 Orca 的 Arguments 釘為 `-ReadOnly --tools Read`，同時滿足「以 `..\claude\claude-seat2.ps1` 搭配 `-ReadOnly` 啟動」與「allowed tools 僅 `Read`」。`-UseUserProfile`、`--permission-mode bypassPermissions`、`--allowedTools`、`--settings` 等會繞過或放寬限制的旗標不在 allowlist 內，驗證器會拒絕。

**跨委派相依**：`claude/claude-seat2.ps1`、`-ReadOnly` 與 `$Rest` 轉交行為屬 T1（子代理 A）產出，本席不建立、不修改。首次實跑驗證器時該檔尚未出現（`wrapper_script_present_info` 記 `present=False`）；T1 落盤後重跑為 `present=True`，靜態結論不變。若 T1 日後改參數名、檔名或轉交行為，整合時需同步 `orca/seat2-readonly.profile.json` 的 `launch.command`／`arguments`、驗證器常數 `EXPECTED_COMMAND_SEAT_REL`／`EXPECTED_READONLY_FLAG`／`EXPECTED_TOOLS_FLAG`／`EXPECTED_READONLY_TOOL`、以及本文件。

## 7. 唯讀工具政策

- `allowed_tools`：**僅 `Read`**（驗證器要求非空且為 `{"Read"}` 的子集並含 `Read`）。
- `denied_tools`：題目指定的 8 項 `Edit`、`Write`、`NotebookEdit`、`Bash`、`WebFetch`、`WebSearch`、`Task`、`Agent` 全數必備；另加固同類寫入／執行工具 `MultiEdit`、`BashOutput`、`KillShell`。驗證器要求必要 8 項全部存在，且 allowed 與 denied 不得重疊。
- **執行層（已與 T1 對帳）**：
  1. `claude/claude-seat2.ps1 -ReadOnly` → `CLAUDE_CONFIG_DIR=claude/profile-readonly`，其 `settings.json` 為 `defaultMode:"plan"`、`allow:["Read","Glob","Grep"]`、`deny:["Edit","Write","NotebookEdit","Bash","WebFetch","WebSearch","Task","Agent"]`；`ANTHROPIC_AUTH_TOKEN` 只在子行程記憶體中由 `OPENCODE_API_KEY` 映射、不落盤。
  2. Orca Arguments 的 `--tools Read` 經包裝器 `$Rest` 原樣轉交 Claude Code 2.1.314，把可用內建工具縮到**只剩 `Read`**；這是 `allowed_tools:["Read"]` 的實際落實，也覆蓋 T1 deny 清單未列出的 `MultiEdit`／`BashOutput`／`KillShell`。
  3. Orca 端 **Manual** 是第二層（不自動核准、不預填 bypass）。
- `Glob`／`Grep` 等唯讀工具依題目「allowed tools only Read」**不列入** allowed；`WebFetch`／`WebSearch` 明確拒絕。
- `-UseUserProfile` 會繞過唯讀 profile，**不得**出現在 Arguments；`--permission-mode bypassPermissions`、`--allowedTools`、`--settings` 等覆寫旗標亦不在 allowlist。

## 8. 金鑰與秘密處理

- 金鑰只存在使用者環境變數 `OPENCODE_API_KEY`（`observed-tooling.json`：`opencode_api_key_present:true`、`key_value_read_or_stored:false`）。
- profile 只以名稱參照：`secret_source:"env:OPENCODE_API_KEY"`、`env_inherit_from_host:["OPENCODE_API_KEY"]`；`launch.env` 不允許出現 `OPENCODE_API_KEY` 這個 key，值當然更不得出現。Owner 在 Orca 的 per-agent Environment 也只填兩個遙測值。
- **驗證器秘密掃描**：遞迴走訪 profile 的每個 key 名稱與字串值，比對 `oc_sk_` 前綴（含裸前綴）、Bearer token、`Authorization:` 標頭值、`sk-ant-`、通用 `sk-` 長金鑰；命中即靜態失敗。錯誤訊息只輸出「JSON 路徑＋pattern 名稱」，**不回顯命中內容**（負測已驗證）。
- 打包器／主線仍應在收據階段對所有落盤檔做 secret scan；本席落盤檔（profile、validator、ps1、兩份 md）皆無金鑰值。

## 9. 為何不產出 `orca\orca-settings.template.json`

依 `orca-settings-excerpt-2026-12-28.md`：`~/.orca/settings.json` 只放可攜偏好（theme、language、fonts、terminal、editor、diff、tab、confirmation、chat 等）；**accounts、secrets、folders、commands、environment variables、permissions、experimental features 留在本機，Orca 會忽略檔案中的這些設定**。節錄中只出現一個可攜 key 名稱（`git.prUpdates`）。本席要控制的三件事——Agent 權限（Manual）、Claude Code per-agent Command／Arguments／Environment、遙測 Privacy——**全都不受該檔管轄**。因此：

1. 寫 template 對本席安全目標無效，還可能讓 Owner 誤以為改 `settings.json` 就會套用；
2. 不發明未知 schema key；
3. 本席亦嚴禁讀寫 `~/.orca`。

改以下列三者交付，並在 `orca/` 留下明確紀錄：`orca/seat2-readonly.profile.json`（機器可讀期望狀態）、`orca/ORCA-OWNER-OPEN.md`（UI 操作步驟）、`orca/enable-telemetry-optout.ps1`（Owner-run 環境變數 helper）。

## 10. 驗證器 `orca/validate_orca_profile.py`

**特性**：只用 Python 3 標準庫（`argparse`、`json`、`os`、`re`、`sys`、`pathlib`）；本席以內附 Python 3.12 執行 `-B`（不寫 `__pycache__`）。不呼叫 `orca`、不寫任何檔案（唯讀 profile 與 `evidence/sources/`，並探測 `claude/claude-seat2.ps1` 是否存在）。

**用法**：

```
python -B orca\validate_orca_profile.py [--profile PATH] [--root PATH] [--require-live]
```

- `--profile` 預設為腳本旁的 `seat2-readonly.profile.json`；`--root` 預設為 profile 所在目錄的上一層（seat 根目錄）。
- **Exit codes**：`0` 靜態通過（live 仍 blocked 屬正常）；`1` 靜態失敗；`3` 靜態通過但帶 `--require-live` 而 live 未就緒（同時在 stderr 印出明確 blocked 原因，stdout JSON 增列 `require_live_gate` 檢查）。
- **輸出 JSON**：`{ok, static_ok, live_ready, live_status, checks, errors}`；`checks` 每項 `{id, ok, severity, detail}`，`severity ∈ {required, informational, gate}`；`errors` 只列 required 失敗（靜態錯誤）。`ok = static_ok`（帶 `--require-live` 且被封鎖時為 `false`）。

**live 判定（只讀快照，不執行 Orca）**：

| 快照條件 | `live_status` | `live_ready` |
|---|---|---|
| `ok:true` 且 `result.app.running:false`（本次快照） | `BLOCKED_OWNER_MUST_OPEN` | `false` |
| `app.running:true` 且 runtime `reachable:true` | `BLOCKED_APP_RUNNING_NOT_APPLIED_UNVERIFIED` | `false`（靜態驗證器不能證明已套用／派工成功） |
| `app.running:true` 但 runtime 不可達 | `BLOCKED_RUNTIME_UNREACHABLE` | `false` |
| 快照缺漏／無法解析／無 `app.running` | `BLOCKED_OBSERVATION_UNAVAILABLE`／`BLOCKED_OBSERVATION_INCONCLUSIVE` | `false` |

`live_ready` **恆為 `false`**：靜態驗證器永不自稱已套用到 Orca。`--require-live` 在可預見的未來都會 exit 3，直到有另一個受信任的 live 驗證流程（Owner／harness）提供套用與 worker-start 證據。

**檢查清單（共 51 項：required 48、informational 3；`--require-live` 另加 1 項 gate）**：

1. **證據（必要）**：`observed_orca_cli_version`（必須 `1.4.321`）、`observed_orca_status_parsed`（`ok:true`）。
2. **證據（資訊）**：`observed_orca_app_running`（記錄 app.running／runtime.state／reachable 與推定 live_status）、`observed_tooling_orca_version_info`。
3. **身份／版本**：`profile_json_loaded`、`schema_version`（semver 字串）、`kind == ORCA_SEAT2_READONLY_WORKER_PROFILE`、`seat_id == seat2-claude-code`、`target_agent_id == claude`、`orca_version_pinned == 1.4.321`、`orca_version_pinned_matches_observed_cli`。
4. **模型**：`pinned_model_id == deepseek-v4.1-flash`、`pinned_model_canonical_id == deepseek/deepseek-v4.1-flash-1214`。
5. **權限**：`permissions_present`、`permissions_manual_default`（精確 `"Manual"`）、`permissions_allow_yolo_false`、`permissions_allow_auto_permission_false`、`permissions_allow_permission_bypass_flags_false`、`permissions_let_coordinators_approve_false`、`permissions_coordinator_approval_false`、`permissions_nested_worker_max_depth_le_1`（整數且 `<= 1`）、`permissions_requires_owner_open_true`。
6. **遙測**：`telemetry_env_DO_NOT_TRACK`、`telemetry_env_ORCA_TELEMETRY_DISABLED`（皆須字串 `"1"`）、`telemetry_opt_out_true`。
7. **啟動**：`launch_present`、`launch_command_relative_to_seat`（相對、解析後等於 `<seat>/claude/claude-seat2.ps1`）、`launch_readonly_flag_present`（含 `-ReadOnly`）、`launch_arguments_allowlist`（token 僅允許 `-ReadOnly`／`--tools`／`Read`；`--tools` 後必須緊接 `Read`；`Read` 只能出現在 `--tools` 之後）、`launch_tools_flag_read_only`（必須含相鄰配對 `--tools Read`）、`launch_env_present`、`launch_env_keys_allowlist`（只允許兩個遙測 key）、`launch_env_has_no_secret_key`、`launch_env_DO_NOT_TRACK`、`launch_env_ORCA_TELEMETRY_DISABLED`、`launch_env_inherit_names_only`（只能是 `OPENCODE_API_KEY` 的名稱）、`launch_secret_source_env_only`（必須 `env:OPENCODE_API_KEY`）、`launch_permission_bypass_args_empty`、`launch_no_yolo_or_bypass_flags`（掃描 `launch` 子樹所有 key 與字串值）。
   - banned markers：`dangerously-skip-permissions`（含 `--dangerously-skip-permissions`、`--allow-dangerously-skip-permissions`）、`dangerously-bypass-*`（含 `--dangerously-bypass-approvals-and-sandbox`）、`bypassPermissions`、`dangerouslyDisableSandbox`、`yolo`、`full-auto`、`skip-permissions`、`no-approvals`、`acceptEdits`。
8. **工具**：`tools_allowed_subset_readonly`、`tools_denied_required_present`、`tools_allowed_denied_disjoint`。
9. **隔離／寫入**：`launch_isolated_worktree_true`、`launch_write_scope_none`（`write_scope=="none"` 且 `write_scope_paths==[]`）。
10. **live 一致性**：`live_status_matches_observation`（profile 宣告值＝快照計算值）、`live_status_reason_present`、`live_status_not_claimed_applied`（`applied_to_orca:false`、`live_ready:false`）、`live_status_observed_values_match_evidence`。
11. **證據引用**：`cited_evidence_sources_exist`（8 個 seat 相對路徑皆存在、無絕對路徑或 `..`）。
12. **秘密掃描**：`profile_no_secret_like_values`（全 profile key＋字串值）。
13. **資訊**：`wrapper_script_present_info`（`claude/claude-seat2.ps1` 是否已存在，不影響靜態有效性）。

### 10.1 本次實跑結果（2026-12-28，內附 Python 3.12，`-B`）

- 預設模式：**exit 0**；`ok:true`、`static_ok:true`、`live_ready:false`、`live_status:"BLOCKED_OWNER_MUST_OPEN"`、`errors:[]`；51 項檢查全部 `ok:true`（required 48、informational 3）。資訊項 `wrapper_script_present_info`：首次實跑（T1 檔尚未落盤）為 `present=False`；T1 落盤後重跑為 `present=True`，靜態結論不變。
- `--require-live`：**exit 3**；`ok:false`、`static_ok:true`、`live_ready:false`、`live_status:"BLOCKED_OWNER_MUST_OPEN"`；stderr 印出 `BLOCKED (BLOCKED_OWNER_MUST_OPEN): Orca desktop app is not running (...)`；`checks` 增列 `require_live_gate`（severity `gate`，ok false）。
- 負向測試（在系統暫存目錄的複本上進行，不動正式檔）：基線 1、負向 31、未來快照路徑 1，全部符合預期——
  - 權限：Manual→Yolo、allow_yolo true、let_coordinators_approve true、巢狀深度 2 皆失敗。
  - 啟動：`--dangerously-skip-permissions`、`--yolo`、`--allow-dangerously-skip-permissions`、`--permission-mode bypassPermissions`、只給 `-ReadOnly`（缺 `--tools Read`）、`--tools Bash`、`--tools` 缺值、單獨 `Read` token、缺 `-ReadOnly`、絕對路徑 Command、逃出 seat 的 `..\..\..\evil.ps1` 皆失敗。
  - 遙測：`launch.env.DO_NOT_TRACK=0`、`telemetry.env.ORCA_TELEMETRY_DISABLED=0` 皆失敗。
  - 工具：allowed 加 `Bash`／`Glob`、denied 缺 `Bash`／`Edit`／`WebFetch` 皆失敗。
  - 秘密：注入 `oc_sk_...` 測試值與 Bearer token 皆觸發 `profile_no_secret_like_values`，且**驗證器輸出未回顯該測試值**；`secret_source` 改 `file:` 失敗；`launch.env` 放 `OPENCODE_API_KEY` 失敗。
  - 隔離／狀態：`isolated_worktree:false`、`write_scope:"workspace"`、`live_status:"LIVE_OK"`、`applied_to_orca:true` 皆失敗；Orca pin 改 `1.4.320`、證據 CLI 改 `1.4.322` 皆失敗。
  - 未來快照（`app.running:true`、`reachable:true`，profile 同步更新 live 欄位）：靜態通過但 `live_ready:false`、`live_status:"BLOCKED_APP_RUNNING_NOT_APPLIED_UNVERIFIED"`——證明靜態驗證器不會因 app 有跑就宣稱已套用。
- `orca/enable-telemetry-optout.ps1`：僅以 PowerShell 剖析器做語法檢查（`ParseFile`，不執行）→ 0 錯誤、全 ASCII；靜態字樣稽核無 `Start-Process`／`orca.exe`／`orca open`／`reg`／`Remove-Item` 等操作，只有一處 `SetEnvironmentVariable`（`User` 範圍）。

## 11. live 邊界：`BLOCKED_OWNER_MUST_OPEN`

- **觀測現況**：`app.running:false`、`runtime.state:"not_running"`、`reachable:false`。依文件，per-agent launch defaults、Agent permissions、遙測 Privacy 都是**本機設定**，且 Orca 的 worker 啟動需要執行中的 Orca runtime。
- **本席未做的事**：未執行 `orca.exe`／`orca status`／`orca open`；未啟動或聚焦 GUI；未搶前景；未讀寫 `~/.orca`、Orca AppData、登錄檔；未套用 profile；未派工；未驗證 worker-start。
- **Owner 必須做的事**（完整逐步清單見 `orca/ORCA-OWNER-OPEN.md`）：
  1. 由 Owner 親自開啟 Orca（不要讓 agent 代開）。
  2. Settings → Agents → Agent Permissions = **Manual**。
  3. Settings → Agents → Claude Code：Command＝`fleet\seat2-claude-code\claude\claude-seat2.ps1` 的絕對路徑（或 `pwsh -NoProfile -File ...`）、Arguments＝`-ReadOnly --tools Read`、Environment＝`DO_NOT_TRACK=1`、`ORCA_TELEMETRY_DISABLED=1`；清除任何預填的 `--dangerously-skip-permissions`／`--allow-dangerously-skip-permissions`／`--yolo`；不填任何金鑰值。
  4. Settings → Privacy：關閉「Share anonymous usage data」；（可選）Owner 自行執行 `orca\enable-telemetry-optout.ps1` 後重啟 Orca。
  5. 確認「Let coordinators approve」關閉、巢狀深度上限 1。
  6. 在隔離 worktree 做唯讀 worker-start 測試；`orca status --json` 確認 app running／runtime reachable；把新快照交回主線更新證據與 profile 的 `live_status`，再重跑驗證器；把 UI 與 worker-start 證據寫入 `receipts/TRIAL-RECEIPT.*` 的 V5。
- **主線整合提醒**：當 Owner 重新觀測並把新的 `orca status --json` 存入 `evidence/sources/observed-orca-status.json` 後，驗證器會算出 `BLOCKED_APP_RUNNING_NOT_APPLIED_UNVERIFIED`，此時 profile 的 `live_status` 也要同步更新（否則 `live_status_matches_observation` 會如實報錯）。這是刻意設計：profile 宣告的 live 狀態必須與證據快照一致，且永遠不得宣稱 `applied_to_orca:true`。

## 12. 交付檔案與 SHA-256

| 檔案 | 位元組 | SHA-256 |
|---|---|---|
| `orca/seat2-readonly.profile.json` | 6226 | `99afa12697d474064b3a5c723017b984017418fb4fc9f77c502f0c404f7c3f3e` |
| `orca/validate_orca_profile.py` | 34800 | `ef43da0a76025fd85ff2f1e5b28db789de53fdc8820bf794fbff5382bfed4d80` |
| `orca/ORCA-OWNER-OPEN.md` | 7198 | `c0ec3769f12990f125c0a7a13296a00f82e17cd4bde0e831ae2b121006678862` |
| `orca/enable-telemetry-optout.ps1` | 2149 | `dfb58099eb8227ad4c89efbaf69003064b5ff93fe74737a72a33abe95ba23650` |
| `specs/ORCA-READONLY-PROFILE.md` | （本檔） | 見交付訊息（檔案無法自我雜湊） |

## 13. 已知限制與待整合事項

1. **live 未驗證**：V5 的 live 套用與 worker-start 為 `BLOCKED_OWNER_MUST_OPEN`，不是 PASS；在 Owner 開啟 Orca 前不得記為完成。
2. **T1 對帳（已核對現行版本）**：`claude/claude-seat2.ps1`（`-ReadOnly`、`-UseUserProfile`、`$Rest` 原樣轉交）與 `claude/profile-readonly/settings.json`（`defaultMode:"plan"`、`allow:["Read","Glob","Grep"]`、deny 8 項）已落盤並經唯讀核對；本 profile 以 `--tools Read` 補足「allowed tools 僅 `Read`」。T1 的 deny 清單未列 `MultiEdit`／`BashOutput`／`KillShell`，在 `--tools Read` 下不可用。若 T1 日後改參數、檔名或 deny 清單，需同步 profile、驗證器常數與文件。
3. **UI 欄位語意**：文件只說 per-agent launch defaults 可改 Command 與 Arguments；若 Orca 的 Command 欄位要求可執行檔，改用 Owner 清單中的 `pwsh -NoProfile -File ... -ReadOnly --tools Read` 等價寫法（仍不得含 bypass 旗標）。
4. **Orca 版本漂移**：`1.4.321` 被釘死；若 Owner 更新 Orca，需重新觀測版本並更新 profile 與驗證器常數，驗證器會如實報 `observed_orca_cli_version`／`orca_version_pinned` 不符。
5. **Plan 階段的舊命名**：`PLAN.md` 的 T3 驗收欄位寫的是「Orca 未開啟明記 BLOCKED」；本席在 profile 與驗證器一律採題目指定的 `BLOCKED_OWNER_MUST_OPEN` 與 `orca/ORCA-OWNER-OPEN.md`。
