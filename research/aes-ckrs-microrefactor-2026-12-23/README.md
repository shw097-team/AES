# AES-CKRS 微重構 R0 研究交付包（2026-12-23）

> **狀態：`LIMITED`。** 研究整合與 PLAN/TASKS 已交付；v1 施工／Release 未授權；`construction_authorized=false`；`host_authenticity_verified=false`；本地證據 `TEST_ENV_ONLY`。

## 入口
1. `research-report.md` — 唯一 canonical 研究報告（11 維度、K01–K12、RCA、比較、反證、限制、建議）
2. `PLAN.md` / `TASKS.md` — 研究收斂計畫與可執行清單
3. `k-plan-dag.json` / `goal-plan-tasks.json` / `tasks.json` — K01–K12 DAG、goal、PLAN、TASKS
4. `k01-version-matrix.json` — 0.6.0／0.7.0／AES 0.11.0 版本對照與 P0 mismatch
5. `current-state-gap-matrix.csv` — 21 項現況落差與 P0/P1
6. `external-research.md` — 2026-11-01 至 2026-12-23 CKRS 外部研究增量與反證
7. `gap-closure.md` — O4 gap→O1b/O3b 定向重讀（K02/K04/K05/K11）
8. `evidence-ledger.md` / `reverse-audit.md` / `intent-quotes.md` / `source-manifest.json`
9. `evidence/evidence-result.json`、`challenges/o6/challenge-result.json`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`

## 核心結論
- **ADOPT** 保持既有 CKRS 六能力／三 Skills／AIKD 四層／按需六路檢索／O0–O8／四軸證據／Prefab／雙核心 handoff；不新增第四 runtime、第二 planner 或新 SSOT。
- **HOLD** v1 施工與 Release：K01–K12 未全通過，CR_OPEN-K01–K36 未閉，K09 fresh RRR 與 K12 正式 FSAR 未做。
- **P0 發現**：AES 0.11.0 doctor 對 mounted CKRS 0.7.0 回 `BINDING_MISMATCH`；AES profile 混合 0.7.0 binding 與 0.6.0 product pin；adapter 硬釘 0.6.0。AES-CKRS `RELEASE-STATUS.md:25-26` 對 0.6.0 ZIP 有 stale bytes/hash/tree 數字（實檔 255,955/56/47cdbbcc），需 K01 CR。
- **QMD**：binary 2.9.0 probe ok，但 3 模型 missing，`ready=false`；不得把 lexical 當 hybrid PASS。
- **歷史反證**：v0.5 public-RFC `COST_FAIL`（wall 1.7285×、主 tokens 3.0561×、總 3.1428×、偏好 4:4）；0.6.1/.2 `DEPRECATED_COUNTEREXAMPLE`；無新三臂 telemetry 不得宣稱改善。
- **證據上限**：evidence-verify 2 material claims/7 records→1 independent origin/2 INSUFFICIENT；O6 challenge 3 candidates→RESISTED；外部資料 `SEARCH_SURFACED + ATTACHMENT_CITED`，非 DIRECT_U1。
