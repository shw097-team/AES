# 02 — Domain & Requirements（AES v0.9.0／AMBP 2026.12.21-r10）

本檔投影 `AMBP/sources.json` 的唯一規範需求；不另立第二份行為規格。

## 1. 領域詞彙

| 詞彙 | 定義 |
|---|---|
| **AES** | Agentic Engineering Stack：PA-ASES × CKRS 的薄組合；v0.7.0/r8 AMBP 是 thin execution control plane 現行基線，R2-P0..R2-P8 全部已實作並本地測試 |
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
| **AES-CKRS** | AES_Workspace 內 CKRS 0.6.0 runtime；baseline tag 保留，現行提供 AIKD/evidence/strict handoff |
| **CKRS v0.5.0 Baseline** | CKRS 0.6.0 現行整合基線；0.5.x 與舊 0.6.1/0.6.2 反例只保留歷史。 |
| **GoalKey** | 跨 mission alias 的穩定 logical goal 鍵；同一 key 不得換 mission_id 重開三輪。 |
| **AcceptanceBinding** | ACCEPTED 必須綁 acceptance_digest 與 evidence_ref 的同 digest 驗收證據。 |
| **ProvenanceGate** | 非 synthetic comparative trials 的 telemetry/judge provenance 必要欄位；缺則 EVIDENCE_UNVERIFIED。 |
| **AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION** | Owner 對 AMBP r8 主用＋可執行施工授權；本地證據 TEST_ENV_ONLY，不冒充 host attestation 或正式 qualification。 |
| **V070_R2_P8_IMPLEMENTED_LOCAL_TESTED** | V070_R2_P8_IMPLEMENTED_LOCAL_TESTED：R2-P0..R2-P8 全部已實作並本地測試；證據 TEST_ENV_ONLY、host_authenticity_verified=false。 |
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
| **R2_P8_IMPLEMENTED_LOCAL_TESTED** | R2_P8_IMPLEMENTED_LOCAL_TESTED：R2-P0..R2-P8 全數已實作並本地測試；無 runtime PLANNED 缺口。 |
| **DoR** | Definition of Ready：授權/基線/原意/契約/phase gates/AC/命令現況/工具鏈/claim ceiling/fresh review 十項全 Yes 才可稱 construction-ready |
| **Thin Joint Collaboration Profile** | AES 作為 PA-ASES × CKRS 的薄控制面契約：profile、activation、grant/lease、effect、bounded loop；不新增第四功能 plugin/runtime/scheduler |
| **OIRP** | Owner Intent Reconstruction & Preservation：PA compiler strict role projection＋oirp.py runtime，role 缺失拒、AI 建議不得升 explicit、反向閉合。 |
| **AIKD** | AI Knowledge Distillation：CKRS capability pack＋aikd runtime（DOC-00/EEE/12-slot/NRTV 介面；未達門檻只 partial preview）。 |
| **SBB** | Search Before Build：PA sbb.py runtime，Named→Selected→Qualified→Active，per-tool pin/license/smoke/exit/grant，不自動安裝。 |
| **RCA Specialist** | PA rca.py＋rca_investigator.toml runtime，R0–R3／八責任／minimal fix handoff；CKRS C08 提供可重放材料。 |
| **R2_P8_AUTHORIZED_CANDIDATE_PLANNED** | R2-P8 已由 Owner 預授權為可進入隔離候選施工，但 runtime 尚未實作前不得標 PASS_TESTED |

## 2. 不可變邊界

- Single Owner／Main 唯一 canonical writer；子代理互斥 write scope；不新增第四 plugin/runtime/scheduler。
- 原始上游 `PA-ASES_Workspace`／`CKRS_Workspace`／`AES_Workspace/source` 唯讀；舊 tags／ZIP bytes／歷史 evidence 不改寫。
- 本地證據固定 `TEST_ENV_ONLY`、`host_authenticity_verified=false`；作品授權維持現狀、外部獨立評測與 J5／宿主簽章為可選待辦，不阻斷。
- CEE 固定 `DESCRIPTIVE_ONLY`；退役相對優勢 claim 不得恢復。
- RoundGuard 三輪、early stop、resume 不重置、同根因最多兩策略、UNKNOWN 先 reconcile。

## 3. 規範需求（normative SHALL；REQ-AES-001..048）

### REQ-AES-001

Profile 與主權邊界：3 既有 plugin（blueprint-compiler 0.4.0、fde-stack 0.2.0、CKRS 0.6.0）＋單一 aes-joint profile family＋python -m aes；VERSION=0.7.0、AMBP_REVISION=2026.12.21-r8；無第 4 plugin/runtime/scheduler/第二 canonical writer；Main 唯一 merge/state writer；CKRS runtime 不依賴 PA-ASES；AES 目標是 thin execution control plane，不是 passive validator。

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

安全與無人值守衛生：secret 不入 repo/log/argv/文件；憑證只由本機 helper 讀取；CLI 背景非互動無 GUI；push 前 secret scan 0；作品授權維持現狀、外部評測與 J5／宿主簽章列可選待辦，不阻斷。

### REQ-AES-013

Activation 強制閘門（現行範圍）：M1–M4 需 ACTIVE ExecPlan、LaneMatrix；M2–M4 另需 GoalCard、HostCapabilityReceipt；--ckrs-full 需合法 v0.5 binding；M1 需 single_lane_reason；register_activation 單一 active mission、同 receipt 冪等、不同 receipt ACTIVATION_CONFLICT；round/effect begin 未登記 → ACTIVATION_REQUIRED。v0.5 strict 目標另由 REQ-AES-030 將 gate 延伸至 PA-ASES execute 與每次 task/effect。

### REQ-AES-014

v0.2.0 Effect mission scope：所有 effect 操作（begin/complete/unknown/reconcile/status）與 CLI 必須帶 mission_id（空/缺 → INVALID_SCOPE 或 BAD_ARGUMENTS）；跨 mission 操作拒（EFFECT_MISSION_MISMATCH）；APPLIED 冪等、UNKNOWN 需非空 evidence reconcile、NOT_APPLIED 一次重試等不變。

### REQ-AES-015

v0.2.0 CEE 完整性：每次載入重算 prereg digest、trial registration_digest 必須相符；holdout 未 seal 前 record_trial 拒、evaluate 前必須 open_holdout 且 open/evaluate 重驗 holdout sha256/bytes（缺失或 tamper 拒）；單 writer 鎖（STUDY_BUSY）；confidence==1-alpha；pair_id strip 正規化且重複拒；cost/tokens/wall_seconds 非負；synthetic_demo 的 evaluate claim_scope 固定 DESCRIPTIVE_ONLY。

### REQ-AES-016

v0.2.0 契約硬化（v0.3/v0.4 增量見 REQ-AES-017..025）：load_profile 全欄位（plugin_bindings/lanes/activation 精確清單/budget/modes/claim_status）；scope 拒絕對、drive、UNC、..並正規化 ./ // 大小寫；probe_host token 邊界防 substring 誤判；manifest exclude 限相對路徑、排除 out 自身並記錄 excluded、驗 duplicate/file_count/total_bytes/sha256、不跟隨 symlink/reparse；bundle 驗必要 5 成員、unique、role、安全路徑、digest；ckrs_bridge 拒非物件 JSON、drive、traversal、symlink 越界；argparse 錯誤一律 JSON exit 2；新增 activation/lanes CLI；claim_status 僅保留 native_plan_e2e 與 formal_release，退役 claim key 拒。

### REQ-AES-017

CKRS v0.6.0 baseline：profile plugin_bindings 精確為 pa-ases-blueprint-compiler 0.4.0、pa-ases-fde-stack 0.2.0、ckrs 0.6.0；pin plugin tree 6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1；歷史 0.5.x 與舊 0.6.1/0.6.2 反例只保留遷移稽核，不作 active binding。

### REQ-AES-018

P-1 Freeze & Import：保留 AES-PA-ASES 來源 PA main 8a9493e/tree 54b886d 與 AES-CKRS 來源 CKRS main 2ec7090/tree b48c570/plugin tree 6fbabda 的 baseline tag／SHA inventory；current 副本已升級為 PA 0.4.0/0.2.0 與 CKRS 0.6.0，原始上游仍唯讀；不公開散布私料。

### REQ-AES-019

CKRS v0.5 read-only bridge：核 brief↔jit、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report 雜湊；輸出新 AES_CKRS_V050_BINDING_RECEIPT（LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false）；遇 legacy 0.6.x artifact 即拒。v0.5 目標 research request→handoff 見 REQ-AES-033；結構驗證不等於語義品質。

### REQ-AES-020

單一 Goal/Plan 與三輪不重置：RoundGuard 以 stable goal_key 綁 mission；new mission_id／rename 不可重用同一 goal_key 重開；ACCEPTED 必須提供 64-hex acceptance_digest 與非空 evidence_ref，缺則 ACCEPTANCE_EVIDENCE_REQUIRED 且保留 IN_FLIGHT。

### REQ-AES-021

Activation 真消費：validate_activation 新增 ckrs_full；M2–M4 請求 CKRS full 而無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 單 lane 必須有非空 single_lane_reason；CKRS binding 必須為 v0.5 receipt。doctor 可帶 --ckrs-root 執行 CKRS version 比較 live version/tree；未提供標 NOT_PROVIDED，不符必須 ok=false。

### REQ-AES-022

CEE 證據來源 gate：非 synthetic study 的 trial 必須有 telemetry_verified=true、非空 raw_ref 及 judge_provenance{judge_id,independent_of_maker=true,raw_ref}；任何缺失回 EVIDENCE_UNVERIFIED；type 不符在 record_trial 即拒；輸出僅供描述性比較。

### REQ-AES-023

AMBP r8 與工具鏈：以 PA-ASES Blueprint Compiler 從 sources r8 重編四 PACK／dag／discovery／bundle 並 validate；更新 lock digest；FDE Execute/Assure/Deliver 方法落地；工程 LOOP ≤5 iterations；product L3 delivery rounds ≤3，兩者分層不得混計；R2-P0..R2-P8 全部已於 v0.7.0/r8 實作並本地測試（TEST_ENV_ONLY）。

### REQ-AES-024

交付與邊界：完整 pytest/E2E/dogfood/fresh review/secret scan/manifest/build-install-rollback/push readback/clean clone 證據；憑證僅本機 helper；作品授權維持現狀、外部評測與 J5／宿主簽章列可選待辦；host_authenticity_verified=false、TEST_ENV_ONLY 與 native Plan LIMITED 保留；不得將本地證據宣稱成宿主簽章或正式 qualification。

### REQ-AES-025

Owner 2026-12-20 撤回前版相對優勢比較需求與原意：profile claim_status、AMBP requirements/acceptance、CEE 與現行報告不得再要求、設門檻或宣稱任何相對優勢；CEE 輸出固定 DESCRIPTIVE_ONLY。

### REQ-AES-026

R2-P0 治理、基線、副本與狀態分離：AMBP r8 已由 Owner 授權標為 MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION；runtime 狀態 V070_R2_P8_IMPLEMENTED_LOCAL_TESTED，R2-P0..R2-P8 全部已實作並本地測試（TEST_ENV_ONLY）；原始 PA-ASES_Workspace/CKRS_Workspace/source 唯讀；baseline commit/tree/tag/SHA inventory 保留；MUST NOT 新增第四 plugin/runtime/scheduler/daemon/第二 canonical writer；CEE 固定 DESCRIPTIVE_ONLY，退役相對優勢 claim 不得恢復；所有 receipt TEST_ENV_ONLY、host_authenticity_verified=false。

### REQ-AES-027

R2-P1 vNext 契約、profile 與 control ledger migration：在 AES 定義並版本化 GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、ActivationReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest/Handoff、AESIntegrationEvidenceManifest；profile/family 保持 3 plugins＋1 active profile family＋1 CLI，feature flag 關閉時 legacy 行為不變。AES RoundGuard/SQLite 為 mission/activation/grant/lease/effect/acceptance 唯一 mutable owner；migration 新增 plans、plan_revisions、dispatch_tickets、host_events、host_event_verifications、execution_grants、grant_verifications、lane_leases、delegations、effect_attempts、acceptance_bindings、reviewer_receipts、research_handoffs；保留舊表/route，缺件、tamper、重複 ticket/event、過期 grant/lease、多 ACTIVE plan、scope overlap、legacy CKRS 0.6.x 全 fail-closed。

### REQ-AES-028

R2-P2 Native Goal/Plan adapter 與 NativeBindingReceipt：Native Plan 指 Codex 原生 Goal/Plan/Plan mode 能力，不是 AES ExecPlan JSON 或單一 update_plan token/fixture。host_adapter pin 並解析 source_interface、host version、raw_source_ref、source_digest、observed_at、freshness、goal/plan ref；只有位於 AES_HOST_RAW_ROOT 且經 raw parser 驗證才 HOST_RAW_VERIFIED_LOCAL；caller 自填或 root 外檔只 COOPERATIVE_OBSERVATION，不進 strict。無可讀介面才 NATIVE_BINDING_UNAVAILABLE/BLOCKED_HOST_CAPABILITY 並 portable fallback LIMITED；固定 fixture 或缺 plan token 不推論宿主永久無 Native Plan；不宣 host attestation 或無限制 native E2E。

### REQ-AES-029

R2-P2 活 Plan 權威與 append-only PlanRevision CAS：AMBP/OpenSpec＋accepted AC 是需求/規格/驗收權威；Native Plan/Tasks 是執行視圖；AES plan_registry 是唯一 append-only 控制記錄；PA per-task checkpoint 與 CKRS JIT state 從屬各自 run，不是第二可編輯 Plan。GoalBinding 欄位含 mission_id/goal_key/goal_id/objective_digest/native_goal_ref/source/bound_at/host_receipt_id；TaskSpec 含 task_id/depends_on/lane_id/write_scope（非空）/expected/input_digest/acceptance_ref/rollback_ref；PlanRevision 含 plan_id/遞增 revision/base_digest/goal_id/status/tasks/digest，舊版 immutable、每 mission 至多一 ACTIVE。revise 必須帶 expected_revision/base_digest 在 SQLite BEGIN IMMEDIATE 做 CAS；過期拒；舊版 SUPERSEDED 保留 lineage；受影響 task 及下游 REVISION_INVALIDATED；activation 綁 goal_digest/plan_id/revision/plan_digest。

### REQ-AES-030

R2-P3 execution gate、ExecutionGrant/LaneLease 與 PA 接線：AES 是 activation/grant/lease/effect/acceptance 唯一權威；PA 只存從屬 checkpoint/raw receipts，不得自發 lease/retry/reconcile/terminal。ExecutionGrant 含 grant_id、activation、mission/goal/plan/task/lane/role/write_scope、profile/mode、ticket、issuer、lease_id+fencing_token、expiry、digest、state；GrantVerificationReceipt 每次由 AES CLI 新鮮輸出 ALLOW/DENY 並含 fencing_token。strict execute 在 startup/task/effect 每 phase 呼叫 verify-grant；DENY/timeout/過期/撤銷/錯 scope/tamper exit 2 零效果。未知效果先 reconcile，NOT_APPLIED 才允一次重試；兩 store 不一致 fail-closed BLOCKED_RECONCILE；可分離 lane ≥2 必須真並行，單 slice 需 SINGLE_LANE_JUSTIFIED。

### REQ-AES-031

R2-P4 真實 native subagents/worktrees、DispatchTicket/DelegationReceipt 與 Main merge：DispatchTicket 單次使用且本身不授權效果，native task 必須走 next→AES grant/lease→原生 spawn→record-event→result。HostEventEnvelope 含 event_id/ticket_id/event_type/parent-child agent ID/start-end/worktree path/base-head commit/raw_artifact_ref+digest/source_interface/host version/observed_at；HostEventVerificationReceipt 由 parser 驗 raw 後給 evidence_class（HOST_RAW_VERIFIED_LOCAL 或 COOPERATIVE_OBSERVATION）與 claim_ceiling TEST_ENV_ONLY_NOT_ATTESTATION；同 event 冪等、不同 digest 衝突拒。DelegationReceipt 記 delegation_id/ticket_id/lane/parent-child host session IDs/spawn-start-end/worktree base-head/write_scope/output digest/verification refs/merged commit/status。AES 是唯一 LaneLease owner；worktree checker 驗實際 git worktree、base/head、scope 互斥、active children ≤3。真並行最低門檻：≥2 distinct child IDs、timestamp 重疊>0、2 disjoint real worktrees、Main merge、受影響整合回歸；sequential/Python threads/同 cwd/重疊 scope/假 child ID/無 raw/重播 ticket/caller 自製 snapshot 不進 strict Gate；無 raw 只可 COOPERATIVE_OBSERVATION；缺 host 能力 BLOCKED_HOST_CAPABILITY。

### REQ-AES-032

R2-P5 bounded L3、EffectAttempt、AcceptanceReceipt、預算與 no-progress：保留三輪、early stop、resume/rename/replan 不重置、同 root cause 最多 2 策略；ACCEPTED 必須綁完整 AcceptanceReceipt（subject_digest、goal_digest、plan_digest、exact_cases、oracle_digest、test_raw_ref、fresh_review_ref、round_no、verdict、digest），缺任意 receipt 或只格式字串不得 ACCEPT。effect_id=sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)；attempt_id=sha256(plan_revision|round|lane|nonce)；attempt key 含 grant/lease；APPLIED 冪等、UNKNOWN 封鎖待 reconcile、NOT_APPLIED 至多一次 retry、跨 mission/lane 不重用。PA recovery 只保存 subordinate raw/evidence，不自行判 UNKNOWN/retry。Host telemetry 只收真實 receipt 的 wall/tool turns/spawn/tokens/cost，缺為 UNKNOWN/null 不補 0；soft/hard budget 僅有真 source 才標 enforced；no-progress 檢查 artifact delta 與重複 tool+args，達上限停並保留 partial；故障注入/第 4 次 begin/alias 重置/UNKNOWN 重送/第二次 retry/tamper 全部 fail-closed。

### REQ-AES-033

R2-P6 CKRS 0.6.0 研究接合與 CKRSResearchRequest/Handoff：AES 以 pinned AES-CKRS 0.6.0 CLI 產生 ResearchBrief/OutcomeContract；完成後核對 evidence-verify、report-audit、ledger-summary、manifest-build/verify 與 brief↔jit↔query-summary↔report-audit↔manifest digest；collect 成 CKRSResearchRequest/Handoff，強制 request/brief/scope/plan/task binding；CKRS runtime_dependency_on_pa_ases=false；tamper/legacy 拒；結構完整不等於語義品質，synthetic demo 不作研究證據。

### REQ-AES-034

R2-P7 PA assure/deliver、fresh ReviewerReceipt、統一證據 manifest 與 rollback：PA assure/deliver/doctor 消費 AES activation、PlanRevision、DelegationReceipt、worktree、effect、fresh review；deliver 綁 accepted candidate digest、dist manifest、install receipt、LKG rollback；AESIntegrationEvidenceManifest 以相對 POSIX、SHA-256、bytes 驗證，missing/unlisted/tamper/unsafe/symlink/reparse/duplicate/count/total mismatch 全拒；ReviewerReceipt 必須 fresh context、唯讀、未修補；maker 自審或同 context 不得 ACCEPT。

### REQ-AES-035

R2-P7-PG Promotion Gate、enforcement matrix 與 claim 邊界：版本化 promotion 由 Owner r10 明示授權、CR-AES-025 記錄；未經新 Owner CR 不自動更新 pin/profile/lock/tag/plugin identity；enforcement 分級維持 AES/PA CLI machine-enforced、Main 自願 native cooperative、native direct/shell UNENFORCED_NATIVE_DIRECT；receipt 固定 TEST_ENV_ONLY/LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false；CEE 固定 DESCRIPTIVE_ONLY，不得恢復相對優勢 claim；作品授權、外部評測與 J5／宿主簽章列可選待辦，不阻斷。

### REQ-AES-036

R2-P8 全量方法能力、CI 與防降級：OIRP、AIKD、CEE 描述性強化、SBB、RCA Specialist、strict gate/handoff、host/dogfood、hash-pinned requirements-aes-ci.lock 已完成 runtime 與本地測試（TEST_ENV_ONLY）；不得新增第五 plugin/獨立 runtime/第二研究引擎/第二 scheduler；不得自批 formal qualification、J5 或外部簽章；DoR/防降級紀錄完整：固定 fixture 不推論宿主無 Native Plan、CEE 只描述性、原始上游/tag/identity 不改、新 runtime 能力均有 code＋test node＋證據。

### REQ-AES-037

AMBP r8 主用＋可執行施工定案：依 AES 全棧 LOOP 與 R2-P8 前輪 RCA，將 AMBP 由 2026.12.21-r7 升級為 2026.12.21-r8；R2-P8 全部 runtime 完成並本地測試，所有 P8 runtime AC 為 PASS_TESTED；作品授權、外部獨立評測、J5／宿主簽章列可選待辦，不阻斷。

### REQ-AES-038

同 DB 控制面一致性（CR-U04）：RoundGuard 與 vNext control_ledger 共用同一 SQLite；goal_bindings 同 mission 既有 row 沿用；plan_registry 對 binding_json IS NULL 驗 goal_key 後補寫或具名錯誤；activation 收斂為單一權威；same-DB E2E 正負測通過。

### REQ-AES-039

OIRP（Owner Intent Reconstruction & Preservation，R2-P8 runtime）：PA-ASES 實作 compiler 嚴格 role projection、缺 role／非法 role 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI；未完整閉合只可 preview，admission 必須通過。

### REQ-AES-040

AIKD（AI Knowledge Distillation，R2-P8 runtime）：CKRS 實作可執行 bounded runtime，支援 DOC-00 術語考古、EEE 保護、五 route／12-slot、source/semantic/body 三分母、capsule+prose、non-AIKD corpus、partial preview／replacement 門檻、consent/歷史 model/persona 邊界與可選 NRTV 介面；未達門檻只可 partial preview。

### REQ-AES-041

CEE 描述性（comparative-evaluation，R2-P8）：CEE 僅輸出 DESCRIPTIVE_ONLY、退役 claim keys 拒；CKRS evidence-verify 與 AES bridge 加嚴 semantic alignment／independent origins／triggered challenge，失敗證據不得 VERIFIED，保留結構上限。

### REQ-AES-042

SBB（Search Before Build，R2-P8 runtime）：PA-ASES 實作 Named→Selected→Qualified→Active 嚴格狀態機與 DISCOVER/ADMIT/REASSESS；每工具 per-need grant/pin/license/smoke/exit、fallback/rollback；禁止自動安裝，輸出 SBB-DECISIONS；不得宣稱全部工具已准入。

### REQ-AES-043

RCA Specialist（R2-P8 runtime）：PA-ASES 提供 fde-rca 與 .codex/agents/rca_investigator.toml、rca.py R0–R3／八責任／單一變因實驗／minimal fix handoff；CKRS technical-investigation C08 提供可重放材料；不改 oracle、不寫 canonical、不開第二完整 workflow，證據不足 UNVERIFIED。

### REQ-AES-044

strict gate／Assure／Deliver／evidence 加嚴（R2-P8）：validate_assure_receipt strict 強制 trusted expected_exact_ids、explicit trusted raw root、expected subject 與 raw digest；paases_bridge 使用版本化 exact member profile 並拒 cache／未知成員；PA AesGrantGate 強制 approved AES root/state DB ACL/ownership、lease/fencing，每 phase verify-grant。

### REQ-AES-045

CKRS handoff 與 tree pin 對帳（R2-P8）：CKRS 兩歷史紅已修並保留 traversal/secret assertion；strict_guard 加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension 並接入 exporter；AES handoff 強制 request/brief/scope/plan/task binding；tree pin registry 對帳 v0.5.0/v0.5.1/v0.5.2/v0.6.0 與歷史 remote。

### REQ-AES-046

Native host／真 lanes／CI 候選／版本分離（R2-P8）：host raw export 限 AES_HOST_RAW_ROOT；probe_host 真實觀測本機 process/git 能力；M2/M3/M4 需 HostCapabilityReceipt；worktree/local host receipt 與 DelegationReceipt；hash-pinned CI candidate workflow 不改 required check；版本化 promotion 經 Owner 授權，外部宿主簽章列可選待辦。

### REQ-AES-047

工具鏈覆蓋、具名與防降級：AMBP r8 提供具名工具／技術／選型／工作流／開源項目覆蓋矩陣，AES／CKRS／PA Blueprint Compiler／FDE Stack 版本與通訊協定一致；plugin-dist runtime 與 repo 同步；secret scan 0；manifest 與 remote readback 一致；不得誇稱外部 qualification。

### REQ-AES-048

R2-P8 全量驗收與交付：所有 P8 runtime AC 必須有 executable code、negative-first test node、raw evidence；T-G28 七類整合 dogfood ≤3 rounds／2 strategies／fresh reviewer；完成版本化封裝、manifest、secret scan、install/readback 與 GitHub push；作品授權、外部獨立評測、J5／宿主簽章僅列可選待辦，不列阻斷。

## 4. 驗收與追溯

- acceptance cases 見 `AMBP/acceptance/cases.tsv`：77 案；P8 runtime AC 全數 `PASS_TESTED`，文件契約為 `DOC_CONTRACT_TESTED`；無待實作項目。
- REQ-AES-001..048 全部在 `AMBP/openspec/changes/build-aes/specs/aes/spec.md` 與 bundle PACK02。
- `sources.json`、bundle、OpenSpec、四 PACK 與 acceptance 一致：r8／21 turns／48 REQ／51 DAG／77 AC。

## 5. R2-P8 runtime 落點

- OIRP：`AES-PA-ASES/src/pa_ases/oirp.py`、`compiler.py`。
- AIKD：`AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/aikd.py`。
- CEE／evidence：`src/aes/cee.py`、CKRS `r5_contracts.py`／evidence references。
- SBB／RCA：`AES-PA-ASES/src/pa_ases/sbb.py`、`rca.py`、`.codex/agents/rca_investigator.toml`。
- strict gate／handoff／host／dogfood：`paases_evidence.py`、`paases_bridge.py`、`research_adapter.py`、`ckrs_v050_bridge.py`、`host_adapter.py`、`scripts/dogfood_p8.py`。

## 6. r9 全棧閉環升級需求（REQ-AES-049..060）

| 需求 | 摘要 |
|---|---|
| `REQ-AES-049` | 用途驅動治理（DOP）：profile 宣告 purpose=PERSONAL_PRIVATE_COMMUNITY 與 nonblocking（作品授權選擇、外部獨立評測、J5/宿主簽章）；governance_route 對已裁定 optional 給 ADVISORY_NONBLOCKING 不阻斷、不重複詢問；真實安全/秘密/未授權公開發布/不可逆效果/越權仍 BLOCK_AFFECTED_SCOPE；內部可修缺陷 REPAIR_INTERNAL、宿主能力缺失 DEGRADE_SCOPED_LIMITED、範圍變更才 OWNER_DECISION。 |
| `REQ-AES-050` | RCC 需求→能力→任務→驗收閉合：需求 universe 由 Owner atoms＋有效 requirements＋accepted CR 生成，不得由已完成 task 逆推或自行 optional 化；source→REQ→capability→task→DAG hard dependency→AC→raw evidence exact-set；拒孤兒、cycle、無證據 DONE；跨版 lineage 用 CARRIED_OPEN/VERIFIED_SAME_OUTCOME/SUPERSEDED_EQUIVALENT/DEFERRED_OWNER/BLOCKED_DEPENDENCY/WITHDRAWN_OWNER；remaining 為空且回歸/交付通過才 SCOPE_COMPLETE。 |
| `REQ-AES-051` | closure runtime：新增 stdlib src/aes/closure.py 與 `aes closure project|verify|summary`；project 讀 sources/cases 生成帶 source/cases digest 的 AES_RCC_CLOSURE_CONTRACT（r8 baseline 48 REQ 標 VERIFIED_SAME_OUTCOME；r9 cohort REQ-049..060 必具 task+case）；verify 以 ledger 檢查 identity、exact cases、subject/oracle digest、raw/review ref、DAG 依賴 accepted、unexpected case；缺件 fail-closed 且只宣稱 STRUCTURAL_PASS_ONLY。 |
| `REQ-AES-052` | TRC 工具落地義務：Selected＋required/triggered＋已授權的工具必生成具名 obligation（15 欄位）；deadline 為 consumer ready 前的 DAG 硬依賴邊，只阻受影響 consumer；Resolved≠Installed≠Wired≠Qualified≠Active，Active 需真實消費 receipt；SBB 保持零副作用，安裝由 FDE Execute 在 ExecutionGrant 下用官方 installer/mise/uv/npm 執行；不適用工具須政策 disposition 與 fallback lineage。 |
| `REQ-AES-053` | TRC runtime：新增 stdlib src/aes/tool_realization.py 與 `aes tools project|verify`；policy enum 七值；拒 UNRESOLVED/latest/mismatch pin、缺 probe/authorization/readback/install ref、未達 QUALIFIED/ACTIVE、consumer 未 consumed、consumer 不在 DAG、install_task 非 consumer 依賴邊、orphan consumer；NATIVE_PROVIDED 不重複安裝但需等價證據。 |
| `REQ-AES-054` | JIT 全能力路由：新增 stdlib src/aes/capability_routing.py 與 `aes capability registry|verify`；14 具名能力（CKRS 6、PA-ASES 7、AES 1）逐 task 被考慮；四狀態 INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY；需 trigger/authorized/status/reason/raw_ref/producer/consumer/consumption_ref；triggered+authorized 未調用為 ROUTING_VIOLATION、INVOKED 缺 consumer 為 ORPHAN_OUTPUT、未考慮為 UNCONSIDERED_CAPABILITY；全量考慮不等於全量調用。 |
| `REQ-AES-055` | EDL 實質進化 Dogfood：新增 scripts/edl_dogfood.py Tier B：真實缺陷 before 紅 → RCA/修補 → 同題重跑 after 綠 → holdout/regression → metrics；報告 version/ambp_revision 從套件動態讀取，不硬編；same oracle digest 才可 IMPROVED，否則 REJECTED；缺值維持 NOT_MEASURED 不補 0；保留 Tier A r8 7/7 作 conformance regression；不得以文件/收據代替能力改善。 |
| `REQ-AES-056` | CI 修補與潔淨 clone 可重現：validate.yml 與 non-required candidate workflow 檢出 pinned CKRS sibling（ref 1323841667cacc78aa30caf397e5c3415c32b1af）、--require-hashes lock、執行 pytest＋version＋doctor --ckrs-root＋verify-manifest；tests 以 AES_CKRS_TEST_ROOT 或 sibling 解析依賴，host process probe contract tests 用 deterministic fixture 模擬本機命令觀測並保留 missing-codex 負測；不改 required check identity/ruleset；候選不得借用歷史 PASS。 |
| `REQ-AES-057` | closure preflight 結構預檢：新增 stdlib scripts/closure_preflight.py 比較 frozen contract 與 ledger projection（schema/identity/contract drift/acyclic/necessity/owner decision/orphan/exact case/accepted dependency/tool policy/pin/qualification/consumer/deadline）；輸出 STRUCTURAL_PASS_ONLY 或 FAIL_CLOSED，負測 exit 1。 |
| `REQ-AES-058` | Owner 可讀摘要與量測：`aes closure summary` 由 metrics 產生 AES_OWNER_SUMMARY；metrics 覆蓋 valid_accepted/needed、active/required tools、eligible invocations、unjustified misses、consumed outputs、repaired/actual defects、regression/reopened、inappropriate holds、duplicate asks、owner interventions、wall/tokens/cost；缺值為 NOT_MEASURED、derived 為 null，不得補 0；owner_decision_required 只在 scope 真變更時列出。 |
| `REQ-AES-059` | 工具/技術/選型/工作流/開源項目具名矩陣與防降級：AMBP r9 更新具名 matrix（Native Codex Goal/Plan/subagent/worktree/sandbox REUSE；OpenSpec 2.4.1 candidate BEFORE_USE；mise candidate；REA v7.2.0 CONDITIONAL_JIT/SBB；zizmor OPTIONAL；Promptfoo/Inspect/Ragas/TruLens/DeepEval/external benchmarks SKIPPED_BY_OWNER；Temporal/LangGraph etc. REJECT duplicate core；外部獨立評測不執行）；不新增第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；不得恢復退役 claim；未真裝/未 qualify 不得稱 Active。 |
| `REQ-AES-060` | AMBP r9 定案與交付：以 PA Blueprint Compiler 重編 r9 bundle（四 PACK/dag/discovery）；更新 blueprint 01-04、OpenSpec、CR-AES-026、Owner authorization r11、acceptance cases.tsv AC-78..97、TOOLCHAIN-COVERAGE；同步 AES.lock.json/profile/plugin-dist runtime；產出 AMBP/r9 自檢、evidence/r9（pytest raw、dogfood、closure、secret scan、release receipt）、release/aes-0.8.0-plugin.zip、DELIVERY-MANIFEST.json；Main 推送 GitHub main/tag v0.8.0/readback；歷史 r8/tags/bytes 保留不改寫；升格主用＋可執行施工。 |

### REQ-AES-049

用途驅動治理（DOP）：profile 宣告 purpose=PERSONAL_PRIVATE_COMMUNITY 與 nonblocking（作品授權選擇、外部獨立評測、J5/宿主簽章）；governance_route 對已裁定 optional 給 ADVISORY_NONBLOCKING 不阻斷、不重複詢問；真實安全/秘密/未授權公開發布/不可逆效果/越權仍 BLOCK_AFFECTED_SCOPE；內部可修缺陷 REPAIR_INTERNAL、宿主能力缺失 DEGRADE_SCOPED_LIMITED、範圍變更才 OWNER_DECISION。

### REQ-AES-050

RCC 需求→能力→任務→驗收閉合：需求 universe 由 Owner atoms＋有效 requirements＋accepted CR 生成，不得由已完成 task 逆推或自行 optional 化；source→REQ→capability→task→DAG hard dependency→AC→raw evidence exact-set；拒孤兒、cycle、無證據 DONE；跨版 lineage 用 CARRIED_OPEN/VERIFIED_SAME_OUTCOME/SUPERSEDED_EQUIVALENT/DEFERRED_OWNER/BLOCKED_DEPENDENCY/WITHDRAWN_OWNER；remaining 為空且回歸/交付通過才 SCOPE_COMPLETE。

### REQ-AES-051

closure runtime：新增 stdlib src/aes/closure.py 與 `aes closure project|verify|summary`；project 讀 sources/cases 生成帶 source/cases digest 的 AES_RCC_CLOSURE_CONTRACT（r8 baseline 48 REQ 標 VERIFIED_SAME_OUTCOME；r9 cohort REQ-049..060 必具 task+case）；verify 以 ledger 檢查 identity、exact cases、subject/oracle digest、raw/review ref、DAG 依賴 accepted、unexpected case；缺件 fail-closed 且只宣稱 STRUCTURAL_PASS_ONLY。

### REQ-AES-052

TRC 工具落地義務：Selected＋required/triggered＋已授權的工具必生成具名 obligation（15 欄位）；deadline 為 consumer ready 前的 DAG 硬依賴邊，只阻受影響 consumer；Resolved≠Installed≠Wired≠Qualified≠Active，Active 需真實消費 receipt；SBB 保持零副作用，安裝由 FDE Execute 在 ExecutionGrant 下用官方 installer/mise/uv/npm 執行；不適用工具須政策 disposition 與 fallback lineage。

### REQ-AES-053

TRC runtime：新增 stdlib src/aes/tool_realization.py 與 `aes tools project|verify`；policy enum 七值；拒 UNRESOLVED/latest/mismatch pin、缺 probe/authorization/readback/install ref、未達 QUALIFIED/ACTIVE、consumer 未 consumed、consumer 不在 DAG、install_task 非 consumer 依賴邊、orphan consumer；NATIVE_PROVIDED 不重複安裝但需等價證據。

### REQ-AES-054

JIT 全能力路由：新增 stdlib src/aes/capability_routing.py 與 `aes capability registry|verify`；14 具名能力（CKRS 6、PA-ASES 7、AES 1）逐 task 被考慮；四狀態 INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY；需 trigger/authorized/status/reason/raw_ref/producer/consumer/consumption_ref；triggered+authorized 未調用為 ROUTING_VIOLATION、INVOKED 缺 consumer 為 ORPHAN_OUTPUT、未考慮為 UNCONSIDERED_CAPABILITY；全量考慮不等於全量調用。

### REQ-AES-055

EDL 實質進化 Dogfood：新增 scripts/edl_dogfood.py Tier B：真實缺陷 before 紅 → RCA/修補 → 同題重跑 after 綠 → holdout/regression → metrics；報告 version/ambp_revision 從套件動態讀取，不硬編；same oracle digest 才可 IMPROVED，否則 REJECTED；缺值維持 NOT_MEASURED 不補 0；保留 Tier A r8 7/7 作 conformance regression；不得以文件/收據代替能力改善。

### REQ-AES-056

CI 修補與潔淨 clone 可重現：validate.yml 與 non-required candidate workflow 檢出 pinned CKRS sibling（ref 1323841667cacc78aa30caf397e5c3415c32b1af）、--require-hashes lock、執行 pytest＋version＋doctor --ckrs-root＋verify-manifest；tests 以 AES_CKRS_TEST_ROOT 或 sibling 解析依賴，host process probe contract tests 用 deterministic fixture 模擬本機命令觀測並保留 missing-codex 負測；不改 required check identity/ruleset；候選不得借用歷史 PASS。

### REQ-AES-057

closure preflight 結構預檢：新增 stdlib scripts/closure_preflight.py 比較 frozen contract 與 ledger projection（schema/identity/contract drift/acyclic/necessity/owner decision/orphan/exact case/accepted dependency/tool policy/pin/qualification/consumer/deadline）；輸出 STRUCTURAL_PASS_ONLY 或 FAIL_CLOSED，負測 exit 1。

### REQ-AES-058

Owner 可讀摘要與量測：`aes closure summary` 由 metrics 產生 AES_OWNER_SUMMARY；metrics 覆蓋 valid_accepted/needed、active/required tools、eligible invocations、unjustified misses、consumed outputs、repaired/actual defects、regression/reopened、inappropriate holds、duplicate asks、owner interventions、wall/tokens/cost；缺值為 NOT_MEASURED、derived 為 null，不得補 0；owner_decision_required 只在 scope 真變更時列出。

### REQ-AES-059

工具/技術/選型/工作流/開源項目具名矩陣與防降級：AMBP r9 更新具名 matrix（Native Codex Goal/Plan/subagent/worktree/sandbox REUSE；OpenSpec 2.4.1 candidate BEFORE_USE；mise candidate；REA v7.2.0 CONDITIONAL_JIT/SBB；zizmor OPTIONAL；Promptfoo/Inspect/Ragas/TruLens/DeepEval/external benchmarks SKIPPED_BY_OWNER；Temporal/LangGraph etc. REJECT duplicate core；外部獨立評測不執行）；不新增第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；不得恢復退役 claim；未真裝/未 qualify 不得稱 Active。

### REQ-AES-060

AMBP r9 定案與交付：以 PA Blueprint Compiler 重編 r9 bundle（四 PACK/dag/discovery）；更新 blueprint 01-04、OpenSpec、CR-AES-026、Owner authorization r11、acceptance cases.tsv AC-78..97、TOOLCHAIN-COVERAGE；同步 AES.lock.json/profile/plugin-dist runtime；產出 AMBP/r9 自檢、evidence/r9（pytest raw、dogfood、closure、secret scan、release receipt）、release/aes-0.8.0-plugin.zip、DELIVERY-MANIFEST.json；Main 推送 GitHub main/tag v0.8.0/readback；歷史 r8/tags/bytes 保留不改寫；升格主用＋可執行施工。

## 7. r9 驗收與追溯

- acceptance cases 延伸至 AC-AES-97；REQ-AES-049..060 全部具備 exact test node 與 raw evidence。
- 歷史 r8 需求 001..048 保留為 baseline（VERIFIED_SAME_OUTCOME），r9 以回歸測試確保不回退。

## 8. r10 全棧落地需求（REQ-AES-061..072）

### REQ-AES-061

工具鏈真實安裝與鑑定：於授權本機實際安裝 OpenSpec 2.4.1（npm @fission-ai/openspec，MIT，前版 2.0.0 rollback）、mise 2026.12.14（jdx/mise 官方 GitHub zip，MIT）、REA 7.2.0（npm rea-agents + Node 24.24.0，MIT）、zizmor 1.33.1（PyPI wheel，MIT）；每個工具執行真實 --version 探針、記錄版本/path/executable sha256/output sha256/授權/rollback；r10 現行矩陣不得再出現候選或未鑑定狀態。

### REQ-AES-062

TRC 可執行資格化：tool_realization 新增 execute_qualification_command 與 build_qualification_receipt；真實執行命令、解析 resolved executable、版本與 pin 完全相符才產生 ACTIVE receipt，失敗或版本不符 fail-closed；scripts/qualify_toolchain_r10.py 產生 core/toolchains/r10-toolchain.json（8 工具：openspec/mise/rea/zizmor/node/python/pytest/git）與逐工具 probe raw。

### REQ-AES-063

RCC strict identity 修補（真實缺陷 D1）：closure 新增 contract_digest；project_universe 帶 plan_revision；evaluate_ledger 拒絕錯 plan_revision、錯 contract_digest、mission 不一致；保留既有 exact-case/dependency/subject/oracle 檢查。

### REQ-AES-064

工具義務 canonical DAG 解析修補（真實缺陷 D2）：`aes tools project --dag AMBP/sources.json` 支援 sources.json 的 dag list、{'tasks': ...}、list 與 map；depends_on 以逗號與分號分割；正確檢查 consumer 存在與 install_task 直接依賴邊。

### REQ-AES-065

全棧 LOOP 稽核 runtime：新增 stdlib src/aes/loop_audit.py 與 `aes loop audit|status`；整合 DOP profile、RCC closure contract+ledger、TRC r10 registry、JIT routing decisions、EDL real-defect report；輸出 AES_LOOP_AUDIT_RECEIPT，任何缺件/tamper/版本漂移 → FAIL_CLOSED exit 1。

### REQ-AES-066

JIT 能力路由決策矩陣：evidence/r10/capability-routing-decisions.json 對 14 個具名能力逐一裁決（INVOKED/NOT_TRIGGERED），每個 INVOKED 具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 有理由；loop audit 以 capability_routing.evaluate_routing 全量驗證，觸發未調用/孤兒輸出/未考慮能力 fail-closed。

### REQ-AES-067

真實缺陷 EDL Tier B：保留 baseline 98adb7e 的 red-d1/red-d2 raw 與修補後 after-d1/after-d2 raw、oracle 輸入檔案與 digest；scripts/edl_r10_report.py 產生 evidence/r10/dogfood/edl-r10-report.json：status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、tokens/cost=NOT_MEASURED、version/ambp_revision 動態相符。

### REQ-AES-068

DOP 強制與 Owner 摘要：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項；`aes loop status` 回報 purpose 與 owner_decision_required=[]；loop audit DOP check fail-closed；r10 現行文件中作品授權/外部評測/J5 僅為非阻斷可選待辦，不出現 blocking/HOLD 詞樣；所有 acceptance 無未完成狀態。

### REQ-AES-069

r10 具名工具/技術/選型/工作流/開源覆蓋矩陣：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 以 QUALIFIED_ACTIVE/REUSE_NATIVE/JIT_ON_DEMAND/NONBLOCKING_OPTIONAL_ONLY/REJECTED_DUPLICATE_CORE/METHOD_ONLY 具名列出每個工具與方法（OpenSpec/mise/REA/zizmor/Node/Python/pytest/Git/Native Codex/QMD/rg/parsers/CKRS specialists/Docling/MarkItDown/Playwright/MCP/Dev Container/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph/Beads/Ralph/HarnessFlow 等）；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、NEW_RUNTIMES=0、RUNTIME_GAP=0、CEE=DESCRIPTIVE_ONLY、RULESET_CHANGE=0。

### REQ-AES-070

AMBP r10 定案與版本 0.9.0：sources 28 turns/72 REQ/83 DAG/117 AC；REQ-061..072、T70..T83、AC-98..117；更新四 Blueprint、OpenSpec、CR-AES-027、Owner authorization r12、GOAL/MASTER/README；以 PA Blueprint Compiler 重編 bundle；profile/lock/plugin-dist/runtime/version 全部同步 0.9.0/r10。

### REQ-AES-071

r10 證據與全量回歸：evidence/r10 包含 toolchain probes、EDL red/after raw＋report、loop audit receipt、AES/PA/CKRS pytest raw、secret scan 0、isolated install probe、release receipt、SELF-CHECK、LOOP-LOG；AES full pytest 全綠；PA/CKRS plugin-dist 回歸通過；GitHub Actions validate 同 SHA success。

### REQ-AES-072

r10 升格、推送與 readback：release/aes-0.9.0-plugin.zip、DELIVERY-MANIFEST 更新、commit/push main、tag v0.9.0、GitHub Release、remote readback main/tag/Actions success；歷史 r9 與更早 tags/bytes/evidence 保留不改寫；外部評測/J5/作品授權維持非阻斷可選待辦。

## AMBP r11 / AES 0.10.0 — FSCL（SBB-FSOC-FSAR）增量

- **FSOC** (`AES_FULL_SCOPE_CONTRACT`) 凍結 20 個 r11 outcomes 與 exact cases；r10 72 REQ/83 tasks 以 `lineage.authority_ref` 繼承，不以 ID prefix 推斷。
- **Authoritative Oracle Lock** (`AES_ORACLE_LOCK`) 綁定 scope digest、typed metrics/op/value/unit 與非數值 expected；下游降級輸出 `ORACLE_DOWNGRADE_DENIED`。
- **SBB-LI** 保留單一 FDE SBB core，Compiler 設計入口與 Execute 施工入口共用決策記錄；`SBB-DECISIONS.json` 三筆決策投影 PACK03/04。
- **JIT/TRC** 對 14 能力 exact-set 由 task features 推導 trigger，raw/consumption receipt 必須存在且 task/digest/kind/effect 相符；install task 不得自我消費。
- **FSAR** 由 distinct context 讀 immutable snapshot，輸出 `AES_FULL_SCOPE_REVIEW`；僅有 findings/verdict，無寫入/Oracle/終態權。
- **Mission Acceptance** `verify_accept` 分離 TASK/PHASE/MISSION；只有真 `AES_VERIFIED_EXECUTION_LEDGER` + FSAR + binding + CAS 可將 Mission 寫 `ACCEPTED`。
- **EDL/DF**：D3 缺失 JIT evidence refs、D4 資格化自我消費為 r11 真缺陷；DF-01..20、FS-01..12、SBB-01..10 皆為可重跑測試。

詳細契約與變更：`AMBP/r11/SELF-CHECK-REPORT.md`、`AMBP/r11/BLUEPRINT-TRACEABILITY.tsv`、`AMBP/r11/DESTRUCTIVE-GAP-TESTS.json`。


## AMBP r12 / AES 0.11.0 — 完整檢查與缺口修補

- **REQ-AES-093** — FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。
- **REQ-AES-094** — FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。
- **REQ-AES-095** — Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。
- **REQ-AES-096** — Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。
- **REQ-AES-097** — 單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。
- **REQ-AES-098** — 動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。
- **REQ-AES-099** — SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。
- **REQ-AES-100** — JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。
- **REQ-AES-101** — TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。
- **REQ-AES-102** — EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。
- **REQ-AES-103** — 文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。
- **REQ-AES-104** — AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。
- **REQ-AES-105** — Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。
- **REQ-AES-106** — 版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。
