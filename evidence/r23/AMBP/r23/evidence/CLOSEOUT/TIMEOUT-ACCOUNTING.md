# Timeout 三分記帳與統計口徑（A-08 / C-07）

- 產生日（UTC）：2026-12-28
- 工單：`AES-P0-RCA-2026-12-27-01`
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`

## 三分類別（統計口徑）

| 類別 | 定義 | 帳務處理 | 本輪證據 |
|---|---|---|---|
| `PROCESS_TIMEOUT` | reviewer subprocess 超過 runner 上限（現況 `REVIEW_TIMEOUT_SECONDS=3600`），process 被終止（exit 124） | 記 `TIMEOUT` / `NO_VERDICT`；**不計產品 blocker**；保留 partial stdout/stderr 與已耗 wall/resources；計入 cumulative wall/token budget | `AES/bootstrap/review_runner.py:205-222`（`subprocess.TimeoutExpired` → `rc=124`、`TIMEOUT` marker、partial stdout/stderr 保留）、`review.stdout.jsonl`/`review.stderr.txt` 寫入、receipt `review.exit_code`；歷史範例 ROUND5（`DEFECT-TREND.tsv`，`measurement_status=TIMEOUT_NO_VERDICT_NON_PRODUCT`） |
| `NO_PROGRESS` | reviewer 在界定期間內無新 tool call / event / 新檔案進展（watchdog 判定） | 記 `TIMEOUT` / `NO_VERDICT`；保留最後 partial log 與已耗資源；重啟不重置 budget | 本輪先落記帳分類；因涉及新增 watchdog 產品程式，列入 **P1 機制改善**，不擴大 P0 範圍 |
| `MISSION_DEADLINE` | 整體 review mission 的任務期限到期（跨多重嘗試的總 deadline） | 記 `MISSION_DEADLINE` / `NO_VERDICT`；保留 partial log；重啟不重置 budget | 本輪先落記帳分類；mission-level deadline 控制列 **P1 機制改善** |

## 現況實作與界線（A-08：不擴大 P0 範圍）

- 已存在且納入本輪：`review_runner.py` 的 `PROCESS_TIMEOUT` 分類、partial stdout/stderr 保存、
  `REVIEW_TIMEOUT_SECONDS=3600`，以及 `DEFECT-TREND.tsv` 對 ROUND5 以
  `TIMEOUT_NO_VERDICT_NON_PRODUCT` 記帳（`blockers_total` 不計產品退件）。
- 尚未修改產品程式的項目（逐項標明，列入 P1，非 P0 結案門檻）：
  1. `review_runner.py` 在 timeout 時目前仍會產出簽章 REJECT verdict，blocker 為
     `REVIEW_CODEX_EXIT_NONZERO:124`；若要落成獨立 `NO_VERDICT`/exit code，需要改 P0-8
     產品程式與 plugin-dist，屬後續 P1 機制改善。
  2. `NO_PROGRESS` watchdog 與 `MISSION_DEADLINE` 排程控制目前只作統計分類，無獨立自動偵測器。
- 以上不影響本輪 fail-closed：timeout 不會被記為 ACCEPT；`attempted-subjects` 與
  `reviewed-subjects` 分離，timeout/REJECT 不會寫入 accepted ledger，且同一 subject
  不可重複送審。
- Budget 口徑：R5 timeout 的實耗 wall **2,400.068s** 已計入 `DEFECT-TREND.tsv` cumulative wall；
  token 因 runner 未回傳記為 0；重啟/重送不重置 cumulative 數字。
