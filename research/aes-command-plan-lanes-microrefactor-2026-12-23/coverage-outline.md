# 指揮官／PLAN LANE／各審查 LANE R0 — Coverage Outline

## 權威計畫與基線
- 主計畫：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`（1500 行；`AES-R0-Core plan.1`；SHA256 `15d5410b…78f8`；狀態 FAIL-CLOSED）
- 基線：AES main `6a11fa9870a674c336712f65616215bf11c6e196`（0.11.0 / 2026.12.22-r12）；AES-PA-ASES `cca5fbe2…`；AES-CKRS `13238416…`

## 11 個必需維度
1. original_intent / design_intent：Owner 單人非工程背景、Native-first、薄 Commander、唯一 Native Plan、共用 Reviewer、避免重造輪子
2. pain_points：人工調度、長計畫漂移、局部完成冒充完成、HOLD 回流 Owner、角色權限漂移、成本/修復/架構複雜度
3. requirements / goals：CORE-01..12、G01..18、TT-01P..18N、CR-01..22、6 research gates、3 成果成熟度
4. comparison：Thin adapter vs 常駐 Commander；Native PlanRevision vs 第二 Planner；共用 Reviewer capability vs 多重 Runtime；現有 runtime vs 候選 profile
5. root_cause / counterevidence：11 條根因樹、現行程式實測（含 RoundGuard 終態缺口、全量失效、無 RRR/ABAR、no persistent invalidation、host 自報）；外部 2026-11-01+ 研究與反證
6. evidence / limitations：142 檔 inventory、3 原生唯讀子代理、2 search ledgers、strict audit、evidence-verify/challenge、manifest；全部本地 TEST_ENV_ONLY

## CORE-01..12 DAG
CORE-01 無依賴 → 02/03/05 → 04(02,03) / 06(03,05) / 07(03,06) / 08(05,07) / 09(02,04,05) / 10(03,04,08) / 11(05,09,10) → CORE-12(01–11)。

## 現行 repo 快照
- `plan_registry.py` / `control_ledger.py`：單一 ACTIVE PlanRevision、CAS revise、partial unique index；但 revise 全量撤銷 tickets/grants/leases/results，缺局部 invalidation。
- `orchestrator.py`：TASK/PHASE/MISSION 驗收、唯一 Mission terminal 方法；`full_scope.py`：r12 FSAR、FSOC、Oracle Lock、pre/post digest。
- `round_guard.py`：3 輪、2 策略、UNKNOWN/NOT_APPLIED、early stop；**但 finish(ACCEPTED) 可於任何 acceptance_scope/binding 寫自身 missions.state=ACCEPTED，與 AGENTS「RoundGuard.finish 不得第二終態」衝突**。
- `.codex/agents/`：僅 `aes_scope_reviewer.toml`（FSAR）；`src/aes` 無 RRR/ABAR label / schema / module；`tests/test_core_lane_admission.py` 不存在。
- `capability_routing.py`：14 capability 路由；`host_adapter.py` / `delegation.py`：raw parser 與 local receipt；無真實 host attestation。
- version/cache：AES local/mounted 0.11.0 metadata 相同；PA local plugin-dist 0.4.0/0.2.0 vs AES label 0.5.0/0.4.0；CKRS mounted 0.7.0 vs pin 0.6.0 `BINDING_MISMATCH`；PA `compiler.py` pre-existing dirty。
