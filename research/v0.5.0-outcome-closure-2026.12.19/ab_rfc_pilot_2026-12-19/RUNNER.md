# v0.5 RFC Pilot Runner

`run_fair_ab.py` 是 v0.5 單題隔離執行器：先驗證 prompt 插件版本、四格
CODEX_HOME、官方 CKRS 安裝樹與 Native 無 CKRS 條件，再以獨立
`codex exec` 執行；telemetry 由各格 rollout 讀取。

`run_rfc_pilot.py` 依 `tasks.json` 逐題呼叫 `run_fair_ab.py`：

- 啟動 loopback router（`127.0.0.1:10102`）；
- 每題準備 `native-01`、`ckrs-01` 兩個全新 home；
- 每格 child config 使用 `prefer_mxc = true` 與
  `windows_sandbox_service = true`，走宿主 app 相同的 sandbox helper；
- 正式拉格前先在獨立 scratch home 跑一次不計入測量的 runtime probe，
  確認 `exec_command` 成功且無 provisioning 錯誤；
- 把 4 份公開 RFC 複製到每格 `work/`（未改寫的種子檔不列為交付檔）；
- 先 `--check-only`，再執行兩臂；
- 執行後刪除所有複製的 `auth.json`，寫出 run-meta。

執行（需先由 repo 內的 `protocol-manifest.json` 凍結所有協議檔）：

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B research\v0.5.0-outcome-closure-2026.12.19\ab_rfc_pilot_2026-12-19\run_rfc_pilot.py
```

`CKRS_RFC_RUN_ID` 可指定新 iteration（預設 `r1`）；既有 run root 不會被覆寫。

後續步驟：

1. `audit_rfc_usage.py` 產生輔助 usage audit；
2. `prepare_rfc_judge_inputs.py` 產生盲化 judge input 與外部 mapping；
3. 2 位 fresh-context 裁判只讀 `judge_input/j1` 或 `j2`，把 JSON 分別存入
   `judges/j1_result.json`、`judges/j2_result.json`；
4. `aggregate_rfc_results.py` 解封並產生 `result.json` / `AB_RESULT.md`。

凍結／限制：

- 憑證只以程式複製到 child CODEX_HOME，執行後刪除；不輸出、不入庫。
- 邏輯 cwd/CODEX_HOME 隔離不是 OS 安全邊界。
- 不改 `protocol-manifest.json` 列出的檔案；要改動需新 iteration。
