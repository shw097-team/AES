# AES Capability Specification — `build-aes`（v0.5.0 / AMBP 2026.12.21-r7）

本規格為 AES v0.5.0／AMBP `2026.12.21-r7` 的規範性契約。`MUST`／`SHALL` 為必要條件；缺證據、tamper、skip 或未量測值不得視為 PASS。**狀態分離：**AMBP 文件治理基線為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；runtime 為 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`，R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY），R2-P7-PG 與 R2-P8 為 `AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED`（runtime 仍 PLANNED），不得寫成 host attestation 或正式 qualification。驗收狀態紀律：文件契約可為 `DOC_CONTRACT_TESTED`，未實作 runtime AC（AC-57..58）為 `PLANNED`，只有真實 executable test／raw／evidence class 才可 `PASS_TESTED`。Owner 已撤回前版相對優勢比較需求與原意；CEE 固定描述性 `DESCRIPTIVE_ONLY`。CKRS v0.5.0 為唯一基線；PA-ASES PRODUCT_HOLD／J5 pending、licenses PENDING、formal release NOT_AUTHORIZED、`host_authenticity_verified=false`、`TEST_ENV_ONLY` 不變。

## ADDED Requirements

### Requirement: REQ-AES-001 — Profile、主權邊界與 plugins

AES SHALL 以 3 個既有 plugin（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）、單一 `aes-joint` profile family 與 `python -m aes` CLI 組成；MUST NOT 新增第四 plugin、runtime、scheduler 或第二 canonical writer。`VERSION` MUST 為 `0.5.0`，`AMBP_REVISION` MUST 為 `2026.12.21-r7`；Main MUST 為唯一 merge/canonical writer；CKRS runtime 不依賴 PA-ASES。v0.5 目標是 thin execution control plane，不是 passive validator；其新增契約／adapter／gate 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY；見 REQ-AES-026..036）。

#### Scenario: 版本與 profile 可讀回
- **WHEN** 執行 `aes version`、`aes profile show` 或 `doctor`
- **THEN** 回傳 0.5.0／2026.12.21-r7、CKRS 0.5.0 與 profile 契約；doctor 唯讀且無失效項目

### Requirement: REQ-AES-002 — Host probe 與 portable ExecPlan fallback

Probe MUST 要求 goal、spawn、send、wait、close；plan token 為目前非 strict 路徑 optional。 caller/fixture 清單缺 plan token MUST 只在該次路徑回 `ok=true`、AVAILABLE、`plan_available=false`、`plan_mode=portable_execplan_fallback`、`host_authenticity_verified=false`；缺必要 group MUST 回 `BLOCKED_HOST_CAPABILITY` 與 missing。**此 probe 不是 host attestation，不得推論宿主永久無 Native Plan；strict native 需求由 REQ-AES-028 修訂。**

#### Scenario: 缺 native plan 或必要能力
- **WHEN** 以工具清單執行 `host-probe`
- **THEN** 缺 plan 時標 portable fallback；缺必要群組時 fail-closed，不得冒充 host attestation

### Requirement: REQ-AES-003 — ExecPlan DAG 與 write scope

目前 ExecPlan validator MUST 驗證 plan_id、plan_version、goal_id、status、tasks；task id 唯一、依賴存在、拒 cycle、Kahn 拓樸序；無依賴序的跨 lane write scope 重疊 MUST 拒；GoalCard 與 plan goal_id MUST 一致。v0.5 目標的 append-only PlanRevision/CAS/TaskSpec 由 REQ-AES-029 增補，舊 validator 保留作 regression。

#### Scenario: 合法 DAG 或重疊 scope
- **WHEN** 呼叫 `plan validate`
- **THEN** 合法 DAG 回 deterministic order；cycle、未知依賴、重複 id、重疊 scope 或 goal mismatch 非零拒絕

### Requirement: REQ-AES-004 — Legacy 0.6.x binding 僅歷史

v0.2 的 CKRS 0.6.1 binding 條文已被 REQ-017／019／021 取代；legacy 僅可作已保存反例證據的遷移稽核，activation MUST 拒絕 `AES_CKRS_BINDING_RECEIPT`，MUST NOT 作 active baseline。

#### Scenario: legacy activation
- **WHEN** 以 legacy binding 要求 activation
- **THEN** fail-closed 拒絕，不產生 active activation

### Requirement: REQ-AES-005 — 三輪 bounded delivery

delivery rounds MUST ≤3；round 1／2 FAILED→READY；ACCEPTED terminal；round 3 FAILED→EXHAUSTED；第 4 次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN；resume／rename／replan MUST NOT 重置；逾期與 stale MUST 拒。v0.5 目標的完整 AcceptanceReceipt 綁定由 REQ-AES-032 增補。

#### Scenario: 三輪失敗、early stop 與 resume
- **WHEN** 執行 round state machine
- **THEN** 狀態與 rounds_used 符合契約，terminal 不得重開

### Requirement: REQ-AES-006 — Effect identity、reconcile 與策略上限

effect_id MUST 穩定且分離 attempt_id；APPLIED 冪等；UNKNOWN 未 reconcile 封鎖；NOT_APPLIED 恰一次重試；同 mission／root cause 最多 2 distinct strategies，第 3 個 `STRATEGY_CAP`。v0.5 目標的 effect_id/attempt_id 公式與 ExecutionGrant/LaneLease 接線由 REQ-AES-030／032 增補。

#### Scenario: 重送、UNKNOWN 與第三策略
- **WHEN** 執行 effect／strategy API
- **THEN** 重送回 existing attempt；UNKNOWN 封鎖；第三策略拒

### Requirement: REQ-AES-007 — LaneMatrix 與隔離

CKRS full MUST 宣告 2–4 read-only lanes；active children ≤3；4 lanes 分波 `[3,1]`；canonical_writer=false；roles 限四種；lane_id 唯一；write scope 互斥；multi-lane 需 distinct worktree 與合法 base_commit；Python threads 不算 lanes。v0.5 目標要求真實 native subagents、實際 worktree/merge 與 HostEvent/DelegationReceipt，由 REQ-AES-031 增補。

#### Scenario: 四 lanes 與非法 lanes
- **WHEN** 呼叫 `lanes validate`
- **THEN** 合法 lanes 回 waves；重疊、重複、canonical writer、缺 worktree 等拒絕

### Requirement: REQ-AES-008 — Evidence axes 與誠實 receipt

provenance／independence／semantic_alignment／challenge MUST 分離；結構 receipt MUST 保留 `TEST_ENV_ONLY` 與 `host_authenticity_verified=false`；缺值 MUST 保留 MISSING／UNKNOWN／INSUFFICIENT，MUST NOT 當 0 或 true。

#### Scenario: 結構 receipt 與缺值
- **WHEN** 檢查 CKRS、host、CEE receipt
- **THEN** 無正式認證宣稱；缺值不被補成 PASS

### Requirement: REQ-AES-009 — CEE 描述性比較

CEE MUST 支援 preregister、status、seal-holdout、open-holdout、record-trial、evaluate；arms 至少 N／P／C／J；preregister 一次；trial cap／duplicate 拒；evaluate 只納完整配對並輸出描述性 metrics 與 legacy 觀測欄位；`claim_scope` MUST 恆為 `DESCRIPTIVE_ONLY`。

#### Scenario: CEE 完整流程
- **WHEN** 對 synthetic 或有效 study 執行 evaluate
- **THEN** 回傳描述性結果且 `claim_scope=DESCRIPTIVE_ONLY`；不作任何相對優勢主張

### Requirement: REQ-AES-010 — 讀取式組合與隔離

AES MUST NOT 寫入原始 PA-ASES_Workspace／CKRS_Workspace／source；runtime MUST NOT import pa_ases／ckrs；只以 CLI 或 read-only receipt 組合。所有子代理 `canonical_writer=false`；researcher／reviewer／verifier_readonly 唯讀；Maker 只可在 Main 授權的專屬 disjoint worktree/write_scope 寫入，Main 仍是唯一 canonical/merge writer。

#### Scenario: 隔離掃描
- **WHEN** 掃描 src/aes import 與路徑
- **THEN** stdlib-only、無 forbidden import、無 upstream 寫入；原 workspace 無變更

### Requirement: REQ-AES-011 — Manifest、readback 與 rollback

Manifest MUST 以相對 POSIX 路徑、SHA-256、bytes 記錄；verify MUST 偵測 missing、unlisted、hash/bytes mismatch、unsafe path、duplicate、count/total；交付僅 private candidate；回滾可用 revert／前一 commit／flag-off；MUST NOT 宣正式 release。

#### Scenario: Manifest tamper 與 rollback
- **WHEN** build／verify manifest 並演練 rollback
- **THEN** 正常回 ok；任一篡改 fail-closed；rollback 路徑存在

### Requirement: REQ-AES-012 — 安全與無人值守

Secrets／credentials MUST NOT 入 repo、log、receipt、artifact 或 argv；憑證只由本機 helper／環境使用；CLI MUST 背景安全、非互動；push 前 MUST secret scan 且 0 findings。

#### Scenario: Secret scan
- **WHEN** 執行 `scripts/secret_scan.py`
- **THEN** 0 findings；無 token／憑證內容

### Requirement: REQ-AES-013 — Activation 強制閘門

現行 Activation MUST 驗 GoalCard（M2–M4）、ACTIVE ExecPlan、LaneMatrix、HostCapabilityReceipt；register_activation MUST 每 mission 唯一，replay 冪等，不同 receipt `ACTIVATION_CONFLICT`；未登記的 round／effect begin MUST `ACTIVATION_REQUIRED`。v0.5 目標將 gate 延伸到 PA-ASES strict execute 每次 task/effect 前 `verify-grant`，由 REQ-AES-030 增補。

#### Scenario: 缺 activation 或衝突
- **WHEN** 執行 activation／round begin
- **THEN** 未登記拒；合法 receipt 成功；衝突拒

### Requirement: REQ-AES-014 — Effect mission scope

所有 effect API 與 CLI MUST 要 non-empty mission_id；缺 MUST `INVALID_SCOPE`／`BAD_ARGUMENTS`；跨 mission MUST `EFFECT_MISSION_MISMATCH`。

#### Scenario: 跨 mission effect
- **WHEN** 以另一 mission 操作 effect
- **THEN** fail-closed；不污染原 mission 狀態

### Requirement: REQ-AES-015 — CEE 完整性

Study MUST 重驗 prereg digest；trial 綁 registration digest；record 前 sealed holdout；evaluate 前 opened 且重驗 hash；MUST 有單 writer lock；confidence==1-alpha；pair_id strip；cost／tokens／wall 非負；synthetic evaluate `claim_scope=DESCRIPTIVE_ONLY`。

#### Scenario: Holdout／digest 篡改
- **WHEN** tamper state 或提前 evaluate
- **THEN** 以 CeeError 拒絕；synthetic 結果仍描述性

### Requirement: REQ-AES-016 — 契約與 CLI 硬化

Profile MUST 驗全欄位；scope 正規化與 traversal 拒；probe token 邊界；manifest exclude／self-exclude／symlink 防護；bundle 必要 5 成員、unique、role、安全路徑、digest；bridge root containment；argparse JSON error exit 2；`claim_status` 只允許 `native_plan_e2e`、`formal_release`，其他 key → `PROFILE_INVALID`。

#### Scenario: 退役 claim key 與契約篡改
- **WHEN** 載入含額外 claim key 的 profile
- **THEN** 回 `PROFILE_INVALID`；其他非法輸入各自 fail-closed

### Requirement: REQ-AES-017 — CKRS v0.5.0 baseline

Profile MUST pin CKRS 0.5.0 與 plugin tree `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`；0.6.1／0.6.2 MUST 視為 deprecated counterexamples 並拒作 active binding。

#### Scenario: CKRS 版本 pin
- **WHEN** 載入 profile 或作 legacy binding
- **THEN** 只接受 0.5.0；legacy 拒

### Requirement: REQ-AES-018 — P-1 Freeze & Import

P-1 MUST 保留 PA main 8a9493e／tree 54b886d 與 CKRS main 2ec7090／tree b48c570／plugin tree 6fbabda 的私有快照、baseline tag、SHA inventory；無 origin、無 cache/gitfile/secret；不改 plugin identity、不公開散布。P-1 完成不等於副本不可升級：原始上游唯讀，`AES-PA-ASES`／`AES-CKRS` 副本只能在保留 baseline 下另開 candidate branch/version 施工（REQ-AES-026）。

#### Scenario: P-1 快照核對
- **WHEN** 比對 freeze manifests 與上游
- **THEN** tree／plugin tree／inventory 一致；remote origin 已移除

### Requirement: REQ-AES-019 — CKRS v0.5 read-only bridge

Bridge MUST 驗 brief↔JIT、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report hash；輸出 `AES_CKRS_V050_BINDING_RECEIPT`、`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`；遇 legacy 0.6.x artifact 即拒。v0.5 目標的 research request/handoff 由 REQ-AES-033 增補，結構完整不等於語義品質。

#### Scenario: v0.5 run binding
- **WHEN** 對 fresh v0.5 run 執行 `bind-ckrs-v050`
- **THEN** 合法 run 產生 receipt；tamper／缺件拒

### Requirement: REQ-AES-020 — GoalKey 與 ACCEPTED binding

goal_key MUST 為 stable 64-hex；新 mission／binding alias 重用 key MUST `GOAL_KEY_CONFLICT`；ACCEPTED MUST 有 64-hex acceptance_digest 與非空 evidence_ref，缺 MUST `ACCEPTANCE_EVIDENCE_REQUIRED` 且保持 IN_FLIGHT。

#### Scenario: GoalKey alias 與缺驗收證據
- **WHEN** 重開同 key mission 或空證據 ACCEPTED
- **THEN** fail-closed；既有 rounds 不重置

### Requirement: REQ-AES-021 — Activation 消費 CKRS binding 與 live doctor

M2–M4 `--ckrs-full` MUST 有 v0.5 binding，缺 `CKRS_BINDING_REQUIRED`；M1 MUST single_lane_reason；doctor `--ckrs-root` MUST 比較 name／version／plugin tree／runtime_dependency，未提供標 NOT_PROVIDED，不符回 ok=false。

#### Scenario: CKRS full 缺件與 live doctor
- **WHEN** 執行 activation／doctor live
- **THEN** 缺件拒；live 相符才回 `VERIFIED_READBACK`

### Requirement: REQ-AES-022 — CEE provenance gate

非 synthetic trial MUST 有 telemetry_verified=true、非空 raw_ref 與 judge_provenance（judge_id、independent_of_maker=true、raw_ref）；缺／錯型 MUST `EVIDENCE_UNVERIFIED`；輸出僅描述性。

#### Scenario: 缺 provenance
- **WHEN** evaluate 非 synthetic 無 provenance trials
- **THEN** verdict EVIDENCE_UNVERIFIED、G0 false、claim_scope DESCRIPTIVE_ONLY

### Requirement: REQ-AES-023 — AMBP r5 與 bounded LOOP

AMBP sources r7 MUST 經 PA-ASES Blueprint Compiler 編成四 PACK、dag、discovery、bundle 並驗證、更新 lock digest；工程 LOOP ≤5、product L3 ≤3，分層；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。

#### Scenario: AMBP r5 與 LOOP 記錄
- **WHEN** bundle-info／verify 與 LOOP log 檢查
- **THEN** digest／成員正確；iterations 1..N≤5 且含完整階段

### Requirement: REQ-AES-024 — 交付證據與不變邊界

交付 MUST 有 pytest raw、E2E、fresh review、secret scan、manifest、build/install 或 rollback、push readback 與 clean clone；PA PRODUCT_HOLD／J5、licenses、native Plan LIMITED、formal release NOT_AUTHORIZED MUST 不變；不得把 AMBP 主用授權宣稱成 runtime 已完成。

#### Scenario: 交付驗證
- **WHEN** 執行 delivery checklist
- **THEN** 證據完整；邊界未放寬

### Requirement: REQ-AES-025 — Owner 撤回前版需求

Owner 2026-12-20 撤回前版相對優勢比較需求與原意；現行 AMBP、profile、CEE、README、AGENTS、current docs MUST NOT 再要求或產生該目標；profile MUST 拒退役 key；CEE MUST 固定 DESCRIPTIVE_ONLY；歷史 evidence 保留並標示歷史。

## v0.5.0 / R2 construction-ready amendments（REQ-AES-026..036）

下列需求為 **normative SHALL；REQ-AES-026..034 已於 v0.5.0/r6 實作並本地測試（TEST_ENV_ONLY）；REQ-AES-035（P7-PG）已 released；REQ-AES-036（P8）為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）**；它們內嵌 r2 的完整施工契約，不以外部報告作唯一規範。舊需求與新需求衝突時，以最新 Owner 指令、REQ-AES-026..036 的增補為準；舊行為保留作 legacy regression。

### Requirement: REQ-AES-026 — R2-P0 治理、基線、副本與狀態分離

AMBP v0.5.0/r7 MUST 標為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`，runtime MUST 為 `V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED`（TEST_ENV_ONLY）；R2-P0..R2-P7 MUST 已實作並本地測試，R2-P7-PG 與 R2-P8 MUST 保持 PLANNED，未實作項目 MUST NOT 標 DONE／PASS_TESTED。原始 `PA-ASES_Workspace`／`CKRS_Workspace`／`source` MUST 唯讀；`AES-PA-ASES`／`AES-CKRS` 為可升級副本，但只能另開 candidate branch/version，baseline commit/tree/tag／SHA inventory MUST 不移動，plugin identity/tag/ZIP/license MUST 不改、不公開散布。CR-AES-019／CR-AES-020、Owner v05／v06 授權、current docs／errata、baseline tests MUST 一致；Open Owner Decisions MUST 保持 OPEN。MUST NOT 新增第四 plugin/runtime/scheduler/常駐 daemon/第二 canonical writer；CEE 固定 `DESCRIPTIVE_ONLY`，退役比較 claim MUST NOT 恢復；所有 receipt MUST 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

#### Scenario: 治理主用不等於 runtime 完成
- **WHEN** 讀回 version、lock、AMBP docs 與 bundle
- **THEN** 同時看到 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`、runtime `IMPLEMENTED_LOCAL_TESTED`（TEST_ENV_ONLY）、P7-PG/P8 PLANNED、`NOT_AUTHORIZED`；無第四 plugin/runtime；baseline tag 未移動

### Requirement: REQ-AES-027 — R2-P1 vNext 契約、profile 與 control ledger migration

AES MUST 定義 GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、ActivationReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest/Handoff、AESIntegrationEvidenceManifest。profile/family MUST 維持 3 plugins＋1 active profile family＋1 CLI；legacy feature-off route MUST 保留。AES RoundGuard/SQLite MUST 是 mission/activation/grant/lease/effect/acceptance 唯一 mutable owner；migration MUST 新增 plans/plan_revisions/dispatch_tickets/host_events/host_event_verifications/execution_grants/grant_verifications/lane_leases/delegations/effect_attempts/acceptance_bindings/reviewer_receipts/research_handoffs。缺件、tamper、重複 ticket/event、過期 grant/lease、多 ACTIVE plan、scope overlap、legacy CKRS 0.6.x MUST fail-closed。

#### Scenario: vNext 契約與 migration fail-closed
- **WHEN** R2-P1 實作後載入 vNext schema、SQLite migration 與負 fixtures
- **THEN** 舊表可讀、legacy 測試不倒退；所有缺件/篡改/重放拒絕；本 AMBP 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）

### Requirement: REQ-AES-028 — R2-P2 Native Goal/Plan adapter 與 NativeBindingReceipt

Native Plan MUST 指 Codex 原生 Goal/Plan/Plan mode 能力，不是 AES ExecPlan JSON，也不由單一 `update_plan` token／fixture 判定。AES MUST 以 `host_adapter.py` pin 並解析真實 source_interface、host version、raw_source_ref、source_digest、observed_at、freshness、goal/plan refs；只有位於 pinned `AES_HOST_RAW_ROOT` 下且經實際 raw artifact/parser 驗證才可 `HOST_RAW_VERIFIED_LOCAL`（仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`）；caller 自填同形 JSON 只可 `COOPERATIVE_OBSERVATION`，MUST NOT 進 strict E2E。無可讀介面 MUST 才 `NATIVE_BINDING_UNAVAILABLE`／`BLOCKED_HOST_CAPABILITY` 並允許 portable fallback `LIMITED`。固定 fixture `plan_available=false` MUST NOT 推論宿主無 Native Plan；無真 raw receipt MUST NOT 宣 native_plan_e2e PASS。命令 `aes plan import-native/revise/activate/supersede`、orchestrate 系列 MUST 由 v0.5.0/r7 的 `IMPLEMENTED_LOCAL_TESTED` 路徑提供（TEST_ENV_ONLY）；不得宣稱 host attestation。

#### Scenario: 真 raw 才可 strict
- **WHEN** 對 fixture/caller JSON 與真 raw host readback 做 gate 判定
- **THEN** 前者只 cooperative 或 LIMITED；真 raw 可驗證 local；不把任一結果宣成 host attestation

### Requirement: REQ-AES-029 — R2-P2 活 Plan 權威與 append-only PlanRevision CAS

權威分層 MUST 為：AMBP/OpenSpec＋accepted AC＝需求/規格/驗收權威；Native Plan/Tasks＝執行視圖；AES `plan_registry`＝唯一 append-only 控制記錄；PA checkpoint／CKRS JIT state＝從屬 run receipts，不是第二可編輯 Plan。GoalBinding MUST 含 mission_id、goal_key、goal_id、objective_digest、native_goal_ref、source、bound_at、host_receipt_id。TaskSpec MUST 含 task_id、depends_on、lane_id、非空 write_scope、expected、input_digest、acceptance_ref、rollback_ref。PlanRevision MUST 含 plan_id、遞增 revision、base_digest、goal_id、status、tasks、digest；舊版 immutable，每 mission 至多 1 ACTIVE。revise MUST 以 expected_revision/base_digest 在 SQLite `BEGIN IMMEDIATE` CAS；過期 MUST 拒；舊版 SUPERSEDED 且保留 lineage；變更 task 及下游 MUST `REVISION_INVALIDATED`；activation MUST 綁 goal_digest/plan_id/revision/plan_digest。

#### Scenario: revision CAS 與 invalidation
- **WHEN** 在實作後對 ACTIVE revision 提交正確與過期 base digest 的 revise
- **THEN** 正確者產生新 ACTIVE 並失效受影響 task；過期者拒；多 ACTIVE 或覆寫舊版拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-030 — R2-P3 execution gate、ExecutionGrant/LaneLease 與 PA-ASES 接線

AES MUST 是 activation/grant/lease/effect/acceptance 唯一決策權威；PA-ASES MUST 只存從屬 checkpoint/raw receipts，不得自發 lease/retry/reconcile/terminal。ExecutionGrant MUST 含 grant_id、activation_id+digest、mission_id、goal_digest、plan_id/revision/digest、task_id、lane_id、role、write_scope、profile/mode、ticket_id、issuer、lease_id、fencing_token、issued_at/expires_at、digest、state。GrantVerificationReceipt MUST 每次由 AES CLI 新鮮產生 decision `ALLOW|DENY`。PA strict `execute --aes-root --grant` MUST 在啟動、每 task、每 effect 前呼叫 `aes orchestrate verify-grant`；DENY、AES 不可讀、timeout、過期、撤銷、錯 mission/task/lane/scope、tamper MUST exit 2、零 checkpoint、零 effect。AES MUST 先持久化 grant/lease fence/AUTHORIZED intent 再發 grant；PA checkpoint key MUST 含 grant_id/lease_id/attempt_id；effect 後 AES commit 前崩潰 MUST 轉 `UNKNOWN` 並封鎖／readback reconcile；只有明確 NOT_APPLIED 才可在同一 effect_id 新 attempt 一次；兩 store 不一致 MUST HOLD。strict profile 每任務 MUST 有 GoalCard＋PlanRevision＋Activation；可分離 lane ≥2 MUST 真並行，單 slice MUST `SINGLE_LANE_JUSTIFIED`。所有新命令與 PA 接線 MUST 由 v0.5.0/r7 的 IMPLEMENTED_LOCAL_TESTED 路徑提供（TEST_ENV_ONLY）。

#### Scenario: DENY 與崩潰 fail-closed
- **WHEN** 未 activation／缺過期撤銷 grant／錯 scope／AES state 不可讀，或 effect 後 commit 前崩潰
- **THEN** 拒絕且零效果；崩潰轉 UNKNOWN 不自動重送；只有 readback NOT_APPLIED 才一次 retry；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-031 — R2-P4 native subagents/worktrees、DelegationReceipt 與 Main merge

DispatchTicket MUST 單次使用且本身不授權效果；native task MUST 走 `next → AES grant/lease → native spawn → record-event → result`。HostEventEnvelope MUST 含 event/ticket/type/parent-child host IDs/start-end/worktree/base-head commits/raw ref+digest/source interface/host version/observed_at；HostEventVerificationReceipt MUST 驗 raw 並記 evidence_class 與 claim_ceiling `TEST_ENV_ONLY_NOT_ATTESTATION`；重播同 digest 冪等、不同 digest 拒。DelegationReceipt MUST 記 delegation/ticket/lane、parent-child host session IDs、時間、worktree base/head、write_scope、output digest、verification refs、merged commit。AES MUST 是唯一 LaneLease owner；worktree checker MUST 驗實際 git worktree/base-head/scope 互斥/active children ≤3。真並行最低門檻 MUST ≥2 distinct child IDs、timestamp 重疊>0、2 disjoint real worktrees、Main merge、受影響整合回歸。sequential／Python threads／同 cwd／重疊 scope／假 child ID／無 raw／重播 ticket／caller snapshot MUST 拒或不進 strict；無 raw 只可 cooperative；缺能力 BLOCKED。

#### Scenario: 真並行門檻與反例
- **WHEN** R2-P4 在授權 temp repo 真跑兩個 native child 與 disjoint worktrees
- **THEN** 收據顯示真重疊、Main merge、回歸 PASS；反例拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-032 — R2-P5 bounded L3、EffectAttempt、AcceptanceReceipt、預算與 no-progress

三輪、early stop、resume/rename/replan 不重置、同 root cause 最多 2 策略 MUST 保留。ACCEPTED MUST 綁完整 AcceptanceReceipt：subject_digest、goal_digest、plan_digest、exact_cases、oracle_digest、test_raw_ref、fresh_review_ref、round_no、verdict、digest；缺任一 receipt MUST 拒。effect_id MUST `sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)`；attempt_id MUST `sha256(plan_revision|round|lane|nonce)` 且 key 含 grant/lease；APPLIED 冪等、UNKNOWN 封鎖待 reconcile、NOT_APPLIED 至多一次 retry、跨 mission/lane 不重用。PA recovery MUST 只保存 subordinate raw/evidence，不自行判 UNKNOWN/retry。Host telemetry MUST 只收真 receipt 的 wall/tool turns/spawn/tokens/cost，缺 MUST `UNKNOWN`/null 不補 0；soft/hard budget 僅真 source 才可 enforced；no-progress MUST 檢查 artifact delta 與重複 tool+args，達上限停並保留 partial；第 4 次 begin／alias 重置／UNKNOWN 重送／第二次 retry／tamper MUST fail-closed。

#### Scenario: 故障注入與 no-progress
- **WHEN** R2-P5 注入第四次 begin、alias、UNKNOWN、tamper 與重複工具呼叫
- **THEN** 全 fail-closed 或停止 partial；telemetry 缺為 UNKNOWN；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-033 — R2-P6 CKRS v0.5 研究接合與 ResearchRequest/Handoff

AES MUST 以 pinned CKRS v0.5.0 CLI 產生 ResearchBrief/OutcomeContract；Main MUST 以 native research 子代理/唯讀 lanes 執行 JIT/search/evidence；完成後 MUST 核對 evidence-verify、report-audit、ledger-summary、manifest-build/verify 與 brief↔jit-state↔query-summary↔report-audit↔delivery-manifest digest，並 collect `CKRSResearchRequest/Handoff`（request_id/mission/scope/outcome_contract/run_id/brief_digest/jit_status/query_summary_digest/report_audit_digest/manifest_digest/evidence_ref/limitations），綁 mission/goal/plan revision/lane。`AES-CKRS` candidate branch MUST 只新增 read-only `aes-handoff` 匯出驗證，不改 v0.5 core，`runtime_dependency_on_pa_ases=false`；0.6.1/0.6.2 legacy、tamper、缺件 MUST 拒。handoff MUST 綁 TaskSpec input_digest/expected；`jit-state.complete=true` MUST NOT 當語義 PASS；結構完整與語義品質分開；synthetic demo 非研究證據。

#### Scenario: v0.5 handoff digest 綁定
- **WHEN** R2-P6 對真實小 v0.5 run collect handoff 並供 task 引用
- **THEN** 全 digest 對齊、task 可引用、0.6.x 拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-034 — R2-P7 PA assure/deliver、fresh ReviewerReceipt、統一 manifest 與 rollback

PA-ASES candidate assure/deliver/doctor MUST 消費 AES activation、PlanRevision、DelegationReceipt、worktree、effect、fresh review；deliver MUST 綁 accepted candidate digest、dist manifest、install receipt、LKG rollback receipt，formal release/HOLD MUST 不變。AES MAY 新增 `paases_evidence.py` 並擴充 evidence，產 `AESIntegrationEvidenceManifest`；路徑 MUST 相對 POSIX、SHA-256、bytes，missing/unlisted/tamper/unsafe/symlink/reparse/duplicate/count/total mismatch MUST 拒。ReviewerReceipt MUST 含 reviewer_context_id（新 session/context）、candidate_digest、scope、plan_digest、oracle_digest、read_only=true、no_repair=true、verdict、raw_ref、created_at；maker 自審、同 session/context、曾修補者 MUST NOT ACCEPT；fresh review 非正式 signer。完整 E2E MUST 至少 1 個授權任務：真 Native Goal/Plan raw→strict activation→≥2 disjoint worktree 真並行→Main merge→fresh review→受影響回歸→private candidate delivery/rollback；做不到 MUST 只回 LIMITED/BLOCKED/HOLD。

#### Scenario: 統一收據鏈與新 context review
- **WHEN** R2-P7 完成後驗 manifest、PA 收據與 fresh ReviewerReceipt
- **THEN** 同 digest、0 mismatch、self-review/同 context/缺件拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-035 — R2-P7-PG Promotion Gate、enforcement matrix 與 claim 邊界

R2-P7 完成 MUST 只代表 candidate branch/version 可讀回可審查；MUST NOT 自動更新 main pin/profile/lock、合入 base branch、改 plugin identity/baseline tag。Promotion 前 MUST 有 Owner 明示核准與 candidate commit/tree/version、plugin tree digest、AMBP bundle/lock、統一 manifest、pytest raw、E2E raw、fresh review、secret scan 0、rollback/LKG；未過 Gate MUST 維持未 promoted 狀態（R2-P0..R2-P7 僅本地 TEST_ENV_ONLY），不得叫正式版本、不得推 public cloud、不得解除 PRODUCT_HOLD/license/release。Enforcement MUST 分級：AES/PA CLI managed paths machine-enforced；Main voluntary native tool calls cooperative；native direct/shell MUST `UNENFORCED_NATIVE_DIRECT`/`OUT_OF_STRICT_SCOPE`，不得宣 strict pass；未經 Owner CR MUST NOT 新增 host hook/sandbox。所有 receipt MUST `TEST_ENV_ONLY`/`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`、claim ceiling `TEST_ENV_ONLY_NOT_ATTESTATION`；PA PRODUCT_HOLD/J5 pending、CKRS/AES license PENDING、formal release NOT_AUTHORIZED MUST 不變；CEE MUST 固定 `DESCRIPTIVE_ONLY`，恢復比較/優勢 claim 需新 Owner CR。

#### Scenario: Promotion Gate 與不可繞過邊界
- **WHEN** candidate 想改 main pin/lock/tag，或以 native direct 宣 strict pass
- **THEN** 未經 Owner 明示即拒；native direct 記 out-of-scope；CEE 僅描述性；目前狀態 PLANNED

### Requirement: REQ-AES-036 — R2-P8 可選方法能力、CI 硬化與防降級

OIRP sibling skill、AIKD capability pack、SBB `fde-sbb`、RCA `fde-rca`、CEE 描述性強化、hash-pinned requirements/CI required checks MUST 各自 PLANNED/另案 CR，不阻塞 R2-P0..R2-P7；MUST NOT 新增第五 plugin、獨立 runtime、第二研究引擎、第二 scheduler；MUST NOT 自批 formal spec、Owner 原意、J5 或 release；P8 通過也不改 HOLD/license/release。DoR MUST 十項全 Yes 才稱 construction-ready；防降級 MUST 保留自足 AMBP（外部研究僅 provenance）、current vs PLANNED 命令分列、R1–R14/T-C0..T-C11/Open Owner Decisions 可追溯、未實作 AC 不 PASS_TESTED、缺 raw/test node 不 DONE、thin 不降 passive、退休 claim 不恢復、v0.4 歷史不改寫、fixture 不證明宿主無 Native Plan、原始上游/tag/identity 不改。

#### Scenario: 可選 P8 與防降級
- **WHEN** 檢查 P8 範圍、DoR 與現行 normative 文件
- **THEN** P8 未核准不阻核心；無第五 plugin/runtime/entry/required check；所有 PLANNED 狀態與歷史證據界線保留

#### Scenario: 退役需求不再存在
- **WHEN** 檢查 profile、CEE、現行 normative 文件
- **THEN** 無退役 claim key；所有 CEE 結果 DESCRIPTIVE_ONLY；現行文件不出現該需求

## r2 R1–R14 與 T-C0–T-C11 自足追溯

| r2 需求 | 對應 |
|---|---|
| R1 單一 Owner/Main、角色分離 | REQ-001、010、026、034 |
| R2 3 plugins＋薄 profile、無第四 runtime | REQ-001、027、035 |
| R3 原始上游唯讀、副本 candidate 升級 | REQ-018、026、035 |
| R4 CKRS v0.5.0 唯一基線 | REQ-017、019、033 |
| R5 Native Plan 真 adapter／fixture 禁令 | REQ-002、028 |
| R6 AES strict gate／PA 執行前 ALLOW | REQ-013、029、030 |
| R7 真 native subagents/worktrees/Main merge | REQ-007、031 |
| R8 有界 LOOP／L3／effect/UNKNOWN | REQ-005、006、023、032 |
| R9 append-only PlanRevision／CAS／invalidation | REQ-003、020、029 |
| R10 CKRS research handoff | REQ-019、021、033 |
| R11 統一證據鏈／fresh ReviewerReceipt | REQ-008、011、034 |
| R12 CEE 固定描述性／退役 claim | REQ-009、015、022、025、035 |
| R13 HOLD/license/release 不變 | REQ-024、035 |
| R14 strict profile／single-lane reason | REQ-030 |

| r2 驗收軸 | 對應 |
|---|---|
| T-C0 baseline/upstream/文件 | AC-37 DOC＋AC-48 本地 PASS_TESTED；AC-14/26/27 回歸 |
| T-C1 vNext schema/CAS | AC-38/49/51 DOC＋本地 PASS_TESTED |
| T-C2 本機 raw vs fixture | AC-39/50 DOC＋本地 PASS_TESTED（結構） |
| T-C3 grant/ALLOW/deny gate | AC-41/52 DOC＋本地 PASS_TESTED |
| T-C4 worktree／並行結構 | AC-42/53 DOC＋本地 PASS_TESTED（fixture） |
| T-C5 三輪／effect／retry | AC-43/54 DOC＋本地 PASS_TESTED；AC-05..08 回歸 |
| T-C6 CKRS handoff | AC-44/55 DOC＋本地 PASS_TESTED（結構） |
| T-C7 統一 manifest／PA receipt／review | AC-45/56 DOC＋本地 PASS_TESTED（fixture） |
| T-C8 CEE descriptive/provenance | AC-09/21/32/36＋AC-46 DOC |
| T-C9 legacy regression/traceability | AC-14/33/34/35、`test_r5_ambp_upgrade.py` |
| T-C10 cross-store crash/lease/grant | AC-41/52 DOC＋本地 PASS_TESTED＋AC-57 PLANNED |
| T-C11 Promotion Gate | AC-46 DOC＋AC-57 PLANNED |


## AMBP r7 全域升級需求（REQ-AES-037..047）


### Requirement: REQ-AES-037 — AMBP r7 主用＋可執行施工定案

AMBP r7 主用＋可執行施工定案：依三藍圖（AES_全域藍圖 r2、AES-CKRS_升級藍圖 r1、AES-PA-ASES_升級藍圖 r1）與本 SESSION 研究，將現版 AMBP 由 2026.12.20-r6 升級為 2026.12.21-r7；AMBP governance 為 AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION（主用＋可執行施工），既有 v0.5.0 package release／tag 不變；R2-P8 由 PLANNED 轉為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED，實際 P8 runtime 未實作前仍 PLANNED，不得以文件冒充實作或 PASS_TESTED。

#### Scenario: AMBP r7 主用＋可執行施工定案
- **WHEN** 檢查 GOAL/MASTER/README/lock/profile/CR-AES-022/Owner authorization r7
- **THEN** r7 與 AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION 一致；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED 且 runtime 仍 PLANNED


### Requirement: REQ-AES-038 — 同 DB 控制面一致性

同 DB 控制面一致性（CR-U04）：RoundGuard 與 vNext control_ledger 共用同一 SQLite；goal_bindings 同 mission 既有 row 須被 RoundGuard.init 沿用（INSERT OR IGNORE）；plan_registry.bind_goal 對 binding_json IS NULL 的 RoundGuard row 須驗 goal_key 相同後補寫或回具名錯誤，不得 TypeError；activation 收斂為單一權威（RoundGuard 接受 v2 或共用 digest 介面）；補 same-DB E2E 正負測與原回歸。

#### Scenario: 同 DB 控制面一致性
- **WHEN** 同一 state.db 執行 plan import-native→round init→orchestrate activate→round begin→effect→finish
- **THEN** 全流程通過；goal_bindings 同 mission 沿用；binding_json NULL 具名處理；activation 單一權威


### Requirement: REQ-AES-039 — OIRP 候選契約

OIRP（Owner Intent Reconstruction & Preservation，R2-P8）：AES-PA-ASES candidate 以 sibling skill/reference owner-intent-reconstruct 與 blueprint-compile admission 實作 DISCOVERY 原意原子、role 缺失拒／不默認 explicit、source→atom→body→REQ→case 反向閉合；不新增第四 plugin/runtime/scheduler；未實作前只可 reference/preview，不得標 runtime PASS_TESTED。

#### Scenario: OIRP 候選契約
- **WHEN** 檢查 AES-PA-ASES candidate 的 owner-intent-reconstruct reference/skill 與 compiler role strict projection
- **THEN** role 缺失拒、不默認 explicit；未實作前只可 preview 不得 PASS_TESTED


### Requirement: REQ-AES-040 — AIKD 候選契約

AIKD（AI Knowledge Distillation，R2-P8）：AES-CKRS candidate 以 research/references/knowledge capability pack 承接 DOC-00 術語考古、EEE 保護、五 route／12-slot、source/semantic/body 三分母、capsule+prose 與獨立 NRTV 契約；保留 AIKD 歷史 model/persona 邊界與 consent；未達 replacement 門檻只可 partial preview，不得宣稱完整替換。

#### Scenario: AIKD 候選契約
- **WHEN** 檢查 AES-CKRS research/references/knowledge 的 AIKD 契約與 NRTV 邊界
- **THEN** DOC-00/EEE/12-slot/body+NRTV 完整；partial preview 紀律；不宣完整替換


### Requirement: REQ-AES-041 — CEE 僅描述性

CEE 描述性（comparative-evaluation，R2-P8）：AES-PA-ASES candidate sibling skill comparative-evaluation 與 AES cee.py adapter 僅輸出 DESCRIPTIVE_ONLY 診斷；不得恢復已撤回之相對優勢比較需求／門檻／claim keys；evidence-verify 加嚴 independence／semantic alignment／triggered challenge，保留結構上限。

#### Scenario: CEE 僅描述性
- **WHEN** 檢查 comparative-evaluation skill/ref 與 AES cee.py adapter
- **THEN** DESCRIPTIVE_ONLY；退役 claim keys 被拒；不得恢復相對優勢門檻


### Requirement: REQ-AES-042 — SBB 候選契約

SBB（Search Before Build，R2-P8）：AES-PA-ASES candidate sibling skill fde-sbb 實作 Named→Selected→Qualified→Active 與 DISCOVER/ADMIT/REASSESS；每工具 per-need grant/pin/license/smoke/exit；不得自動安裝、不得宣稱全部工具已准入或全部任務必經。

#### Scenario: SBB 候選契約
- **WHEN** 檢查 fde-sbb skill/ref 的 Named→Selected→Qualified→Active
- **THEN** per-tool pin/license/smoke/exit；不自動安裝


### Requirement: REQ-AES-043 — RCA Specialist 候選契約

RCA Specialist（R2-P8）：AES-PA-ASES candidate sibling skill fde-rca 與（若宿主支援）.codex/agents/rca_investigator.toml 實作 R0–R3／八責任／最小 fix handoff；CKRS technical-investigation C08 提供可重放材料；不寫 canonical、不改 oracle、不開第二完整 workflow、證據不足標 UNVERIFIED。

#### Scenario: RCA Specialist 候選契約
- **WHEN** 檢查 fde-rca skill/ref 與 rca_investigator config、CKRS C08 handoff
- **THEN** R0–R3／八責任；不改 oracle、不開第二完整 workflow


### Requirement: REQ-AES-044 — strict gate/Assure/Deliver/evidence 加嚴

strict gate／Assure／Deliver／evidence 加嚴（R2-P8）：AES paases_evidence.validate_assure_receipt 於 strict path 強制 trusted expected subject/IDs 與 raw digest；paases_bridge.verify_bundle 版本化合法 exact member profile；PA AesGrantGate 以 approved aes_root/state_db ACL/lease fencing 每 phase 呼叫 verify-grant；缺證據 fail-closed。

#### Scenario: strict gate/Assure/Deliver/evidence 加嚴
- **WHEN** 檢查 paases_evidence、paases_bridge、AesGrantGate 的 expected/raw/exact members/trusted root/ACL/fencing
- **THEN** 缺證據 fail-closed；正負測全過


### Requirement: REQ-AES-045 — CKRS handoff 與 tree pin 對帳

CKRS 0.5.0 handoff 與 tree pin 對帳（R2-P8）：先重現並修復藍圖所載 CKRS 兩個歷史 CI 紅測（symlink fixture cleanup、pyc 污染 private-material scan），保留 traversal/secret assertion；strict_guard.py 加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension fail-closed；research_adapter/ckrs_v050_bridge 加 request/brief/scope/plan/task binding 與 snapshot；核對 local/remote CKRS tree pin（6fbabda baseline、0972acb candidate、remote b5a4a6a mismatch）並登錄 CR。

#### Scenario: CKRS handoff 與 tree pin 對帳
- **WHEN** 重現 CKRS 兩個歷史紅測並修復；檢查 strict_guard 與 tree pin
- **THEN** Linux/Windows red→green；6fbabda/0972acb/b5a4a6a 對帳完成


### Requirement: REQ-AES-046 — Native host／真 lanes／CI 候選／版本分離

Native host／真 lanes／CI 候選／版本分離（R2-P8）：M2/M3/M4 需 HostCapabilityReceipt，無 native plan 不得升 M3；host raw export 寫入 AES_HOST_RAW_ROOT 產生 HOST_RAW_VERIFIED_LOCAL；真 subagent/worktree HostEvent 與 DelegationReceipt；optional hash-pinned CI candidate workflow 不改 required check；版本化 promotion 須 Owner 明示，AMBP r7 主用可施工不等於新版本 release。

#### Scenario: Native host／真 lanes／CI 候選／版本分離
- **WHEN** 檢查 host raw/plan、真 worktree/subagent receipts、optional CI、promotion gate
- **THEN** 缺 host 回 BLOCKED_HOST_CAPABILITY；版本化 promotion 須 Owner 明示


### Requirement: REQ-AES-047 — 工具鏈覆蓋與防降級

工具鏈覆蓋、具名與防降級：AMBP r7 必須有具名工具／技術／選型／工作流／開源項目覆蓋矩陣（AES／CKRS／PA-ASES Blueprint Compiler／FDE Stack／QMD／pytest／GitHub／gh 缺裝狀態等），區分已安裝／可用／未安裝／BLOCKED；不得自動安裝或誇稱全部工具准入；plugin-dist runtime 與 repo 同步；secret scan 0；manifest 與 remote readback 一致。

#### Scenario: 工具鏈覆蓋與防降級
- **WHEN** 檢查 AMBP/r7/TOOLCHAIN-COVERAGE.tsv 與 plugin-dist runtime/manifest/secret scan
- **THEN** 具名工具矩陣存在；狀態誠實；runtime 同步；secret scan 0

