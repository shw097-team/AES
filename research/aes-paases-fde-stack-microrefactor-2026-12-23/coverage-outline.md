# AES-PA-ASES FDE Stack 微重構 R0 — Coverage Outline

## 主要來源與法位
- 主計劃：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`（2347 行；候選 `AES-R0-FDE-RESEARCH-2026.12.23-plan.1`；文件格式 PASS，研究／施工／Release FAIL-CLOSED，`claim ceiling=PLAN_ONLY`）
- 樣本／藍圖：`AES-PA-ASES FDE Stack_微重構升級藍圖.md`、`AES_v1.0.0_…_研究計劃.md`、`..._藍圖.md`、`AES v1.0.0 ..._討論.md`、前 3 回合 CKRS/BC/fullstack R0 報告
- 現況：AES main `6a11fa9…`；AES-PA-ASES main `cca5fbe…`；AES-CKRS main `1323841…`

## 覆蓋維度
1. original_intent / design_intent → Owner 單人、非工程背景、Native-first、自動化有限邊界
2. requirements / goals → FDE 四職責、FDE01–12、FDE-G01–18、FDE-T01–54
3. pain_points / root_cause → FDE-R01–18；OBSERVED vs HYPOTHESIS vs DESIGN_RISK
4. comparison → local FDE 0.2.0、mounted/cache 0.4.0、AES binding 0.4.0、Compiler 0.4.0/0.5.0 labels、PA CLI 0.1.0
5. counterevidence → HarnessTax、SpecEngineeringBench、LLM Wiki vs Raw、feedback/verification 論文、r12 A1/A2、COST_FAIL
6. recommendation → 保留四職責、AES 唯一 Grant/Effect、typed RCA、ABAR pre-grant、真入口/回滾、PLAN/TASKS
7. evidence / limitations → 78-file inventory、native subagents、search ledgers、strict audit、evidence axes、challenge

## FDE01–FDE12
FDE01 baseline；02 Native overlap；03 RCA routing；04 Grant/Lease/Effect/UNKNOWN；05 JIT Context/Native lane；06 SBB→TRC；07 Native Execute；08 Assure exact-set/parser A1A2；09 Fresh Review/ABAR/FSAR；10 Deliver/LKG/rollback；11 Prefab/CEE；12 whole-stack handoff。
