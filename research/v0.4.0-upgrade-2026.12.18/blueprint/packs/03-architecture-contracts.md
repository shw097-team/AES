# PACK03 · 架構、契約與宿主（CKRS-V040-UPGRADE）

## 組件

- **knowledge-search module**：C02 搜尋、ledger 與長路徑批次。
- **brief runtime**：把問題轉成模式、交付 manifest、budget projection 與完成條件。
- **research skill**：以模式約束的研究程序與 exhaustive output contract。
- **test suite**：原生 pytest 回歸與新增負向測試。
- **PA-ASES FDE seam**：bundle import、checkpoint、assure、deliver；不改產品 runtime 依賴。

## 契約

- `SearchManifest`：大型檔案清單以 manifest 或長度自適應批次傳給 ripgrep；無 argv 長度爆掉，保留原始 path 子字串與 Windows 安全規則。
- `QueryLedgerV2`：operation_status + retrieval_mode + scope_limitations 分離；legacy status 兼容；summary-first 有界，full findings 可外置。
- `ResearchBriefV2`：research_mode、deliverable_manifest、budget_projection、budget_enforcement 明確輸出；未知 budget key fail-closed。
- `ResearchModePolicy`：quick/standard/exhaustive 各有必要輸出與成本策略；exhaustive 不得省略證據帳本/覆蓋/reverse audit。

## 宿主角色

- Codex native host：Native Goal/Plan/subagent 與 repo worktree（VERIFIED）
- CKRS venv/Python 3.11：CLI/test runtime（VERIFIED）
- PA-ASES private CLI：blueprint compile/import/assure/deliver seam（VERIFIED）
- GitHub authorized repo：remote delivery branch（UNVERIFIED_UNTIL_PUSH_READBACK）
