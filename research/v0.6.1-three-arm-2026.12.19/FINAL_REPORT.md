# CKRS v0.6.1 / v0.5.0 / Native — 凍結三臂實測與 RCA 報告

日期：2026-12-19（Asia/Taipei）  
範圍：4 個 public-RFC tasks × 3 arms × 1 repeat = 12 cells；2 位 fresh-context 盲評  
協議：r2 manifest `497811112a95c179a09928373be2414f566bf469471f5e58e433f3d6f44c1bda`

## 1. 高信心裁決

**實測 verdict：`EVAL_INVALID_CEILING`。**

這個 verdict 的含義是：12 個 cell 的執行、隔離、版本/tree、runtime、blind audit 與 treatment 都有效，但兩位裁判對三臂都給出接近滿分的分數，使 ceiling gate 失效；因此**不能宣稱 CKRS v0.6.1 在研究品質上勝過 Native，也不能宣稱勝過 v0.5.0**。這不是「已經證明 Native 較強」，而是「本次品質量測沒有鑑別力」。不過，原始偏好票、實際 critical error、activation 與成本仍可作工程歸因。

工程決策：**維持 v0.6.1 為主用版本與核心架構，不進行深度重構，也不因本次 pilot 回滾到 v0.5.0；下一版走薄化 + 局部微重構。** 依據見 §5–§7。

## 2. 有效性與執行證據

- 12/12 cells：exit 0、非 timeout、`task_complete`、token telemetry 完整、0 infrastructure errors、0 seed mutation、auth 複本全部移除。
- 每臂使用獨立 `CODEX_HOME`、`TEMP/TMP`，由官方 Codex CLI 安裝；v0.6.1 tree `3e1a11d3…`、v0.5.0 tree `6fbabda2…` 均精確相符；Native 無 CKRS cache/config/activity。
- Runtime probe：`RUNTIME_READY`、0 provisioning/package-identity error。
- Blind audit：j1、j2 均 `ok:true`，neutral tree hash 均為 `3183e12db4d2154e5af8469127881c2d1fcd93d637295456ffc183556a3132a9`。
- Preflight：P1 S1-02（v0.6.1 自選 `NON_RESEARCH_ATOMIC`）與 P2 S4-03（v0.6.1 full native orchestration，gate `COMPLETED`）均保留 raw；v0.6.1 的實際能力在 P2 已確認。

## 3. 品質：裁判飽和，品質優勢未成立

Rubric：8 維 × 0–4 = /32。每位裁判對每臂 4 案。

| 裁判 | CKRS v0.6.1 mean | CKRS v0.5.0 mean | Native mean |
|---|---:|---:|---:|
| j1 | 31.50 | 31.25 | 31.25 |
| j2 | 30.50 | 30.25 | 31.00 |

Ceiling gate：

- j1：v0.6.1 ceiling rate 0.75、mean/32 98.4%；v0.5.0 25%、97.7%；Native 50%、97.7%。
- j2：三臂 ceiling rate 均 25%，mean/32 94.5–96.9%。
- 所有臂均達「mean ≥90%」門檻；任一臂 ceiling rate ≥25%；故 `EVAL_INVALID_CEILING`，不得解讀為排序。

可直接保留的描述性訊號：

- 合併偏好票（2 裁判 × 4 題）：**Native 4、v0.6.1 3、v0.5.0 1**。v0.6.1 沒有取得多數。
- 必要點覆蓋：兩裁判、三臂均 17/17。
- Critical errors：Native 0、v0.5.0 0、v0.6.1 **1**。j2 在 S4-03 的 v0.6.1 報告指出一項規範強度錯誤：把 token endpoint 的 TLS MUST 寫成 authorization server SHOULD，屬會誤導工程實作的 normative precision 缺陷。
- 分題偏好（合併兩裁判）：
  - S1-02：Native 2；其餘 0。
  - S2-03：v0.6.1 2；其餘 0。
  - S3-02：Native 2；其餘 0。
  - S4-03：Native 1、v0.5.0 1；v0.6.1 0（且有上述 critical error）。

## 4. Activation 歸因

4/4 v0.6.1 cells 都是有效 CKRS treatment，但 **只有 2/4 走 full native orchestration**：

| Task | v0.6.1 mode | 結構化證據 |
|---|---|---|
| S1-02 | `non_research_atomic_lookup` | 5 次 CKRS CLI、1 次 SKILL read、明示 `NON_RESEARCH_ATOMIC`；無 Goal/Plan/spawn/gate |
| S2-03 | `full_native_orchestration` | Goal tool 2、spawn 2、wait 2、close 2、bootstrap 2、activation/completion verify、closeout、gate `COMPLETED` |
| S3-02 | `non_research_atomic_lookup` | 19 次 CKRS CLI、2 次 SKILL read、明示 `NON_RESEARCH_ATOMIC`；無 Goal/Plan/spawn/gate |
| S4-03 | `full_native_orchestration` | Goal tool 2、spawn 2、wait 4、close 2、bootstrap 1、activation/completion verify、closeout、gate `COMPLETED` |

v0.5.0 4/4 有自身 CKRS CLI/SKILL 活動；Native 4/4 為零 CKRS 活動。

歸因：v0.6.1 的 native orchestration gate **能力存在且可完整跑通**；缺口在**入口分類/路由**。模型把直接抽取（S1-02）與單一假前提更正（S3-02）判成 atomic lookup，因而未套 Goal/Plan/多子代理。這不滿足「每次只要啟用 CKRS 都必須以 Goal/Plan/原生多子代理協作」的目標，但屬薄薄一層的 skill routing/trigger 缺口，不是 JIT 或 evidence core 不會做。

S4-03 另觀察到模型在 `research-closeout` 之後多呼叫一次 `host-receipt-verify --phase completion`；gate 已在 closeout 內轉為 `COMPLETED`，因此 treatment 有效，但這是多餘驗證與成本浪費。

## 5. 成本歸因

Pooled mean（4 案）：

| Metric | CKRS v0.6.1 | CKRS v0.5.0 | Native | v0.6.1/Native | v0.5.0/Native | v0.6.1/v0.5.0 |
|---|---:|---:|---:|---:|---:|---:|
| activity seconds | 552.016 | 274.233 | 148.174 | **3.7255×** | 1.8507× | 2.0129× |
| elapsed seconds | 553.449 | 275.363 | 149.301 | 3.7069× | 1.8444× | 2.0099× |
| main tokens | 3,861,660.5 | 923,466.25 | 160,791.5 | **24.0166×** | 5.7433× | 4.1817× |
| aggregate tokens | 4,512,231.25 | 948,873.0 | 160,791.5 | **28.0626×** | 5.9013× | 4.7554× |

- Wall pooled mean 3.73×，但 task-level wall mean ratio 4.54×、max 11.47×（S2-03）。
- Main tokens task max 151.47×（S2-03）；aggregate max 169.57×。
- 只有 S4-03 wall 2.17×；S2-03 wall 11.47×。
- 成本爆炸集中在 full orchestration：
  - S2-03（full）：main 6,977,083、aggregate 7,810,896、wall 1,124.6s；對 Native main 151.47×。
  - S4-03（full）：main 7,313,611、aggregate 9,066,682、wall 634.4s；對 Native main 24.37×。
  - S1-02（atomic）：main 4.88×、wall 2.36×。
  - S3-02（atomic）：main 3.62×、wall 2.17×。

因此 2–4× token 目標目前**未達成**，且差距不是 10–20%，而是量級差（24–28× pooled；full tasks 24–151× main）。此輪品質 gate 未通過，成本不作「目標達標」宣稱，只作 RCA。

## 6. RCA：問題在哪一層

1. **量測儀器層**：rubric/裁判飽和，三臂均值 30.25–31.5/32，無法分辨；這是 `EVAL_INVALID_CEILING` 的直接原因。
2. **入口路由層**：v0.6.1 允許 atomic 分支且模型在 S3-02 選擇它；full gate 只在 2/4 觸發。
3. **流程成本層**：full research 讓 main 進行 116–121 次工具呼叫並反覆讀 ledger/輸出，main tokens 達 6.98–7.31M；成本主要不是模型本身，而是 orchestration loop 的重複上下文。
4. **後驗規範檢核層**：長篇拆解後出現 MUST→SHOULD 的規範強度弱化，現有 manifest/audit 沒有偵測語義強度反轉。

不是核心研究能力崩壞的證據：v0.6.1 在兩個 full cells 都完整完成 Goal/Plan/spawn/wait/close/receipt/closeout，17/17 required points 均被覆蓋，S2-03 兩位裁判都偏好 v0.6.1。問題是**分類、成本與品質量測**，不是要重寫 JIT/evidence core。

## 7. 工程裁決與計畫摘要

- **維持**：v0.6.1 為主用版本、v0.5.0 為 rollback；不深度重構核心，不回滾，也不新增「勝 Native」宣稱。
- **薄化**：只對 full orchestration path 設硬性工具/子代理/驗證次數與輸出大小預算；移除重複 completion verify/closeout 類冗餘步驟。
- **微重構**：入口 routing gate（非-atomic 題不得落入 knowledge-search atomic）、交付前 normative-strength checker、以及可鑑別的評測工具。

詳細任務、優先序與驗收條件見 `DECISION_PLAN.md`。

## 8. 限制

- 4 題 × 1 repeat 是成本收斂的 directional pilot；不能外推所有研究領域或正式 benchmark。
- 單一模型 `opencode-go/deepseek-v4.1-flash`、reasoning high、單一 public-RFC 語料。
- 邏輯 `CODEX_HOME`/cwd 隔離不是 OS 安全邊界；host receipt 驗證是結構/綁定檢查，不是密碼學 host attestation。
- 盲評為 fresh-context 同模型家族裁判；lexical blind audit 不能消除語義推測。
- 為修正 preflight parser、盲化輸入清理與 closeout 分析，protocol r1/r2 與 post-measurement `analysis_tools/` 有明列修訂；raw rollouts、raw cells 與裁判原件未改，修訂紀錄見 `PROTOCOL_REVISIONS.md`。

## 9. 證據索引

- `protocol/`（r2 frozen manifest）與 `protocol_r1_snapshot/`
- `preflight_r1/preflight-audit.json`、`preflight_r2_S4-03/preflight-audit.json`
- `measurement_r1/run-meta.json`、`measurement_r1/summary.json`
- `measurement_r1/cells/`、`measurement_r1/tasks/`（raw rollouts）
- `measurement_r1/judge_input/`、`measurement_r1/judges/`
- `measurement_r1/result.json`、`measurement_r1/RESULT_SUMMARY.md`
- `analysis_tools/`、`PROTOCOL_REVISIONS.md`
