# Seat 2（Claude Code）唯讀 profile

## 設定位置與內容

- 模板：`claude/settings.readonly.template.json`
- 實際載入：`claude/profile-readonly/settings.json`（與模板位元組相同；由 `CLAUDE_CONFIG_DIR` 指向 `claude/profile-readonly`）
- 主設定與 `settings.template.json` 相同：Go Anthropic Messages 端點、`deepseek-v4.1-flash` 全釘選、非必要流量與遙測關閉、`API_TIMEOUT_MS=600000`，且不含任何金鑰或認證欄位。

唯讀 `permissions`：

```json
{
  "defaultMode": "plan",
  "allow": ["Read", "Glob", "Grep"],
  "deny": ["Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch", "Task", "Agent"]
}
```

- `defaultMode: "plan"`：預設進入計畫模式，不自動執行變更。
- `allow`：只保留唯讀工具 `Read`、`Glob`、`Grep`。
- `deny`：明確拒絕檔案寫入／編輯、Notebook 編輯、Shell 執行、網路抓取與搜尋，以及子代理／背景任務工具（`Task`、`Agent`）。deny 規則優先於 allow。

## 啟動方式

```powershell
# 唯讀 profile（預設計畫模式＋deny 規則）
.\claude\claude-seat2.ps1 -ReadOnly

# 隔離 headless 試跑建議：再以 Claude Code 2.1.314 原生旗標限制工具面
.\claude\claude-seat2.ps1 -ReadOnly -p "<prompt>" --permission-mode plan --tools Read --output-format json

# 等價 cmd shim
claude\claude-seat2.cmd -ReadOnly -p "<prompt>" --permission-mode plan --tools Read --output-format json
```

`--tools Read` 與 `--permission-mode plan` 是 Claude Code 2.1.314 `--help` 已確認存在的旗標（`--tools <tools...>`、`--permission-mode <mode>`，後者接受 `plan`）。`--tools Read` 會把可用內建工具縮到只剩 `Read`，比 profile 的 allow（Read/Glob/Grep）更嚴格；旗標由呼叫端傳入，包裝器原樣轉交。

## 保證

1. 使用 `-ReadOnly` 且未加 `-UseUserProfile` 時，包裝器把 `CLAUDE_CONFIG_DIR` 設為 `claude/profile-readonly`，Claude Code 讀到上述 `permissions`。
2. 未帶任何額外旗標時，預設模式為 `plan`；`Edit`、`Write`、`NotebookEdit`、`Bash`、`WebFetch`、`WebSearch`、`Task`、`Agent` 全在 deny 清單，模型無法透過這些工具修改檔案、執行命令或上網。
3. 帶 `--tools Read --permission-mode plan` 時，工具面只剩 `Read`，雙層限制（工具可用性＋權限規則）生效。
4. `-ShowConfig -ReadOnly` 的 `read_only` 為 `true`、`config_dir` 指向 `profile-readonly`、`token_exported` 只回報布林值；不含金鑰。

## 限制（不可視為 OS 沙箱）

- 這是 Claude Code 應用層權限，不是 Windows 沙箱或檔案系統 ACL；`Read`／`Glob`／`Grep` 仍可讀取執行帳號有權讀取的檔案。敏感檔案請靠隔離工作目錄與 OS 權限保護。
- `-UseUserProfile` 會繞過本席唯讀 profile；`-UseUserProfile` 與 `-ReadOnly` 併用時不具上述設定保證。
- 呼叫端若自行加上 `--dangerously-skip-permissions`、`--permission-mode bypassPermissions`、`--allowedTools` 或 `--settings` 等覆寫旗標，可能放寬限制；唯讀用途勿傳此類旗標。
- Claude Code 可能載入工作目錄的專案／本地設定（含 hooks）或 `--mcp-config` 指定的 MCP 伺服器；hooks 或 MCP 工具不在本 deny 清單保證內。嚴格試跑請使用隔離且乾淨的工作目錄（例如 `trial/isolated-workspace`），勿提供外部 MCP 設定；必要時可加 `--setting-sources user` 只載入本席 profile 設定。
- 唯讀限制只約束 Claude Code 工具，不禁止模型 API 連線本身（請求仍送往 OpenCode Go 端點）。
- 上述限制已用本機 Claude Code 2.1.314 的 `--help` 旗標與靜態設定驗證確認；live 工具拒絕行為以隔離試跑收據為準（見 `harness/`、`trial/`）。
