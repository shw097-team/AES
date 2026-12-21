# 02 — Domain & Requirements（AES v0.5.0／AMBP 2026.12.21-r7）

## 1. 領域詞彙

| 詞彙 | 定義 |
|---|---|
| **AES** | Agentic Engineering Stack：PA-ASES × CKRS 的薄組合；v0.5.0/r7 AMBP 是 thin execution control plane 施工基線，v0.4 baseline 回歸＋R2-P0..R2-P7 已實作並本地測試；R2-P7-PG released／P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED） |
| **AMBP** | Agent-Ready Master Blueprint Package：可供外部 AI/工程團隊直接施工的套件（GOAL、四 PACK、bundle、acceptance、OpenSpec、governance） |
| **GoalCard** | mission 的目標/約束/驗證/停止條件與來源（HOST_NATIVE_GOAL 或 PORTABLE_GOAL） |
| **ExecPlan** | append-only 版本化執行計畫（plan_id/plan_version/goal_id/status/tasks） |
| **LaneMatrix** | 唯讀/可寫 lane 的責任、write scope、worktree、agent_id 與並行波次安排 |
| **RoundGuard** | 單一 SQLite 狀態機：mission 最多三輪、ACCEPTED 早停、FAILED 第三輪 EXHAUSTED、UNKNOWN terminal |
| **EffectIdentity** | effect_id（穩定邏輯操作）與 attempt_id（round/plan_revision/lane/nonce）分離 |
| **CEE** | Comparative Evaluation Harness：paired arms N/P/C/J 的描述性比較工具；保留 legacy 觀測欄位，claim_scope 固定 DESCRIPTIVE_ONLY，不作為相對優勢主張。 |
| **M0–M4** | M0 native direct、M1 thin posthoc、M2 adaptive cross-core、M3 assured strict、M4 evaluation |
| **TEST_ENV_ONLY** | 本地結構/測試證據，非正式資格、非 host authenticity、非 J5 |
| **AES-PA-ASES** | AES_Workspace 內 PA-ASES P-1 私有快照；baseline tag/commit/tree 保留作 provenance，可在 candidate branch/version 升級，不改上游 identity |
| **AES-CKRS** | AES_Workspace 內 CKRS v0.5.0 P-1 私有快照；baseline 保留，可在 candidate branch/version 加 read-only handoff |
| **CKRS v0.5.0 Baseline** | Owner 2026-12-20 指定的唯一 CKRS 整合基線；v0.6.1/v0.6.2 只作失敗反例。 |
| **GoalKey** | 跨 mission alias 的穩定 logical goal 鍵；同一 key 不得換 mission_id 重開三輪。 |
| **AcceptanceBinding** | ACCEPTED 必須綁 acceptance_digest 與 evidence_ref 的同 digest 驗收證據。 |
| **ProvenanceGate** | 非 synthetic comparative trials 的 telemetry/judge provenance 必要欄位；缺則 EVIDENCE_UNVERIFIED。 |
| **AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION** | Owner 對 v0.5.0/r5 AMBP 文件治理基線的主用施工授權；不代表 runtime P0–P8 已完成或正式資格 |
| **V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED** | R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED） |
| **GoalBinding** | mission/goal_key/goal_id/objective_digest/native_goal_ref/source/bound_at/host_receipt_id 的唯一綁定；goal_key 不可 alias 重用 |
| **PlanRevision** | AES plan_registry 中 append-only 版本化計畫；舊版 immutable，每 mission 至多一 ACTIVE，CAS revise/supersede/invalidation |
| **NativeBindingReceipt** | 真實 Codex Native Goal/Plan raw source interface、host version、raw ref/digest、freshness、observed_at、evidence_class 的綁定收據 |
| **DispatchTicket** | 單次使用派工票；含 ticket/mission/plan revision/ task/lane/role/write_scope/base_commit/nonce/expiry；本身不授權效果 |
| **HostEventEnvelope** | 原生宿主事件封存；含 event/ticket/type/parent-child host IDs/times/worktree/commits/raw ref+digest/source_interface |
| **HostEventVerificationReceipt** | parser 對 raw host event 的驗證收據；HOST_RAW_VERIFIED_LOCAL 僅本機 TEST_ENV_ONLY，COOPERATIVE_OBSERVATION 不進 strict |
| **DelegationReceipt** | 原生子代理委派收據；parent/child session ID、時間、worktree、scope、output digest、verification refs、merge commit |
| **ExecutionGrant** | AES 唯一發行的效果授權；綁 activation/goal/plan revision/task/lane/role/scope/ticket/lease/fencing/expiry/state |
| **GrantVerificationReceipt** | 每次啟動/task/effect 前由 AES CLI 新鮮輸出的 ALLOW/DENY；PA 不得快取重用 |
| **LaneLease** | AES 唯一持有的 lane fence/expiry/heartbeat/state；PA 只消費/驗證，不自行發 lease |
| **EffectAttempt** | 穩定 effect_id 與 attempt_id 的效果狀態；UNKNOWN 封鎖、NOT_APPLIED 至多一次 retry |
| **AcceptanceReceipt** | 主驗收收據；綁 subject/goal/plan digest、exact cases、oracle、test raw、fresh review、round、verdict、digest |
| **ReviewerReceipt** | 新 context/session 的唯讀 fresh review 收據；maker 自審/同 context/曾修補者不可 ACCEPT |
| **CKRSResearchHandoff** | AES 只讀收集 CKRS v0.5 run 的 brief/JIT/ledger/report-audit/manifest digest 與限制，綁 task input_digest |
| **AESIntegrationEvidenceManifest** | 統一跨核 evidence manifest；相對 POSIX 路徑、SHA-256、bytes，拒 missing/unlisted/tamper/unsafe/duplicate |
| **HOST_RAW_VERIFIED_LOCAL** | 本機真 raw host artifact 經 parser 驗證的證據等級；仍 TEST_ENV_ONLY、非 host attestation |
| **COOPERATIVE_OBSERVATION** | Main 自填或無 raw 的觀察；可記錄但不得進 strict native E2E |
| **NATIVE_BINDING_UNAVAILABLE** | 真正無可讀 Native Goal/Plan 介面時的狀態；需證據，不由 fixture 推論；可 portable fallback LIMITED |
| **UNENFORCED_NATIVE_DIRECT** | 繞過 AES/PA CLI 的 native direct/shell 路徑；本機程式不可阻止，不計 strict pass |
| **R2_PLANNED** | R2 尚未施工項目（R2-P7-PG、R2-P8）仍 PLANNED；未實作項目不得標 DONE/PASS_TESTED |
| **DoR** | Definition of Ready：授權/基線/原意/契約/phase gates/AC/命令現況/工具鏈/claim ceiling/fresh review 十項全 Yes 才可稱 construction-ready |

## 2. 不可變邊界

- 單一 Owner；Main 唯一 canonical/merge writer；所有子代理 `canonical_writer=false`，Maker 只在專屬授權 disjoint worktree/scope 寫入。
- 3 個既有 plugin（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）＋單一 profile family＋1 CLI；不得新增第四 plugin/runtime/scheduler/daemon/第二 writer。
- 原始 `PA-ASES_Workspace`、`CKRS_Workspace`、`source` 唯讀；`AES-PA-ASES`／`AES-CKRS` 是保留 baseline 的可 candidate branch/version 升級副本，不公開散布。
- CKRS `v0.5.0` 唯一基線；`v0.6.1`／`v0.6.2` 僅失敗反例；legacy reader 不作 active binding。
- `AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION` ≠ runtime implemented；R2-P0..R2-P7 已實作並本地測試；R2-P7-PG 已 released；R2-P8 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime PLANNED）。
- PA `PRODUCT_HOLD`／J5 pending；CKRS/AES license `PENDING`；formal release `NOT_AUTHORIZED`；`TEST_ENV_ONLY`；`host_authenticity_verified=false`。
- Owner 撤回前版相對優勢比較需求／原意；CEE 固定 `DESCRIPTIVE_ONLY`；退役 claim key 不得恢復。
- Open Owner Decisions 保持 OPEN；不得代決或偷偷放寬。

## 3. 規範需求（normative SHALL；REQ-026..034 已於 r6 實作並本地測試；REQ-035/036 仍 PLANNED／另案）

### REQ-AES-001

Profile 與主權邊界：3 既有 plugin（blueprint-compiler 0.3.4、fde-stack 0.1.0、CKRS 0.5.0）＋單一 aes-joint profile family＋python -m aes；VERSION=0.5.0、AMBP_REVISION=2026.12.21-r7；無第 4 plugin/runtime/scheduler/第二 canonical writer；Main 唯一 merge/state writer；CKRS runtime 不依賴 PA-ASES；AES 目標是 thin execution control plane，不是 passive validator。

### REQ-AES-002

Host probe 與 portable fallback（現行範圍）：probe_host 只分類 caller 提供 token 清單；必要 group goal/spawn/send/wait/close；缺 plan token 時當前非 strict 路徑回 ok/AVAILABLE、plan_available=false、portable_execplan_fallback、LIMITED、host_authenticity_verified=false；缺必要 group → BLOCKED_HOST_CAPABILITY。固定 fixture 或 caller probe 不是 host attestation，不得據此斷言宿主永久沒有 Native Plan；strict 目標由 REQ-AES-028 修訂。

### REQ-AES-003

ExecPlan DAG 與 write scope：驗證 plan_id/plan_version/goal_id/status/tasks；task id 唯一、依賴存在、拒 cycle、deterministic topological order；無依賴序跨 lane 重疊 scope 拒；GoalCard 與 plan goal_id 一致。v0.5 目標另由 REQ-AES-029 增加 append-only PlanRevision/CAS/TaskSpec；舊 validate_plan 行為保留作 legacy/current regression。

### REQ-AES-004

歷史 v0.2.0 CKRS binding（已由 REQ-AES-019/021 的 v0.5 bridge 取代；0.6.x 不得作 active）：單一 Goal/Plan 綁定與 CKRS 子 run 綁定：bind-ckrs 驗 gate ACTIVE/COMPLETED、run_binding 全部 SHA、host activation/completion hash，輸出父子 binding receipt（LOCAL_TEST_ENV_ONLY_STRUCTURAL）；tamper/缺件拒；不得第二 active plan。

### REQ-AES-005

三輪 bounded delivery：max 3 rounds；round 1/2 FAILED→READY；ACCEPTED 立即 terminal；round 3 FAILED→EXHAUSTED；第 4 次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN；resume/rename/replan 不重置；逾期與 stale 拒。v0.5 目標的 AcceptanceReceipt/ReviewerReceipt 綁定見 REQ-AES-032／034。

### REQ-AES-006

Effect identity、reconcile 與策略上限：effect_id 穩定且不含易變 plan/lane/attempt；attempt_id 分離；APPLIED 冪等；UNKNOWN 需非空 evidence reconcile 且封鎖；NOT_APPLIED 恰一次重試後 RETRY_EXHAUSTED；同 mission/root cause 最多 2 distinct strategies，第 3 個 STRATEGY_CAP。v0.5 目標 effect 公式與 ExecutionGrant/LaneLease 接線見 REQ-AES-030／032。

### REQ-AES-007

Lanes 與隔離（現行範圍）：CKRS full 宣告 2–4 read-only lanes；shared active children ≤3；4 lanes 分波 [3,1]；canonical_writer 必須 false；roles 限 researcher/implementer/reviewer/verifier_readonly；lane_id 唯一、write scope 互斥；multi-lane 需 distinct worktree 與合法 base_commit；Python threads 不算 lanes。v0.5 目標要求真實 native subagents／worktrees／HostEvent／DelegationReceipt 驗證，見 REQ-AES-031。

### REQ-AES-008

證據軸與誠實 receipt：provenance/independence/semantic_alignment/challenge 分離；結構 receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false；MISSING/UNKNOWN/INSUFFICIENT 保留；不捏造 telemetry；CEE 合成 demo 標 synthetic。

### REQ-AES-009

CEE 描述性比較工具：preregister 一次、holdout seal/open 各一次、trial_cap；provenance gate；完整 N/P/C/J 配對輸出描述性 metrics 與 legacy observational fields；claim_scope 固定 DESCRIPTIVE_ONLY，不作為任何相對優勢主張、需求或驗收條件。

### REQ-AES-010

讀取式組合與隔離：AES runtime 不 import pa_ases/ckrs，stdlib-only；不寫原始 PA-ASES_Workspace、CKRS_Workspace、source；只以 CLI/檔案 receipts 協作。canonical_writer=false 對所有子代理成立；researcher/reviewer/verifier lanes 唯讀，Maker 只在 Main 授權的專屬 disjoint worktree 與 write_scope 內寫入，Main 仍是唯一 canonical/merge writer；禁止 Python thread 充當 native lane。

### REQ-AES-011

交付、讀回與回滾：private candidate 以相對路徑 SHA-256/bytes manifest 驗證，偵測 missing/unlisted/tamper/unsafe path；doctor 唯讀；LOOP 證據≤5；fresh review；回滾=revert/前 tag/flag-off；不宣正式 release/J5。

### REQ-AES-012

安全與無人值守衛生：secret 不入 repo/log/argv/文件；憑證只由本機 helper 讀取；CLI 背景非互動無 GUI；push 前 secret scan；違規 HOLD；license PENDING 與 PA PRODUCT_HOLD 保留。

### REQ-AES-013

Activation 強制閘門（現行範圍）：M1–M4 需 ACTIVE ExecPlan、LaneMatrix；M2–M4 另需 GoalCard、HostCapabilityReceipt；--ckrs-full 需合法 v0.5 binding；M1 需 single_lane_reason；register_activation 單一 active mission、同 receipt 冪等、不同 receipt ACTIVATION_CONFLICT；round/effect begin 未登記 → ACTIVATION_REQUIRED。v0.5 strict 目標另由 REQ-AES-030 將 gate 延伸至 PA-ASES execute 與每次 task/effect。

### REQ-AES-014

v0.2.0 Effect mission scope：所有 effect 操作（begin/complete/unknown/reconcile/status）與 CLI 必須帶 mission_id（空/缺 → INVALID_SCOPE 或 BAD_ARGUMENTS）；跨 mission 操作拒（EFFECT_MISSION_MISMATCH）；APPLIED 冪等、UNKNOWN 需非空 evidence reconcile、NOT_APPLIED 一次重試等不變。

### REQ-AES-015

v0.2.0 CEE 完整性：每次載入重算 prereg digest、trial registration_digest 必須相符；holdout 未 seal 前 record_trial 拒、evaluate 前必須 open_holdout 且 open/evaluate 重驗 holdout sha256/bytes（缺失或 tamper 拒）；單 writer 鎖（STUDY_BUSY）；confidence==1-alpha；pair_id strip 正規化且重複拒；cost/tokens/wall_seconds 非負；synthetic_demo 的 evaluate claim_scope 固定 DESCRIPTIVE_ONLY。

### REQ-AES-016

v0.2.0 契約硬化（v0.3/v0.4 增量見 REQ-AES-017..025）：load_profile 全欄位（plugin_bindings/lanes/activation 精確清單/budget/modes/claim_status）；scope 拒絕對、drive、UNC、..並正規化 ./ // 大小寫；probe_host token 邊界防 substring 誤判；manifest exclude 限相對路徑、排除 out 自身並記錄 excluded、驗 duplicate/file_count/total_bytes/sha256、不跟隨 symlink/reparse；bundle 驗必要 5 成員、unique、role、安全路徑、digest；ckrs_bridge 拒非物件 JSON、drive、traversal、symlink 越界；argparse 錯誤一律 JSON exit 2；新增 activation/lanes CLI；claim_status 僅保留 native_plan_e2e 與 formal_release，退役 claim key 拒。

### REQ-AES-017

CKRS v0.5.0 baseline：profile plugin_bindings 精確為 pa-ases-blueprint-compiler 0.3.4、pa-ases-fde-stack 0.1.0、ckrs 0.5.0；pin plugin tree 6fbabda2…；0.6.1/0.6.2 binding 一律 DEPRECATED／拒，只可作 legacy 歷史讀取。

### REQ-AES-018

P-1 Freeze & Import：AES-PA-ASES 來源 PA main 8a9493e/tree 54b886d；AES-CKRS 來源 CKRS main 2ec7090/tree b48c570/plugin tree 6fbabda；保存私有快照、baseline tag、SHA inventory、無 origin/cache/gitfile/secret；不改 plugin identity/tag/ZIP/license、不公開散布。P-1 凍結完成不等於副本不可升級：後續只在副本另開 candidate branch／version，保留 baseline commit/tree/tag/inventory 不動（REQ-AES-026）。

### REQ-AES-019

CKRS v0.5 read-only bridge：核 brief↔jit、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report 雜湊；輸出新 AES_CKRS_V050_BINDING_RECEIPT（LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false）；遇 legacy 0.6.x artifact 即拒。v0.5 目標 research request→handoff 見 REQ-AES-033；結構驗證不等於語義品質。

### REQ-AES-020

單一 Goal/Plan 與三輪不重置：RoundGuard 以 stable goal_key 綁 mission；new mission_id／rename 不可重用同一 goal_key 重開；ACCEPTED 必須提供 64-hex acceptance_digest 與非空 evidence_ref，缺則 ACCEPTANCE_EVIDENCE_REQUIRED 且保留 IN_FLIGHT。

### REQ-AES-021

Activation 真消費：validate_activation 新增 ckrs_full；M2–M4 請求 CKRS full 而無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 單 lane 必須有非空 single_lane_reason；CKRS binding 必須為 v0.5 receipt。doctor 可帶 --ckrs-root 執行 CKRS version 比較 live version/tree；未提供標 NOT_PROVIDED，不符必須 ok=false。

### REQ-AES-022

CEE 證據來源 gate：非 synthetic study 的 trial 必須有 telemetry_verified=true、非空 raw_ref 及 judge_provenance{judge_id,independent_of_maker=true,raw_ref}；任何缺失回 EVIDENCE_UNVERIFIED；type 不符在 record_trial 即拒；輸出僅供描述性比較。

### REQ-AES-023

AMBP r7 與工具鏈：以 PA-ASES Blueprint Compiler 從 sources r7 重編四 PACK／dag／discovery／bundle 並 validate；更新 lock digest；FDE Execute/Assure/Deliver 方法落地；工程 LOOP ≤5 iterations；product L3 delivery rounds ≤3，兩者分層不得混計；R2-P0..R2-P7 已於 v0.5.0/r7 實作並本地測試；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED）。

### REQ-AES-024

交付與不變邊界：完整 pytest/E2E/fresh review/secret scan/manifest/build-install-rollback/push readback/clean clone 證據；憑證僅本機 helper；PA PRODUCT_HOLD/J5 pending、CKRS/AES license PENDING、formal release NOT_AUTHORIZED、host_authenticity_verified=false、TEST_ENV_ONLY 與 native Plan LIMITED 不變；不得將 AMBP 主用授權當 runtime 已完成。

### REQ-AES-025

Owner 2026-12-20 撤回前版相對優勢比較需求與原意：profile claim_status、AMBP requirements/acceptance、CEE 與現行報告不得再要求、設門檻或宣稱任何相對優勢；CEE 輸出固定 DESCRIPTIVE_ONLY。

### REQ-AES-026

R2-P0 治理、基線、副本與狀態分離：AMBP v0.5.0/r7 由 Owner 預授權標為 MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION（僅文件治理基線）；runtime 狀態為 V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED，R2-P0..R2-P7 已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED（runtime 仍 PLANNED），未實作項目不得寫 DONE/PASS_TESTED。原始 PA-ASES_Workspace/CKRS_Workspace/source 唯讀；AES-PA-ASES/AES-CKRS 保留 baseline commit/tree/tag/SHA inventory，只可另開 candidate branch/version 施工，不改 plugin identity/tag/ZIP/license、不公開散布。CR-AES-019／CR-AES-020、Owner v05/v06 授權、current docs/errata、baseline 測試不得倒退；Open Owner Decisions 保持 OPEN。MUST NOT 新增第四 plugin/runtime/scheduler/常駐 daemon/第二 canonical writer。CEE 固定 DESCRIPTIVE_ONLY，退役相對優勢 claim 不得恢復；所有 receipt 為 TEST_ENV_ONLY、host_authenticity_verified=false。

### REQ-AES-027

R2-P1 vNext 契約、profile 與 control ledger migration：在 AES 定義並版本化 GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、ActivationReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest/Handoff、AESIntegrationEvidenceManifest；profile/family 保持 3 plugins＋1 active profile family＋1 CLI，feature flag 關閉時 legacy 行為不變。AES RoundGuard/SQLite 為 mission/activation/grant/lease/effect/acceptance 唯一 mutable owner；migration 新增 plans、plan_revisions、dispatch_tickets、host_events、host_event_verifications、execution_grants、grant_verifications、lane_leases、delegations、effect_attempts、acceptance_bindings、reviewer_receipts、research_handoffs；保留舊表/route，缺件、tamper、重複 ticket/event、過期 grant/lease、多 ACTIVE plan、scope overlap、legacy CKRS 0.6.x 全 fail-closed。

### REQ-AES-028

R2-P2 Native Goal/Plan adapter 與 NativeBindingReceipt：Native Plan 指 Codex 原生 Goal/Plan/Plan mode 能力，不是 AES ExecPlan JSON，也不由單一 update_plan token/fixture 決定。AES host_adapter 必須 pin 並解析真實 source_interface、host version、raw_source_ref、source_digest、observed_at、freshness、goal/plan ref；只有位於 pinned AES_HOST_RAW_ROOT 下且經 raw artifact/parser 驗證才記 HOST_RAW_VERIFIED_LOCAL；caller 自填或 root 外檔只 COOPERATIVE_OBSERVATION（仍 TEST_ENV_ONLY、host_authenticity_verified=false）；caller 自填同形 JSON 只可 COOPERATIVE_OBSERVATION，不得進 strict E2E；無可讀介面才 NATIVE_BINDING_UNAVAILABLE/BLOCKED_HOST_CAPABILITY 並 portable fallback LIMITED。固定 fixture 的 plan_available=false 不得推論宿主無 Native Plan；沒有真實 raw receipt 時不得宣 native_plan_e2e 通過。aes plan import-native/revise/activate/supersede 與 orchestrate 命令已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）；不得以本機 raw 驗證宣稱 host attestation 或無限制 native E2E。

### REQ-AES-029

R2-P2 活 Plan 權威與 append-only PlanRevision CAS：AMBP/OpenSpec＋accepted AC 是需求/規格/驗收權威；Native Plan/Tasks 是執行視圖；AES plan_registry 是唯一 append-only 控制記錄；PA per-task checkpoint 與 CKRS JIT state 從屬各自 run，不是第二可編輯 Plan。GoalBinding 欄位含 mission_id/goal_key/goal_id/objective_digest/native_goal_ref/source/bound_at/host_receipt_id；TaskSpec 含 task_id/depends_on/lane_id/write_scope（非空）/expected/input_digest/acceptance_ref/rollback_ref；PlanRevision 含 plan_id/遞增 revision/base_digest/goal_id/status/tasks/digest，舊版 immutable、每 mission 至多一 ACTIVE。revise 必須帶 expected_revision/base_digest 在 SQLite BEGIN IMMEDIATE 做 CAS；過期拒；舊版 SUPERSEDED 保留 lineage；受影響 task 及下游 REVISION_INVALIDATED；activation 綁 goal_digest/plan_id/revision/plan_digest。

### REQ-AES-030

R2-P3 execution gate、ExecutionGrant/LaneLease 與 PA-ASES 接線：AES 是 activation/grant/lease/effect/acceptance 唯一決策權威；PA-ASES 只存從屬 checkpoint/raw receipts，不得自發 lease/retry/reconcile/terminal。ExecutionGrant 欄位 grant_id/activation_id+digest/mission/goal/plan revision+digest/task/lane/role/write_scope/profile/mode/ticket/issuer/lease_id+fencing_token/issued_at/expires_at/digest/state；GrantVerificationReceipt 由 AES CLI 每次新鮮產生 decision ALLOW/DENY。strict execute 必須在啟動、每 task、每 effect 前呼叫 aes orchestrate verify-grant；DENY、AES 不可讀、timeout、過期、撤銷、錯 mission/task/lane/scope、tamper 一律 exit 2、不建 checkpoint、不執行 effect。AES 先持久化 grant/lease fence/AUTHORIZED intent 才發 grant；PA checkpoint key 必合 grant_id/lease_id/attempt_id；effect 後 AES commit 前崩潰轉 UNKNOWN、封鎖自動重送並以 raw/readback reconcile，只有明確 NOT_APPLIED 才可在同一 effect_id 下新 attempt 一次；兩 store 不一致 HOLD。strict profile 每任務須 GoalCard＋PlanRevision＋Activation；可分離 lane ≥2 必須真並行，單 slice 必須 SINGLE_LANE_JUSTIFIED。orchestrate activate/next/record-event/grant/verify-grant/record-result/merge/verify-accept/stop 與 PA --aes-root/--grant 接線皆已於 v0.5.0/r7 實作並本地測試（TEST_ENV_ONLY）。

### REQ-AES-031

R2-P4 真實 native subagents/worktrees、DispatchTicket/DelegationReceipt 與 Main merge：DispatchTicket 單次使用且本身不授權效果，native task 必須走 next→AES grant/lease→原生 spawn→record-event→result。HostEventEnvelope 含 event_id/ticket_id/event_type/parent-child agent ID/start-end/worktree path/base-head commit/raw_artifact_ref+digest/source_interface/host version/observed_at；HostEventVerificationReceipt 由 parser 驗 raw 後給 evidence_class（HOST_RAW_VERIFIED_LOCAL 或 COOPERATIVE_OBSERVATION）與 claim_ceiling TEST_ENV_ONLY_NOT_ATTESTATION；同 event 冪等、不同 digest 衝突拒。DelegationReceipt 記 delegation_id/ticket_id/lane/parent-child host session IDs/spawn-start-end/worktree base-head/write_scope/output digest/verification refs/merged commit/status。AES 是唯一 LaneLease owner；worktree checker 驗實際 git worktree、base/head、scope 互斥、active children ≤3。真並行最低門檻：≥2 distinct child IDs、timestamp 重疊>0、2 disjoint real worktrees、Main merge、受影響整合回歸；sequential/Python threads/同 cwd/重疊 scope/假 child ID/無 raw/重播 ticket/caller 自製 snapshot 不進 strict Gate；無 raw 只可 COOPERATIVE_OBSERVATION；缺 host 能力 BLOCKED_HOST_CAPABILITY。

### REQ-AES-032

R2-P5 bounded L3、EffectAttempt、AcceptanceReceipt、預算與 no-progress：保留三輪、early stop、resume/rename/replan 不重置、同 root cause 最多 2 策略；ACCEPTED 必須綁完整 AcceptanceReceipt（subject_digest、goal_digest、plan_digest、exact_cases、oracle_digest、test_raw_ref、fresh_review_ref、round_no、verdict、digest），缺任意 receipt 或只格式字串不得 ACCEPT。effect_id=sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)；attempt_id=sha256(plan_revision|round|lane|nonce)；attempt key 含 grant/lease；APPLIED 冪等、UNKNOWN 封鎖待 reconcile、NOT_APPLIED 至多一次 retry、跨 mission/lane 不重用。PA recovery 只保存 subordinate raw/evidence，不自行判 UNKNOWN/retry。Host telemetry 只收真實 receipt 的 wall/tool turns/spawn/tokens/cost，缺為 UNKNOWN/null 不補 0；soft/hard budget 僅有真 source 才標 enforced；no-progress 檢查 artifact delta 與重複 tool+args，達上限停並保留 partial；故障注入/第 4 次 begin/alias 重置/UNKNOWN 重送/第二次 retry/tamper 全部 fail-closed。

### REQ-AES-033

R2-P6 CKRS v0.5 研究接合與 CKRSResearchRequest/Handoff：AES 以 pinned AES-CKRS v0.5.0 CLI 產生 ResearchBrief/OutcomeContract；Main 以 native research 子代理/唯讀 lanes 執行 JIT/search/evidence；完成後核對 evidence-verify、report-audit、ledger-summary、manifest-build/verify、brief↔jit-state↔query-summary↔report-audit↔delivery-manifest digest，collect 成 CKRSResearchRequest/Handoff（request_id/mission/scope/outcome_contract/run_id/brief_digest/jit_status/query_summary_digest/report_audit_digest/manifest_digest/evidence_ref/limitations；綁 mission/goal/plan revision/lane）。AES-CKRS candidate branch 只新增 read-only aes-handoff 匯出/驗證，不改 v0.5 research core，保持 runtime_dependency_on_pa_ases=false；遇 0.6.1/0.6.2 legacy artifact、tamper、缺件拒。handoff 綁入 TaskSpec input_digest/expected；jit-state.complete=true 不是語義 PASS；結構完整與語義品質分開；synthetic demo 不作研究證據。

### REQ-AES-034

R2-P7 PA assure/deliver、fresh ReviewerReceipt、統一證據 manifest 與 rollback：PA-ASES candidate assure/deliver/doctor 必須消費 AES activation、PlanRevision、DelegationReceipt、worktree、effect、fresh review；deliver 綁 accepted candidate digest、dist manifest、install receipt、LKG rollback receipt，formal release/HOLD 不變。AES paases_evidence/evidence 建 AESIntegrationEvidenceManifest，統一收據/檔案路徑用相對 POSIX、SHA-256、bytes；missing/unlisted/tamper/unsafe path/symlink/reparse/duplicate/count/total mismatch 全拒。ReviewerReceipt 必含 reviewer_context_id（新 context/session）、candidate_digest、scope、plan_digest、oracle_digest、read_only=true、no_repair=true、verdict、raw ref、created_at；maker 自審、同 session/context、reviewer 曾修補此 candidate 均不可 ACCEPT；fresh review 非正式 signer。完整 E2E 至少一個授權任務：真實 Native Goal/Plan raw→strict activation→≥2 disjoint worktree 真並行→Main merge→fresh review→受影響回歸→private candidate delivery/rollback；做不到只能 LIMITED/BLOCKED/HOLD。

### REQ-AES-035

R2-P7-PG Promotion Gate、enforcement matrix 與 claim 邊界：R2-P7 完成只代表 candidate branch/version 可讀回可審查，不自動更新 main pin/profile/lock、不合入 base branch、不改 plugin identity/baseline tag；Promotion 前需 Owner 明示核准與 candidate commit/tree/version、plugin tree digest、AMBP bundle/lock、統一 manifest、pytest raw、E2E raw、fresh review、secret scan 0、rollback/LKG；未過 Gate 主線維持未 promoted 狀態（R2-P0..R2-P7 僅本地 TEST_ENV_ONLY，不得叫正式版本），不推 public cloud、不解除 PRODUCT_HOLD/license/release。Enforcement 分級：AES/PA CLI 管理路徑 machine-enforced；Main 自願 native 工具呼叫 cooperative；native direct/shell 繞過為 UNENFORCED_NATIVE_DIRECT/OUT_OF_STRICT_SCOPE，不得宣 strict pass；未另經 Owner CR 不新增 host hook/sandbox。全部 receipt 固定 TEST_ENV_ONLY/LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false、claim ceiling TEST_ENV_ONLY_NOT_ATTESTATION；PA PRODUCT_HOLD/J5 pending、CKRS/AES license PENDING、formal release NOT_AUTHORIZED 不變；CEE 固定 DESCRIPTIVE_ONLY，恢復任何比較/優勢 claim 需新 Owner CR。

### REQ-AES-036

R2-P8 可選方法能力、CI 硬化與防降級：OIRP sibling skill、AIKD capability pack、SBB fde-sbb、RCA fde-rca、CEE 描述性強化、hash-pinned requirements-aes-ci.lock/required checks 各自為 PLANNED/另案 CR，不阻塞 R2-P0..R2-P7；不得新增第五 plugin/獨立 runtime/第二研究引擎/第二 scheduler；不得自批 formal spec、Owner 原意、J5 或 release；P8 通過也不改 HOLD/license/release。DoR/防降級：AMBP 規範自足（外部研究僅 provenance）、現行 vs PLANNED 命令分列、R1–R14/T-C0..T-C11/Open Owner Decisions 可追溯、未實作 AC 不得 PASS_TESTED、缺 raw/test node 不得標 DONE、不得降級 thin 為 passive、不得恢復退休 claim、不得改寫 v0.4 歷史證據、不得讓固定 fixture 證明宿主無 Native Plan、不得改寫原始上游/tag/identity、所有新 runtime 能力須待實作＋測試＋證據才算完成。

## 4. 驗收與追溯

- 58 個 acceptance cases 見 `AMBP/acceptance/cases.tsv`：AC-01..36 在 v0.5 baseline 重跑；AC-37..47 為 `DOC_CONTRACT_TESTED`；AC-48..56 為本地 `PASS_TESTED`（TEST_ENV_ONLY）；AC-57..58 為 `PLANNED`。
- REQ-AES-001..047 必須在 `AMBP/openspec/changes/build-aes/specs/aes/spec.md` 出現；每個 REQ 至少一個 scenario。
- `sources.json`、bundle、OpenSpec、四 PACK 與 acceptance 必須一致：r6／20 turns／47 REQ／50 DAG／76 AC。
- 任何新 runtime AC 未實作、無 test node/raw 前不得 `PASS_TESTED`；文件契約測試不得冒充 runtime 驗收。

## AMBP r7 新增需求（REQ-AES-037..047）

### REQ-AES-037

AMBP r7 主用＋可執行施工定案：依三藍圖（AES_全域藍圖 r2、AES-CKRS_升級藍圖 r1、AES-PA-ASES_升級藍圖 r1）與本 SESSION 研究，將現版 AMBP 由 2026.12.20-r6 升級為 2026.12.21-r7；AMBP governance 為 AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION（主用＋可執行施工），既有 v0.5.0 package release／tag 不變；R2-P8 由 PLANNED 轉為 AUTHORIZED_FOR_CANDIDATE_CONSTRUCTION_PLANNED，實際 P8 runtime 未實作前仍 PLANNED，不得以文件冒充實作或 PASS_TESTED。

### REQ-AES-038

同 DB 控制面一致性（CR-U04）：RoundGuard 與 vNext control_ledger 共用同一 SQLite；goal_bindings 同 mission 既有 row 須被 RoundGuard.init 沿用（INSERT OR IGNORE）；plan_registry.bind_goal 對 binding_json IS NULL 的 RoundGuard row 須驗 goal_key 相同後補寫或回具名錯誤，不得 TypeError；activation 收斂為單一權威（RoundGuard 接受 v2 或共用 digest 介面）；補 same-DB E2E 正負測與原回歸。

### REQ-AES-039

OIRP（Owner Intent Reconstruction & Preservation，R2-P8）：AES-PA-ASES candidate 以 sibling skill/reference owner-intent-reconstruct 與 blueprint-compile admission 實作 DISCOVERY 原意原子、role 缺失拒／不默認 explicit、source→atom→body→REQ→case 反向閉合；不新增第四 plugin/runtime/scheduler；未實作前只可 reference/preview，不得標 runtime PASS_TESTED。

### REQ-AES-040

AIKD（AI Knowledge Distillation，R2-P8）：AES-CKRS candidate 以 research/references/knowledge capability pack 承接 DOC-00 術語考古、EEE 保護、五 route／12-slot、source/semantic/body 三分母、capsule+prose 與獨立 NRTV 契約；保留 AIKD 歷史 model/persona 邊界與 consent；未達 replacement 門檻只可 partial preview，不得宣稱完整替換。

### REQ-AES-041

CEE 描述性（comparative-evaluation，R2-P8）：AES-PA-ASES candidate sibling skill comparative-evaluation 與 AES cee.py adapter 僅輸出 DESCRIPTIVE_ONLY 診斷；不得恢復已撤回之相對優勢比較需求／門檻／claim keys；evidence-verify 加嚴 independence／semantic alignment／triggered challenge，保留結構上限。

### REQ-AES-042

SBB（Search Before Build，R2-P8）：AES-PA-ASES candidate sibling skill fde-sbb 實作 Named→Selected→Qualified→Active 與 DISCOVER/ADMIT/REASSESS；每工具 per-need grant/pin/license/smoke/exit；不得自動安裝、不得宣稱全部工具已准入或全部任務必經。

### REQ-AES-043

RCA Specialist（R2-P8）：AES-PA-ASES candidate sibling skill fde-rca 與（若宿主支援）.codex/agents/rca_investigator.toml 實作 R0–R3／八責任／最小 fix handoff；CKRS technical-investigation C08 提供可重放材料；不寫 canonical、不改 oracle、不開第二完整 workflow、證據不足標 UNVERIFIED。

### REQ-AES-044

strict gate／Assure／Deliver／evidence 加嚴（R2-P8）：AES paases_evidence.validate_assure_receipt 於 strict path 強制 trusted expected subject/IDs 與 raw digest；paases_bridge.verify_bundle 版本化合法 exact member profile；PA AesGrantGate 以 approved aes_root/state_db ACL/lease fencing 每 phase 呼叫 verify-grant；缺證據 fail-closed。

### REQ-AES-045

CKRS 0.5.0 handoff 與 tree pin 對帳（R2-P8）：先重現並修復藍圖所載 CKRS 兩個歷史 CI 紅測（symlink fixture cleanup、pyc 污染 private-material scan），保留 traversal/secret assertion；strict_guard.py 加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension fail-closed；research_adapter/ckrs_v050_bridge 加 request/brief/scope/plan/task binding 與 snapshot；核對 local/remote CKRS tree pin（6fbabda baseline、0972acb candidate、remote b5a4a6a mismatch）並登錄 CR。

### REQ-AES-046

Native host／真 lanes／CI 候選／版本分離（R2-P8）：M2/M3/M4 需 HostCapabilityReceipt，無 native plan 不得升 M3；host raw export 寫入 AES_HOST_RAW_ROOT 產生 HOST_RAW_VERIFIED_LOCAL；真 subagent/worktree HostEvent 與 DelegationReceipt；optional hash-pinned CI candidate workflow 不改 required check；版本化 promotion 須 Owner 明示，AMBP r7 主用可施工不等於新版本 release。

### REQ-AES-047

工具鏈覆蓋、具名與防降級：AMBP r7 必須有具名工具／技術／選型／工作流／開源項目覆蓋矩陣（AES／CKRS／PA-ASES Blueprint Compiler／FDE Stack／QMD／pytest／GitHub／gh 缺裝狀態等），區分已安裝／可用／未安裝／BLOCKED；不得自動安裝或誇稱全部工具准入；plugin-dist runtime 與 repo 同步；secret scan 0；manifest 與 remote readback 一致。
