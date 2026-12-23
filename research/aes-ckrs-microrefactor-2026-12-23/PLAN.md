# PLAN — AES-CKRS 微重構 R0 研究收斂計畫

- 版本：`CKRS-R0-PLAN-2026-12-23`
- 狀態：`LIMITED`（研究整合已交付；K02/K04/K05/K11 等 OPEN GAP）
- 主計畫：`source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-CKRS_微重構升級_研究計劃.md`（候選 plan.1，FAIL-CLOSED）
- 唯一 canonical writer：Main；3 個原生唯讀子代理候選分析，不共享可寫狀態
- 施工授權：`false`；v1.0.0 release：`false`；host attestation：`false`

## 1. 目標與非目標
**Goal**：以 CKRS R0 為主視角，延續前回合 AES v1.0.0 全棧研究，整合使用者指定藍圖與 2026-11-01 後外部資料，交付 AES-CKRS 現況／意圖／需求／痛點／技術選型／目標／要求交叉比對、K01–K12 動態 DAG、證據、PLAN/TASKS 與可推送交付。

**Non-goals／邊界**：不改 `AES`、`AES-CKRS`、`source` 或外掛快取；不下載 QMD 模型；不安裝工具；不改 tags/release/CI/ruleset；不新增第四 runtime 或第二 planner；不把 K12 研究 handoff 當 v1 FSAR；不把 0.7.0 掛載當正式 v1 release。

## 2. 本輪實際方法
1. 掛載 AES 0.11.0 / CKRS 0.7.0，跑 version/profile/doctor/capabilities/qmd-doctor。
2. CKRS `brief --mode exhaustive` → OutcomeContract（11 dimensions）→ `jit-init` O0–O8。
3. 3 個原生唯讀子代理並行（K 主計畫；CKRS 藍圖／討論／前回合；AES-CKRS、mounted runtime、AES adapters 現況）。
4. 2 個 exact lexical CKRS search ledgers：`K12` 85 hits、`AIKD` 963 hits。
5. 2026-11-01 後外部 web 搜尋增量（SkillRSI、LLM Wiki vs Raw、claim verification/epistemic drift 等）並保留反證與限制。
6. O4 真缺口觸發 O1b/O3b：K02 成本、K04 AIKD/NRTV/242、K05 QMD/ACL/U1、K11 same-digest consumer/RRR；O6 對 release 授權執行真 challenge。
7. strict `report-audit`、`evidence-verify`、`ledger-summary`、`manifest-build/verify`。

## 3. 現行基線與關鍵發現
| 項目 | 實測 |
|---|---|
| AES-CKRS | main `1323841667cacc78aa30caf397e5c3415c32b1af`；tag `v0.6.0`；plugin tree `6ec12…`；pytest receipt 122 passed；ZIP 255,955/56/`47cdbbcc…` |
| 文件漂移 | `RELEASE-STATUS.md:25-26` 宣稱 224,596/52/`97cd70…`/tree `1ba016…`，與實檔不符，K01 必修 |
| mounted CKRS | `0.7.0` tree `5419c…`；18 capabilities，`PARTIAL_BLOCKED_CAPABILITIES`；`native_subagent_orchestration` 需 host receipt；QMD 2.9.0 binary ok／3 models missing |
| AES 0.11.0 | `6a11fa9…`；doctor expected 0.6.0 `6ec12…` vs observed 0.7.0 `5419c…` → `BINDING_MISMATCH`；adapter 硬釘 0.6.0；277 passed/2 skipped；903 manifest verified |
| 歷史反證 | v0.5 COST_FAIL (wall 1.7285×、main tokens 3.0561×、aggregate 3.1428×、偏好 4:4)；0.6.1/.2 deprecated counterexample |
| evidence-verify | 本輪 2 material claims、7 records → 1 origin、2/2 INSUFFICIENT；challenge 3 candidates → RESISTED；LIMITED |
| JIT DAG | O0–O8 COMPLETE（run 層級）、O4 真 gap 後開 O1b/O3b、O6 triggered；research status 仍 LIMITED |

## 4. K01–K12 動態 DAG 與派生波次
不是硬 barrier；依賴 ready 才啟動；每包需要 raw／正負例／同 digest consumer；不能跳過。

| Wave（派生） | 包 | 依賴 | 必要 artifact | 本輪狀態 |
|---|---|---|---|---|
| W1 | K01 | — | version-matrix.json | PARTIAL_LOCAL |
| W2 | K02 | K01 | cee-raw.jsonl | NOT_RUN |
| W2 | K03 | K01 | aikd-obligations.tsv | PARTIAL_LOCAL |
| W2 | K05 | K01 | retrieval-trials.jsonl | PARTIAL_LOCAL |
| W3 | K04 | K03 | corpus-coverage.tsv | OPEN_GAP |
| W3 | K06 | K03,K05 | context-contract.json | PARTIAL_DESIGN |
| W3 | K07 | K01,K02,K05 | jit-state.json | PASS_STRUCTURAL_LOCAL |
| W4 | K08 | K06,K07 | prefab-eval.json | PARTIAL_DESIGN |
| W4 | K09 | K07 | claim-ledger.jsonl | PARTIAL_LOCAL |
| W5 | K10 | K07,K09 | rca-handoff.json | PARTIAL_DESIGN |
| W5 | K11 | K03,K05,K06,K09 | consumer-receipts.jsonl | PARTIAL_STRUCTURAL |
| W6 | K12 | K02,K04,K08,K10,K11 | research-handoff.json | NOT_RUN_FOR_V1 |

備註：完整 R0-17 依賴 R0-13/14/15，但 K02 成本基線可先給 K07；不可把 K02 的局部基線與完整 R0-17 混同，也不可把 K04 與 R0-16 互替。

## 5. Gate／負例／停止規則
- K-G01–K18 全 18 個 P0 Gate 在候選計畫皆 `NOT_RUN`；每包退出需 raw receipt、正例＋負例、subject SHA、scope、tool version、consumer；缺證 `CR_OPEN`、狀態 `LIMITED/BLOCKED`，不得標 DONE。
- 63 組 KT 正反例保留原 ID；另有命名碰撞：R0 G01–G12／Release G01–G12／CORE G01–G18／FDE G01–G18；正式文件須加 namespace，不得同號互認。
- 必須 HOLD／BLOCKED：scope 缺、未授權越界、symlink/path escape、無 ACL 端點、模型缺卻報 hybrid、stale source/index、O4 無 gap 硬開 O1b/O3b、O6 空反證、同源冒充雙源、AIKD 三分母混用、單次成功 Prefab 通用、UNKNOWN effect 重送、未 fresh RRR／ABAR 就施工、以結構 audit 冒充語義/宿主 PASS。
- 預算：本輪 wall soft ≤1.5× Native、tokens ≤2.0× Native（ADVISORY）；無 provider telemetry 一律不填數字。

## 6. 階段與下一步
- **Phase A（本輪完成）**：R0 研究整合、6 個 runtime/probe receipts、3 lanes、外部增量、dynamic gap closure、PLAN/TASKS/證據/報告。
- **Phase B（待 Owner 決策／後續研究）**：
  1. `CR-K01-01` 裁決 0.6.0 pin vs mounted 0.7.0 並定單一相容 policy；同步改 adapter/profile/doctor/tests 或退回 0.6.0，不得只改文字。
  2. `CR-K01-02` 修正 RELEASE-STATUS stale 段（保留歷史 bytes）。
  3. `CR-K01-03` 補 0.7.0 來源 commit／同 tree 回歸；若無功能差異，不得稱功能 release。
  4. 關閉 K02/K03/K04/K05/K06/K08/K09/K10/K11 的 OPEN GAP，並補 R0-16 四子義務與 CR crosswalk。
- **Phase C（正式藍圖，未授權）**：K12 交 R0-18 → Owner CR → 唯一 AMBP 正式編譯 → 同 subject ABAR → Grant。
- **Phase D（v1 施工/交付，未授權）**：FDE 有界執行（3 rounds / 2 strategies / UNKNOWN reconcile）→ 新 FSOC/Oracle/evidence subject → fresh FSAR → 唯一 verify_accept → 另外 release grant/readback。

## 7. 交付物
`research-report.md`、`PLAN.md`、`TASKS.md`、`k-plan-dag.json`、`goal-plan-tasks.json`、`tasks.json`、`k01-version-matrix.json`、`current-state-gap-matrix.csv`、`external-research.md`、`gap-closure.md`、`evidence-case.json`／`evidence/evidence-result.json`、`challenge-case.json`／`challenges/o6/challenge-result.json`、`source-inventory.json`／`source-manifest.json`、`evidence-ledger.md`、`reverse-audit.md`、`intent-quotes.md`、`coverage-matrix.csv`、`report-audit.json`、`query-summary.json`、`delivery-manifest.json`。
