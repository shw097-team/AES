# AES v1.0.0 Specification (AMBP 2026.12.23-r14)

**Revision**: `2026.12.23-r14`  
**Requirement count**: 130  
**Task count**: 208  
**Acceptance count**: 228

## Requirements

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

### REQ-AES-073
FSOC 全量承諾與通用 lineage：AES_FULL_SCOPE_CONTRACT 凍結 required outcomes/source_refs/cases/statement；closure/full_scope 採任意 ID namespace，禁止以 numeric prefix 或 ID<49 推歷史完成；移除／optionalize 必須有 owner CR + authorized_scope_changes，缺 lineage_ref 的 VERIFIED_SAME_OUTCOME fail-closed。

### REQ-AES-074
Authoritative Oracle Lock：AES_ORACLE_LOCK bound scope_digest/owner_authority_ref/case exact-set；metrics 含 op/value/unit 與非數值 expected；compare_oracle_locks 拒任何降級（ORACLE_DOWNGRADE_DENIED），更嚴允許、正式 owner change ref 例外；不得硬編 CNPGP 85/75/80。

### REQ-AES-075
Mission Acceptance 交易閘門：verify_accept 支援 TASK/PHASE/MISSION；legacy/無 scope 只算局部不終結；TASK/PHASE 保持 Mission EXECUTING；MISSION 必須 full_scope_ref、exact required cases、FSOC/Oracle/ledger/FSAR/binding 同步、expected_state_revision CAS、唯一 idempotent binding，全量失敗不得寫 ACCEPTED。

### REQ-AES-076
Verified Execution Evidence + FSAR：AES_VERIFIED_EXECUTION_LEDGER 每 required case 必須有真實 argv/exit/raw_ref+sha256/producer_receipt_ref/assertion_id/subject_digest/build_digest/oracle_digest；結構合成不得冒充；FSAR 必須 distinct context、immutable snapshot 機制、scope/candidate/build/oracle/plan binding、全 required outcomes、零 blocking finding。

### REQ-AES-077
JIT/TRC 真消費：strict evaluator 驗 raw/consumption 檔案存在、JSON capability/producer/consumer/task/output_digest/input_digest/effect；trigger 由 task_features 推導且 mismatch deny；TRC qualified 與 ACTIVE consumption 分離，install/qualification task 自我消費拒絕；8 工具全部具下游 consumer receipt，REA CONDITIONAL_JIT。

### REQ-AES-078
SBB-LI 單核雙入口三階段：保留 pa_ases.sbb 唯一 core；SBB_DECISION_RECORD 必含 outcome/trigger/source/candidates/decision/fit_gap/pin/authority/consumer task/rollback/output_digest；Compiler PACK03/04 具 decision_id/digest 消費證明；Trigger 從需求特徵推導，無同需求決策不得架構凍結；禁止第二 runtime/靜默替換/非法安裝。

### REQ-AES-079
有界自主 LOOP：full_scope.remaining_outcomes 與 next_ready_tasks 以凍結 required outcomes 驅動下一批；phase acceptance 保留 remaining；三個 active children、3 delivery rounds、5 engineering loops、每根因 2 策略、resume 不重置、UNKNOWN 先 reconcile；不新增 scheduler。

### REQ-AES-080
結構稽核隔離：loop_audit 只出 STRUCTURAL_PASS_ONLY、authority=STRUCTURAL_ONLY、can_accept_mission=false；內建 ledger kind=AES_STRUCTURAL_PROJECTION_LEDGER、structural_projection=true、raw_ref=STRUCTURAL_PROJECTION_ONLY；不得作為 Mission Acceptance；closure generic IDs/lineage 無 hardcode。

### REQ-AES-081
EDL r11 真實演化量測：承接 D3（missing JIT evidence refs accepted）與 D4（T71 自我消費 accepted）同 oracle red→修補→after green；same_oracle 由 before/after oracle 檔案 sha256 相等機械計算；version/ambp_revision 動態相符；cost/time/token 缺值 NOT_MEASURED；dogfood_p8 header 不再硬編舊版。

### REQ-AES-082
DF-01..20 跨專案 dogfood 永久回歸：負向覆蓋 Oracle 降級、假 PASS/缺 argv/assertion、Reviewer 缺 subject/build/stale/self、語義 kind 錯配、NOT_RUN、Current Truth 衝突、stale ref、scope 衝突/漏覆蓋、partial exact cases、結構 ledger、phase/mission、witness JIT、patch regression；正向覆蓋全量真實證據可一次 MISSION_ACCEPTED 與 Deliver。

### REQ-AES-083
FSAR native role 與獨立性邊界：新增 .codex/agents/aes_scope_reviewer.toml，要求 fresh context、immutable/read-only snapshot、原意→成果重建、不可修 code/oracle/terminal state；TOML 不冒充 sandbox，claim ceiling 固定 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED，不要求外部 J5 簽章阻斷私用。

### REQ-AES-084
FSAR finding-to-repair：review 輸出 covered/missing outcomes、unsupported acceptances、blocking findings、repair tasks 與 regression；Main 唯一寫入；review 不可自簽 Mission；findings 缺受影響 outcome/repair/regression 不能通過；不新增只拒收不修補的 gate 堆棧。

### REQ-AES-085
Current Truth / lineage / supersession：sources.lineage 顯式記錄 r10 baseline 72 REQ/83 Task 與 authority_ref；r11 新 20 REQ active；CR-AES-028 與 Owner authorization r13 存在；stale evidence ref 回報 RAW_REF_MISSING；owner change ref 才能 supersede；輸出衍生自單一來源不可手改 summary。

### REQ-AES-086
工具/技術/選型/工作流/開源覆蓋與防降級：AMBP/r11/TOOLCHAIN-COVERAGE.tsv 具名列 8 qualified tools、Native Codex、CKRS、QMD、Docling/parsers、Playwright、Spec Kit、Temporal/LangGraph、CEE；disposition 具名；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、CEE DESCRIPTIVE_ONLY、ruleset 不改；無 PLANNED/UNIMPLEMENTED/CANDIDATE_ACTIVE 現行詞樣。

### REQ-AES-087
AMBP r11 全量編制：sources 29 turns、92 REQ、105 DAG、153 AC；新增 REQ-073..092／T84..T105／AC-118..153；四 Blueprint、OpenSpec spec/design/proposal/tasks、GOAL/MASTER/README/CR-028/auth-r13/SBB decisions/full_scope spec 完整；以 Blueprint Compiler 0.5.0 契約（相容 0.4.0 runtime）編譯 6 成員 bundle，digest 與 lock 同步，歷史 r10/r9 不改。

### REQ-AES-088
版本 0.10.0／封裝同步：src/aes/__init__.py、pyproject、plugin-dist plugin manifests、core/profile/lock、plugin runtime/scripts、release/aes-0.10.0-plugin.zip 一致；DELIVERY-MANIFEST 全檔 SHA-256 verify；isolated install probe tree match 與 LKG v0.9.0 rollback。

### REQ-AES-089
r11 證據與全量回歸：evidence/r11 含 pytest-AES/PA/CKRS raw、loop-audit、toolchain probes/consumer receipts、capability decisions、full-scope raw/ledger/binding/FSAR review/acceptance-result、EDL D3/D4 red/after/report、secret scan 0、install probe、release receipt、self-check/loop-log；FSAR distinct-context review 實跑；loop audit STRUCTURAL_PASS_ONLY。

### REQ-AES-090
r11 升格／推送／readback：commit main、push、annotated tag v0.10.0、GitHub Release 與 assets、remote main/tag/CI readback；歷史 v0.5.0–v0.9.0 tags/ZIP bytes/evidence 不改寫；ruleset/required checks 不改；本地/遠端 claim ceiling 分開。

### REQ-AES-091
CNPGP D1–D5 通用防線：以領域無關 Oracle 鎖、typed evidence kind、shared batch per-case assertion、subject/build binding、NOT_RUN/HOLD scoped、lineage/supersession 回歸；不硬編遊戲門檻或音訊/GPU adapter；無真實環境的項目保持 scoped NOT_RUN，不冒稱實跑。

### REQ-AES-092
單一 Owner/Main/非阻斷邊界：Main 唯一 canonical writer、owner_count=1；作品授權/外部評測/J5 宿主簽章只列 nonblocking advisory；秘密只由記憶體 helper 使用不進 repo/log/argv/artifact；TEST_ENV_ONLY、host_authenticity_verified=false；無第四 plugin/runtime/scheduler。

### REQ-AES-093
FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。

### REQ-AES-094
FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。

### REQ-AES-095
Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。

### REQ-AES-096
Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。

### REQ-AES-097
單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。

### REQ-AES-098
動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。

### REQ-AES-099
SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。

### REQ-AES-100
JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。

### REQ-AES-101
TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。

### REQ-AES-102
EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。

### REQ-AES-103
文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。

### REQ-AES-104
AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。

### REQ-AES-105
Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。

### REQ-AES-106
版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。

### REQ-AES-107
版本與綁定真實性：v1.0.0/r13 必須建立 product、AMBP、4 個外掛、plugin-dist、ZIP bytes、commit/tree、toolchain 的單一版本矩陣；label、metadata、bytes、runtime 必須一致；AES doctor 必須檢查 live PA/CKRS 綁定，不得以 metadata cache 或舊 ZIP 冒充新版；CKRS 0.6.0/0.7.0、Compiler 0.5.0、FDE 0.4.0 的版本裁決須有 Owner CR 與實體證據，不一致即 BINDING_MISMATCH/HOLD；r12 的 277 passed/2 skipped 與 106 outcomes 只可作 lineage，不得冒充 v1 驗收。

### REQ-AES-108
薄控制面單一主權：最終 v1 保留一個 Native Codex 引擎、雙核心（CKRS/PA-ASES）、三個功能外掛（CKRS、Blueprint Compiler、FDE Stack）、單一 aes-joint profile family；不得新增第四外掛、第四 runtime、第二 planner/scheduler/daemon、第二 Goal/Plan ledger 或第二 canonical writer；Main 是唯一 merge/state/effect 授權者，所有子代理只讀或於互斥 write scope 工作。

### REQ-AES-109
Owner 原意重建（OIRP v1.0）：必須保存原始 Owner 對話與附件的逐條來源、角色（explicit/inferred/missing/conflict/rejected/delegation）、supersedes、sha256、定位；提供 Native Direct、Contract Projection、Delta Revision 三條增量路徑與五種編譯邏輯路徑；AI 建議、研究報告與討論中模型回答不得升格為 Owner 明示；來源缺失必須 HOLD，不得補寫。

### REQ-AES-110
研究就緒（RRR）與 CKRS v1.0：正式 AMBP 之前必須有獨立、同 subject/digest 的 RRR；研究 Task 必須走強制 CKRS/AIKD/Knowledge Search 宣告、O0–O8 自適應 DAG、來源階層與 EvidenceSpan、負面發現保留；10 卷 242 SRC 必須逐源有 evidence locator、語義 disposition、適用/拒絕理由；原始 AIKD ZIP/NRTV、45 REQ、32 漂移與 242 語義不得以機械索引假充 PASS；`LIMITED`/`INSUFFICIENT` 必須如實保留。

### REQ-AES-111
共享 SBB 設計與執行選型：一份 decision record 同時服務 Compiler 設計（PACK03/04）與 FDE Execute/TRC（tool realization），須有相同 decision_id、output_digest、reuse validity、freshness/expiry、選型階梯、candidate fit-gap/why-reject、owner/consumer；不得另造第二套 SBB registry；未授權不得安裝，熟悉工具不可靜默替換，候選工具需具名評估、授權、probe、實際 consumer receipt 與回滾。

### REQ-AES-112
AMBP 2.0 完整編譯：Blueprint Compiler 必須以 canonical OpenSpec 產出標準四 PACK、dag.tsv 與 discovery.json（bundle 六 payload、schema_version=1、scope_state=OPEN 才可施工）；支援 CREATE/COMPILE/REVISE、delta、RCA 重編、向後匯入、受影響案例/任務、domain profile 與通用核心；需求↔DAG↔驗收↔來源雙向 traceability 零孤兒；bundle digest/content_digest、member sha、revision/ref 驗證 fail-closed；本升級不得將現行 78 個工作包/130 REQ 等結構義務縮成摘要。

### REQ-AES-113
分層審查與准入（RRR→ABAR→FSAR）：RRR（研究）、ABAR（施工前藍圖 12 軸）與 FSAR（施工後全量）必須獨立角色、獨立收據、獨立 gate，不得互相冒充；Reviewer 必須 fresh context、read-only、不得自我修補、不得持有終態權；每個 review 必須綁定 subject/snapshot/plan/revision digest；過期審查、來源變更、scope 變更必須失效並重審；review 不得因作者摘要而省略全量原文檢查。

### REQ-AES-114
指揮官與 Native PLAN LANE：Command 收斂為 Thin Mission Contract Adapter，不常駐 Super-Agent；Native Codex Goal/Plan/subagent/worktree/resume 為唯一宿主；PLAN LANE 只產生提案與 JIT planning capability，不寫 canonical；任何 mission 同時間僅一個 ACTIVE Plan revision，需 CAS/expected_revision/base_digest；最多 3 個 active children，工作範圍/工作樹/時間重疊需檢查；不得以腳本假造 Native Plan 完成度。

### REQ-AES-115
Mission 終態唯一：只有 orchestrator.verify_accept(MISSION) 可在完整證據、信任註冊、同 digest binding 下寫入 Mission ACCEPTED；RoundGuard.finish(ACCEPTED) 不得成為第二條 Mission terminal 路徑，必須以 terminal/scope guard 或單一 writer 修補；missions、mission_states、effects、effect_attempts 等表必須一致/交易化；無 binding 或 scope 不符回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；須有正負 live regression。

### REQ-AES-116
Plan 變更與失效擴散：plan revision 必須實作 earliest-affected-stage closure 或經 CR 的明確全域 fail-closed 規則；tickets/grants/leases 與 reviewer_receipts/acceptance_bindings 必須持久化 invalidated/stale 狀態並同步；保留已 applied effect、回報 UNKNOWN；不得只靠讀取時 digest 不符；子任務與跨域 handoff 必須有影響清單與重跑證；未受影響成果保留其 lineage，不得假性重跑或掩蓋影響。

### REQ-AES-117
Execute、Grant/Lease/Effect 安全：所有 effect 前必須檢查 current plan revision、current subject/tree、task scope、lane lease、fence/expiry、grant allow；子代理不共享可寫狀態；worktree/child 隔離與實際 host 證據須取得或誠實標 LOCAL/LIMITED；effect_id 穩定，NOT_APPLIED 最多重試一次，UNKNOWN 必須先 reconcile 才可前進；crash-window 與 recovery 必須有正負例；不得用 caller-supplied authorized_by 或 fixture 冒充授權。

### REQ-AES-118
FDE Stack v1.0 RCA/Assure/Deliver：RCA Specialist 以證據主導 R0–R3 有界根因深度，保存反證與 UNKNOWN；Assure 須整合 Oracle Lock、九道硬閘、exact-set、fresh review，並修正 A1（尾隨非摘要行被接受）與 A2（合法 decorated pytest summary 被拒）及回歸測試；Deliver 必須真封裝、真入口安裝、啟用、remote readback、rollback/LKG、SHA256SUMS 與 release grant；無真安裝/回讀不得宣稱 delivered/released；RCA 與 Execute/Assure/Deliver 不得交叉越權。

### REQ-AES-119
JIT 七個共用能力：Context、Skill、Harness、Trajectory、Tool Realization、Verification、Evolution 必須有最小可執行介面與 per-task exact-set 路由；每項須考慮 trigger_basis、INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY、consumer、consumption_ref、digest；Skill 採漸進揭露；Context 投影來源、版本、ACL、相關需求/驗收、預算；Trajectory/Harness 不得取代 Native scheduler；Evolution 只可重用有版本、expiry、positive/negative replay、實際 consumer 的 verified prefab，不得一次成功即通用或無界自我改寫。

### REQ-AES-120
工具、技術、選型與防降級 registry：v1 必須把全部具名工具/技術/框架/方法/標準/開源項目納入單一 registry，逐項 disposition=ACTIVE_REQUIRED/JIT_ON_DEMAND/CANDIDATE_EVAL/REJECTED/NOT_APPLICABLE/SUPPORT_ONLY，並註明 consumer、required_by、probe/consumer receipt、授權、rollback、版本/sha；必要工具不得降級為 optional、不得以未驗證 alias/腳本/fixture 替換、不得預裝未用工具；最小既有工具鏈（OpenSpec 2.4.1、mise、REA 7.2.0、zizmor、Node 24.24.0、Python 3.11.9、pytest 9.1.1、Git）必保持 8/8 qualified+consumed 或有 CR 替代。

### REQ-AES-121
治理、變更與收斂：建立單一 CR namespace/crosswalk、Owner 決策、影響分析、ABAR/Grant 輸入，不得複製第二 SBB/Plan/需求 SSOT；GitHub ruleset/required check identity 不改；CEE 固定 DESCRIPTIVE_ONLY，不得新增相對優勢 gate；作品授權、外部獨立評測、J5/宿主簽章維持非阻斷可選；治理不得膨脹成常駐新角色/新 daemon，不得以治理重量壓過交付；所有例外須具名 CR、scope、到期或回滚。

### REQ-AES-122
Native 宿主、無人值守與自主閉環：Goal/Plan/TASKS、子代理、worktree、resume、sandbox、auto-review 必須能在無人值守下沿 DAG 前進，遇到 HOLD/RCA/修補/重跑自動路由，達最大 3 輪/同根因 2 策略即停；須有真實 host/model/provider/sandbox/child/time overlap raw 或明確 host_authenticity_verified=false/LOCAL/LIMITED 邊界；不得以 Python worker、ZIP hash、fixture 或 caller 自報代宿主證明；resume 不重置 rounds/策略/UNKNOWN，中斷可續跑。

### REQ-AES-123
三項工程收斂與 CEE：COST_LATENCY、BOUNDED_REPAIR、ARCHITECTURE_COMPLEXITY 必須各有可量測契約、分母、原始資料與缺值規則（缺測=null/NOT_MEASURED，不得填 0）；CEE 僅描述性比較，需配對同任務/模型/預算/held-out 與 blind judge 才可報告；不得以論文數字或歷史 r12 結果冒充 v1 實測；本輪不建立 relative-superiority release gate；bounded repair 須量測回合/策略/UNKNOWN 回收率，複雜度須量測 runtime/角色/契約/重複 SSOT。

### REQ-AES-124
全量不縮水施工閉環：v1.0.0 必須在單一 Mission 的施工 LOOP 內完整落地所有 R0-01..18、E01..E12、K01..K12、BC01..BC12、FDE-01..12、CORE-01..12 與本 AMBP 全部 REQ；可依動態 DAG 分施工階段/波次解鎖，但任何階段不得以 MVP、sample、P0-only、研究稿、已後補、NOT_RUN 或 optional 取代最終全量交付；最終狀態必須所有 active outcomes 被 exact oracle/FSAR/Mission E2E 覆蓋，否則 HOLD 並交付缺口清單，不得宣告完成。

### REQ-AES-125
版本血緣、相容與歷史不變：保留 r12 106 REQ/119 DAG/177 AC 全文與 92 inherited outcomes；v1 新增 REQ/DAG/AC 用 additive ID，記錄 base bundle digest、parent evidence、遷移/相容策略；不得重寫已發布 tags、release ZIP bytes、歷史 evidence、外部來源與 archived 套件；舊 reader 對六 payload/未知欄位/舊 revision 的相容與遷移須有正負測試；v1 發佈物件/版本/回溯須有 rollback/LKG。

### REQ-AES-126
證據、宣稱與可驗證性：每個 PASS 必須有 executable code、exact test node、raw 輸出、subject/digest、時間/工具/環境、失敗與重跑紀錄；本地證據一律 TEST_ENV_ONLY、host_authenticity_verified=false；FSAR 獨立性 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED；不得以文件數、pytest 綠燈、loop STRUCTURAL_PASS_ONLY、can_accept_mission=false 或摘要代替語義/宿主/質量證明；claim ceiling 與 CR_OPEN 必須隨每個交付物顯示。

### REQ-AES-127
秘密、權限與供應鏈安全：GitHub token 等憑證只能在記憶體使用，不得寫入 repo/log/argv/artifact；推送前 secret scan 必須 0 findings；最小權限、網路/資料邊界、依賴授權/SBOM/版本 pin、供應鏈異常拒絕與 rollback 須被測試；外部網路未授權時不得繞過，記錄 blocker 並安全重試；不得在 CI 改 ruleset 或以 read-only job 產生未授權副作用。

### REQ-AES-128
知識資產與上下文單一來源：AES-KB、Project Knowledge Workspace、Code Knowledge Graph、AI 教程抽取與 AIKD 必須遵循五層/single-source-of-truth、raw→structure→semantics→JIT 知識；知識項須有來源/版本/ACL/evidence span/retrieval route/consumer；Wiki/AIKD 不得取代 raw，不得假造 semantic pass；檢索路由與增量失效、負面發現、離線/在線失敗降級及存取控制須可驗證。

### REQ-AES-129
交付、封裝、安裝與遠端讀回：v1 交付必須建 delivery manifest、SHA256SUMS、版本化 plugin ZIP/GPT 包、完整 manifest 驗證、secret scan、CI/候選測試、Owner release grant；真入口 install/readback/rollback 與歷史 LKG 保留需有 raw；遠端交付以 GitHub commit/tag/Release/branch 的實測 readback 為準，repo/worktree 必須乾淨且不得覆蓋未授權遠端；執行目標 repo 的過程證據、產物與最終 AMBP 全數可追溯。

### REQ-AES-130
最終自檢與破壞性驗收：交付前必跑並留存 destructive-gap、來源反向、整合/升級回歸、飄移、需求覆蓋、工具/技術/選型/工作流/開源覆蓋與具名/防降級、可行性、單一 Owner、Native E2E 自主閉環、無人值守、內部衝突、阻斷/鏈路、治理過重審查；每項要有檢查器、正反案例、finding、severity、修補或明確 non-blocking 依據；0 blocking + fresh Reviewer ACCEPT + E2E ACCEPTED 才可交付；任何未解 P0 必須列阻斷與 HOLD，不得偽造完成。

## Acceptance cases

- `AC-AES-01` (REQ-AES-001): version 0.7.0/2026.12.21-r8/aes-joint；profile ckrs=0.6.0＋plugin tree 6ec12a4d、三輪、early stop、resume 不重置、lanes 3/2/4、require_single_lane_reason、claim_status 僅 native_plan_e2e/formal_release；doctor 唯讀且 profile+AMBP bundle ok
- `AC-AES-02` (REQ-AES-011): AMBP bundle 由 PA-ASES compile 產生；bundle.json 必需欄位、成員 SHA、bundle_digest/content_digest 全過 files_verified>=6；tamper/未申報/不安全路徑/缺成員拒絕
- `AC-AES-03` (REQ-AES-002): 本機工具清單 goal/spawn/send/wait/close 可用、無 plan → ok/AVAILABLE、plan_available=false、plan_mode=portable_execplan_fallback、host_authenticity_verified=false；有 plan 則 native_plan；缺必要群組 BLOCKED_HOST_CAPABILITY + missing
- `AC-AES-04` (REQ-AES-003): 合法 DAG deterministic topological order 與 independent_slices；cycle/unknown dep/duplicate/缺 lane/缺 scope/goal_id mismatch/bad plan_version 全拒；平行跨 lane write_scope 重疊 WRITE_SCOPE_OVERLAP；同 lane/有依賴序共享允許
- `AC-AES-05` (REQ-AES-005): round1/2 FAILED→READY；ACCEPTED 需 acceptance_digest/evidence_ref 且立即 terminal；round3 FAILED→EXHAUSTED；第4次 begin exit2 TERMINAL_STATE；rounds_used 保持 3；CLI flow 一致
- `AC-AES-06` (REQ-AES-005): UNKNOWN→BLOCKED_UNKNOWN 不得 reopen；stable 64-hex goal_key 必填、同 key 換 mission/binding → GOAL_KEY_CONFLICT；同 mission binding/deadline/max_rounds 不同 MISSION_BINDING_CHANGED；resume/init 不重置 rounds_used；逾期 SCOPE_EXPIRED；stale STALE_ROUND
- `AC-AES-07` (REQ-AES-006): 同 mission/root cause 接受 2 個 distinct strategies；重複冪等不增 count；第 3 個 distinct → STRATEGY_CAP exit2；不同 root cause 獨立
- `AC-AES-08` (REQ-AES-006): APPLIED 重複 begin/complete 重用不重送；UNKNOWN 未 reconcile begin → UNKNOWN_BLOCKS_RECONCILE；空白 evidence → EVIDENCE_REQUIRED；NOT_APPLIED 恰一次 retry，之後 RETRY_EXHAUSTED；STALE_ATTEMPT；非 UNKNOWN reconcile NOT_RECONCILABLE；effect 單列與 attempt_id 記錄
- `AC-AES-09` (REQ-AES-009): CEE 描述性比較：preregister/holdout/trial_cap/duplicate/provenance 驗證；完整配對輸出描述性 metrics；claim_scope 固定 DESCRIPTIVE_ONLY；不產生任何相對優勢主張或需求
- `AC-AES-10` (REQ-AES-004): 歷史 legacy CKRS 0.6.1 reader 僅供既有證據遷移稽核（AES_CKRS_BINDING_RECEIPT）；不是現行 active baseline、不得被 activation 接受；v0.5 現行 binding 見 AC-AES-28
- `AC-AES-11` (REQ-AES-007): CKRS full lanes 2–4（1 lane LANE_COUNT）；4 lanes 分波 [3,1]；lane scope 重疊 LANE_SCOPE_OVERLAP；canonical_writer=true 拒；重複 lane_id 拒；activation M1 必須 single_lane_reason
- `AC-AES-12` (REQ-AES-011): manifest build/verify roundtrip ok；tamper 偵測 hash/bytes mismatch、unlisted、missing；absolute/backslash/../: 進 unsafe_paths ok=false
- `AC-AES-13` (REQ-AES-010): src/aes 無 import pa_ases/ckrs（含 from）；原始碼無寫入 PA-ASES_Workspace/CKRS_Workspace 路徑；stdlib-only；CR-AES-001..018 存在、無虛構簽章
- `AC-AES-14` (REQ-AES-011): 全套 v0.5 pytest 全部通過、exit0、0 failed/0 error、named skip；raw stdout/stderr/exit 存 evidence/tests/pytest-v05.txt 與 pytest-v05-receipt.json
- `AC-AES-15` (REQ-AES-004, REQ-AES-008): E2E summary v0.5.0 ok=true：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2 成功＋未激活 begin 拒；round3 EXHAUSTED；CKRS v0.5 binding 被 activation --ckrs-full 接受；CEE synthetic DESCRIPTIVE_ONLY；CKRS v0.5 doctor VERIFIED_READBACK；AMBP r5 bundle verify
- `AC-AES-16` (REQ-AES-005, REQ-AES-011): 工程 LOOP log v0.5 iterations 1..N（N<=5）具名且含 execute/review/test/research/rca/repair/regression/acceptance；產品 L3 仍 ≤3、兩者分層；未完成列 partial/HOLD、不開第6次；v0.1/v0.2/v0.3 歷史 log 保留
- `AC-AES-17` (REQ-AES-012): push 前 secret scan 0 findings；repo 無 token/credential/私鑰內容；憑證僅本機 helper 程序記憶體、不 echo 至 argv/log/文件
- `AC-AES-18` (REQ-AES-011): shw097-team/AES remote main branch/commit/tree 與本地一致；CI 狀態按實情記錄，不冒充 required check；無網路或未 push 記 UNVERIFIED 不標 PASS
- `AC-AES-19` (REQ-AES-013): activation gate：M2 缺 Goal/Plan/LaneMatrix/Host receipt → ACTIVATION_REQUIRED；DRAFT plan、bad host、bare/legacy CKRS binding 拒；M2–M4 --ckrs-full 需 v0.5 binding；M1 需 single_lane_reason；單一 active activation 衝突拒
- `AC-AES-20` (REQ-AES-014): effect mission scope：所有 effect API/CLI 缺 mission_id 拒；跨 mission complete/unknown/reconcile/status → EFFECT_MISSION_MISMATCH；合法流程 APPLIED/UNKNOWN reconcile/一次重試不變
- `AC-AES-21` (REQ-AES-015): CEE 硬化：prereg digest tamper 拒；holdout 未 seal 前 record 拒、未 open 前 evaluate 拒；open/evaluate 重驗 hash；holdout tamper/缺失拒；lock 衝突 STUDY_BUSY；confidence!=1-alpha 拒；pair 空白正規化重複拒；負 cost/tokens/wall 拒；synthetic claim_scope=DESCRIPTIVE_ONLY
- `AC-AES-22` (REQ-AES-016): profile/scope/probe/lanes：profile 欄位竄改/缺欄 PROFILE_INVALID；scope 絕對/drive/UNC/.././別名重疊拒；probe substring 偽陽性拒、真 catalog 正測；multi-lane 缺/重複 worktree 或非法 base_commit 拒、同 base_commit 多 worktree 允許
- `AC-AES-23` (REQ-AES-016): manifest：exclude 相對路徑 roundtrip；out 在 run-dir 內自我排除；duplicate/total_bytes/file_count/sha 結構 tamper 偵測；symlink/reparse 不跟隨（不支援時 skip 具名）
- `AC-AES-24` (REQ-AES-016): bundle 必要成員、unique、role、安全路徑、digest、unexpected 拒；legacy ckrs_bridge 非物件 JSON/drive/traversal 拒（僅 legacy）；argparse 缺參數/未知命令/錯型別 → JSON BAD_ARGUMENTS exit2
- `AC-AES-25` (REQ-AES-013,REQ-AES-014,REQ-AES-015,REQ-AES-016): v0.5.0 E2E：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2；round3 EXHAUSTED；v0.5 binding／CKRS full；CEE synthetic DESCRIPTIVE_ONLY；AMBP r5 bundle；doctor live VERIFIED_READBACK
- `AC-AES-26` (REQ-AES-011): 最終 v0.5 交付：pytest raw、fresh review 0 P0/P1、secret scan 0、commit/push readback、clean clone 同 digest、DELIVERY-MANIFEST 驗證 PASS、工程 LOOP ≤5、可選待辦邊界保留
- `AC-AES-27` (REQ-AES-018): P-1：AES-PA-ASES tree 54b886d 與 AES-CKRS tree b48c570/plugin tree 6fbabda 相符；新 clone 無 origin；plugin identity/上游檔案未改；SHA inventory 完整
- `AC-AES-28` (REQ-AES-017,REQ-AES-019,REQ-AES-021): CKRS v0.6.0：profile 0.6.0＋tree 6ec12a4d；bind-ckrs 對 fresh run 成功、tamper/legacy artifact/unlisted/manifest-O6 拒；doctor --ckrs-root 只在 name/version/tree/runtime_dependency 全符才 VERIFIED_READBACK
- `AC-AES-29` (REQ-AES-020): GoalKey：同 goal_key 換 mission_id 被 GOAL_KEY_CONFLICT 拒；既有 mission 三輪狀態不可重置或擴張。
- `AC-AES-30` (REQ-AES-020): 缺 acceptance_digest/evidence_ref → ACCEPTANCE_EVIDENCE_REQUIRED 且保持 IN_FLIGHT；齊備才 ACCEPTED 且 round 記錄綁定
- `AC-AES-31` (REQ-AES-021): M2–M4 --ckrs-full 無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 缺 single_lane_reason → SINGLE_LANE_JUSTIFIED_REQUIRED；M1 非物件 lane → LANES_INVALID；合規 v0.5 binding 成功
- `AC-AES-32` (REQ-AES-022): 非 synthetic trial 缺 telemetry_verified/raw_ref/judge_provenance → EVIDENCE_UNVERIFIED、G0 false；型別錯 record_trial 拒；synthetic 僅 DESCRIPTIVE_ONLY、evidence_provenance_verified=false
- `AC-AES-33` (REQ-AES-023): sources 2026.12.21-r8（21 turns/48 REQ/51 DAG/77 AC）由 PA-ASES compile 產生 bundle/discovery，bundle/content digest 與 members 驗證 PASS；四 PACK 與 acceptance/OpenSpec 同步
- `AC-AES-34` (REQ-AES-019,REQ-AES-023): 全套 v0.5 pytest（含 legacy 相容修正＋新 v0.5 tests）全綠；真 CKRS v0.5 run binding、PA bundle verify、activation/round/effect/reconcile、doctor live、manifest 均實際執行
- `AC-AES-35` (REQ-AES-024): fresh reviewer 0 P0/P1；secret scan 0；build wheel/isolated install verify/LKG restore drill；push/remote readback/clean clone 同 digest；工程 LOOP ≤5；作品授權與可選待辦邊界保留
- `AC-AES-36` (REQ-AES-025): Owner 2026-12-20 撤回前版相對優勢需求：現行 AMBP requirements/acceptance、profile claim_status、CEE result、README/AGENTS/current docs 不再要求或產生該目標；profile 不得含退役 claim key；CEE claim_scope 固定 DESCRIPTIVE_ONLY；歷史 evidence 不改寫
- `AC-AES-37` (REQ-AES-026): AMBP r8 自足內嵌 P0 治理/狀態分離/副本版本升級/原始上游唯讀/可選待辦；R2-P0..R2-P8 全數實作並本地測試（TEST_ENV_ONLY）
- `AC-AES-38` (REQ-AES-027): AMBP bundle PACK02/03/04 與 OpenSpec 含 vNext 契約清單、SQLite migration tables、legacy feature flag 與 fail-closed 負測設計；無第四 runtime
- `AC-AES-39` (REQ-AES-028): AMBP 明定 Native Plan 是 Codex 原生能力、fixture 不得判無能力、strict 只 HOST_RAW_VERIFIED_LOCAL、COOPERATIVE 不進 strict、無 raw 才 LIMITED/BLOCKED
- `AC-AES-40` (REQ-AES-029): AMBP 明定 GoalBinding/TaskSpec/PlanRevision append-only/CAS/supersede/invalidation、每 mission 一 ACTIVE、唯一活計畫權威分層
- `AC-AES-41` (REQ-AES-030): AMBP 明定 AES 唯一 execution/lease 權威、ExecutionGrant/GrantVerificationReceipt/verify-grant 每次 freshness、PA subordinate checkpoint、crash UNKNOWN、strict single-lane justification
- `AC-AES-42` (REQ-AES-031): AMBP 明定 DispatchTicket/HostEventEnvelope/Verification/DelegationReceipt/LaneLease、真 native 並行門檻與拒絕 threads/sequential/共享 scope/偽造 raw
- `AC-AES-43` (REQ-AES-032): AMBP 明定 bounded L3、EffectAttempt 公式、AcceptanceReceipt 欄位、UNKNOWN/NOT_APPLIED 規則、telemetry UNKNOWN/null、no-progress 與故障注入
- `AC-AES-44` (REQ-AES-033): AMBP 明定 CKRS v0.5 ResearchRequest/Handoff digest 清單、task input_digest 綁定、0.6.x 拒、read-only candidate handoff、結構≠語義品質
- `AC-AES-45` (REQ-AES-034): AMBP 明定 PA assure/deliver/install/rollback 收據鏈、統一 manifest、fresh ReviewerReceipt 新 context/唯讀/不修補、完整 E2E 最低門檻
- `AC-AES-46` (REQ-AES-035): AMBP 明定 Owner promotion 邊界、enforcement matrix、claim ceiling、CEE DESCRIPTIVE_ONLY、作品授權與外部簽章為可選待辦、退役 claim 不得恢復
- `AC-AES-47` (REQ-AES-036): AMBP 明定 R2-P8 全部 runtime 已實作並通過 targeted／full test；不新增第四 plugin/runtime/scheduler；CI candidate 非 required；DoR 與防降級清單完整
- `AC-AES-48` (REQ-AES-026): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P0 baseline inventory/tag 未移動、原始上游 zero diff、candidate branch/version 命名與 evidence 可讀回；需 exact test node＋pytest raw；非 host E2E
- `AC-AES-49` (REQ-AES-027): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P1 vNext schemas/migration additive tables 建立與 legacy regression 通過、negative fixtures fail-closed；pytest raw 見 evidence/tests/pytest-v06.txt
- `AC-AES-50` (REQ-AES-028): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 host_adapter 對 pinned AES_HOST_RAW_ROOT 下本機合成 raw export fixture 驗 parser/NativeBindingReceipt 正負例；caller 自填或 root 外只 cooperative；非真實 Codex host raw／host attestation
- `AC-AES-51` (REQ-AES-029): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 PlanRevision revision1→2 CAS 成功、舊版拒、受影響 task/下游 invalidated、多 ACTIVE 拒；本機 pytest
- `AC-AES-52` (REQ-AES-030): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P3 以本機 CLI/PA candidate 測試 activate→grant→verify-grant ALLOW 與 deny/過期撤銷/錯 scope 零效果；崩潰 UNKNOWN 不重送；非 host 正式 E2E
- `AC-AES-53` (REQ-AES-031): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P4 以授權 temp git repo 真 worktree/scope 檢查與 HostEvent/DelegationReceipt 結構測試；child IDs/timestamps 為測試 fixture，非真實 native subagent 證據；sequential/threads 拒
- `AC-AES-54` (REQ-AES-032): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P5 effect/recovery 故障注入：第4輪/alias/UNKNOWN/二次 retry/tamper/AcceptanceReceipt 缺件；telemetry 缺=UNKNOWN/null、no-progress 停、early stop；本機 pytest
- `AC-AES-55` (REQ-AES-033): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P6 以本地 CKRS v0.5 run/fixture 測 handoff digest、task input_digest 引用、0.6.x 拒；結構 binding，不宣語義品質或新 host 研究
- `AC-AES-56` (REQ-AES-034): RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P7 以 fixture PA assure/install receipts 與 unified manifest 結構測試 digest/tamper/self-review 拒；非實際 PA 交付鏈或正式 deliver 證據
- `AC-AES-57` (REQ-AES-035): RUNTIME：Owner 明示 promotion guard；native direct 不標 strict；receipt 邊界與退役 claim 檢查 fail-closed；不改既有 tag/plugin identity
- `AC-AES-58` (REQ-AES-036): RUNTIME：R2-P8 全量 runtime 已實作並通過；不新增第四 plugin/runtime/scheduler；CI 僅 candidate 非 required；作品授權、外部評測、J5／宿主簽章列可選待辦不阻斷
- `AC-AES-59` (REQ-AES-037): DOC CONTRACT_TESTED：AMBP r8 主用＋可執行施工定案；sources 21 turns/48 REQ/51 DAG/77 AC 一致；CR-AES-025 與 Owner authorization r10 存在；R2-P8 IMPLEMENTED_LOCAL_TESTED 且所有 P8 runtime AC PASS_TESTED
- `AC-AES-60` (REQ-AES-038): RUNTIME PASS_TESTED：同 DB plan import-native→round init→orchestrate activate→round begin→grant/result→effect→finish 全綠；goal binding adoption、binding_json NULL 具名處理、activation 單一權威
- `AC-AES-61` (REQ-AES-039): RUNTIME PASS_TESTED：OIRP compiler role strict projection＋runtime；role missing 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI
- `AC-AES-62` (REQ-AES-040): RUNTIME PASS_TESTED：AIKD executable runtime；DOC-00/EEE/12-slot/body+NRTV、non-AIKD corpus、未達門檻 PARTIAL_PREVIEW、達門檻 replacement 契約
- `AC-AES-63` (REQ-AES-041): RUNTIME PASS_TESTED：CEE DESCRIPTIVE_ONLY 與退役 claim 拒；evidence-verify semantic/independence/triggered challenge 加嚴並有正負測
- `AC-AES-64` (REQ-AES-042): RUNTIME PASS_TESTED：SBB Named→Selected→Qualified→Active 狀態機；per-tool pin/license/smoke/exit/grant；不自動安裝；SBB-DECISIONS 輸出
- `AC-AES-65` (REQ-AES-043): RUNTIME PASS_TESTED：PA fde-rca＋rca_investigator.toml；R0–R3／八責任與 minimal fix handoff；CKRS C08 可重放材料；oracle digest 不變
- `AC-AES-66` (REQ-AES-044): RUNTIME PASS_TESTED：strict gate trusted root/DB/ACL/fencing；每 phase verify-grant；paases_evidence trusted expected IDs＋explicit raw root；缺件負測全拒
- `AC-AES-67` (REQ-AES-045): RUNTIME PASS_TESTED：CKRS 兩紅修復；strict_guard 接入 exporter；exact ledger rows/path/manifest/extension、duplicate JSON 拒；request/brief/scope/plan/task binding；tree pin 對帳
- `AC-AES-68` (REQ-AES-046): RUNTIME PASS_TESTED：host raw export→AES_HOST_RAW_ROOT、真實本機 process/git probe、M2–M4 gating；worktree/local host receipts；hash-pinned CI candidate；規則分離
- `AC-AES-69` (REQ-AES-037,REQ-AES-047): DOC CONTRACT_TESTED：plugin-dist/aes/runtime 與 repo 同步 r8；aes doctor 與 manifest verify 通過；secret scan 0
- `AC-AES-70` (REQ-AES-047): DOC CONTRACT_TESTED：工具鏈／技術／選型／工作流／開源項目具名覆蓋矩陣存在於 AMBP r8，含 R2-P8 runtime 與可選待辦分欄
- `AC-AES-71` (REQ-AES-037): DOC CONTRACT_TESTED：三藍圖追溯矩陣（I00–I11／P0–P9／C00–C10、T-G／TT／T、CR-G／CR）存在於 AMBP r8 與 evidence/r8
- `AC-AES-72` (REQ-AES-046): RUNTIME PASS_TESTED：T-G28 七類整合 dogfood（greenfield/brownfield/skill/doc/bug/corpus/resume）≤3 rounds／2 strategies、fresh reviewer、raw artifacts
- `AC-AES-73` (REQ-AES-041): DOC CONTRACT_TESTED：撤回相對優勢比較與 DESCRIPTIVE_ONLY 文件紀律；現行文件不含退役 claim 或優勢門檻字樣
- `AC-AES-74` (REQ-AES-044): RUNTIME PASS_TESTED：paases_bridge 版本化 exact-member profile；cache/.DS_Store/未知/重複/symlink 拒；paases_evidence strict trusted expected/raw 必拒缺件
- `AC-AES-75` (REQ-AES-045): RUNTIME PASS_TESTED：tree pin 對帳（v0.5.0 6fbabda baseline、0972acb candidate、remote b5a4a6a 紀錄、v0.5.2 1ba016ff、v0.6.0 6ec12a4d current）；aes doctor --ckrs-root 對正式 pin 回 ok=true
- `AC-AES-76` (REQ-AES-037): DOC CONTRACT_TESTED：破壞性缺漏／來源反向／整合回歸／飄移／需求覆蓋／工具覆蓋／防降級／可行性／治理過重 自檢報告與 evidence/r8 存在
- `AC-AES-77` (REQ-AES-048): RUNTIME PASS_TESTED：R2-P8 全量 runtime 實作、三 repo 全量回歸、dogfood、fresh review、manifest/secret scan、版本化 install/readback 與 GitHub push
- `AC-AES-78` (REQ-AES-049): RUNTIME PASS_TESTED：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、capability_routing/tool_realization 契約；load_profile 拒竄改
- `AC-AES-79` (REQ-AES-049): RUNTIME PASS_TESTED：governance_route optional→ADVISORY_NONBLOCKING 不阻斷；安全/秘密/未授權公開發布/不可逆/越權→BLOCK_AFFECTED_SCOPE；內部缺陷 REPAIR_INTERNAL；宿主缺失 DEGRADE_SCOPED_LIMITED
- `AC-AES-80` (REQ-AES-050): RUNTIME PASS_TESTED：closure.project_universe 全 60 REQ/69 DAG/97 AC exact-set；r8 baseline VERIFIED_SAME_OUTCOME；r9 cohort 必具 task+case；孤兒/cycle/降級 fail-closed
- `AC-AES-81` (REQ-AES-051): RUNTIME PASS_TESTED：aes closure project/verify CLI；ledger PASS→STRUCTURAL_PASS_ONLY；stale subject/unmet dep/缺 raw ref/unexpected case→FAIL_CLOSED
- `AC-AES-82` (REQ-AES-052): RUNTIME PASS_TESTED：TRC obligation 15 欄位與 7 policy enum；deadline 為 consumer DAG 硬依賴邊；consumer 不存在/非依賴邊被拒
- `AC-AES-83` (REQ-AES-053): RUNTIME PASS_TESTED：tool realization verify 拒 UNRESOLVED/latest/mismatch pin、未 QUALIFIED/ACTIVE、缺 probe/auth/readback/install ref、consumer 未 consumed；合法 ACTIVE+consumed 通過
- `AC-AES-84` (REQ-AES-054): RUNTIME PASS_TESTED：capability registry 14 具名能力；四狀態決策全覆蓋通過；未考慮能力為 defect
- `AC-AES-85` (REQ-AES-054): RUNTIME PASS_TESTED：triggered+authorized 未 INVOKED→ROUTING_VIOLATION；INVOKED 缺 consumer→ORPHAN_OUTPUT；SKIPPED_BY_POLICY 未 trigger→拒；重複決策拒
- `AC-AES-86` (REQ-AES-055): RUNTIME PASS_TESTED：EDL Tier B 真缺陷 before red→修補→after green、same oracle digest→IMPROVED；version/ambp_revision 動態等於現行套件而非硬編
- `AC-AES-87` (REQ-AES-055): RUNTIME PASS_TESTED：EDL --no-fix 重跑仍失敗→REJECTED exit1；tokens/cost 缺值 NOT_MEASURED；不冒充 IMPROVED
- `AC-AES-88` (REQ-AES-056): RUNTIME PASS_TESTED：workflows pin CKRS sibling commit、--require-hashes、doctor --ckrs-root、verify-manifest；conftest root harness＋probe fixture；不改 ruleset/required check identity
- `AC-AES-89` (REQ-AES-056): RUNTIME PASS_TESTED：missing codex 負測仍 BLOCKED_HOST_CAPABILITY；contract probe fixture 不得產生 host_authenticity_verified=true；AES_CKRS_TEST_ROOT 可解析 clean-clone sibling
- `AC-AES-90` (REQ-AES-057): RUNTIME PASS_TESTED：closure_preflight 合法 frozen contract+ledger→STRUCTURAL_PASS_ONLY exit0（含 native pin/element 齊備）
- `AC-AES-91` (REQ-AES-057): RUNTIME PASS_TESTED：closure_preflight missing install/stale subject/unmet dependency/wrong case 四負測→FAIL_CLOSED exit1
- `AC-AES-92` (REQ-AES-058): RUNTIME PASS_TESTED：Owner summary 缺值＝NOT_MEASURED、derived 比率 null、不補 0；齊備值輸出色算比率
- `AC-AES-93` (REQ-AES-059): DOC CONTRACT_TESTED：TOOLCHAIN-COVERAGE.tsv 具名列出 Native/OpenSpec/mise/REA/zizmor/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph 等 disposition；無第四 runtime；CEE DESCRIPTIVE_ONLY；未恢復退役 claim
- `AC-AES-94` (REQ-AES-060): RUNTIME PASS_TESTED：AMBP r9 sources/blueprint/OpenSpec/acceptance/bundle 一致（27 turns/60 REQ/69 DAG/97 AC）；PA compile 四 PACK＋bundle validate 通過
- `AC-AES-95` (REQ-AES-060): RUNTIME PASS_TESTED：CR-AES-026＋Owner authorization r11＋GOAL/MASTER/README/r9 自檢存在；docs 與 acceptance 一致無 PLANNED
- `AC-AES-96` (REQ-AES-060): RUNTIME PASS_TESTED：plugin-dist runtime/version 0.8.0 同步、lock/profile/bundle digest 一致、release/aes-0.8.0-plugin.zip 存在且成員同源
- `AC-AES-97` (REQ-AES-060): RUNTIME PASS_TESTED：evidence/r9 自檢/回歸/EDL/dogfood/closure/release receipt 存在；歷史 r8 evidence 與舊 tag/ZIP bytes 保留不改寫
- `AC-AES-98` (REQ-AES-061): RUNTIME PASS_TESTED：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、Node 24.24.0、zizmor 1.33.1 真實 probe 相符、MIT 授權、rollback 記錄
- `AC-AES-99` (REQ-AES-061): RUNTIME PASS_TESTED：core/toolchains/r10-toolchain.json 8 工具全部 state=ACTIVE、executable_sha256/output_sha256 存在、evaluate_realization 全部 ok
- `AC-AES-100` (REQ-AES-062): RUNTIME PASS_TESTED：execute_qualification_command 真實執行 python/mise 等命令；missing command → EXECUTABLE_NOT_FOUND；非零 exit fail-closed
- `AC-AES-101` (REQ-AES-062): RUNTIME PASS_TESTED：build_qualification_receipt 版本不符 → TOOL_VERSION_MISMATCH；命令失敗 → TOOL_QUALIFICATION_FAILED；版本相符 → ACTIVE receipt
- `AC-AES-102` (REQ-AES-063): RUNTIME PASS_TESTED：D1 closure evaluate_ledger 拒 wrong plan_revision（LEDGER_PLAN_REVISION_MISMATCH）與 missing/wrong contract_digest；正確 ledger 通過
- `AC-AES-103` (REQ-AES-064): RUNTIME PASS_TESTED：D2 `aes tools project --dag AMBP/sources.json` 成功解析 canonical dag list 與逗號/分號 depends_on；obligations 正確輸出
- `AC-AES-104` (REQ-AES-065): RUNTIME PASS_TESTED：aes loop audit 對 r10 實物回 ok=true/STRUCTURAL_PASS_ONLY；checks dop/rcc/trc/jit/edl 全 ok；status 摘要 owner_decision_required=[]
- `AC-AES-105` (REQ-AES-065): RUNTIME PASS_TESTED：loop audit fail-closed：缺 toolchain/EDL/decisions 或篡改 version/state/plan_revision → FAIL_CLOSED exit 1
- `AC-AES-106` (REQ-AES-066): RUNTIME PASS_TESTED：capability-routing-decisions.json 覆蓋全部 14 能力；INVOKED 均具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 具理由
- `AC-AES-107` (REQ-AES-066): RUNTIME PASS_TESTED：routing violation 偵測（triggered+authorized 未調用、INVOKED 缺 consumer、未考慮能力、重複）
- `AC-AES-108` (REQ-AES-067): RUNTIME PASS_TESTED：edl-r10-report.json status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、baseline 98adb7e、red/after raw 存在
- `AC-AES-109` (REQ-AES-067): RUNTIME PASS_TESTED：EDL 報告 version/ambp_revision 動態等於現行套件；tokens/cost 缺值 NOT_MEASURED；腳本無硬編版本
- `AC-AES-110` (REQ-AES-068): RUNTIME PASS_TESTED：DOP purpose/nonblocking 有效；governance_route optional→ADVISORY；loop status 無 owner decision；acceptance 全 PASS/DOC 無阻斷狀態
- `AC-AES-111` (REQ-AES-068): RUNTIME PASS_TESTED：r10 現行文件（GOAL/MASTER/README/blueprints/r10 目錄/top-level README/AGENTS/RELEASE）不含候選/未實作/阻斷詞樣；CEE DESCRIPTIVE_ONLY
- `AC-AES-112` (REQ-AES-069): DOC CONTRACT_TESTED：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 具名列出所有工具/技術/選型/工作流/開源方法與 disposition；FOURTH_RUNTIME=0、RUNTIME_GAP=0
- `AC-AES-113` (REQ-AES-069): RUNTIME PASS_TESTED：無第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；退役相對優勢 claim 不恢復；ruleset 不改
- `AC-AES-114` (REQ-AES-070): RUNTIME PASS_TESTED：sources r10 28 turns/72 REQ/83 DAG/117 AC；bundle compile+verify 6 members；OpenSpec 四 Blueprint 一致
- `AC-AES-115` (REQ-AES-070): RUNTIME PASS_TESTED：CR-AES-027、Owner authorization r12、GOAL/MASTER/README、AMBP/r10 self-check/traceability/drift/gap-tests 存在且一致
- `AC-AES-116` (REQ-AES-071): RUNTIME PASS_TESTED：plugin-dist runtime/version 0.9.0 同步、lock/profile/bundle digest 一致、release/aes-0.9.0-plugin.zip 同源；evidence/r10 全套存在
- `AC-AES-117` (REQ-AES-072): RUNTIME PASS_TESTED：CI workflows 保留 pinned CKRS sibling/hash lock/manifest-before-deps；歷史 r9 evidence 與 v0.8.0 zip bytes 保留不改寫
- `AC-AES-118` (REQ-AES-073): RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_contract_generic_ids_and_lineage
- `AC-AES-119` (REQ-AES-073): RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_preservation_blocks_removal_and_optional
- `AC-AES-120` (REQ-AES-074): RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_blocks_downgrade
- `AC-AES-121` (REQ-AES-074): RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_opaque_domain_preserved
- `AC-AES-122` (REQ-AES-075): RUNTIME PASS_TESTED（REQ-AES-075）：test_task_phase_acceptance_does_not_close_mission
- `AC-AES-123` (REQ-AES-075): RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_rejects_partial_exact_cases
- `AC-AES-124` (REQ-AES-075): RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_accepts_verified_full_scope_and_idempotent
- `AC-AES-125` (REQ-AES-075): RUNTIME PASS_TESTED（REQ-AES-075）：test_acceptance_revision_cas_conflict
- `AC-AES-126` (REQ-AES-076): RUNTIME PASS_TESTED（REQ-AES-076）：test_execution_evidence_provenance_fail_closed
- `AC-AES-127` (REQ-AES-076): RUNTIME PASS_TESTED（REQ-AES-076）：test_structural_ledger_cannot_authorize_mission
- `AC-AES-128` (REQ-AES-076): RUNTIME PASS_TESTED（REQ-AES-076）：test_fsar_review_binding_and_self_review_rejected
- `AC-AES-129` (REQ-AES-077): RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_strict_missing_refs_and_kind_mismatch
- `AC-AES-130` (REQ-AES-077): RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_trigger_derived_and_mismatch_rejected
- `AC-AES-131` (REQ-AES-077): RUNTIME PASS_TESTED（REQ-AES-077）：test_trc_rejects_self_consumption_and_requires_downstream
- `AC-AES-132` (REQ-AES-077): RUNTIME PASS_TESTED（REQ-AES-077）：test_r11_toolchain_real_registry_and_consumption
- `AC-AES-133` (REQ-AES-078): RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_decision_record_and_compiler_consumption
- `AC-AES-134` (REQ-AES-078): RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_trigger_derivation_and_no_illegal_install
- `AC-AES-135` (REQ-AES-079): RUNTIME PASS_TESTED（REQ-AES-079）：test_remaining_outcomes_drive_next_ready_tasks
- `AC-AES-136` (REQ-AES-079): RUNTIME PASS_TESTED（REQ-AES-079）：test_phase_acceptance_keeps_remaining_and_no_reset
- `AC-AES-137` (REQ-AES-080): RUNTIME PASS_TESTED（REQ-AES-080）：test_loop_audit_is_structural_only
- `AC-AES-138` (REQ-AES-081): RUNTIME PASS_TESTED（REQ-AES-081）：test_edl_r11_report_same_oracle_and_dynamic_version
- `AC-AES-139` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_oracle_and_prototype_scope
- `AC-AES-140` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_execution_provenance_and_assertions
- `AC-AES-141` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_reviewer_binding_and_stale_review
- `AC-AES-142` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_semantic_kinds_and_not_run
- `AC-AES-143` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_current_truth_and_scope_coverage
- `AC-AES-144` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_partial_structural_phase_and_jit
- `AC-AES-145` (REQ-AES-082): RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_positive_full_scope_and_regression
- `AC-AES-146` (REQ-AES-083): RUNTIME PASS_TESTED（REQ-AES-083）：test_fsar_role_and_r11_scope_evidence_exists
- `AC-AES-147` (REQ-AES-085): RUNTIME PASS_TESTED（REQ-AES-085）：test_lineage_cr_auth_and_current_truth
- `AC-AES-148` (REQ-AES-086): RUNTIME PASS_TESTED（REQ-AES-086）：test_tool_coverage_matrix_and_anti_downgrade
- `AC-AES-149` (REQ-AES-087): RUNTIME PASS_TESTED（REQ-AES-087）：test_ambp_r11_sources_bundle_and_blueprints
- `AC-AES-150` (REQ-AES-088): RUNTIME PASS_TESTED（REQ-AES-088）：test_release_version_profile_lock_and_manifest
- `AC-AES-151` (REQ-AES-089): RUNTIME PASS_TESTED（REQ-AES-089）：test_r11_evidence_secret_scan_and_historical_preservation
- `AC-AES-152` (REQ-AES-090): RUNTIME PASS_TESTED（REQ-AES-090）：test_ci_workflow_and_readback_contract
- `AC-AES-153` (REQ-AES-092): RUNTIME PASS_TESTED（REQ-AES-092）：test_single_owner_nonblocking_boundaries
- `AC-AES-154` (REQ-AES-084): RUNTIME PASS_TESTED（REQ-AES-084）：test_fsar_finding_to_repair_validation
- `AC-AES-155` (REQ-AES-091): RUNTIME PASS_TESTED（REQ-AES-091）：test_dogfood_current_truth_and_scope_coverage
- `AC-AES-156` (REQ-AES-093): RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope
- `AC-AES-157` (REQ-AES-093): RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope
- `AC-AES-158` (REQ-AES-094): RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-159` (REQ-AES-095): RUNTIME PASS_TESTED（REQ-AES-095）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-160` (REQ-AES-094): RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_change_requires_real_cr_file
- `AC-AES-161` (REQ-AES-096): RUNTIME PASS_TESTED（REQ-AES-096）：test_r12_unregistered_mission_bundle_rejected
- `AC-AES-162` (REQ-AES-097): RUNTIME PASS_TESTED（REQ-AES-097）：test_r12_round_guard_requires_binding_in_integrated_db
- `AC-AES-163` (REQ-AES-098): RUNTIME PASS_TESTED（REQ-AES-098）：test_r12_revise_plan_revokes_stale_execution
- `AC-AES-164` (REQ-AES-099): RUNTIME PASS_TESTED（REQ-AES-099）：test_r12_sbb_decision_digest_and_candidate_fitgap
- `AC-AES-165` (REQ-AES-100): RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict
- `AC-AES-166` (REQ-AES-100): RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict
- `AC-AES-167` (REQ-AES-101): RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_trc_strict_receipt_fields
- `AC-AES-168` (REQ-AES-101): RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_loop_audit_registry_errors_fail
- `AC-AES-169` (REQ-AES-102): RUNTIME PASS_TESTED（REQ-AES-102）：test_r12_edl_report_paired_manifest
- `AC-AES-170` (REQ-AES-103): RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-171` (REQ-AES-104): RUNTIME PASS_TESTED（REQ-AES-104）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-172` (REQ-AES-105): LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_registered_full_scope_acceptance_e2e；交付 full-scope acceptance 結果於 FSAR ACCEPT 後 finalize 寫入 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json
- `AC-AES-173` (REQ-AES-105): LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_mission_e2e_tampered_bundle_replay_rejected；交付 Mission E2E 結果於 FSAR ACCEPT 後 finalize 寫入 evidence/r12/full-scope/mission-acceptance-e2e.json
- `AC-AES-174` (REQ-AES-106): RUNTIME PASS_TESTED（REQ-AES-106）：test_r12_release_package_manifest_binding
- `AC-AES-175` (REQ-AES-106): LOCAL_MECHANISM_TESTED（REQ-AES-106）：test_r12_release_version_manifest_evidence_and_history；遠端交付 readback 於交付後寫入 evidence/r12/remote-readback.json
- `AC-AES-176` (REQ-AES-094): RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-177` (REQ-AES-103): RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-178` (REQ-AES-107): REQ-AES-107 positive: 版本矩陣/live binding：AES doctor 對 product、AMBP、CKRS、Compiler、FDE、ZIP sha、commit/tree 回一致；不一致回 BINDING_MISMATCH。
- `AC-AES-179` (REQ-AES-107): REQ-AES-107 negative: label 0.5.0 而 ZIP bytes 0.4.0、CKRS pin 0.6.0 vs mounted 0.7.0，或 metadata cache 冒充 runtime → BINDING_MISMATCH/HOLD。
- `AC-AES-180` (REQ-AES-108): REQ-AES-108 positive: 單一 Native Codex 引擎 + 雙核心 + 三功能外掛；active plan/goal 唯一；無第四 runtime/planner/scheduler/daemon。
- `AC-AES-181` (REQ-AES-108): REQ-AES-108 negative: 新增第四 runtime/第二 planner/scheduler/second canonical writer 或第二 Goal/Plan ledger → FAIL_CLOSED/REJECTED。
- `AC-AES-182` (REQ-AES-109): REQ-AES-109 positive: OIRP 逐條保存 Owner turns/attachments、role、supersedes、sha256；Native Direct/Contract Projection/Delta Revision 與五路徑可用。
- `AC-AES-183` (REQ-AES-109): REQ-AES-109 negative: 模型建議/研究報告升格 Owner 明示、缺來源仍生成、無 sha 或 role 缺失 → HOLD/MISSING_MEMBER。
- `AC-AES-184` (REQ-AES-110): REQ-AES-110 positive: RRR 同 subject/digest；CKRS O0–O8/EvidenceSpan/負面發現保留；242 SRC 有逐源 evidence locator/disposition 或明列 OPEN。
- `AC-AES-185` (REQ-AES-110): REQ-AES-110 negative: 以 242/242 機械索引或 45/45 REQ 標題宣稱語義 PASS、缺 RRR 或 source span 仍入 AMBP → HOLD。
- `AC-AES-186` (REQ-AES-111): REQ-AES-111 positive: 同一 SBB decision_id/output_digest 同時被 PACK03/04 與 FDE TRC 消費；candidate fit-gap/why-reject/expiry/rollback 完整。
- `AC-AES-187` (REQ-AES-111): REQ-AES-111 negative: 第二套 SBB registry、同概念兩份不同 digest/選型、未授權安裝或無 consumer receipt → FAIL_CLOSED。
- `AC-AES-188` (REQ-AES-112): REQ-AES-112 positive: Blueprint Compiler 由 canonical sources 產生四 PACK+dag.tsv+discovery.json 六 payload；schema_version=1/scope OPEN/digest/member sha 自洽；CREATE/REVISE/Delta/RCA 重編可驗。
- `AC-AES-189` (REQ-AES-112): REQ-AES-112 negative: 缺 member/多 member/member sha 篡改/digest 不符/scope HOLD/orphan trace/第二 DAG → 拒收。
- `AC-AES-190` (REQ-AES-113): REQ-AES-113 positive: RRR/ABAR/FSAR 各有獨立 profile、receipt、gate、subject/digest；fresh、read-only、無修補/terminal 權。
- `AC-AES-191` (REQ-AES-113): REQ-AES-113 negative: 以 FSAR 借用 RRR/ABAR、過期/他 subject review、作者自審、reviewer 修補或寫 terminal → REJECT。
- `AC-AES-192` (REQ-AES-114): REQ-AES-114 positive: Thin Commander/PLAN LANE 只提案；Native Goal/Plan/subagent/worktree/resume 為唯一宿主；CAS 單一 ACTIVE plan；active children ≤3 與 scope 重疊檢查。
- `AC-AES-193` (REQ-AES-114): REQ-AES-114 negative: 常駐 Super-Agent/第二 planner、未 CAS 更新 plan、active children >3、write scope 重疊仍 dispatch → 拒。
- `AC-AES-194` (REQ-AES-115): REQ-AES-115 positive: 唯一 Mission terminal = orchestrator.verify_accept(MISSION)；缺 binding/scope 回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；missions/state/effects/attempts 交易一致。
- `AC-AES-195` (REQ-AES-115): REQ-AES-115 negative: RoundGuard.finish(ACCEPTED) 繞過 orchestrator、雙表不一致、無 binding 寫 ACCEPTED、重複 terminal → 拒且零副作用。
- `AC-AES-196` (REQ-AES-116): REQ-AES-116 positive: plan revision CAS 失效傳播：affected closure 或明文全域 fail-closed；tickets/grants/leases/reviews/acceptance 持久 stale；保留 applied effect 與 UNKNOWN reconcile。
- `AC-AES-197` (REQ-AES-116): REQ-AES-116 negative: 變更後舊 review/acceptance 仍被重用、UNKNOWN 未 reconcile 即重送、只改讀取時 digest 不持久失效 → FAIL_CLOSED。
- `AC-AES-198` (REQ-AES-117): REQ-AES-117 positive: effect 前驗 current plan/subject/scope/lease/fence/grant；effect_id 穩定；NOT_APPLIED 恰一次重試；UNKNOWN 先 reconcile；worktree/child 隔離或誠實 LIMITED。
- `AC-AES-199` (REQ-AES-117): REQ-AES-117 negative: 缺 mission_id/grant、過期/錯 scope、caller-supplied authorized_by 冒充、盲重送 UNKNOWN 或 crash-window 漏帳 → 拒。
- `AC-AES-200` (REQ-AES-118): REQ-AES-118 positive: FDE RCA R0–R3 有反證/UNKNOWN；Assure Oracle Lock/九閘/exact case-outcome；A1/A2 parser 正反測；Deliver 真封裝/install/readback/LKG/rollback/SHA256SUMS。
- `AC-AES-201` (REQ-AES-118): REQ-AES-118 negative: pytest A1 接受尾隨非摘要、A2 拒 decorated summary、無真安裝宣稱 delivered/released、RCA 越權或 partial checks 宣稱 complete → FAIL_CLOSED。
- `AC-AES-202` (REQ-AES-119): REQ-AES-119 positive: JIT 七能力 per-task exact-set：trigger_basis/INVOKED|NOT_TRIGGERED|BLOCKED|SKIPPED_BY_POLICY/consumer/consumption_ref/digest；skill 漸進揭露；prefab version/expiry/正反 replay/consumer。
- `AC-AES-203` (REQ-AES-119): REQ-AES-119 negative: 常駐全開工具、缺 consumer/digest、以 JIT 取代 Native scheduler、一次成功即通用或無界 Evolution → REJECT。
- `AC-AES-204` (REQ-AES-120): REQ-AES-120 positive: 單一 registry 逐項 named/disposition/consumer/required_by/probe/consumer receipt/授權/rollback/version/sha；8 mandatory ACTIVE_REQUIRED；r10/r12 具名 union 全覆蓋；alias disposition 無衝突。
- `AC-AES-205` (REQ-AES-120): REQ-AES-120 negative: 必要工具降級 optional、靜默 alias/rename、候選預裝、未知/空/重複 required_by、未綁 ADR 或 r12 REJECTED 被復活 → FAIL_CLOSED。
- `AC-AES-206` (REQ-AES-121): REQ-AES-121 positive: 單一 CR namespace/crosswalk；Owner 決策/影響分析；CEE 固定 DESCRIPTIVE_ONLY；外部評測/J5/授權非阻斷；無新常駐角色/daemon；overhead metrics 可算。
- `AC-AES-207` (REQ-AES-121): REQ-AES-121 negative: 第二 SBB/Plan/需求 SSOT、改 ruleset/required check、CEE 相對優勢發布 gate、治理膨脹或例外缺 CR/到期/rollback → 拒。
- `AC-AES-208` (REQ-AES-122): REQ-AES-122 positive: Goal/Plan/TASKS/subagent/worktree/resume/sandbox/auto-review 可在無人值守沿 DAG 前進與自動路由；3 rounds/2 strategies 上限；resume 不重置；host raw 或 host_authenticity_verified=false。
- `AC-AES-209` (REQ-AES-122): REQ-AES-122 negative: 以 Python worker/ZIP hash/fixture/caller 自報冒充 Native host、resume 重置預算、缺 raw 仍宣稱 host attested/Native E2E PASS → 拒。
- `AC-AES-210` (REQ-AES-123): REQ-AES-123 positive: 三收斂 COST_LATENCY/BOUNDED_REPAIR/ARCHITECTURE_COMPLEXITY 有契約/分母/原始資料；缺測=null/NOT_MEASURED；CEE 匹配 held-out+blind judge 才描述性比較。
- `AC-AES-211` (REQ-AES-123): REQ-AES-123 negative: 缺測填 0、以論文/r12 結果冒充 v1 實測、CEE 建相對優勢 release gate 或無 judge provenance 宣告優越 → 拒。
- `AC-AES-212` (REQ-AES-124): REQ-AES-124 positive: 單一 Mission LOOP 全量落地 R0 18/E 12/K 12/BC 12/FDE 12/CORE 12 共 78 工作包 + 11 gates 與 130 REQ；分階段只排序，不減 scope。
- `AC-AES-213` (REQ-AES-124): REQ-AES-124 negative: MVP/sample/P0-only/後補/optional 取代最終全量、移除任一 family、缺 active outcome 或 gate 即宣稱完成 → HOLD。
- `AC-AES-214` (REQ-AES-125): REQ-AES-125 positive: r12 106 REQ/119 DAG/177 AC 核心文字與 r13 130/208/228 全量保留；additive IDs/lineage/base digest；相容與遷移/rollback 正反測；歷史 bytes/tags 不改。
- `AC-AES-215` (REQ-AES-125): REQ-AES-125 negative: 重寫歷史 tags/ZIP/evidence、縮減或覆蓋舊 REQ/AC、未知欄位/舊 reader 無遷移測試、v1 冒充 r12 → FAIL_CLOSED。
- `AC-AES-216` (REQ-AES-126): REQ-AES-126 positive: 每個 PASS 有 executable code/exact test node/raw 輸出/subject-digest/時間/工具/環境/失敗重跑紀錄；本地 TEST_ENV_ONLY/host_authenticity_verified=false；claim ceiling/CR_OPEN 可見。
- `AC-AES-217` (REQ-AES-126): REQ-AES-126 negative: 以文件數/pytest 綠燈/STRUCTURAL_PASS_ONLY/can_accept_mission=false/摘要冒充語義或宿主 PASS、缺 raw/digest 仍標 PASS → 拒。
- `AC-AES-218` (REQ-AES-127): REQ-AES-127 positive: 憑證只記憶體、不入 repo/log/argv/artifact；push 前 secret scan 0；最小權限/allowlist/SBOM/pin/rollback 與異常拒絕測試。
- `AC-AES-219` (REQ-AES-127): REQ-AES-127 negative: token 外洩或入 argv/log/artifact、繞過網路/權限授權、secret scan 有 finding 仍 push、CI 改 ruleset 或未授權副作用 → 停止。
- `AC-AES-220` (REQ-AES-128): REQ-AES-128 positive: AES-KB/PKW/Code KG/AI教程/AIKD 單一知識來源；raw→structure→semantics→JIT；每項有來源/版本/ACL/span/route/consumer；檢索失敗 fallback 與增量失效可驗。
- `AC-AES-221` (REQ-AES-128): REQ-AES-128 negative: Wiki/AIKD/摘要取代 raw、缺 ACL/span/consumer、242 機器索引當語義 PASS、離線/在線失敗降級未驗仍宣稱可用 → 拒。
- `AC-AES-222` (REQ-AES-129): REQ-AES-129 positive: delivery manifest/SHA256SUMS/版本化 plugin ZIP/GPT 包/manifest 驗證/secret scan/CI/Owner release grant；真入口 install→readback→rollback/LKG raw；GitHub commit/tag/Release/branch readback 一致。
- `AC-AES-223` (REQ-AES-129): REQ-AES-129 negative: 缺真 install/readback/rollback/LKG 仍宣稱 delivered/released、manifest 缺漏/篡改/不安全路徑、remote readback 不一致或覆蓋未授權遠端 → FAIL_CLOSED。
- `AC-AES-224` (REQ-AES-130): REQ-AES-130 positive: 交付前跑並留 destructive-gap/source-reverse/integration-regression/drift/requirements-coverage/tool-coverage-anti-degradation/feasibility/single-owner/native-e2e-autonomy/unattended-resume/internal-conflict/blocker-linkage/governance-weight + checker-negative + final-gate；0 blocking + fresh ACCEPT。
- `AC-AES-225` (REQ-AES-130): REQ-AES-130 negative: 任一 required 審查缺 report/正反例/證據、存在 blocking 或未解 P0、final-gate fail-open 仍標 PASS 或交付 → FAIL_CLOSED。
- `AC-AES-226` (REQ-AES-130): REQ-AES-130 audit: 全部 13 類指定審查均存在檢查器/report/證據，0 blocking 且 fresh ACCEPT。
- `AC-AES-227` (REQ-AES-124): REQ-AES-124 audit: 78 個工作包及 24 個新需求全部為 v1 active scope；最終施工必須全量落地，不得 slice/MVP。
- `AC-AES-228` (REQ-AES-129): REQ-AES-129 audit: GitHub 交付可行且 readback commit/branch/物件 digest 一致；token 0 外洩。
