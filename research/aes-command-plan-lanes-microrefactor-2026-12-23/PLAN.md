# PLAN — 指揮官／PLAN LANE／各審查 LANE 微重構 R0 研究計畫

- 版本：`AES-R0-Core plan.1`（本輪研究交付）
- 狀態：**`LIMITED`**；文件／研究交付完成、正式研究 Gate／施工／Release 全部 `FAIL-CLOSED`；`claim_ceiling=PLAN_ONLY`
- 主計畫：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`（1500 行；SHA256 `15d5410b97b820697e4424831318b67eb91adfc95c2e7064771401e6a2afbbe2`）
- 唯一 canonical writer：Main；3 個原生唯讀子代理（lane-1 主計畫、lane-2 藍圖／討論／前案、lane-3 repo/runtime）；未修改 AES、AES-PA-ASES、AES-CKRS、`source`、歷史 tags／ZIP／evidence

## 1. Goal 與非目標

**Goal**：以 Core 主計畫為主軸，延續前三回合（fullstack、CKRS、Blueprint Compiler、FDE）研究，完成指揮官／PLAN LANE／各審查 LANE 的 R0 研究整合：現況、原始意圖、設計原意、需求、痛點、技術選型、CORE-01–12 動態 DAG、G01–18／TT 36／CR-22、反證、限制、建議、PLAN/TASKS 與證據；並把交付推送 GitHub REPO。

**非目標**：不新增第四 runtime、第二 scheduler、第二 planner、第二 Goal/Plan 或第二 terminal authority；不修改 AES／PA-ASES／CKRS source 或 `source` 文件；不清洗／提交／掩蓋 PA-ASES pre-existing dirty `compiler.py`；不改 GitHub ruleset／required check identity；不發 Owner CR、AMBP、ABAR、Grant、FSAR 或 Release。

## 2. 執行方法與收據

1. 掛載新版 AES 0.11.0／AMBP r12、CKRS 0.7.0、PA-ASES 0.1.0 與對應工具鏈；實跑 `aes version`、`doctor`（含 `--ckrs-root` mounted 0.7.0 → BINDING_MISMATCH）、`loop status`、`verify-manifest`、PA CLI version。
2. 建 142 檔 source inventory（11 附件／研究計劃、10 教程、AES repo src/profile/lock/tests/workflow、PA repo/tests、4 前案 R0 研究）；每檔 bytes、lines、SHA256。
3. CKRS exhaustive brief（SHA256 `dd7bf998…`）→ `jit-init` O0–O8；2 exact search ledgers：`CORE-12` 15 hits、`ABAR` 749 hits；只作 lexical surface，不是語義或全網。
4. 3 個原生唯讀子代理並行（見 `native-plan/native-plan.json`）；子代理從不寫 canonical；Main 單一整合。
5. 2026-11-01 至 2026-12-23 外部資料：本輪 web search 見 role/recovery、typed plans/judges、intent contracts、verification harness、loop/graph、agent workflows；附件引用 HarnessTax、More Agents、SkillRSI、HarnessFlow、SpecBench、Process Requirements、LLM Wiki vs Raw 等；全部 `SUPPORT`／`SEARCH_SURFACED + ATTACHMENT_CITED`，無 DIRECT_U1。
6. O4 四個真 gap 觸發 O1b/O3b；strict report-audit；O5 evidence-verify；O6 triggered challenge；O7 canonical report；O8 audit/ledger/manifest。

## 3. 實測基線與主要發現

| 項目 | 本輪觀測 |
|---|---|
| AES main | `6a11fa9870a674c336712f65616215bf11c6e196`；0.11.0／r12；manifest 903 files verified；loop `STRUCTURAL_PASS_ONLY`；doctor 加 CKRS 0.7.0 回 BINDING_MISMATCH |
| PA-ASES | HEAD `cca5fbe2…`；PA CLI 0.1.0；plugin-dist Blueprint Compiler 0.4.0／FDE 0.2.0；ZIP `65202dec…`／`8df9acbd…`；working tree `M src/pa_ases/compiler.py`+6行 |
| AES 宣告 | profile／lock Blueprint Compiler 0.5.0／FDE 0.4.0；lock ZIP pin 與 local 0.4/0.2 ZIP 相同；CKRS product pin 0.6.0 vs mounted 0.7.0；projected metadata caches only |
| 單一 ACTIVE Plan／CAS | `plan_registry.import_plan` 拒第二 ACTIVE；partial unique index `ux_plan_revisions_active`；CAS 檢查 expected_revision/base_digest；但 revise 全量撤銷 tickets/grants/leases/results（非 affected only） |
| **P0 新源碼發現** | **`round_guard.py:368-401` 在 finish(ACCEPTED) 只查 accepted binding，不檢查 terminal=true／scope=MISSION，便把自身 `missions.state='ACCEPTED'`；與 `AGENTS.md:27`「RoundGuard.finish(ACCEPTED) 不得第二 terminal」張力；現有 test 只檢查 orchestrator mission_states** |
| RRR／ABAR | src/tests/scripts/.codex/core 搜不到 `ABAR|RRR|ADMITTED_FOR_AMBP|ADMITTED_FOR_CONSTRUCTION|reviewer_profile`；`.codex/agents` 只有 FSAR `aes_scope_reviewer.toml`；`tests/test_core_lane_admission.py` 不存在 |
| Reviewer isolation | `orchestrator.verify_reviewer_receipt` 主要看收據自報 fresh_context/read_only/no_repair；全 scope FSAR 只拒空值／PROMPT_ONLY／SELF_DECLARED；無 OS/session 隔離 raw |
| Review invalidation | `reviewer_receipts`、`acceptance_bindings` 無 state/stale 欄；revise_plan 不更新；只在讀取時 digest 不符被拒 |
| Host/parallel | `AES_HOST_RAW_ROOT` UNSET；`probe_host` 多數旗標來自 caller token；`host_adapter` 只回 TEST_ENV_ONLY_NOT_ATTESTATION；delegation 有局部 worktree/time overlap 檢查但無真 child/session raw |
| JIT | `capability_routing` 14 能力＋strict receipt；`loop_audit` 集成；但無 context compilation、skill loading、verified prefab、trajectory、harness generation |
| Tests | `pytest --collect-only` 279 collected／27 test files（未執行 pytest）；TT-01P..18N 36 個候選 node 缺失；不得宣稱任何測試 PASS |
| Evidence | 2 claims／8 records→1 local origin／2 INSUFFICIENT；challenge query `"if mission_terminal"` 4 candidates→RESISTED；研究 `LIMITED` |

## 4. CORE-01–CORE-12 動態 DAG

依主計畫 §4.1 的 12 個子義務與依賴（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:88-182）。依賴為研究包輸入關係，不是第二 scheduler；上游 Core／K／BC 未滿足時相應包 `BLOCKED_DEPENDENCY`，不得假 PASS。

| WP | Parent R0 | Deps | Artifact | 本輪研究狀態 |
|---|---|---|---|---|
| CORE-01 Authority/Capability | R0-01 | — | authority register；exact locator/consumer/conflict | PARTIAL_LOCAL |
| CORE-02 Native overlap | R0-04 | 01 | KEEP/MERGE/RETIRE register；反證＋consumer | PARTIAL |
| CORE-03 Lifecycle | R0-05 | 01 | 狀態轉移表／sole terminal 證明 | PARTIAL_OPEN_P0 |
| CORE-04 Planning boundary | R0-04 | 02,03 | 單一 PlanRevision contract；L0/L1/L2 applicability | PARTIAL_OPEN_P0 |
| CORE-05 Host qualification | R0-03 | 01 | host matrix；supported/unsupported/unknown；raw hash | PARTIAL |
| CORE-06 RRR | R0-05 | 03,05 | RRR profile；ADMITTED_FOR_AMBP/HOLD；fresh review | MISSING_BLOCKED |
| CORE-07 ABAR | R0-05 | 03,06 | ABAR profile；ADMITTED_FOR_CONSTRUCTION/HOLD | MISSING_BLOCKED |
| CORE-08 FSAR/Task | R0-15 | 05,07 | 共用 reviewer profile；Task/Phase vs FSAR 分離 | PARTIAL |
| CORE-09 JIT composition | R0-13 | 02,04,05 | 七職責適用矩陣、consumer、退場條件 | PARTIAL |
| CORE-10 Recovery/invalidation | R0-12 | 03,04,08 | earliest affected stage graph；保留無關成果 | PARTIAL_OPEN_P0 |
| CORE-11 Convergence | R0-17 | 05,09,10 | CEE descriptive ledger；缺測 null | OPEN |
| CORE-12 SBB/handoff | R0-18 | 01–11 | canonical section、AMBP candidate、fresh RRR | NOT_RUN_FOR_V1 |

## 5. Gates、TT 與 CR

- **Research gates（6）**：`inventory`（DONE_LOCAL）、`semantic_coverage`（PARTIAL）、`independent_evidence`（INSUFFICIENT）、`challenge_if_triggered`（RESISTED_LOCAL）、`consumer_mapping`（OPEN）、`fresh_global_RRR`（NOT_RUN）。
- **G01–G18（候選工程 Gate／非 GitHub check）**：全 18 個 formal status `NOT_RUN`；本輪源碼盤點見 `core-plan-dag.json`。其中 G05（RRR）、G06（ABAR）、G14（JIT prefab applicability）為 MISSING_BLOCKED；G15（sole terminal）為 **SOURCE_OPEN_P0**（RoundGuard）；G16/G18 未有 v1 包／telemetry；其餘只到 PARTIAL_LOCAL。
- **TT-01P..TT-18N（36）**：全數定義為 `tests/test_core_lane_admission.py`；該檔不存在；36/36 `NOT_RUN`。`pytest --collect-only` 的 279 個 tests 是既有 repo tests，不是 TT 節點。
- **CR-01..CR-22（22）**：全部 OPEN；主計畫未給 P0/P1 分級。逐一見 `core-plan-dag.json` 與 `research-report.md`。本輪另加 7 個 `LOCAL-CR-*`，只有本 run 的候選編號，**不是正式 CR**，交由 Owner triage。
- **P0 最優先三項**：LOCAL-CR-01（RoundGuard second ACCEPTED）、LOCAL-CR-02（revise 全量撤銷）、LOCAL-CR-03（無 persisted review invalidation）；另外 LOCAL-CR-04 RRR／ABAR 缺、LOCAL-CR-05 隔離自報、LOCAL-CR-07 版本 identity。

## 6. O4 缺口與 O1b／O3b

1. `CORE_RRR_ABAR_ROLE_PROFILES_MISSING`：只有 FSAR TOML/full_scope；RRR/ABAR schema、profile、verdict、consumer 與 test_core_lane_admission 全缺。
2. `CORE_SOLE_TERMINAL_ROUNDGUARD_SECOND_ACCEPTED`：RoundGuard.finish 可在 TASK/PHASE binding 下寫自身 ACCEPTED；雙 mission 狀態表與 stop 同步也未證。
3. `CORE_PLAN_INVALIDATION_GLOBAL_AND_NO_PERSISTED_REVIEW_INVALIDATION`：plan revise 全量撤銷；review/acceptance 無 persisted invalidation；缺最早受影響 stage graph。
4. `CORE_HOST_JIT_COMPOSITION_CONVERGENCE_EVIDENCE`：AES_HOST_RAW_ROOT UNSET／隔離自報；JIT 只有 routing/TRC receipt；無 matched CEE telemetry，r12 FSAR 為舊 subject。

## 7. 後續階段

- **A｜本輪完成**：R0 研究整合、CORE01–12 DAG、3 子代理、外部增量、四個 gaps、evidence-verify/challenge、PLAN/TASKS/證據、GitHub 推送。`LIMITED`。
- **B｜研究閉合（待 Owner CR）**：
  1. CORE-01 釘清 authority 與版本六欄（CKRS、BC/FDE labels vs bytes、dirty）；
  2. CORE-03/04 統一 state transition authority，修 RoundGuard terminal guard 與 affected-only invalidation；
  3. CORE-06/07 編譯 RRR/ABAR profile schema 與 fresh reviewer pipeline；
  4. CORE-08/09 補 reviewer isolation 證據、persisted invalidation 與 JIT composition；
  5. CORE-12 等 CORE01–11 與全部外源達同 subject 證據，再 fresh global RRR。
- **C｜工程准入（未授權）**：Owner CR → 唯一正式 AMBP → fresh ABAR 12 軸 → AES Grant；每個 Graden 需 exact node/raw/subject。
- **D｜施工／交付（未授權）**：bounded Execute/Assure/Deliver（3 輪、2 策略、UNKNOWN reconcile） → 新 FSOC/Oracle/evidence subject → fresh FSAR → 唯一 `verify_accept(MISSION)` → 另 release grant／remote readback。

## 8. 交付物

`research-report.md`、`PLAN.md`、`TASKS.md`、`core-plan-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`current-state-gap-matrix.csv`、`coverage-matrix.csv`、`external-research.md`、`gap-closure.md`、`evidence-case.json`／`evidence/evidence-result.json`、`challenge-case.json`／`challenges/o6/challenge-result.json`、`source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`、`native-plan/*` 與本地 sec/tool receipts。
