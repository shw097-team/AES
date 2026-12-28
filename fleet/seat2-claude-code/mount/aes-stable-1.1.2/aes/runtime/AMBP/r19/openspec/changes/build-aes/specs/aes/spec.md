# AMBP r17 — Canonical Behaviour Specification

> **r18 closure supersession:** `AMBP/r18` closes the 78 product ACs (AC-AES-229..306) and 26 construction CRs as `PASS_TESTED` / `CLOSED_R18_CONSTRUCTION_TESTED` using owner-repo code, tests and receipts (see `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`). Statements below describing r15/r16/r17 planned statuses are historical baseline records.


Revision: `2026.12.25-r17-fullstack-audit-remediated-construction`

r14 130 + r15 16 + r16 10 = 156 prior requirements are preserved; r17 adds REQ-AES-157..159; r18 is the additive closure of AMBP/r17. In r18 the 78 r15/r16 product ACs are PASS_TESTED via owner-repo implementation, tests and receipts (AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json); the 9 r17 audit ACs remain r17-baseline blueprint-tested.

## REQ-AES-001

Profile 與主權邊界：3 既有 plugin（blueprint-compiler 0.4.0、fde-stack 0.2.0、CKRS 0.6.0）＋單一 aes-joint profile family＋python -m aes；VERSION=0.7.0、AMBP_REVISION=2026.12.21-r8；無第 4 plugin/runtime/scheduler/第二 canonical writer；Main 唯一 merge/state writer；CKRS runtime 不依賴 PA-ASES；AES 目標是 thin execution control plane，不是 passive validator。

## REQ-AES-002

Host probe 與 portable fallback（現行範圍）：probe_host 只分類 caller 提供 token 清單；必要 group goal/spawn/send/wait/close；缺 plan token 時當前非 strict 路徑回 ok/AVAILABLE、plan_available=false、portable_execplan_fallback、LIMITED、host_authenticity_verified=false；缺必要 group → BLOCKED_HOST_CAPABILITY。固定 fixture 或 caller probe 不是 host attestation，不得據此斷言宿主永久沒有 Native Plan；strict 目標由 REQ-AES-028 修訂。

## REQ-AES-003

ExecPlan DAG 與 write scope：驗證 plan_id/plan_version/goal_id/status/tasks；task id 唯一、依賴存在、拒 cycle、deterministic topological order；無依賴序跨 lane 重疊 scope 拒；GoalCard 與 plan goal_id 一致。v0.5 目標另由 REQ-AES-029 增加 append-only PlanRevision/CAS/TaskSpec；舊 validate_plan 行為保留作 legacy/current regression。

## REQ-AES-004

歷史 v0.2.0 CKRS binding（已由 REQ-AES-019/021 的 v0.5 bridge 取代；0.6.x 不得作 active）：單一 Goal/Plan 綁定與 CKRS 子 run 綁定：bind-ckrs 驗 gate ACTIVE/COMPLETED、run_binding 全部 SHA、host activation/completion hash，輸出父子 binding receipt（LOCAL_TEST_ENV_ONLY_STRUCTURAL）；tamper/缺件拒；不得第二 active plan。

## REQ-AES-005

三輪 bounded delivery：max 3 rounds；round 1/2 FAILED→READY；ACCEPTED 立即 terminal；round 3 FAILED→EXHAUSTED；第 4 次 begin 拒；UNKNOWN→BLOCKED_UNKNOWN；resume/rename/replan 不重置；逾期與 stale 拒。v0.5 目標的 AcceptanceReceipt/ReviewerReceipt 綁定見 REQ-AES-032／034。

## REQ-AES-006

Effect identity、reconcile 與策略上限：effect_id 穩定且不含易變 plan/lane/attempt；attempt_id 分離；APPLIED 冪等；UNKNOWN 需非空 evidence reconcile 且封鎖；NOT_APPLIED 恰一次重試後 RETRY_EXHAUSTED；同 mission/root cause 最多 2 distinct strategies，第 3 個 STRATEGY_CAP。v0.5 目標 effect 公式與 ExecutionGrant/LaneLease 接線見 REQ-AES-030／032。

## REQ-AES-007

Lanes 與隔離（現行範圍）：CKRS full 宣告 2–4 read-only lanes；shared active children ≤3；4 lanes 分波 [3,1]；canonical_writer 必須 false；roles 限 researcher/implementer/reviewer/verifier_readonly；lane_id 唯一、write scope 互斥；multi-lane 需 distinct worktree 與合法 base_commit；Python threads 不算 lanes。v0.5 目標要求真實 native subagents／worktrees／HostEvent／DelegationReceipt 驗證，見 REQ-AES-031。

## REQ-AES-008

證據軸與誠實 receipt：provenance/independence/semantic_alignment/challenge 分離；結構 receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false；MISSING/UNKNOWN/INSUFFICIENT 保留；不捏造 telemetry；CEE 合成 demo 標 synthetic。

## REQ-AES-009

CEE 描述性比較工具：preregister 一次、holdout seal/open 各一次、trial_cap；provenance gate；完整 N/P/C/J 配對輸出描述性 metrics 與 legacy observational fields；claim_scope 固定 DESCRIPTIVE_ONLY，不作為任何相對優勢主張、需求或驗收條件。

## REQ-AES-010

讀取式組合與隔離：AES runtime 不 import pa_ases/ckrs，stdlib-only；不寫原始 PA-ASES_Workspace、CKRS_Workspace、source；只以 CLI/檔案 receipts 協作。canonical_writer=false 對所有子代理成立；researcher/reviewer/verifier lanes 唯讀，Maker 只在 Main 授權的專屬 disjoint worktree 與 write_scope 內寫入，Main 仍是唯一 canonical/merge writer；禁止 Python thread 充當 native lane。

## REQ-AES-011

交付、讀回與回滾：private candidate 以相對路徑 SHA-256/bytes manifest 驗證，偵測 missing/unlisted/tamper/unsafe path；doctor 唯讀；LOOP 證據≤5；fresh review；回滾=revert/前 tag/flag-off；不宣正式 release/J5。

## REQ-AES-012

安全與無人值守衛生：secret 不入 repo/log/argv/文件；憑證只由本機 helper 讀取；CLI 背景非互動無 GUI；push 前 secret scan 0；作品授權維持現狀、外部評測與 J5／宿主簽章列可選待辦，不阻斷。

## REQ-AES-013

Activation 強制閘門（現行範圍）：M1–M4 需 ACTIVE ExecPlan、LaneMatrix；M2–M4 另需 GoalCard、HostCapabilityReceipt；--ckrs-full 需合法 v0.5 binding；M1 需 single_lane_reason；register_activation 單一 active mission、同 receipt 冪等、不同 receipt ACTIVATION_CONFLICT；round/effect begin 未登記 → ACTIVATION_REQUIRED。v0.5 strict 目標另由 REQ-AES-030 將 gate 延伸至 PA-ASES execute 與每次 task/effect。

## REQ-AES-014

v0.2.0 Effect mission scope：所有 effect 操作（begin/complete/unknown/reconcile/status）與 CLI 必須帶 mission_id（空/缺 → INVALID_SCOPE 或 BAD_ARGUMENTS）；跨 mission 操作拒（EFFECT_MISSION_MISMATCH）；APPLIED 冪等、UNKNOWN 需非空 evidence reconcile、NOT_APPLIED 一次重試等不變。

## REQ-AES-015

v0.2.0 CEE 完整性：每次載入重算 prereg digest、trial registration_digest 必須相符；holdout 未 seal 前 record_trial 拒、evaluate 前必須 open_holdout 且 open/evaluate 重驗 holdout sha256/bytes（缺失或 tamper 拒）；單 writer 鎖（STUDY_BUSY）；confidence==1-alpha；pair_id strip 正規化且重複拒；cost/tokens/wall_seconds 非負；synthetic_demo 的 evaluate claim_scope 固定 DESCRIPTIVE_ONLY。

## REQ-AES-016

v0.2.0 契約硬化（v0.3/v0.4 增量見 REQ-AES-017..025）：load_profile 全欄位（plugin_bindings/lanes/activation 精確清單/budget/modes/claim_status）；scope 拒絕對、drive、UNC、..並正規化 ./ // 大小寫；probe_host token 邊界防 substring 誤判；manifest exclude 限相對路徑、排除 out 自身並記錄 excluded、驗 duplicate/file_count/total_bytes/sha256、不跟隨 symlink/reparse；bundle 驗必要 5 成員、unique、role、安全路徑、digest；ckrs_bridge 拒非物件 JSON、drive、traversal、symlink 越界；argparse 錯誤一律 JSON exit 2；新增 activation/lanes CLI；claim_status 僅保留 native_plan_e2e 與 formal_release，退役 claim key 拒。

## REQ-AES-017

CKRS v0.6.0 baseline：profile plugin_bindings 精確為 pa-ases-blueprint-compiler 0.4.0、pa-ases-fde-stack 0.2.0、ckrs 0.6.0；pin plugin tree 6ec12a4d597fd94036e0cf58139ed9dc91a576c0213f9258e245f31ca956ded1；歷史 0.5.x 與舊 0.6.1/0.6.2 反例只保留遷移稽核，不作 active binding。

## REQ-AES-018

P-1 Freeze & Import：保留 AES-PA-ASES 來源 PA main 8a9493e/tree 54b886d 與 AES-CKRS 來源 CKRS main 2ec7090/tree b48c570/plugin tree 6fbabda 的 baseline tag／SHA inventory；current 副本已升級為 PA 0.4.0/0.2.0 與 CKRS 0.6.0，原始上游仍唯讀；不公開散布私料。

## REQ-AES-019

CKRS v0.5 read-only bridge：核 brief↔jit、必要 JIT 節點、triggered O6、query-summary、report-audit、delivery-manifest 與 canonical report 雜湊；輸出新 AES_CKRS_V050_BINDING_RECEIPT（LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false）；遇 legacy 0.6.x artifact 即拒。v0.5 目標 research request→handoff 見 REQ-AES-033；結構驗證不等於語義品質。

## REQ-AES-020

單一 Goal/Plan 與三輪不重置：RoundGuard 以 stable goal_key 綁 mission；new mission_id／rename 不可重用同一 goal_key 重開；ACCEPTED 必須提供 64-hex acceptance_digest 與非空 evidence_ref，缺則 ACCEPTANCE_EVIDENCE_REQUIRED 且保留 IN_FLIGHT。

## REQ-AES-021

Activation 真消費：validate_activation 新增 ckrs_full；M2–M4 請求 CKRS full 而無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 單 lane 必須有非空 single_lane_reason；CKRS binding 必須為 v0.5 receipt。doctor 可帶 --ckrs-root 執行 CKRS version 比較 live version/tree；未提供標 NOT_PROVIDED，不符必須 ok=false。

## REQ-AES-022

CEE 證據來源 gate：非 synthetic study 的 trial 必須有 telemetry_verified=true、非空 raw_ref 及 judge_provenance{judge_id,independent_of_maker=true,raw_ref}；任何缺失回 EVIDENCE_UNVERIFIED；type 不符在 record_trial 即拒；輸出僅供描述性比較。

## REQ-AES-023

AMBP r8 與工具鏈：以 PA-ASES Blueprint Compiler 從 sources r8 重編四 PACK／dag／discovery／bundle 並 validate；更新 lock digest；FDE Execute/Assure/Deliver 方法落地；工程 LOOP ≤5 iterations；product L3 delivery rounds ≤3，兩者分層不得混計；R2-P0..R2-P8 全部已於 v0.7.0/r8 實作並本地測試（TEST_ENV_ONLY）。

## REQ-AES-024

交付與邊界：完整 pytest/E2E/dogfood/fresh review/secret scan/manifest/build-install-rollback/push readback/clean clone 證據；憑證僅本機 helper；作品授權維持現狀、外部評測與 J5／宿主簽章列可選待辦；host_authenticity_verified=false、TEST_ENV_ONLY 與 native Plan LIMITED 保留；不得將本地證據宣稱成宿主簽章或正式 qualification。

## REQ-AES-025

Owner 2026-12-20 撤回前版相對優勢比較需求與原意：profile claim_status、AMBP requirements/acceptance、CEE 與現行報告不得再要求、設門檻或宣稱任何相對優勢；CEE 輸出固定 DESCRIPTIVE_ONLY。

## REQ-AES-026

R2-P0 治理、基線、副本與狀態分離：AMBP r8 已由 Owner 授權標為 MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION；runtime 狀態 V070_R2_P8_IMPLEMENTED_LOCAL_TESTED，R2-P0..R2-P8 全部已實作並本地測試（TEST_ENV_ONLY）；原始 PA-ASES_Workspace/CKRS_Workspace/source 唯讀；baseline commit/tree/tag/SHA inventory 保留；MUST NOT 新增第四 plugin/runtime/scheduler/daemon/第二 canonical writer；CEE 固定 DESCRIPTIVE_ONLY，退役相對優勢 claim 不得恢復；所有 receipt TEST_ENV_ONLY、host_authenticity_verified=false。

## REQ-AES-027

R2-P1 vNext 契約、profile 與 control ledger migration：在 AES 定義並版本化 GoalBinding、TaskSpec、PlanRevision、NativeBindingReceipt、ActivationReceipt、DispatchTicket、HostEventEnvelope、HostEventVerificationReceipt、DelegationReceipt、ExecutionGrant、GrantVerificationReceipt、LaneLease、EffectAttempt、AcceptanceReceipt、ReviewerReceipt、CKRSResearchRequest/Handoff、AESIntegrationEvidenceManifest；profile/family 保持 3 plugins＋1 active profile family＋1 CLI，feature flag 關閉時 legacy 行為不變。AES RoundGuard/SQLite 為 mission/activation/grant/lease/effect/acceptance 唯一 mutable owner；migration 新增 plans、plan_revisions、dispatch_tickets、host_events、host_event_verifications、execution_grants、grant_verifications、lane_leases、delegations、effect_attempts、acceptance_bindings、reviewer_receipts、research_handoffs；保留舊表/route，缺件、tamper、重複 ticket/event、過期 grant/lease、多 ACTIVE plan、scope overlap、legacy CKRS 0.6.x 全 fail-closed。

## REQ-AES-028

R2-P2 Native Goal/Plan adapter 與 NativeBindingReceipt：Native Plan 指 Codex 原生 Goal/Plan/Plan mode 能力，不是 AES ExecPlan JSON 或單一 update_plan token/fixture。host_adapter pin 並解析 source_interface、host version、raw_source_ref、source_digest、observed_at、freshness、goal/plan ref；只有位於 AES_HOST_RAW_ROOT 且經 raw parser 驗證才 HOST_RAW_VERIFIED_LOCAL；caller 自填或 root 外檔只 COOPERATIVE_OBSERVATION，不進 strict。無可讀介面才 NATIVE_BINDING_UNAVAILABLE/BLOCKED_HOST_CAPABILITY 並 portable fallback LIMITED；固定 fixture 或缺 plan token 不推論宿主永久無 Native Plan；不宣 host attestation 或無限制 native E2E。

## REQ-AES-029

R2-P2 活 Plan 權威與 append-only PlanRevision CAS：AMBP/OpenSpec＋accepted AC 是需求/規格/驗收權威；Native Plan/Tasks 是執行視圖；AES plan_registry 是唯一 append-only 控制記錄；PA per-task checkpoint 與 CKRS JIT state 從屬各自 run，不是第二可編輯 Plan。GoalBinding 欄位含 mission_id/goal_key/goal_id/objective_digest/native_goal_ref/source/bound_at/host_receipt_id；TaskSpec 含 task_id/depends_on/lane_id/write_scope（非空）/expected/input_digest/acceptance_ref/rollback_ref；PlanRevision 含 plan_id/遞增 revision/base_digest/goal_id/status/tasks/digest，舊版 immutable、每 mission 至多一 ACTIVE。revise 必須帶 expected_revision/base_digest 在 SQLite BEGIN IMMEDIATE 做 CAS；過期拒；舊版 SUPERSEDED 保留 lineage；受影響 task 及下游 REVISION_INVALIDATED；activation 綁 goal_digest/plan_id/revision/plan_digest。

## REQ-AES-030

R2-P3 execution gate、ExecutionGrant/LaneLease 與 PA 接線：AES 是 activation/grant/lease/effect/acceptance 唯一權威；PA 只存從屬 checkpoint/raw receipts，不得自發 lease/retry/reconcile/terminal。ExecutionGrant 含 grant_id、activation、mission/goal/plan/task/lane/role/write_scope、profile/mode、ticket、issuer、lease_id+fencing_token、expiry、digest、state；GrantVerificationReceipt 每次由 AES CLI 新鮮輸出 ALLOW/DENY 並含 fencing_token。strict execute 在 startup/task/effect 每 phase 呼叫 verify-grant；DENY/timeout/過期/撤銷/錯 scope/tamper exit 2 零效果。未知效果先 reconcile，NOT_APPLIED 才允一次重試；兩 store 不一致 fail-closed BLOCKED_RECONCILE；可分離 lane ≥2 必須真並行，單 slice 需 SINGLE_LANE_JUSTIFIED。

## REQ-AES-031

R2-P4 真實 native subagents/worktrees、DispatchTicket/DelegationReceipt 與 Main merge：DispatchTicket 單次使用且本身不授權效果，native task 必須走 next→AES grant/lease→原生 spawn→record-event→result。HostEventEnvelope 含 event_id/ticket_id/event_type/parent-child agent ID/start-end/worktree path/base-head commit/raw_artifact_ref+digest/source_interface/host version/observed_at；HostEventVerificationReceipt 由 parser 驗 raw 後給 evidence_class（HOST_RAW_VERIFIED_LOCAL 或 COOPERATIVE_OBSERVATION）與 claim_ceiling TEST_ENV_ONLY_NOT_ATTESTATION；同 event 冪等、不同 digest 衝突拒。DelegationReceipt 記 delegation_id/ticket_id/lane/parent-child host session IDs/spawn-start-end/worktree base-head/write_scope/output digest/verification refs/merged commit/status。AES 是唯一 LaneLease owner；worktree checker 驗實際 git worktree、base/head、scope 互斥、active children ≤3。真並行最低門檻：≥2 distinct child IDs、timestamp 重疊>0、2 disjoint real worktrees、Main merge、受影響整合回歸；sequential/Python threads/同 cwd/重疊 scope/假 child ID/無 raw/重播 ticket/caller 自製 snapshot 不進 strict Gate；無 raw 只可 COOPERATIVE_OBSERVATION；缺 host 能力 BLOCKED_HOST_CAPABILITY。

## REQ-AES-032

R2-P5 bounded L3、EffectAttempt、AcceptanceReceipt、預算與 no-progress：保留三輪、early stop、resume/rename/replan 不重置、同 root cause 最多 2 策略；ACCEPTED 必須綁完整 AcceptanceReceipt（subject_digest、goal_digest、plan_digest、exact_cases、oracle_digest、test_raw_ref、fresh_review_ref、round_no、verdict、digest），缺任意 receipt 或只格式字串不得 ACCEPT。effect_id=sha256(scope|goal_digest|logical_operation|target|semantic_input_digest)；attempt_id=sha256(plan_revision|round|lane|nonce)；attempt key 含 grant/lease；APPLIED 冪等、UNKNOWN 封鎖待 reconcile、NOT_APPLIED 至多一次 retry、跨 mission/lane 不重用。PA recovery 只保存 subordinate raw/evidence，不自行判 UNKNOWN/retry。Host telemetry 只收真實 receipt 的 wall/tool turns/spawn/tokens/cost，缺為 UNKNOWN/null 不補 0；soft/hard budget 僅有真 source 才標 enforced；no-progress 檢查 artifact delta 與重複 tool+args，達上限停並保留 partial；故障注入/第 4 次 begin/alias 重置/UNKNOWN 重送/第二次 retry/tamper 全部 fail-closed。

## REQ-AES-033

R2-P6 CKRS 0.6.0 研究接合與 CKRSResearchRequest/Handoff：AES 以 pinned AES-CKRS 0.6.0 CLI 產生 ResearchBrief/OutcomeContract；完成後核對 evidence-verify、report-audit、ledger-summary、manifest-build/verify 與 brief↔jit↔query-summary↔report-audit↔manifest digest；collect 成 CKRSResearchRequest/Handoff，強制 request/brief/scope/plan/task binding；CKRS runtime_dependency_on_pa_ases=false；tamper/legacy 拒；結構完整不等於語義品質，synthetic demo 不作研究證據。

## REQ-AES-034

R2-P7 PA assure/deliver、fresh ReviewerReceipt、統一證據 manifest 與 rollback：PA assure/deliver/doctor 消費 AES activation、PlanRevision、DelegationReceipt、worktree、effect、fresh review；deliver 綁 accepted candidate digest、dist manifest、install receipt、LKG rollback；AESIntegrationEvidenceManifest 以相對 POSIX、SHA-256、bytes 驗證，missing/unlisted/tamper/unsafe/symlink/reparse/duplicate/count/total mismatch 全拒；ReviewerReceipt 必須 fresh context、唯讀、未修補；maker 自審或同 context 不得 ACCEPT。

## REQ-AES-035

R2-P7-PG Promotion Gate、enforcement matrix 與 claim 邊界：版本化 promotion 由 Owner r10 明示授權、CR-AES-025 記錄；未經新 Owner CR 不自動更新 pin/profile/lock/tag/plugin identity；enforcement 分級維持 AES/PA CLI machine-enforced、Main 自願 native cooperative、native direct/shell UNENFORCED_NATIVE_DIRECT；receipt 固定 TEST_ENV_ONLY/LOCAL_TEST_ENV_ONLY_STRUCTURAL、host_authenticity_verified=false；CEE 固定 DESCRIPTIVE_ONLY，不得恢復相對優勢 claim；作品授權、外部評測與 J5／宿主簽章列可選待辦，不阻斷。

## REQ-AES-036

R2-P8 全量方法能力、CI 與防降級：OIRP、AIKD、CEE 描述性強化、SBB、RCA Specialist、strict gate/handoff、host/dogfood、hash-pinned requirements-aes-ci.lock 已完成 runtime 與本地測試（TEST_ENV_ONLY）；不得新增第五 plugin/獨立 runtime/第二研究引擎/第二 scheduler；不得自批 formal qualification、J5 或外部簽章；DoR/防降級紀錄完整：固定 fixture 不推論宿主無 Native Plan、CEE 只描述性、原始上游/tag/identity 不改、新 runtime 能力均有 code＋test node＋證據。

## REQ-AES-037

AMBP r8 主用＋可執行施工定案：依 AES 全棧 LOOP 與 R2-P8 前輪 RCA，將 AMBP 由 2026.12.21-r7 升級為 2026.12.21-r8；R2-P8 全部 runtime 完成並本地測試，所有 P8 runtime AC 為 PASS_TESTED；作品授權、外部獨立評測、J5／宿主簽章列可選待辦，不阻斷。

## REQ-AES-038

同 DB 控制面一致性（CR-U04）：RoundGuard 與 vNext control_ledger 共用同一 SQLite；goal_bindings 同 mission 既有 row 沿用；plan_registry 對 binding_json IS NULL 驗 goal_key 後補寫或具名錯誤；activation 收斂為單一權威；same-DB E2E 正負測通過。

## REQ-AES-039

OIRP（Owner Intent Reconstruction & Preservation，R2-P8 runtime）：PA-ASES 實作 compiler 嚴格 role projection、缺 role／非法 role 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI；未完整閉合只可 preview，admission 必須通過。

## REQ-AES-040

AIKD（AI Knowledge Distillation，R2-P8 runtime）：CKRS 實作可執行 bounded runtime，支援 DOC-00 術語考古、EEE 保護、五 route／12-slot、source/semantic/body 三分母、capsule+prose、non-AIKD corpus、partial preview／replacement 門檻、consent/歷史 model/persona 邊界與可選 NRTV 介面；未達門檻只可 partial preview。

## REQ-AES-041

CEE 描述性（comparative-evaluation，R2-P8）：CEE 僅輸出 DESCRIPTIVE_ONLY、退役 claim keys 拒；CKRS evidence-verify 與 AES bridge 加嚴 semantic alignment／independent origins／triggered challenge，失敗證據不得 VERIFIED，保留結構上限。

## REQ-AES-042

SBB（Search Before Build，R2-P8 runtime）：PA-ASES 實作 Named→Selected→Qualified→Active 嚴格狀態機與 DISCOVER/ADMIT/REASSESS；每工具 per-need grant/pin/license/smoke/exit、fallback/rollback；禁止自動安裝，輸出 SBB-DECISIONS；不得宣稱全部工具已准入。

## REQ-AES-043

RCA Specialist（R2-P8 runtime）：PA-ASES 提供 fde-rca 與 .codex/agents/rca_investigator.toml、rca.py R0–R3／八責任／單一變因實驗／minimal fix handoff；CKRS technical-investigation C08 提供可重放材料；不改 oracle、不寫 canonical、不開第二完整 workflow，證據不足 UNVERIFIED。

## REQ-AES-044

strict gate／Assure／Deliver／evidence 加嚴（R2-P8）：validate_assure_receipt strict 強制 trusted expected_exact_ids、explicit trusted raw root、expected subject 與 raw digest；paases_bridge 使用版本化 exact member profile 並拒 cache／未知成員；PA AesGrantGate 強制 approved AES root/state DB ACL/ownership、lease/fencing，每 phase verify-grant。

## REQ-AES-045

CKRS handoff 與 tree pin 對帳（R2-P8）：CKRS 兩歷史紅已修並保留 traversal/secret assertion；strict_guard 加嚴 exact ledger rows／pre-resolve path／duplicate JSON／manifest／extension 並接入 exporter；AES handoff 強制 request/brief/scope/plan/task binding；tree pin registry 對帳 v0.5.0/v0.5.1/v0.5.2/v0.6.0 與歷史 remote。

## REQ-AES-046

Native host／真 lanes／CI 候選／版本分離（R2-P8）：host raw export 限 AES_HOST_RAW_ROOT；probe_host 真實觀測本機 process/git 能力；M2/M3/M4 需 HostCapabilityReceipt；worktree/local host receipt 與 DelegationReceipt；hash-pinned CI candidate workflow 不改 required check；版本化 promotion 經 Owner 授權，外部宿主簽章列可選待辦。

## REQ-AES-047

工具鏈覆蓋、具名與防降級：AMBP r8 提供具名工具／技術／選型／工作流／開源項目覆蓋矩陣，AES／CKRS／PA Blueprint Compiler／FDE Stack 版本與通訊協定一致；plugin-dist runtime 與 repo 同步；secret scan 0；manifest 與 remote readback 一致；不得誇稱外部 qualification。

## REQ-AES-048

R2-P8 全量驗收與交付：所有 P8 runtime AC 必須有 executable code、negative-first test node、raw evidence；T-G28 七類整合 dogfood ≤3 rounds／2 strategies／fresh reviewer；完成版本化封裝、manifest、secret scan、install/readback 與 GitHub push；作品授權、外部獨立評測、J5／宿主簽章僅列可選待辦，不列阻斷。

## REQ-AES-049

用途驅動治理（DOP）：profile 宣告 purpose=PERSONAL_PRIVATE_COMMUNITY 與 nonblocking（作品授權選擇、外部獨立評測、J5/宿主簽章）；governance_route 對已裁定 optional 給 ADVISORY_NONBLOCKING 不阻斷、不重複詢問；真實安全/秘密/未授權公開發布/不可逆效果/越權仍 BLOCK_AFFECTED_SCOPE；內部可修缺陷 REPAIR_INTERNAL、宿主能力缺失 DEGRADE_SCOPED_LIMITED、範圍變更才 OWNER_DECISION。

## REQ-AES-050

RCC 需求→能力→任務→驗收閉合：需求 universe 由 Owner atoms＋有效 requirements＋accepted CR 生成，不得由已完成 task 逆推或自行 optional 化；source→REQ→capability→task→DAG hard dependency→AC→raw evidence exact-set；拒孤兒、cycle、無證據 DONE；跨版 lineage 用 CARRIED_OPEN/VERIFIED_SAME_OUTCOME/SUPERSEDED_EQUIVALENT/DEFERRED_OWNER/BLOCKED_DEPENDENCY/WITHDRAWN_OWNER；remaining 為空且回歸/交付通過才 SCOPE_COMPLETE。

## REQ-AES-051

closure runtime：新增 stdlib src/aes/closure.py 與 `aes closure project|verify|summary`；project 讀 sources/cases 生成帶 source/cases digest 的 AES_RCC_CLOSURE_CONTRACT（r8 baseline 48 REQ 標 VERIFIED_SAME_OUTCOME；r9 cohort REQ-049..060 必具 task+case）；verify 以 ledger 檢查 identity、exact cases、subject/oracle digest、raw/review ref、DAG 依賴 accepted、unexpected case；缺件 fail-closed 且只宣稱 STRUCTURAL_PASS_ONLY。

## REQ-AES-052

TRC 工具落地義務：Selected＋required/triggered＋已授權的工具必生成具名 obligation（15 欄位）；deadline 為 consumer ready 前的 DAG 硬依賴邊，只阻受影響 consumer；Resolved≠Installed≠Wired≠Qualified≠Active，Active 需真實消費 receipt；SBB 保持零副作用，安裝由 FDE Execute 在 ExecutionGrant 下用官方 installer/mise/uv/npm 執行；不適用工具須政策 disposition 與 fallback lineage。

## REQ-AES-053

TRC runtime：新增 stdlib src/aes/tool_realization.py 與 `aes tools project|verify`；policy enum 七值；拒 UNRESOLVED/latest/mismatch pin、缺 probe/authorization/readback/install ref、未達 QUALIFIED/ACTIVE、consumer 未 consumed、consumer 不在 DAG、install_task 非 consumer 依賴邊、orphan consumer；NATIVE_PROVIDED 不重複安裝但需等價證據。

## REQ-AES-054

JIT 全能力路由：新增 stdlib src/aes/capability_routing.py 與 `aes capability registry|verify`；14 具名能力（CKRS 6、PA-ASES 7、AES 1）逐 task 被考慮；四狀態 INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY；需 trigger/authorized/status/reason/raw_ref/producer/consumer/consumption_ref；triggered+authorized 未調用為 ROUTING_VIOLATION、INVOKED 缺 consumer 為 ORPHAN_OUTPUT、未考慮為 UNCONSIDERED_CAPABILITY；全量考慮不等於全量調用。

## REQ-AES-055

EDL 實質進化 Dogfood：新增 scripts/edl_dogfood.py Tier B：真實缺陷 before 紅 → RCA/修補 → 同題重跑 after 綠 → holdout/regression → metrics；報告 version/ambp_revision 從套件動態讀取，不硬編；same oracle digest 才可 IMPROVED，否則 REJECTED；缺值維持 NOT_MEASURED 不補 0；保留 Tier A r8 7/7 作 conformance regression；不得以文件/收據代替能力改善。

## REQ-AES-056

CI 修補與潔淨 clone 可重現：validate.yml 與 non-required candidate workflow 檢出 pinned CKRS sibling（ref 1323841667cacc78aa30caf397e5c3415c32b1af）、--require-hashes lock、執行 pytest＋version＋doctor --ckrs-root＋verify-manifest；tests 以 AES_CKRS_TEST_ROOT 或 sibling 解析依賴，host process probe contract tests 用 deterministic fixture 模擬本機命令觀測並保留 missing-codex 負測；不改 required check identity/ruleset；候選不得借用歷史 PASS。

## REQ-AES-057

closure preflight 結構預檢：新增 stdlib scripts/closure_preflight.py 比較 frozen contract 與 ledger projection（schema/identity/contract drift/acyclic/necessity/owner decision/orphan/exact case/accepted dependency/tool policy/pin/qualification/consumer/deadline）；輸出 STRUCTURAL_PASS_ONLY 或 FAIL_CLOSED，負測 exit 1。

## REQ-AES-058

Owner 可讀摘要與量測：`aes closure summary` 由 metrics 產生 AES_OWNER_SUMMARY；metrics 覆蓋 valid_accepted/needed、active/required tools、eligible invocations、unjustified misses、consumed outputs、repaired/actual defects、regression/reopened、inappropriate holds、duplicate asks、owner interventions、wall/tokens/cost；缺值為 NOT_MEASURED、derived 為 null，不得補 0；owner_decision_required 只在 scope 真變更時列出。

## REQ-AES-059

工具/技術/選型/工作流/開源項目具名矩陣與防降級：AMBP r9 更新具名 matrix（Native Codex Goal/Plan/subagent/worktree/sandbox REUSE；OpenSpec 2.4.1 candidate BEFORE_USE；mise candidate；REA v7.2.0 CONDITIONAL_JIT/SBB；zizmor OPTIONAL；Promptfoo/Inspect/Ragas/TruLens/DeepEval/external benchmarks SKIPPED_BY_OWNER；Temporal/LangGraph etc. REJECT duplicate core；外部獨立評測不執行）；不新增第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；不得恢復退役 claim；未真裝/未 qualify 不得稱 Active。

## REQ-AES-060

AMBP r9 定案與交付：以 PA Blueprint Compiler 重編 r9 bundle（四 PACK/dag/discovery）；更新 blueprint 01-04、OpenSpec、CR-AES-026、Owner authorization r11、acceptance cases.tsv AC-78..97、TOOLCHAIN-COVERAGE；同步 AES.lock.json/profile/plugin-dist runtime；產出 AMBP/r9 自檢、evidence/r9（pytest raw、dogfood、closure、secret scan、release receipt）、release/aes-0.8.0-plugin.zip、DELIVERY-MANIFEST.json；Main 推送 GitHub main/tag v0.8.0/readback；歷史 r8/tags/bytes 保留不改寫；升格主用＋可執行施工。

## REQ-AES-061

工具鏈真實安裝與鑑定：於授權本機實際安裝 OpenSpec 2.4.1（npm @fission-ai/openspec，MIT，前版 2.0.0 rollback）、mise 2026.12.14（jdx/mise 官方 GitHub zip，MIT）、REA 7.2.0（npm rea-agents + Node 24.24.0，MIT）、zizmor 1.33.1（PyPI wheel，MIT）；每個工具執行真實 --version 探針、記錄版本/path/executable sha256/output sha256/授權/rollback；r10 現行矩陣不得再出現候選或未鑑定狀態。

## REQ-AES-062

TRC 可執行資格化：tool_realization 新增 execute_qualification_command 與 build_qualification_receipt；真實執行命令、解析 resolved executable、版本與 pin 完全相符才產生 ACTIVE receipt，失敗或版本不符 fail-closed；scripts/qualify_toolchain_r10.py 產生 core/toolchains/r10-toolchain.json（8 工具：openspec/mise/rea/zizmor/node/python/pytest/git）與逐工具 probe raw。

## REQ-AES-063

RCC strict identity 修補（真實缺陷 D1）：closure 新增 contract_digest；project_universe 帶 plan_revision；evaluate_ledger 拒絕錯 plan_revision、錯 contract_digest、mission 不一致；保留既有 exact-case/dependency/subject/oracle 檢查。

## REQ-AES-064

工具義務 canonical DAG 解析修補（真實缺陷 D2）：`aes tools project --dag AMBP/sources.json` 支援 sources.json 的 dag list、{'tasks': ...}、list 與 map；depends_on 以逗號與分號分割；正確檢查 consumer 存在與 install_task 直接依賴邊。

## REQ-AES-065

全棧 LOOP 稽核 runtime：新增 stdlib src/aes/loop_audit.py 與 `aes loop audit|status`；整合 DOP profile、RCC closure contract+ledger、TRC r10 registry、JIT routing decisions、EDL real-defect report；輸出 AES_LOOP_AUDIT_RECEIPT，任何缺件/tamper/版本漂移 → FAIL_CLOSED exit 1。

## REQ-AES-066

JIT 能力路由決策矩陣：evidence/r10/capability-routing-decisions.json 對 14 個具名能力逐一裁決（INVOKED/NOT_TRIGGERED），每個 INVOKED 具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 有理由；loop audit 以 capability_routing.evaluate_routing 全量驗證，觸發未調用/孤兒輸出/未考慮能力 fail-closed。

## REQ-AES-067

真實缺陷 EDL Tier B：保留 baseline 98adb7e 的 red-d1/red-d2 raw 與修補後 after-d1/after-d2 raw、oracle 輸入檔案與 digest；scripts/edl_r10_report.py 產生 evidence/r10/dogfood/edl-r10-report.json：status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、tokens/cost=NOT_MEASURED、version/ambp_revision 動態相符。

## REQ-AES-068

DOP 強制與 Owner 摘要：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項；`aes loop status` 回報 purpose 與 owner_decision_required=[]；loop audit DOP check fail-closed；r10 現行文件中作品授權/外部評測/J5 僅為非阻斷可選待辦，不出現 blocking/HOLD 詞樣；所有 acceptance 無未完成狀態。

## REQ-AES-069

r10 具名工具/技術/選型/工作流/開源覆蓋矩陣：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 以 QUALIFIED_ACTIVE/REUSE_NATIVE/JIT_ON_DEMAND/NONBLOCKING_OPTIONAL_ONLY/REJECTED_DUPLICATE_CORE/METHOD_ONLY 具名列出每個工具與方法（OpenSpec/mise/REA/zizmor/Node/Python/pytest/Git/Native Codex/QMD/rg/parsers/CKRS specialists/Docling/MarkItDown/Playwright/MCP/Dev Container/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph/Beads/Ralph/HarnessFlow 等）；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、NEW_RUNTIMES=0、RUNTIME_GAP=0、CEE=DESCRIPTIVE_ONLY、RULESET_CHANGE=0。

## REQ-AES-070

AMBP r10 定案與版本 0.9.0：sources 28 turns/72 REQ/83 DAG/117 AC；REQ-061..072、T70..T83、AC-98..117；更新四 Blueprint、OpenSpec、CR-AES-027、Owner authorization r12、GOAL/MASTER/README；以 PA Blueprint Compiler 重編 bundle；profile/lock/plugin-dist/runtime/version 全部同步 0.9.0/r10。

## REQ-AES-071

r10 證據與全量回歸：evidence/r10 包含 toolchain probes、EDL red/after raw＋report、loop audit receipt、AES/PA/CKRS pytest raw、secret scan 0、isolated install probe、release receipt、SELF-CHECK、LOOP-LOG；AES full pytest 全綠；PA/CKRS plugin-dist 回歸通過；GitHub Actions validate 同 SHA success。

## REQ-AES-072

r10 升格、推送與 readback：release/aes-0.9.0-plugin.zip、DELIVERY-MANIFEST 更新、commit/push main、tag v0.9.0、GitHub Release、remote readback main/tag/Actions success；歷史 r9 與更早 tags/bytes/evidence 保留不改寫；外部評測/J5/作品授權維持非阻斷可選待辦。

## REQ-AES-073

FSOC 全量承諾與通用 lineage：AES_FULL_SCOPE_CONTRACT 凍結 required outcomes/source_refs/cases/statement；closure/full_scope 採任意 ID namespace，禁止以 numeric prefix 或 ID<49 推歷史完成；移除／optionalize 必須有 owner CR + authorized_scope_changes，缺 lineage_ref 的 VERIFIED_SAME_OUTCOME fail-closed。

## REQ-AES-074

Authoritative Oracle Lock：AES_ORACLE_LOCK bound scope_digest/owner_authority_ref/case exact-set；metrics 含 op/value/unit 與非數值 expected；compare_oracle_locks 拒任何降級（ORACLE_DOWNGRADE_DENIED），更嚴允許、正式 owner change ref 例外；不得硬編 CNPGP 85/75/80。

## REQ-AES-075

Mission Acceptance 交易閘門：verify_accept 支援 TASK/PHASE/MISSION；legacy/無 scope 只算局部不終結；TASK/PHASE 保持 Mission EXECUTING；MISSION 必須 full_scope_ref、exact required cases、FSOC/Oracle/ledger/FSAR/binding 同步、expected_state_revision CAS、唯一 idempotent binding，全量失敗不得寫 ACCEPTED。

## REQ-AES-076

Verified Execution Evidence + FSAR：AES_VERIFIED_EXECUTION_LEDGER 每 required case 必須有真實 argv/exit/raw_ref+sha256/producer_receipt_ref/assertion_id/subject_digest/build_digest/oracle_digest；結構合成不得冒充；FSAR 必須 distinct context、immutable snapshot 機制、scope/candidate/build/oracle/plan binding、全 required outcomes、零 blocking finding。

## REQ-AES-077

JIT/TRC 真消費：strict evaluator 驗 raw/consumption 檔案存在、JSON capability/producer/consumer/task/output_digest/input_digest/effect；trigger 由 task_features 推導且 mismatch deny；TRC qualified 與 ACTIVE consumption 分離，install/qualification task 自我消費拒絕；8 工具全部具下游 consumer receipt，REA CONDITIONAL_JIT。

## REQ-AES-078

SBB-LI 單核雙入口三階段：保留 pa_ases.sbb 唯一 core；SBB_DECISION_RECORD 必含 outcome/trigger/source/candidates/decision/fit_gap/pin/authority/consumer task/rollback/output_digest；Compiler PACK03/04 具 decision_id/digest 消費證明；Trigger 從需求特徵推導，無同需求決策不得架構凍結；禁止第二 runtime/靜默替換/非法安裝。

## REQ-AES-079

有界自主 LOOP：full_scope.remaining_outcomes 與 next_ready_tasks 以凍結 required outcomes 驅動下一批；phase acceptance 保留 remaining；三個 active children、3 delivery rounds、5 engineering loops、每根因 2 策略、resume 不重置、UNKNOWN 先 reconcile；不新增 scheduler。

## REQ-AES-080

結構稽核隔離：loop_audit 只出 STRUCTURAL_PASS_ONLY、authority=STRUCTURAL_ONLY、can_accept_mission=false；內建 ledger kind=AES_STRUCTURAL_PROJECTION_LEDGER、structural_projection=true、raw_ref=STRUCTURAL_PROJECTION_ONLY；不得作為 Mission Acceptance；closure generic IDs/lineage 無 hardcode。

## REQ-AES-081

EDL r11 真實演化量測：承接 D3（missing JIT evidence refs accepted）與 D4（T71 自我消費 accepted）同 oracle red→修補→after green；same_oracle 由 before/after oracle 檔案 sha256 相等機械計算；version/ambp_revision 動態相符；cost/time/token 缺值 NOT_MEASURED；dogfood_p8 header 不再硬編舊版。

## REQ-AES-082

DF-01..20 跨專案 dogfood 永久回歸：負向覆蓋 Oracle 降級、假 PASS/缺 argv/assertion、Reviewer 缺 subject/build/stale/self、語義 kind 錯配、NOT_RUN、Current Truth 衝突、stale ref、scope 衝突/漏覆蓋、partial exact cases、結構 ledger、phase/mission、witness JIT、patch regression；正向覆蓋全量真實證據可一次 MISSION_ACCEPTED 與 Deliver。

## REQ-AES-083

FSAR native role 與獨立性邊界：新增 .codex/agents/aes_scope_reviewer.toml，要求 fresh context、immutable/read-only snapshot、原意→成果重建、不可修 code/oracle/terminal state；TOML 不冒充 sandbox，claim ceiling 固定 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED，不要求外部 J5 簽章阻斷私用。

## REQ-AES-084

FSAR finding-to-repair：review 輸出 covered/missing outcomes、unsupported acceptances、blocking findings、repair tasks 與 regression；Main 唯一寫入；review 不可自簽 Mission；findings 缺受影響 outcome/repair/regression 不能通過；不新增只拒收不修補的 gate 堆棧。

## REQ-AES-085

Current Truth / lineage / supersession：sources.lineage 顯式記錄 r10 baseline 72 REQ/83 Task 與 authority_ref；r11 新 20 REQ active；CR-AES-028 與 Owner authorization r13 存在；stale evidence ref 回報 RAW_REF_MISSING；owner change ref 才能 supersede；輸出衍生自單一來源不可手改 summary。

## REQ-AES-086

工具/技術/選型/工作流/開源覆蓋與防降級：AMBP/r11/TOOLCHAIN-COVERAGE.tsv 具名列 8 qualified tools、Native Codex、CKRS、QMD、Docling/parsers、Playwright、Spec Kit、Temporal/LangGraph、CEE；disposition 具名；FOURTH_RUNTIME=0、NEW_SCHEDULERS=0、CEE DESCRIPTIVE_ONLY、ruleset 不改；無 PLANNED/UNIMPLEMENTED/CANDIDATE_ACTIVE 現行詞樣。

## REQ-AES-087

AMBP r11 全量編制：sources 29 turns、92 REQ、105 DAG、153 AC；新增 REQ-073..092／T84..T105／AC-118..153；四 Blueprint、OpenSpec spec/design/proposal/tasks、GOAL/MASTER/README/CR-028/auth-r13/SBB decisions/full_scope spec 完整；以 Blueprint Compiler 0.5.0 契約（相容 0.4.0 runtime）編譯 6 成員 bundle，digest 與 lock 同步，歷史 r10/r9 不改。

## REQ-AES-088

版本 0.10.0／封裝同步：src/aes/__init__.py、pyproject、plugin-dist plugin manifests、core/profile/lock、plugin runtime/scripts、release/aes-0.10.0-plugin.zip 一致；DELIVERY-MANIFEST 全檔 SHA-256 verify；isolated install probe tree match 與 LKG v0.9.0 rollback。

## REQ-AES-089

r11 證據與全量回歸：evidence/r11 含 pytest-AES/PA/CKRS raw、loop-audit、toolchain probes/consumer receipts、capability decisions、full-scope raw/ledger/binding/FSAR review/acceptance-result、EDL D3/D4 red/after/report、secret scan 0、install probe、release receipt、self-check/loop-log；FSAR distinct-context review 實跑；loop audit STRUCTURAL_PASS_ONLY。

## REQ-AES-090

r11 升格／推送／readback：commit main、push、annotated tag v0.10.0、GitHub Release 與 assets、remote main/tag/CI readback；歷史 v0.5.0–v0.9.0 tags/ZIP bytes/evidence 不改寫；ruleset/required checks 不改；本地/遠端 claim ceiling 分開。

## REQ-AES-091

CNPGP D1–D5 通用防線：以領域無關 Oracle 鎖、typed evidence kind、shared batch per-case assertion、subject/build binding、NOT_RUN/HOLD scoped、lineage/supersession 回歸；不硬編遊戲門檻或音訊/GPU adapter；無真實環境的項目保持 scoped NOT_RUN，不冒稱實跑。

## REQ-AES-092

單一 Owner/Main/非阻斷邊界：Main 唯一 canonical writer、owner_count=1；作品授權/外部評測/J5 宿主簽章只列 nonblocking advisory；秘密只由記憶體 helper 使用不進 repo/log/argv/artifact；TEST_ENV_ONLY、host_authenticity_verified=false；無第四 plugin/runtime/scheduler。

## REQ-AES-093

FSOC v2 完整 committed universe：scope 必須列 14 active outcomes + 92 inherited outcomes（r10 72 + r11 20），committed_outcome_count=106；active REQUIRED 必須具 task_ids/capability_ids/priority/acceptance_kind/oracle_env/source_refs/cases，inherited 每項具 parent_revision/parent_bundle_digest/parent_evidence_ref；不得只審 20 delta。

## REQ-AES-094

FSOC/Oracle authority 與 lineage 防偽：owner_authority_ref/source_manifest_ref 必須 resolve repo 內檔並核 sha256；scope parent_scope_digest=parent digest、revision+1；scope change/downgrade 必須有真實 CR/authority 檔與 sha；禁止任意非空字串放行。

## REQ-AES-095

Oracle Lock 精確映射與 typed metric：oracle case outcome_id 必須等於 scope 宣告該 case 的 outcome；監測 metrics 只驗 threshold schema（op/unit/value）不得用 spec 自證；DESIGN 變更只可由合法 CR sha 放行。

## REQ-AES-096

Mission evidence trust anchor：full_scope_evidence DB table；full_scope_gate finalize --state 註冊 bundle；verify_accept 只接受已註冊 bundle、trusted runner sha 與 scope/oracle/ledger/subject/build/plan/revision 全一致；未註冊回 MISSION_SCOPE_UNTRUSTED。；外部 detached trust anchor（置於 repo／snapshot／plugin-dist／ZIP 之外）必須釘住 TCB sha、subject/build digest、release ZIP、ledger/binding/raw exact set、evidence inventory、snapshot_digest 與 REVIEW-BRIEF；缺 anchor 或任一不符 fail-closed。

## REQ-AES-097

單一 Mission 終態語義：RoundGuard.finish ACCEPTED 在整合 DB 必須對應 orchestrator acceptance binding 同 digest與 mission；Task/Phase round 只回 round_state_only=true/mission_terminal=false；禁止第二 ACCEPTED writer 冒充 Mission 終態。

## REQ-AES-098

動態 DAG 交易式失效：revise_plan 同交易撤銷舊 tickets/grants、release 舊 leases、將舊 task_results 標 REVISION_INVALIDATED、回報 unknown_effects 與 applied_effects_preserved；新 repair task 進新 revision，不再靠 lease expiry 卡住。

## REQ-AES-099

SBB Decision proof 強化：output_digest 必須等於 canonical decision body digest；候選必須具 name/disposition/fit_gap/why_or_reject；consumer task 在 DAG，source refs 存在；Compiler PACK03/04 消費 decision_id+output_digest。

## REQ-AES-100

JIT trigger/evidence 防偽：strict trigger 必須精確等於 structured features 派生集合與 trigger_basis；INVOKED raw/consumption receipt 必須有正確 kind/capability/producer/consumer/task/digest/effect/output artifact hash；tamper artifact digest fail closed。

## REQ-AES-101

TRC 真實消費收據強化：probe 必須 returncode=0、observed_version=pin、executable_sha256 對齊；consumer receipt 必須 kind=AES_TOOL_CONSUMPTION_RECEIPT、exit=0、command 非空、input_digest=probe output_sha256；registry errors 必使 loop audit FAIL_CLOSED。

## REQ-AES-102

EDL r12 paired runner：D5 任意 authorized_change_ref 放行降級與 D6 oracle outcome 對調先前 RED；修後 after green；same_oracle 由 before/after run manifest oracle_digest 相等計算；regression_failures 動態計算，cost/tokens NOT_MEASURED、wall_seconds 為實測秒數（>=0）。

## REQ-AES-103

文件/版本漂移修補：AGENTS/README/AMBP r12 現行 plugin bindings、toolchain r12、授權 r14/CR029、計數/pytest 狀態一致；移除候選/UNIMPLEMENTED/PLANNED/runtime 缺口與舊 r10 路徑殘留。

## REQ-AES-104

AMBP r12 全量編制：106 REQ / 119 DAG / 177 AC；新增 REQ-093..106/T106..T119/AC-156..177；四 Blueprint/OpenSpec/bundle/CR/auth/SBB decisions 重建；r10/r11 歷史 artifact 不改寫。

## REQ-AES-105

Full-scope acceptance r12：v2 scope full universe、22 new exact cases 真實執行 raw/ledger/binding、獨立 FSAR ACCEPT、FULL_SCOPE_ACCEPTED、Mission Gate E2E 以 trusted registration 得到 MISSION_ACCEPTED+idempotent reuse。；FSAR ACCEPT 後 finalize 必須核對外部 trust anchor 與 review seal（review_digest/raw_sha256/reviewer context）；snapshot_digest 必須等於 anchor 釘住之 MANIFEST digest。

## REQ-AES-106

版本封裝與交付：AES 0.11.0/r12；lock/profile/plugin-dist/release ZIP/install/LKG/manifest/secret scan/pytest/PA/CKRS/loop audit 全更新；推送 main/tag v0.11.0/Release/readback/CI；歷史 tags/bytes immutable、ruleset 不改、optional 非阻斷。；release／plugin-dist／ZIP 與 evidence inventory 受外部 trust anchor pin 防止候選同步重封；anchor 檔案不得位於被驗 root 內。

## REQ-AES-107

版本與綁定真實性：v1.0.0/r13 必須建立 product、AMBP、4 個外掛、plugin-dist、ZIP bytes、commit/tree、toolchain 的單一版本矩陣；label、metadata、bytes、runtime 必須一致；AES doctor 必須檢查 live PA/CKRS 綁定，不得以 metadata cache 或舊 ZIP 冒充新版；CKRS 0.6.0/0.7.0、Compiler 0.5.0、FDE 0.4.0 的版本裁決須有 Owner CR 與實體證據，不一致即 BINDING_MISMATCH/HOLD；r12 的 277 passed/2 skipped 與 106 outcomes 只可作 lineage，不得冒充 v1 驗收。

## REQ-AES-108

薄控制面單一主權：最終 v1 保留一個 Native Codex 引擎、雙核心（CKRS/PA-ASES）、三個功能外掛（CKRS、Blueprint Compiler、FDE Stack）、單一 aes-joint profile family；不得新增第四外掛、第四 runtime、第二 planner/scheduler/daemon、第二 Goal/Plan ledger 或第二 canonical writer；Main 是唯一 merge/state/effect 授權者，所有子代理只讀或於互斥 write scope 工作。

## REQ-AES-109

Owner 原意重建（OIRP v1.0）：必須保存原始 Owner 對話與附件的逐條來源、角色（explicit/inferred/missing/conflict/rejected/delegation）、supersedes、sha256、定位；提供 Native Direct、Contract Projection、Delta Revision 三條增量路徑與五種編譯邏輯路徑；AI 建議、研究報告與討論中模型回答不得升格為 Owner 明示；來源缺失必須 HOLD，不得補寫。

## REQ-AES-110

研究就緒（RRR）與 CKRS v1.0：正式 AMBP 之前必須有獨立、同 subject/digest 的 RRR；研究 Task 必須走強制 CKRS/AIKD/Knowledge Search 宣告、O0–O8 自適應 DAG、來源階層與 EvidenceSpan、負面發現保留；10 卷 242 SRC 必須逐源有 evidence locator、語義 disposition、適用/拒絕理由；原始 AIKD ZIP/NRTV、45 REQ、32 漂移與 242 語義不得以機械索引假充 PASS；`LIMITED`/`INSUFFICIENT` 必須如實保留。

## REQ-AES-111

共享 SBB 設計與執行選型：一份 decision record 同時服務 Compiler 設計（PACK03/04）與 FDE Execute/TRC（tool realization），須有相同 decision_id、output_digest、reuse validity、freshness/expiry、選型階梯、candidate fit-gap/why-reject、owner/consumer；不得另造第二套 SBB registry；未授權不得安裝，熟悉工具不可靜默替換，候選工具需具名評估、授權、probe、實際 consumer receipt 與回滾。

## REQ-AES-112

AMBP 2.0 完整編譯：Blueprint Compiler 必須以 canonical OpenSpec 產出標準四 PACK、dag.tsv 與 discovery.json（bundle 六 payload、schema_version=1、scope_state=OPEN 才可施工）；支援 CREATE/COMPILE/REVISE、delta、RCA 重編、向後匯入、受影響案例/任務、domain profile 與通用核心；需求↔DAG↔驗收↔來源雙向 traceability 零孤兒；bundle digest/content_digest、member sha、revision/ref 驗證 fail-closed；本升級不得將現行 78 個工作包/130 REQ 等結構義務縮成摘要。

## REQ-AES-113

分層審查與准入（RRR→ABAR→FSAR）：RRR（研究）、ABAR（施工前藍圖 12 軸）與 FSAR（施工後全量）必須獨立角色、獨立收據、獨立 gate，不得互相冒充；Reviewer 必須 fresh context、read-only、不得自我修補、不得持有終態權；每個 review 必須綁定 subject/snapshot/plan/revision digest；過期審查、來源變更、scope 變更必須失效並重審；review 不得因作者摘要而省略全量原文檢查。

## REQ-AES-114

指揮官與 Native PLAN LANE：Command 收斂為 Thin Mission Contract Adapter，不常駐 Super-Agent；Native Codex Goal/Plan/subagent/worktree/resume 為唯一宿主；PLAN LANE 只產生提案與 JIT planning capability，不寫 canonical；任何 mission 同時間僅一個 ACTIVE Plan revision，需 CAS/expected_revision/base_digest；最多 3 個 active children，工作範圍/工作樹/時間重疊需檢查；不得以腳本假造 Native Plan 完成度。

## REQ-AES-115

Mission 終態唯一：只有 orchestrator.verify_accept(MISSION) 可在完整證據、信任註冊、同 digest binding 下寫入 Mission ACCEPTED；RoundGuard.finish(ACCEPTED) 不得成為第二條 Mission terminal 路徑，必須以 terminal/scope guard 或單一 writer 修補；missions、mission_states、effects、effect_attempts 等表必須一致/交易化；無 binding 或 scope 不符回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；須有正負 live regression。

## REQ-AES-116

Plan 變更與失效擴散：plan revision 必須實作 earliest-affected-stage closure 或經 CR 的明確全域 fail-closed 規則；tickets/grants/leases 與 reviewer_receipts/acceptance_bindings 必須持久化 invalidated/stale 狀態並同步；保留已 applied effect、回報 UNKNOWN；不得只靠讀取時 digest 不符；子任務與跨域 handoff 必須有影響清單與重跑證；未受影響成果保留其 lineage，不得假性重跑或掩蓋影響。

## REQ-AES-117

Execute、Grant/Lease/Effect 安全：所有 effect 前必須檢查 current plan revision、current subject/tree、task scope、lane lease、fence/expiry、grant allow；子代理不共享可寫狀態；worktree/child 隔離與實際 host 證據須取得或誠實標 LOCAL/LIMITED；effect_id 穩定，NOT_APPLIED 最多重試一次，UNKNOWN 必須先 reconcile 才可前進；crash-window 與 recovery 必須有正負例；不得用 caller-supplied authorized_by 或 fixture 冒充授權。

## REQ-AES-118

FDE Stack v1.0 RCA/Assure/Deliver：RCA Specialist 以證據主導 R0–R3 有界根因深度，保存反證與 UNKNOWN；Assure 須整合 Oracle Lock、九道硬閘、exact-set、fresh review，並修正 A1（尾隨非摘要行被接受）與 A2（合法 decorated pytest summary 被拒）及回歸測試；Deliver 必須真封裝、真入口安裝、啟用、remote readback、rollback/LKG、SHA256SUMS 與 release grant；無真安裝/回讀不得宣稱 delivered/released；RCA 與 Execute/Assure/Deliver 不得交叉越權。

## REQ-AES-119

JIT 七個共用能力：Context、Skill、Harness、Trajectory、Tool Realization、Verification、Evolution 必須有最小可執行介面與 per-task exact-set 路由；每項須考慮 trigger_basis、INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY、consumer、consumption_ref、digest；Skill 採漸進揭露；Context 投影來源、版本、ACL、相關需求/驗收、預算；Trajectory/Harness 不得取代 Native scheduler；Evolution 只可重用有版本、expiry、positive/negative replay、實際 consumer 的 verified prefab，不得一次成功即通用或無界自我改寫。

## REQ-AES-120

工具、技術、選型與防降級 registry：v1 必須把全部具名工具/技術/框架/方法/標準/開源項目納入單一 registry，逐項 disposition=ACTIVE_REQUIRED/JIT_ON_DEMAND/CANDIDATE_EVAL/REJECTED/NOT_APPLICABLE/SUPPORT_ONLY，並註明 consumer、required_by、probe/consumer receipt、授權、rollback、版本/sha；必要工具不得降級為 optional、不得以未驗證 alias/腳本/fixture 替換、不得預裝未用工具；最小既有工具鏈（OpenSpec 2.4.1、mise、REA 7.2.0、zizmor、Node 24.24.0、Python 3.11.9、pytest 9.1.1、Git）必保持 8/8 qualified+consumed 或有 CR 替代。

## REQ-AES-121

治理、變更與收斂：建立單一 CR namespace/crosswalk、Owner 決策、影響分析、ABAR/Grant 輸入，不得複製第二 SBB/Plan/需求 SSOT；GitHub ruleset/required check identity 不改；CEE 固定 DESCRIPTIVE_ONLY，不得新增相對優勢 gate；作品授權、外部獨立評測、J5/宿主簽章維持非阻斷可選；治理不得膨脹成常駐新角色/新 daemon，不得以治理重量壓過交付；所有例外須具名 CR、scope、到期或回滚。

## REQ-AES-122

Native 宿主、無人值守與自主閉環：Goal/Plan/TASKS、子代理、worktree、resume、sandbox、auto-review 必須能在無人值守下沿 DAG 前進，遇到 HOLD/RCA/修補/重跑自動路由，達最大 3 輪/同根因 2 策略即停；須有真實 host/model/provider/sandbox/child/time overlap raw 或明確 host_authenticity_verified=false/LOCAL/LIMITED 邊界；不得以 Python worker、ZIP hash、fixture 或 caller 自報代宿主證明；resume 不重置 rounds/策略/UNKNOWN，中斷可續跑。

## REQ-AES-123

三項工程收斂與 CEE：COST_LATENCY、BOUNDED_REPAIR、ARCHITECTURE_COMPLEXITY 必須各有可量測契約、分母、原始資料與缺值規則（缺測=null/NOT_MEASURED，不得填 0）；CEE 僅描述性比較，需配對同任務/模型/預算/held-out 與 blind judge 才可報告；不得以論文數字或歷史 r12 結果冒充 v1 實測；本輪不建立 relative-superiority release gate；bounded repair 須量測回合/策略/UNKNOWN 回收率，複雜度須量測 runtime/角色/契約/重複 SSOT。

## REQ-AES-124

全量不縮水施工閉環：v1.0.0 必須在單一 Mission 的施工 LOOP 內完整落地所有 R0-01..18、E01..E12、K01..K12、BC01..BC12、FDE-01..12、CORE-01..12 與本 AMBP 全部 REQ；可依動態 DAG 分施工階段/波次解鎖，但任何階段不得以 MVP、sample、P0-only、研究稿、已後補、NOT_RUN 或 optional 取代最終全量交付；最終狀態必須所有 active outcomes 被 exact oracle/FSAR/Mission E2E 覆蓋，否則 HOLD 並交付缺口清單，不得宣告完成。

## REQ-AES-125

版本血緣、相容與歷史不變：保留 r12 106 REQ/119 DAG/177 AC 全文與 92 inherited outcomes；v1 新增 REQ/DAG/AC 用 additive ID，記錄 base bundle digest、parent evidence、遷移/相容策略；不得重寫已發布 tags、release ZIP bytes、歷史 evidence、外部來源與 archived 套件；舊 reader 對六 payload/未知欄位/舊 revision 的相容與遷移須有正負測試；v1 發佈物件/版本/回溯須有 rollback/LKG。

## REQ-AES-126

證據、宣稱與可驗證性：每個 PASS 必須有 executable code、exact test node、raw 輸出、subject/digest、時間/工具/環境、失敗與重跑紀錄；本地證據一律 TEST_ENV_ONLY、host_authenticity_verified=false；FSAR 獨立性 LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED；不得以文件數、pytest 綠燈、loop STRUCTURAL_PASS_ONLY、can_accept_mission=false 或摘要代替語義/宿主/質量證明；claim ceiling 與 CR_OPEN 必須隨每個交付物顯示。

## REQ-AES-127

秘密、權限與供應鏈安全：GitHub token 等憑證只能在記憶體使用，不得寫入 repo/log/argv/artifact；推送前 secret scan 必須 0 findings；最小權限、網路/資料邊界、依賴授權/SBOM/版本 pin、供應鏈異常拒絕與 rollback 須被測試；外部網路未授權時不得繞過，記錄 blocker 並安全重試；不得在 CI 改 ruleset 或以 read-only job 產生未授權副作用。

## REQ-AES-128

知識資產與上下文單一來源：AES-KB、Project Knowledge Workspace、Code Knowledge Graph、AI 教程抽取與 AIKD 必須遵循五層/single-source-of-truth、raw→structure→semantics→JIT 知識；知識項須有來源/版本/ACL/evidence span/retrieval route/consumer；Wiki/AIKD 不得取代 raw，不得假造 semantic pass；檢索路由與增量失效、負面發現、離線/在線失敗降級及存取控制須可驗證。

## REQ-AES-129

交付、封裝、安裝與遠端讀回：v1 交付必須建 delivery manifest、SHA256SUMS、版本化 plugin ZIP/GPT 包、完整 manifest 驗證、secret scan、CI/候選測試、Owner release grant；真入口 install/readback/rollback 與歷史 LKG 保留需有 raw；遠端交付以 GitHub commit/tag/Release/branch 的實測 readback 為準，repo/worktree 必須乾淨且不得覆蓋未授權遠端；執行目標 repo 的過程證據、產物與最終 AMBP 全數可追溯。

## REQ-AES-130

最終自檢與破壞性驗收：交付前必跑並留存 destructive-gap、來源反向、整合/升級回歸、飄移、需求覆蓋、工具/技術/選型/工作流/開源覆蓋與具名/防降級、可行性、單一 Owner、Native E2E 自主閉環、無人值守、內部衝突、阻斷/鏈路、治理過重審查；每項要有檢查器、正反案例、finding、severity、修補或明確 non-blocking 依據；0 blocking + fresh Reviewer ACCEPT + E2E ACCEPTED 才可交付；任何未解 P0 必須列阻斷與 HOLD，不得偽造完成。

## REQ-AES-131

PA runtime 可安裝化：PA-ASES Blueprint Compiler 0.6.0 與 FDE Stack 0.5.0（或後續新 SemVer；不得重用或覆寫歷史版本） 的每個可發布 plugin 套件（plugin-dist 與 release bundle/可安裝 ZIP/distribution）必須內含 canonical `src/pa_ases` runtime（或等價已核准 `runtime/pa_ases` / wheel payload）、`runtime.json` 必含 `kind=PA_ASES_PLUGIN_RUNTIME`、`plugin_version`、`build_revision`、`runtime_root`、`runtime_digest`（canonical runtime tree digest；不得用不相容的 runtime_tree_sha256-only schema）、完整 CLI entrypoint 與必要檔案；不得只含 plugin.json/skills/references。canonical plugin-dist 輸出固定 `plugin-dist/<plugin_id>.zip`（新 commit 取代 current pointer；歷史 git bytes/tags 不改），release bundle 可另存版本限定副本。乾淨暫存 HOME、非 workspace cwd、無 PYTHONPATH 或 sibling repo 時，從安裝 artifact 載入 pa_ases.{oirp_v1,compiler_v1,sbb_v1,fde_v1,assure_v1,delivery_v1} 必須成功；建置必須 deterministic、LF 正規化、固定 ZIP timestamp，且不得覆寫已發布歷史 ZIP。Owner=PA-ASES；AES 只消費。

## REQ-AES-132

child_runtime 決定性解析與 cache：AES child_runtime 必須依 `core/AES.lock.json` 鎖定的 child version/commit/tree/runtime_digest 與明確 root 優先序解析；禁止 reverse-lexicographic 或目錄名猜測命中舊 0.6.0/metadata-only cache。explicit env 指向無效或錯版 root 必須以 CHILD_RUNTIME_INVALID_ENV fail-closed；多個內容不同的 pinned candidates 必須以 CHILD_RUNTIME_AMBIGUOUS 拒絕；缺 runtime 或缺必要模組必須具名失敗；非 pinned root/ambient site-packages 模組必須拒絕或驅逐；同內容多份 cache 可接受，但不得混用不同 digest 或舊 tree。

## REQ-AES-133

CKRS production CLI consumption/__version__：CKRS 0.8.0 production CLI（或後續一致的新 SemVer） 的 register 與 實際命令必須註冊並消費 canonical `ckrs_runtime.knowledge_v1`（含 knowledge-v1 store/retrieval 路徑），不得只被 test 或 AES facade import。`plugin.json` version、runtime `__version__`、release manifest、ZIP 內 plugin.json 與 `version`/`capabilities` 讀回必須一致（0.8.0 或後續新 release 自身一致），移除 stale 0.6.x 斷言；舊 duplicate model 只能 deprecated 或委派，不得形成兩套 production 真相。

## REQ-AES-134

PA CLI canonical v1 consumption：PA-ASES production CLI/chain（compile、chain、execute、assure、deliver 對應路徑）必須消費 canonical `*_v1` runtime（oirp_v1、compiler_v1、sbb_v1、fde_v1、assure_v1、delivery_v1），並以 compiler_v1.validate_bundle_v1 / v1 receipt 做六 payload fail-closed 驗證；不得讓舊 oirp.py/compiler.py/sbb.py/rca.py/gate.py/deliver.py 成為未標示的第二套 production 真相。相容 wrapper 只能委派 canonical v1；import graph、CLI receipt 與production consumer 必須可證，不能只由 tests 或 AES facade 呼叫。

## REQ-AES-135

AMBP write_scope exclusivity + v1/tests scope：r16 additive tasks 必須按 owner/repo 排他：CKRS task 只可寫 AES-CKRS/**，PA task 只可寫 AES-PA-ASES/**，AES task 只可寫 AES/**（且須明確包含 v1/tests/**），AMBP/governance 與 validation 各自獨立 scope；不得再沿用 `src/aes; AES-PA-ASES; AES-CKRS; tests; plugin-dist; release` wide scope 讓 AES 合法吸收 child 實作。v1/tests 必須被至少一組 scoped task 明列；T209–T225 兩兩 scope 不得相同或目錄前綴重疊；checker 對重疊、越界、未列 v1/tests、owner mismatch 必須 fail-closed。active root AMBP/dag.tsv 的歷史 T138–T149 列可由 T218 收斂為 closure-only 單一 repo scope（指向 AMBP/r16/legacy-closure/Txxx.md），不得改動 AMBP/r14 immutable snapshot 的歷史 rows。

## REQ-AES-136

CR closure evidence 指向 child：不得再以 AES facade、舊 binding_v1、版本標籤或 AES-only tests 單獨關閉內鏈 CR；所有以 `src/aes/*_v1.py` 或 facade 為 closure evidence 的 CR 必須新增 additive closure amendment，把驗收指向 child canonical module、child production CLI consumer、child tests/receipts、installed-only E2E 與 child remote readback。保留 r14 CR 歷史列 bytes/status 不改寫，以新 CR-INNER-CHAIN-CLOSURE-01 與 amendment mapping 表達 superseding closure；未取得 child 證據前只能 OPEN/HOLD。

## REQ-AES-137

AMBP archive/active mirror 政策：AMBP/r14/** 是不可變歷史快照，必須保持 pinned baseline bytes（不得因 r16 修復而修改）；現行 active root AMBP/** 與 AMBP/r16/** 的共用 live 檔案必須 byte-identical。AMBP/MIRROR-SYNC.json 必須列 immutable r14 snapshot digest、active root/r16 mirror 檔案 hash pairs 與 policy；checker 驗 r14 未改、active pairs 相同、無未聲明 mismatch。歷史 CR rows 只能 additive append/accompanying amendment，不得重寫；mirror 不得再用修改 r14 README/CR 來製造一致。

## REQ-AES-138

binding_v1 installed cache/runtime hash/receipt：移除 legacy hardcoded `created-by-me-remote`/`ckrs-local` cache 路徑與空 HOME 仍 PASS 的 fail-open；binding/doctor 必須從官方 installed cache/marketplace 或明示 --cache 讀取實際 mount，驗證 pinned version、child commit/tree（dirty=false）、plugin tree digest、canonical runtime 檔案 hash（CKRS knowledge_v1.py、PA 六個 v1 modules 與 runtime.json digest）、package manifest、release receipt 與 archive sha256。missing、metadata-only、stale、tampered、ambiguous 或多 marketplace 必須 FAIL；無 installed cache 最多只能 DEVELOPMENT_ONLY/NOT_INSTALLED，不得 PASS 或當 release evidence。

## REQ-AES-139

installed-only non-workspace E2E：在乾淨暫存 HOME、非 workspace cwd、無 sibling AES-CKRS/AES-PA-ASES 與無 PYTHONPATH 的環境，只用官方或授權 installer 安裝四個 release artifact（AES、CKRS、Compiler、FDE）後，必須載入 AES facade 委派 installed child runtime、執行 CKRS production CLI、PA canonical CLI/compile/validate 與 delivery/assure 路徑；所有 loaded module 的 __file__ 必須位於 installed cache/plugin root，不得回退 workspace。缺任一 plugin/runtime 或命中舊 cache 必須 fail-closed；成功收據標 TEST_ENV_ONLY、host_authenticity_verified=false。

## REQ-AES-140

child-owned reproducible packaging/archive identity：CKRS 與 PA 的 canonical plugin-dist/<plugin_id>.zip 與 release artifacts 必須由 child-owned builder 產生，具 deterministic bytes、LF 正規化、固定 timestamp、完整 package manifest/report；PA runtime.json 使用 runtime_digest（不可 runtime_tree_sha256-only）；versioned release bundle 可另存 version/build-revision 限定檔名，但不得覆寫已發布歷史 ZIP/hash。release receipt 必綁 source_commit/source_tree/release_tag 與 canonical artifact sha/bytes：CKRS 欄位 plugin_tree_sha256/plugin_manifest_sha256/release_artifact{path,sha256,bytes}；PA kind=PAASESV1OwnerRuntimeReleaseReceipt、runtime_payload_sha256、plugins.<id>.{version,zip_sha256}，路徑 delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json。extracted archive tree（依明示 LF policy）必須等於 released plugin tree，cache/install 必須自 archive 解出且 identity 相符，不得以 repo dist 或 AES 重封 ZIP 冒充 child release。plugin.json、runtime/__version__、manifest 與 receipt 必須一致。

## REQ-AES-141

child remote publication/readback：CKRS 與 PA child repo 必須有明確且不含憑證的 approved remote/branch/tag 設定。取得另行 Owner release grant 後，把新 commit、immutable tags 與 Release assets 推送；harness 必須實際執行 git ls-remote 觀測 namespaced branch/tag，並實際讀取 Release asset bytes 驗 sha256/bytes 等於 local/package manifest（不得只信本地 JSON 的 status/boolean）。無 grant 時只允許 sealed remote-readback.json 明示 status=HOLD_NO_RELEASE、claimed_published=false、assets=[]、無 remote sha，且不得宣稱已發布；無 grant 卻有 published claim 必須 FAIL。憑證只由 helper 在記憶體使用，secret scan 0 findings。

## REQ-AES-142

docs/status sync：更新現行狀態文件（AES README/AGENTS/CLOSEOUT/HANDOFF 由 T224；active AMBP README 與 AMBP/r16 README 由 T219；CKRS README/AGENTS/RELEASE-STATUS/VERSION 由 T214；PA README/AGENTS/QUALIFICATION-STATUS 由 T212）使其準確描述 canonical v1 位置、installed runtime/packaging、版本、測試、限制與 TEST_ENV_ONLY 邊界；不得再稱 runtime 未實作、skills-only、legacy cache 或依賴 workspace。AMBP/r14 是不可變歷史快照，不得修改其 README/CR bytes；只可在 active root/r16 文件說明 r14 immutable 與 MIRROR-SYNC.json。歷史 release notes/evidence 以 additive errata/附註更新，不改寫已發布歷史 bytes；文件不得把 WIP、pytest 綠燈或版本字串當 release 完成。

## REQ-AES-143

anti-regression tests/harness：新增 required anti-regression suite，至少覆蓋 stale CKRS 0.6 cache、metadata-only cache、missing PA runtime、workspace-source/PYTHONPATH fallback、tampered hash、duplicate/ambiguous pinned trees、invalid explicit env、legacy CLI shadow production path、version-only upgrade、AES reimplementation/import bypass、wide/AES-child-mixed/overlapping T209–T225 write_scope、r16 active root/r16 mirror drift、r14 immutable snapshot drift、docs drift、dirty/untracked WIP、self-reported receipt、resealed forged subject、tampered remote asset/readback、missing remote readback 與 release-gate bypass 負例。Harness 對 committed HEAD baseline 必須先 RED/FAIL，對 synthetic fixed fixture 必須 GREEN/PASS；同包需正測 no-grant HOLD_NO_RELEASE 條件式 25/25 PASS。舊 stale 版本斷言與 LF reproducibility tests 必須修正，並納入 child full suite、AES v1 suite、CI/release gate 的 required 集合。

## REQ-AES-144

CEE/JIT/prefab shared-owner formalization：以 additive ADR/ownership matrix 與 AMBP/governance/OWNERSHIP-BOUNDARY.json、capability-placement.json 明定 cee_v1.py、jit_v1.py、prefab_v1.py 的單一 owner、canonical path、consumer、import 邊界與不複製規則。預設裁決：三者均為 AES control-plane shared harness，AES Owner 唯一擁有；CEE 僅 DESCRIPTIVE_ONLY 且不作 superiority/release gate；JIT/prefab 僅供 AES orchestration/round_guard/full_scope，CKRS/PA 不得 import 或複製 AES。若 Owner 以明確 CR 將 CEE 移回 Compiler owner，必須同次完成單一 canonical owner、consumer 改接、AES duplicate 移除與 tests/receipts，不得雙重 ownership。Import graph checker 與 ownership tests 必須證明決策，不留模糊 HOLD。

## REQ-AES-145

release gate anti-substance-bypass：release gate 必須 fail-closed 要求四元件 substance 證據：AES 控制面、CKRS、PA Compiler、PA FDE 各自 clean commit/tree、immutable tag、runtime/substance diff、child production consumer、full tests/receipts、reproducible package manifest、installed-only E2E 與（取得 release grant 後的）remote readback。任何只有 AES-only tests/自報、版本或 tag 標籤、plugin.json/README、metadata-only cache、archive 存在但無 consumer、dirty WIP、缺 child commit/package/install/remote receipt 均必須 BLOCK，不得寫成 PASS/ACCEPTED；gate 結果須有穩定 error codes 與 rollback/補件指令；CR-INNER-CHAIN-CLOSURE-01 未全關或 Owner HOLD 時不得自動 release。

## REQ-AES-146

WIP absorption without completion credit：committed baseline 固定 AES 1d64a46、CKRS 426ca61 （v0.7.0）、PA da459e5（Compiler 0.5.0/FDE 0.4.0）與 r14 bundle digest 4e0ae298...。工作區既有 dirty/untracked WIP 只能列為待吸收 patch 候選並映射到 r16 tasks，不得計為已實作或已驗收。施工必須從 clean branch/worktree 開始；dirty tree 或 untracked WIP 在 preflight 必須 FAIL。每一 WIP file 經 owner repo 重新套用、測試並 commit 後才取得 acceptance credit；不得以 stash/工作樹檔案存在、未提交版號或改寫歷史通過。

## REQ-AES-147

Owner 原意錨點可驗證攝入：PA-ASES OIRP v1 必須把 Owner 原始訊息保存為不可變、可重算的 IntentAnchor；每個 OWNER_EXPLICIT 錨點必須帶 source_kind=VERIFIED_OWNER_TURN、authority=OWNER_EXPLICIT、完整 verbatim_text、其 UTF-8 text_sha256、精確 locator（session/timestamp 或 turn index）、session_id、timestamp_utc、speaker=Owner 與外部 evidence（path、sha256、locator、session_id、turn_index）。evidence 必須命中 host/config 或不可變 raw transcript importer 預先釘選的 trusted evidence pin，不得由 ledger 自帶或自證；quote、sha、session、turn、speaker 任一不符即 fail-closed（INTENT_EVIDENCE_NOT_TRUSTED、INTENT_EVIDENCE_DIGEST_MISMATCH、INTENT_EVIDENCE_LOCATOR_INVALID、INTENT_EVIDENCE_SESSION_MISMATCH、INTENT_EVIDENCE_TURN_INDEX_MISMATCH、INTENT_EVIDENCE_SPEAKER_NOT_OWNER、INTENT_EVIDENCE_QUOTE_MISMATCH、INTENT_SOURCE_UNVERIFIED、INTENT_AUTHORITY_LAUNDERED）。合成、模型提示、推論或 AI proposal 不得標成 Owner explicit；缺 raw evidence 的歷史 r14/r15 或 legacy 輸入只能得 LEGACY_UNVERIFIED，不得回填假 Owner 證據；controller 提供的 required locators 必須全部有 verified anchor，缺任一即 CURRENT_OWNER_INTENT_MISSING。Ledger 必須 append-only 持久化，含 schema_version 與 canonical digest；重複或衝突錨點不得靜默覆寫；redaction 必須記錄欄位、原 range hash 與 policy；不得新增第四 runtime 或第二 canonical intent ledger。Owner=PA-ASES；AES/CKRS 只消費 JSON receipt。

## REQ-AES-148

需求原句→義務原子→投影帳本：每條 r16 新增需求必須以 PA-ASES OIRP/Compiler 的版本化 schema 提供 quote-bound lineage，不得再只有 {id,text}。OIRP 必須建 atoms[] 與 projections[]：atom 參照存在 anchor，quote 必須為 verbatim_text 的精確連續 substring（否則 INTENT_QUOTE_NOT_VERBATIM），並記錄 obligation_type、modality（MUST/MUST_NOT/SHOULD/MAY）、priority（Owner priority 與分析 severity 分欄）、authority 與 status（ACTIVE/SUPERSEDED/EXCLUDED；SUPERSEDED 必指 ACTIVE atom，EXCLUDED 必附 authority ref）。每個 Active atom 至少被一個 projection 覆蓋，否則 INTENT_OBLIGATION_UNMAPPED:<atom_id>。PRESERVED projection 的 downstream text 必須恰等於來源 atom quote 按序串接（只容許換行空白正規化）；額外矛盾句、新增義務或摘要改寫即 fail（INTENT_PRESERVED_CONTRADICTION、INTENT_SILENT_PARAPHRASE）。非 PRESERVED 必須明列 disposition、loss_descriptor{change_kind,drift_codes[],rationale,semantic_review_ref} 與 Owner authority ref；任何 modality、priority、strength、polarity drift 均需 Owner 核准且 drift_codes 必須完整，否則 INTENT_LOSSY_PROJECTION_UNAUTHORIZED、INTENT_DRIFT_NOT_DECLARED、INTENT_DRIFT_CODE_UNKNOWN；缺 semantic_review_ref 只能 NOT_PERFORMED/HOLD，不得自稱 PASS。研究推論或 AI proposal 可標 SYNTHESIZED/REVIEWED_INFERENCE/AI_PROPOSAL 加 decision_ref，但不得冒充 Owner explicit。Compiler 與 validate_bundle_v1 在 bundle 宣告 ledger ref/digest 時必須驗 ref 存在、digest 一致、PACK01/02 全原文與 atom/projection 對齊；需求物件必含 quote/atom/projection/authority 綁定。無 ledger ref 的舊 schema 只可讀為 UNVERIFIED_LEGACY，不得產生新的 ACCEPTED 或 VERIFIED receipt。Owner=PA-ASES。

## REQ-AES-149

語意差異與變更觸發重驗：PA-ASES 必須新增接受 base 與 new sources 的 semantic_delta（可由版本化模組提供；既有 delta_impact 可保持相容但只能 legacy ceiling），不得要求 caller 自行枚舉 requirement_ids 才發現變更。Semantic delta 必須自動比對 requirements added/removed/same-ID text_changed、acceptance expected added/removed/changed、turns added/removed/text-role-supersedes changed、non_goals added/removed，以及 production atoms/projections 的 quote/modality/priority/disposition 變化。任一語意變化必須產生 requires_recompile=true、受影響 task/AC 映射及依 DAG 的 downstream closure；changed requirement 缺 task mapping 為 INTENT_DELTA_TASK_UNMAPPED，缺 AC mapping 為 INTENT_DELTA_CASE_UNMAPPED，affected cases 空為 INTENT_DELTA_CASE_SET_EMPTY。REVISE 必須以 semantic delta 阻止 metadata-only、空 change 或同 ID 文字反轉逃過重編與 stale 化，並在新 PlanRevision/compile receipt 記錄 base/new digest、changed sets 與 affected closure。舊呼叫不得據以宣稱新狀態 ACCEPTED。Owner=PA-ASES。

## REQ-AES-150

Goal/Plan/Request 原意綁定：AES 控制面不得只驗 digest 或非空字串；validate_goal_card 與 orchestration.py 必須要求並核對 intent_ledger_digest、intent_projection_id，GoalCard objective 必須與該 projection 的 downstream text 完全一致，否則以 INTENT_LEDGER_DIGEST_MISMATCH、INTENT_GOAL_PROJECTION_TEXT_MISMATCH、INTENT_BINDING_MISSING fail-closed。plan_registry.py 的 PlanRevision 與 TaskSpec 必須持久化並綁定 ledger digest、projection ID、semantic delta digest 與受影響 case 集合；修訂必須使舊 acceptance/Oracle stale，不得接受過期或 SUPERSEDED revision（INTENT_PLAN_STALE、INTENT_BINDING_MISSING）。research_adapter.py 建立 ResearchRequest 時，question 必須是 ledger projection 或其明示 derived_from 投影並附 loss descriptor/authority ref；任意自填問句或無 authority 推導即 INTENT_REQUEST_UNBOUND 或 INTENT_LOSSY_PROJECTION_UNAUTHORIZED。缺 ledger 綁定的 legacy Goal/Plan/Request 只可標 UNVERIFIED_LEGACY，不得新發 ACCEPTED。AES 只讀 PA JSON receipt，不重寫 intent parser、不新增第二 plan/ledger 或第四 runtime。Owner=AES。

## REQ-AES-151

全範圍驗收、review、doctor 與交接的原意保真 gate：AES full_scope.py、stages_v1.py、cli.py、research_adapter.py 必須把 intent_ledger_digest、active atom coverage 與 projection text 綁入 scope contract、Oracle/receipt 與 execution evaluation；既有 exact outcome/case set 不得被誤作 semantic pass，objective/outcome statement 與 projection text 不一致或 ledger stale 必須 fail（INTENT_LEDGER_DIGEST_MISMATCH、INTENT_GOAL_PROJECTION_TEXT_MISMATCH、INTENT_OBLIGATION_UNMAPPED）。Review admission 必須新增 required intent_fidelity 軸，要求獨立 reviewer 對照 raw quote/atom/projection 與 semantic_alignment；未執行或證據不足只能 NOT_PERFORMED 或 INSUFFICIENT，不得由 caller self-declared flag 晉升 PASS；有 CURRENT_OWNER_INTENT_MISSING 或 active orphan 時不得 ACCEPT。aes doctor/runtime-status 必須報告 intent_fidelity: UNVERIFIED_LEGACY | VALID | FAIL；legacy 可讀但不得產生新 VERIFIED/ACCEPTED。Handoff 必須自足 HandoffIntentCapsule（verified anchors/locator、active MUST/MUST_NOT、pending Owner decisions、freeze/candidate 邊界、projection/ledger digest）；只有連結、摘要缺原文或膠囊 digest 不符即 HANDOFF_INTENT_CAPSULE_MISSING 或 INTENT_LEDGER_DIGEST_MISMATCH。Owner=AES。

## REQ-AES-152

CKRS quote-bound 證據與語意軸消費：CKRS 必須以既有 knowledge_v1.EvidenceSpan 與 r5_contracts.semantic_alignment 消費 PA ledger 的 JSON 相容欄位（locator、start/end line、quote、sha256、atom/projection ref），不得在 production import PA runtime 或在 AES 重寫 CKRS 驗證。Validator 必須對 raw source bytes 驗 quote 為精確 substring、sha 與 span 一致，否則 DENY；缺 quote、hash mismatch、來源不存在或 volume 缺失不得以 ledger 自洽 sha 判 PASS。semantic_pass 不得由結構檢查或 caller flag 強制 true；無獨立 semantic review/excerpt 時只能回 NOT_PERFORMED 或 INSUFFICIENT 並附 basis，不得自稱語意真值。KnowledgeStore 與 CLI 必須提供 append-only 持久化與防覆寫：同 source_id 不同 bytes、payload 衝突、重播不一致必須拒絕或隔離，不得靜默覆寫；receipt 必標 TEST_ENV_ONLY、host_authenticity_verified=false 與 STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH 邊界。Owner=CKRS。

## REQ-AES-153

原意保真 required 回歸與突變測試：AES 必須新增可重跑的 intent-fidelity required suite（不是 advisory 或單次研究 script），覆蓋 RCA B01–B06 六個 baseline false-green 與至少 19 類 exact-error-set 負向 mutant，包括 forged Owner explicit、evidence sha/locator/quote/session/speaker 不符、self-consistent forged evidence 未命中 trusted pin、quote 改寫摘要、保留 quote 外加矛盾、MUST/MUST_NOT 弱化反轉或未證 loss descriptor、wrong/empty drift_codes、active atom orphan、superseded unknown、same-ID semantic delta unmapped、Goal objective drift/stale digest、current Owner prompt coverage missing、legacy r15 synthesized turn 冒充 Owner、handoff capsule/link-only drift 等；同包需保留 owner-authorized lossy projection 正對照與 verified roundtrip 正對照，避免 false deny。Harness 對 committed HEAD/r14 baseline 必須先呈現 named RED/FAIL，對修補後 fixture 必須 GREEN/PASS，negative mutants 必須全部被抓且 0 skip；不得改寫既有 Oracle 讓壞例變綠，不得把研究原型 candidate/intent_fidelity_v1.py 當產品安裝，所有 receipt 標 TEST_ENV_ONLY 與 host_authenticity_verified=false。Owner=AES。

## REQ-AES-154

端到端原意往返與 legacy 回溯稽核：在乾淨暫存 HOME、非 workspace cwd、無 sibling repo/PYTHONPATH、以授權安裝 artifact 的 installed-only 環境，必須完成 verified Owner prompt/redacted snapshot→IntentAnchor/Atom/Projection→GoalCard/PlanRevision/ResearchRequest→scope/Oracle/receipt→HandoffIntentCapsule→新 session 讀回的 round-trip，所有載入模組 __file__ 位於 installed root 且不依賴 workspace；任一環節 projection text、ledger digest、capsule 或 current-owner locator 遺失即 fail-closed。另須對 r14/r15 legacy 資料做唯讀 retro-audit：不得把 O-R15-01..03 或任何合成 prompt 回填成 Owner explicit，無原始 evidence 者一律 UNVERIFIED_LEGACY/HOLD，不得產生新 VERIFIED/ACCEPTED 或改寫歷史 bytes；r14 保留 PASS_TESTED 原狀，r16 新 AC 僅 PLANNED_FOR_CONSTRUCTION。所有 receipt 與跨 repo 證據均標 TEST_ENV_ONLY、host_authenticity_verified=false；缺 release grant 保持 HOLD_NO_RELEASE；不得新增 runtime/scheduler。Owner=AES。

## REQ-AES-155

Intent schema 版本化、遷移與 legacy ceiling：PA-ASES 必須為新 intent ledger/atoms/projections/semantic delta 提供 additive schema_version 與相容矩陣，驗證舊 reader×新 artifact、新 artifact×舊 reader、新 reader×舊 artifact、舊 reader×舊 artifact 四格行為；新欄位不得改寫既有 AES_V1_OIRP_LEDGER 欄位語意。Migration 必須是獨立 additive command/receipt（可由 python -m pa_ases.intent_migration_v1 或既有 CLI 薄委派進入），無 raw evidence 的 turn 只可 CANDIDATE_MIGRATED_NEEDS_OWNER 或 UNVERIFIED_LEGACY，永不自動升級為 OWNER_EXPLICIT、VERIFIED 或 ACCEPTED。舊 reader 讀新 artifact 必須顯式標 intent_binding_ignored=true 並降 ceiling；新 reader 讀舊 artifact 不得以預設值補出 verified。每格與 migration round-trip 需可重跑 receipt、行號/digest、rollback 指令與回復後 baseline RED/fixed GREEN 驗證；不得靠改歷史 bytes、覆寫 tag/ZIP 或改 Oracle 過關。Owner=PA-ASES。

## REQ-AES-156

Owner 決策溯源、凍結邊界與治理衝突：AES governance/control ledger 必須將 Owner 原話、Owner 決策/授權、AI proposal、review inference 與歷史權威分欄保存，不得以模型 prompt、研究建議、版本號或固定 gate 配額冒充 Owner 決策（INTENT_AUTHORITY_LAUNDERED、INTENT_DECISION_UNAUTHORIZED）。任何 lossy projection 弱化、反轉、義務新增、候選升格、freeze/candidate 狀態變更、版本或 release 宣告都必須有可追溯 Owner decision/CR ref；AI 不得自批。Owner correction、撤回或拒絕文字必須作為新 revision 事件，supersede 舊 active assumption 並觸發受影響 closure；衝突未決、重複 authority、owner repo 不明或 scope 重疊必須 HOLD/fail-closed，不得靜默擇一。r16 baseline 必須維持 r14 immutable、r15 frozen candidate 不改、r16 additive PLANNED_FOR_CONSTRUCTION；所有新 REQ/AC 的 Owner anchor 以 locator/hash 待綁 placeholder 表示，未經 T02 綁定不得標 OWNER_EXPLICIT。Final audit 必須驗 15 類自檢（destructive gap/source reverse/integration regression/drift/requirements coverage/intent fidelity/tool coverage anti-degradation/feasibility/single owner/native E2E/unattended/internal conflict/blocker linkage/governance weight/full-scope no-shrink），任何缺證只可 HOLD，不得以文件宣稱 PASS。Owner=AES。

## REQ-AES-157

AMBP r17 fail-closed 驗證器與不可變基線釘選：AMBP/r17/validation/validate_r17.py 必須以內嵌常數釘選 r14 tree digest 4810d96279cd1f74201db01e38ba4cb9622ac0ba68668bf7a33040340be5867f 與 r16 tree digest 17e7077e768fa0b9c474cbd24cfc5617e998474af0d9100c1b0e06a2962c1ba1，重算整棵樹並拒絕任何改動（即使同步重算 manifest）；必須逐筆驗 R17-SOURCE-MANIFEST.json、sources attachments 與 evidence bytes；必須以內嵌 pin 驗 OWNER-INTENT-ANCHORS.json，重算 anchor redacted text sha、locator/session/turn/speaker，與 sources turns 完整對應；bundle mission_id/revision/base_ref/target_ref/acceptance_ref/scope_ref/scope_state 必須與 sources 完全一致（防重算 digest 注入）；oracle-lock 每個 case 的 id/outcome/requirement/assertion/test_node 必須與 sources/acceptance 精確對應；trace 每一需求的 task/AC 集合必須與 task.requirement_refs 與 AC.requirement 權威 mapping 一致，涵蓋全部 r14/r15/r16/r17。任何缺口都要具名 fail-closed 且列入 negative harness。

## REQ-AES-158

AMBP r17 漂移修復、原意擴充與不可變血緣：r17 revision 2026.12.25-r17-fullstack-audit-remediated-construction 必須 additive 保留 r16 的 156 REQ/235 DAG/306 AC 全文與 r16 整樹 bytes；在 r17 產物中把 stale「12 negative mutants」／「12 類負測」修正為 21，不得修改 r16 原檔；full_scope_spec.json／scope 的 scope_revision 必須為 17，target/acceptance/authorization refs 指向 r17；R17-MIRROR-SYNC.json 列 r14/r16 tree digest、r17 blueprints/bundle packs hash parity 與 policy；Owner anchors 必須包含原 9 個 anchors 與本次 r17 Owner 訊息 O-R17-01，不得把 O-R15 合成 prompt 升格；證據需包含 r16 RCA 報告、兩份升級方案、gap register、26 CR map、r17 audit report/findings/gap register；保留 26 CR 與 78 planned AC。

## REQ-AES-159

AMBP r17 全量施工邊界與獨立結案：保留原 156 REQ/235 DAG/306 AC（含 78 PLANNED_FOR_CONSTRUCTION、53 個 planned test paths、26 OPEN CR）與 229 tools/30 ADR/89 workstreams 不縮水；r17 新增 REQ-AES-157..159 的 9 個 AMBP-level AC 須以實際測試與 raw receipts 證明 PASS_TESTED，同時不得把 r15/r16 產品施工 AC 升級；交付必須通過 self-check、negative mutants 全拒、targeted pytest、fresh independent adversarial review ACCEPT 0 blocking、secret scan 0，再 push 至 shw097-team/AES branch ambp-r17-20261225 並以 remote readback 證明 commit tree 相符；無 release grant 僅 HOLD_NO_RELEASE 且 TEST_ENV_ONLY／host_authenticity_verified=false。

