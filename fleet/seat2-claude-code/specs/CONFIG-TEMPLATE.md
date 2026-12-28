# Seat 2（Claude Code）設定模板與啟動包裝器

本文件對應 `claude/settings.template.json`、`claude/settings.readonly.template.json`、`claude/profile/`、`claude/profile-readonly/`、`claude/claude-seat2.ps1`、`claude/claude-seat2.cmd`。所有檔案皆不含金鑰；金鑰只在使用者環境變數 `OPENCODE_API_KEY` 內。

## 固定值（不可漂移）

| 項目 | 值 |
|---|---|
| Anthropic Messages Base URL | `https://opencode.ai/inference/go/anthropic` |
| 模型 id（Go） | `deepseek-v4.1-flash` |
| 顯示名稱／canonical | DeepSeek V4.1 Flash 1214／`deepseek/deepseek-v4.1-flash-1214` |
| 頂層 `model` | `deepseek-v4.1-flash` |
| 模型釘選環境變數 | `ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_OPUS_MODEL`、`ANTHROPIC_DEFAULT_SONNET_MODEL`、`ANTHROPIC_DEFAULT_HAIKU_MODEL`、`CLAUDE_CODE_SUBAGENT_MODEL`（另含 `ANTHROPIC_SMALL_FAST_MODEL`）皆為 `deepseek-v4.1-flash` |
| 非必要流量關閉 | `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`、`DISABLE_TELEMETRY=1`、`DISABLE_ERROR_REPORTING=1`、`DISABLE_AUTOUPDATER=1`、`DISABLE_BUG_COMMAND=1` |
| API 逾時 | `API_TIMEOUT_MS=600000`（10 分鐘） |

Go 端點本身已含 `/anthropic`；Claude Code 會自行附加 `/v1/messages`，設定值不可再帶 `/v1/messages`。官方依據見 `evidence/sources/opencode-go-harnesses-claude-code-2026-12-28.md`；模型目錄依據見 `evidence/sources/observed-go-model-deepseek-v4.1-flash.json`。

## 檔案與 profile

- `claude/settings.template.json`：可寫入模式的主設定模板（`model`＋`env`，無任何認證欄位）。
- `claude/profile/settings.json`：`settings.template.json` 的位元組相同副本，供 `CLAUDE_CONFIG_DIR=claude/profile` 使用。
- `claude/settings.readonly.template.json`：在相同主設定上加入唯讀 `permissions`（見 `specs/READONLY-PROFILE.md`）。
- `claude/profile-readonly/settings.json`：唯讀模板的位元組相同副本，供 `CLAUDE_CONFIG_DIR=claude/profile-readonly` 使用。

`claude/settings*.json` 與兩個 profile 副本只含非敏感設定；不包含金鑰、認證 token 欄位、`ANTHROPIC_API_KEY` 或 `OPENCODE_API_KEY` 的鍵值。

## 金鑰只從環境變數進入（env-only）

1. 使用者金鑰只存在於使用者環境變數 `OPENCODE_API_KEY`；不寫入任何 JSON、腳本、文件、收據或版控檔。
2. `claude/claude-seat2.ps1` 啟動時讀取 `$env:OPENCODE_API_KEY`；若未設定或為空白，**fail-closed**：不啟動 Claude Code、不匯出認證、印出錯誤訊息並以 **exit 2** 結束。
3. 金鑰只在包裝器子進程內映射到 Claude Code 官方要求的認證 token 環境變數（對應 OpenCode Go 官方文件的認證方式）；僅設定進程環境（`Process` scope），不寫登錄檔、不寫檔案、不列印。子進程結束後包裝器在 `finally` 清除該認證變數，避免殘留在呼叫端進程。
4. 包裝器在子進程清除 `ANTHROPIC_API_KEY` 與 `CLAUDE_CODE_OAUTH_TOKEN`，避免誤用其他認證來源；`-ShowConfig` 的輸出只有 `token_source` 字串與 `token_exported` 布林值，永不包含金鑰值、長度或片段。
5. 官方文件提醒使用認證 token 而非 API key；若 `-UseUserProfile` 指向真實使用者 profile 且曾登入 Claude 帳號，應先依官方指示登出，否則一般 profile 的登入憑證可能被送出。預設使用本席專屬 profile，不會讀寫使用者真實 `~/.claude`。

## 啟動方式（Windows PowerShell 5.1 與 pwsh 皆相容）

在 `fleet/seat2-claude-code/` 目錄下：

```powershell
# 檢視非敏感解析設定（JSON；含 token_source / token_exported）
.\claude\claude-seat2.ps1 -ShowConfig

# 檢視唯讀 profile 的解析設定
.\claude\claude-seat2.ps1 -ShowConfig -ReadOnly

# 可寫入模式（使用 claude\profile）
.\claude\claude-seat2.ps1

# 唯讀模式（使用 claude\profile-readonly）；headless 隔離試跑建議再加旗標
.\claude\claude-seat2.ps1 -ReadOnly -p "<prompt>" --permission-mode plan --tools Read --output-format json

# cmd.exe shim（轉呼 PowerShell 包裝器，保留 exit code）
claude\claude-seat2.cmd -ShowConfig -ReadOnly
```

參數：`-ReadOnly` 選唯讀 profile；`-ShowConfig` 只輸出解析設定 JSON 後結束；`-UseUserProfile` 不設定 `CLAUDE_CONFIG_DIR`（改用使用者預設 profile，**會失去本席唯讀設定保護**，非必要勿用）。其餘參數原樣轉交 Claude Code 並回傳其 exit code。

包裝器已針對 PowerShell 參數綁定與 Claude Code 短旗標衝突做橋接：`-p`、`-v`、`-d`、`-r`、`-w` 與 `--verbose` 等會保留並轉交；`--tools Read`、`--permission-mode plan`、`--output-format json`、`--model deepseek-v4.1-flash` 等長旗標直接轉交。`-ShowConfig` 缺少 `OPENCODE_API_KEY` 時仍會輸出 `token_exported: false` 的 JSON，但以 exit 2 fail-closed。

## 靜態驗證

```powershell
& 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe' -B .\claude\validate_claude_config.py
```

驗證器為 Python 標準庫靜態檢查：端點、全部模型釘選、JSON 語法、唯讀 deny 規則、模板與 profile 副本一致、包裝器 env-only 金鑰映射與無內嵌密鑰、文件／設定無認證 token 欄位或金鑰樣式。輸出 `{ok, checks, errors}` JSON；失敗時 exit 1。本包裝器與驗證器都不會呼叫模型或網路。
