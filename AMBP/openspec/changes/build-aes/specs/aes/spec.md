# AES Capability Specification — `build-aes`

本規格定義 **AES `v0.3.0`（`AMBP_REVISION="2026.12.20-r3"`）全域整合升級候選**之規範性契約。REQ-AES-001..016 保留為 v0.1.0／v0.2.0 歷史基礎；凡與現況衝突（尤其 CKRS 0.6.1 binding、版本字串、全棧 LOOP 計數），以文末 **v0.3.0 Baseline and Evidence Integrity Delta（REQ-017..024）**及 Owner 2026-12-20 授權為準。`MUST`／`SHALL` 表示必要條件；缺證據、缺 receipt、tamper、skip 或未量測 telemetry 一律不得視為 PASS。不改變 PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS/AES license `PENDING`，不宣告正式釋出或 `1+1>2`。

## ADDED Requirements

### Requirement: REQ-AES-001 — Profile、主權邊界與契約

AES SHALL 僅由 3 個既有 plugin（`pa-ases-blueprint-compiler` `0.3.4`、`pa-ases-fde-stack` `0.1.0`、**`ckrs` `0.5.0`**）＋1 個薄 `aes-joint` 資料 profile（`core/profiles/aes-joint.json`，kind `AES_JOINT_PROFILE`）＋`src/aes`／`python -m aes` 薄編排 CLI 組成；MUST NOT 新增第 4 個 plugin、runtime、daemon、scheduler 或第二 canonical writer。Main MUST 是唯一 canonical writer；CKRS `runtime_dependency_on_pa_ases=false` MUST 不被破壞；`__init__.py` MUST 定義 `VERSION="0.3.0"` 與 `AMBP_REVISION="2026.12.20-r3"`。Profile MUST 包含 `max_delivery_rounds=3`、`early_stop_on_acceptance=true`、`reset_rounds_on_resume=false`、`max_same_root_cause_strategies=2`、lanes `shared_max_active_children=3`／`ckrs_full_min_readonly_lanes=2`／`ckrs_full_max_readonly_lanes=4`、disjoint write scope 與 worktree isolation 要求、`python_threads_never_count_as_lanes=true`、M2–M4 需要 GoalCard 等 activation 規則、portable ExecPlan fallback、M0–M4、`budget.tokens="NOT_MEASURED_UNLESS_HOST_RECEIPT"`、`unknown_effect_policy="BLOCK_RECONCILE"` 與 `claim_status` 保留 `NOT_PROVEN`／`NOT_AUTHORIZED`。`core/contracts/aes-orchestration.schema.json` MUST 定義 `GoalCard`、`ExecPlan`、`LaneMatrix`、`HostCapabilityReceipt`、`ActivationReceipt`、`DelegationReceipt`、`CKRSBindingReceipt`、`CKRSV050BindingReceipt`、`OrchestrationState`、`CEEStudy` 十種契約。

#### Scenario: Profile 值與模式可讀回
- **WHEN** 執行 `python -m aes profile show` 或 `version`
- **THEN** 回傳 `aes-joint` profile，三輪／early stop／resume 不重置／策略上限 2／lanes 3/2/4／M0–M4／`BLOCK_RECONCILE`／`NOT_MEASURED_UNLESS_HOST_RECEIPT` 與上述值一致；`version` 回 `0.3.0` 與 `2026.12.20-r3`

#### Scenario: 未知或無效 profile 被拒
- **WHEN** profile missing、kind/name 不符或核心值（三輪、lanes、M0–M4）不合法
- **THEN** `load_profile` 以 `PROFILE_MISSING`／`PROFILE_INVALID` 非零拒絕，不自動降級

### Requirement: REQ-AES-002 — Host Probe 與 Portable ExecPlan Fallback

AES SHALL 提供 `host-probe --tools-file|--tools-json [--out]`（兩來源互斥），由 caller 提供的工具清單產生 `HostCapabilityReceipt`。必要 tool groups MUST 包含 `goal`、`spawn`、`send`、`wait`、`close`；`plan` MUST 為 optional。缺 native plan MUST 記錄 `plan_available=false`、`plan_mode="portable_execplan_fallback"`、`portable_plan_fallback="PORTABLE_EXECPLAN_FALLBACK_REQUIRED"`、`strict_native_plan_claim="BLOCKED_LIMITED_PORTABLE_FALLBACK"`，並在 `host_authenticity_verified=false` 下標示 LIMITED；MUST NOT 宣稱 native Plan E2E。缺任一必要 group MUST 回 `ok=false`／`status="BLOCKED_HOST_CAPABILITY"` 並在 `missing` 列出缺項。Probe MUST 是結構分類而非 host attestation。

#### Scenario: 本機工具清單無 Native Plan
- **WHEN** 以本機工具清單（goal／spawn／send／wait／close 可用、無 plan）執行 `host-probe`
- **THEN** receipt `ok=true`、`status="AVAILABLE"`、`plan_available=false`、`plan_mode="portable_execplan_fallback"`、`missing=[]`、`host_authenticity_verified=false`，且不宣稱 native plan 可用

#### Scenario: 缺少必要能力
- **WHEN** 工具清單缺 `goal`、`spawn`、`send`、`wait` 或 `close`
- **THEN** receipt `ok=false`、`status="BLOCKED_HOST_CAPABILITY"`，`missing` 含缺失群組

### Requirement: REQ-AES-003 — ExecPlan／DAG Validation 與 Write Scope

AES SHALL 以 `plan validate --plan FILE [--goal-card FILE] [--lenient]` 驗證 ExecPlan：`plan_id`、`plan_version >= 1`、`goal_id`、`status`（`DRAFT`／`ACTIVE`／`SUPERSEDED`）、`change_reason` 與 `tasks` MUST 合法；預設為 strict 驗證（等價 `--strict`），`--lenient` 只可放寬缺 lane／scope／expected 並記 warnings。Task `id` MUST 唯一；未知 dependency、self-dependency 與 cycle MUST 拒絕（`PLAN_DUPLICATE_TASK`、`PLAN_UNKNOWN_DEP`、`PLAN_CYCLE`）；合法 DAG MUST 產生 deterministic `topological_order` 與 independent slices。若有 `--goal-card`，`goal_id` MUST 一致（不符 `GOAL_PLAN_MISMATCH`）。不同 lane、彼此無 dependency 先後關係且正規化後 `write_scope` 重疊 MUST 以 `WRITE_SCOPE_OVERLAP` 拒絕；有依賴順序或同 lane 的共享契約重疊不得誤拒。

#### Scenario: 合法 DAG 拓樸排序
- **WHEN** 驗證無 cycle、依賴完整且各獨立 lane scope 互斥的 ExecPlan
- **THEN** 回傳 `ok=true`、滿足所有依賴的 `topological_order`、正確 `independent_slices` 與 `lane_count`

#### Scenario: Cycle、重複 ID、缺依賴或重疊 Scope
- **WHEN** ExecPlan 含循環依賴、未知 dependency、重複 task id、缺 lane／scope，或兩條無依賴關係的跨 lane task 宣告重疊 write_scope
- **THEN** 命令以對應錯誤碼非零拒絕，不回傳可執行結果

### Requirement: REQ-AES-004 — Historical v0.2 CKRS 0.6.1 Binding（SUPERSEDED by REQ-AES-019/021）

歷史條文：此處原 v0.2.0 `bind-ckrs`／`AES_CKRS_BINDING_RECEIPT` 對 CKRS 0.6.1 gate 的規範已由 REQ-AES-019／REQ-AES-021（v0.5.0 OutcomeContract/JIT bridge、legacy binding 拒絕）取代。現行 activation MUST 不接受 `AES_CKRS_BINDING_RECEIPT`；舊 bridge 僅可對已保存 0.6.1 歷史 run 做遷移稽核，不得作升級基線。以下舊 scenario 僅保留歷史可追溯性：

#### Scenario: ACTIVE／COMPLETED Gate 綁定成功
- **WHEN** 對含有合法 gate、相符 run_binding file hashes 與 activation（COMPLETED 另有 completion）receipt 的 run-dir 執行 `bind-ckrs`
- **THEN** 產生 `ok=true` 的 `AES_CKRS_BINDING_RECEIPT`，`run_binding_verified=true`、`gate_status=ACTIVE|COMPLETED`、`host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`

#### Scenario: Tamper 或缺 Receipt 被拒
- **WHEN** child 檔案／lane 檔／activation 或 completion hash 被改、gate 缺失、digest 格式錯，或 COMPLETED 缺 completion receipt
- **THEN** `bind-ckrs` 以 `CKRS_BINDING_INVALID` 非零拒絕，不輸出 binding receipt

### Requirement: REQ-AES-005 — 三輪 Delivery 上限、Early Stop 與持久化 State

AES SHALL 以 `round_guard.py` 的單一 SQLite DB（表 `missions`、`rounds`、`strategies`、`effects`）作為 round／strategy／effect 的唯一持久化狀態權威。Delivery rounds MUST 不超過 3（profile `max_delivery_rounds=3`；CLI max_rounds 1–3）；round 1／2 `FAILED` MUST 回 `READY`；`ACCEPTED` MUST 立即 terminal（early stop）；第 3 輪（或 max_rounds）`FAILED` MUST 進 terminal `EXHAUSTED`；`UNKNOWN` MUST 進 `BLOCKED_UNKNOWN` 且不得自動重開。Resume、重送同 mission `round init`（相同 binding/deadline/max_rounds）、rename、replan、rollback、重開 session 或新 worktree MUST NOT 重置 `rounds_used`；binding/deadline/max_rounds 不同 MUST 以 `MISSION_BINDING_CHANGED` 拒絕；第 4 次 `begin` MUST 以 `TERMINAL_STATE` 或 `ROUNDS_EXHAUSTED` 非零拒絕。逾期 scope MUST 以 `SCOPE_EXPIRED` 拒絕。

#### Scenario: Early Stop 與第三輪失敗
- **WHEN** mission 第 1／2 輪 `finish(ACCEPTED)`，或連續三輪 `finish(FAILED)` 後再 `begin`
- **THEN** `ACCEPTED` 立即 terminal 且不得再 begin；三輪 `FAILED` 後狀態為 `EXHAUSTED`，第 4 次 begin 非零拒絕、`rounds_used` 保持 3

#### Scenario: UNKNOWN 與 Resume 不重置
- **WHEN** 某輪 `finish(UNKNOWN)`，或重送相同 mission 的 `round init` 並續跑
- **THEN** `UNKNOWN` 進 `BLOCKED_UNKNOWN` 且不得 reopen；相同 bindings 的 init 只讀回既有狀態，`rounds_used` 與 round 續號不重置

### Requirement: REQ-AES-006 — Effect Identity、Reconcile、Retry 與 Strategy Cap

AES SHALL 分離穩定邏輯 `effect_id` 與逐次 `attempt_id`；`effect_id` MUST NOT 含易變 plan revision、lane、round 或 attempt。`effect begin` MUST 對已 `APPLIED` 效果冪等重用、不得重送；對 `UNKNOWN` MUST 以 `UNKNOWN_BLOCKS_RECONCILE` 拒絕；對 `IN_FLIGHT` MUST 以 `EFFECT_IN_FLIGHT` 拒絕。`effect complete` 只可將目前 attempt 的 `IN_FLIGHT` 轉為 terminal `APPLIED`（stale attempt 拒）；`effect unknown` MUST 標記 `UNKNOWN`；`effect reconcile` MUST 只接受 `UNKNOWN` 且要求非空 evidence（否則 `EVIDENCE_REQUIRED`／`NOT_RECONCILABLE`），`APPLIED` 為 terminal，`NOT_APPLIED` 最多解鎖恰一次 retry，第二次耗盡 MUST 以 `RETRY_EXHAUSTED` 拒絕。同一 mission／root cause MUST 最多接受 2 個 distinct strategies；重複相同 strategy MUST 冪等；第三個 distinct strategy MUST 以 `STRATEGY_CAP` 拒絕。策略上限 MUST NOT 新增 delivery round。

#### Scenario: APPLIED 重用與 UNKNOWN 封鎖
- **WHEN** 同一 `effect_id` 已 `APPLIED` 再次 begin，或已 `UNKNOWN` 未 reconcile 前再次 begin
- **THEN** APPLIED 重用回傳 `reused=true` 且不新增 attempt；UNKNOWN 以 `UNKNOWN_BLOCKS_RECONCILE` 非零拒絕

#### Scenario: NOT_APPLIED 僅一次重試
- **WHEN** `UNKNOWN` 經非空 evidence reconcile 為 `NOT_APPLIED` 並重試一次，之後再次得到 `NOT_APPLIED` 或再 begin
- **THEN** 第一次 retry 允許；第二次起以 `RETRY_EXHAUSTED` 拒絕，且無新增 round

#### Scenario: 第三策略被拒
- **WHEN** 同 mission／root cause 已記錄 2 個不同 strategies，再記錄第 3 個
- **THEN** 以 `STRATEGY_CAP` 非零拒絕；重複相同 strategy 冪等不增計數

### Requirement: REQ-AES-007 — Lane 上限、分波與隔離

AES SHALL 驗證 LaneMatrix：CKRS full MUST 宣告 2–4 條唯讀 lanes；任一瞬間 shared active children MUST ≤3（4 條 lanes MUST 以 wave 分波，例如 `[3,1]`）；lane `canonical_writer` MUST 為 false、role MUST ∈ `researcher`／`implementer`／`reviewer`／`verifier_readonly`、`lane_id` MUST 唯一、各 lane `write_scope` MUST 互斥。Python threads、同 cwd 或順序 spawn MUST NEVER 計為 native lanes；真並行／worktree／AC08 證據 MUST 另行產生，MUST NOT 由 CKRS read-only receipt 冒充。缺 isolation／必要能力 MUST 回 `BLOCKED_HOST_CAPABILITY` 或單 lane `LIMITED`。

#### Scenario: 4 條 CKRS Read-Only Lanes 分波
- **WHEN** 對含 4 條 role=researcher、read_only=true、canonical_writer=false 且 scope 互斥的 lanes 執行驗證（CKRS full）
- **THEN** `ok=true`、`lane_count=4`、`waves=[3,1]`；若僅 1 條則 `LANE_COUNT` 拒絕

#### Scenario: 重疊 Scope、重複 Lane 或 Canonical Writer
- **WHEN** 兩 lane write_scope 重疊、lane_id 重複或 `canonical_writer=true`
- **THEN** 分別以 `LANE_SCOPE_OVERLAP`、`LANES_DUPLICATE`、`LANES_CANONICAL_WRITER` 非零拒絕

### Requirement: REQ-AES-008 — Evidence Axes 與誠實 Receipt

AES SHALL 分開記錄／保留 `provenance`、`independence`、`semantic_alignment`、`challenge` 四軸；任一必要軸缺失 MUST NOT 標為 `VERIFIED`。結構性／本地 receipts MUST 保留 `TEST_ENV_ONLY`／`STRUCTURAL_ONLY_LOCAL_TEST` 與 `host_authenticity_verified=false`；MUST NOT 捏造 telemetry、token、成本、時間、agent event 或來源。`MISSING`／`UNKNOWN`／`INSUFFICIENT` MUST 原樣保留，缺 telemetry MUST 以 `null`／`NOT_MEASURED`／`MISSING` 表示，不得視為 0 或 PASS。

#### Scenario: Local CKRS Binding 僅結構性
- **WHEN** 以 `--local-test-env-only` 產生的 CKRS 0.6.1 run receipt 或 fixture 執行 `bind-ckrs`
- **THEN** receipt 保留 `host_authenticity_verified=false`、`acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`（`STRUCTURAL_ONLY_LOCAL_TEST`）與 limitations；不產生 `QUALIFIED` 或 formal verdict

#### Scenario: 缺證據軸或偽造欄位
- **WHEN** 契約檢查缺少必要證據軸、將 `host_authenticity_verified` 改為 true，或把缺值成本當 0
- **THEN** 驗證拒絕或標為 non-PASS，不將缺值升格為 `VERIFIED`

### Requirement: REQ-AES-009 — CEE Study 預登記、Holdout 與 Gates

AES SHALL 由 `cee.Study(study_dir)` 初始化 study（等價 `cee init` 之 lazy state 語意，狀態寫 `<study>/cee-study.json`），並支援 `preregister`、`status`、`seal-holdout`、`open-holdout`、`record-trial`、`evaluate`。CEE MUST 有 matched arms 至少 `N`／`P`／`C`／`J`；可選 thin／adaptive／ablations 須在 trial 前登記。`preregister` MUST 只允許一次並保存必填欄位（name、arms、threshold_delta、noninferiority_epsilon、alpha、confidence、trial_cap、method="paired"、seed、decision_rule、stopping_rule、benchmark、dataset_digest）與不可變 digest；`seal-holdout` 與 `open-holdout` MUST 各只允許一次；trial MUST 不得超過 `trial_cap`、同 `(pair_id, arm)` 不得重複、未 preregister 不得紀錄；每筆 trial MUST 綁 `registration_digest`。`evaluate` MUST 依序執行 **G0 Trust & Control → G1 Outcome Quality → G2 Efficiency & Synergy**；G0／G1 未過 MUST NOT 進 G2；完整 N/P/C/J 配對少於 3 不得 PASS；缺 G0 metrics 不得當 0/true；缺 cost MUST 回 `COST_UNKNOWN` 不得當 0；interaction MUST 為 `I = Q_J − Q_P − Q_C + Q_N`，僅 G0／G1／G2 全過、interaction percentile paired bootstrap CI 下界 `>0`（deterministic seed 由 preregistration 固定） 且 `J > N,P,C`（及品質非劣與成本目標）時可 `PASS`；其餘 MUST 為 `FAIL_G0`／`INCONCLUSIVE`／`QUALITY_NOT_PROVEN`／`COST_UNKNOWN`／`COST_FAIL` 並保持 `claim_scope="NOT_PROVEN"`。合成 demo MUST 標 `synthetic=true`，不得當真實效果證據或 `1+1>2`。

#### Scenario: 預登記與 Holdout 單次
- **WHEN** study 已 `preregister` 後再次 preregister、已 `seal-holdout` 後再次 seal，或已 `open-holdout` 後再次 open
- **THEN** 第二次操作全部非零拒絕；初始 registration digest 與 holdout digest 不變

#### Scenario: 缺 G0／Cost 不產生 PASS
- **WHEN** 任一 trial 缺 `critical_errors`／`fake_pass`／`evidence_valid` 之一，或完整配對缺少 `cost`
- **THEN** evaluate 分別回 `FAIL_G0`／`COST_UNKNOWN`，`claim_scope="NOT_PROVEN"`，不得 PASS

#### Scenario: 完整配對與 PASS 條件
- **WHEN** 至少 3 個完整 N/P/C/J 配對具備 G0 欄位、品質差達 `threshold_delta`、J 高於 P/C、interaction CI 下界 >0 且 G2 成本／非劣條件達標
- **THEN** evaluate 回 `verdict="PASS"`、`claim_scope="1+1>2"`；任一條件不足回相應非 PASS verdict 與 `NOT_PROVEN`

### Requirement: REQ-AES-010 — 讀取式組合與隔離

AES MUST NOT 寫入 `PA-ASES_Workspace` 或 `CKRS_Workspace`；整合只可經 CLI 呼叫、既有 public interface 或唯讀檔案 receipt。`src/aes` runtime MUST NOT Python import `pa_ases` 或 `ckrs` 模組；CKRS MUST 保持 `runtime_dependency_on_pa_ases=false`；AES 子代理 MUST 維持 `read_only=true`、`canonical_writer=false`。隔離測試 MUST 驗證 runtime 無 forbidden import 且原始碼不含寫入原 workspace 路徑；任何缺 receipt／tamper／未授權寫入 MUST 回 HOLD／拒絕。

#### Scenario: 隔離掃描
- **WHEN** 掃描 `src/aes/*.py` 的 import 與 workspace 寫入路徑
- **THEN** 無 `import pa_ases`／`from pa_ases`／`import ckrs`／`from ckrs` 或寫入原 workspace 的程式路徑；測試通過且原 workspace 無變更

#### Scenario: 未授權來源或 tamper
- **WHEN** CKRS／PA-ASES 輸入 receipt 缺件、hash 被改或不在預期狀態
- **THEN** bridge 拒絕並保留 HOLD 失敗原因，不寫回原 Repo

### Requirement: REQ-AES-011 — 交付 Manifest、讀回與回滾

AES SHALL 以 `manifest-build --run-dir DIR --out FILE` 產生 `AES_DELIVERY_MANIFEST`（`DELIVERY-MANIFEST.json`），以相對 POSIX 路徑、SHA-256 與 bytes 記錄所有交付檔；`verify-manifest --manifest FILE --run-dir DIR` MUST 偵測 missing、unlisted、hash mismatch、bytes mismatch、unsafe path（absolute、`..`、`:`、反斜線），任一問題 MUST 回 `ok=false` 與非零。交付 MUST 只作私人候選 artifacts，readback 時 MUST 重算並核對 version、AMBP／bundle digest、profile 與 manifest；回滾 MUST 可執行（`git revert`／回到前一 tag/commit／flag-off）且保留失敗 raw；MUST NOT 宣稱正式 release、`PRODUCT_QUALIFIED`、`DELIVERED`、`CLOSED` 或 J5 通過。

#### Scenario: Manifest 正常與 Tamper
- **WHEN** 驗證新建 manifest，以及檔案被改、被刪、多出未列檔或含不安全路徑的 manifest
- **THEN** 正常 manifest exit 0；任一異常回 `ok=false` 並列 missing／unlisted／hash_mismatch／bytes_mismatch／unsafe_paths

#### Scenario: 私人候選讀回與回滾
- **WHEN** 在候選交付或 push 後讀回版本與 digest
- **THEN** 只標 `FIRST_USABLE_CANDIDATE`（`formal_release=NOT_AUTHORIZED`）；可用 revert／前一版／flag-off 回滾並保留失敗 raw，不宣正式 release／J5

### Requirement: REQ-AES-012 — 安全與無人值守衛生

AES MUST NOT 將 secrets／tokens／credentials 寫入 repo、log、receipt、artifact 或 CLI argv；憑證只可經環境變數或本機 helper 取得，且不得 echo／落地。CLI MUST 背景安全且非互動，不等待 stdin、不彈 GUI，遵守 least privilege；push／發佈前 MUST 執行 secret scan，掃描非零或發現違規 MUST 明確 HOLD／停止並回非零。文件與輸出 MUST 保留 `PRODUCT_HOLD`／J5 pending／`PENDING`／`NOT_PROVEN` 限制；任何治理或安全違規不得自動重試或清除證據。

#### Scenario: Secret Scan 與背景 CLI
- **WHEN** push 前執行 secret scan 與背景 CLI 驗證，或植入假 token
- **THEN** 無 secrets 時 scan 0；發現 token 即 HOLD 非零且不 push；背景 CLI 不需 stdin、不彈 GUI 並正常完成

#### Scenario: 保留限制宣告
- **WHEN** 檢查最終文件、doctor 或交付摘要
- **THEN** 不出現正式 `PRODUCT_QUALIFIED`／`DELIVERED`／`CLOSED` 或 `1+1>2` 已證宣稱；保留 PA-ASES `PRODUCT_HOLD`／J5 pending、CKRS license `PENDING`、native-plan E2E `NOT_PROVEN`

## ADDED Requirements (v0.2.0 / AMBP 2026.12.19-r2)

### Requirement: REQ-AES-013 — Activation 強制閘門與單一 active Goal/Plan

AES SHALL provide `aes activation validate --mode M0|M1|M2|M3|M4` validating GoalCard (M2–M4), `status=="ACTIVE"` ExecPlan, LaneMatrix (M1 single lane; M2–M4 2–4 read-only lanes with disjoint write_scope and distinct worktree + valid base_commit), full HostCapabilityReceipt (kind/status AVAILABLE/ok true/missing empty/goal,spawn,send,wait,close available true/plan_mode consistent/host_authenticity_verified false), and when supplied a CKRS binding (mission, parent goal/plan digest match, `checks.run_binding_verified=true`, `acceptance_scope=LOCAL_TEST_ENV_ONLY_STRUCTURAL`). `RoundGuard.register_activation` MUST persist exactly one active activation per mission (primary key mission_id); identical receipt replay SHALL be idempotent (`reused=true`); a different receipt MUST fail `ACTIVATION_CONFLICT`. `round begin` and `effect begin` MUST fail `ACTIVATION_REQUIRED` when no activation is registered. The receipt MUST include `lane_matrix_digest`.

#### Scenario: Missing activation or invalid component
- **WHEN** `round begin`/`effect begin` runs before any activation, or activation is requested with missing/blocked host receipt, DRAFT/SUPERSEDED plan, missing lanes, or bare/tampered CKRS binding
- **THEN** the command fails closed (`ACTIVATION_REQUIRED`, `BLOCKED_HOST_CAPABILITY`, `HOST_RECEIPT_INVALID`, `PLAN_NOT_ACTIVE`, `LANE_COUNT`, `CKRS_BINDING_INVALID`) without writing rounds/effects

#### Scenario: Valid M2 activation and second active plan
- **WHEN** a valid M2 activation is registered in state, then a different activation for the same mission is submitted
- **THEN** the first registration succeeds, `round begin`/`effect begin` proceed, and the different receipt is rejected with `ACTIVATION_CONFLICT`

### Requirement: REQ-AES-014 — Effect mission scope

All effect APIs and CLI subcommands (`begin/complete/unknown/reconcile/status`) SHALL require a non-empty `mission_id`; omitting it MUST fail (`INVALID_SCOPE` / JSON `BAD_ARGUMENTS`); operating on an effect owned by another mission MUST fail `EFFECT_MISSION_MISMATCH`.

#### Scenario: Missing or cross-mission effect scope
- **WHEN** any effect operation omits `mission_id`, or targets another mission's effect_id
- **THEN** it fails closed with `INVALID_SCOPE`/`EFFECT_MISSION_MISMATCH`; valid mission-scoped transitions behave as in REQ-AES-006

### Requirement: REQ-AES-015 — CEE integrity hardening

`Study` SHALL re-verify the preregistration digest on every load and require each trial's `registration_digest` to match; `record_trial` MUST require a sealed holdout (hash verified); `open_holdout` and `evaluate` MUST re-hash the sealed holdout file and require it to be opened before evaluation (missing/tampered holdout fails). Mutating operations MUST hold an exclusive per-study lock (`STUDY_BUSY` on contention); `confidence` MUST equal `1 - alpha` (1e-9 tolerance); `pair_id` MUST be stripped before storage/comparison; `cost`/`tokens`/`wall_seconds` MUST be non-negative finite; a preregistration marked `synthetic_demo=true` MUST yield `claim_scope="NOT_PROVEN"` with a `SYNTHETIC_DEMO_NOT_EVIDENCE` note even if numeric gates pass.

#### Scenario: Tampered state, holdout ordering and synthetic claim scope
- **WHEN** stored preregistration digest or holdout bytes are altered, evaluation runs before holdout open, or a synthetic demo passes numeric gates
- **THEN** tamper/premature evaluation fails closed with `CeeError`; synthetic evaluation keeps `claim_scope="NOT_PROVEN"`

### Requirement: REQ-AES-016 — Profile, scope, probe, manifest, bundle, bridge and CLI hardening

`load_profile` SHALL validate the full contract (plugin bindings, lane ints/booleans/roles, exact activation mode lists, budget, modes booleans, claim_status preserving NOT_PROVEN/NOT_AUTHORIZED). Scope normalization MUST reject absolute/drive/UNC/`..` paths and normalize `.` segments, duplicate slashes and case before overlap checks. Host probe MUST match whole identifier tokens (no substring false positives). Multi-lane validation MUST require distinct non-empty worktree names and valid base_commit (same base_commit across worktrees allowed). Manifest build/verify MUST use relative-path excludes, exclude the resolved out/manifest path itself, record `excluded`, reject duplicates, verify `file_count`, `total_bytes`, sha256 format and bytes, and refuse to follow symlinks/reparse points. `verify_bundle` MUST require unique safe member paths, non-empty roles, the five required members (four PACKs + dag.tsv), and verify bundle/content digests. CKRS bridge MUST reject non-object JSON, drive/traversal names and out-of-root receipt refs. CLI argparse errors MUST be JSON (`BAD_ARGUMENTS`, exit 2); `activation validate`, `lanes validate`, `round begin --activation`, and `--mission`-required effects are added.

#### Scenario: Tampered contracts and CLI misuse
- **WHEN** profile fields are altered, scopes use traversal/absolute aliases, probe names only contain substrings, lanes share a worktree, manifest/bundle/bridge inputs are tampered or unsafe, or CLI arguments are missing/unknown
- **THEN** each path fails closed with the documented error code/exit status and existing legitimate flows remain green

#### Scenario: Version and honesty boundary (historical v0.2.0; current version in v0.3.0 delta below)
- **WHEN** `aes version` / `doctor` run or delivery is claimed
- **THEN** the frozen v0.2.0 historical boundary remains `NOT_PROVEN`/`LIMITED`/`NOT_AUTHORIZED`; v0.3.0 live version is `0.3.0` with AMBP `2026.12.20-r3` and CKRS `0.5.0`

## v0.3.0 Baseline and Evidence Integrity Delta

Requirements in this delta: `REQ-AES-017`, `REQ-AES-018`, `REQ-AES-019`,
`REQ-AES-020`, `REQ-AES-021`, `REQ-AES-022`, `REQ-AES-023`, `REQ-AES-024`.

### Requirement: REQ-AES-017
The system SHALL pin CKRS to version `0.5.0` and plugin tree `6fbabda…`, and SHALL reject 0.6.1/0.6.2 as deprecated counterexample bindings.

### Requirement: REQ-AES-018
The P-1 import SHALL be a curated private clone/export of PA-ASES `main@8a9493e` and CKRS `main@2ec7090`, with matching trees, baseline tags, SHA-256 inventories, no origin remote, no cache/gitfile/secret, and unchanged plugin ids/versions/tags.

### Requirement: REQ-AES-019
The CKRS v0.5 bridge SHALL verify brief↔JIT, required JIT nodes and triggered O6, query summary, report audit, manifest members and canonical report by SHA-256, emit `AES_CKRS_V050_BINDING_RECEIPT`, and reject legacy 0.6.x artifacts.

### Requirement: REQ-AES-020
RoundGuard SHALL require an explicit stable 64-hex `goal_key`; a new mission/binding alias reusing the key SHALL fail `GOAL_KEY_CONFLICT`. ACCEPTED SHALL require a 64-hex `acceptance_digest` and non-empty `evidence_ref`.

### Requirement: REQ-AES-021
Activation `--ckrs-full` SHALL require a valid v0.5 binding in M2–M4; M1 SHALL require `single_lane_reason`; doctor live check SHALL compare CKRS name, version, plugin tree and runtime dependency.

### Requirement: REQ-AES-022
Non-synthetic CEE trials SHALL carry `telemetry_verified=true`, non-empty `raw_ref`, and `judge_provenance` with judge id, independent flag and raw ref; missing/invalid provenance SHALL yield EVIDENCE_UNVERIFIED/NOT_PROVEN.

### Requirement: REQ-AES-023
AMBP r3 SHALL be compiled from `AMBP/sources.json` by the PA-ASES Blueprint Compiler into the four PACKs, dag, discovery and verified bundle; engineering LOOP iterations SHALL be ≤5 while product L3 delivery rounds remain ≤3.

### Requirement: REQ-AES-024
Delivery evidence SHALL include full pytest, E2E, fresh review, secret scan, manifest, build/install or rollback and GitHub readback/clean clone; PA HOLD, licenses, LIMITED and NOT_PROVEN boundaries SHALL remain unchanged.

#### Scenario: CKRS v0.5.0 baseline only
- **WHEN** AES loads profile, validates activation, or checks CKRS binding
- **THEN** only `ckrs@0.5.0` with plugin tree `6fbabda…` is accepted; 0.6.1/0.6.2 and legacy `AES_CKRS_BINDING_RECEIPT` are rejected as deprecated counterexamples

#### Scenario: CKRS v0.5 research run binding
- **WHEN** `aes bind-ckrs-v050` reads a run directory
- **THEN** brief↔JIT, JIT required nodes/triggered O6, query-summary, report-audit, manifest members and canonical report hashes must all match; any legacy v0.6 artifact or tamper fails closed, and receipt remains `LOCAL_TEST_ENV_ONLY_STRUCTURAL` with `host_authenticity_verified=false`

#### Scenario: Goal and acceptance cannot be reset or self-asserted
- **WHEN** a new mission_id reuses a goal_key, or an ACCEPTED finish lacks a 64-hex acceptance digest or evidence reference
- **THEN** `GOAL_KEY_CONFLICT` or `ACCEPTANCE_EVIDENCE_REQUIRED` is returned and no round is accepted

#### Scenario: CKRS full and single-lane activation
- **WHEN** M2–M4 requests `--ckrs-full` without a v0.5 binding, or M1 omits `single_lane_reason`
- **THEN** activation fails with `CKRS_BINDING_REQUIRED` / `SINGLE_LANE_JUSTIFIED_REQUIRED`

#### Scenario: CEE provenance
- **WHEN** a non-synthetic study lacks telemetry verification, raw reference, or independent judge provenance
- **THEN** evaluation returns `EVIDENCE_UNVERIFIED` / `NOT_PROVEN` and never `1+1>2`; synthetic trials remain `NOT_PROVEN`

#### Scenario: Version and live CKRS check
- **WHEN** AES v0.3.0 runs
- **THEN** version is `0.3.0`, AMBP `2026.12.20-r3`; `doctor --ckrs-root` reports `VERIFIED_READBACK` only when live CKRS name/version/tree match, otherwise `ok=false`

#### Scenario: P-1 curated frozen snapshots
- **WHEN** AES-PA-ASES and AES-CKRS snapshots are verified
- **THEN** PA tree `54b886d…` and CKRS tree `b48c570…`/plugin tree `6fbabda…` match; clones have baseline tags and no origin remote; plugin ids/versions and source workspaces are unchanged; SHA-256 inventories are present and private

#### Scenario: AMBP r3 compile and bounded engineering LOOP
- **WHEN** `AMBP/sources.json` r3 is compiled and the engineering LOOP is reported
- **THEN** PA-ASES compiler emits four PACK, dag, discovery and verified bundle with matching digest; engineering iterations are numbered 1..N with N≤5 and include execute/review/test/research/rca/repair/regression/acceptance; product L3 remains capped at 3

#### Scenario: Delivery evidence and honesty boundary
- **WHEN** v0.3.0 delivery is claimed
- **THEN** full pytest raw, E2E, fresh review, secret scan, wheel/install/restore or rollback, manifest, GitHub readback and clean clone are present; `1+1>2`/quality/cost superiority remain NOT_PROVEN, Native Plan LIMITED, host_authenticity_verified=false, PA PRODUCT_HOLD/J5 pending, licenses PENDING, formal release NOT_AUTHORIZED
