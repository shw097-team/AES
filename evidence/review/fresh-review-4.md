# Fresh Review 4 — AES v0.2.0 升級候選（新 context 唯讀審查）

- Reviewer：Faraday（subagent `01a28dc0-5972-73a2-accd-33cd54c386de`；非作者；read-only；未修改任何檔案）。
- 審查快照：HEAD `1d96b512be033088b06f9cb802de890136b65f78`（AES v0.1.0 baseline）＋工作樹 v0.2.0 升級 diff（初審 59 files changed / 2784 insertions / 826 deletions）。
- 審查範圍：`src/aes/*`、`tests/*`、`AMBP/*`（含 sources/bundle/acceptance/CR/OpenSpec）、`scripts/e2e_demo.py`、`core/profile`、`core/contracts`、`README/AGENTS/docs`、evidence 與隔離邊界。
- 實跑（唯讀）：`python -B -m pytest -q -p no:cacheprovider`（初審 101 passed, 1 skipped）、`python -B -m aes doctor`（ok）、`python -B -m aes version`（0.2.0 / 2026.12.19-r2）、`verify-manifest`（初審 exit 1：manifest 尚未最終重建）、隔離檢查（無 forbidden import、PA/CKRS 原 repo clean）、唯讀 secret-scan 規則檢查（0 findings；但舊 receipt 未刷新）。

## 初審結論（Iteration 2 開始時）

**`FAIL` — 4 個 P1、9 個 P2、0 個 P0。**

| ID | Severity | 摘要 | 初審證據 |
|---|---|---|---|
| F01 | P1 | `round begin --activation` 可被淺驗收繞過：RoundGuard 只驗 kind/ok/aid/mode/digest 格式，未要求 profile/status 或 mode 對應非空 digest，activation_id 未綁 receipt 內容 | M2 `act_receipt` 全 null digest 仍成功 `begin` |
| F02 | P1 | Manifest verifier fail-open：listed∩excluded 可跳過 hash 又無 missing、manifest 自列同一路徑；`files_verified` 未扣 mismatch | `verify-manifest` 輸出 `files_verified=100` 但 `hash_mismatch=59`/`bytes_mismatch=54`；程式碼檢查確認 |
| F03 | P1 | AMBP r2 acceptance 不一致：`cases.tsv` 仍只有 AC-01..18 且寫 0.1.0/r1/77 tests/N<=5；sources 已有 26；測試把 `==19` 放寬為 `>=19` | `cases.tsv` 18 資料列；`sources.acceptance_cases`=26 |
| F04 | P1 | 文件宣稱 fresh-review-4/readback-v02/clean-clone-verify-v02 已存在與 manifest verify PASS，實際不存在/exit 1；LOOP-LOG 僅 Iteration 1；run TASKS 多為 TODO；secret-scan 為舊掃描 | `Test-Path` False；`verify-manifest` exit 1；secret-scan 98 files/08:51Z |
| F05 | P2 | M1 未強制單 lane（規格要求 M1 single lane） | M1 2 lanes 回 ok=true |
| F06 | P2 | Worktree 去重可被 trailing slash/`.` 別名繞過；`worktree_isolation_verified` 只是宣告 | `../wt` 與 `../wt/` 回 ok=true |
| F07 | P2 | CEE holdout 順序不完整：open 可在 trial 前；record 可在 open 後 | 程式檢查 |
| F08 | P2 | `synthetic_demo` 非 bool truthy 可繞過 NOT_PROVEN 強制 | 程式檢查 |
| F09 | P2 | 測試局部放寬：`status["holdout"]["opened"] == 1`（失去 sealed 期間仍 blind 保障）；cases `>=19` | git diff tests |
| F10 | P2 | profile 版本/plugin binding 未釘死（product_version/ambp_revision/bindings 可為任意非空字串） | 程式檢查 |
| F11 | P2 | CKRS bridge 型別不完整：`gate.run_binding` 非物件會 AttributeError；host_authenticity_verified 只拒 `is True` | 程式檢查 |
| F12 | P2 | E2E `bind-ckrs` parent digest 用 raw file SHA，與 activation 期待的 GoalCard.canonical_digest／canonical_digest(plan) 不同，無法被 activation 接受 | 唯讀計算 raw ≠ canonical |
| F13 | P2 | AMBP/README/GOAL/blueprint 03-04/CR/spec/README/AGENTS 仍有舊版本、77 tests、N<=5、AC-18 漂移；bundle packs 亦保留舊契約 | grep `0.1.0|r1|77 tests|N<=5|AC-AES-18` |

## Main 處置與回歸（Iteration 2 修補）

| ID | Disposition | 修補內容／新增測試 |
|---|---|---|
| F01 | FIXED | `round_guard._validate_activation_receipt` 要求 schema_version=1、profile=aes-joint、status=LOCAL_TEST_ENV_ONLY、created_at、host_authenticity_verified=false、mode 對應非空 digest（M1: plan+lane；M2–M4: goal+plan+lane+host），重算並比對 `activation_id=act-<canonical_digest>[:16]`；新增 `test_activation_receipt_rejects_null_digests_missing_fields_and_forged_id` |
| F02 | FIXED | `evidence.verify_manifest` 拒 `LISTED_AND_EXCLUDED:*` 與 `MANIFEST_SELF_LISTED:*`；listed 檔案仍做 hash/bytes；`files_verified` 扣除 missing/hash/bytes mismatch；新增 `test_manifest_rejects_listed_excluded_overlap_self_listed_and_miscount` |
| F03 | FIXED | AMBP `acceptance/cases.tsv` 重寫為 AC-AES-01..26（26 資料列）；`sources.json` AC-16 改「N<=3；v0.1.0 歷史 5-iteration log 另存」；測試精確要求 27 行與 AC-01..26；bundle 以 PA-ASES compiler 重編（新 digest `20125757cffa878e60c9fa45e7a8e08cab0c564a4f28223d1c01564de5a89152`） |
| F04 | FIXED（流程） | 本檔 `fresh-review-4.md`、新 secret scan、重建 manifest/verify、LOOP-LOG Iteration 2、run TASKS 更新、readback/clean-clone receipts 於 push 後寫入 `AES_Workspace/upgrade-2026.12.19-r2/delivery/`；文件不再提前宣稱未產生的證據；LOOP-REPORT/EVIDENCE-MAP 同步 |
| F05 | FIXED | `validate_activation` 對 M1 強制 `len(lanes)==1`（否則 LANE_COUNT）；新增 M1 單 lane 正測與 2-lane 負測 |
| F06 | FIXED | worktree 去重改 `posixpath.normpath` 正規化（trailing slash、`.`、重複 slash）；回傳新增 `worktree_isolation_basis="DECLARED_PLANNED_PATHS_ONLY_NOT_FILESYSTEM_ATTESTED"`；新增 `../wt` vs `../wt/` 負測 |
| F07 | FIXED | `record_trial` 拒 opened 後新增 trial；`open_holdout` 要求至少一筆 trial；維持 record 前 sealed（不提前開封）；新增 `test_open_holdout_requires_trial_and_record_rejected_after_open` |
| F08 | FIXED | `_validate_preregistration` 要求 `synthetic_demo`（若存在）為 bool；新增 `test_synthetic_demo_flag_must_be_bool` |
| F09 | FIXED | 恢復 `record 後 opened==0` 斷言（seal→record→open→evaluate）；`cases.tsv` 精確 26 筆（見 F03） |
| F10 | FIXED | `load_profile` 釘死 `product_version==__version__`、`ambp_revision==AMBP_REVISION`、plugin bindings 精確版本；tamper 測試新增 prodver/ambprev/ckrsver/fdever |
| F11 | FIXED | `ckrs_bridge` 先驗 `gate.run_binding` 為 dict、`files` 為非空 dict；activation/completion 的 `host_authenticity_verified` 必須是 `False`（fixture 同步）；新增 malformed/non-bool 負測 |
| F12 | FIXED | `scripts/e2e_demo.py` 以 `validate_goal_card(goal)["canonical_digest"]` 與 `canonical_digest(execplan)` 產生 bind-ckrs parent 並實跑 `activation validate --ckrs-binding ...` 接受（summary `activation_accepts_binding=true`） |
| F13 | FIXED | AMBP README 重寫為 r2；GOAL/blueprint 03-04/MASTER/CR 加版本註記與現行值；blueprint 01/02 top table 更新並加歷史 banner；spec 版本/REQ-001 敘述改 0.2.0/r2；sources AC-16 改 ≤3；`README.md`/`AGENTS.md` 現行語句改 v0.2.0；歷史段落清楚標示。bundle 之舊契約字串保留在 r1 歷史 packs 之引用處由 r2 sources 重編後不再含過時 AC-16 上限（以新 bundle digest 為準） |

## 修補後回歸（Iteration 2 完成時）

- `python -B -m pytest -q -p no:cacheprovider`（repo root）：**107 tests、0 failed、0 error、1 skipped（symlink 無權限主機具名 skip）**，exit 0；raw 更新於 `evidence/tests/`。
- `python scripts\\e2e_demo.py`：exit 0；`e2e-summary.json` ok=true、version 0.2.0、activation gate M2 ok、未激活 begin `ACTIVATION_REQUIRED`、round3 `EXHAUSTED`、CKRS binding `COMPLETED` + `activation_accepts_binding=true`、CEE synthetic `claim_scope=NOT_PROVEN`、bundle r2 `files_verified=6`（digest `20125757…`）。
- `python -B -m aes doctor`：ok=true（profile 0.2.0/r2 + bundle r2）。
- `DELIVERY-MANIFEST.json`：修補後重建並 `verify-manifest` 通過（見 `docs/LOOP-REPORT.md` 最終驗證段與 workspace delivery receipts）。
- 邊界未變：`1+1>2`/品質/成本優勢 `NOT_PROVEN`；`host_authenticity_verified=false`；PA-ASES `PRODUCT_HOLD`/J5、CKRS v0.6.1 release/license、AES LICENSE 不變；未修改 PA-ASES/CKRS workspace。
