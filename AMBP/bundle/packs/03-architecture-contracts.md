# PACK03 · 架構、契約與宿主（AES）

## 組件

- **aes-joint profile**：core/profiles/aes-joint.json：M0–M4 路由、三輪上限、lane caps、fallback 與 claim 狀態（資料檔，不是 runtime）
- **AES CLI**：python -m aes：version/doctor/profile/host-probe/plan/round/strategy/effect/bind-ckrs-v050/cee/manifest；doctor --ckrs-root live readback
- **RoundGuard**：src/aes/round_guard.py：missions/rounds/strategies/effects/activations/goal_bindings SQLite 原子狀態；goal_key 反重置；ACCEPTED 綁 digest/evidence
- **Orchestration validators**：src/aes/orchestration.py：probe、GoalCard、ExecPlan DAG/toposort/write_scope、LaneMatrix
- **CKRS bridge**：src/aes/ckrs_bridge.py 僅 legacy 0.6.1 歷史 reader；src/aes/ckrs_v050_bridge.py 為現行 active read-only v0.5 bridge
- **PA-ASES bridge**：src/aes/paases_bridge.py：唯讀驗證 PA-ASES Blueprint Compiler bundle（AMBP）digest/成員
- **CEE module**：src/aes/cee.py：preregister/holdout/trial/descriptive evaluate；非 synthetic 需 telemetry+judge provenance；不作相對優勢宣稱
- **PA-ASES plugins**：外部唯讀工具鏈：blueprint-compile 0.3.4、fde-execute/assure/deliver 0.1.0
- **CKRS 0.6.1/v0.6.2 counterexamples**：tags/ZIP/receipts 保留作失敗反例；不作 active baseline
- **Activation registry**：RoundGuard activations + ckrs_full binding gate + M1 single_lane_reason；單一 active Goal/Plan＋replay idempotent＋衝突拒
- **CKRS v0.5.0 research run (active)**：現行 v0.5 OutcomeContract/JIT/report-audit/query-summary/delivery-manifest 結構 run；LOCAL_TEST_ENV_ONLY_STRUCTURAL
- **AES-PA-ASES**：frozen snapshot of PA-ASES main@8a9493e in AES_Workspace; PRODUCT_HOLD; engineering core input
- **AES-CKRS**：frozen snapshot of CKRS v0.5.0 rollback main@2ec7090 in AES_Workspace; research core input
- **CKRS v0.5 bridge**：read-only hash/receipt verifier for OutcomeContract/JIT/report-audit/query-summary/manifest
- **Goal binding registry**：SQLite goal_key → mission_id uniqueness preventing alias/reset of three-round budget

## 契約

- `core/profiles/aes-joint.json`：product_version=0.4.0／ambp_revision=2026.12.20-r4／ckrs=0.5.0＋tree 6fbabda；max_delivery_rounds=3、early_stop=true、reset_on_resume=false、strategies=2、shared active children=3
- `core/contracts/aes-orchestration.schema.json`：GoalCard/ExecPlan/LaneMatrix/HostCapabilityReceipt/ActivationReceipt/DelegationReceipt/CKRSBindingReceipt/OrchestrationState/CEEStudy 定義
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

## 宿主角色

- Native Codex (this host 2026-12-19)：唯一正式施工/驗收宿主；Goal 工具可用；native subagent spawn/send/wait/close 可用；無 native plan 工具→portable ExecPlan fallback LIMITED（PROBED_AVAILABLE_WITH_PORTABLE_PLAN_FALLBACK）
- Codex native Plan/update_plan：可選高階能力；本次 host 工具目錄未提供（MISSING_ON_THIS_HOST）
- Git (worktree)：隔離工作區/分支/回滾（VERIFIED_LOCAL_GIT）
- ChatGPT Chat/Work：非本次必要宿主；不宣已驗（LIMITED_NOT_TESTED）
- CKRS v0.5.0 (frozen snapshot / installed plugin)：OutcomeContract/JIT/search/evidence/report-audit/manifest；0.6.x 僅反例；結構 TEST_ENV_ONLY（VERIFIED_READBACK_0_5_0）
