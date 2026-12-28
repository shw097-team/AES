# Seat 2 (Claude Code) — Goal

- **Goal ID / status**: `seat2-claude-code-basic-2026-12-28` / ACTIVE
- **Objective**: 落地 SWNF GENIE L3 艦隊第二席簡易基礎：Claude Code 經 OpenCode Go 執行 DeepSeek V4.1 Flash 1214（金鑰只從使用者環境變數讀取、模型全釘 1214）、掛載穩定版 AES 1.1.2（四組 tree 指紋相符之薄適配）、Orca Manual＋唯讀 profile、隔離試跑六項驗收；並於 `AES_Workspace\fleet\seat2-claude-code\` 落盤掛載收據與試跑收據。
- **Owner**: Owner（授權本任務）／本對話 Codex 主執行
- **範圍（只做第二席基礎）**:
  1. Claude Code 設定（Go anthropic 端點、模型全釘 `deepseek-v4.1-flash`＝1214、金鑰只讀 `OPENCODE_API_KEY` 環境變數、不進版控）。
  2. 穩定版 AES 1.1.2 薄適配與唯讀掛載（四組 tree 指紋必須相符，禁用候選版）。
  3. Orca Manual＋唯讀 profile（靜態 artifact；Orca 未開啟時不搶前景，停下明說）。
  4. 隔離試跑六項驗收與逐項收據（版本／模型／指紋申報）。
- **非目標／邊界**:
  - 不干預 P0 施工、不改凍結證據、不結 P0 案。
  - 不派審查任務、不產出對 P0 的判定；分類抽查待 P0 收斂封存後另行授權。
  - 憑證不進指令、不進判定、不進 repo；需要 Owner 輸入金鑰時停下明說。
  - Orca 需 Owner 開啟時停下明說，不搶前景螢幕；不擴張艦隊、不接 GENIE。
- **完成定義（DoD）**:
  - `receipts/MOUNT-RECEIPT.json`＋`.md` 落盤且可由 harness 重驗。
  - `receipts/TRIAL-RECEIPT.json`＋`.md` 落盤，六項逐項結果、版本／模型／指紋齊備。
  - 本目錄 `README.md` 含白話摘要一段（第二席就緒或卡在哪一項）。
  - 全程零金鑰值落檔（secret scan PASS）。
- **停點**: 試跑收據落盤即停；後續（Orca 開啟後套用／派工、接 GENIE、P0 結案）待 Owner 另行授權。

