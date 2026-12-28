# Orca 開啟後：Owner 手動套用清單（第二席 Manual＋唯讀 profile）

> 對象：Owner（本機 `C:\Users\user`）。本席（subagent C）只落盤靜態設定、驗證器與本清單，**沒有**啟動、開啟、聚焦或修改 Orca。
> 對應設定檔：`orca/seat2-readonly.profile.json`；設計與驗證說明：`specs/ORCA-READONLY-PROFILE.md`。

## 目前狀態（2026-12-28 觀測快照）

- `orca status --json`（`evidence/sources/observed-orca-status.json`）：`ok:true`、`result.app.running:false`、`result.runtime.state:"not_running"`、`reachable:false`。
- Orca CLI 版本：`1.4.321`（`evidence/sources/observed-orca-cli-version.txt`；僅讀取檔案，未執行）。
- 結論：Orca 應用程式與 runtime **目前未執行**，所以 **live 套用與 worker-start 驗證 = `BLOCKED_OWNER_MUST_OPEN`**，待 Owner 親自開啟 Orca 後才能進行。
- 本席未執行 `orca open`、未啟動任何 GUI、未搶前景、未寫入 `~/.orca` 或 Orca AppData／登錄檔、未套用任何設定。

## 邊界（先讀）

- [ ] 由 **Owner 本人** 開啟 Orca；不要讓任何 agent 代為執行 `orca open` 或啟動 Orca。
- [ ] 不要在 Command／Arguments／Environment 填入任何金鑰值；`OPENCODE_API_KEY` 只留在使用者環境變數，必要時僅以名稱參照。
- [ ] 不要選擇或保留任何 bypass／自動核准選項（見下方）。

## 步驟 1：Agent 權限 = Manual

- [ ] 開啟 **Settings → Agents → Agent Permissions**，選 **Manual**（不要 Auto、不要 Yolo）。
- 原因：Orca 對新啟動的 Claude 預設會預填 `--dangerously-skip-permissions`（Codex 為 `--dangerously-bypass-approvals-and-sandbox`，其他 agent 多為 `--yolo`）。Manual 才不會讓 worker 在未逐項確認下自行動用權限；**Auto** 會讓 Claude／Codex 自行核准例行操作，也不符合唯讀要求。

## 步驟 2：Claude Code 的 per-agent 啟動預設

- [ ] 在 **Settings → Agents** 展開 **Claude Code**，設定 Command／Arguments／Environment：
  - **Command**：`C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\claude\claude-seat2.ps1`
    - profile 內記的是相對路徑 `..\claude\claude-seat2.ps1`（對 `orca/seat2-readonly.profile.json` 而言；seat 內相對路徑為 `claude/claude-seat2.ps1`）。Orca 會在 worktree 目錄啟動 agent，因此 UI 請填**解析後的絕對路徑**，不要填含 `..` 的相對路徑。
    - 備註：若 Orca 的 Command 欄位只接受可執行檔、無法直接執行 `.ps1`，改用 `pwsh`（或 `powershell`）為 Command，並把 Arguments 設為 `-NoProfile -File "C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\claude\claude-seat2.ps1" -ReadOnly --tools Read`；語意相同，仍不得含任何 bypass 旗標。
  - **Arguments**：`-ReadOnly --tools Read`
    - `-ReadOnly`：選用唯讀 Claude profile（`claude/profile-readonly/settings.json`：預設 `plan` 模式；deny `Edit`／`Write`／`NotebookEdit`／`Bash`／`WebFetch`／`WebSearch`／`Task`／`Agent`；allow 為 `Read`／`Glob`／`Grep`）。
    - `--tools Read`：包裝器 `claude-seat2.ps1` 會原樣轉交此旗標給 Claude Code 2.1.314，把可用內建工具縮到**只剩 `Read`**（比 profile 的 allow 更嚴格，也涵蓋未列在 deny 的 `MultiEdit`／`BashOutput`／`KillShell`）。兩個參數請成對填寫，`--tools` 後必須緊接 `Read`。
    - 不要加 `-UseUserProfile`（會繞過唯讀 profile）；不要加 `--permission-mode bypassPermissions`、`--allowedTools`、`--settings` 等放寬限制的覆寫旗標。
  - **Environment**（只填非機密值）：
    - `DO_NOT_TRACK=1`
    - `ORCA_TELEMETRY_DISABLED=1`
    - **不要**在此填入 `OPENCODE_API_KEY` 的值；包裝器會從使用者環境變數讀取（`env:OPENCODE_API_KEY`，只以名稱參照）。
- [ ] 檢查並清掉畫面上任何預填的 `--dangerously-skip-permissions`、`--allow-dangerously-skip-permissions`、`--yolo`（或任何 bypass／自動核准旗標）。
- 文件註明：若該 agent 的啟動參數已被自訂，Orca 不會用全域 preset 覆蓋；但仍請逐字核對 Command／Arguments／Environment，因為這些是**本機設定**，不會寫在 `~/.orca/settings.json`。

## 步驟 3：遙測關閉

- [ ] 開啟 **Settings → Privacy → 關閉「Share anonymous usage data」**（這是會跨啟動保留的儲存偏好）。
- [ ] （可選，Owner 自行決定）在 PowerShell 執行 `orca\enable-telemetry-optout.ps1`（可先加 `-WhatIf` 預覽）：它只設定使用者範圍環境變數 `DO_NOT_TRACK=1`、`ORCA_TELEMETRY_DISABLED=1`，**不會**開啟或修改 Orca。設定後需由 Owner 重新啟動 Orca，Orca 行程才會繼承這兩個值。
- 依據：`evidence/sources/orca-telemetry-excerpt-2026-12-28.md`（兩個環境變數只覆寫該次啟動，不覆寫儲存的 Privacy 偏好，所以 UI 與環境變數兩者都做）。

## 步驟 4：協調者與巢狀 worker

- [ ] 確認 **「Let coordinators approve」保持關閉**（不要讓協調者代為核准）。
- [ ] 巢狀 worker 深度上限 **1**：協調者（深度 0）可啟動第二席 worker（深度 1），worker 不得再派生 worker 或子協調者。

## 步驟 5：worker-start 驗證（唯讀）

- [ ] 在一個**隔離 worktree** 工作區以 Claude Code 啟動測試（`isolated_worktree=true`、`write_scope=none`；Orca 以 worktree 目錄為工作目錄）。
- [ ] 確認工作階段停在唯讀 profile：`--tools Read` 生效（工具面只剩 `Read`，沒有 Edit／Write／NotebookEdit／MultiEdit／Bash／WebFetch／WebSearch／Task／Agent），且在 Manual 模式下不會自動核准。
- [ ] 確認啟動命令列未出現 bypass 旗標，且 Privacy 設定在重啟後仍為關閉。

## 步驟 6：重驗與回報

- [ ] 由 Owner 在終端機執行 `orca status --json`，確認 `result.app.running:true`、runtime `reachable:true`、`state` 非 `not_running`。
- [ ] 重新執行靜態驗證器（驗證器本身不執行 `orca`，只讀 profile 與 `evidence/sources/` 快照）：
  - `& "C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe" -B orca\validate_orca_profile.py`
  - `... -B orca\validate_orca_profile.py --require-live`
- 說明：在快照尚未更新前，`live_status` 仍會是 `BLOCKED_OWNER_MUST_OPEN`、`--require-live` 會 exit 3（這是預期行為）。Owner 把新的 `orca status --json` 輸出交回主線後，由主線更新 `evidence/sources/` 快照與 profile 的 `live_status` 再重跑；靜態驗證器永遠不會自行宣稱已套用到 Orca。
- [ ] 把 `orca status --json` 輸出、UI 欄位截圖與 worker-start 結果交回主線，更新 `receipts/TRIAL-RECEIPT.*` 的 V5（Orca Manual＋唯讀 profile）。

## 現況一句話

Orca 應用程式與 runtime 目前未執行（`app.running:false`、`runtime.state:not_running`、`reachable:false`），**live 套用與 worker-start 驗證待 Owner 開啟 Orca 後才能做**；本席只完成靜態 profile、驗證器、遙測 helper 與本清單，沒有啟動、聚焦或修改 Orca。
