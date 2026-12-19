# PACK03 · 架構、契約與宿主（AES）

## 組件

- **aes-joint profile**：core/profiles/aes-joint.json：M0–M4 路由、三輪上限、lane caps、fallback 與 claim 狀態（資料檔，不是 runtime）
- **AES CLI**：python -m aes：version/doctor/profile/host-probe/plan/round/strategy/effect/bind-ckrs/cee/manifest
- **RoundGuard**：src/aes/round_guard.py：missions/rounds/strategies/effects 的 SQLite 原子狀態
- **Orchestration validators**：src/aes/orchestration.py：probe、GoalCard、ExecPlan DAG/toposort/write_scope、LaneMatrix
- **CKRS bridge**：src/aes/ckrs_bridge.py：唯讀驗證 CKRS 0.6.1 run gate 與 host receipts，輸出父子 binding receipt
- **PA-ASES bridge**：src/aes/paases_bridge.py：唯讀驗證 PA-ASES Blueprint Compiler bundle（AMBP）digest/成員
- **CEE module**：src/aes/cee.py：preregister/holdout/trial/evaluate（N/P/C/J interaction）
- **PA-ASES plugins**：外部唯讀工具鏈：blueprint-compile 0.3.4、fde-execute/assure/deliver 0.1.0
- **CKRS 0.6.1**：外部唯讀研究 gate：research-bootstrap/host-receipt-verify/research-closeout
- **Activation registry**：RoundGuard activations 表：mission_id PK、receipt_digest、mode、goal/plan/lane digests；單一 active Goal/Plan＋replay idempotent＋衝突拒
- **CKRS 0.6.1 research run**：v0.2.0 AMBP 更新之授權研究：host-activation-probe→research-bootstrap→2 唯讀子代理→gate receipt→JIT O0–O8→closeout（STRUCTURAL_ONLY_LOCAL_TEST）

## 契約

- `core/profiles/aes-joint.json`：max_delivery_rounds=3、early_stop=true、reset_on_resume=false、max strategies=2、shared active children=3、CKRS lanes 2–4
- `core/contracts/aes-orchestration.schema.json`：GoalCard/ExecPlan/LaneMatrix/HostCapabilityReceipt/ActivationReceipt/DelegationReceipt/CKRSBindingReceipt/OrchestrationState/CEEStudy 定義
- `core/contracts/task.v2.schema.json`：additive task checkpoint：補 IN_FLIGHT 與 goal/plan/lane/effect/attempt 欄位
- `REQ-AES-005`：round1/2 FAILED→READY；ACCEPTED terminal；round3 FAILED→EXHAUSTED；UNKNOWN→BLOCKED_UNKNOWN；第 4 次 begin 拒
- `REQ-AES-006`：APPLIED 冪等；UNKNOWN 需 reconcile；NOT_APPLIED 僅一次重試；第三策略拒
- `REQ-AES-004`：CKRS binding 檢 run_binding.files 全部 SHA、gate status ACTIVE/COMPLETED、host-activation/completion kind/phase/hash
- `REQ-AES-010`：aes runtime 不 import pa_ases/ckrs；僅讀檔與產生 receipts；測試隔離驗證
- `REQ-AES-011`：delivery manifest 以相對 POSIX 路徑、SHA-256、bytes 驗證；拒絕 absolute/..；不宣正式資格
- `REQ-AES-013`：activation validate → ActivationReceipt（+lane_matrix_digest）；register_activation mission PK 單一 active；round/effect begin 消費 activation
- `REQ-AES-016`：manifest excluded 相對路徑 roundtrip＋structural metadata；bundle required/unique/role；CKRS bridge dict/containment；CLI JSON error

## 宿主角色

- Native Codex (this host 2026-12-19)：唯一正式施工/驗收宿主；Goal 工具可用；native subagent spawn/send/wait/close 可用；無 native plan 工具→portable ExecPlan fallback LIMITED（PROBED_AVAILABLE_WITH_PORTABLE_PLAN_FALLBACK）
- Codex native Plan/update_plan：可選高階能力；本次 host 工具目錄未提供（MISSING_ON_THIS_HOST）
- Git (worktree)：隔離工作區/分支/回滾（VERIFIED_LOCAL_GIT）
- ChatGPT Chat/Work：非本次必要宿主；不宣已驗（LIMITED_NOT_TESTED）
- CKRS 0.6.1 gate (plugin cache)：授權研究/證據 gate；僅結構 TEST_ENV_ONLY（VERIFIED_LOCAL_STRUCTURAL）
