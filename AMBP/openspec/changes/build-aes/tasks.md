# Tasks: build-aes

> 唯一 active change：`build-aes`。本清單與 `AMBP/sources.json` DAG tasks `T01`..`T12` 對應，依依賴順序排列。所有項目在文件撰寫時保持 `[ ]`；只有 Main 在取得真實命令輸出、exit code、digest 與必要 reviewer 證據後才可勾選 `[x]`，不得以文件完成或中間摘要代替驗收。

## Dependency order

```text
T01
 ├─ T02 ─────────────────────────────┐
 └─ T03 ─┬─ T06 ──┐                  │
         ├─ T07 ──┤                  │
         ├─ T08 ──┤                  │
         └─ T04 ──┬─ T05 ─┐           │
                  └───────┼─ T09 ────┴─ T10 ─ T11 ─ T12
         T06/T07/T08 ─────┘
```

等價依賴表（同 `AMBP/sources.json` DAG／`AMBP/bundle/dag.tsv`）：

| Task | depends_on | write_scope | expected |
|---|---|---|---|
| `T01` | — | `AMBP/README.md;AMBP/OWNER-AUTHORIZATION-2026-12-19.md` | AES 目標、Owner 授權、三主權/紅線凍結，`PRODUCT_HOLD`/J5 陳述一致 |
| `T02` | `T01` | `AMBP/sources.json;AMBP/blueprint;AMBP/bundle` | PA-ASES compile 成功；AMBP bundle digest/成員驗證 PASS |
| `T03` | `T01` | `core/aes;src/aes/orchestration.py` | profile/schema/GoalCard/ExecPlan/LaneMatrix validator 與 negative tests 全綠 |
| `T04` | `T01` | `src/aes/round_guard.py;tests/test_round_guard.py` | 三輪/早停/UNKNOWN/策略上限/並行交易測試全綠 |
| `T05` | `T04` | `src/aes/round_guard.py;tests/test_round_guard.py` | effect_id 重整測試全綠（APPLIED 重用、UNKNOWN reconcile、NOT_APPLIED 一次重試） |
| `T06` | `T03` | `src/aes/orchestration.py;src/aes/cli.py` | host-probe 對本機工具清單回 `plan_available=false` + portable fallback；缺必要群組回 `BLOCKED` |
| `T07` | `T03` | `src/aes/ckrs_bridge.py;tests/test_ckrs_bridge.py` | 真 CKRS run 或 fixture gate 通過 binding；tamper/stale/缺 receipt 必拒 |
| `T08` | `T03` | `src/aes/cee.py;tests/test_cee.py` | CEE 預登記一次、holdout 一次、trial cap、G0/G1/G2/verdict 測試全綠 |
| `T09` | `T03;T04;T05;T06;T07;T08` | `src/aes/cli.py;src/aes/evidence.py;src/aes/paases_bridge.py;tests` | CLI 全命令 JSON 契約、doctor、manifest、AMBP bundle 驗證、隔離無 import 測試全綠 |
| `T10` | `T02;T09` | `evidence;work;scripts` | pytest 全綠；真 E2E（host probe/CKRS bind/round demo/CEE demo）raw 與 LOOP log 落地 |
| `T11` | `T10` | `evidence/review` | fresh reviewer 審計完成；RCA/修補/回歸後 0 P0/P1，限制明列 |
| `T12` | `T11` | `README.md;DELIVERY-MANIFEST.json;.github` | 交付 manifest 驗證 PASS、secret scan 0、GitHub AES repo push readback（commit/tree） |

## Checklist

- [x] **T01 — 目標、Owner 授權與治理凍結（P0）**
  - [x] 完成 `AMBP/GOAL.md`、`AMBP/OWNER-AUTHORIZATION-2026-12-19.md`、`AMBP/README.md`、`AMBP/governance/CR-REGISTER.md`；CR-AES-001..005 狀態正確且無虛構簽章。
  - [x] 確認 PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS license `PENDING`、PA-ASES／CKRS 原 workspace 唯讀；不改既有 trust-root／tag／release。
  - [x] 確認唯一 active OpenSpec change 為 `build-aes`；`AMBP/acceptance/cases.tsv` 建立 AC-AES-01..18（初始 `PLANNED`）。
  - **驗證**：文件／狀態檢查；原 Repo 無 diff。

- [x] **T02 — AMBP Sources、Blueprint 與 Bundle 編譯（P0→P4）**
  - [x] `AMBP/sources.json` 含 REQ-AES-001..012、DAG T01..T12、acceptance AC-AES-01..18、turns U01–U06／R01–R03、hosts 與 contracts。
  - [x] 四份 Blueprint（`01-intent-outcomes.md`..`04-implementation-verification.md`）與治理／OpenSpec 文件完成且互相一致。
  - [x] 以外部 PA-ASES compiler（唯讀輸入）執行 `python -m pa_ases compile --sources AMBP/sources.json --out AMBP/bundle`，產出 `bundle.json`、`packs/01..04`、`dag.tsv`、`discovery.json`；`paases_bridge.verify_bundle` 通過。
  - **驗證**：`tests/test_manifest_bundle.py::test_ambp_bundle_verifies`、`::test_ambp_bundle_tamper_detected`、`::test_ambp_bundle_unexpected_member_detected`（AC-AES-02）。

- [x] **T03 — Profile、Schema 與 Orchestration Validators（P1→P2）**
  - [x] `core/profiles/aes-joint.json` 精確值（三輪、early stop、resume 不重置、策略上限 2、lanes 3/2/4、disjoint/worktree/Python thread 規則、M0–M4、portable fallback、`BLOCK_RECONCILE`、claim `NOT_PROVEN`／`NOT_AUTHORIZED`）。
  - [x] `core/contracts/aes-orchestration.schema.json` 九契約與 `task.v2.schema.json`；`core/policies/*` 邊界一致。
  - [x] `orchestration.py` 實作 `load_profile`、`canonical_digest`、`probe_host`、`validate_goal_card`、`validate_plan`、`validate_lanes`；`src/aes/__init__.py` 與 `__main__.py` 建立。
  - **驗證**：`tests/test_orchestration.py`（AC-AES-01/04/11；T06 host probe 如下）。

- [x] **T04 — 單一 SQLite State 與 Round Guard（P2）**
  - [x] `round_guard.py` 建立單一 SQLite DB 四表 `missions`／`rounds`／`strategies`／`effects`，交易用 `BEGIN IMMEDIATE`。
  - [x] 實作 `init`／`begin`／`finish`／`status`：三輪上限、early stop、round1/2 FAILED→READY、round3 FAILED→EXHAUSTED、UNKNOWN→BLOCKED_UNKNOWN、resume/init 不重置、binding 變更拒、deadline 逾期拒、第 4 次 begin 拒。
  - **驗證**：`tests/test_round_guard.py`（AC-AES-05/06）；`test_cli_and_isolation.py::test_cli_round_strategy_effect_flow`。

- [x] **T05 — Strategy Cap、Effect Lifecycle 與 Reconcile（P2）**
  - [x] `strategy record`：同 mission／root cause 最多 2 distinct strategies；重複冪等；第三個 `STRATEGY_CAP`。
  - [x] `effect begin|complete|unknown|reconcile|status`：穩定 `effect_id` 與分離 `attempt_id`；APPLIED 冪等重用；UNKNOWN 未 reconcile 前阻擋；空 evidence `EVIDENCE_REQUIRED`；NOT_APPLIED 恰一次 retry、第二次 `RETRY_EXHAUSTED`；stale attempt 拒。
  - **驗證**：`tests/test_round_guard.py::test_strategy_cap_two_per_root_cause`、`::test_effect_applied_idempotent`、`::test_effect_unknown_blocks_until_reconciled`、`::test_effect_not_applied_allows_one_retry_then_exhausts`、`::test_effect_stale_attempt_and_invalid_transitions`（AC-AES-07/08）。

- [x] **T06 — Host Probe 與 Portable Fallback（P2）**
  - [x] `cli.py` 實作 `host-probe --tools-file|--tools-json [--out]`：必要 tool groups `goal/spawn/send/wait/close`、plan 可選。
  - [x] 本機工具清單回 `ok=true`／`AVAILABLE`、`plan_available=false`、`plan_mode=portable_execplan_fallback`、`host_authenticity_verified=false`；缺必要群組回 `BLOCKED_HOST_CAPABILITY`。
  - **驗證**：`tests/test_orchestration.py::test_probe_host_portable_fallback`、`::test_probe_host_native_plan_and_blocked`、`::test_probe_host_bad_tools`；`test_cli_and_isolation.py::test_cli_host_probe_portable_fallback`（AC-AES-03）。

- [x] **T07 — CKRS Bridge 與 Binding Receipt（P3）**
  - [x] `ckrs_bridge.verify_and_bind` 唯讀驗證 `brief.json`、`goal-card.json`、`execplan.json`、`research-gate.json`（ACTIVE/COMPLETED）、`host-activation.json`、`host-completion.json`（COMPLETED）、`run_binding.files` 全部 SHA-256、不安全的 run_binding 檔名。
  - [x] 輸出 `AES_CKRS_BINDING_RECEIPT`：`parent` caller digests、`child_ckrs_run` hashes、`checks`、`host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`（`STRUCTURAL_ONLY_LOCAL_TEST`）。
  - [x] CLI `bind-ckrs` 支援 `--run-dir`、`--mission-id`、`--goal-digest`、`--plan-digest`、optional `--out`；不 import CKRS、不寫 CKRS workspace。
  - **驗證**：`tests/test_ckrs_bridge.py` 全部 6 節點（AC-AES-10/15）。

- [x] **T08 — CEE Study 與 Honest Evaluation（P3）**
  - [x] `cee.py` `Study` 與 `<study>/cee-study.json` 原子寫入；`preregister`（一次、必填欄位、arms N/P/C/J、paired、digest）、`seal-holdout`／`open-holdout`（各一次）、`record-trial`（cap、duplicate pair+arm、型別／非有限值拒）、`evaluate`、`status`。
  - [x] CLI `cee preregister|status|seal-holdout|open-holdout|record-trial|evaluate --study DIR ...`；`Study(study_dir)` lazy 初始化承載 `cee init` 語意。
  - [x] `evaluate` 依 G0→G1→G2；缺 G0 metrics → `FAIL_G0`；缺 cost → `COST_UNKNOWN`；<3 完整配對 → `INCONCLUSIVE`；門檻未達 → `QUALITY_NOT_PROVEN`；PASS 僅當 G0/G1/G2 + interaction CI 下界>0 + J>N,P,C；非 PASS `claim_scope=NOT_PROVEN`。
  - **驗證**：`tests/test_cee.py` 全部節點（AC-AES-09）。

- [x] **T09 — CLI 整合、Doctor、Manifest 與 PA-ASES Bridge（P4）**
  - [x] `cli.py` 接線全部子命令：`version`、`profile show`、`doctor`、`host-probe`、`plan validate`（預設 strict、`--lenient`）、`round`、`strategy`、`effect`、`bind-ckrs`、`cee`、`manifest-build`、`verify-manifest`；錯誤 JSON／exit code 一致。
  - [x] `evidence.py` `build_manifest`／`verify_manifest`；`paases_bridge.verify_bundle`；`doctor` 唯讀 profile + `AMBP/bundle` 檢查。
  - [x] 隔離檢查：`src/aes` runtime 無 `pa_ases`／`ckrs` import、不寫原 workspace。
  - **驗證**：`tests/test_manifest_bundle.py`、`tests/test_cli_and_isolation.py`、`tests/test_orchestration.py`（AC-AES-01/02/03/12/13）。

- [x] **T10 — 全套 Pytest、真 E2E Demo 與 LOOP Log（P5）**
  - [x] 執行 `python -B -m pytest -q -p no:cacheprovider`，全部 8 個測試模組（77 tests）通過，raw stdout/stderr／exit code 存 `evidence/tests/`。
  - [x] 執行 `python scripts/e2e_demo.py`，產生 `evidence/e2e/{host-probe,plan-validate,round-effect-demo,ckrs-binding-receipt,cee-synthetic-demo,ambp-bundle-verify,e2e-summary}.json`；CEE demo 明標 `synthetic`。
  - [x] `evidence/external/` 保留 host tool清单與 CKRS 0.6.1 run 唯讀副本；`evidence/loop/LOOP-LOG.md` 記錄最多 5 次七階段（執行→測試／審查→研究→RCA→修補→回歸→驗收），第 5 次未過即 partial/HOLD。
  - **驗證**：AC-AES-14/15/16；`evidence/e2e/e2e-summary.json` `ok=true`。

- [x] **T11 — Fresh Reviewer 審計與修補回歸（P5）**
  - [x] 由新 context reviewer 子代理唯讀審查目前候選，報告存 `evidence/review/`，綁 subject digest、命令、negative findings、尚未證明限制。
  - [x] 依 reviewer 發現完成 RCA、修補與同 expected 回歸；保留所有失敗 raw；確認 P0/P1 未解為 0 或明列 HOLD。
  - **驗證**：fresh reviewer 報告存在且可追溯；回歸後 pytest／E2E 重跑結果落 evidence。

- [x] **T12 — Delivery Manifest、Secret Scan、GitHub Push 與 Readback（P6）**
  - [x] `python -m aes manifest-build --run-dir . --out DELIVERY-MANIFEST.json` 後 `python -m aes verify-manifest --manifest DELIVERY-MANIFEST.json --run-dir .` exit 0；不改歷史 raw。
  - [x] Secret scan 0；repo／log／docs／argv 無憑證內容；憑證僅本機 helper 使用。
  - [x] 在 Owner 授權下 push 至 `shw097-team/AES`；讀回 remote branch／commit／tree 與本地一致（網路不可用時明確記 `UNVERIFIED`）；remote CI 如實記錄，不冒充正式 qualification／required check。
  - [x] 最終確認保留 `FIRST_USABLE_CANDIDATE`、`1+1>2 NOT_PROVEN`、native-plan E2E `NOT_PROVEN`／portable fallback LIMITED、PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS license `PENDING`；不宣正式 release／`PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED`。
  - **驗證**：AC-AES-12/17/18；manifest verify、secret scan、readback raw。

## v0.2.0 升級任務（2026.12.19-r2；≤3 iterations 全棧 LOOP）

- [x] T13 AMBP r2 更新（GOAL、四 PACK、sources.json、CR-AES-006..010、Owner 授權 r2、spec REQ-013..016）＋ PA-ASES compile 重編 bundle。
- [x] T14 orchestration/profile/scope/probe/lanes/activation 契約硬化與負測。
- [x] T15 RoundGuard activation 強制、單一 active Goal/Plan、mission-scoped effects、CLI JSON error/新命令。
- [x] T16 CEE 硬化（digest/holdout/lock/normalization/synthetic claim_scope）。
- [x] T17 manifest/bundle/CKRS bridge 硬化。
- [x] T18 真跑 pytest + E2E + fresh review + manifest rebuild + secret scan + commit/push/readback + clean clone 驗證；更新 acceptance 與 LOOP 報告。

## v0.3.0 升級任務（2026.12.20-r3；工程 LOOP ≤5，產品 L3 ≤3）

- [x] T19 P-1：PA main `8a9493e`→`AES-PA-ASES`；CKRS `2ec7090`/v0.5.0→`AES-CKRS`；tree/plugin tree 匹配、無 origin、manifest/tag。
- [x] T20 `AMBP/sources.json` r3 補 Owner 決策 REQ-017..024/AC-27..35/DAG，並以 PA-ASES compile 重建 bundle、自檢 digest。
- [x] T21 profile／version `0.3.0`／AMBP `2026.12.20-r3` 改綁 `ckrs@0.5.0`、legacy 0.6.1 隔離。
- [x] T22 新增 `ckrs_v050_bridge.py` 與 CLI `bind-ckrs-v050`；doctor `--ckrs-root` live check；負測 legacy/tamper。
- [x] T23 RoundGuard 必填 goal_key 防 alias 重置；ACCEPTED acceptance_digest/evidence_ref gate。
- [x] T24 Activation `--ckrs-full` 真消費 v0.5 binding；M1 single_lane_reason。
- [x] T25 CEE 非 synthetic provenance gate；缺 telemetry/judge → EVIDENCE_UNVERIFIED/NOT_PROVEN。
- [ ] T26 全套 pytest、v0.5 真 run E2E、fresh review、secret scan、delivery verify、push/readback/clean clone；reports/evidence/README/acceptance 對齊。
