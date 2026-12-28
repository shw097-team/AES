# 隔離試跑清單（六項）

> 規格包實體本次未掛載（見 `SPEC-PACK-STATUS.md`）；本清單依 Owner 任務原文、艦隊研究 29 號、OpenCode Go 官方 harness 文件與 Orca 官方文件重建。六項對應 `TRIAL-RECEIPT.json` 的 `items[V1..V6]`。

## 執行紀律
- 全部檢查由 `harness/seat2_harness.py` 依動態 DAG 執行並落 raw 證據到 `trial/raw/`；JIT 狀態寫 `harness/jit-state.json`。
- 失敗時記 finding → RCA → 修補 → 回歸；不以人工文字代替程式檢查。
- 不在 P0 路徑或凍結證據上執行任何寫入；不改 `C:\Users\user\.codex` 或 Orca 狀態。
- 金鑰只從 `OPENCODE_API_KEY` 環境變數於子程序記憶體讀取，所有落盤輸出做 secret scan（含實值與 `oc_sk_` 樣式）。

## 六項驗收
| ID | 名稱 | 檢查內容 | 通過條件 |
|---|---|---|---|
| V1 | 工具鏈版本 | Claude Code CLI、Node/npm、Python 版本 | 可執行且回報版本（Claude Code `2.1.314`） |
| V2 | OpenCode Go 端點與 1214 | `OPENCODE_API_KEY` 存在（不讀值）；`/v1/models` 列 `deepseek-v4.1-flash` 名 `DeepSeek V4.1 Flash 1214`、canonical `deepseek/deepseek-v4.1-flash-1214`；`/v1/usage` 200 並有三錶 | 目錄與額度檢查全過、無金鑰落盤 |
| V3 | Claude Code 設定不變量 | Go anthropic base URL；`ANTHROPIC_MODEL`／OPUS／SONNET／HAIKU／`CLAUDE_CODE_SUBAGENT_MODEL` 全為 `deepseek-v4.1-flash`；設定檔與 wrappers 零金鑰；唯讀 profile 禁用寫入／Bash | 靜態驗證器 PASS、wrapper `-ShowConfig` 全釘 1214、零秘密 |
| V4 | AES 1.1.2 穩定版薄適配＋掛載收據 | 四組 tree canonical SHA-256 與封存包一致（aes `ef84538f…b474c`、ckrs `c706764e…a072`、compiler `058dedbf…4119`、fde `00312fa8…850b`）；adapter `verify`／`version`／`doctor`；掛載前後樹不變；掛載收據落盤 | 四組指紋 match、AES version 1.1.2、doctor ok、mount 未漂移、未用全域快取／候選版 |
| V5 | Orca Manual＋唯讀 profile | 靜態 profile 檢查（Manual、無 yolo/bypass、coordinator approve off、巢狀深度≤1、telemetry opt-out、唯讀工具）；Orca 運行狀態（CLI `status --json`）；不得啟動 GUI | 靜態 PASS；若 Orca 未開啟，live 套用與派工記 `BLOCKED_OWNER_MUST_OPEN`，不搶前景 |
| V6 | 隔離 headless 試跑 | 在 `trial/isolated-workspace` 放 `probe.txt`；用唯讀 profile＋`--tools Read` 經 Go 端點呼叫 `deepseek-v4.1-flash`，要求只回傳 probe token；檢查回應、模型回報、用量、檔案清單不變、秘密掃描 | 模型成功回覆 token；modelUsage 顯示 `deepseek-v4.1-flash`；唯讀未寫入；零秘密外洩 |

## 結果詞彙
- `PASS`：該項全部可驗條件通過。
- `BLOCKED_OWNER_MUST_OPEN`：靜態條件通過，但 live 驗證需要 Owner 開啟 Orca；本席不啟動、不搶前景。
- `FAIL`／`BLOCKED`：條件未達且不可由本席自行修正；寫入 receipt 與 RCA。

## 停點
六項結果與版本／模型／指紋申報寫入 `receipts/TRIAL-RECEIPT.json`＋`.md`、`README.md` 白話摘要落盤即停；不擴張艦隊、不接 GENIE、不結 P0 案。
