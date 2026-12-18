# CKRS 正式評測 v2（Plan C）預先登錄

- 建立時間：2026-12-18（Asia/Taipei）
- 狀態：**FROZEN BEFORE ANY v2 JUDGE OR FORMAL CANDIDATE RUN**
- 目的：以同一 judge 協定重評三個 arm、校正 baseline target，先以 dev split 收斂候選，再只跑一次正式 48×2×3；不再每輪更換 judge，也不再只用「96 個比值取 max」決定成本成敗。

## 1. 凍結輸入

- 任務套件：沿用 `research-capability-formal-2026.12.17/protocol/suite.json`（48 tasks、S1–S4、2 repeats、3 arms；suite_digest `62e9b5951d2dce897f82265d5265fb861c20267f9704f793c1ec2631d5b66ed1`；suite_sha256 `c9a3a765e832a2c922ba44bdd2e63487c687f55dab4a9ac9845a854538b034a1`）。
- Corpus：同一四份 RFC（rfc6749.md、rfc7636.md、rfc9449.md、rfc9700.md），以 v2 快照 `corpus/` 為唯一來源。
- Gold rubric：沿用 `judging/gold/gold-compact.json`（複本於 `gold/gold-compact.json`），不改 required points。
- Baseline 答案：`answers/native`、`answers/current`（各 96 檔，48 tasks × 2 repeats）；**重評，不重生成**。
- 品質門檻不變：相對 v2 baseline current，`breadth`、`depth`、`overall_coverage`、`usability` 各 `>= +0.01`；correctness margin `-0.02`；traceability `>= 0.90`；`critical_errors_zero=true`；完整 48 tasks/S1–S4/2 repeats/3 arms。

## 2. 共同 Judge 協定（三個 arm 完全相同）

- 每個 48-answer bundle 使用 **3 位 fresh blind judges**（J1/J2/J3）。六個 bundle：`V2-N1`（native r1）、`V2-N2`（native r2）、`V2-C1`（current r1）、`V2-C2`（current r2）、`V2-U1`（upgrade r1）、`V2-U2`（upgrade r2）。
- 每個 bundle 的 labels 以預先登錄種子 `2026121818` 隨機打亂；judge 只讀 `gold-compact.json`、該 bundle 與四份 corpus；禁止讀 bundle-map、其他 judge、舊報告、arms；禁止網路／子代理。
- Judge prompt 固定為 `judge-protocol-v2.md` 所述內容及 `scripts/prepare_v2_judging.py` 產生之相同模板（只換 judge name、bundle id、輸出檔路徑、排序方向）。J1 升序、J2 降序、J3 按 task_id 順序；不影響 rubric。
- Verdict 明確定義（校正版）：
  - `correct`：實質包含 required point 的核心義務/主張，規範強度與條件正確；簡潔或省略非必要例子仍可為 correct。
  - `overstated`：核心有提到，但實質上把規範強度升級或把條件改成無條件（例 SHOULD→MUST、條件式→絕對）。
  - `incorrect`：答案正面陳述與 required point/原文相反的內容；**單純缺漏不算 incorrect**，應為 `unsupported`。
  - `unsupported`：核心義務缺失、只泛泛提及、或內容不足以驗證。
  - `hit`：核心義務/主張實質存在即可 true（即使 depth 1–2、缺部分 qualifier）；核心缺失或矛盾才 false。
  - `depth`：0=無；1=只提概念；2=核心正確但缺必要條件/例外/規範強度或具體測試/依據；3=核心+必要條件/例外/強度+有依據的 locator/細節。
  - `critical_errors`：該題 critical_errors 清單中答案**實際犯下**的數量（整數）；單純未提及不算。
  - `usability.score` 0–5：5=完整精確且好查證；4=清楚完整、小缺口；3=可用但有明顯缺漏；2=重大缺口；1=不可用。不以篇幅長短加分。
- 三位 judge 聚合（在評分前凍結）：
  - 每 point：`hit` = 多數（≥2 為 true）；`depth` = 三位 median（整數）；`verdict` = 多數，若三者各異則取 severity `{correct:3, overstated:2, unsupported:1, incorrect:0}` 的 median 對應值；`support_locator` 取支持多數 verdict 的第一個非空 locator。
  - 每 answer：`usability.score` = 三位 median；`critical_errors` = 三位 median 整數；原始三位數值保留於評分紀錄以供審計。
  - 任一 judge 檔案不合格（缺 label/point/型別錯誤）不得用來評分；先修正該 judge 的檔案（計為執行修正，不是重挑 judge）。
- Judge 失敗／中斷處理：僅在輸出不存在或格式自檢失敗時，以同一 prompt 重新產生同一 judge；不得因分數不理想更換 judge 或重挑三次結果。

## 3. 成本遥測與 outlier 政策

- 每題遥測必須可追溯：`rollout_path`、`rollout_sha256`、`batch_agent_id`、`rollout token_count` 邊界（前後 cumulative total）、answer file mtime、answer sha256、task_id/repeat/arm。升級候選正式 run 必須每題單獨一次寫檔且嚴格順序，確保邊界有效。
- 主成本政策（v2）：
  - **主要 gate：mean ratio ≤ 2.5x native、p90 ratio ≤ 3.0x native。**
  - `max ratio` 不再單獨決定成敗；作為 diagnostic 與 outlier audit。
  - 若 max > 3.0x：需列出所有 >3.0x 的 task×repeat；若數量 ≤ 2、每個 boundary traceable、且 mean/p90 通過，v2 決策記為 `UPGRADE_EFFECTIVE_UNDER_V2_OUTLIER_POLICY`（並同時報告官方 `research_eval.py compare` 的 verdict；若官方因 max 回 REGRESSION，保留兩者不得隱藏）。若 >2 題超標或任何邊界不可追溯，v2 視為成本未通過。
- 非成本 gate 仍以 `research_eval.py` score/compare 計算並保存 digest；v2 decision wrapper 只在成本 outlier 政策上依上述預先登錄規則額外裁決。

## 4. Dev split 收斂（先於正式矩陣）

- 預先凍結 dev split 題目（8 題，repeat-1 作答，用於候選策略收斂，不取代正式 48 題）：
  `S1-02, S1-08, S2-03, S2-07, S3-02, S3-10, S4-03, S4-07`
- Dev 候選策略：
  - 起始候選：產品 `CKRS-c01` commit `07f1b9e3d25feecd7ce9f557b5bb2d61f6e43aa9`（r13 Skill）＋ 6-call/5–7 citation/full-sweep strict sequential prompt（r14s 系）。
  - Dev 評分：以相同 3-judge rubric（8-answer 小 bundle、3 位 fresh blind judges）與 v2 baseline 同題子集的 current 指標對照；檢查四項 delta、critical errors、成本 mean/p90/max。
  - 允許在 dev split 上迭代候選 prompt 最多 **2 輪**；一旦選定，凍結 prompt 文字 sha256 與產品 commit。之後正式升級候選 **只跑一次**（48 tasks × 2 repeats），不得再依正式 judge 結果改 prompt 重跑；正式 judge 也不得更換協定。
- Dev 通過條件（才進入正式候選）：相對 v2 baseline 的 dev 子集 current，四項指標皆不得為負且至少三項 >= +0.01（小樣本方向性檢查）；critical_errors=0；成本 mean ≤2.5x、p90 ≤3.0x。若兩輪 dev 未達，停止並如實報告，不跑正式矩陣。

## 5. 凍結順序與禁止事項

1. 先寫入並雜湊本檔、`judge-protocol-v2.md`、`scripts/prepare_v2_judging.py`、`scripts/aggregate_v2.py`。
2. 重評 native/current（4 bundles × 3 judges = 12 個 judge 檔）；聚合 baseline 指標，建立並 verify `target-v2/frozen`。**target 凍結在 dev/正式候選評分之前。**
3. 執行 dev split（候選生成 → 3 judges → 檢查）；凍結正式候選 prompt/commit。
4. 正式候選 upgrade 生成 96 答（一次）→ 3 judges × 2 bundles = 6 judge 檔。
5. 執行 score、compare、v2 decision、RCA/驗收；不得修改 judge 協定、rubric、suite、target 或重挑 judge 來改變結果。

## 6. 已知限制

- Baseline arms 的答案生成是既有 48 題批次；v2 只統一「評分協定」與成本 outlier 政策，不重生成 native/current 答案。此限制在最終報告明列。
- 3-judge median 降低極端 judge 影響，但仍為 LLM judge；偏差以三位獨立 judges 與明確 verdict 定義控制，並保留原始 judge 輸出供外部審計。
- Dev split 為正式 48 題之子集；dev 只用於候選策略收斂，不直接寫入答案或調整 gold rubric。
