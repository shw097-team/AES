# 04 Implementation & Verification — AES v0.3.0 候選（歷史：v0.2.0 MAIN_PRIMARY、v0.1.0）

> 版本註記：v0.1.0／v0.2.0 段落為歷史；**現行 v0.3.0 以文末「v0.3.0 實作與驗證增量」、`sources.json` r3、新 raw receipts 為準**。


| 欄位 | 內容 |
|---|---|
| 日期 | 2026-12-19（Asia/Taipei） |
| Revision | `2026.12.20-r3`（v0.3.0 現行；v0.2.0 r2／v0.1.0 r1 歷史） |
| 目標交付 | `aes` `0.3.0` 全域整合升級候選（**非正式 OSS 釋出**；`formal_release=NOT_AUTHORIZED`） |
| 驗證狀態 | 以 `evidence/tests/pytest-v03.txt`、receipt JSON、v0.3 E2E 與最終 `DELIVERY-MANIFEST.json` 為準；v0.1／v0.2 的 77／107 tests 為歷史 |
| 測試環境 | Python 3.11+、pytest、runtime stdlib only、**不需網路** |
| 實作模組 | `src/aes/{__init__,__main__,cli,orchestration,round_guard,cee,ckrs_v050_bridge,ckrs_bridge(legacy),paases_bridge,evidence}.py` |
| 測試模組 | `tests/{test_orchestration,test_round_guard,test_cee,test_ckrs_bridge,test_manifest_bundle,test_cli_and_isolation,test_profile_contract,test_evidence_acceptance}.py` |

> 來源定位：`source/AES_PA-ASES × CKRS 全域整合升級藍圖.md`（`藍圖`）、`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/research-report.md`（`研究報告`）、`AES-PAASES-CKRS-integration-upgrade-research-2026.12.19/run/lanes/lane-3-design.md`（`lane-3`）。本文引用僅限已讀章節。

## 1. 驗證目標與證據規則

1. **可執行**：`python -m aes` 提供 version／doctor／profile／host-probe／plan／round／strategy／effect／bind-ckrs／cee／manifest-build／verify-manifest；runtime 只依賴標準庫，且不 import `pa_ases`／`ckrs`。
2. **可重現**：八個 pytest 模組（77 tests）在無網路環境覆蓋 profile/schema、plan validation/toposort/disjoint scope、host probe portable fallback、round guard、strategy cap、effect reconcile/retry、CEE、CKRS binding fixture gate、manifest verify、AMBP bundle validation 與隔離檢查。
3. **可追溯**：`REQ-AES-001`..`REQ-AES-012`、`T01`..`T12` 與 acceptance `AC-AES-01`..`AC-AES-18` 對應；`AMBP/sources.json` 經 PA-ASES compiler 編譯為 `AMBP/bundle`。
4. **誠實**：所有 PASS 必須綁定真實 exit code、stdout/stderr、subject digest 與證據檔案；缺件、tamper、skip、未量測 telemetry、UNKNOWN 不得記 PASS。
5. **邊界不變**：PA-ASES／CKRS 原 workspace 只讀不改；`PRODUCT_HOLD`、J5 pending、CKRS license `PENDING`、`1+1>2 NOT_PROVEN`、native-plan E2E `NOT_PROVEN` 保留。

`PLANNED` 表示驗收條件已定但尚未由 Main 以真實 receipt 更新為通過；本文件作者不以文件寫作冒充測試執行（`藍圖 L417-463`；`研究報告 L47-53,216-225`）。

## 2. Phase 計畫 P0–P6（First Usable AES）

P0–P6 涵蓋 `v0.1.0` first usable candidate；正式 qualification（J5）、required check 與公開發佈屬 P7/P8 外部權面，維持 HOLD（`藍圖 L417-485`；`lane-3 L625-669`）。

| Phase（依賴） | 工作與交付 | 退出門檻（Exit Gate） | 回滾（Rollback） |
|---|---|---|---|
| **P0** 基線、授權與治理 | 凍結 2026-12-19 基線與唯讀邊界；建立 `AMBP/GOAL.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19.md`、`AMBP/governance/CR-REGISTER.md`（CR-AES-001..005）、OpenSpec change `build-aes` 與 `AMBP/acceptance/cases.tsv`（AC-AES-01..18）。 | 授權文字「authorized by user task 2026-12-19」僅用於 AES scope；無虛構簽章；PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS license `PENDING` 明列；原 workspace 未修改。 | 無 runtime 變更；刪除／還原本階段新增文件即可；不改 PA-ASES／CKRS 或歷史 raw。 |
| **P1** 套件、Profile、Schema 與契約骨架 | 建立 `src/aes/__init__.py`、`__main__.py`、`cli.py` 骨架；`core/profiles/aes-joint.json`、`core/contracts/aes-orchestration.schema.json`、`core/contracts/task.v2.schema.json`；固定 `VERSION=0.1.0`、`AMBP_REVISION=2026.12.19-r1`。 | `profile show` 讀回精確值；schema 具九個契約 `$defs`；GoalCard canonical digest 穩定；未知 profile／缺欄位拒絕；舊 PA-ASES schema 未被改寫。 | 移除 P1 新檔或 revert 候選 commit；profile 停用；原 Repo 不動。 |
| **P2** Orchestration 驗證、State Guard 與 CEE | 完成 `orchestration.py`（probe、GoalCard、ExecPlan/DAG/toposort、write scope、LaneMatrix）；`round_guard.py`（單一 SQLite 四表、三輪、策略上限、effect/reconcile）；`cee.py`（Study 預登記、holdout、trial、evaluate）。 | `tests/test_orchestration.py`、`test_round_guard.py`、`test_cee.py` 的 positive／negative cases 全綠；round 3 FAILED→`EXHAUSTED`、第 4 次 begin 拒、resume 不重置；第三策略 `STRATEGY_CAP`；UNKNOWN 需非空 evidence、NOT_APPLIED 一次重試；CEE 缺 G0／cost 不 PASS。 | 停用新 CLI；刪除 run-scoped `--state` SQLite 與 study dir；候選 commit revert；不改 legacy PA-ASES 狀態或原 Repo。 |
| **P3** Bridges 與隔離 | 完成 `ckrs_bridge.py`（唯讀 CKRS run gate/receipt 驗證、父子 binding receipt）與 `paases_bridge.py`（AMBP bundle 成員／digest 驗證）；確保 runtime 無 `pa_ases`／`ckrs` import。 | `tests/test_ckrs_bridge.py` 全部通過：ACTIVE／COMPLETED gate 合法通過、tamper／缺 receipt／缺 completion／bad digest 拒絕；隔離測試通過；CKRS 原 workspace 無寫入。 | 停用 bridge；保留唯讀輸入副本與 evidence；不修改 CKRS 原 v0.6.1；刪除 binding 輸出即可。 |
| **P4** CLI、Doctor、Evidence、Manifest 與 AMBP Bundle | 完成 `cli.py` 全部命令接線、`evidence.py` manifest-build／verify-manifest；建立 `AMBP/sources.json`（REQ-AES-001..012、T01..T12、AC-AES-01..18）；以 PA-ASES compiler 產生 `AMBP/bundle/{bundle.json,packs/*,dag.tsv,discovery.json}`。 | `tests/test_manifest_bundle.py`、`test_cli_and_isolation.py` 通過；`doctor` 唯讀且回報 profile/bundle；bundle digest／成員驗證 PASS，tamper／unexpected member 拒絕；invalid manifest／unsafe path 拒絕。 | 移除 `AMBP/bundle`、候選 CLI 與 manifest；保留 `AMBP/sources.json` 文件；不寫 PA-ASES 原 workspace；可重新編譯 bundle。 |
| **P5** Tests、E2E Demo、Fresh Review 與 LOOP Log | 執行全部 pytest；執行 `python scripts/e2e_demo.py` 產生 `evidence/e2e/` receipts（host probe、plan validate、round/effect、CKRS binding、CEE synthetic demo、bundle verify）；完成 fresh reviewer 報告（`evidence/review/`）與最多 5 次 full-stack LOOP 七階段紀錄（`evidence/loop/LOOP-LOG.md`）。 | pytest 全綠並留 `evidence/tests/` raw；E2E `e2e-summary.json` `ok=true`；CEE demo 明標 `synthetic`；CKRS binding `host_authenticity_verified=false`；fresh reviewer 綁定同 subject digest；未執行／缺網路項目明列 `UNVERIFIED`；iteration ≤5。 | 反轉候選 commit／移除新增 tests 與 evidence 生成物；保留失敗 raw 作 RCA，不覆寫歷史；回到 P4 前候選。 |
| **P6** Manifest、候選封裝與 Remote Readback | 重建 `DELIVERY-MANIFEST.json` 並執行 `verify-manifest`；完成 `README.md`、`AGENTS.md`、治理與限制文件；secret scan；在 Owner 授權下 push 到 `shw097-team/AES` 並讀回 remote commit/tree（網路不可用時記 `UNVERIFIED`）。 | manifest 驗證 exit 0；secret scan 0；全部限制（`FIRST_USABLE_CANDIDATE`、`1+1>2 NOT_PROVEN`、native-plan fallback LIMITED、PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS license `PENDING`）保留；不宣正式 release／`PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`。 | 不 merge 正式產品、不安裝正式 release；撤回候選 repo/manifest 或 `git revert`；LKG／原版本不動；PA-ASES／CKRS 原狀態不變。 |

## 3. Requirement → 實作 → 測試 → Acceptance 追蹤

| Requirement | 主要實作 | 主要測試 | Acceptance |
|---|---|---|---|
| `REQ-AES-001` | `core/profiles/aes-joint.json`、`src/aes/__init__.py`、`orchestration.load_profile`、`aes-orchestration.schema.json`、CLI `version`／`profile`／`doctor` | `test_orchestration.py::test_profile_loads_and_contract_values`、`test_cli_and_isolation.py::test_cli_version_profile_doctor` | AC-AES-01 |
| `REQ-AES-002` | `orchestration.probe_host`、`cli host-probe` | `test_orchestration.py::test_probe_host_portable_fallback`、`::test_probe_host_native_plan_and_blocked`、`::test_probe_host_bad_tools`、`test_cli_and_isolation.py::test_cli_host_probe_portable_fallback` | AC-AES-03 |
| `REQ-AES-003` | `orchestration.validate_goal_card`、`validate_plan`、`canonical_digest`、CLI `plan validate` | `test_orchestration.py::test_goal_card_validation_and_digest_stability`、`::test_plan_valid_toposort_and_independent_slices`、`::test_plan_cycle_and_unknown_dep`、`::test_plan_duplicate_and_strict_lane_scope_requirements`、`::test_plan_goal_mismatch_and_bad_version`、`::test_plan_overlap_rejected_for_parallel_lanes_and_allowed_sequential`、`::test_plan_same_lane_overlap_allowed_but_not_same_leaf_overlap` | AC-AES-04 |
| `REQ-AES-004` | `ckrs_bridge.verify_and_bind`、CLI `bind-ckrs`；`CKRSBindingReceipt` | `test_ckrs_bridge.py` 全部 8 個 tests | AC-AES-10、AC-AES-15 |
| `REQ-AES-005` | `round_guard.RoundGuard`（init/begin/finish/status）、CLI `round` | `test_round_guard.py::test_three_rounds_failure_exhausts_and_early_stop`、`::test_unknown_terminal_and_no_reopen`、`::test_resume_init_never_resets_rounds`、`::test_expired_deadline_rejects_begin`、`::test_stale_and_invalid_finish`、`test_cli_and_isolation.py::test_cli_round_strategy_effect_flow` | AC-AES-05、AC-AES-06 |
| `REQ-AES-006` | `round_guard.py` effects／strategies、CLI `effect`／`strategy` | `test_round_guard.py::test_strategy_cap_two_per_root_cause`、`::test_effect_applied_idempotent`、`::test_effect_unknown_blocks_until_reconciled`、`::test_effect_not_applied_allows_one_retry_then_exhausts`、`::test_effect_stale_attempt_and_invalid_transitions` | AC-AES-07、AC-AES-08 |
| `REQ-AES-007` | `orchestration.validate_lanes`、profile lanes／activation、`LaneMatrix` | `test_orchestration.py::test_lanes_ckrs_range_waves_and_disjoint`、`::test_lanes_overlap_duplicate_canonical_writer` | AC-AES-11 |
| `REQ-AES-008` | `ckrs_bridge` receipt 欄位、`HostCapabilityReceipt`、manifest／evidence limitations | `test_ckrs_bridge.py::test_bind_active_gate_ok`、`::test_bind_completed_gate_ok`；E2E summary limitations | AC-AES-10、AC-AES-15 |
| `REQ-AES-009` | `cee.Study`、CLI `cee`、`CEEStudy` | `tests/test_cee.py`（20 tests，含 parametrized G0 負測與 deterministic bootstrap） | AC-AES-09 |
| `REQ-AES-010` | `ckrs_bridge.py`／`paases_bridge.py` 唯讀；runtime 無 import；原 workspace 隔離 | `test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports`、`::test_repo_does_not_modify_input_workspaces`、`test_ckrs_bridge.py` | AC-AES-13 |
| `REQ-AES-010`／`REQ-AES-011` | AMBP `sources.json`、PA-ASES compile、`paases_bridge.verify_bundle`、`evidence.build_manifest/verify_manifest` | `test_manifest_bundle.py` 全部 8 個 tests、`scripts/e2e_demo.py` | AC-AES-02、AC-AES-12 |
| `REQ-AES-011` | `evidence.py`、`DELIVERY-MANIFEST.json`、`scripts/e2e_demo.py`、`evidence/loop/LOOP-LOG.md`、GitHub readback | `test_manifest_bundle.py` manifest tests；E2E receipts；手工 readback | AC-AES-14、AC-AES-15、AC-AES-16、AC-AES-18 |
| `REQ-AES-012` | `doctor` 唯讀、文件限制、secret 邊界、candidate workflow（不設 required check） | `test_cli_and_isolation.py::test_cli_version_profile_doctor`、`::test_repo_does_not_modify_input_workspaces`；secret scan | AC-AES-01、AC-AES-17 |

## 4. Acceptance Test Matrix（AC-AES-01..18）

**共同執行環境**：在 AES repo 根目錄；未安裝時設 `$env:PYTHONPATH="src"`。最終狀態見 `AMBP/acceptance/cases.tsv`（AC-AES-01..18 `PASS_TESTED`（AC-18 具 commit `8463f09` readback 與 clean-clone verify））與 `evidence/tests/pytest-receipt.json`（77 tests）。

| AC ID | Phase | Requirement | Verification（pytest node／command） | Expected（PASS predicate） |
|---|---|---|---|---|
| **AC-AES-01** | P1 | `REQ-AES-001` | `tests/test_cli_and_isolation.py::test_cli_version_profile_doctor`；`tests/test_orchestration.py::test_profile_loads_and_contract_values` | `version` 回 `0.1.0`／`2026.12.19-r1`／`aes-joint`；`profile show` 值正確（三輪、lanes 3/2/4、M0–M4、claim `NOT_PROVEN`）；`doctor` 唯讀且 `profile`／`ambp_bundle` checks ok。 |
| **AC-AES-02** | P4 | `REQ-AES-011` | `tests/test_manifest_bundle.py::test_ambp_bundle_verifies`；`::test_ambp_bundle_tamper_detected`；`::test_ambp_bundle_unexpected_member_detected` | `AMBP/bundle` 由 PA-ASES compile 產生；`bundle.json` 需欄位、6 個成員（4 packs + dag.tsv + discovery.json）SHA、`bundle_digest`／`content_digest` 全過且 `files_verified>=6`；成員 tamper／未申報檔／不安全路徑／缺成員拒絕。 |
| **AC-AES-03** | P2 | `REQ-AES-002` | `tests/test_orchestration.py::test_probe_host_portable_fallback`；`::test_probe_host_native_plan_and_blocked`；`tests/test_cli_and_isolation.py::test_cli_host_probe_portable_fallback` | 本機工具清單（goal／spawn／send／wait／close 可用、無 plan）→ `ok=true`、`status=AVAILABLE`、`plan_available=false`、`plan_mode=portable_execplan_fallback`、`portable_plan_fallback=PORTABLE_EXECPLAN_FALLBACK_REQUIRED`、`host_authenticity_verified=false`；缺必要 group → `BLOCKED_HOST_CAPABILITY` 並列 missing。 |
| **AC-AES-04** | P2 | `REQ-AES-003` | `tests/test_orchestration.py::test_plan_valid_toposort_and_independent_slices`；`::test_plan_cycle_and_unknown_dep`；`::test_plan_duplicate_and_strict_lane_scope_requirements`；`::test_plan_goal_mismatch_and_bad_version`；`::test_plan_overlap_rejected_for_parallel_lanes_and_allowed_sequential`；`::test_plan_same_lane_overlap_allowed_but_not_same_leaf_overlap` | 合法 DAG 得 deterministic topological order（T01→…）與 `independent_slices`；cycle／unknown dep／duplicate task／缺 lane／缺 scope／GoalCard goal_id mismatch／bad plan_version 全拒；平行且無依賴的跨 lane overlap `WRITE_SCOPE_OVERLAP`；有先後依賴或同 lane 的共享檔案不誤拒。 |
| **AC-AES-05** | P2 | `REQ-AES-005` | `tests/test_round_guard.py::test_three_rounds_failure_exhausts_and_early_stop`；`tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow` | round 1／2 `FAILED` → `READY`；`ACCEPTED` 立即 terminal early stop；round 3 `FAILED` → `EXHAUSTED`；第 4 次 `round begin` exit 2、`TERMINAL_STATE`（或達上限 `ROUNDS_EXHAUSTED`）；`rounds_used` 保持 3；CLI flow 狀態一致。 |
| **AC-AES-06** | P2 | `REQ-AES-005` | `tests/test_round_guard.py::test_unknown_terminal_and_no_reopen`；`::test_init_idempotent_and_binding_change_rejected`；`::test_resume_init_never_resets_rounds`；`::test_expired_deadline_rejects_begin`；`::test_stale_and_invalid_finish` | `UNKNOWN` → `BLOCKED_UNKNOWN` 且 terminal 不得 reopen；同 mission binding/deadline/max_rounds 不同 → `MISSION_BINDING_CHANGED`；重送 init／resume 不重置 `rounds_used` 且 round 續號；deadline 過期 `SCOPE_EXPIRED`；stale round `STALE_ROUND`；empty candidate／invalid outcome 拒絕。 |
| **AC-AES-07** | P2 | `REQ-AES-006` | `tests/test_round_guard.py::test_strategy_cap_two_per_root_cause`；`tests/test_cli_and_isolation.py::test_cli_round_strategy_effect_flow` | 同 mission／root cause 接受 2 個 distinct strategies；重複相同 strategy 冪等、`count` 不增；第 3 個 distinct → `STRATEGY_CAP` exit 2；不同 root cause 獨立計數。 |
| **AC-AES-08** | P2 | `REQ-AES-006` | `tests/test_round_guard.py::test_effect_applied_idempotent`；`::test_effect_unknown_blocks_until_reconciled`；`::test_effect_not_applied_allows_one_retry_then_exhausts`；`::test_effect_stale_attempt_and_invalid_transitions` | `APPLIED` 重複 begin／complete 重用且不重送；`UNKNOWN` 未 reconcile 前 begin → `UNKNOWN_BLOCKS_RECONCILE`；空／空白 evidence → `EVIDENCE_REQUIRED`；`APPLIED` reconcile terminal；`NOT_APPLIED` 恰一次 retry，第二次後 `RETRY_EXHAUSTED`；stale attempt `STALE_ATTEMPT`；非 UNKNOWN reconcile `NOT_RECONCILABLE`。 |
| **AC-AES-09** | P2 | `REQ-AES-009` | `tests/test_cee.py::test_preregister_validation_and_one_time`；`::test_holdout_seal_and_open_once`；`::test_trial_cap_duplicate_and_unregistered_rejection`；`::test_pass_scenario_with_known_numbers`；`::test_fail_g0_for_bad_or_missing_evidence`；`::test_cost_unknown_when_cost_missing`；`::test_quality_not_proven_when_threshold_delta_not_met`；`::test_inconclusive_with_fewer_than_three_complete_pairs` | preregister 必填欄位／arms N,P,C,J／一次且 digest 穩定；holdout seal／open 各一次，重複拒；trial cap、duplicate pair+arm、未 prereg 拒；缺 G0 metrics 不當 0 → `FAIL_G0`；缺 cost → `COST_UNKNOWN`；未達 delta → `QUALITY_NOT_PROVEN`；完整配對 <3 → `INCONCLUSIVE`；PASS 僅當 G0/G1/G2 且 interaction CI 下界 >0、J>N/P/C；非 PASS `claim_scope=NOT_PROVEN`。 |
| **AC-AES-10** | P3 | `REQ-AES-004` | `tests/test_ckrs_bridge.py::test_bind_active_gate_ok`；`::test_bind_completed_gate_ok`；`::test_bind_rejects_tampered_run_binding`；`::test_bind_rejects_tampered_lane_and_activation`；`::test_bind_rejects_bad_digest_and_missing_gate`；`::test_bind_rejects_completed_without_completion_receipt` | 合法 ACTIVE／COMPLETED gate 產出 `AES_CKRS_BINDING_RECEIPT`、`run_binding_verified=true`、ACTIVE 無 completion、COMPLETED 綁 completion；`host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`；tamper 任何 run_binding 成員／lane 檔／activation／completion hash、缺 gate、缺 completion、digest 非 64 hex 皆 `CKRS_BINDING_INVALID` 拒絕。 |
| **AC-AES-11** | P2 | `REQ-AES-007` | `tests/test_orchestration.py::test_lanes_ckrs_range_waves_and_disjoint`；`::test_lanes_overlap_duplicate_canonical_writer` | CKRS full lane 數限 2–4，1 條 → `LANE_COUNT`；4 條 lanes 分波 `[3,1]`（shared active cap 3）；lane 間 write_scope 重疊 → `LANE_SCOPE_OVERLAP`；`canonical_writer=true` → `LANES_CANONICAL_WRITER`；重複 lane_id → `LANES_DUPLICATE`。 |
| **AC-AES-12** | P4 | `REQ-AES-011` | `tests/test_manifest_bundle.py::test_manifest_build_and_verify_roundtrip`；`::test_manifest_detects_missing_unlisted_tamper`；`::test_manifest_detects_unsafe_paths` | 正常 build／verify roundtrip `ok=true`、files_verified 正確；竄改偵測 hash_mismatch／bytes_mismatch、額外檔 unlisted、缺檔 missing；absolute／backslash／`..`／`:` 等不安全路徑進 unsafe_paths，整體 `ok=false`。 |
| **AC-AES-13** | P3 | `REQ-AES-010` | `tests/test_cli_and_isolation.py::test_runtime_has_no_pa_ases_or_ckrs_imports`；`::test_repo_does_not_modify_input_workspaces` | `src/aes/*.py` 無 `import pa_ases`／`import ckrs`（含 from）；原始碼無寫入 `PA-ASES_Workspace`／`CKRS_Workspace` 的路徑；CKRS 原 workspace 未被修改。 |
| **AC-AES-14** | P5 | `REQ-AES-011` | `python -B -m pytest -q -p no:cacheprovider` | 八個 test 模組共 77 tests 全部通過、exit 0、0 failed／0 error；真實 stdout/stderr 與 exit code 存於 `evidence/tests/`（由 Main 保存）；任何 skip 必需具名理由且不得冒充 PASS。 |
| **AC-AES-15** | P5 | `REQ-AES-004`／`REQ-AES-008` | `python scripts/e2e_demo.py`；`tests/test_ckrs_bridge.py::test_bind_completed_gate_ok` | `evidence/e2e/e2e-summary.json` `ok=true`：host probe `AVAILABLE`、`plan_available=false`；round 3 → `EXHAUSTED`、fourth begin `TERMINAL_STATE`；CKRS gate `COMPLETED`、`completion_bound=true`、`host_authenticity_verified=false`；CEE demo 標 `synthetic=true`（非真實效果）；bundle files_verified=6；profile claim 維持 `NOT_PROVEN`。 |
| **AC-AES-16** | P5 | `REQ-AES-005`／`REQ-AES-011` | `evidence/loop/LOOP-LOG.md`（人工／evidence 審計；iteration ≤5） | LOOP log 每次 iteration 含 Execution／Review-Test／Research／RCA／Repair／Regression／Acceptance 七階段對應、原始命令與結果引用；迭代數 ≤5；未完成時明列 partial／HOLD，不得開第 6 次。 |
| **AC-AES-17** | P6 | `REQ-AES-012` | secret scan（push 前檢查；repo／log／docs／argv 檢查） | secret scan 0 findings；repo 不含 token／credential／私鑰內容；憑證只由本機 helper 於程序記憶體使用、不 echo 至 argv/log/文件；發現違規即 HOLD 非零。 |
| **AC-AES-18** | P6 | `REQ-AES-011` | `git ls-remote origin refs/heads/main`；GitHub commit/tree readback | `shw097-team/AES` remote branch、commit SHA、tree SHA 與本地一致；remote CI 狀態按實情記錄（candidate workflow 不冒充 required check）；若網路不可用或未 push，明確記 `UNVERIFIED`，不得標 PASS。 |

## 5. 測試 Suite 對照（實際 8 模組 / 77 tests）

| 測試檔 | 覆蓋功能 | 測試數 | 主要 AC |
|---|---|---:|---|
| `tests/test_orchestration.py` | profile 值、GoalCard digest、ExecPlan DAG／cycle／toposort／write scope、LaneMatrix／waves／read_only、host probe、activation modes | 15 | AC-01、03、04、11 |
| `tests/test_round_guard.py` | init idempotent、三輪上限、early stop、UNKNOWN、resume 不重置、deadline、strategy cap、effect mission-scope／attempt／reconcile／retry | 15 | AC-05、06、07、08 |
| `tests/test_cee.py` | preregister 驗證／一次、holdout 單次、trial cap、G0／G1／G2、interaction percentile bootstrap、缺 cost／G0 處理、verdict 分級 | 20 | AC-09 |
| `tests/test_ckrs_bridge.py` | ACTIVE／COMPLETED binding、receipt_ref hash、run_binding／activation／completion hash、tamper／缺件／bad digest 拒絕 | 8 | AC-10、15 |
| `tests/test_manifest_bundle.py` | AMBP bundle 驗證／tamper／unexpected member；manifest build/verify、missing／unlisted／hash／bytes／unsafe paths；sources/OpenSpec 追溯 | 8 | AC-02、12、18 |
| `tests/test_cli_and_isolation.py` | CLI version／profile／doctor／host-probe／plan／round flow；runtime 無 forbidden import；不改 input workspace | 6 | AC-01、03、05、07、13 |
| `tests/test_profile_contract.py` | profile 精確值、schema 9 `$defs`、task v2、CR 治理/唯讀/stdlib-only | 3 | AC-01、13 |
| `tests/test_evidence_acceptance.py` | E2E summary／CKRS binding／CEE synthetic 標示、LOOP log ≤5 七階段 | 2 | AC-15、16 |

**合計 77 tests；`evidence/tests/pytest-full.txt`、`junit.xml`、`pytest-receipt.json` 為真跑證據。**

## 6. AMBP Bundle、編譯與驗證

1. `AMBP/sources.json`（Main 撰寫）包含 mission `AES`、revision `2026.12.19-r1`、`REQ-AES-001`..`012`、DAG `T01`..`T12` 與 `acceptance_cases` `AC-AES-01`..`18`。
2. 編譯由外部 PA-ASES Blueprint Compiler 以唯讀方式執行（輸出只寫 AES repo）：

```powershell
python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle
# 或（需設定 PA_ASES_WORKTREE 指向唯讀 PA-ASES checkout）
scripts\build_ambp.sh
```

3. 實際產物：`AMBP/bundle/bundle.json`、`AMBP/bundle/packs/01-intent-outcomes.md`..`04-implementation-verification.md`、`AMBP/bundle/dag.tsv`、`AMBP/bundle/discovery.json`。
4. 驗證：

```powershell
$env:PYTHONPATH = "$PWD\src"
python -B -m pytest -q -p no:cacheprovider tests/test_manifest_bundle.py
python -m aes doctor --root .
```

5. 停止條件：compiler 不可用、缺必要來源或成員 hash 不符 → `NOT_AVAILABLE`／`BUNDLE_INVALID`／HOLD；不得手造 bundle 或刪除驗證明細冒充 PASS。

## 7. LOOP Protocol（Engineering Full-Stack，最多 5 次）

### 7.1 上限與產品 runtime 的區分

- **工程 LOOP 上限：5 次** full-stack iterations；第 6 次不得執行，只能交付 partial／HOLD。
- **產品 runtime 上限：3 delivery rounds、每 root cause 2 strategies、effect NOT_APPLIED 後 1 次 retry**；由 `round_guard.py` 執行與測試（`max_delivery_rounds=3`、`max_same_root_cause_strategies=2`）。
- 兩者不可互相抵銷或重置；rename、新 session、resume、rollback、新 worktree、重開 state 都不重置。

### 7.2 每次 Iteration 的七階段

路徑：`evidence/loop/LOOP-LOG.md`（可附 `evidence/loop/iteration-XX/` 產物連結）。每次至少七個可追溯紀錄：

| 順序 | 階段 | 必須記錄 | 失敗時 |
|---|---|---|---|
| 1 | **Execution** | 實際命令、cwd、exit code、stdout/stderr 或 raw 路徑、變更檔案、subject digest | 保留 raw，進 review |
| 2 | **Review/Test** | pytest node／結果、fresh reviewer 引用、負測、skip/known limitation | 缺證據不得進 acceptance |
| 3 | **Research** | 查證來源與 locator、未知／反證、授權邊界；外部查證標限制 | 無來源不假稱已證 |
| 4 | **RCA** | failure／gap 重現、hypothesis、root cause 分流（contract/state/bridge/host/governance） | 根因未明標 `UNKNOWN`，不盲修 |
| 5 | **Repair** | 最小 diff、受影響檔案、未改 protected inputs 的證明 | 超 scope 拒；保護區不動 |
| 6 | **Regression** | 重跑受影響測試＋全套 pytest、原始命令與 exit code | 任一 fail／error 不得記 PASS |
| 7 | **Acceptance** | AC／REQ 對照、manifest digest、剩餘限制、是否 early stop | 缺一不記 accepted；最多 5 次後 HOLD |

### 7.3 Fresh Reviewer 與真 Receipts

- **Fresh reviewer**：由新 context 的子代理（非作者）唯讀審查目前候選；報告放 `evidence/review/`，內容含 subject digest、檢查命令、negative findings、是否同意 acceptance。Reviewer 不是 formal J5，不能由作者代寫。
- **Real receipts**：`evidence/e2e/` 保存真 CLI 輸出（host-probe、plan-validate、round-effect-demo、ckrs-binding-receipt、cee-synthetic-demo、ambp-bundle-verify、e2e-summary）；`evidence/tests/` 保存 pytest raw；缺 raw 即 `NOT_RUN`／`INCONCLUSIVE`，不得以摘要代替。
- **Early stop**：某次 iteration 所有 required AC 有真 PASS、無 UNKNOWN、manifest 驗過、reviewer 通過即可停，不強制跑滿 5 次。

## 8. Manifest 與最終驗證命令

### 8.1 `DELIVERY-MANIFEST.json` 實際結構

- `schema_version=1`、`kind="AES_DELIVERY_MANIFEST"`、`created_at`、`file_count`、`total_bytes`、`files[]`（每筆 `path`、`sha256`、`bytes`）。
- 路徑必須是相對 POSIX 路徑（不得 absolute、`..`、`:`、反斜線）；manifest 驗證會排除 `delivery-manifest.json`／`DELIVERY-MANIFEST.json` 與 `__pycache__`／`.pytest_cache`，並回報 missing／unlisted／hash／bytes／unsafe paths。

### 8.2 Repo 根目錄驗證命令

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m aes version
python -m aes profile show
python -m aes doctor --root .
python -B -m pytest -q -p no:cacheprovider
python scripts\e2e_demo.py
python -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json
python -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .
```

預期：doctor `ok=true`（profile + bundle）；pytest exit 0；E2E `e2e-summary.json` `ok=true`；verify-manifest exit 0。任何非零或 output missing 即不得宣稱驗收。

## 9. Rollback 與隔離

1. **不改原 Repo**：PA-ASES／CKRS 原 workspace 全程唯讀；如被修改立即停止並由原權面處理，不使用 AES 自行 reset 原 Repo。
2. **AES 候選回滾**：保留失敗 raw／歷史 evidence；以 `git revert` 或回到前一 tag/commit 撤回 AES 候選變更；候選 `AMBP/bundle` 可由 `scripts/build_ambp.sh` 重建，manifest 可重建，不得刪除失敗 raw 掩蓋結果。
3. **狀態回滾**：state SQLite 與 CEE study 目錄皆在 AES 執行路徑；rollback 停用 CLI、移走 run-dir／study 檔，不影響 PA-ASES legacy 狀態或 CKRS runtime。
4. **交付回滾**：本次無正式安裝、無 merge 正式產品、無 release；未來若有候選安裝，移除候選套件並保留 LKG 與前版 manifest。PA-ASES／CKRS trust-root、tag、release asset 不動。
5. **治理回滾**：CR 狀態只依真實授權更新；CR-AES-002／003 未被外部 Owner 核准前保持 `PROPOSED`，不得以 AES 任務文字冒充外部簽章（`藍圖 L464-485`；`lane-3 L746-769`）。

## 10. 限制、未證與非宣稱

| 項目 | 必須保留狀態 | 依據 |
|---|---|---|
| Host probe／native Plan | 本機 `goal/spawn/send/wait/close` 可用、`plan_available=false` → `portable_execplan_fallback`（LIMITED）；native-plan E2E `NOT_PROVEN` | `研究報告 L56-79`；`lane-3 L263-277` |
| CKRS gate | `--local-test-env-only` 結構成功為 `STRUCTURAL_ONLY_LOCAL_TEST`（receipt `acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`）、`host_authenticity_verified=false`；非正式認證 | `研究報告 L56-79`；`lane-3 L263-277` |
| CKRS full lanes | 宣告 2–4 條唯讀 lanes；shared active cap 3，以分波 `[3,1]` 執行 | `lane-3 L239-252` |
| `1+1>2`／品質成本優勢 | `NOT_PROVEN`；repo 內 CEE demo 為 `synthetic`，不是效果證據 | `藍圖 L401-408`；`研究報告 L216-225` |
| PA-ASES | `PRODUCT_HOLD`、J5 pending；不改原 workspace、版本或凍結分母 | `藍圖 L464-485`；`lane-3 L746-776` |
| CKRS | license `PENDING`；v0.6.1 release 狀態不動 | `研究報告 L64-79` |
| AES v0.1.0 | `FIRST_USABLE_CANDIDATE`；`formal_release=NOT_AUTHORIZED`；不得宣 `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED` | `藍圖 L461-485`；`研究報告 L216-225` |
| 外部研究／CI | 外部研究受配額與遠端不可達限制；遠端 GitHub CI／required check 未讀回即 `UNVERIFIED` | `研究報告 L216-225`；`lane-3 L770-776` |
| Secret／無人值守 | 無憑證入 repo/log/argv；背景 CLI 不等待 stdin、不彈 GUI；違規即 HOLD | `研究報告 L26-35`；`藍圖 L233-261` |

## 11. 來源定位摘要

- 工程階段、candidate／formal 界線與測試要求：`藍圖 L417-463`；`lane-3 L625-669`。
- 三輪、策略上限、lane 限制、effect identity、降級：`藍圖 L206-356`；`lane-3 L135-277`。
- CKRS gate 誠實分類與殘餘 UNKNOWN：`研究報告 L56-79,216-225`；`lane-3 L263-277,770-776`。
- CEE gates／arms／停止規則：`藍圖 L401-408`；`lane-3 L670-728`。
- CR_OPEN 與禁止宣稱：`藍圖 L464-485`；`lane-3 L746-769`。

## v0.2.0 實作與驗證補充（AMBP 2026.12.19-r2）

- **升級 LOOP（≤3 iterations）**：Iteration 1 研究（CKRS 0.6.1 gate）＋AMBP r2 編譯＋程式/測試實作；Iteration 2 真 E2E、bundle/doctor、fresh reviewer（新 context 唯讀）→ RCA→修補→回歸；Iteration 3（如需）最終 manifest、secret scan、commit、push/readback、clean clone 驗證與驗收；達標即 early stop（≤3）。
- **PA-ASES Blueprint Compiler 重用**：`python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`（唯讀 runtime：`PA-ASES_Workspace\PA-ASES_PRIVATE\src`）；產物 `bundle.json`、四 PACK、`dag.tsv`、`discovery.json`；`aes.paases_bridge.verify_bundle` 必過。
- **PA-ASES FDE Stack 方法**：`fde-execute`（Main 單一 writer、真跑測試、checkpoint/失敗 raw）、`fde-assure`（專案原生 pytest＋真 CLI E2E＋fresh-context reviewer）、`fde-deliver`（私候選交付：manifest、push/readback、clean clone、LKG 概念＝git revert/前一 commit）。
- **新增測試面向（對應 AC-19..24）**：activation 正負測（缺元件、DRAFT plan、bad host、bare/mismatch CKRS binding、第二 active plan 衝突、replay 冪等、缺 activation begin 拒）；effect 全操作 mission scope；CEE tamper/holdout/lock/normalization/synthetic；profile/scope/probe/lane/worktree；manifest exclude/out/duplicate/total/sha/symlink；bundle 必要/unique/role；bridge 非物件/drive/traversal；CLI JSON errors。
- **v0.2.0 實際結果**：見 `evidence/tests/pytest-receipt.json`、`evidence/e2e/e2e-summary.json`、`evidence/review/fresh-review-4.md`、`evidence/delivery/*`、`evidence/loop/LOOP-LOG.md` 與 `docs/LOOP-REPORT.md`；任何未達成/外部 HOLD 照實列入，不以合成 PASS 升格。
- **回滾**：候選改動以 `git revert`／回前一 commit 撤回；`AMBP/bundle` 可由 PA-ASES compiler 重建；失敗 raw 保留；PA-ASES/CKRS 原 workspace、tag、license、PRODUCT_HOLD 不動。

## v0.3.0 實作與驗證增量（AMBP 2026.12.20-r3）

- **P-1 證據**：`AES_Workspace/freeze-manifests/BASELINE-FREEZE.json`、`AES-PA-ASES.files.sha256`、`AES-CKRS.files.sha256`；tree/plugin tree 符合，無 origin remote。
- **新測試**：v0.5 bridge 正測與 tamper/legacy/O6 負測；goal_key alias 拒；ACCEPTED 缺證據拒；M1 single_lane_reason；`--ckrs-full` 缺 binding 拒；CEE provenance 缺/錯型拒；doctor live binding 正負測。
- **E2E**：`scripts/e2e_demo.py` 對 `evidence/external/ckrs-v050-run-2026-12-20` 真跑 `bind-ckrs-v050`；activation 以 `--ckrs-full` 接受 v0.5 binding；doctor 對 `AES-CKRS/plugin-dist/ckrs` 讀回 `VERIFIED_READBACK`；CEE synthetic 仍 `NOT_PROVEN`。
- **執行順序**：P-1→AMBP r3 編譯→profile/代碼/測試→fresh review→E2E→delivery verify／secret scan→push/readback；工程 L3 最多 5，成功即停。
- **判定**：所有 receipt 仍 `TEST_ENV_ONLY`／`host_authenticity_verified=false`；無真 CEE、無 J5、無正式 OSS release；`1+1>2` 與品質／成本優勢維持 `NOT_PROVEN`。
