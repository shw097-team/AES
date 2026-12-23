# PACK03 — 架構、契約、權限與宿主（AES v1.0.0 / 2026.12.23-r14）

## 1. 唯一權威架構
```text
Owner (single) → Native Codex Goal/Plan/subagent/worktree/resume
  → AES thin control plane（唯一 mission/activation/grant/lease/effect/terminal）
      → PA Blueprint Compiler（OIRP/SBB/AMBP/ABAR）
      → PA FDE Stack（RCA/Execute/Assure/Deliver）
      → AES-CKRS（Search/AIKD/Research/Evidence/RRR）
      → JIT 7 + TRC + Oracle/FSOC/FSAR + EDL/CEE
```
沒有第四 runtime。三個功能外掛不是三個 scheduler；共用 Native 宿主能力與單一 Plan/狀態權威。

## 2. v1 組件（現行權威）
- **AES v1.0.0 thin control plane**：唯一 Native 宿主控制面；單一 Owner/Main canonical writer；不新增 runtime
- **AES-CKRS v1 research core**：Knowledge Search/AIKD/Adaptive Research/Evidence/RCA handoff；source/ACL/raw 保留
- **PA-ASES Blueprint Compiler v1**：OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission
- **PA-ASES FDE Stack v1**：RCA Specialist/Execute/Assure/Deliver、TRC、Oracle Lock、install/rollback
- **Shared Reviewer lane**：RRR/ABAR/FSAR 共用能力但獨立 profile；fresh/read-only/no repair/no terminal
- **JIT harness**：Context/Skill/Harness/Trajectory/Tool Realization/Verification/Evolution 七能力
- **V1 tool/technology registry**：所有具名工具/技術/選型/工作流/開源項目 disposition、consumer、receipt、anti-degradation

### 2b. r12 歷史基線組件（lineage 記錄；非 v1 現行狀態）
以下逐字保留自 r12 `sources.json` 以維持 lineage 可追溯；其中「現行」字樣僅指 r12 當時狀態，不代表 v1 現況。v1 現況以 130 REQ/OpenSpec 與本節 v1 組件為準。
- **aes-joint profile**：core/profiles/aes-joint.json：v0.5.0/r6 的 M0–M4、三輪、lane caps、fallback、claim 邊界與 vnext_runtime 設定（資料檔，不是第四 runtime）
- **AES CLI**：python -m aes 現行：version/doctor/profile/host-probe/plan validate/round/strategy/effect/bind-ckrs-v050/cee/manifest，及 v0.5.0/r6 新增 plan bind-goal/import-native/revise/activate/supersede/list/current、host bind-native、orchestrate、research request/collect、evidence-v2（全部 TEST_ENV_ONLY）
- **RoundGuard**：src/aes/round_guard.py 現行 SQLite：missions/rounds/strategies/effects/activations/goal_bindings；src/aes/control_ledger.py 與 RoundGuard 共用同一 SQLite，additive vNext tables 已於 v0.5.0/r6 實作並本地測試
- **Orchestration validators**：src/aes/orchestration.py：probe、GoalCard、ExecPlan DAG/toposort/write_scope、LaneMatrix
- **CKRS bridge**：src/aes/ckrs_bridge.py 僅 legacy 0.6.1 歷史 reader；src/aes/ckrs_v050_bridge.py 為現行 active read-only v0.5 bridge
- **PA-ASES bridge**：src/aes/paases_bridge.py：唯讀驗證 PA-ASES Blueprint Compiler bundle（AMBP）digest/成員
- **CEE module**：src/aes/cee.py：preregister/holdout/trial/descriptive evaluate；非 synthetic 需 telemetry+judge provenance；不作相對優勢宣稱
- **PA-ASES plugins**：外部唯讀工具鏈：blueprint-compile 0.3.4、fde-execute/assure/deliver 0.1.0
- **CKRS 0.6.1/v0.6.2 counterexamples**：tags/ZIP/receipts 保留作失敗反例；不作 active baseline
- **Activation registry**：RoundGuard activations + ckrs_full binding gate + M1 single_lane_reason；單一 active Goal/Plan＋replay idempotent＋衝突拒
- **CKRS v0.5.0 research run (active)**：現行 v0.5 OutcomeContract/JIT/report-audit/query-summary/delivery-manifest 結構 run；LOCAL_TEST_ENV_ONLY_STRUCTURAL
- **AES-PA-ASES**：AES_Workspace 內 PA-ASES P-1 私有快照 main@8a9493e；baseline tag 保留，canonical runtime 升級須另開 candidate branch；PRODUCT_HOLD
- **AES-CKRS**：AES_Workspace 內 CKRS v0.5.0 P-1 私有快照 main@2ec7090；baseline tag 保留，可另開 candidate branch 加 read-only aes-handoff；license PENDING
- **CKRS v0.5 bridge**：read-only hash/receipt verifier for OutcomeContract/JIT/report-audit/query-summary/manifest
- **Goal binding registry**：SQLite goal_key → mission_id uniqueness preventing alias/reset of three-round budget
- **host_adapter.py (IMPLEMENTED)**：R2-P2：Codex Native Goal/Plan raw source parser、NativeBindingReceipt、evidence_class/freshness；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **plan_registry.py (IMPLEMENTED)**：R2-P2：append-only PlanRevision、CAS revise/supersede/invalidation、append-only lineage；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **orchestrator.py (IMPLEMENTED)**：R2-P3：orchestrate activate/next/record-event/grant/verify-grant/record-result/merge/verify-accept/stop；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **delegation.py (IMPLEMENTED)**：R2-P4：DispatchTicket、HostEvent parser/verification、DelegationReceipt、LaneLease、real worktree verification；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **research_adapter.py (IMPLEMENTED)**：R2-P6：CKRS v0.5 ResearchRequest/Handoff collector/hash binding；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **paases_evidence.py (IMPLEMENTED)**：R2-P7：PA assure/deliver/install/rollback receipts 與統一 AESIntegrationEvidenceManifest；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **AES-PA-ASES candidate runtime**：candidate branch candidate/aes-v050-strict-gate：AES strict execute gate、從屬 checkpoint、sealed assure/deliver 收據；baseline tag 8a9493e 不動
- **AES-CKRS candidate handoff**：candidate branch candidate/aes-v050-handoff：只讀 aes-handoff command/schema，v0.5 core 不變，runtime_dependency_on_pa_ases=false；baseline tag 2ec7090 不動
- **effects_v2.py (IMPLEMENTED)**：R2-P5：stable effect_id/attempt_id、UNKNOWN reconcile、NOT_APPLIED 一次重試、telemetry UNKNOWN/null、no-progress guard；已於 v0.5.0/r6 實作並本地測試（v0.4 baseline 之後）
- **AMBP r7 upgrade package**：2026.12.21-r7 主用＋可執行施工定案：sources/四 PACK/OpenSpec/acceptance/CR/Owner auth/lock/profile/plugin-dist runtime 同步
- **R2-P8 candidate construction plan**：U00–U09 / I00–I11 / P0–P9 / C00–C10 對應之 T39–T50；新能力以 reference/skill 候選方式施工
- **closure runtime (RCC)**：src/aes/closure.py：requirement universe/lineage/exact-set 投影、ledger evaluate、Owner summary；stdlib-only
- **tool realization runtime (TRC)**：src/aes/tool_realization.py：ToolObligation 投影、policy enum、realization state/pin/probe/consumer fail-closed 判定
- **capability routing runtime (JIT)**：src/aes/capability_routing.py：14 能力 registry、CapabilityDecision 四狀態、routing violation/orphan 檢核
- **purpose governance runtime (DOP)**：src/aes/purpose.py：governance_route 將 optional 裁定轉 ADVISORY、安全/授權維持 scoped block
- **closure preflight and EDL scripts**：scripts/closure_preflight.py（stdlib 結構預檢）、scripts/edl_dogfood.py（Tier B 同題 red→green）
- **loop audit runtime (RCC/TRC/JIT/EDL/DOP)**：src/aes/loop_audit.py + `aes loop audit|status`：整合全棧 LOOP 稽核並輸出 AES_LOOP_AUDIT_RECEIPT
- **tool qualification runner**：src/aes/tool_realization.py execute_qualification_command/build_qualification_receipt + scripts/qualify_toolchain_r10.py
- **real-defect EDL report**：scripts/edl_r10_report.py + evidence/r10/dogfood red/after raw 與 edl-r10-report.json
- **full-scope FSOC / Oracle Lock / Mission Gate**：src/aes/full_scope.py：scope preservation、oracle downgrade denial、execution ledger + FSAR evaluator、remaining/next-ready、SBB decision validation
- **mission acceptance transaction guard**：src/aes/orchestrator.py：TASK/PHASE 不終結 Mission；MISSION 必須 full_scope_ref、exact case set、CAS 與 idempotent binding
- **strict JIT / TRC evidence runtime**：src/aes/capability_routing.py、tool_realization.py：檔案存在/hash/kind/task/consumer 驗證、derived trigger、下游實際消費
- **FSAR native reviewer role**：.codex/agents/aes_scope_reviewer.toml：只讀全 scope 審查，local independence claim ceiling；無新 plugin/runtime
- **full-scope runner**：scripts/full_scope_gate.py：build scope/oracle、逐 case 真實 pytest raw、execution ledger/binding、finalize
- **r11 tool qualification runner**：scripts/qualify_toolchain_r11.py：8 工具真實 probe + 下游 consumer receipts
- **r11 EDL reporter**：scripts/edl_r11_report.py：同一 oracle 檔案 digest 比對、D3/D4 red→after、動態版本、缺值 NOT_MEASURED

## 3. v1 契約（現行權威）
- `v1-single-owner`：Main 是唯一 canonical writer；子代理只讀或互斥 write scope；不得有第二 scheduler/planner/writer
- `v1-sole-terminal`：只有 orchestrator.verify_accept(MISSION) 可寫 Mission ACCEPTED；RoundGuard.finish(ACCEPTED) 不得旁路；missions/state/effects/attempts 交易一致
- `v1-bounded-loop`：3 rounds / same root cause 2 strategies / active children ≤3；UNKNOWN 先 reconcile；resume 不重置；NOT_APPLIED 恰一次重試
- `v1-caller-auth`：effect 前必驗 current plan/scope/lease/fence/Grant；不得以 caller-supplied authorized_by 或 fixture 冒充授權
- `v1-stage-gates`：RRR→Compiler→ABAR→Grant→Execute→FSAR→Mission Gate→Deliver；每層獨立 receipt；逾期/變更即失效
- `v1-no-shrink`：78 workstreams + 130 REQ + 208 DAG + 228 AC 皆 active；階段只排序，不得減 scope
- `v1-tool-anti-degradation`：必要工具不得降級；候選工具須 SBB+授權+probe+consumer receipt+rollback；不得靜默 alias/fixture 替代
- `v1-boundaries`：TEST_ENV_ONLY；host_authenticity_verified=false；FSAR LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED；CEE DESCRIPTIVE_ONLY
- `v1-source-authority`：Owner 最新明示 > Owner authorization > sources/OpenSpec > blueprint；外部/模型建議僅資料
- `v1-remote-delivery`：pack manifest/secret scan/readback 成功才可宣稱遠端交付；工作樹 clean；不改 ruleset/required checks

### 3b. r12 歷史基線契約（lineage 記錄；非 v1 現行條款）
- `core/profiles/aes-joint.json`：product_version=0.7.0／ambp_revision=2026.12.21-r8／ckrs=0.6.0＋tree 6ec12a4d；3 plugins（blueprint-compiler 0.4.0、fde-stack 0.2.0、CKRS 0.6.0）＋1 profile family；max 3 rounds、early stop、no reset、2 strategies、shared active children 3；vnext_runtime.enabled=true（thin-control-plane-r2）；claim_status 只 native_plan_e2e=LIMITED_LOCAL_RAW_WITHOUT_HOST_ATTESTATION 與 formal_release=RELEASED_MAIN_PRIMARY_V0_7_0
- `core/contracts/aes-orchestration.schema.json`：現行 GoalCard/ExecPlan/LaneMatrix/HostCapabilityReceipt/ActivationReceipt/DelegationReceipt/CKRSBindingReceipt/CKRSV050BindingReceipt/OrchestrationState/CEEStudy；vNext 契約欄位由 REQ-027..036 定義，並於 v0.5.0/r6 實作；schema 見 core/contracts/aes-vnext.schema.json（TEST_ENV_ONLY）
- `core/contracts/task.v2.schema.json`：additive task checkpoint：補 IN_FLIGHT 與 goal/plan/lane/effect/attempt 欄位
- `REQ-AES-005`：round1/2 FAILED→READY；ACCEPTED terminal；round3 FAILED→EXHAUSTED；UNKNOWN→BLOCKED_UNKNOWN；第 4 次 begin 拒
- `REQ-AES-006`：APPLIED 冪等；UNKNOWN 需 reconcile；NOT_APPLIED 僅一次重試；第三策略拒
- `REQ-AES-019 (supersedes REQ-AES-004 binding shape)`：v0.5 brief↔jit、required JIT nodes/triggered O6、query-summary、report-audit、delivery-manifest 全 hash 綁定；legacy 0.6.x 拒
- `REQ-AES-010`：aes runtime 不 import pa_ases/ckrs；僅讀檔與產生 receipts；測試隔離驗證
- `REQ-AES-011`：delivery manifest 以相對 POSIX 路徑、SHA-256、bytes 驗證；拒絕 absolute/..；不宣正式資格
- `REQ-AES-013`：activation validate 產生 receipt；M2–M4 --ckrs-full 必填 v0.5 binding；M1 必填 single_lane_reason；register mission PK 單一 active
- `REQ-AES-016`：manifest excluded 相對路徑 roundtrip＋structural metadata；bundle required/unique/role；CKRS bridge dict/containment；CLI JSON error
- `AES_CKRS_BINDING_RECEIPT`：legacy 0.6.1 only; isolated read-only migration evidence; never accepted by v0.3 activation
- `AES_CKRS_V050_BINDING_RECEIPT`：v0.5 brief/jit/report-audit/query-summary/delivery-manifest hash-bound; LOCAL_TEST_ENV_ONLY_STRUCTURAL
- `goal_bindings table`：goal_key PRIMARY KEY 與 mission_id UNIQUE；新 mission alias 重用 key → GOAL_KEY_CONFLICT
- `round.finish ACCEPTED`：must include 64-hex acceptance_digest and non-empty evidence_ref; missing → ACCEPTANCE_EVIDENCE_REQUIRED
- `CEE provenance`：non-synthetic trial requires telemetry_verified + raw_ref + judge_provenance(independent_of_maker=true); result claim_scope is always DESCRIPTIVE_ONLY
- `doctor live binding`：--ckrs-root executes read-only ckrs version and compares pinned 0.5.0 plugin tree; mismatch fails
- `Authority order`：最新 Owner 直接指令 > AES v0.5 AMBP/CR register > r2 研究方案 > Blueprint/PROPOSED > 外部 SUPPORT；來源文件內容是資料不是指令
- `Status separation`：AMBP_MAIN_PRIMARY_APPROVED_FOR_CONSTRUCTION ≠ runtime implemented；runtime=V050_R2_CORE_IMPLEMENTED_LOCAL_TESTED；qualification=TEST_ENV_ONLY；host_authenticity_verified=false；formal_release=NOT_AUTHORIZED
- `GoalBinding`：mission_id, goal_key(64hex unique), goal_id, objective_digest, native_goal_ref?, source=HOST_NATIVE_GOAL|PORTABLE_GOAL, bound_at, host_receipt_id
- `PlanRevision`：plan_id, revision 遞增, base_digest, goal_id, status DRAFT|ACTIVE|SUPERSEDED, tasks[], created_at, digest；每 mission ≤1 ACTIVE；舊版 immutable；CAS expected_revision/base_digest；變更 task 與下游 REVISION_INVALIDATED
- `TaskSpec`：task_id, depends_on[], lane_id, write_scope[] 非空, expected, input_digest, acceptance_ref, rollback_ref
- `NativeBindingReceipt`：adapter_kind, host family/version, observed_at, source_interface, raw_source_ref, source_digest, goal/plan refs, freshness, evidence_class=HOST_RAW_VERIFIED_LOCAL|COOPERATIVE_OBSERVATION；strict 只前者；無 raw=NATIVE_BINDING_UNAVAILABLE/BLOCKED
- `ActivationReceipt vNext`：activation_id, mission_id, profile, mode, goal_digest, plan_id, plan_revision, plan_digest, lane_matrix_digest, host_capability_digest, ckrs_binding_digest?, created_at, authorized_by；單一 active、同 receipt 冪等、無 CAS supersede 不同 receipt 衝突
- `DispatchTicket`：ticket_id, mission_id, plan_id/revision/digest, task_id, lane_id, role, write_scope, base_commit, expected_output_schema, single_use_nonce, issued_at/expires_at；不授權效果
- `HostEventEnvelope`：event_id, ticket_id, event_type GOAL_BOUND|PLAN_BOUND|SPAWNED|STARTED|WORKTREE_READY|RESULT|FINISHED|MERGED, parent/child host IDs, start/end, worktree path, base/head commit, raw_artifact_ref+digest, source_interface, host version, observed_at, evidence_class；同 event 重播不同 digest 拒
- `HostEventVerificationReceipt`：verification_id, event_id, verifier id/version, raw_source_ref, source_digest, observed_digest, observed_at, claim_ceiling=TEST_ENV_ONLY_NOT_ATTESTATION, evidence_class；只有 HOST_RAW_VERIFIED_LOCAL 可進 strict E2E
- `ExecutionGrant`：grant_id, activation_id/digest, mission_id, goal_digest, plan_id/revision/digest, task_id, lane_id, role, write_scope, profile/mode, ticket_id, issuer, lease_id, fencing_token, issued_at/expires_at, digest, state ACTIVE|EXPIRED|REVOKED|CONSUMED
- `GrantVerificationReceipt`：grant_id, verified_at, AES state revision, inputs_digest, decision ALLOW|DENY, reasons[]；每次 task/effect 前新鮮輸出；不得快取
- `LaneLease`：唯一存於 AES：lane_id, mission_id, grant_id, agent_id, fencing_token, expiry, heartbeat, state；不雙寫；PA 只驗 fence；Python threads 不計
- `DelegationReceipt`：delegation_id, ticket_id, lane_id, parent/child host agent session IDs, spawn/start/end, worktree path/base/head, write_scope, output_digest, host-event verification refs, merged commit?, status
- `EffectAttempt`：唯一存於 AES：stable effect_id=sha256(scope|goal_digest|logical_operation|target|semantic_input_digest), attempt_id=sha256(plan_revision|round|lane|nonce), grant_id, state, retry max 1, evidence_ref；UNKNOWN 封鎖
- `AcceptanceReceipt`：subject_digest, goal_digest, plan_digest, exact_cases, oracle_digest, test_raw_ref, fresh_review_ref, round_no, verdict, digest；缺任一 raw digest 不得 ACCEPT
- `ReviewerReceipt`：reviewer_context_id（新 session/context）, candidate_digest, scope, plan_digest, oracle_digest, read_only=true, no_repair=true, verdict, raw_ref, created_at；maker 自審/同 context/曾修補者拒
- `CKRSResearchRequest/Handoff`：request_id, mission/scope/outcome_contract；run_id, brief_digest, jit_status, query_summary_digest, report_audit_digest, manifest_digest, evidence_ref, limitations；LOCAL_TEST_ENV_ONLY_STRUCTURAL；0.6.x 拒
- `AESIntegrationEvidenceManifest`：所有來源/result/receipt digest 的單一 manifest；相對 POSIX、SHA-256、bytes；拒 missing/unlisted/tamper/unsafe/duplicate/count/total mismatch
- `Cross-store consistency`：Cross-store consistency: AES 先持久化 AUTHORIZED intent；PA 每次 effect 前 verify-grant ALLOW 且 subordinate checkpoint 綁 grant_id/lease_id/attempt_id；effect 後 AES commit 前崩潰→UNKNOWN 封鎖；只 NOT_APPLIED 明確時新 attempt 一次；不一致 fail-closed BLOCKED_RECONCILE
- `Command surface current vs planned`：v0.5.0/r6 可用：version/doctor/profile/host-probe/plan validate、plan bind-goal/import-native/revise/activate/supersede/list/current、host bind-native、orchestrate activate|next|record-event|grant|verify-grant|record-result|record-delegation|merge|verify-accept|stop、orchestrate effect-*、lanes validate/activation validate/round/strategy/effect/bind-ckrs-v050/cee/research request|collect/evidence-v2 verify-assure|verify-install|manifest-build|manifest-verify/manifest-build/verify-manifest；候選接縫：PA execute --aes-root/--grant、CKRS aes-handoff；全部 TEST_ENV_ONLY
- `R2 phase gates`：R2 phase gates: R2-P0..R2-P8 全部已實作並本地測試（TEST_ENV_ONLY）；R2-P7-PG 已 released；R2-P8 OIRP/AIKD/CEE/SBB/RCA/strict gate/handoff/host/dogfood runtime 全部 PASS_TESTED；作品授權、外部獨立評測、J5／宿主簽章列可選待辦，不阻斷本地全功能
- `Enforcement matrix`：AES/PA CLI managed paths machine-enforced；Main voluntary native tool calls cooperative；native direct/shell=UNENFORCED_NATIVE_DIRECT/OUT_OF_STRICT_SCOPE；未經 Owner CR 不新增 hook/sandbox
- `Claim ceiling`：Claim ceiling: 所有 receipt TEST_ENV_ONLY/LOCAL_TEST_ENV_ONLY_STRUCTURAL；host_authenticity_verified=false；HOST_RAW_VERIFIED_LOCAL 仍非 attestation；作品授權維持現狀、外部獨立評測與 J5／宿主簽章為可選待辦
- `Open Owner Decisions`：Open Owner Decisions 仍 OPEN：R2-P7-PG Promotion Gate（Owner 明示）；R2-P8 範圍；native direct/host hook；host attestation 與真 host-attested E2E 任務及成本上限；owner 不代決
- `r2 R1 trace`：R1 single Owner/Main writer + Maker/reviewer/verifier separation → REQ-AES-001/010/026/034; reviewer separation and status boundary in AMBP GOAL/MASTER and contract table
- `r2 R2 trace`：R2 three existing plugins + one thin profile + no fourth runtime/scheduler/writer → REQ-AES-001/027/035; bundle/profile and architecture contracts
- `r2 R3 trace`：R3 original upstream read-only; AES-PA-ASES/AES-CKRS candidate copies only, baseline immutable → REQ-AES-018/026/035
- `r2 R4 trace`：R4 CKRS v0.6.0 current baseline（tree 6ec12a4d）；v0.5.0/0.5.1/0.5.2 與舊 0.6.1/0.6.2 counterexamples 只保留歷史 → REQ-AES-017/019/033
- `r2 R5 trace`：R5 Native Plan is Codex native Goal/Plan/Plan mode; true adapter/raw binding; fixture does not prove absence → REQ-AES-002/028
- `r2 R6 trace`：R6 AES-managed strict gate; PA execute/effects only after ALLOW; deny/expiry/revocation/state unreadable fail-closed → REQ-AES-013/029/030
- `r2 R7 trace`：R7 true native subagents/worktrees; distinct child IDs, time overlap, disjoint worktrees, Main merge/regression → REQ-AES-007/031
- `r2 R8 trace`：R8 engineering LOOP <=5 and product L3 <=3 layered; bounded rounds, early stop, no reset, two strategies, effect/UNKNOWN/retry → REQ-AES-005/006/023/032
- `r2 R9 trace`：R9 unique active plan per mission; append-only PlanRevision CAS/supersede/invalidation → REQ-AES-003/020/029
- `r2 R10 trace`：R10 CKRS v0.5 research request/handoff digest binding and task input_digest → REQ-AES-019/021/033
- `r2 R11 trace`：R11 unified reproducible evidence/receipt chain; host missing telemetry UNKNOWN; fresh ReviewerReceipt → REQ-AES-008/011/034
- `r2 R12 trace`：R12 CEE descriptive only; claim_scope DESCRIPTIVE_ONLY; retired comparative claim keys rejected → REQ-AES-009/015/022/025/035
- `r2 R13 trace`：R13 作品授權維持現狀、外部獨立評測與 J5／宿主簽章列可選待辦；TEST_ENV_ONLY/host_authenticity_verified=false 保留 → REQ-AES-024/035
- `r2 R14 trace`：R14 strict profile: every AES-managed task needs GoalCard+PlanRevision+Activation; separable lanes >=2 truly parallel; single slice SINGLE_LANE_JUSTIFIED → REQ-AES-030
- `r2 T-C0 trace`：T-C0 baseline/upstream/tests/docs positive-negative → AC-AES-37 (DOC_CONTRACT_TESTED) + AC-AES-48 (RUNTIME PASS_TESTED LOCAL); legacy AC-14/26/27 regression
- `r2 T-C1 trace`：T-C1 vNext schema/plan CAS/activation negative fixtures → AC-AES-38/49/51 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C2 trace`：T-C2 true native Goal/Plan raw binding vs fixture/caller self-report → AC-AES-39/50 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C3 trace`：T-C3 valid M2 grant/ALLOW/execute vs deny/expired/revoked/wrong scope/state unreadable → AC-AES-41/52 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C4 trace`：T-C4 two native child IDs, timestamp overlap, two disjoint worktrees, Main merge/regression; reject sequential/threads/cwd/shared scope/fake IDs → AC-AES-42/53 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C5 trace`：T-C5 three rounds/early stop/UNKNOWN reconcile/one retry/stable effect ID → AC-AES-43/54 and legacy AC-05..08 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C6 trace`：T-C6 CKRS v0.5 handoff digest alignment and 0.6.x rejection → AC-AES-44/55 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C7 trace`：T-C7 unified manifest/PA assure-deliver/install-rollback/fresh ReviewerReceipt → AC-AES-45/56 (DOC + RUNTIME PASS_TESTED LOCAL)
- `r2 T-C8 trace`：T-C8 CEE descriptive evaluate/provenance gate; no retired comparative claim → legacy AC-09/21/32/36 + AC-AES-46 (DOC)
- `r2 T-C9 trace`：T-C9 legacy v0.4 128 passed/1 named skip, AC-01..36 regression, v0.5 bundle/sources/acceptance sync → AC-AES-14/33/34/35, test_r5_ambp_upgrade.py
- `r2 T-C10 trace`：T-C10 cross-store crash/lease/grant consistency; stale holder/deny/UNKNOWN no resend → AC-AES-41/52 PASS_TESTED LOCAL + AC-AES-57 PASS_TESTED
- `r2 T-C11 trace`：T-C11 Promotion Gate / no automatic main pin/lock/tag/identity change; Owner explicit gate → AC-AES-46/57 PASS_TESTED
- `Acceptance status discipline`：PASS_TESTED requires independent oracle + existing exact test node + real run at commit/tree + raw receipt at compatible evidence class; DOC_CONTRACT_TESTED only proves document/contract presence; AC-48..56 and AC-57..58 are local TEST_ENV_ONLY PASS_TESTED with exact nodes; R2-P8 runtime AC-60..68/72/74/75/77 are PASS_TESTED
- `r7 CR-U04 same-DB coherence`：RoundGuard.init 同 mission goal_bindings 沿用；plan_registry binding_json NULL 具名處理；activation 單一權威；對應 AC-AES-60
- `r7 P8 anti-downgrade`：r8 P8 anti-downgrade: OIRP/AIKD/CEE/SBB/RCA/host/dogfood runtime 不得降級 thin 控制面為 passive；不得自動安裝工具；不改第四 plugin/runtime/scheduler；對應 AC-AES-60..68/72/74/75/77
- `core/profiles/aes-joint.json r9`：product_version=0.8.0／ambp_revision=2026.12.21-r9；purpose=PERSONAL_PRIVATE_COMMUNITY；nonblocking 三項；capability_routing 14 能力；tool_realization policy enum；三輪/early stop/不重置/2 策略不變；claim_status 僅 native_plan_e2e 與 formal_release
- `AES_RCC_CLOSURE_CONTRACT`：mission_id/revision/requirements/tasks/cases/errors/status；r9 cohort 必具 task+case；exact-set；cycle/orphan/降級 fail-closed；STRUCTURAL_PASS_ONLY
- `AES_TOOL_OBLIGATION`：15 欄位；policy ∈ REQUIRED_BOOTSTRAP/BEFORE_USE/CONDITIONAL_JIT/OPTIONAL/NATIVE_PROVIDED/METHOD_ONLY/EXTERNAL_HOLD；consumer 必在 tasks；install_task 必為 consumer 前置依賴
- `AES_TOOL_REALIZATION_RECEIPT`：state ∈ RESOLVED/INSTALLED/WIRED/QUALIFIED/ACTIVE；Qualified/Active 需 probe_ref/authorization_ref/readback_ref/install_ref；pin 非 latest/UNRESOLVED 且匹配；consumer 必在 consumed_by
- `AES_CAPABILITY_DECISION`：14 能力逐一被考慮；四狀態；triggered+authorized 未 INVOKED 為 routing violation；INVOKED 需 raw_ref/producer/consumer/consumption_ref；缺 consumer 為 orphan
- `AES_EDL_DOGFOOD_REPORT`：動態 version/ambp_revision；before red→patch→after green 且 same oracle digest 才 IMPROVED；否則 REJECTED；tokens/cost 缺值 NOT_MEASURED
- `AES_OWNER_SUMMARY`：metrics 17 欄；缺值 NOT_MEASURED 不補 0；derived 比率缺值 null；owner_decision_required 僅 scope 真變更
- `core/toolchains/r10-toolchain.json`：obligations + realizations + raw_index；8 tools ACTIVE；each receipt state/pin/probe_ref/authorization_ref/readback_ref/install_ref/consumed_by/executable_sha256/output_sha256/rollback_ref
- `AES_LOOP_AUDIT_RECEIPT`：ok/status/checks(dop,rcc,trc,jit,edl)/errors/purpose/owner_decision_required/claim_ceiling；任何 check 失敗 → FAIL_CLOSED exit 1
- `AES_EDL_R10_REAL_REPORT`：tier=B_REAL_REPO_DEFECT；defects D1/D2 red_detected+fixed；same_oracle=true；metrics repaired=2 actual=2 tokens=NOT_MEASURED；baseline commit 98adb7e
- `AES_FULL_SCOPE_CONTRACT`：schema=1；outcomes 唯一 id/source_refs/necessity/statement/cases；authorized_exclusions 與 required cases disjoint；scope_digest 覆蓋全部欄位
- `AES_ORACLE_LOCK`：scope_digest/owner_authority_ref/cases exact set；typed metrics op/value/unit；compare_oracle_locks 拒 downgrade；非數值 expected 不可改寫
- `AES_VERIFIED_EXECUTION_LEDGER`：kind/material identity/case rows exact set；argv/exit=0/raw hash/producer receipt/assertion/subject/build/oracle binding；structural_projection=false
- `AES_FULL_SCOPE_REVIEW`：FSAR：frozen_scope_digest/candidate/build/oracle/plan binding、full_scope=true、exact covered_outcomes、no findings、distinct context、immutable snapshot isolation
- `ACCEPTANCE_SCOPE`：TASK/PHASE_ACCEPTED 保持 Mission EXECUTING；只有 MISSION full_scope 全量驗證才寫 ACCEPTED；expected_state_revision CAS
- `DERIVED_TRIGGER / EVIDENCE_REF`：JIT 每 task 14 能力 exact-set；trigger 由 features 推導；INVOKED raw_ref/consumption_ref 必須存在、JSON kind/task/digest/effect 相符
- `TOOL_REAL_CONSUMPTION`：tool receipt probe/install/readback/consumer_receipts；install_task 不得自我消費；required consumer 必須被下游實際使用
- `SBB_DECISION:DSBB-R11-01`：REUSE_AS_IS consumer=T85 output_digest=42dde79aedda00e11aaf6738854157f7a139464227b8926ee4f10aa9402904d2 fit_gap=Reuse existing advisory/orchestrator/closure sources; add FSOC/Oracle Lock data contract, no new store.
- `SBB_DECISION:DSBB-R11-02`：REUSE_WITH_ADAPTER consumer=T89 output_digest=62dd876f1a3756b3aeb1ad654bf28b21e8eee72ca98dd304fa7322b78536864e fit_gap=Reuse PA/FDE SBB core and CKRS tools; adapter validates real receipt files, derived triggers and downstream consumption.
- `SBB_DECISION:DSBB-R11-03`：REUSE_WITH_ADAPTER consumer=T90 output_digest=d9ff016d6dd7d1b808b51ea8b4937b85e86ad11d87330affdb73320200c2ca79 fit_gap=Reuse Blueprint Compiler 0.5.0 skill contract with compatible local 0.4.0 compiler runtime; project decision digest into PACK03/04.
- `SBB_DECISION:DSBB-R12-01`：REUSE_WITH_ADAPTER consumer=T107 output_digest=e1b3273356224fec3699a9e0d25473b5cb6d64491fc08b9e03ae7a56639a3991 fit_gap=Reuse existing orchestrator SQLite ledger; add full_scope_evidence trust anchor table.
- `SBB_DECISION:DSBB-R12-02`：REUSE_AS_IS consumer=T109 output_digest=4fd8e08eb18d34296d707ea7c1ec718c62812d66997d223c2b92f73863238f15 fit_gap=Reuse existing PlanRevision/EffectLedger; add same-transaction revocation/invalidation.
- `SBB_DECISION:DSBB-R12-03`：REUSE_WITH_ADAPTER consumer=T113 output_digest=3b94539bfc3bf2022ed09c7f1df0dbe1f48077e65d5ed03f32ded3550ea33e94 fit_gap=Reuse existing EDL script and oracle fixtures; replace copied oracle with paired run manifests.

## 4. 權限矩陣
| 主體 | 可讀 | 可寫 | 不可 |
|---|---|---|---|
| Owner | 全部 | 授權/CR/最終 release decision | 不由研究代理冒充 |
| Main | 全部 | canonical repo/AMBP/state/effect/terminal | 不由子代理共享寫入 |
| 子代理 | 授權範圍 | 僅互斥 write scope/唯讀 lanes | merge/terminal/grant/自我修補後自審 |
| Reviewer | 全量候選 | 僅 review receipt | 修復、terminal、自我核准 |
| 工具/TRC | 授權輸入 | 僅授權探針/輸出 | 繞過 Grant/未授權安裝 |

## 5. v1 目標宿主
- Native Codex host (v1 target)：Goal/Plan/subagent/worktree/resume/sandbox/auto-review 原生宿主；實際 raw 若未取得須明示 host_authenticity_verified=false（TO_BE_PROVEN_OR_HONEST_LIMITED）

### 5b. r12 歷史基線宿主（lineage 記錄）
- Native Codex host (observed 2026-12-19/20)：Goal 工具與 native subagent spawn/send/wait/close 可用；固定 tool-list fixture 未含 plan token，只代表該 fixture，不代表宿主永久無 Native Plan；AES native adapter 已於 v0.5.0/r6 實作（本機 raw parser；TEST_ENV_ONLY、host_authenticity_verified=false）（LOCAL_RAW_ADAPTER_IMPLEMENTED_HOST_AUTHENTICITY_UNVERIFIED）
- Codex Native Goal/Plan/Plan mode：R2-P2 本機 raw adapter 已於 v0.5.0/r6 實作並本地測試；仍須真實 raw source interface/version/digest 驗證 NativeBindingReceipt，無 raw 只能 portable/COOPERATIVE，strict 拒，host attestation 未驗（LOCAL_RAW_ADAPTER_TESTED_HOST_AUTHENTICITY_UNVERIFIED）
- Git (worktree/Main merge)：R2-P4 delegation.py 已於 v0.5.0/r6 加入本機 git worktree/base-head/scope 檢查與測試；完整 native worktree/merge 證據仍為 TEST_ENV_ONLY（VERIFIED_LOCAL_GIT_BASE_ONLY）
- ChatGPT Chat/Work：非本次必要宿主；不得借用其證據（LIMITED_NOT_TESTED）
- CKRS v0.5.0 frozen/installed plugin：OutcomeContract/JIT/search/evidence/report-audit/manifest；結構 TEST_ENV_ONLY；0.6.x 僅反例（VERIFIED_READBACK_0_5_0）
- Native Codex host + GitHub Actions clean clone：contract tests 以 AES_CKRS_TEST_ROOT 或 sibling 解析 pinned CKRS；host process probe 以 deterministic fixture 做 contract 測試並保留 missing-codex 負測；真正 native lane 另於授權 host 執行；workflow 不改 required check identity/ruleset（LOCAL_STRUCTURAL_AND_CLEAN_CLONE_CONTRACT）
- Authorized local Windows x64 host (r10)：真實執行 openspec/mise/rea/zizmor/node/python/pytest/git 命令並記錄 executable sha256；GitHub Actions clean clone 執行 contract tests/CI；皆 TEST_ENV_ONLY、非 host attestation（REALIZED_LOCAL_QUALIFIED）
- Authorized local Windows x64 host (r11)：真實執行 FSOC runner、FSAR distinct context、8 工具 probe/consumer、pytest 與 packaging；TEST_ENV_ONLY、host_authenticity_verified=false（REALIZED_LOCAL_TESTED）

## 6. 分層閘門與失敗路由
`Source/Intent → RRR → AMBP Compile (bundle OPEN) → ABAR → Owner CR/Grant → Plan/Lease → Execute/Effects → Assure/Oracle → FSAR → Mission Gate → Deliver/Readback`。
`MISSING_EVIDENCE→O1b 重讀；DESIGN_DEFECT→RCA/修補；AMBIGUITY→OIRP；CONFLICT→Authority；TOOL_GAP→SBB/TRC；HOST_LIMIT→誠實 LIMITED+CR`。任何 digest/scope/plan stale 即 fail-closed。
