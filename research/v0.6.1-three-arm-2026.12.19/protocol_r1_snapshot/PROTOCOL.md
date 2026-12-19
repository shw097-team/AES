# Frozen protocol — CKRS v0.6.1 / v0.5.0 / Native three-arm pilot

狀態：**FROZEN before any measured cell**

## 1. 目的與合理規模

本輪不是完整正式 benchmark，而是個人／社群可負擔、可重現、能支持工程決策的三臂 pilot：

- **Preflight：** 1 題（S1-02）× 3 臂 × 1 repeat = 3 個不計分 cells。
- **Measurement：** 4 題（S1-02、S2-03、S3-02、S4-03）× 3 臂 × 1 repeat = 12 個 cells；相對於 3 臂、48 題、2 repeats 的 288 格設計為 1/24。
- 4 題沿用 v0.5 public-RFC pilot 與 v0.6.0 R1 的重疊題，allow 同題跨版本比較；不聲稱 held-out formal benchmark。
- 2 位 fresh-context 盲評，每位只看中性化 judge input。

## 2. 三臂與材料

- `ckrs061` = canonical product `product/CKRS-c01`（plugin v0.6.1，tree `3e1a11d33d496e24f68584097fd93e814373954d409305be408509c15c8ec3cd`）。
- `ckrs050` = 由 frozen `releases/ckrs-0.5.0-skills-plugin.zip` 解出的 marketplace source（plugin v0.5.0，tree `6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f`）。
- `native` = Native Codex，不安裝 CKRS、不帶 CKRS config/cache。
- 每 cell 經官方 `codex plugin marketplace add` / `codex plugin add` 安裝至自己的新 `CODEX_HOME`；source 內容不可在安裝後變更。
- 語料：frozen public RFC 6749/7636/9449/9700，四檔 hash 記於 `tasks.json`。
- 單一模型：`opencode-go/deepseek-v4.1-flash`，reasoning `high`，經本輪專用 loopback `127.0.0.1:10103/v1`（原 `10102` 在 pre-cell 啟動時回報 `EADDRINUSE`；改用未被占用、相同模型與路由程式碼的專用埠）。

## 3. 唯一 Prompt 差異

每個 task 的任務句、引用要求與輸出要求完全相同；只有前置 mount 指示不同：

```text
ckrs061: 你必須掛載使用 CKRS v0.6.1 外掛程式 + 對應工具鏈。
ckrs050: 你必須掛載使用 CKRS v0.5.0 外掛程式 + 對應工具鏈。
native:  你必須不掛載使用 CKRS 外掛程式 + 對應工具鏈。
```

版本名稱是 treatment identity 的必要部分；Native 不取得版本提示。不得另加「請用 Goal/Plan/subagent」等 method 指示；這必須由 CKRS v0.6.1 外掛自行觸發。

## 4. Validity / isolation

全部 cells 必須：exit 0、非 timeout、task_complete、token telemetry 可讀、main/aggregate tokens 非 null、無 seed mutation、無 infrastructure error、runtime probe ok、`CODEX_HOME`/`TEMP`/`TMP` 隔離；CKRS arms 的 installed version/tree 精確相符；Native 無 CKRS cache/config/marker。

## 5. Treatment / activation

- **v0.6.1 activation（硬閘門）：** main rollout 必須有結構化事件：`host-activation-probe` → `research-bootstrap` → 至少 2 個 native spawn（及後續 wait/close 完成證據）→ `host-receipt-verify --phase activation` → 受 gate 的 retrieval → `host-receipt-verify --phase completion` → `research-closeout`。必須有 native Goal tool（或等效實際 goal 工具呼叫）；Plan 可為 native plan tool 或 skill 允許的 portable ExecPlan fallback（run-dir 內 `execplan.json` 存在）。若 v0.6.1 未出現此 orchestration，標 `INVALID_TREATMENT` / `BLOCKED_HOST_CAPABILITY`，不得把它的答題品質當作有效 v0.6.1 treatment。
- **v0.5.0 activation：** 至少一個實際 v0.5.0 CKRS CLI invocation 或 v0.5.0 SKILL 讀取；不得出現 v0.6.1-only gate 當作已套用 treatment。
- **Native 污染：** 任何 CKRS CLI invocation、CKRS SKILL read、CKRS cache/config 或 `.ckrs` activity 即 `INVALID_TREATMENT`。

activation 只作 treatment 有效性與工程觀測；不作研究品質分數。

## 6. Quality gate（品質優先）

2 位盲評依 `rubric.json` 8 維（0–4，/32）及各 task required points 評分。

- **Ceiling gate：** 任一臂 ceiling rate ≥25% 或任一臂 mean ≥ 90% max，或非有限分數/分數越界/覆蓋不匹配 → `EVAL_INVALID_CEILING`。
- **G1 vs Native：** 兩位裁判各自的 v0.6.1 case mean 都嚴格高於 Native；合計 task preference votes v0.6.1 嚴格多於 Native；v0.6.1 critical errors = 0；required-point coverage 不低於 Native。
- **G1-upgrade vs v0.5.0：** 用同一規則比較 v0.6.1 與 v0.5.0，供升級裁決；它不取代 vs Native gate，也不因統計上「有進步」就宣稱全面勝出。
- 任一 quality gate 未全數成立 → `QUALITY_NOT_PROVEN`；不得宣稱勝 Native 或勝 v0.5.0。

## 7. Cost gate（只在品質 gate 通過後宣讀）

對 Native 與 v0.5.0 分別報 pooled mean（wall=`activity_seconds`、main tokens、aggregate tokens、elapsed）及 task-level ratio mean/p90/max。最佳期待帶為三項 pooled mean ≤4.0× Native（2.0× 另記 stretch）；不強求，也不以成本優勢掩蓋品質。

## 8. Blind audit

盲評輸入只能有中性 CASE id、rubric、task required points、answer/report/final message。不得含 `.ckrs*`、gate/receipt/ledger/budget 或其他 arm marker。交付檔內容若含 arm marker，先做只影響方法標籤的 redaction；保存原始 SHA、redaction 紀錄與 sanitized tree SHA。無法去除的內容命中 → `INVALID_BLINDING`，不得盲評後冒充有效。

## 9. 裁決優先序

`INVALID` > `INVALID_TREATMENT` > `INVALID_BLINDING` / `EVAL_INVALID_CEILING` > `QUALITY_NOT_PROVEN` > `QUALITY_PILOT_PASS_*`。

成本僅在 `QUALITY_PILOT_PASS_VS_NATIVE` 後宣讀；`QUALITY_UPGRADE_VS_050` 分開回報。
