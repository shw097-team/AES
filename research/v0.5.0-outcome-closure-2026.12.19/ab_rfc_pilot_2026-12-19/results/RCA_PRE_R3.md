# 執行前 RCA：r1／r2 中止與 r3 修正

本文件記錄正式 pilot 評量前的 harness 故障、根因、修正與證據；r1/r2
沒有任何盲評分數，也不是被用來挑選結果的嘗試。

## 1. r1：封裝 bug，未建立任何 cell

- r1 在 protocol manifest 驗證後準備 homes，重用既有的
  `desktop-model-router`；driver 在 task loop 對 `router`（重用時為
  `None`）呼叫 `.poll()` 而中止。
- 未啟動任何模型 cell、未建立 task 輸出；`run-meta.json` 的
  `task_results` 為空、`credentials_removed_after_run=true`。
- 修正：task loop 僅在自己啟動 router 時檢查 `router.poll()`；重凍結
  manifest 後以新 run id r2 執行。

## 2. r2：Windows sandbox provisioning 污染，停止且不評分

### 現象

- S1-02 CKRS cell-01 `raw/stdout.jsonl` 含 4 次
  `Failed to create unified exec process: app runtime provisioning service
  is unavailable; refusing helper fallback`；模型放棄讀取工作目錄 RFC，
  以記憶回答（`last-message.txt` 自述 exec 工具無法啟動）。
- 同題 Native cell-02 也含 4 次相同 provisioning failure，但持續重試，
  之後成功讀取 `rfc6749.md` 並作答。
- S2-03 開跑後也出現 5 次 provisioning failure；因此在進入盲評前停止
  r2 整輪，並移除所有 child home 的 `auth.json`（已確認 0 個殘留）。

### RCA

1. 正式 runner 以 `codex.cmd`（npm CLI `0.164.0`）啟動 cell；
   `run_rfc_pilot.py` 初始 home config 只有 `[windows] sandbox = "elevated"`，
   未啟用 `prefer_mxc`／`windows_sandbox_service`，因此首個
   `exec_command` 走 legacy elevated provisioning 路徑；該服務在該時間窗
   間歇性拒絕，造成不同模型／分支的「是否重試」差異。
2. 早期小探針以 Python `["codex", ...]` 呼叫時，Windows PATH 先解析到
   WindowsApps 的 `codex.exe 0.178.0-alpha.5`，而非正式 runner 的
   `codex.cmd 0.164.0`；因此必須以相同 CLI 重做 probe。
3. 以實際 `codex.cmd 0.164.0` 的對照 probe：
   - baseline（只有 elevated）：1 次 provisioning failure，之後成功；
   - 加上 `prefer_mxc = true` + `windows_sandbox_service = true`：
     provisioning failures = 0、package-identity failures = 0，
     `last_message = PROBE_OK`。

### 修正（在 r3 拉格前完成並重凍結）

- 每格 child config 增加 `prefer_mxc = true` 與
  `windows_sandbox_service = true`（與宿主 app 的可用 MXC sandbox 路徑一致）；
- `run_rfc_pilot.py` 以實際 `codex.cmd` 先跑一次不計入測量的 runtime probe；
  要求 `ok=true`、無 provisioning／package-identity 錯誤才進 task cells；
- `aggregate_rfc_results.py` 掃描每格 raw stdout 的 infrastructure error
  markers，任何出現即 `validity_and_isolation` 失敗；
- `PROTOCOL.md`、`RUNNER.md` 更新後重新產生 protocol manifest；
- r3 是第一次具備完整可評分 cell 的 measured iteration。

## 3. 保留限制

- `prefer_mxc` 是 under-development feature flag，且此次只在本機
  Windows Codex 0.164.0 驗證；跨平台／其他 CLI 版本需重測。
- 兩 arm 均使用同一 CLI、config、sandbox、模型與 prompt 邊界；此環境修正
  不改變研究任務 prompt。
- 邏輯 `cwd`/`CODEX_HOME` 隔離仍不是 OS 安全邊界。
