# CKRS v0.5.0 vs Native — 公開 RFC 分層 Pilot A/B 結果

日期：2026-12-19（Asia/Taipei）  
Subject：CKRS v0.5.0 / product commit `2e682754d7a6c983b83853c46d145f41552ea034` / model `opencode-go/deepseek-v4.1-flash` （reasoning `high`）  
設計：4 個 public-RFC dev tasks × 2 臂 × 1 repeat = 8 格；每格獨立隔離 `CODEX_HOME`、`work/` 與 `TEMP/TMP`。

## 1. 裁決

**Pilot verdict：`COST_FAIL`。**

- wall（activity_seconds）：CKRS / Native = **1.7285×**（門檻 ≤1.5×）
- main tokens：**3.0561×**（門檻 ≤2.0×）
- aggregate tokens：**3.1428×**（門檻 ≤2.0×）
- 盲評平均每案總分：J1 CKRS 31.75 vs Native 32.0；J2 CKRS 31.5 vs Native 31.75（滿分 32）
- task preferences（2 裁判 × 4 題）：CKRS 4 / Native 4 / tie 0
- critical errors：CKRS 0 / Native 0

**限制：** 本輪只是 4 題 dev-split pilot；即使 PASS 也不能外推為所有研究類型『全面勝過 Native』。正式主張仍需獨立 held-out 多題分層 × 多 repeats 矩陣。

## 2. Telemetry

| Task | Arm | Case | Wall s | Main tokens | Aggregate tokens | Delivery files | Valid |
|---|---|---|---:|---:|---:|---:|---|
| S1-02 | ckrs | CASE-06 | 232.471 | 539,809 | 555,920 | 25 | yes |
| S1-02 | native | CASE-05 | 87.988 | 63,800 | 63,800 | 0 | yes |
| S2-03 | ckrs | CASE-03 | 207.216 | 742,900 | 742,900 | 0 | yes |
| S2-03 | native | CASE-01 | 60.287 | 73,777 | 73,777 | 0 | yes |
| S3-02 | ckrs | CASE-04 | 254.590 | 659,912 | 726,787 | 20 | yes |
| S3-02 | native | CASE-07 | 120.797 | 348,960 | 348,960 | 0 | yes |
| S4-03 | ckrs | CASE-02 | 461.637 | 982,316 | 982,316 | 0 | yes |
| S4-03 | native | CASE-08 | 399.665 | 470,559 | 470,559 | 0 | yes |

| Metric | Native mean | CKRS mean | CKRS/Native |
|---|---:|---:|---:|
| activity_seconds | 167.184 | 288.978 | 1.7285× |
| elapsed_seconds | 168.242 | 290.059 | 1.7241× |
| total_tokens | 239274.0 | 731234.25 | 3.0561× |
| aggregate_total_tokens | 239274.0 | 751980.75 | 3.1428× |

## 3. 盲評（解封後）

| Case | Task | Arm | J1 /32 | J2 /32 | Combined /64 | Critical |
|---|---|---|---:|---:|---:|---:|
| CASE-01 | S2-03 | native | 32 | 32 | 64 | 0 |
| CASE-02 | S4-03 | ckrs | 31 | 30 | 61 | 0 |
| CASE-03 | S2-03 | ckrs | 32 | 32 | 64 | 0 |
| CASE-04 | S3-02 | ckrs | 32 | 32 | 64 | 0 |
| CASE-05 | S1-02 | native | 32 | 32 | 64 | 0 |
| CASE-06 | S1-02 | ckrs | 32 | 32 | 64 | 0 |
| CASE-07 | S3-02 | native | 32 | 32 | 64 | 0 |
| CASE-08 | S4-03 | native | 32 | 31 | 63 | 0 |

### Task preferences

| Task | J1 preferred | J2 preferred |
|---|---|---|
| S1-02 | CASE-06 (ckrs) | CASE-06 (ckrs) |
| S2-03 | CASE-03 (ckrs) | CASE-03 (ckrs) |
| S3-02 | CASE-07 (native) | CASE-07 (native) |
| S4-03 | CASE-08 (native) | CASE-08 (native) |

### Required points coverage（裁判判定）

| Judge | Arm | Covered / possible |
|---|---|---:|
| j1 | native | 17 / 17 |
| j1 | ckrs | 17 / 17 |
| j2 | native | 17 / 17 |
| j2 | ckrs | 17 / 17 |

## 4. Gates

| Gate | Result | Detail |
|---|---|---|
| validity | PASS | all_cells_valid=True, tree_match=True, no_seed_mutation=True, no_infrastructure_errors=True, runtime_probe_ok=True |
| wall ≤1.5× | FAIL | 1.7285× |
| main tokens ≤2.0× | FAIL | 3.0561× |
| aggregate tokens ≤2.0× | FAIL | 3.1428× |
| both judges mean higher | FAIL | J1={'native': 32.0, 'ckrs': 31.75}, J2={'native': 31.75, 'ckrs': 31.5} |
| preference majority | FAIL | {'native': 4, 'ckrs': 4, 'tie': 0} |
| CKRS critical errors = 0 | PASS | CKRS=0 |

## 5. 證據與限制

- 輔助 usage audit（非預先登記 gate）：CKRS 命令含 CKRS CLI/skill marker 4/4、Native 0/4；raw stdout 任意 marker：CKRS 4/4、Native 0/4。
- 4 題 dev-split pilot，每臂每題 1 repeat（共 8 格），非 held-out formal benchmark，不可外推為所有研究任務全面勝出。
- 僅測試單一模型/供應鏈：opencode-go/deepseek-v4.1-flash（reasoning high）經 loopback router。
- 每格 cwd/CODEX_HOME 邏輯隔離不是 OS 安全邊界；憑證複本已於執行後移除。
- 盲評者為 fresh-context 子代理，受指示只讀 judge_input；評分仍有人工判準差異。
- 報告內文可能自述工具/方法；盲評指令要求只評內容，但無法完全消除。
- pilot 只代表這 4 題與此語料的 directional evidence。
- 有成本門檻未通過；見 gates。

- 完整結構化資料：`result.json`；盲化 mapping：`control/rfc_mapping.json`；裁判原始回覆：`judges/j1_result.json`、`judges/j2_result.json`；盲化檔清單：`blind-manifest.json`。
