# AES Capability Specification — `build-aes`（v0.7.0 / AMBP 2026.12.21-r8）

本規格為 AES v0.7.0／AMBP `2026.12.21-r8` 的規範性契約。`MUST`／`SHALL` 為必要條件；缺證據、tamper、skip 或未量測值不得視為 PASS。**狀態分離：**AMBP 文件治理基線為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`；runtime 為 `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`，R2-P0..R2-P8 全部已實作並本地測試（TEST_ENV_ONLY），不得寫成 host attestation 或正式 qualification。驗收狀態紀律：文件契約可為 `DOC_CONTRACT_TESTED`，P8 runtime AC（AC-57..58、60..68、72、74、75、77）均為 `PASS_TESTED`，文件契約為 `DOC_CONTRACT_TESTED`。Owner 已撤回前版相對優勢比較需求與原意；CEE 固定描述性 `DESCRIPTIVE_ONLY`。CKRS v0.6.0 為現行基線；作品授權 PENDING；外部獨立評測、J5／宿主簽章列可選待辦、`host_authenticity_verified=false`、`TEST_ENV_ONLY` 不變。

## ADDED Requirements

### Requirement: REQ-AES-001 — Profile、主權邊界與 plugins

AES SHALL 以 3 個既有 plugin（blueprint-compiler 0.4.0、fde-stack 0.2.0、CKRS 0.6.0）、單一 `aes-joint` profile family 與 `python -m aes` CLI 組成；MUST NOT 新增第四 plugin、runtime、scheduler 或第二 canonical writer。`VERSION` MUST 為 `0.7.0`，`AMBP_REVISION` MUST 為 `2026.12.21-r8`；Main MUST 為唯一 merge/canonical writer；CKRS runtime 不依賴 PA-ASES。AES 目標是 thin execution control plane，不是 passive validator；其契約／adapter／gate 已於 v0.7.0/r8 實作並本地測試（TEST_ENV_ONLY；見 REQ-AES-026..048）。

#### Scenario: 版本與 profile 可讀回
- **WHEN** 執行 `aes version`、`aes profile show` 或 `doctor`
- **THEN** 回傳 0.7.0／2026.12.21-r8、CKRS 0.6.0 與 profile 契約；doctor 唯讀且無失效項目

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

### Requirement: REQ-AES-017 — CKRS v0.6.0 baseline

Profile MUST pin CKRS 0.6.0 與 plugin tree `6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1`；舊 0.5.x／deprecated 0.6.x(舊) 只能作歷史遷移資料，不得作 active binding。

#### Scenario: CKRS 版本 pin
- **WHEN** 載入 profile 或作 legacy binding
- **THEN** 只接受 0.6.0；legacy 拒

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

AMBP sources r8 MUST 經 PA-ASES Blueprint Compiler 編成四 PACK、dag、discovery、bundle 並驗證、更新 lock digest；工程 LOOP ≤5、product L3 ≤3，分層；R2-P0..R2-P8 全部已實作並本地測試（TEST_ENV_ONLY）。

#### Scenario: AMBP r5 與 LOOP 記錄
- **WHEN** bundle-info／verify 與 LOOP log 檢查
- **THEN** digest／成員正確；iterations 1..N≤5 且含完整階段

### Requirement: REQ-AES-024 — 交付證據與不變邊界

交付 MUST 有 pytest raw、E2E、fresh review、secret scan、manifest、build/install 或 rollback、push readback 與 clean clone；作品授權、外部獨立評測、J5／宿主簽章為可選待辦；native Plan 本地證據與 TEST_ENV_ONLY 邊界保留；不得把 AMBP 主用授權宣稱成 runtime 已完成。

#### Scenario: 交付驗證
- **WHEN** 執行 delivery checklist
- **THEN** 證據完整；邊界未放寬

### Requirement: REQ-AES-025 — Owner 撤回前版需求

Owner 2026-12-20 撤回前版相對優勢比較需求與原意；現行 AMBP、profile、CEE、README、AGENTS、current docs MUST NOT 再要求或產生該目標；profile MUST 拒退役 key；CEE MUST 固定 DESCRIPTIVE_ONLY；歷史 evidence 保留並標示歷史。

## v0.7.0 / R2 construction-complete amendments（REQ-AES-026..036）

下列需求為 **normative SHALL；REQ-AES-026..036 均已實作並本地測試（TEST_ENV_ONLY）；P7-PG 已 released；R2-P8 全量 runtime 已完成**；它們內嵌 r2 的完整施工契約，不以外部報告作唯一規範。舊需求與新需求衝突時，以最新 Owner 指令、REQ-AES-026..036 的增補為準；舊行為保留作 legacy regression。

### Requirement: REQ-AES-026 — R2-P0 治理、基線、副本與狀態分離

AMBP r8 MUST 標為 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`，runtime MUST 為 `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`（TEST_ENV_ONLY）；R2-P0..R2-P8 MUST 全部已實作並本地測試，P8 runtime AC 為 PASS_TESTED。原始 `PA-ASES_Workspace`／`CKRS_Workspace`／`source` MUST 唯讀；`AES-PA-ASES`／`AES-CKRS` 為可升級副本，但只能另開 candidate branch/version，baseline commit/tree/tag／SHA inventory MUST 不移動，plugin identity/tag/ZIP/license MUST 不改、不公開散布。CR-AES-019／CR-AES-020、Owner v05／v06 授權、current docs／errata、baseline tests MUST 一致；Open Owner Decisions MUST 保持 OPEN。MUST NOT 新增第四 plugin/runtime/scheduler/常駐 daemon/第二 canonical writer；CEE 固定 `DESCRIPTIVE_ONLY`，退役比較 claim MUST NOT 恢復；所有 receipt MUST 為 `TEST_ENV_ONLY`、`host_authenticity_verified=false`。

#### Scenario: 治理主用不等於 runtime 完成
- **WHEN** 讀回 version、lock、AMBP docs 與 bundle
- **THEN** 同時看到 `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION`、runtime `V070_R2_P8_IMPLEMENTED_LOCAL_TESTED`（TEST_ENV_ONLY）、P7-PG released、P8 `IMPLEMENTED_LOCAL_TESTED`；無第四 plugin/runtime；baseline tag 未移動

### Requirement: REQ-AES-027 — R2-P1 vNext 契約、profile 與 control ledger migration

AES MUST 定義 GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、ActivationReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest/Handoff、AESIntegrationEvidenceManifest。profile/family MUST 維持 3 plugins＋1 active profile family＋1 CLI；legacy feature-off route MUST 保留。AES RoundGuard/SQLite MUST 是 mission/activation/grant/lease/effect/acceptance 唯一 mutable owner；migration MUST 新增 plans/plan_revisions/dispatch_tickets/host_events/host_event_verifications/execution_grants/grant_verifications/lane_leases/delegations/effect_attempts/acceptance_bindings/reviewer_receipts/research_handoffs。缺件、tamper、重複 ticket/event、過期 grant/lease、多 ACTIVE plan、scope overlap、legacy CKRS 0.6.x MUST fail-closed。

#### Scenario: vNext 契約與 migration fail-closed
- **WHEN** R2-P1 實作後載入 vNext schema、SQLite migration 與負 fixtures
- **THEN** 舊表可讀、legacy 測試不倒退；所有缺件/篡改/重放拒絕；本 AMBP 已於 v0.7.0/r8 實作並本地測試（TEST_ENV_ONLY）

### Requirement: REQ-AES-028 — R2-P2 Native Goal/Plan adapter 與 NativeBindingReceipt

Native Plan MUST 指 Codex 原生 Goal/Plan/Plan mode 能力，不是 AES ExecPlan JSON，也不由單一 `update_plan` token／fixture 判定。AES MUST 以 `host_adapter.py` pin 並解析真實 source_interface、host version、raw_source_ref、source_digest、observed_at、freshness、goal/plan refs；只有位於 pinned `AES_HOST_RAW_ROOT` 下且經實際 raw artifact/parser 驗證才可 `HOST_RAW_VERIFIED_LOCAL`（仍 `TEST_ENV_ONLY`、`host_authenticity_verified=false`）；caller 自填同形 JSON 只可 `COOPERATIVE_OBSERVATION`，MUST NOT 進 strict E2E。無可讀介面 MUST 才 `NATIVE_BINDING_UNAVAILABLE`／`BLOCKED_HOST_CAPABILITY` 並允許 portable fallback `LIMITED`。固定 fixture `plan_available=false` MUST NOT 推論宿主無 Native Plan；無真 raw receipt MUST NOT 宣 native_plan_e2e PASS。命令 `aes plan import-native/revise/activate/supersede`、orchestrate 系列 MUST 由 v0.7.0/r8 的 `IMPLEMENTED_LOCAL_TESTED` 路徑提供（TEST_ENV_ONLY）；不得宣稱 host attestation。

#### Scenario: 真 raw 才可 strict
- **WHEN** 對 fixture/caller JSON 與真 raw host readback 做 gate 判定
- **THEN** 前者只 cooperative 或 LIMITED；真 raw 可驗證 local；不把任一結果宣成 host attestation

### Requirement: REQ-AES-029 — R2-P2 活 Plan 權威與 append-only PlanRevision CAS

權威分層 MUST 為：AMBP/OpenSpec＋accepted AC＝需求/規格/驗收權威；Native Plan/Tasks＝執行視圖；AES `plan_registry`＝唯一 append-only 控制記錄；PA checkpoint／CKRS JIT state＝從屬 run receipts，不是第二可編輯 Plan。GoalBinding MUST 含 mission_id、goal_key、goal_id、objective_digest、native_goal_ref、source、bound_at、host_receipt_id。TaskSpec MUST 含 task_id、depends_on、lane_id、非空 write_scope、expected、input_digest、acceptance_ref、rollback_ref。PlanRevision MUST 含 plan_id、遞增 revision、base_digest、goal_id、status、tasks、digest；舊版 immutable，每 mission 至多 1 ACTIVE。revise MUST 以 expected_revision/base_digest 在 SQLite `BEGIN IMMEDIATE` CAS；過期 MUST 拒；舊版 SUPERSEDED 且保留 lineage；變更 task 及下游 MUST `REVISION_INVALIDATED`；activation MUST 綁 goal_digest/plan_id/revision/plan_digest。

#### Scenario: revision CAS 與 invalidation
- **WHEN** 在實作後對 ACTIVE revision 提交正確與過期 base digest 的 revise
- **THEN** 正確者產生新 ACTIVE 並失效受影響 task；過期者拒；多 ACTIVE 或覆寫舊版拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-030 — R2-P3 execution gate、ExecutionGrant/LaneLease 與 PA-ASES 接線

AES MUST 是 activation/grant/lease/effect/acceptance 唯一決策權威；PA-ASES MUST 只存從屬 checkpoint/raw receipts，不得自發 lease/retry/reconcile/terminal。ExecutionGrant MUST 含 grant_id、activation_id+digest、mission_id、goal_digest、plan_id/revision/digest、task_id、lane_id、role、write_scope、profile/mode、ticket_id、issuer、lease_id、fencing_token、issued_at/expires_at、digest、state。GrantVerificationReceipt MUST 每次由 AES CLI 新鮮產生 decision `ALLOW|DENY`。PA strict `execute --aes-root --grant` MUST 在啟動、每 task、每 effect 前呼叫 `aes orchestrate verify-grant`；DENY、AES 不可讀、timeout、過期、撤銷、錯 mission/task/lane/scope、tamper MUST exit 2、零 checkpoint、零 effect。AES MUST 先持久化 grant/lease fence/AUTHORIZED intent 再發 grant；PA checkpoint key MUST 含 grant_id/lease_id/attempt_id；effect 後 AES commit 前崩潰 MUST 轉 `UNKNOWN` 並封鎖／readback reconcile；只有明確 NOT_APPLIED 才可在同一 effect_id 新 attempt 一次；兩 store 不一致 MUST fail-closed BLOCKED_RECONCILE。strict profile 每任務 MUST 有 GoalCard＋PlanRevision＋Activation；可分離 lane ≥2 MUST 真並行，單 slice MUST `SINGLE_LANE_JUSTIFIED`。所有新命令與 PA 接線 MUST 由 v0.7.0/r8 的 IMPLEMENTED_LOCAL_TESTED 路徑提供（TEST_ENV_ONLY）。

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

AES MUST 以 pinned CKRS v0.6.0 CLI 產生 ResearchBrief/OutcomeContract；Main MUST 以 native research 子代理/唯讀 lanes 執行 JIT/search/evidence；完成後 MUST 核對 evidence-verify、report-audit、ledger-summary、manifest-build/verify 與 brief↔jit-state↔query-summary↔report-audit↔delivery-manifest digest，並 collect `CKRSResearchRequest/Handoff`（request_id/mission/scope/outcome_contract/run_id/brief_digest/jit_status/query_summary_digest/report_audit_digest/manifest_digest/evidence_ref/limitations），綁 mission/goal/plan revision/lane。`AES-CKRS` 0.6.0 runtime MUST 提供 read-only `aes-handoff` 匯出驗證，`runtime_dependency_on_pa_ases=false`；舊 legacy、tamper、缺件 MUST 拒。handoff MUST 綁 TaskSpec input_digest/expected；`jit-state.complete=true` MUST NOT 當語義 PASS；結構完整與語義品質分開；synthetic demo 非研究證據。

#### Scenario: v0.5 handoff digest 綁定
- **WHEN** R2-P6 對真實小 v0.5 run collect handoff 並供 task 引用
- **THEN** 全 digest 對齊、task 可引用、0.6.x 拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-034 — R2-P7 PA assure/deliver、fresh ReviewerReceipt、統一 manifest 與 rollback

PA-ASES assure/deliver/doctor MUST 消費 AES activation、PlanRevision、DelegationReceipt、worktree、effect、fresh review；deliver MUST 綁 accepted candidate digest、dist manifest、install receipt、LKG rollback receipt；作品授權與外部簽章列可選待辦。AES MAY 新增 `paases_evidence.py` 並擴充 evidence，產 `AESIntegrationEvidenceManifest`；路徑 MUST 相對 POSIX、SHA-256、bytes，missing/unlisted/tamper/unsafe/symlink/reparse/duplicate/count/total mismatch MUST 拒。ReviewerReceipt MUST 含 reviewer_context_id（新 session/context）、candidate_digest、scope、plan_digest、oracle_digest、read_only=true、no_repair=true、verdict、raw_ref、created_at；maker 自審、同 session/context、曾修補者 MUST NOT ACCEPT；fresh review 非正式 signer。完整 E2E MUST 至少 1 個授權任務：真 Native Goal/Plan raw→strict activation→≥2 disjoint worktree 真並行→Main merge→fresh review→受影響回歸→private candidate delivery/rollback；做不到 MUST fail-closed 回 LIMITED/BLOCKED。

#### Scenario: 統一收據鏈與新 context review
- **WHEN** R2-P7 完成後驗 manifest、PA 收據與 fresh ReviewerReceipt
- **THEN** 同 digest、0 mismatch、self-review/同 context/缺件拒；目前狀態 IMPLEMENTED_LOCAL_TESTED（TEST_ENV_ONLY）

### Requirement: REQ-AES-035 — R2-P7-PG Promotion Gate、enforcement matrix 與 claim 邊界

版本化 promotion MUST 有 Owner 明示核准（本輪為 Owner r10／CR-AES-025）與 commit/tree/version、plugin tree digest、AMBP bundle/lock、統一 manifest、pytest raw、dogfood/fresh review、secret scan 0、rollback/LKG；未經新 Owner CR MUST NOT 自動更新 main pin/profile/lock/tag/plugin identity。Enforcement MUST 分級：AES/PA CLI managed paths machine-enforced；Main voluntary native tool calls cooperative；native direct/shell MUST `UNENFORCED_NATIVE_DIRECT`/`OUT_OF_STRICT_SCOPE`，不得宣 strict pass；未經 Owner CR MUST NOT 新增 host hook/sandbox。所有 receipt MUST `TEST_ENV_ONLY`/`LOCAL_TEST_ENV_ONLY_STRUCTURAL`、`host_authenticity_verified=false`、claim ceiling `TEST_ENV_ONLY_NOT_ATTESTATION`；作品授權維持現狀、外部獨立評測與 J5／宿主簽章列可選待辦不阻斷；CEE MUST 固定 `DESCRIPTIVE_ONLY`，恢復比較/優勢 claim 需新 Owner CR。

#### Scenario: Promotion Gate 與不可繞過邊界
- **WHEN** candidate 想改 main pin/lock/tag，或以 native direct 宣 strict pass
- **THEN** 未經 Owner 明示即拒；native direct 記 out-of-scope；CEE 僅描述性；目前狀態 IMPLEMENTED_LOCAL_TESTED

### Requirement: REQ-AES-036 — R2-P8 可選方法能力、CI 硬化與防降級

OIRP、AIKD、SBB、RCA、CEE 描述性強化與 hash-pinned CI candidate MUST 已完成 runtime 實作與本地測試（TEST_ENV_ONLY）；MUST NOT 新增第五 plugin、獨立 runtime、第二研究引擎、第二 scheduler；MUST NOT 自批 formal spec、Owner 原意、J5 或 release；P8 通過不改作品授權、外部評測與 J5／宿主簽章為可選待辦之邊界。DoR MUST 十項全 Yes 才稱 construction-ready；防降級 MUST 保留自足 AMBP（外部研究僅 provenance）、現行與歷史命令分列、R1–R14/T-C0..T-C11/Open Owner Decisions 可追溯、未實作 AC 不 PASS_TESTED、缺 raw/test node 不 DONE、thin 不降 passive、退休 claim 不恢復、v0.4 歷史不改寫、fixture 不證明宿主無 Native Plan、原始上游/tag/identity 不改。

#### Scenario: 可選 P8 與防降級
- **WHEN** 檢查 P8 範圍、DoR 與現行 normative 文件
- **THEN** P8 runtime 已實作並通過；無第五 plugin/runtime/entry/required check；歷史證據界線保留

#### Scenario: 退役需求不再存在
- **WHEN** 檢查 profile、CEE、現行 normative 文件
- **THEN** 無退役 claim key；所有 CEE 結果 DESCRIPTIVE_ONLY；現行文件不出現該需求

## r2 R1–R14 與 T-C0–T-C11 自足追溯

| r2 需求 | 對應 |
|---|---|
| R1 單一 Owner/Main、角色分離 | REQ-001、010、026、034 |
| R2 3 plugins＋薄 profile、無第四 runtime | REQ-001、027、035 |
| R3 原始上游唯讀、副本 candidate 升級 | REQ-018、026、035 |
| R4 CKRS v0.6.0 現行基線 | REQ-017、019、033 |
| R5 Native Plan 真 adapter／fixture 禁令 | REQ-002、028 |
| R6 AES strict gate／PA 執行前 ALLOW | REQ-013、029、030 |
| R7 真 native subagents/worktrees/Main merge | REQ-007、031 |
| R8 有界 LOOP／L3／effect/UNKNOWN | REQ-005、006、023、032 |
| R9 append-only PlanRevision／CAS／invalidation | REQ-003、020、029 |
| R10 CKRS research handoff | REQ-019、021、033 |
| R11 統一證據鏈／fresh ReviewerReceipt | REQ-008、011、034 |
| R12 CEE 固定描述性／退役 claim | REQ-009、015、022、025、035 |
| R13 作品授權與外部簽章可選待辦 | REQ-024、035 |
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
| T-C10 cross-store crash/lease/grant | AC-41/52 DOC＋本地 PASS_TESTED＋AC-57 PASS_TESTED |
| T-C11 Promotion Gate | AC-46 DOC＋AC-57 PASS_TESTED |

## AMBP r8 全域升級需求（REQ-AES-037..048）

### Requirement: REQ-AES-037 — AMBP r8 主用＋可執行施工定案

AMBP r8 主用＋可執行施工定案：依 AES 全棧 LOOP 與 R2-P8 前輪 RCA，將 AMBP 由 2026.12.21-r7 升級為 2026.12.21-r8；R2-P8 全部 runtime 完成並本地測試，所有 P8 runtime AC 為 PASS_TESTED；作品授權、外部獨立評測、J5／宿主簽章列可選待辦，不阻斷。

#### Scenario: AMBP r8 主用＋可執行施工定案
- **WHEN** 驗證 REQ-AES-037 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-038 — 同 DB 控制面一致性

同 DB 控制面一致性（CR-U04）：RoundGuard 與 vNext control_ledger 共用同一 SQLite；goal_bindings 同 mission 既有 row 沿用；plan_registry 對 binding_json IS NULL 驗 goal_key 後補寫或具名錯誤；activation 收斂為單一權威；same-DB E2E 正負測通過。

#### Scenario: 同 DB 控制面一致性
- **WHEN** 驗證 REQ-AES-038 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-039 — OIRP runtime

OIRP（Owner Intent Reconstruction & Preservation，R2-P8 runtime）：PA-ASES 實作 compiler 嚴格 role projection、缺 role／非法 role 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI；未完整閉合只可 preview，admission 必須通過。

#### Scenario: OIRP runtime
- **WHEN** 驗證 REQ-AES-039 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-040 — AIKD runtime

AIKD（AI Knowledge Distillation，R2-P8 runtime）：CKRS 實作可執行 bounded runtime，支援 DOC-00 術語考古、EEE 保護、五 route／12-slot、source/semantic/body 三分母、capsule+prose、non-AIKD corpus、partial preview／replacement 門檻、consent/歷史 model/persona 邊界與可選 NRTV 介面；未達門檻只可 partial preview。

#### Scenario: AIKD runtime
- **WHEN** 驗證 REQ-AES-040 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-041 — CEE 描述性與 evidence-verify 加嚴

CEE 描述性（comparative-evaluation，R2-P8）：CEE 僅輸出 DESCRIPTIVE_ONLY、退役 claim keys 拒；CKRS evidence-verify 與 AES bridge 加嚴 semantic alignment／independent origins／triggered challenge，失敗證據不得 VERIFIED，保留結構上限。

#### Scenario: CEE 描述性與 evidence-verify 加嚴
- **WHEN** 驗證 REQ-AES-041 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-042 — SBB runtime

SBB（Search Before Build，R2-P8 runtime）：PA-ASES 實作 Named→Selected→Qualified→Active 嚴格狀態機與 DISCOVER/ADMIT/REASSESS；每工具 per-need grant/pin/license/smoke/exit、fallback/rollback；禁止自動安裝，輸出 SBB-DECISIONS；不得宣稱全部工具已准入。

#### Scenario: SBB runtime
- **WHEN** 驗證 REQ-AES-042 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-043 — RCA Specialist runtime

RCA Specialist（R2-P8 runtime）：PA-ASES 提供 fde-rca 與 .codex/agents/rca_investigator.toml、rca.py R0–R3／八責任／單一變因實驗／minimal fix handoff；CKRS technical-investigation C08 提供可重放材料；不改 oracle、不寫 canonical、不開第二完整 workflow，證據不足 UNVERIFIED。

#### Scenario: RCA Specialist runtime
- **WHEN** 驗證 REQ-AES-043 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-044 — strict gate／Assure／Deliver／evidence 加嚴

strict gate／Assure／Deliver／evidence 加嚴（R2-P8）：validate_assure_receipt strict 強制 trusted expected_exact_ids、explicit trusted raw root、expected subject 與 raw digest；paases_bridge 使用版本化 exact member profile 並拒 cache／未知成員；PA AesGrantGate 強制 approved AES root/state DB ACL/ownership、lease/fencing，每 phase verify-grant。

#### Scenario: strict gate／Assure／Deliver／evidence 加嚴
- **WHEN** 驗證 REQ-AES-044 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-045 — CKRS handoff 與 tree pin 對帳

CKRS handoff 與 tree pin 對帳（R2-P8）：CKRS 兩歷史紅已修並保留 traversal/secret assertion；strict_guard 加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension 並接入 exporter；AES handoff 強制 request/brief/scope/plan/task binding；tree pin registry 對帳 v0.5.0/v0.5.1/v0.5.2/v0.6.0 與歷史 remote。

#### Scenario: CKRS handoff 與 tree pin 對帳
- **WHEN** 驗證 REQ-AES-045 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-046 — Native host／真 lanes／CI 候選／版本分離

Native host／真 lanes／CI 候選／版本分離（R2-P8）：host raw export 限 AES_HOST_RAW_ROOT；probe_host 真實觀測本機 process/git 能力；M2/M3/M4 需 HostCapabilityReceipt；worktree/local host receipt 與 DelegationReceipt；hash-pinned CI candidate workflow 不改 required check；版本化 promotion 經 Owner 授權，外部宿主簽章列可選待辦。

#### Scenario: Native host／真 lanes／CI 候選／版本分離
- **WHEN** 驗證 REQ-AES-046 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-047 — 工具鏈覆蓋與防降級

工具鏈覆蓋、具名與防降級：AMBP r8 提供具名工具／技術／選型／工作流／開源項目覆蓋矩陣，AES／CKRS／PA Blueprint Compiler／FDE Stack 版本與通訊協定一致；plugin-dist runtime 與 repo 同步；secret scan 0；manifest 與 remote readback 一致；不得誇稱外部 qualification。

#### Scenario: 工具鏈覆蓋與防降級
- **WHEN** 驗證 REQ-AES-047 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-048 — R2-P8 全量驗收與交付

R2-P8 全量驗收與交付：所有 P8 runtime AC 必須有 executable code、negative-first test node、raw evidence；T-G28 七類整合 dogfood ≤3 rounds／2 strategies／fresh reviewer；完成版本化封裝、manifest、secret scan、install/readback 與 GitHub push；作品授權、外部獨立評測、J5／宿主簽章僅列可選待辦，不列阻斷。

#### Scenario: R2-P8 全量驗收與交付
- **WHEN** 驗證 REQ-AES-048 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-049 — 用途驅動治理（DOP）

用途驅動治理（DOP）：profile 宣告 purpose=PERSONAL_PRIVATE_COMMUNITY 與 nonblocking（作品授權選擇、外部獨立評測、J5/宿主簽章）；governance_route 對已裁定 optional 給 ADVISORY_NONBLOCKING 不阻斷、不重複詢問；真實安全/秘密/未授權公開發布/不可逆效果/越權仍 BLOCK_AFFECTED_SCOPE；內部可修缺陷 REPAIR_INTERNAL、宿主能力缺失 DEGRADE_SCOPED_LIMITED、範圍變更才 OWNER_DECISION。

#### Scenario: 用途驅動治理（DOP）
- **WHEN** 驗證 REQ-AES-049 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-050 — RCC 需求→能力→任務→驗收閉合

RCC 需求→能力→任務→驗收閉合：需求 universe 由 Owner atoms＋有效 requirements＋accepted CR 生成，不得由已完成 task 逆推或自行 optional 化；source→REQ→capability→task→DAG hard dependency→AC→raw evidence exact-set；拒孤兒、cycle、無證據 DONE；跨版 lineage 用 CARRIED_OPEN/VERIFIED_SAME_OUTCOME/SUPERSEDED_EQUIVALENT/DEFERRED_OWNER/BLOCKED_DEPENDENCY/WITHDRAWN_OWNER；remaining 為空且回歸/交付通過才 SCOPE_COMPLETE。

#### Scenario: RCC 需求→能力→任務→驗收閉合
- **WHEN** 驗證 REQ-AES-050 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-051 — closure runtime

closure runtime：新增 stdlib src/aes/closure.py 與 `aes closure project|verify|summary`；project 讀 sources/cases 生成帶 source/cases digest 的 AES_RCC_CLOSURE_CONTRACT（r8 baseline 48 REQ 標 VERIFIED_SAME_OUTCOME；r9 cohort REQ-049..060 必具 task+case）；verify 以 ledger 檢查 identity、exact cases、subject/oracle digest、raw/review ref、DAG 依賴 accepted、unexpected case；缺件 fail-closed 且只宣稱 STRUCTURAL_PASS_ONLY。

#### Scenario: closure runtime
- **WHEN** 驗證 REQ-AES-051 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-052 — TRC 工具落地義務

TRC 工具落地義務：Selected＋required/triggered＋已授權的工具必生成具名 obligation（15 欄位）；deadline 為 consumer ready 前的 DAG 硬依賴邊，只阻受影響 consumer；Resolved≠Installed≠Wired≠Qualified≠Active，Active 需真實消費 receipt；SBB 保持零副作用，安裝由 FDE Execute 在 ExecutionGrant 下用官方 installer/mise/uv/npm 執行；不適用工具須政策 disposition 與 fallback lineage。

#### Scenario: TRC 工具落地義務
- **WHEN** 驗證 REQ-AES-052 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-053 — TRC runtime

TRC runtime：新增 stdlib src/aes/tool_realization.py 與 `aes tools project|verify`；policy enum 七值；拒 UNRESOLVED/latest/mismatch pin、缺 probe/authorization/readback/install ref、未達 QUALIFIED/ACTIVE、consumer 未 consumed、consumer 不在 DAG、install_task 非 consumer 依賴邊、orphan consumer；NATIVE_PROVIDED 不重複安裝但需等價證據。

#### Scenario: TRC runtime
- **WHEN** 驗證 REQ-AES-053 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-054 — JIT 全能力路由

JIT 全能力路由：新增 stdlib src/aes/capability_routing.py 與 `aes capability registry|verify`；14 具名能力（CKRS 6、PA 6、AES 2）逐 task 被考慮；四狀態 INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY；需 trigger/authorized/status/reason/raw_ref/producer/consumer/consumption_ref；triggered+authorized 未調用為 ROUTING_VIOLATION、INVOKED 缺 consumer 為 ORPHAN_OUTPUT、未考慮為 UNCONSIDERED_CAPABILITY；全量考慮不等於全量調用。

#### Scenario: JIT 全能力路由
- **WHEN** 驗證 REQ-AES-054 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-055 — EDL 實質進化 Dogfood

EDL 實質進化 Dogfood：新增 scripts/edl_dogfood.py Tier B：真實缺陷 before 紅 → RCA/修補 → 同題重跑 after 綠 → holdout/regression → metrics；報告 version/ambp_revision 從套件動態讀取，不硬編；same oracle digest 才可 IMPROVED，否則 REJECTED；缺值維持 NOT_MEASURED 不補 0；保留 Tier A r8 7/7 作 conformance regression；不得以文件/收據代替能力改善。

#### Scenario: EDL 實質進化 Dogfood
- **WHEN** 驗證 REQ-AES-055 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-056 — CI 修補與潔淨 clone 可重現

CI 修補與潔淨 clone 可重現：validate.yml 與 non-required candidate workflow 檢出 pinned CKRS sibling（ref 1323841667cacc78aa30caf397e5c3415c32b1af）、--require-hashes lock、執行 pytest＋version＋doctor --ckrs-root＋verify-manifest；tests 以 AES_CKRS_TEST_ROOT 或 sibling 解析依賴，host process probe contract tests 用 deterministic fixture 模擬本機命令觀測並保留 missing-codex 負測；不改 required check identity/ruleset；候選不得借用歷史 PASS。

#### Scenario: CI 修補與潔淨 clone 可重現
- **WHEN** 驗證 REQ-AES-056 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-057 — closure preflight 結構預檢

closure preflight 結構預檢：新增 stdlib scripts/closure_preflight.py 比較 frozen contract 與 ledger projection（schema/identity/contract drift/acyclic/necessity/owner decision/orphan/exact case/accepted dependency/tool policy/pin/qualification/consumer/deadline）；輸出 STRUCTURAL_PASS_ONLY 或 FAIL_CLOSED，負測 exit 1。

#### Scenario: closure preflight 結構預檢
- **WHEN** 驗證 REQ-AES-057 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-058 — Owner 可讀摘要與量測

Owner 可讀摘要與量測：`aes closure summary` 由 metrics 產生 AES_OWNER_SUMMARY；metrics 覆蓋 valid_accepted/needed、active/required tools、eligible invocations、unjustified misses、consumed outputs、repaired/actual defects、regression/reopened、inappropriate holds、duplicate asks、owner interventions、wall/tokens/cost；缺值為 NOT_MEASURED、derived 為 null，不得補 0；owner_decision_required 只在 scope 真變更時列出。

#### Scenario: Owner 可讀摘要與量測
- **WHEN** 驗證 REQ-AES-058 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-059 — 工具/技術/選型/工作流/開源項目具名矩陣與防降級

工具/技術/選型/工作流/開源項目具名矩陣與防降級：AMBP r9 更新具名 matrix（Native Codex Goal/Plan/subagent/worktree/sandbox REUSE；OpenSpec 2.4.1 candidate BEFORE_USE；mise candidate；REA v7.2.0 CONDITIONAL_JIT/SBB；zizmor OPTIONAL；Promptfoo/Inspect/Ragas/TruLens/DeepEval/external benchmarks SKIPPED_BY_OWNER；Temporal/LangGraph etc. REJECT duplicate core；外部獨立評測不執行）；不新增第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；不得恢復退役 claim；未真裝/未 qualify 不得稱 Active。

#### Scenario: 工具/技術/選型/工作流/開源項目具名矩陣與防降級
- **WHEN** 驗證 REQ-AES-059 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-060 — AMBP r9 定案與交付

AMBP r9 定案與交付：以 PA Blueprint Compiler 重編 r9 bundle（四 PACK/dag/discovery）；更新 blueprint 01-04、OpenSpec、CR-AES-026、Owner authorization r11、acceptance cases.tsv AC-78..97、TOOLCHAIN-COVERAGE；同步 AES.lock.json/profile/plugin-dist runtime；產出 AMBP/r9 自檢、evidence/r9（pytest raw、dogfood、closure、secret scan、release receipt）、release/aes-0.8.0-plugin.zip、DELIVERY-MANIFEST.json；Main 推送 GitHub main/tag v0.8.0/readback；歷史 r8/tags/bytes 保留不改寫；升格主用＋可執行施工。

#### Scenario: AMBP r9 定案與交付
- **WHEN** 驗證 REQ-AES-060 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、越權、錯狀態或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-061 — 工具鏈真實安裝與鑑定

工具鏈真實安裝與鑑定：於授權本機實際安裝 OpenSpec 2.4.1（npm @fission-ai/openspec，MIT，前版 2.0.0 rollback）、mise 2026.12.14（jdx/mise 官方 GitHub zip，MIT）、REA 7.2.0（npm rea-agents + Node 24.24.0，MIT）、zizmor 1.33.1（PyPI wheel，MIT）；每個工具執行真實 --version 探針、記錄版本/path/executable sha256/output sha256/授權/rollback；r10 現行矩陣不得再出現候選或未鑑定狀態。

#### Scenario: 工具鏈真實安裝與鑑定
- **WHEN** 驗證 REQ-AES-061 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-062 — TRC 可執行資格化

TRC 可執行資格化：tool_realization 新增 execute_qualification_command 與 build_qualification_receipt；真實執行命令、解析 resolved executable、版本與 pin 完全相符才產生 ACTIVE receipt，失敗或版本不符 fail-closed；scripts/qualify_toolchain_r10.py 產生 core/toolchains/r10-toolchain.json（8 工具：openspec/mise/rea/zizmor/node/python/pytest/git）與逐工具 probe raw。

#### Scenario: TRC 可執行資格化
- **WHEN** 驗證 REQ-AES-062 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-063 — RCC strict identity 修補（真實缺陷 D1）

RCC strict identity 修補（真實缺陷 D1）：closure 新增 contract_digest；project_universe 帶 plan_revision；evaluate_ledger 拒絕錯 plan_revision、錯 contract_digest、mission 不一致；保留既有 exact-case/dependency/subject/oracle 檢查。

#### Scenario: RCC strict identity 修補（真實缺陷 D1）
- **WHEN** 驗證 REQ-AES-063 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-064 — 工具義務 canonical DAG 解析修補（真實缺陷 D2）

工具義務 canonical DAG 解析修補（真實缺陷 D2）：`aes tools project --dag AMBP/sources.json` 支援 sources.json 的 dag list、{'tasks': ...}、list 與 map；depends_on 以逗號與分號分割；正確檢查 consumer 存在與 install_task 直接依賴邊。

#### Scenario: 工具義務 canonical DAG 解析修補（真實缺陷 D2）
- **WHEN** 驗證 REQ-AES-064 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-065 — 全棧 LOOP 稽核 runtime

全棧 LOOP 稽核 runtime：新增 stdlib src/aes/loop_audit.py 與 `aes loop audit|status`；整合 DOP profile、RCC closure contract+ledger、TRC r10 registry、JIT routing decisions、EDL real-defect report；輸出 AES_LOOP_AUDIT_RECEIPT，任何缺件/tamper/版本漂移 → FAIL_CLOSED exit 1。

#### Scenario: 全棧 LOOP 稽核 runtime
- **WHEN** 驗證 REQ-AES-065 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-066 — JIT 能力路由決策矩陣

JIT 能力路由決策矩陣：evidence/r10/capability-routing-decisions.json 對 14 個具名能力逐一裁決（INVOKED/NOT_TRIGGERED），每個 INVOKED 具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 有理由；loop audit 以 capability_routing.evaluate_routing 全量驗證，觸發未調用/孤兒輸出/未考慮能力 fail-closed。

#### Scenario: JIT 能力路由決策矩陣
- **WHEN** 驗證 REQ-AES-066 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-067 — 真實缺陷 EDL Tier B

真實缺陷 EDL Tier B：保留 baseline 98adb7e 的 red-d1/red-d2 raw 與修補後 after-d1/after-d2 raw、oracle 輸入檔案與 digest；scripts/edl_r10_report.py 產生 evidence/r10/dogfood/edl-r10-report.json：status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、tokens/cost=NOT_MEASURED、version/ambp_revision 動態相符。

#### Scenario: 真實缺陷 EDL Tier B
- **WHEN** 驗證 REQ-AES-067 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-068 — DOP 強制與 Owner 摘要

DOP 強制與 Owner 摘要：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項；`aes loop status` 回報 purpose 與 owner_decision_required=[]；loop audit DOP check fail-closed；r10 現行文件中作品授權/外部評測/J5 僅為非阻斷可選待辦，不出現 blocking/HOLD 詞樣；所有 acceptance 無未完成狀態。

#### Scenario: DOP 強制與 Owner 摘要
- **WHEN** 驗證 REQ-AES-068 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-069 — r10 具名工具/技術/選型/工作流/開源覆蓋矩陣

r10 具名工具/技術/選型/工作流/開源覆蓋矩陣：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 以 QUALIFIED_ACTIVE/REUSE_NATIVE/JIT_ON_DEMAND/NONBLOCKING_OPTIONAL_ONLY/REJECTED_DUPLICATE_CORE/METHOD_ONLY 具名列出每個工具與方法（OpenSpec/mise/REA/zizmor/Node/Python/pytest/Git/Native Codex/QMD/rg/parsers/CKRS specialists/Docling/MarkItDown/Playwright/MCP/Dev Container/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph/Beads/Ralph/HarnessFlow 等）；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、NEW_RUNTIMES=0、RUNTIME_GAP=0、CEE=DESCRIPTIVE_ONLY、RULESET_CHANGE=0。

#### Scenario: r10 具名工具/技術/選型/工作流/開源覆蓋矩陣
- **WHEN** 驗證 REQ-AES-069 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-070 — AMBP r10 定案與版本 0.9.0

AMBP r10 定案與版本 0.9.0：sources 28 turns/72 REQ/83 DAG/117 AC；REQ-061..072、T70..T83、AC-98..117；更新四 Blueprint、OpenSpec、CR-AES-027、Owner authorization r12、GOAL/MASTER/README；以 PA Blueprint Compiler 重編 bundle；profile/lock/plugin-dist/runtime/version 全部同步 0.9.0/r10。

#### Scenario: AMBP r10 定案與版本 0.9.0
- **WHEN** 驗證 REQ-AES-070 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-071 — r10 證據與全量回歸

r10 證據與全量回歸：evidence/r10 包含 toolchain probes、EDL red/after raw＋report、loop audit receipt、AES/PA/CKRS pytest raw、secret scan 0、isolated install probe、release receipt、SELF-CHECK、LOOP-LOG；AES full pytest 全綠；PA/CKRS plugin-dist 回歸通過；GitHub Actions validate 同 SHA success。

#### Scenario: r10 證據與全量回歸
- **WHEN** 驗證 REQ-AES-071 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

### Requirement: REQ-AES-072 — r10 升格、推送與 readback

r10 升格、推送與 readback：release/aes-0.9.0-plugin.zip、DELIVERY-MANIFEST 更新、commit/push main、tag v0.9.0、GitHub Release、remote readback main/tag/Actions success；歷史 r9 與更早 tags/bytes/evidence 保留不改寫；外部評測/J5/作品授權維持非阻斷可選待辦。

#### Scenario: r10 升格、推送與 readback
- **WHEN** 驗證 REQ-AES-072 的實作、負測與 runtime 輸出
- **THEN** 合規輸入通過；缺件、tamper、版本漂移或失敗證據 fail-closed，並保留 TEST_ENV_ONLY raw evidence。

## AMBP r11 / AES 0.10.0 — FSCL Requirements

### Requirement: REQ-AES-073 — FSOC 全量承諾與通用 lineage：AES_FULL_SCOPE_CONTRACT 凍結 required outcomes/source_refs/cases/statement；closure/full_scope 採任意 ID namespace，禁止以 numeric prefix 或 ID<49 推歷史完成；移除／optionalize 必須有 owner CR + authorized_scope_changes，缺 lineage_ref 的 VERIFIED_SAME_OUTCOME fail-closed。

### Requirement: REQ-AES-074 — Authoritative Oracle Lock：AES_ORACLE_LOCK bound scope_digest/owner_authority_ref/case exact-set；metrics 含 op/value/unit 與非數值 expected；compare_oracle_locks 拒任何降級（ORACLE_DOWNGRADE_DENIED），更嚴允許、正式 owner change ref 例外；不得硬編 CNPGP 85/75/80。

### Requirement: REQ-AES-075 — Mission Acceptance 交易閘門：verify_accept 支援 TASK/PHASE/MISSION；legacy/無 scope 只算局部不終結；TASK/PHASE 保持 Mission EXECUTING；MISSION 必須 full_scope_ref、exact required cases、FSOC/Oracle/ledger/FSAR/binding 同步、expected_state_revision CAS、唯一 idempotent binding，全量失敗不得寫 ACCEPTED。

### Requirement: REQ-AES-076 — Verified Execution Evidence + FSAR：AES_VERIFIED_EXECUTION_LEDGER 每 required case 必須有真實 argv/exit/raw_ref+sha256/producer_receipt_ref/assertion_id/subject_digest/build_digest/oracle_digest；結構合成不得冒充；FSAR 必須 distinct context、immutable snapshot 機制、scope/candidate/build/oracle/plan binding、全 required outcomes、零 blocking finding。

### Requirement: REQ-AES-077 — JIT/TRC 真消費：strict evaluator 驗 raw/consumption 檔案存在、JSON capability/producer/consumer/task/output_digest/input_digest/effect；trigger 由 task_features 推導且 mismatch deny；TRC qualified 與 ACTIVE consumption 分離，install/qualification task 自我消費拒絕；8 工具全部具下游 consumer receipt，REA CONDITIONAL_JIT。

### Requirement: REQ-AES-078 — SBB-LI 單核雙入口三階段：保留 pa_ases.sbb 唯一 core；SBB_DECISION_RECORD 必含 outcome/trigger/source/candidates/decision/fit_gap/pin/authority/consumer task/rollback/output_digest；Compiler PACK03/04 具 decision_id/digest 消費證明；Trigger 從需求特徵推導，無同需求決策不得架構凍結；禁止第二 runtime/靜默替換/非法安裝。

### Requirement: REQ-AES-079 — 有界自主 LOOP：full_scope.remaining_outcomes 與 next_ready_tasks 以凍結 required outcomes 驅動下一批；phase acceptance 保留 remaining；三個 active children、3 delivery rounds、5 engineering loops、每根因 2 策略、resume 不重置、UNKNOWN 先 reconcile；不新增 scheduler。

### Requirement: REQ-AES-080 — 結構稽核隔離：loop_audit 只出 STRUCTURAL_PASS_ONLY、authority=STRUCTURAL_ONLY、can_accept_mission=false；內建 ledger kind=AES_STRUCTURAL_PROJECTION_LEDGER、structural_projection=true、raw_ref=STRUCTURAL_PROJECTION_ONLY；不得作為 Mission Acceptance；closure generic IDs/lineage 無 hardcode。

### Requirement: REQ-AES-081 — EDL r11 真實演化量測：承接 D3（missing JIT evidence refs accepted）與 D4（T71 自我消費 accepted）同 oracle red→修補→after green；same_oracle 由 before/after oracle 檔案 sha256 相等機械計算；version/ambp_revision 動態相符；cost/time/token 缺值 NOT_MEASURED；dogfood_p8 header 不再硬編舊版。

### Requirement: REQ-AES-082 — DF-01..20 跨專案 dogfood 永久回歸：負向覆蓋 Oracle 降級、假 PASS/缺 argv/assertion、Reviewer 缺 subject/build/stale/self、語義 kind 錯配、NOT_RUN、Current Truth 衝突、stale ref、scope 衝突/漏覆蓋、partial exact cases、結構 ledger、phase/mission、witness JIT、patch regression；正向覆蓋全量真實證據可一次 MISSION_ACCEPTED 與 Deliver。

### Requirement: REQ-AES-083 — FSAR native role 與獨立性邊界：新增 .codex/agents/aes_scope_reviewer.toml，要求 fresh context、immutable/read-only snapshot、原意→成果重建、不可修 code/oracle/terminal state；TOML 不冒充 sandbox，claim ceiling 固定 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED，不要求外部 J5 簽章阻斷私用。

### Requirement: REQ-AES-084 — FSAR finding-to-repair：review 輸出 covered/missing outcomes、unsupported acceptances、blocking findings、repair tasks 與 regression；Main 唯一寫入；review 不可自簽 Mission；findings 缺受影響 outcome/repair/regression 不能通過；不新增只拒收不修補的 gate 堆棧。

### Requirement: REQ-AES-085 — Current Truth / lineage / supersession：sources.lineage 顯式記錄 r10 baseline 72 REQ/83 Task 與 authority_ref；r11 新 20 REQ active；CR-AES-028 與 Owner authorization r13 存在；stale evidence ref 回報 RAW_REF_MISSING；owner change ref 才能 supersede；輸出衍生自單一來源不可手改 summary。

### Requirement: REQ-AES-086 — 工具/技術/選型/工作流/開源覆蓋與防降級：AMBP/r11/TOOLCHAIN-COVERAGE.tsv 具名列 8 qualified tools、Native Codex、CKRS、QMD、Docling/parsers、Playwright、Spec Kit、Temporal/LangGraph、CEE；disposition 具名；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、CEE DESCRIPTIVE_ONLY、ruleset 不改；無 PLANNED/UNIMPLEMENTED/CANDIDATE_ACTIVE 現行詞樣。

### Requirement: REQ-AES-087 — AMBP r11 全量編制：sources 29 turns、92 REQ、105 DAG、153 AC；新增 REQ-073..092／T84..T105／AC-118..153；四 Blueprint、OpenSpec spec/design/proposal/tasks、GOAL/MASTER/README/CR-028/auth-r13/SBB decisions/full_scope spec 完整；以 Blueprint Compiler 0.5.0 契約（相容 0.4.0 runtime）編譯 6 成員 bundle，digest 與 lock 同步，歷史 r10/r9 不改。

### Requirement: REQ-AES-088 — 版本 0.10.0／封裝同步：src/aes/__init__.py、pyproject、plugin-dist plugin manifests、core/profile/lock、plugin runtime/scripts、release/aes-0.10.0-plugin.zip 一致；DELIVERY-MANIFEST 全檔 SHA-256 verify；isolated install probe tree match 與 LKG v0.9.0 rollback。

### Requirement: REQ-AES-089 — r11 證據與全量回歸：evidence/r11 含 pytest-AES/PA/CKRS raw、loop-audit、toolchain probes/consumer receipts、capability decisions、full-scope raw/ledger/binding/FSAR review/acceptance-result、EDL D3/D4 red/after/report、secret scan 0、install probe、release receipt、self-check/loop-log；FSAR distinct-context review 實跑；loop audit STRUCTURAL_PASS_ONLY。

### Requirement: REQ-AES-090 — r11 升格／推送／readback：commit main、push、annotated tag v0.10.0、GitHub Release 與 assets、remote main/tag/CI readback；歷史 v0.5.0–v0.9.0 tags/ZIP bytes/evidence 不改寫；ruleset/required checks 不改；本地/遠端 claim ceiling 分開。

### Requirement: REQ-AES-091 — CNPGP D1–D5 通用防線：以領域無關 Oracle 鎖、typed evidence kind、shared batch per-case assertion、subject/build binding、NOT_RUN/HOLD scoped、lineage/supersession 回歸；不硬編遊戲門檻或音訊/GPU adapter；無真實環境的項目保持 scoped NOT_RUN，不冒稱實跑。

### Requirement: REQ-AES-092 — 單一 Owner/Main/非阻斷邊界：Main 唯一 canonical writer、owner_count=1；作品授權/外部評測/J5 宿主簽章只列 nonblocking advisory；秘密只由記憶體 helper 使用不進 repo/log/argv/artifact；TEST_ENV_ONLY、host_authenticity_verified=false；無第四 plugin/runtime/scheduler。

#### Scenario: Oracle downgrade denied
- WHEN downstream rubric lowers the authoritative threshold
- THEN compare_oracle_locks returns ORACLE_DOWNGRADE_DENIED.

#### Scenario: Partial phase stays open
- WHEN a phase acceptance succeeds while required outcomes remain
- THEN the Mission remains EXECUTING.

#### Scenario: Full scope accepted once
- WHEN verified execution ledger and FSAR cover the complete frozen scope
- THEN the unique Mission ACCEPTED binding is written.


## AMBP r12 / AES 0.11.0

### Requirement: REQ-AES-093 — FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。

### Requirement: REQ-AES-094 — FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。

### Requirement: REQ-AES-095 — Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。

### Requirement: REQ-AES-096 — Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。

### Requirement: REQ-AES-097 — 單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。

### Requirement: REQ-AES-098 — 動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。

### Requirement: REQ-AES-099 — SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。

### Requirement: REQ-AES-100 — JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。

### Requirement: REQ-AES-101 — TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。

### Requirement: REQ-AES-102 — EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。

### Requirement: REQ-AES-103 — 文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。

### Requirement: REQ-AES-104 — AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。

### Requirement: REQ-AES-105 — Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。

### Requirement: REQ-AES-106 — 版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。
#### Scenario: Unregistered full scope rejected
- THEN MISSION_SCOPE_UNTRUSTED.
#### Scenario: Dynamic DAG revokes stale grants
- THEN old grant/lease revoked in same transaction.
#### Scenario: EDL paired manifest equality
- THEN same_oracle computed from run manifests.
#### Scenario: External trust anchor mismatch
- THEN FULL_SCOPE_FAIL_CLOSED.
