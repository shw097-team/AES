# AES-PA-ASES FDE Stack 微重構 R0 研究交付包（2026-12-23）

> **狀態：`LIMITED`。** FDE 主計畫 R0 研究整合、FDE01–FDE12 DAG、PLAN/TASKS、證據／反證與限制已交付；研究／施工／Release 正式准入 `FAIL-CLOSED`；`claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；本地收據 `TEST_ENV_ONLY`。

## 入口

1. `research-report.md` — 唯一 canonical 報告（11 維度、FDE-R01–18、FDE01–12、FDE-G/T/CR、反證、衝突與建議）
2. `PLAN.md`／`TASKS.md` — 研究計畫與可執行清單
3. `fde-plan-dag.json`／`goal-plan-tasks.json`／`tasks.json` — Goal／PLAN／FDE DAG／TASKS
4. `fde-plugin-version-matrix.json` — local FDE 0.2.0 vs mounted 0.4.0 metadata vs AES 0.4.0 label／ZIP pin
5. `current-state-gap-matrix.csv` — 24 項現況落差與 P0/P1
6. `external-research.md` — 2026-11-01 至 12-23 外部研究增量（全部 SUPPORT）
7. `gap-closure.md` — O4→O1b/O3b 四個 gaps
8. `evidence-ledger.md`／`reverse-audit.md`／`intent-quotes.md`／`source-manifest.json`
9. `evidence/evidence-result.json`、`challenges/o6/challenge-result.json`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`

## 核心結論

- **ADOPT**：Native-first、薄 AES 控制面＋FDE 四職責（RCA Specialist→Execute→Assure→Deliver）；AES 唯一 Grant/lease/fence/effect/terminal；SBB 選型與 TRC 安裝分離；JIT 不刪必需約束；Assure exact-set/A1-A2；ABAR pre-grant；CEE 描述性。
- **HOLD**：v1 施工與 Release。FDE 0.4.0 label 與 local 0.2.0 bytes／ZIP 不一致；mounted 0.4.0 僅 metadata／skills；CKRS binding mismatch；dirty compiler 非 canonical；無真 host raw、SBB 同 digest readback、fresh ABAR/FSAR、真 install/rollback、CEE telemetry。
- **P0**：版本六欄、FDE 0.4 exact source、typed RCA、Grant/effect、A1/A2 parser、106 分母、RRR→ABAR→FSAR、真入口交付；共 27 P0、13 P1、1 非阻斷（machine summary 只列 13 個 P0）。
- **證據上限**：evidence-verify 2 claims／8 records→1 local origin／2 INSUFFICIENT；challenge 4 candidates RESISTED；外部 SUPPORT 無 DIRECT_U1；strict report audit 只為 coverage heuristic。

> 本包不是 Owner CR、ABAR、Grant、v1 FSAR 或 Release；後續依 `PLAN.md`／`TASKS.md` 的 CR 與分階段順序處理。
