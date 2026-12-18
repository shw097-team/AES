# CKRS 正式評測 v2（Plan C）最終報告

- 日期：2026-12-18（Asia/Taipei）
- 結論：**正式官方 `research_eval.py compare` verdict = `UPGRADE_EFFECTIVE`（所有 gates 通過）；v2 decision = `UPGRADE_EFFECTIVE`（無需動用 outlier override）。**
- 範圍：CKRS 正式評測 v2 的預先登錄、共同 3-judge 校正重評、新 baseline/target 凍結、dev-split 收斂、單次正式 48×2×3 候選生成與盲評、score/compare/decision。

## 1. 最終裁定與 digest

| 項目 | 值 |
|---|---|
| 預先登錄凍結 digest（`FREEZE.json`） | `07b81cb2aac7931382dad73a0758ef826b64f0005f3ca6f3fa3f84bbcd602576` |
| baseline digest | `56e1bddffd5b11c9c116cffd3befc583f618b1728c2710940ad26c0718b9b722` |
| target digest | `d39af11cbdb7b5950da8bcde6ad00fe8595de59898302075ea72fa1ade09d111` |
| candidate evaluation digest | `bb4c819dd095250783e6b2dbc448979655db4864c352ca38881941910edd5961` |
| comparison digest | `b39a7f8918161c0ad05659f101e9246d369d7f1713f499536bf7bcc3f450363d` |
| **官方 verdict** | **`UPGRADE_EFFECTIVE`**（`ok=true`） |
| **v2 decision** | **`UPGRADE_EFFECTIVE`** |

## 2. 預先登錄與協定（先於任何 v2 評分）

- 共同 judge 協定：每個 48-answer bundle 用 3 位 fresh blind judges（J1/J2/J3），同 rubric、同 `judge-protocol-v2.md`、label 以預先登錄種子 `2026121818` 打亂；所有三個 arm（native/current/upgrade）都以同一協定重評。
- Verdict 校正定義明確區分 `correct`／`overstated`／`incorrect`／`unsupported`；缺漏不算 incorrect，避免前版 judge 濫用 incorrect 的噪音。
- 聚合預先凍結：每 point `hit`=3 位多數、`depth`=3 位 median、`verdict`=多數（三者各異取 severity median）；每 answer `usability`=median、`critical_errors`=median；三位原始 judge 輸出保留於 `judging/results/` 與 `judging/aggregated/`。
- 成本遥測：每題附 answer sha256、mtime、rollout sha256、agent id、token 前後 cumulative 邊界；96 題 formal upgrade 邊界全部 `boundary_traceable=true`。
- 成本政策：主要為 mean ≤2.5x、p90 ≤3.0x；max 為 diagnostic，僅在 ≤2 筆可追溯 outlier 時由 v2 decision 依預先登錄 outlier 政策處理，並同時報告官方 compare verdict。
- 凍結輸入：suite digest `62e9b595...`、suite sha256 `c9a3a765...`；corpus 四份 RFC；gold-compact 不變。

## 3. Baseline v2（native/current 同協定重評，候選之前）

重評 4 個 baseline bundle × 3 judges = 12 個 judge 檔（全部通過自檢），結果：

| arm | correctness | traceability | breadth | depth | overall_coverage | usability | mean tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| NATIVE-48 | 0.950000 | 0.960417 | 0.952083 | 0.945023 | 0.948458 | 0.920833 | 605,297 |
| CURRENT-022 | 0.955556 | 0.971528 | 0.955556 | 0.950694 | 0.953083 | 0.931250 | 622,549 |

Baseline target 已以 `research_eval.py baseline` 產生並 `verify` PASS（`baseline_rechecked=true`，baseline_sources_ok=`SUITE`, `BASELINE-ARMS`, `EVAL-METHOD`）。Target 在 dev/正式候選評分前已凍結。

## 4. Dev split 收斂（8 題 repeat-1）

- 預先登錄 dev tasks：`S1-02, S1-08, S2-03, S2-07, S3-02, S3-10, S4-03, S4-07`。
- 候選：產品 commit `07f1b9e3d25feecd7ce9f557b5bb2d61f6e43aa9`（r13 Skill）＋ r14s 6-call/5–7 citation/full-sweep/deterministic-citation strict prompt。
- Dev 3-judge 結果：upgrade **8/8 tasks、34/34 required points 全數 correct、depth 3、usability 5、critical_errors=0**；相對 baseline dev 子集 current 為 breadth/depth/overall/usability ≈ 0.9167/0.9083/0.9124/0.875 → 方向性通過。
- Dev 成本：mean 1.190x、max 2.306x native（8 題遥測全部 traceable）；critical_errors=0。
- Dev 通過後凍結 `candidate-freeze.json`（含 dev prompt sha256 `1580188d...` 與 8 份正式 prompt sha256），正式候選只生成一次。

## 5. 正式 48×2×3 結果

### 5.1 答案與遥測

- 正式 upgrade 候選：96/96 檔（48 tasks × 2 repeats），依 8 個 12-task strata batch 嚴格順序、每題單檔寫入；citation 驗證 **288/288 檔全數有效（0 errors）**；upgrade 平均 6.667 citations/answer、2,645 chars/answer。
- 所有 288 份 v2 答案 citation 驗證 0 errors（native 5.802 cites、current 6.042 cites、upgrade 6.667 cites）。
- 18 個正式 judge 檔（6 bundles × 3 judges）全部有效；加 dev 3 個共 21 個 judge 檔，格式自檢 0 errors。
- 外部中斷處理：正式候選 wave2/3 曾被使用者中斷，partial 檔（r1 S4 7 題、r2 S3 6 題、r2 S4 3 題）已移轉至 `interrupted-partial/` 保存，未混入正式遥測；這三個未完成批次以完整 12 題重新執行。其餘 5 批為原本完成批次。正式 judge 未因結果更換或重挑。

### 5.2 最終指標

| arm | correctness | traceability | breadth | depth | overall_coverage | usability | critical_errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| NATIVE-48 | 0.950000 | 0.960417 | 0.952083 | 0.945023 | 0.948458 | 0.920833 | 1 |
| CURRENT-022 | 0.955556 | 0.971528 | 0.955556 | 0.950694 | 0.953083 | 0.931250 | 1 |
| **UPGRADE-030** | **0.988194** | **0.997917** | **0.997917** | **0.993287** | **0.995555** | **0.981250** | **0** |

Upgrade − Current：

- correctness **+0.032639**（gate：correctness noninferiority delta +0.038194 ≥ −0.02）
- breadth **+0.042361**（要求 ≥ +0.01）
- depth **+0.042593**（要求 ≥ +0.01）
- overall_coverage **+0.042472**（要求 ≥ +0.01）
- usability **+0.050000**（要求 ≥ +0.01）
- traceability **0.997917**（要求 ≥ 0.90）
- critical_errors **0**（gate 要求 0）

### 5.3 成本

- 官方 `research_eval.py compare` 的 task-level ratio：mean **1.075866x**、p90 **1.670760x**、max **1.792752x**（全部 ≤3x；soft checkpoint 2x 未超過）。
- 96 個 task×repeat run-level 預檢（附邊界）：mean 1.16x、p90 1.785x、max 3.302x（僅 `S3-09 / repeat-1` 一筆 >3x，該筆邊界 traceable=true）。此 outlier 在預先登錄 v2 outlier 政策允許範圍內；官方 compare 用 task-level 平均後 max 1.793x 直接通過，無需動用 override。

### 5.4 Gates（全數 OK）

- completeness：48 tasks、observed_min_repeats=2、missing_strata=[]、complete=true
- correctness_noninferiority：ok=true，delta +0.038194（margin −0.02）
- critical_errors_zero：ok=true，value 0
- traceability：ok=true，0.997917（min 0.90）
- cost_ratio：ok=true，mean/p90/max 1.0759/1.6708/1.7928（cap 3.0）
- required_improvements：breadth/depth/overall_coverage/usability 全部 ok=true（各自 +0.0424／+0.0426／+0.0425／+0.0500）

## 6. 證據索引（均在 v2 根）

- 預先登錄：`PREREGISTRATION.md`、`judge-protocol-v2.md`、`FREEZE.json`、`EXEC_PLAN.md`
- 評分輸入與結果：`judging/bundles/`、`judging/prompts/`、`judging/results/`、`judging/aggregated/`、`judging/bundle-map-{baseline,dev,formal}.json`
- 遥測與 ledger：`protocol/telemetry-upgrade-{dev,formal}.json`、`protocol/ledger-{dev,formal}.jsonl`、`protocol/citation-validation-v2.json`、`protocol/judge-validation-v2.json`
- Baseline target：`target-v2/frozen/upgrade_target.json`、`target-v2/frozen/baseline.json`、`target-v2/sources/`
- Dev：`dev/`（dev prompt、8 answers、dev-evaluation-v2.json）
- 正式結果：`result-bundle-v2.json`、`candidate-evaluation-v2.json`、`comparison-v2.json`、`v2-decision.json`
- 中斷 partial：`interrupted-partial/`（僅保存，未用於評分）

## 7. 限制與邊界

1. Baseline arms（native/current）使用既有 48 題答案，只以同一 v2 協定重評；未重生成 baseline 答案。此為預先登錄的限制。
2. LLM judges 仍有隨機性；v2 以 3 位獨立 judges、校正 verdict 定義、median/majority 聚合與原始 output 保存降低 outlier 影響，但不宣稱零變異。
3. 正式候選生成曾遇一次使用者中斷，已保存 partial 並乾淨重跑三個未完成批次；所有正式遥測邊界皆可追溯。無評分後改 prompt 重跑。
4. 「正式評測 v2 的 `UPGRADE_EFFECTIVE`」是本次交付的評測裁決；是否進一步升格主用、正式發布或結案，屬另一個 Owner 決策／授權步驟，本報告不擅自宣稱或執行。
