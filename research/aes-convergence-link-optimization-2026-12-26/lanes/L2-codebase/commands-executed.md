# L2-codebase 執行過的唯讀命令（2026-12-26）

環境：Windows PowerShell；工作目錄 `C:\Projects\Agent_Workspace\AES_Workspace`。
全程唯讀；寫入僅限 `research\aes-convergence-link-optimization-2026-12-26\lanes\L2-codebase\`。
執行後 `git -C AES status --short`、`git -C AES-CKRS status --short`、`git -C AES-PA-ASES status --short` 皆為空。

## A. 基準與版本

| # | 命令（摘要） | 結果 |
|---|---|---|
| 1 | `git -C ...\AES log -3 --oneline`；`git -C ...\AES status --short`；`git -C ...\AES rev-parse HEAD` | HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`；status 空（clean） |
| 2 | `git -C ...\AES-CKRS log -1 --oneline`；`git -C ...\AES-CKRS describe --tags --exact-match`；`git -C ...\AES-CKRS status --short` | `b6f53da release: CKRS 0.9.0 GPT upgrade primary release`；tag `v0.9.0`；clean |
| 3 | `git -C ...\AES-PA-ASES log -1 --oneline` | `fa3b463 r19(review): make delivery install long-path safe on Windows` |
| 4 | `Get-Content ...\AES-CKRS\plugin-dist\ckrs\plugin.json`；`Select-String ...\ckrs_runtime\__init__.py -Pattern '__version__'` | version `0.9.0`、buildRevision `r20-20261226`、`__version__ = "0.9.0"` |
| 5 | `(Get-Content ...\codex-local-plugins\fullstack-v112-20261226\aes\plugin.json \| ConvertFrom-Json)` | name `aes`、version `1.1.2`、buildRevision `r20-20261226` |
| 6 | PowerShell 迴圈比較 repo vs `codex-local-plugins\fullstack-v112-20261226\aes\runtime` 每個檔 `Get-FileHash -Algorithm SHA256` | `src\aes` 51/51 相同、`scripts` 32/32 相同、`AMBP\r20` 62/62 相同；installed 無 `tests\` |

## B. 結構盤點（Select-String / Get-Content）

| # | 命令（摘要） | 結果 |
|---|---|---|
| 7 | `Select-String -Path AES\src\aes\cli.py -Pattern 'add_parser\(\|^def \|^class '` | 26 個主命令 parser；`build_parser` 152；`_dispatch` 589；`main` 1095 |
| 8 | `Select-String -Path AES\src\aes\full_scope.py -Pattern '^def \|^class '` | `validate_snapshot_manifest` 97、`register_evidence` 353、`validate_scope_contract` 393、`validate_oracle_lock` 556、`evaluate_execution` 906、`evaluate_mission_files` 1662、`validate_fsar_findings` 1755 等 |
| 9 | `Select-String -Path AES\src\aes\orchestrator.py -Pattern '^def '` | 含 `activate` 111、`issue_ticket` 367、`issue_grant` 481、`verify_grant` 597、`record_result` 831、`record_delegation` 1336、`merge` 927、`verify_accept` 1048 |
| 10 | `Select-String -Path AES\src\aes\jit_v1.py -Pattern '^def \|^class '`；`Select-String -Pattern 'NATIVE_SCHEDULER_OWNER'` | `NATIVE_SCHEDULER_OWNER = "NATIVE_CODEX"`（40），使用於 630、679 |
| 11 | `Select-String -Path AES-CKRS\plugin-dist\ckrs\scripts\ckrs_runtime\jit.py -Pattern '^def \|^class '` | `cmd_jit_init` 192、`cmd_jit_status` 269、`cmd_jit_advance` 306、`register` 476 |
| 12 | `Get-ChildItem -File AES\src\aes \| Select-String -Pattern 'codex\|\.codex'` | 命中 `binding_v1.py:134`、`child_runtime.py:286,331`、`host_adapter.py` 多行、`jit_v1.py:10-11,40`、`orchestration.py:144-160,778-781`、`tools_v1.py:89` 等 |
| 13 | `Select-String -Path AES\src\aes\orchestration.py -Pattern ...` + `Get-Content -Skip 119 -First 125` | `_observe_local_processes` 142-168、`probe_host` 171-236、`_validate_host_receipt` 737-782（codex 命令路徑檢查 774-781） |
| 14 | `Get-Content AES\src\aes\orchestration.py -Skip 735 -First 80` | 同上細節 |
| 15 | `Select-String -Path AES\src\aes\host_adapter.py -Pattern '^def \|^class \|^[A-Z_]+ ='` | `id 19-31`、`parse_raw_export` 80、`build_native_binding` 114、`verify_native_binding` 221、`build_raw_export` 271 |
| 16 | `Select-String -Path AES\src\aes\evidence.py -Pattern '^def \|^class '` | `build_manifest` 98、`verify_manifest` 139、`verify_remote_readback` 278 |
| 17 | `Select-String -Path AES\src\aes\full_scope.py -Pattern 'advisory_findings\|blocking_findings\|validate_fsar_findings'` | 只有 1350-1351、1478-1479、1755（定義） |
| 18 | `Get-ChildItem -Recurse -File -Include *.py -Path AES \| Select-String -Pattern 'validate_fsar_findings'`（排除 data dirs 的等價掃描） | 僅 `src\aes\full_scope.py:1755` 與 `tests\test_ambp_r11_upgrade.py:628,631` |
| 19 | `Select-String -Path AES\src\aes\policy...` 等價：`Get-ChildItem ... \| Select-String -Pattern 'fuzz\|hypothesis\|property[-_ ]based\|circuit-break\|same-family\|severity\|熔斷\|同族\|嚴重度'` | 僅 governance_v1 severity、`v1_audit.py:75`、`tests\r16_contract_helpers.py:109`、`v1\tests\test_req_121_negative.py:74-75` |
| 20 | `Select-String -Path AES\src\aes\plan_registry.py -Pattern '^def '` + `Get-Content -Skip 329 -First 75` | `_invalidated_tasks` 321-339（BFS）、`revise_plan` 342（affected/unaffected 388-450） |
| 21 | `Select-String -Path AES\src\aes\round_guard.py -Pattern ...` | `init` 213（max_rounds 1..3）、`rounds_used >= max_rounds` 328、strategies 表 139-145 |
| 22 | `Select-String -Path AES\src\aes\full_scope.py -Pattern 'FULL_SCOPE_ACCEPTED\|mission_accepted'` | 1301/1304/1331 fail-closed、1653 FULL_SCOPE_ACCEPTED |
| 23 | `Get-Content AES\src\aes\full_scope.py -Skip 1454 -First 105`；`-Skip 1754 -First 36` | FSAR 驗證 1446-1526；`validate_fsar_findings` 1755-1789 |
| 24 | `Get-Content AES\src\aes\release_gate_r16.py -Skip 283 -First 190`；`-Skip 177 -First 108` | `evaluate_release_gate` 284-445；`_validate_r17_evidence` 178-211；`_validate_cr_and_acceptance` 214-257；`_validate_closure_receipt` 260-281 |
| 25 | `Select-String -Path AES\src\aes\release_gate_r16.py -Pattern 'full-scope\|fsar\|acceptance-result\|ledger\.json\|snapshot'` | 只命中 `:208`（軸名字串） |
| 26 | `Get-Content AES\src\aes\evidence.py -Skip 95 -First 180` | build_manifest 98-136、verify_manifest 139-275 細節 |
| 27 | `Get-Content AES\src\aes\cli.py -Skip 944 -First 66`、`-Skip 866 -First 78`、`-Skip 700 -First 22` | dispatch 對應行（orchestrate 859-941、research 942-959、evidence-v2 960-980、manifest 1004-1007） |
| 28 | `Get-Content AES\src\aes\cli.py -Skip 274 -First 102` | orchestrate 16 子命令參數定義 275-367 |
| 29 | `Get-Content AES\src\aes\orchestrator.py -Skip 110 -First 165`、`-Skip 830 -First 86`、`-Skip 1047 -First 120` | activate 必備檢查 140-188；record_result 831-911；verify_accept 1048-1090 |
| 30 | `Get-Content AES\src\aes\orchestrator.py -Skip 596 -First 112` | verify_grant 669、708（exit_code） |
| 31 | `Get-Content AES\src\aes\effects_v2.py -Skip 240 -First 40` | `reconcile_effect` 241-262（evidence_ref 只存字串） |
| 32 | `Get-Content AES\src\aes\research_adapter.py -Skip 76 -First 100`、`-Skip 361 -First 150`、`-Skip 489 -First 9` | create_request（brief/jit-init）77-170；collect_handoff 362-505；handoff 重放 490-496 |
| 33 | `Select-String ... \ckrs_v050_bridge.py -Pattern 'jit_state\|REQUIRED_DONE_NODES\|...'` | 21-23、65-127、402-404、487-494、515-533 |
| 34 | `Get-Content AES\src\aes\knowledge_v1.py`；`Get-ChildItem ... \| Select-String -Pattern 'knowledge_v1\.'` | shim 13 行；無 src/scripts 執行期 caller；只有 `r16_installed_only_e2e.py:205` 與測試 |
| 35 | `Get-Content AES\AMBP\r20\validation\validate_r20_negative.py`（全檔 238 行） | OUT 16、_write 31-33、temp 185-187、detail 211-216、_write(OUT,doc) 228 |
| 36 | `Get-Content AES\AMBP\r20\validation\validate_r20.py`（全檔 219 行） | validate 50-200、main 203-215；r19/r20 tree digest 110-123；CKRS pin 161-170；sys.path 126-130 |
| 37 | `Get-Content AES\scripts\full_scope_gate.py`（全檔 284 行） | subject_digest 46-68；cmd_build 71-114；cmd_run 117-225（迴圈 151-195、pytest 163）；cmd_finalize 228-254 |
| 38 | `Get-Content AES\scripts\secret_scan.py`（全檔 133 行） | TOKEN_PATH 19、rglob 76、zip 82-102、ok 123、out 127、exit 3 129 |
| 39 | `Get-Content AES\scripts\release_gate_r16.py`（全檔 41 行） | wrapper 16-37 |
| 40 | `Get-Content AES\.github\workflows\validate.yml`；`aes-global-p8-candidate.yml` | validate.yml pytest 43、verify-manifest 26、doctor 45 |
| 41 | `Get-Content AES\pyproject.toml` | testpaths 19、pythonpath 20、addopts 21、dependencies 10 |
| 42 | `Get-Content AES\AGENTS.md`（前 70 行）、`HANDOFF.md`、`README.md`、`CLOSEOUT.md` | 規則 8 在 AGENTS:25；HANDOFF:39-41；驗證區塊 README 49-60、AGENTS 39-51、HANDOFF 22-32 |
| 43 | `Get-Content AES\src\aes\binding_v1.py -Skip 124 -First 32`；`child_runtime.py -Skip 274 -First 30`；`tools_v1.py -Skip 78 -First 25` | `_find_cache_dir` 133-148（~/.codex）；`_cache_plugin_roots` 285-300；R12_NAMED_UNION 89 |
| 44 | `Get-Content AES\src\aes\intent_audit_v1.py -Skip 239 -First 66`、`-Skip 305 -First 75` | destructive_gap 242-245；run_final_audit 316-400；無 src/scripts caller（grep） |
| 45 | `Get-Content AES\evidence\r20\full-scope\fsar-review.json`（前 80 行＋ConvertFrom-Json key 列表） | advisory_findings 6、blocking_findings 0、verdict ACCEPT、reviewer_context_id、isolation_mechanism 等 |
| 46 | `Get-Content AES\evidence\r20\full-scope\acceptance-result.json`、`run-summary.json`、`binding.json` | ok=true、mission_accepted=true、cases=87、failed=[]、subject_files=911 |
| 47 | `Get-Content AES\evidence\r20\delivery\release-gate.json`；secret-scan / installed-e2e summary 解析 | decision=RELEASE_GRANTED_LOCAL_TEST_ENV_ONLY errors=[]；files_scanned=9438 zip_members=6071 findings=0 exact=CHECKED；installed-e2e ok=true |
| 48 | PowerShell `ConvertFrom-Json` 統計 `R20-GAP-REGISTER.json` / 三個 lane findings / register 集合差 | register 37、lane 10+15+12=37、missing/extra 皆空、status 全同字串、severity critical2/high19/medium11/low3/INFO2 |
| 49 | `Get-Content AES\AMBP\r20\evidence\R20-SELF-CHECK.json` 等 | r20_tree_file_count=59、errors=[]、status PASS |
| 50 | `Get-ChildItem ... \| Select-String -Pattern 'GAP-REGISTER\|gap_register'`（src/scripts/tests/v1） | 僅 intent_audit_v1:344,347 與 v1 test r17 |
| 51 | `Select-String ... validate_r20.py -Pattern 'GAP\|NEGATIVE-TESTS\|AUDIT-REPORT'` 等價全檔閱讀 | 無命中（negative tests 僅出現在 mirror 排除清單 118-119） |
| 52 | `Select-String ... build_gpt_release.py -Pattern 'RELEASED_V1_1_2\|R20-CLOSURE-RECEIPT'` 等 | build_gpt_release 72,125,159,178；`__init__.py:16`；`orchestration.py:380-381`；無 CLOSURE-RECEIPT writer |
| 53 | `Get-ChildItem -Recurse -File AES\evidence\r20 \| Where-Object { $_.FullName -match 'security\|delivery\|remote\|installed' }` | 列出 security/secret-scan.json、delivery/release-gate.json、installed-e2e/summary.json、remote/* 等 |
| 54 | `Get-ChildItem -Recurse -File AES\evidence\r20 -Include *.sqlite,*.db,*.sqlite3` 與 grep `jit-advance\|orchestrate grant\|verify-grant\|jit_advance` | 空、0 命中 |

## C. 實際執行的受控程式（唯讀）

| # | 命令 | 結果 |
|---|---|---|
| 55 | `$env:PYTHONDONTWRITEBYTECODE='1'; $env:PYTHONUTF8='1'; $env:PYTHONPATH="$PWD\src"; python -B -m aes --help`（實際以 `python -B -m aes --help`） | exit 0；列 26 主命令與說明 |
| 56 | `python -B -m aes orchestrate grant --help` | exit 0；只列 metavar，無說明 |
| 57 | `python -B -m aes orchestrate grant` | exit **2**；JSON `{"ok":false,"error":{"code":"BAD_ARGUMENTS","message":"the following arguments are required: --state, --ticket"}}` |
| 58 | `python -B -m aes nope` | exit **2**；`BAD_ARGUMENTS` |
| 59 | `python -B -m pytest -p no:cacheprovider --collect-only -q tests`（cwd=AES） | 收集 **300** |
| 60 | `python -B -m pytest -p no:cacheprovider --collect-only -q v1/tests`（cwd=AES） | 收集 **257** |
| 61 | `python -B -m pytest -p no:cacheprovider --collect-only -q v1/tests tests` | 收集 **557** |
| 62 | `python -B -m pytest -p no:cacheprovider --collect-only -q`（不帶路徑，等同 CI） | 收集 **300** |
| 63 | `python -B -m pytest -q -p no:cacheprovider --collect-only tests`（cwd=`AES-CKRS\plugin-dist\ckrs`） | `73 tests collected` |
| 64 | `python -B AMBP\r20\validation\validate_r20.py --root .`（不帶 `--out`；cwd=AES） | exit 0；`ok=true status=PASS errors=[] counts=159/238/315/159 r20_tree_file_count=59`；之後 `git status --short` 仍空 |

## D. 明確未執行（避免破壞或超出唯讀）

- `AMBP\r20\validation\validate_r20_negative.py`（會 `_write(OUT, doc)` 原地覆寫封存 `R20-NEGATIVE-TESTS.json`，ADV-1）。
- `scripts\full_scope_gate.py run/finalize`、`scripts\release_gate_r16.py`、`scripts\secret_scan.py`、`verify-manifest`、`build_gpt_release.py`、`verify_release_readback.py`（會寫收據或非必要重跑）。
- 全套 `pytest`（依指示唯讀不重跑；只做 `--collect-only`）。
- 任何對 `AES` / `AES-CKRS` / `AES-PA-ASES` 的寫入（僅在 `lanes\L2-codebase\` 建檔）。

## E. 交付檔案寫入（本 lane 唯一寫入）

- `research\aes-convergence-link-optimization-2026-12-26\lanes\L2-codebase\REPORT.md`
- `research\aes-convergence-link-optimization-2026-12-26\lanes\L2-codebase\source_map.json`
- `research\aes-convergence-link-optimization-2026-12-26\lanes\L2-codebase\commands-executed.md`（本檔）
- `research\aes-convergence-link-optimization-2026-12-26\lanes\L2-codebase\measurements.json`
