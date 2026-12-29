# AES 安裝刷新收據（p2 基線）

- Ticket：`AES-INSTALL-REFRESH-2026-12-29-01`
- Created (UTC)：`2026-12-29T09:56:24Z`
- 結果：`OK`
- 宣稱上限：`TEST_ENV_ONLY`；`host_authenticity_verified=false`；`public_release=false`；未遠端推送
- 基線：tag `v1.1.2-p2-20261229` / sealed commit `b21af0e…` / subject `34feeb09…` / AES zip sha256 `0ea19c24…` / AES tree `99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f`（901 檔）
- Receipt digest：`abb56f38e69eb6f1caa1547f16c5f1714e3d8d716d241ee53246ab58f4d60ea8`；JSON sha256：`3897a660873f735220fc9531e11fcde8045eb8fa4088e2bcc68d9e7119804a9e`

## 刷新前/後對照（Codex plugin cache）

| 元件 | 刷新前 build | 刷新後 build | 刷新前檔數 | 刷新後檔數 | 刷新後 tree_digest_files | 封存 pin 一致 |
|---|---|---|---|---|---|---|
| `aes` | r23-20261227 | p2-20261229 | 824 | 901 | `99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f` | PASS |
| `ckrs` | r23-20261227 | p1-20261228 | 71 | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | PASS |
| `pa-ases-blueprint-compiler` | r23-20261227 | r23-20261227 | 62 | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | PASS |
| `pa-ases-fde-stack` | r23-20261227 | r23-20261227 | 64 | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | PASS |

## seat2 掛載刷新

| 元件 | 刷新前 build | 刷新後 build | 檔數 | sealed tree | match |
|---|---|---|---|---|---|
| `aes` | r20-20261226 | p2-20261229 | 901 | `99b3255015e1de47f113c4da814b4fefbdad720c64a69305f021732ea980c74f` | PASS |
| `ckrs` | r20-20261226 | p1-20261228 | 59 | `656278032f96737084e482d6beb7125b9865e663371d252d5a2c99f9d0c32ed3` | PASS |
| `pa-ases-blueprint-compiler` | r19-20261226 | r23-20261227 | 62 | `dee0b7609436f6887766d2b2b3a7d5e567bc8727538a425a3d9803bb6d4d726a` | PASS |
| `pa-ases-fde-stack` | r19-20261226 | r23-20261227 | 64 | `4ad4f9ba3ad3786e88e442e8511a7a02373ddb5df4f3532f170c5a6ec6022594` | PASS |

## 回滾點

- `C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-29\rollback\r23-cache-20261229`（1021 檔；full_file_map_sha256 `c42e18244798f1a2fbb4fe4cd4b1dd365c5c936cec100e576bf8f3d08b4e871f`）
- `C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-29\rollback\r23-staging-20261229`；`C:\Projects\Agent_Workspace\AES_Workspace\evidence\install-refresh-2026-12-29\rollback\config.toml.before-r23-20261229`
- 還原演練（刷新前）ok：`True`；刷新後再驗 ok：`True`
- 回滾點收據：`evidence/install-refresh-2026-12-29/ROLLBACK-POINT.json`

## 驗證結果

- Codex 官方 `plugin remove` + `plugin add` 四元件：CLI 收據 `codex-plugin-cli-receipts/`；config 前後 sha 相同：`True`
- `codex plugin list --json --marketplace aes-fullstack-v112-20261226`：四元件 installed+enabled = `True`
- cache 四元件 buildRevision 讀回：aes `p2-20261229`、ckrs `p1-20261228`、PA compiler `r23-20261227`、FDE `r23-20261227`；指紋核對 `True`
- AES `doctor` ok=`True` exit=`0`；`version` ok=`True` exit=`0`
- 全新 session 冒煙：`True`；`codex debug prompt-input`（不呼叫模型）看到四個 plugin skills = `True`；唯讀指令 `aes p2 examples --format json` ok=`True`
- seat2 adapter `verify` ok=`True`（1086 檔）、`version` ok=`True`、`doctor` ok=`True`；MOUNT-RECEIPT `STABLE_THIN_ADAPTER_MOUNT_VERIFIED`
- 三地處置：seat2 `REFRESHED_TO_P2_BASELINE`；VM Muse `UNREACHABLE_UNVERIFIED` 另列、不宣稱一致；`all_three_same_version=false`

## 殘餘落差（誠實列清）

- VM Muse remote site: UNREACHABLE_UNVERIFIED; no authorized remote channel; parity NOT claimed; separately listed in THREE-SITE-DISPOSITION.json
- pre-existing stale marketplace [marketplaces.pi-oaea-local] in C:/Users/user/.codex/config.toml points to a missing path; plugin list works with --marketplace filter, but unqualified plugin list / marketplace list fail; left untouched (out of scope, separate owner-authorized cleanup)
- aes version/doctor output strings still carry ambp_revision r20 / construction_revision r23 from the sealed p2 baseline; p2 identity is established by buildRevision p2-20261229 + tree 99b32550… (not a regression)
- rollback artifacts (r23 cache/staging backups, seat2 r20 mount backup) are intentionally retained under evidence/install-refresh-2026-12-29/rollback and fleet/seat2-claude-code/rollback
- doctor intent_fidelity is ok=null/UNVERIFIED_LEGACY when no --intent-ledger is passed (expected legacy status; doctor overall ok=true; raw output preserved)
- fresh-session smoke used new-process codex debug prompt-input (no model API call) plus new Python processes against the installed cache and seat2 mount; a codex exec model turn was NOT run (offline read-only smoke, no model dependency)

## 停點

四元件 cache 讀回 p2 基線＋指紋一致＋doctor 綠＋新 session 冒煙收據＋回滾點可還原驗證＋收據落盤即停；下一階段（B 入帳）待 Owner 授權開新房。
