# PACK03 · 架構、契約與宿主（AES）

## 組件

- **AES v1.0.0 thin control plane**：唯一 Native 宿主控制面；單一 Owner/Main canonical writer；不新增 runtime
- **AES-CKRS v1 research core**：Knowledge Search/AIKD/Adaptive Research/Evidence/RCA handoff；source/ACL/raw 保留
- **PA-ASES Blueprint Compiler v1**：OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission
- **PA-ASES FDE Stack v1**：RCA Specialist/Execute/Assure/Deliver、TRC、Oracle Lock、install/rollback
- **Shared Reviewer lane**：RRR/ABAR/FSAR 共用能力但獨立 profile；fresh/read-only/no repair/no terminal
- **JIT harness**：Context/Skill/Harness/Trajectory/Tool Realization/Verification/Evolution 七能力
- **V1 tool/technology registry**：所有具名工具/技術/選型/工作流/開源項目 disposition、consumer、receipt、anti-degradation
- **PA-ASES installed runtime payload**：Compiler/FDE plugin 內的 canonical pa_ases runtime、runtime.json 與 deterministic build/release；AES 僅委派消費
- **CKRS production knowledge CLI**：CKRS 0.8.0 runtime 中註冊並消費 knowledge_v1 的 production command；非 test-only
- **R16 release-integrity gate**：AES fail-closed release gate；驗四元件 child substance、package、installed-only E2E 與 readback
- **R16 shared-harness ownership register**：CEE/JIT/prefab 的單一 owner、consumer、import boundary 與不複製規則
- **PA-ASES Intent Fidelity OIRP/Compiler**：IntentAnchor/IntentAtom/IntentProjection/SemanticDelta/trusted-pin 的唯一 canonical owner；AES/CKRS 只消費 JSON receipt。
- **AES Intent Binding & Fidelity Control Gates**：GoalCard/PlanRevision/ResearchRequest/full_scope/review/doctor/HandoffIntentCapsule 控制面綁定與 fail-closed gates；不重寫 PA 語意 parser。
- **CKRS EvidenceSpan Boundary & Persistent Store**：raw content-addressed/append-only store、EvidenceSpan quote-bound 消費、semantic_pass 不強制 true；不跨 runtime import PA。
- **AMBP r16 Self-Check & Negative Harness**：驗 159/238/315、r14/r16 tree pins、r16 lineage、r17 修正、planned status honesty、anchors、scope/ownership、bundle/scope oracle 與 21 類負測。
- **AMBP r17 Fail-Closed Audit Validator**：r17 validation/validate_r17.py；釘選 r14/r16 樹、驗 evidence/source/attachments、anchor pin、bundle/oracle/trace exact parity。
- **AMBP r21 admitted construction baseline**：additive full-quantity construction blueprint; carries r20 159/238/315 and adds 24 REQ / 50 DAG / 126 AC; 43 source WPs fully mapped
- **Convergence receipt and tiered gate kernel**：affected graph/cache, incremental manifest, shadow router, telemetry; full backstop remains authoritative
- **Owner Policy Pack v1.0**：closed-schema single private Owner policy; 14 classes, 14 forbids, four exceptions, amendments, terminology map; policy_digest bound
- **AES_POLICY_DECISION_V1 chain**：append-only hash-chained policy decision receipts consumed by ticket/grant/effect/result/acceptance/closeout
- **RuntimePolicyEnvelope / Dynamic Harness**：per-step effective tool/policy surface, attenuating delegation, egress/sandbox, host action gate (WP-JH-01)
- **RuntimeFeedbackEnvelope / RepairTicket**：deterministic receipt-first feedback, curated generated-test findings, residual receipts, regression ratchet (WP-JF-01)
- **AES_LOOP_POLICY_V1 / AES_STOP_DECISION_V1**：sealed mission stopping policy and dual-track stop decisions with compound budget reservation (WP-JS-01)
- **Full implementation closure gate**：FINAL-FULL-CLOSE requires G0-G5 and 43/43 WPs implemented/tested; partial acceptance prohibited

## 契約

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
- `R16-pa-runtime-packaging`：Compiler/FDE 可發布 plugin 必須含 canonical pa_ases runtime、runtime.json 版本/digest 與完整 entrypoint；deterministic 新檔名且不動歷史 ZIP。
- `R16-child-runtime-deterministic`：child_runtime 只能依 lock pin 與明示優先序選 root；stale/metadata/invalid env/ambiguous/ambient 全部 fail-closed。
- `R16-production-consumption`：CKRS CLI 必須消費 knowledge_v1；PA production CLI/chain 必須消費 *_v1；test/facade-only 或影子第二真相不得通過。
- `R16-write-scope-exclusive`：每個 r16 task 只寫單一 owner/repo scope；v1/tests 必須明列；重疊、越界、owner mismatch 或 orphan 全部 fail-closed。
- `R16-cr-closure-child`：CR closure 必須指 child module/consumer/tests/receipts/installed E2E/readback；歷史 CR bytes 不改，以 additive amendment supersede。
- `R16-mirror-sync`：active root AMBP 與 AMBP/r16 mirror 共用檔案 sha256 byte-identical；r14 是 immutable snapshot（以 baseline commit + 全檔 hash 驗證不可改）；MIRROR-SYNC.json 宣告 r14 baseline/hash 與 active root/r16 hash pairs。
- `R16-binding-installed`：binding/doctor 必須查 actual installed cache/marketplace、child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata-only 不得 PASS。
- `R16-installed-only-e2e`：clean temp HOME、非 workspace cwd、無 PYTHONPATH 時四 plugin 可執行；所有 loaded module 必須位於 installed root，receipt 為 TEST_ENV_ONLY。
- `R16-child-owned-release`：child builder 產生 deterministic LF archive；source/extracted/installed tree 一致；child remote refs/Release readback 等於 local，須另行 release grant。
- `R16-wip-no-credit`：committed HEAD 才是 baseline；dirty/untracked WIP 零完成信用、preflight FAIL，只能在 clean branch 重新實作/測試/commit 後驗收。
- `SBB_DECISION:R16-shared-owner-cee-jit-prefab`：預設 AES control-plane shared harness 單一 owner：CEE DESCRIPTIVE_ONLY、JIT/prefab AES orchestration consumer；CKRS/PA 不 import/copy AES；遷移至 Compiler 需明確 CR 同次完成單一 owner/consumer/duplicate 移除。
- `SBB_DECISION:R16-release-gate-anti-substance-bypass`：release gate 無 fallback：四元件 clean commit/tree/tag/substance diff/consumer/tests/package/install/readback 缺一即 BLOCK；AES-only、version-only、cache-only、dirty WIP、self-report 全拒，未全關不得自動 release。
- `r16-intent-authority`：只有 verified Owner anchor + 外部 trusted pin 可為 OWNER_EXPLICIT；synthesized prompt/O-R15 型文字只可 SYNTHESIZED/AGENT_PROMPT/UNVERIFIED_LEGACY；缺 current Owner locator 即 CURRENT_OWNER_INTENT_MISSING。
- `r16-quote-bound-projection`：Active atom quote 必須精確 substring；PRESERVED projection 必須精確 quote(s) 串接；lossy 必須完整 loss_descriptor/drift_codes/owner authority；不得 silent paraphrase。
- `r16-semantic-delta`：semantic_delta 自動偵測 same-ID requirement/AC/turn/non-goal/atom/projection 語意變更；unmapped task/case/recompile fail；空 REVISE fail。
- `r16-intent-binding`：GoalCard/PlanRevision/ResearchRequest 必綁 intent ledger/projection/digest；任意 objective/goal_digest/stale SUPERSEDED revision fail。
- `r16-intent-review-handoff`：full_scope/doctor/review 必驗 intent ledger coverage 與 intent_fidelity axis；handoff 必須有自足 HandoffIntentCapsule；link-only fail。
- `r16-ckrs-evidence-boundary`：CKRS store 必須 content-addressed/append-only；EvidenceSpan 對 raw archive 驗證；semantic_pass 不得由 structure/caller 強制 true；NOT_PERFORMED/INSUFFICIENT 保留。
- `r16-legacy-ceiling`：缺 trusted evidence 的 legacy 只可 UNVERIFIED_LEGACY；migration additive 且只候選；r14/history bytes 不得改。
- `r16-planned-status-honesty`：r15/r16 新 78 AC 全 PLANNED_FOR_CONSTRUCTION；唯有實作、正反測試、raw receipt、fresh review 後可升格；不得以文件/版本/摘要冒充。
- `r16-no-proposal-elevation`：AI 提案 SemVer/版本列車/gate/配額/baseline 必進 DecisionRecord 為 PROPOSED；無 Owner 核准不得進入 mandatory expected/Oracle。
- `r16-self-check-negative`：required 自檢與負測涵蓋 bundle/digest、r14/r15 immutability、全量、source reverse、scope/ownership、planned status、trusted anchor、CR linkage、tool/coverage、governance；任一 negative 未拒即 FAIL_CLOSED。
- `r17-immutable-baseline-pin`：r14/r16 必須匹配 validator 內嵌 tree digest；manifest 單獨重算不可繞過。
- `r17-source-and-bundle-parity`：evidence/source manifest/attachments/anchor/bundle metadata/oracle/trace 必須 byte/hash/exact-set 對齊；任何缺口 named fail-closed。
- `r17-drift-correction`：r16 stale 文字不改；r17 產生日誌與來源只使用 21 negative mutants 並使用 scope_revision=17。
- `r21-full-quantity-no-shrink`：29 convergence WPs + 14 policy WPs = 43/43 required; staging G0-G5 is sequence only; no MVP/sample/P0-only/optional removal; final gate requires all.
- `r21-single-owner-ai-delegated`：One human Owner; Main only canonical writer; AI makes engineering defaults under Owner preauthorization + policy pack; no pending-owner list.
- `r21-evidence-economy`：Affected-only/selective execution may shadow, but cache reuse is content-addressed, critical/unknown -> FULL, and fresh FSAR is never cached.
- `r21-family-severity-floor`：Same-family 2nd blocking escalates to RCA/class fix; protected severity classes never auto-downgrade; third same-instance patch blocked.
- `r21-policy-decision-chain`：AES_POLICY_DECISION_V1 hash chain binds policy_digest, input_digest, decision_id, rule_id, verdict and obligations; verify_grant is three-state.
- `r21-policy-forbid-wins`：forbid_list always overrides approval; four exception classes only; unknown/missing facts fail closed; thresholds remain null until G0 measurement.
- `r21-stop-dual-track`：Acceptance is decided only by outcome predicate; stop controller emits STOPPED/ESCALATED/DEGRADED/UNKNOWN, never ACCEPTED by budget/no-progress alone.
- `r21-host-not-enforceable`：No enforceable host hook => claim carries HOST_NOT_ENFORCEABLE; CLI-governed paths still issue receipts; hook crashes/timeouts deny.
- `r21-policy-shadow-separate`：shadow_router and shadow_pdp are independent per-class flags; OPA/Cedar/OpenFGA/Gatekeeper are CI/shadow differential or candidate only, never runtime dependency.
- `r21-tool-antidegradation`：Every named tool/tech/workflow has disposition, owner, consumer, acceptance, rollback and anti_degradation_rule; r20 229 items cannot be silently removed or downgraded.
- `r21-delivery-readback`：No success claim before manifest, independent ACCEPT, non-force push and remote readback; local evidence stays TEST_ENV_ONLY.
- `r21-forbid-typed-categories`：forbid_list entries require category in {ACTION,SEVERITY,AMENDMENT,CLAIM}; schema is closed; forbid always overrides approval.
- `r21-policy-facts-closure`：Every field referenced by policy predicates/conditions is declared in facts_model (including egress_class and audit_core_bypass); missing referenced facts route to INTERNAL_REMEDIATION/HOLD, never silent false.
- `r21-policy-calibration-null`：Policy budget caps, rolling window, escalation TTL/max-pending and activation_model tunable thresholds are null + PENDING_G0; fixed safety invariants (0/100%/0) are separate and immutable.
- `r21-policy-routing-map`：RUN_AUTO->ALLOW; STOP_FORBIDDEN->DENY_FORBID; ESCALATE_OWNER->ESCALATE_HOLD; INTERNAL_REMEDIATION->ESCALATE_HOLD/internal hold; BUDGET_OVERRUN is owner-facing ESCALATE_HOLD, not DENY_FORBID.
- `r21-receipt-family-separation`：AES_POLICY_DECISION_V1, CLAIM_RECEIPT_V1, AES_GATE_DECISION_V1, AES_STOP_DECISION_V1, RuntimeFeedbackEnvelopeV1 and CONVERGENCE_RECEIPT_V1 are distinct digest-linked families; missing family is fail-closed.
- `r21-closure-definitions`：ENFORCEMENT_CLOSURE means wrapper/host actually executed the gate step with receipts; ACCEPTANCE_CLOSURE means outcome predicate + claim receipt; neither implies the other.
- `r21-check-spec-policy-digest`：policy_pack_digest=SHA256(canonical policy pack); AES_CHECK_SPEC_V1.policy_digest=SHA256(policy_pack_digest||routing_digest||oracle_digest||severity_policy_digest); additive pin only.
- `r21-gate-policy-binding`：Every gate T282..T288 binds policy rule_id=R-023-TEST-GATE-RUN, class_id=DC-TEST-GATE-RUN, default_verdict=AUTO and admitted policy_pack_digest; missing/mismatch fails AMBP compilation/validation.
- `r21-policy-bundle-v1`：PolicyBundleV1 is the canonical compiled policy object binding admitted policy_pack_digest, gate rule/class/default values, activation_model and receipt families; WP-JH-01 consumes it and stale/missing bundle fails closed.
- `r21-amendment-cr-subtype`：Policy amendment is an additive CR subtype; task-flow writes to policy path produce FB-01 FORBID receipt; relax needs guardian+replay+plain-language notice, tighten/clarify auto and revert invalidates old grants.

## 宿主角色

- Native Codex host (v1 target)：Goal/Plan/subagent/worktree/resume/sandbox/auto-review 原生宿主；實際 raw 若未取得須明示 host_authenticity_verified=false（TO_BE_PROVEN_OR_HONEST_LIMITED）
