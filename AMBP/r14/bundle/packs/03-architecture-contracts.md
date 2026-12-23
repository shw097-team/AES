# PACK03 · 架構、契約與宿主（AES）

## 組件

- **AES v1.0.0 thin control plane**：唯一 Native 宿主控制面；單一 Owner/Main canonical writer；不新增 runtime
- **AES-CKRS v1 research core**：Knowledge Search/AIKD/Adaptive Research/Evidence/RCA handoff；source/ACL/raw 保留
- **PA-ASES Blueprint Compiler v1**：OIRP/SBB/四 PACK/六 payload/OpenSpec/ABAR admission
- **PA-ASES FDE Stack v1**：RCA Specialist/Execute/Assure/Deliver、TRC、Oracle Lock、install/rollback
- **Shared Reviewer lane**：RRR/ABAR/FSAR 共用能力但獨立 profile；fresh/read-only/no repair/no terminal
- **JIT harness**：Context/Skill/Harness/Trajectory/Tool Realization/Verification/Evolution 七能力
- **V1 tool/technology registry**：所有具名工具/技術/選型/工作流/開源項目 disposition、consumer、receipt、anti-degradation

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

## 宿主角色

- Native Codex host (v1 target)：Goal/Plan/subagent/worktree/resume/sandbox/auto-review 原生宿主；實際 raw 若未取得須明示 host_authenticity_verified=false（TO_BE_PROVEN_OR_HONEST_LIMITED）
