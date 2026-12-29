# 第二席 fresh-context 獨立審查｜票60 AES 安裝版刷新至 cb01 封存版

- **Ticket**: `AES-INSTALL-REFRESH-2026-12-30-CB01`
- **Reviewed (UTC)**: `2026-12-29T17:16:46Z`
- **Reviewer**: fresh-context subagent（same-model；非跨家族，非 Owner 副署）
- **Verdict**: **ACCEPT**
- **Blocking count**: **0**
- **Claim ceiling**: `TEST_ENV_ONLY`；`host_authenticity_verified=false`

## 結論

本人僅依磁碟原件與獨立重算，完成 10 項審查；所有驗收承載收據、規格指紋、回滾備份、CURRENT-STATUS 狀態與邊界宣稱均與磁碟相符。沒有 blocking finding。存在一項非阻擋性的 pre-finalization manifest 註記（NB-01，見下），不影響任何技術指紋或驗收結論。

## 獨立重算／親跑關鍵數字

### 1. 封存 ZIP

- Path：`AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip`
- bytes=`6,786,255`；sha256=`77036bef70549846a2c599da952fec54b3cf3a3d8ee50ead978992011e621119`
- entries=`911`；剝 `aes/` 後 `tree_digest_files`=`5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6`
- `canonical_tree_hash`=`f25037da6f689d9f10c6e639004ca4b9dd18644124dde22c52d155840e51ba31`
- `plugin.json`／`.codex-plugin/plugin.json`：`version=1.1.2`、`buildRevision=p2-20261229-cb01`

### 2. Cache 四元件（`C:\Users\user\.codex\plugins\cache\aes-fullstack-v112-20261226`）

| 元件 | files | tree_digest_files | canonical_tree_hash | buildRevision |
|---|---:|---|---|---|
| `aes` | 911 | `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6` | `f25037da6f689d9f10c6e639004ca4b9dd18644124dde22c52d155840e51ba31` | `p2-20261229-cb01` |
| `ckrs` | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | `a9f208eeece0cf5dd06f19081c8c202fa92bfc0ce55b538649d5aea20ee63fca` | `p1-20261228` |
| `pa-ases-blueprint-compiler` | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | `d5b94f2544d91d169b973a659813732a068042f6e0bffc98fdc4c222f90086fc` | `r23-20261227` |
| `pa-ases-fde-stack` | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | `43b7d012765d0e5ff984a841d7a7a5f9efb672579d93ef66d4bea2b4f2216c9f` | `r23-20261227` |

- 總檔數 `1,096`；`__pycache__`/pyc/其他多餘檔 `0`。
- cache 與 staging 四元件逐 bytes 相等；cache aes 與 ZIP members 逐 bytes 相等。

### 3. Staging 與 seat2

- staging `marketplace.json` sha256=`dc13bfc7d1f3ba0b9ab580b9a4c16ab15795414e4fe77a4ce4fce705d4edbad4`，與 `STAGING-CB01-VERIFY.json` 及 rollback 前版相同。
- seat2 mount 總檔數 `1,096`，四元件指紋同上；`pins.json` sha256=`bc8714ea7e4bb672a3778c1383f979e7f9c51566ebfa6d226f2d2da14395a8b3`，`build_revision=p2-20261229-cb01`、`total_files=1096`、aes=`911/5f601f94…`。
- `MOUNT-RECEIPT.json`：`ok=true`、`overall_status=STABLE_THIN_ADAPTER_MOUNT_VERIFIED`、`global_codex_cache.drift_detected=false`。
- 親跑唯讀 `python -B fleet/seat2-claude-code/aes-adapter/aes_thin_adapter.py verify`：exit `0`、`ok=true`、`observed_total_files=1096`、四元件 `match=true`、`unexpected_top_level_entries=[]`。

### 4. 官方流程與 config

- `codex-plugin-cli-receipts`：27 檔／9 組（4 組 remove+add + plugin-list-after）；9 組 exit 皆 `0`、stderr 皆 0 bytes、stdout JSON 皆有效。
- `plugin-list-after.json` 四元件 `installed=true` 且 `enabled=true`，與第 09 組 CLI stdout 一致。
- `raw/config.before.toml`、`raw/config.after.toml`、現 `C:\Users\user\.codex\config.toml`、rollback config 四者 byte-identical，sha256=`22ad8da976edcd7cfe0d804964e4416ba6e03cb8715b676a1e3c5bdd31f22895`。
- stale `pi-oaea-local`：前後 config 5 處引用相同；cache 31 檔，最新 mtime 為 `2026-12-03T16:32Z`；設定之 marketplace source path 不存在，維持未動。

### 5. 安裝面實跑、冒煙與熔斷

- `version`：exit `0`、`ok=true`、`version=1.1.2`；`doctor`：exit `0`、`ok=true`。
- doctor `ckrs_live_binding.ok=true`；`v1_live_bindings.ok=true`／`INSTALLED_CACHE_RESOLVED`，`ckrs_root` 與 `pa_root` 均解析至 cache 路徑。
- `codex-debug-prompt-input`（exit `0`，訊息建立時間 `2026-12-29T16:59:29Z`）實含四個 plugin skills：`aes:aes-workflow`、`ckrs:knowledge-search`、`pa-ases-blueprint-compiler:blueprint-compile`、`pa-ases-fde-stack:fde-assure`；`r3`–`r6` skill roots 均指向 cache。
- 安裝面 harness 路徑在 cache：sha256=`90c55b0a7b6b2ef6bb55f09160735e03abcb7ccf04304ab78a4ae929d049f859`，等於 ZIP 內 `aes/scripts/work_order_repair_harness.py`。
- 合成工單 `state.json` `mode=TRIPPED`（file sha256=`00f729eb8d4261dd977dd7613f1e7041a2180fa3b248bea1c6e10dd0afe6a893`）；trip event（sha256=`54bd2a0fd24fac0432ea4839424646299aa4e27d591402b30ee686ae01cc4e2b`）與 evidence bundle（sha256=`ca1c80d7d351afe59461d40498ec9ced5904f777eca6d3bab7a1e7d13e909b73`）存在。
- `admission-results/deny-trip.json`：exit `3`、`admission_allowed=false`、`action_executed=false`、`code=CIRCUIT_BREAKER_TRIPPED`、`state_mode=TRIPPED`；blocked target `applied/should-not-be-written.txt` 不存在。
- `module_probe` 三個路徑均在 cache `aes/1.1.2/runtime/src`，非 workspace `AES/src`。

### 6. 回滾點與演練

- `rollback/cache-p2-20261229`：1,086 檔／26,806,912 bytes；`full_file_map_sha256=39a7bd6f…`；`full_tree_digest_files=4e672097…`；aes=`901/99b32550…/p2-20261229`。
- `rollback/staging-p2-20261229`：1,087 檔／26,808,132 bytes；map=`c5dde914…`；tree=`470dd38e…`。
- `rollback/seat2-mount-p2-20261229`：1,086 檔／26,806,912 bytes；map=`5f629ea9…`；tree=`68fc681d…`。
- 三者指紋全等 `ROLLBACK-POINT.json` `live_before`；pins/config 備份 sha 亦相符。
- `tmp/t60_restore_drill_pre` 與 `tmp/t60_restore_drill_post` 均不存在；live cache/mount 仍為 cb01；`ROLLBACK-RESTORE-DRILL.json` 結論與磁碟一致。

### 7. CURRENT-STATUS

- `installed`：`build_revision=p2-20261229-cb01`、aes `911/5f601f94…`、seat2 `1,096`、pins sha 相符、`verify_ok=true`。
- `cb01_install_refresh_ref` 指向新收據：file sha256=`d66532a3da657e8a9fa967333bacec80f814a952b472fff92b5e70bf414572d7`；`receipt_digest=44093282339617cf0fdf8dd0fe85973a28ec8aa884a459f374f1dd16f8f3a6d5`，重算相符。
- `indicator_digest=a678d970b0cd176ce13d7167a04bbe82dbef334266b6adf71204b29698b2f227`，等於 body 去 `indicator_digest` 後 canonical JSON 之 sha256。
- `owner_acceptance=ACCEPTED`，來源字串為 `OWNER_TICKET_T60_STATEMENT_2026-12-30T00:20_ACCEPTED_TICKET48_CLOSURE`；明示非自簽、board surface `UNVERIFIED_NOT_LOCATED`。
- `standing_authorizations_effective=false`；T11/T12 `INVALIDATED_BY_SUBJECT_CHANGE_NOT_REUSABLE`。
- VM Muse 另列 `UNREACHABLE_UNVERIFIED`；`parity_claimed=false`、`all_three_same_version=false`；`THREE-SITE-DISPOSITION.json` digest 重算相符。

### 8. 邊界

- 封存 anchors 全部等於 `ROLLBACK-POINT.json` snapshot：ZIP `77036bef…`、CB01-CLOSURE `9bde706c…`、CB01-FREEZE-VERIFY `25bfdb71…`、seal readback `7cbc05d1…`、CLOSEOUT-REPORT `57778918…`。
- AES `HEAD=55567798311b5acc7dff3af5e009232a58eb5456`、porcelain 86 項與 snapshot 完全相同；AES-CKRS／AES-PA-ASES clean、HEAD 未變。
- AES（5,839 檔）、AES-CKRS（1,852）、AES-PA-ASES（1,799）、construction/AES-CB01（159）自 2026-12-30 00:30 local 起 mtime 變更檔數皆為 `0`。
- 本機 git remote refs/reflog 無本票後移動跡象（AES 最新 remote ref `origin/main` 為 `2026-12-28T20:35:44+08:00`，HEAD reflog 為 `2026-12-29T14:32:13+08:00`）；未連網驗外部 GitHub 狀態，列於限制。
- 版號維持 `1.1.2` / cb01；36 處 `claim_ceiling` 全為 `TEST_ENV_ONLY`；無 `public_release`/`published`/`remote_push_executed`/`production_release=true`。

### 9. 殘餘落差

收據列出的 8 項全數核對存在且與磁碟觀察一致：VM Muse UNVERIFIED、pi-oaea-local stale 未動、version string 仍 r20/r23、board/Muse UNVERIFIED_NOT_LOCATED、T11/T12 不沿用、AES 既有 86 項未 commit、smoke 未呼叫 model API（只產 prompt-input，無 assistant 回應）、rollback 備份保留。

## 非阻擋 finding

- **NB-01**：`RAW-RECEIPTS-MANIFEST.json` 目前是 P07 pre-finalization 版本：3,399 筆中 3,395 筆相符，4 筆管理／日誌檔在 manifest 產生後更新（`LOOP-LOG.md`、`receipts-run.log`、`TASK-LIST.md`、`TASKS.tsv`）。`scripts/08_finalize.py` 設計為最後重建此 manifest，屬 P08/P09 finalization 前正常中間態，不影響任何驗收承載證據。

## 誠實限制

1. 本人為 same-model fresh-context 審查員，非跨家族獨立單位，亦非 Owner 副署。
2. 僅做唯讀檢查；未重跑會寫入工單／暫存之 repair harness 或隔離還原演練，也未重跑官方 plugin remove/add；但已獨立重算所有指紋並親跑唯讀 adapter verify。
3. 未連線 GitHub 或 VM Muse；remote 未動之結論限於本機 git HEAD/status/remote-tracking refs/reflog 與 mtime，不能證明外部伺服器狀態。
4. 「smoke 未呼叫 model API」由 prompt-input 產物（僅 developer/user 訊息、無 assistant 輸出）與收據佐證；離線磁碟證據無法對任意網路行為作絕對證明。
5. Owner 接受票48結案僅依票60 Owner 原文入帳；看板卡面與 Muse 報告仍 `UNVERIFIED_NOT_LOCATED`。
6. 全部宣稱上限維持 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；無正式資格或公開發布宣稱。
