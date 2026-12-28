# 規格包狀態與替代權威來源

## 規格包路徑盤點結果
- 題定路徑：`~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/`
- 實際檢查（2026-12-28，本機）：`C:\Users\user\workspace\your_files\...` 不存在；亦遍查 `C:\Users\user`、`C:\Projects`、`C:\Users\CodexSandboxOffline`、`C:\work`、`C:\tmp`、`D:\`、`G:\` 常見根目錄與相關檔名（`L3艦隊`、`預做包`、`your_files`、`ClaudeCode-AES`），未發現此資料夾或其 ZIP。
- **結論**：本次執行環境未掛載規格包實體；本席不偽稱讀過該包，改以「題目原文＋可查證的權威來源」重建最小規格，並在收據中明記此偏差。

## 替代權威來源（皆有落盤或可重查）
1. **Owner 本次任務原文**：第二席範圍、模型釘選、穩定版 AES 指紋要求、憑證與 Orca 邊界、產出與停點。
2. **艦隊設計研究**：`E12 & SUNF-VNMCE_Workspace\research\2026-12-27_五SESSION_SUNF-VNMCE整合研究包\29_L3執行艦隊擴編CKRS\CKRS_L3執行艦隊擴編_Codex加第二Agent選型鑑定_2026-12-28.md`（Claude Code 經 OpenCode Go anthropic 端點、1214、Orca Manual、telemetry off、模型逐席逐子代理釘死、唯讀優先）。
3. **穩定版 AES 1.1.2 封存包**：`AES\gpt-upgrade-2026-12-26-v112\` 內四支 ZIP，四組 tree canonical SHA-256 與 `CODEX-INSTALL-AES-1.1.2-2026-12-26.json` 完全相符（見 `receipts/MOUNT-RECEIPT.json`）。
4. **OpenCode Go 官方文件（2026-12-28 查得）**：Claude Code harness 頁（`https://opencode.ai/docs/console/harnesses/claude-code.md`）與 Harnesses 頁（`.../harnesses.md`）；Go base URL `/inference/go/anthropic`、`ANTHROPIC_AUTH_TOKEN`（非 API_KEY）、`ANTHROPIC_MODEL` 與 opus/sonnet/haiku aliases、Claude Code 原生 session header 已被 Go 辨識、Treasure 模型目錄 `deepseek-v4.1-flash` 名為 `DeepSeek V4.1 Flash 1214`、canonical `deepseek/deepseek-v4.1-flash-1214`（已實查 `/v1/models` 與 `/v1/usage` 回應 200）。摘要落 `evidence/sources/`。
5. **Orca 官方文件與已安裝 CLI 1.4.321**：`orca.dev/docs/settings.md`、`telemetry.md`、`agents/claude-code.md`、`agents/supported.md`；CLI `skills get orca-cli|orchestration`、`orca status --json`（app.running=false、runtime not_running）。摘要落 `evidence/sources/`。
6. **本機實況**：Claude Code 2.1.314、Node、npm global 清單、`~/.claude/settings.json` 現值、`OPENCODE_API_KEY` 存在性（不讀值）等，落 `evidence/` 與試跑收據。

## 重建的六項驗收（明列，供 Owner 校正）
見 `TASKS.md` 與 `specs/TRIAL-CHECKLIST.md`：V1 工具鏈版本／V2 Go 端點與 1214 目錄／V3 Claude Code 設定不變量／V4 AES 1.1.2 薄適配與掛載／V5 Orca Manual＋唯讀 profile／V6 隔離 headless 試跑。

> 若 Owner 補上原規格包且六項定義不同，僅需調整 `harness/` 的檢查映射，不動已落盤的版本／指紋事實。
