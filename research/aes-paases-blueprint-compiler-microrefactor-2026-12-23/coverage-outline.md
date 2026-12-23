# AES-PA-ASES Blueprint Compiler 微重構 R0 — Coverage Outline

## 主來源與法位
- 主計劃：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`（1316 行；候選 `AES-R0-BC plan.1`，文件格式 PASS、研究／施工 FAIL-CLOSED、`claim_ceiling=PLAN_ONLY`）
- 藍圖：`AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`、`AES_v1.0.0_…_藍圖.md`、`AES v1.0.0 …_討論.md`
- 前兩回合：`research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/`、`research/aes-ckrs-microrefactor-2026-12-23/`
- 現況：AES 0.11.0 main `6a11fa9…`；AES-PA-ASES main `cca5fbe…`；AES-CKRS main `1323841…`

## 覆蓋維度
1. original_intent / design_intent → 原始意圖、OIRP/SBB/AMBP/CEE/ABAR 設計原意
2. requirements / goals → BC01–BC12 必交 artifact、RG-BC01–12、G-BC01–14
3. pain_points / root_cause → 12 個 RCA 假說、版本/來源/消費/失效/雙權威/成本風險
4. comparison → 0.4.0/0.2.0 local vs 0.5.0/0.4.0 mounted metadata vs AES labels
5. counterevidence → 外部研究、歷史 r12、COST_FAIL、不可宣稱
6. recommendation → 單一 baseline、雙 SBB consumer、六 payload、ABAR 前置、PLAN/TASKS
7. evidence / limitations → 實測收據、OPEN CR、23 P0/11 P1、無新 host/telemetry

## BC01–BC12
BC01 版本基線；BC02 Native overlap；BC03 OIRP 增量；BC04 CKRS/AIKD 消費；BC05 SBB 設計；BC06 AMBP 增量；BC07 領域標準；BC08 JIT context/skills；BC09 Prefab；BC10 CEE；BC11 ABAR/RCA；BC12 整合與最小差量。
