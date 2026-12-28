# Seat 2 (Claude Code) — Tasks

狀態欄：`TODO` / `IN_PROGRESS` / `DONE` / `BLOCKED_OWNER` / `FAILED`。

- [x] **T0 Recon 與規格包盤點**（主線）
  - 確認 `~/workspace/your_files/L3艦隊簡易基礎_Orca-ClaudeCode-AES預做包_2026-12-28/` 於實機不存在，記錄替代權威來源。
  - 確認 Claude Code / Orca / AES 版本與穩定版四組指紋來源（封存 ZIP）。
- [x] **T1 Claude Code 設定＝Go 端點＋1214 全釘＋env-only 金鑰＋唯讀 profile**（子代理 A）— DONE
- [x] **T2 AES 穩定版 1.1.2 薄適配＋唯讀掛載＋掛載收據**（子代理 B）— DONE
- [x] **T3 Orca Manual＋唯讀 profile＋Owner 開啟清單**（子代理 C）— DONE（靜態；live 佇列於 T5 記 BLOCKED_OWNER_MUST_OPEN）
- [x] **T4 Harness／JIT state／動態 DAG 六項 runner**（主線）— DONE
- [x] **T5 隔離試跑（headless Claude Code 經 Go 1214，唯讀、隔離目錄）**（主線）— DONE（V6 PASS；V5 live 為 Owner blocker）
- [x] **T6 收據落盤（MOUNT/TRIAL）＋白話摘要＋MANIFEST**（主線）— 收據／README 已落盤；MANIFEST 在 T7 後收尾
- [x] **T7 獨立審查／回歸（fresh eyes subagent）**（子代理 E）— DONE：`review/verdict.json` `ok=true`、`PASS_WITH_NOTES`、23/23 checks；INFO notes 已處置於 `review/DISPOSITION.md`

## 六項驗收（對應 TRIAL-RECEIPT）
1. **V1 工具鏈版本**：Claude Code CLI 可執行、版本可證。
2. **V2 OpenCode Go 端點／1214 目錄與額度**：模型目錄列出 `deepseek-v4.1-flash`＝DeepSeek V4.1 Flash 1214、canonical id `deepseek/deepseek-v4.1-flash-1214`；金鑰僅自環境變數讀取且 usage 可查。
3. **V3 Claude Code 設定不變量**：Go anthropic 端點；主模型／opus／sonnet／haiku／subagent 全釘 1214；設定檔零金鑰。
4. **V4 AES 1.1.2 穩定版薄適配與掛載收據**：四組 tree 指紋相符；adapter `verify`、`version`、`doctor` 通過；不碰候選版。
5. **V5 Orca Manual＋唯讀 profile**：靜態規則全過（Manual／無 yolo／telemetry off／唯讀）；Orca 現況未開啟 → live 套用與派工驗證 `BLOCKED_OWNER_MUST_OPEN`（不搶前景）。
6. **V6 隔離試跑**：Claude Code headless 經 Go 1214 真正回覆；唯讀工具限制（僅 Read）＋隔離開放目錄；無憑證外洩；記錄模型／用量／回應 digest。

