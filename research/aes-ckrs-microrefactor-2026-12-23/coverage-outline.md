# AES-CKRS 微重構 R0 — Coverage Outline

## 主來源與法位
- 主計劃：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-CKRS_微重構升級_研究計劃.md`（1653 行，SHA256 `a04ab8ff…`；候選 `AES-R0-CKRS plan.1`，FAIL-CLOSED）。
- 主要藍圖：`AES-CKRS_微重構升級藍圖.md`、`AES_v1.0.0_…_藍圖.md`、`AES v1.0.0 …_討論.md`。
- 前回合基線：`research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/`（R0 full-stack，LIMITED）。
- 現況證據：AES 0.11.0 main、AES-CKRS repo 1323841、mounted CKRS 0.7.0。

## 覆蓋維度對應
1. original_intent / design_intent → §1 意圖與法位
2. pain_points / root_cause → §2 現況痛點與 RCA
3. requirements / goals → §3 要求與目標
4. comparison → §4 現況 vs 目標 vs 計劃差異
5. recommendation → §7 K01–K12 DAG 與 PLAN/TASKS
6. counterevidence → §5 外部研究與反證
7. evidence / limitations → §6 證據、缺口、CR_OPEN

## K01–K12 覆蓋
K01 版本／意圖；K02 成本 RCA；K03 AIKD 增量；K04 語料評估；K05 路由；K06 Context/Skill；K07 動態 JIT；K08 Prefab；K09 Evidence/RRR；K10 RCA；K11 雙核心／Host 交接；K12 整合收斂。每包記錄 artifact、依賴、退出正負例與本輪狀態（DONE_LOCAL／LIMITED／OPEN）。
