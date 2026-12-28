# Seat 2 (Claude Code) — 隔離試跑收據

- 產生時間：`2026-12-28T12:42:57Z`
- run_id：`seat2-20261228T124249Z`
- 總結狀態：`SEAT2_READY_EXCEPT_ORCA_OWNER_OPEN`
- 宣稱上限：`LOCAL_TRIAL_EVIDENCE_ONLY`（`host_authenticity_verified=false`）

## 白話摘要

第二席簡易基礎已就緒：Claude Code 2.1.314 經 OpenCode Go anthropic 端點跑 DeepSeek V4.1 Flash 1214（所有模型槽全釘 deepseek-v4.1-flash；金鑰僅自使用者環境變數 OPENCODE_API_KEY 於執行時注入、未落檔），穩定版 AES 1.1.2 四組 tree 指紋全數相符並以唯讀薄適配掛載（掛載收據已落盤），隔離 headless 唯讀試跑成功回傳探針且未改檔；目前唯一卡點是 Orca 桌面 App 尚未開啟，依邊界本席未啟動也未搶前景，Manual＋唯讀 profile 已備妥靜態驗證通過，待 Owner 開啟 Orca 後按 orca/ORCA-OWNER-OPEN.md 套用並做 live 派工驗證；試跑收據落盤即停，未擴張艦隊、未接 GENIE、未結 P0 案。

## 版本／模型／指紋申報

| 項目 | 申報值 |
|---|---|
| Claude Code | `2.1.314` |
| Node / npm / Python | `v24.19.0` / `11.17.0` / `3.12.16` |
| AES / AMBP / profile | `1.1.2` / `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion` / `aes-joint` |
| Orca CLI / App 觀測 | `1.4.321` / `not_running` |
| 模型 id | `deepseek-v4.1-flash`（DeepSeek V4.1 Flash 1214） |
| canonical id | `deepseek/deepseek-v4.1-flash-1214` |
| Claude Code modelUsage keys | `['deepseek-v4.1-flash']` |
| 金鑰環境變數 | `OPENCODE_API_KEY` present=True user_scope=True |
| Secret scan | ok=True files=1019 |

### AES 1.1.2 四組 tree 指紋

| 元件 | 版本 | 檔案數 | tree canonical SHA-256 | 掛載路徑 |
|---|---|---|---|---|
| `aes` | `1.1.2` | 766 | `ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c` | `mount/aes-stable-1.1.2/aes` |
| `ckrs` | `0.9.0` | 58 | `c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072` | `mount/aes-stable-1.1.2/ckrs` |
| `pa-ases-blueprint-compiler` | `0.6.1` | 60 | `058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119` | `mount/aes-stable-1.1.2/pa-ases-blueprint-compiler` |
| `pa-ases-fde-stack` | `0.5.1` | 62 | `00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b` | `mount/aes-stable-1.1.2/pa-ases-fde-stack` |

- adapter sha256：`10efa3da8f128035a2996f50f587d14e4c7842a402b68de81ca6cc4559c40ce2`
- pins sha256：`58693b25dcbcddd2fabdefac78f394147a8ef2d87c2efc55bf666a4b556b2309`
- mount receipt sha256：`b060945d988b11b74a3676638bac053276137924e6a9830a3b6cc82ee1191d1d`

## 六項逐項結果

| 項目 | 結果 | 摘要 |
|---|---|---|
| V1_TOOLCHAIN 工具鏈版本（Claude Code CLI / Node / npm / Python） | **PASS** | checks 4/4 |
| V2_GO_ENDPOINT_1214 OpenCode Go 端點、1214 模型目錄與 usage（金鑰僅環境變數） | **PASS** | checks 10/10 |
| V3_CLAUDE_CONFIG Claude Code 設定不變量（Go 端點、1214 全釘、env-only 金鑰、唯讀 profile） | **PASS** | checks 8/8 |
| V4_AES_MOUNT AES 1.1.2 穩定版薄適配、四組指紋與掛載收據 | **PASS** | checks 10/10 |
| V5_ORCA_PROFILE Orca Manual＋唯讀 profile（靜態；live 待 Owner 開啟） | **BLOCKED_OWNER_MUST_OPEN** | checks 5/5 |
| V6_ISOLATED_TRIAL 隔離試跑：Claude Code headless 經 Go 1214（唯讀＋隔離目錄） | **PASS** | checks 8/8 |

### 逐項檢查明細

#### V1_TOOLCHAIN — PASS

- [x] `claude_cli_executable` — exit=0 version=2.1.314
- [x] `node_executable` — v24.19.0
- [x] `npm_executable` — 11.17.0
- [x] `python_executable` — 3.12.16

#### V2_GO_ENDPOINT_1214 — PASS

- [x] `opencode_api_key_present_in_process_env` — presence only; value not recorded
- [x] `opencode_api_key_is_user_env_var` — HKCU\Environment value equals process env (value not recorded)
- [x] `go_models_http_200` — status=200
- [x] `model_id_present` — deepseek-v4.1-flash
- [x] `model_display_name_1214` — DeepSeek V4.1 Flash 1214
- [x] `model_canonical_id_1214` — deepseek/deepseek-v4.1-flash-1214
- [x] `model_limits_declared` — context=1000000 output=384000
- [x] `go_usage_http_200` — status=200
- [x] `usage_three_meters_present` — rolling=8%/ok, weekly=36%/ok, monthly=61%/ok
- [x] `v2_outputs_no_secret` — leaks=0

#### V3_CLAUDE_CONFIG — PASS

- [x] `static_validator_pass` — exit=0 ok=True checks=83
- [x] `wrapper_showconfig_main` — exit=0 ok=True model=deepseek-v4.1-flash profile=profile token_source=env:OPENCODE_API_KEY
- [x] `wrapper_showconfig_readonly` — exit=0 ok=True model=deepseek-v4.1-flash profile=profile-readonly token_source=env:OPENCODE_API_KEY
- [x] `templates_enforce_go_endpoint_and_all_1214_pins` — model=deepseek-v4.1-flash base=https://opencode.ai/inference/go/anthropic pins_ok=True
- [x] `templates_byte_equal_profiles` — profile and profile-readonly copied from templates
- [x] `readonly_profile_denies_write_and_shell` — defaultMode=plan allow=['Glob', 'Grep', 'Read'] deny_count=8
- [x] `wrapper_maps_env_key_in_process_only` — wrapper references OPENCODE_API_KEY and maps to process env only
- [x] `claude_dir_no_secret_value` — matches=0

#### V4_AES_MOUNT — PASS

- [x] `verify_before_ok` — exit=0 ok=True files=946
- [x] `fingerprint_aes` — files=766 sha=ef84538f0221c81da28f1a47d428695dbae007b61964df5853a52ed3065b474c
- [x] `fingerprint_ckrs` — files=58 sha=c706764ea6d972299a78c26dbc660e1d621074568295a43642af4edfa97ab072
- [x] `fingerprint_pa-ases-blueprint-compiler` — files=60 sha=058dedbff0067ac82be0086b857e8a5f86902056060e532e4b73190dca004119
- [x] `fingerprint_pa-ases-fde-stack` — files=62 sha=00312fa878ffe767e8f3094e6295ce5919db20211d6669889d1a64af33bb850b
- [x] `verify_after_ok_mount_unchanged` — exit=0 files_before=946 files_after=946
- [x] `aes_version_1_1_2` — version=1.1.2 ambp=2026.12.26-r20-ckrs-0.9.0-fullstack-promotion
- [x] `doctor_ok_and_stable_mount_resolution` — doctor_ok=True ckrs_root=C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\ckrs pa_root=C:\Projects\Agent_Workspace\AES_Workspace\fleet\seat2-claude-code\mount\aes-stable-1.1.2\pa-ases-blueprint-compiler\src
- [x] `mount_receipt_present_and_valid` — status=STABLE_THIN_ADAPTER_MOUNT_VERIFIED components=4
- [x] `pins_json_matches_expected_four` — pins_sha256=58693b25dcbcddd2fabdefac78f394147a8ef2d87c2efc55bf666a4b556b2309

#### V5_ORCA_PROFILE — BLOCKED_OWNER_MUST_OPEN

- [x] `orca_static_validator_pass` — exit=0 static_ok=True checks=51
- [x] `orca_live_status_blocked_owner_must_open` — live_ready=False live_status=BLOCKED_OWNER_MUST_OPEN
- [x] `orca_require_live_gate_exits_3` — exit=3
- [x] `orca_profile_static_invariants` — Manual=Manual yolo=False args=['-ReadOnly', '--tools', 'Read'] allowed_tools=['Read']
- [x] `observed_orca_app_not_running` — app.running=False runtime.state=not_running

#### V6_ISOLATED_TRIAL — PASS

- [x] `claude_headless_exit_0` — exit=0 timed_out=False duration_s=4.871
- [x] `claude_json_result_success` — is_error=False subtype=success turns=2
- [x] `claude_returned_exact_probe_token` — result_len=29 matches=True
- [x] `claude_model_usage_is_1214_only` — modelUsage_keys=['deepseek-v4.1-flash']
- [x] `claude_permission_denials_none` — permission_denials=0
- [x] `isolated_workspace_unchanged` — before=['probe.txt'] after=['probe.txt']
- [x] `seat_profile_readonly_not_mutated_by_trial` — entries=['settings.json']
- [x] `trial_outputs_no_secret` — leaks=0

## 邊界與停點

- P0 施工／凍結證據未觸碰；未擴張艦隊、未接 GENIE、未結 P0 案。
- 全域 Codex 外掛快取已漂移（檔數 824/71/62/64 ≠ 穩定 pin 766/58/60/62），本席**未使用**；只使用封存於 `AES/gpt-upgrade-2026-12-26-v112` 的穩定版。
- 候選版 `aes-1.1.2-r23-20261227-plugin.zip` 未使用。
- Orca 未開啟：本席未執行 `orca open`、未啟動或聚焦 GUI；live 套用與派工待 Owner 開啟後依 `orca/ORCA-OWNER-OPEN.md` 辦理。
- 停點：試跑收據落盤即停；後續待 Owner 授權。

JSON 收據：`receipts/TRIAL-RECEIPT.json`；JIT 狀態：`harness/jit-state.json`。
