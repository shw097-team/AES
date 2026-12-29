# AES 安裝刷新收據（CB01 封存版 p2-20261229-cb01）

- Ticket：`AES-INSTALL-REFRESH-2026-12-30-CB01`
- Created (UTC)：`2026-12-29T17:04:16Z`
- 狀態：`COMPLETE_SECOND_SEAT_ACCEPT_BLOCKING_0`；`ok=true`
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`public_release=false`；未遠端推送
- 基線：tag `v1.1.2-p2-20261229`／P2 sealed commit `b21af0e…`／CB01 build `p2-20261229-cb01`／subject `70486e49…`（1134 檔）
- CB01 封存 ZIP：`AES/release/aes-1.1.2-p2-20261229-cb01-plugin.zip`；bytes `6786255`；sha256 `77036bef70549846a2c599da952fec54b3cf3a3d8ee50ead978992011e621119`；911 檔；tree `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6`；pin MATCH=`True`
- Receipt digest：`accf6d86cea41839a6b5bccf0eeba34286127fa3f10a253b555e2f092c2b2694`；JSON sha256：`ca6f2f97e078b1539da256f50cf22d4adc85351db8d76c8f21fb69d6871e9d33`

## 刷新前/後對照（Codex plugin cache，官方 remove+add 流程）

| 元件 | 刷新前 build | 刷新後 build | 前檔數 | 後檔數 | 刷新後 tree_digest_files | pin 一致 |
|---|---|---|---|---|---|---|
| `aes` | p2-20261229 | p2-20261229-cb01 | 901 | 911 | `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6` | PASS |
| `ckrs` | p1-20261228 | p1-20261228 | 59 | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | PASS |
| `pa-ases-blueprint-compiler` | r23-20261227 | r23-20261227 | 62 | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | PASS |
| `pa-ases-fde-stack` | r23-20261227 | r23-20261227 | 64 | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | PASS |

## seat2 掛載刷新

| 元件 | 刷新前 build | 刷新後 build | 檔數 | sealed tree | match |
|---|---|---|---|---|---|
| `aes` | p2-20261229 | p2-20261229-cb01 | 911 | `5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6` | PASS |
| `ckrs` | p1-20261228 | p1-20261228 | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | PASS |
| `pa-ases-blueprint-compiler` | r23-20261227 | r23-20261227 | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | PASS |
| `pa-ases-fde-stack` | r23-20261227 | r23-20261227 | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | PASS |

- seat2 mount 總檔數：`1096`；MOUNT-RECEIPT：`STABLE_THIN_ADAPTER_MOUNT_VERIFIED`；global cache drift=`False`

## 回滾點

- cache 備份：`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01\rollback\cache-p2-20261229`（p2-20261229 四元件；1086 檔）
- staging 備份：`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01\rollback\staging-p2-20261229`；seat2 mount 備份：`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01\rollback\seat2-mount-p2-20261229`；pins：`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01\rollback\seat2-pins.before-cb01.json`；config：`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-30-cb01\rollback\config.toml.before-cb01`
- 隔離還原演練（刷新前）：`True`；刷新後演練：`True`（還原 p2-20261229、功能 version/doctor 綠、回滾點保留、live 仍 cb01）

## 驗證結果

- (a) plugin list 四元件 installed+enabled：`True`
- (b) cache 四元件 buildRevision 讀回（aes=`p2-20261229-cb01`）：`True`
- (c) 安裝樹指紋對 pin 全等（aes 911 檔／`5f601f94cebe6c37e74df7481aff36a1cf9cad8112701ff0a72e4f5ddb518dd6`；其餘三元件既有 pin）：`True`
- (d) 安裝面 aes version/doctor 綠：`True`（doctor ok=`True` exit=0；version ok=`True` exit=0）
- (e) 全新 session 冒煙：`True`（codex debug prompt-input 四 plugin skills 標記全 true；p2 examples ok=`True`）；安裝面 harness admit-repair trip：ok=`True`、exit=3、code=`CIRCUIT_BREAKER_TRIPPED`、state_mode=`TRIPPED`、reasons=`['CONSECUTIVE_INSTANCE_REPAIRS_NO_BLOCKING_DROP', 'SAME_BLOCKING_ID_GE_3_ROUNDS']`、harness 為安裝樹=`True`
- (f) 回滾演練（隔離還原）通過、回滾點保留：`True`
- (g) 第二席 fresh-context 審查 blocking 0：`true`（verdict=`ACCEPT`、blocking_count=0；收據 `second-seat/SECOND-SEAT-REVIEW.json` sha256 `392f01c24ae2924ba355e510eb30236f460643721065f093160e5606136a52a3`；same-model fresh-context，非跨家族、非 Owner 副署）

## 第二席 fresh-context 審查

- (g) 第二席 fresh-context 審查 blocking 0：`true`（verdict=`ACCEPT`、blocking_count=0；收據 `second-seat/SECOND-SEAT-REVIEW.json` sha256 `392f01c24ae2924ba355e510eb30236f460643721065f093160e5606136a52a3`；same-model fresh-context，非跨家族、非 Owner 副署）

## 殘餘落差（誠實列清）

- VM Muse remote site: UNREACHABLE_UNVERIFIED; no authorized remote channel; parity NOT claimed; separately listed in THREE-SITE-DISPOSITION.json
- pre-existing stale marketplace [marketplaces.pi-oaea-local] in C:/Users/user/.codex/config.toml points to a missing path; left untouched (out of scope, separate owner-authorized cleanup); plugin list uses --marketplace aes-fullstack-v112-20261226 filter
- aes version/doctor output strings still carry ambp_revision r20 / construction_revision r23 from sealed payload; cb01 identity is established by plugin.json buildRevision p2-20261229-cb01 + 911 files + tree 5f601f94…
- board card 48/60 surfaces and Muse reports NOT LOCATED on authorized disk -> UNVERIFIED_NOT_LOCATED; Owner acceptance fact recorded from Owner ticket 60 statement only
- T11/T12 standing authorizations were invalidated by the CB01 subject change and are NOT reused
- AES git working tree already carried CB01 uncommitted changes before this ticket (86 porcelain entries; HEAD 5556779…); this ticket wrote nothing under AES/** and left sealed bytes untouched
- fresh-session smoke used new-process codex debug prompt-input (no model API call) and new Python processes against the installed cache; a model-turn codex exec was NOT run
- rollback artifacts (p2-20261229 cache/staging/seat2-mount backups) are intentionally retained under evidence/install-refresh-2026-12-30-cb01/rollback

## 停點

本票四段授權內：安裝面刷新、回滾點、收據、CURRENT-STATUS 更新；不施工新功能、不改封存、不重封存、不上推發布；宣稱上限 `TEST_ENV_ONLY`。
