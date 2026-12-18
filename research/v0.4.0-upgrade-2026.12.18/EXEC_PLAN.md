# EXEC PLAN — CKRS v0.4.0 Upgrade

> Goal 管理成果與停止條件；本表管理任務依賴、寫域、驗證。Native /goal 與本表不重複內容。

## 工作流

1. Blueprint Compiler：把本對話需求編譯為四 PACK＋DAG，自檢 digest/contract 後匯入。
2. FDE Execute：在隔離 worktree 依 DAG 實作最小差量，TDD RED→GREEN。
3. FDE Assure：原生測試＋fresh-context review＋RCA／修補／回歸。
4. FDE Deliver：打包、隔離安裝、讀回、LKG 回復驗證；不宣稱正式 release。
5. Push：憑證只用於授權 repo，sanitize／secret scan 後推送升級分支與證據。

## 任務清單（JIT DAG）

| ID | 任務 | 依賴 | 寫域 | 完成判準 |
|---|---|---|---|---|
| T01 | 現版契約／tests／風險盤點，Lane A/B 唯讀審查 | — | 無寫入 | 兩 lane 指出相容性、測試缺口與可接受修補 |
| T02 | 長路徑搜尋修補＋回歸 | T01 | `plugin-dist/ckrs/skills/knowledge-search/ckrs_module.py`、`tests/knowledge-search/test_c02.py` | 2,182 長路徑 fixture／等價集合；無 WinError 206 |
| T03 | QueryLedger 模式／狀態拆分＋summary-first | T01 | 同上 | `operation_status`、`retrieval_mode`、`scope_limitations`、bounded ledger；legacy 相容 |
| T04 | Brief 2.0：模式、manifest、嚴格 budget key、enforcement 標示 | T01 | `brief.py`、`builtin.py`、`core.py`、相關 tests | 未知 key 明確拒絕；quick/standard/exhaustive 契約可由 CLI 讀回 |
| T05 | Research skill 模式化與 exhaustive 最小交付契約 | T04 | `skills/research/SKILL.md`、research tests | least-friction 改為模式約束下最低成本；交付不空殼 |
| T06 | 全量測試／A/B 實跑／fresh-context review／RCA／修補 | T02-T05 | 新證據目錄；產品僅修允許檔 | 全量測試通過；fresh review 無 P0/P1；已知缺陷閉合 |
| T07 | Blueprint/deliver 自檢、打包、隔離安裝、LKG rollback 讀回 | T06 | 新 evidence/dist | digest 一致、讀回 PASS、不修改 frozen v2 |
| T08 | git commit + secret/path scan + push 升級分支與證據 | T07 | 新分支／repo evidence | 遠端讀回 commit hash；憑證未落盤未輸出 |

## 最小架構決策

- 不自造新搜尋引擎、memory、dashboard 或 judge platform。
- 重用 ripgrep／QMD／native subagents／既有 FDE CLI。
- 只新增 3 組核心契約：`research_mode`、`budget enforcement semantics`、`QueryLedger status split`；其他 P1（claim graph 等）列為後續，不在本輪冒稱完成。
- 版本在升級分支設為 `0.4.0`（candidate）；`v0.3.0` tag 與 v2 frozen evidence 不動。

## 證據與停止條件

- 同根因最多兩個修補策略；失敗保留 raw。
- 發現會破壞既有 frozen 證據或需要 Owner license 決策時即 HOLD，不繞過。
- 所有 push 前用 `git diff --check`、secret/path scan、產品完整 pytest。
