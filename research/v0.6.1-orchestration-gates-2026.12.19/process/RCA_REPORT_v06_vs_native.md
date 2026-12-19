# CKRS v0.6 對照 Native：RCA、架構裁決、升級與回歸方案

> 研究角色：獨立 RCA／升級評審  
> 證據基準：凍結的 `ab_native_comparison_r1`（2026-12-19）與 CKRS v0.6.0 candidate tree `cc236662…`  
> 關聯交付：`../ckrs-v06-arch-fit-2026.12.19/research-report.md`、`../ckrs-v06-arch-fit-2026.12.19/report-audit.json`、`../ckrs-v06-arch-fit-2026.12.19/delivery-manifest.json`

## 0. 最終裁決

1. **前輪系統裁決 `QUALITY_NOT_PROVEN` 正確，必須保留。**
2. **「CKRS 的品質輸給 Native」不是本次資料支持的結論。** 合併裁判總分 CKRS **376** vs Native **375**（每案 `/64`：62.6667 vs 62.5；差 0.0833/32＝0.26%）；逐維度與 requirement coverage 幾乎重合。偏好票 Native 6–4 的表面優勢，建立在滿分天花板、同分仍投偏好、兩位評審不獨立與盲化洩漏之上，不能升格為品質判決。
3. **也不能宣稱 CKRS 已勝 Native。** 原協定的 G1 四條件只通過 required-point non-inferiority；「雙裁判平均都更高」「偏好票多數」「CKRS critical errors=0」皆未通過。正確結論是：**這次試驗未證明 CKRS 的品質優勢，也未證明 Native 的品質優勢。**
4. **真正主因已高信心定位：v0.6 的 Native orchestration 契約在受測 CKRS cells 中未被啟動。** 6/6 CKRS cells 的 Goal／ExecPlan／subagent orchestration 工具呼叫數為 **0**，`research-bootstrap`、`host-receipt-verify`、`research-closeout`、`jit-advance-*` 實際呼叫皆為 **0**；5/6 未讀 `research/SKILL.md`，其餘 1 格只讀到第 70–105 行，6/6 都未讀 mandatory 區塊第 12–46 行。此次比較實際上是「Native」對「Native＋部分 CKRS 檢索／證據輔助」，不是「Native」對「Native Goal／Plan／多子代理＋CKRS」。
5. **產品缺陷分類：** 主要不是 JIT、證據、檢索核心或模型推理能力不如 Native，而是 **控制面接縫缺陷**：唯一強制契約放在最不易被選中的 `research` Skill body、dispatch 無生命週期閘門、bootstrap 僅宣告而非探測宿主能力、預算只 advisory、harness treatment gate 只觀測不拒收 CKRS 未啟動的 cell。這是產品候選版的實作／部署缺陷，不是「CKRS 架構本質註定較弱」。
6. **測試方法缺陷同步成立：** 天花板效應（17/24 judge×case 滿分 32/32；8/12 案兩裁判皆 64/64；179/192 維度分為 4）、盲化洩漏（5/6 CKRS judge inputs 可見 `.ckrs*` 產物 vs Native 0/6）、評分者缺乏完整 RFC oracle、critical-error 定義不一致、事後 manifest 漂移、以及把重複評分當成 12 張獨立偏好票。這些使本輪不能作方向性優勝裁決，但**不推翻**已觀測到的 activation 事實。
7. **架構追加裁決：不深度重寫 CKRS；做一次「控制面薄接縫重構」。** 保留 Native Codex 作為唯一 Goal／Plan／subagent／tool 執行宿主；CKRS 只補研究紀律、證據、JIT 缺口收斂與交付閘門。這符合 Native-first、Reuse-first、不建第二 Runtime／scheduler／Agent OS 的原始設計；另建 orchestrator 會重作 Native 並違反原意。

---

## 1. Comparison｜對照結果與成本

### 1.1 設計與有效性

- 公開 RFC pilot：6 題 × 2 arms × 1 repeat = **12 cells**；任務為 `S1-02, S2-03, S3-02, S3-07, S4-03, S4-04`。
- 12/12 cells 有效，退出碼 0，無 seed mutation、無沙盒基礎設施錯誤；CKRS 安裝樹版本與 treatment 樹匹配。
- 兩個獨立新上下文 judge：J1、J2。
- 來源：`work/ckrs-v06-native-ab-2026.12.19/ab_native_comparison_r1/result.json`、`FINAL_REPORT.md`、`AB_RESULT.md`。

### 1.2 品質

| 指標 | Native | CKRS v0.6 | 判讀 |
|---|---:|---:|---|
| 合併總分（/384） | 375 | 376 | CKRS +1 分；平均 `/32` 為 31.250 vs 31.333，差 0.0833＝0.26% |
| 合併每案均分（/64） | 62.500 | 62.667 | 差距在同一分數尺度內極小 |
| J1 每案均分（/32） | 31.333（188/6） | 31.333（188/6） | 完全平手 |
| J2 每案均分（/32） | 31.167（187/6） | 31.333（188/6） | CKRS +0.166，單一維度／單一評分差 |
| 偏好票（J1＋J2） | 6 | 4 | tie 2；J1 為 Native 4／CKRS 1／tie 1；J2 為 Native 2／CKRS 3／tie 1 |
| Critical errors（兩裁判合計） | 1 | 1 | 均為 J1 在 S3-07 標記；J2 同一缺漏卻記 0 |
| Required-point coverage | 24/25＝0.96 | 24/25＝0.96 | 相等，non-inferiority 通過 |

**G1 四條件結果：** 只通過 required-point non-inferiority；`both_judges_case_mean_ckrs_gt_native=false`、`preference_ckrs_votes_gt_native=false`、`ckrs_critical_errors_zero=false`；G1 `pass=false`。因此 G2 成本門檻的條件性優勝敘述未取得資格。

### 1.3 成本

| 指標 | Native 平均 | CKRS 平均 | 倍率 |
|---|---:|---:|---:|
| wall activity | 176.275 s | 225.319 s | **1.2782×** |
| elapsed | 177.247 s | 226.359 s | **1.2771×** |
| main tokens | 278,231 | 767,809.167 | **2.7596×** |
| aggregate tokens | 278,231 | 786,843.500 | **2.8280×** |

- Task-level 分布：wall mean ratio 1.4155×、p90/max **2.9618×**；main tokens mean ratio **5.2016×**、p90/max **13.0328×**；S3-07 為 **13.033×**，S3-02 為 **0.196×**。
- 因此 pooled mean 的「wall <2×、tokens <3×」掩蓋了尾部失控：tokens 任務平均已達 5.20×，最高 13.03×。這與預算只 advisory、沒有跨 call 硬限制一致，不能用來宣稱「已落在 2–4×」；最佳期待的達成度是「部分平均指標通過、尾部與任務平均未通過」。

### 1.4 Activation／treatment 事實

| 證據 | 結果 |
|---|---|
| CKRS CLI 有實際呼叫的 cells | 6/6 |
| 有 `orchestration_tool_call_count > 0` 的 CKRS cells | **0/6** |
| 有 `research-bootstrap`／`host-receipt-verify`／`research-closeout`／`jit-advance-*` | **0/6** |
| 有 `search-batch` 的 cells | 2/6（S3-07 3 次；S4-04 2 次） |
| 完整讀過 `research/SKILL.md` mandatory 區塊的 cells | **0/6** |
| Skill 讀取型態 | S1-02、S2-03、S3-07 僅讀 `knowledge-search`；S3-02 僅讀 `technical-investigation`；S4-03 讀 `technical-investigation`＋`knowledge-search`；S4-04 讀兩者並只讀 `research/SKILL.md` 第 70–105 行 |

來源：`ab_native_comparison_r1/analysis/activation-audit-extended.json` 的 rows；rollout 與 Skill 讀取事件交叉核對。**可以證實的是 0 次實際 orchestration 呼叫；`codex exec` 宿主究竟是工具未暴露或已暴露但未被模型選用，rollout 本身不足以分辨，標記為 `UNVERIFIED_HOST_EXPOSURE`。**

---

## 2. Root Cause｜根因樹與責任歸屬

### 2.1 症狀到根因

```
「CKRS 品質未勝出」的表象
├─ A. 受測介入實際沒有啟動（產品控制面缺陷 + harness 放行）
│  ├─ A1 唯一 mandatory 契約只在 research/SKILL.md:12-46
│  ├─ A2 knowledge-search 與 technical-investigation 入口沒有同一段 guard
│  ├─ A3 cli.py 只做名稱 dispatch，search/research 沒有 bootstrap/activation 前置門檻
│  ├─ A4 research-bootstrap 只回 HOST_RECEIPT_REQUIRED，未探測宿主能力
│  └─ A5 protocol 的 treatment gate 只觀測 CLI/skill，不拒收 orchestration=0 的 cell
├─ B. 評分工具飽和且解析度不足（測試方法缺陷）
│  ├─ B1 17/24 judge×case 為 32/32；8/12 案兩裁判皆 64/64；179/192 維度=4
│  ├─ B2 7/12 judge×task 決策為 tie 或同分；5/10 非 tie 偏好是在雙方 32-32 下選出
│  └─ B3 兩裁判偏好一致率 4/6、κ≈0.50；judge-case 不是獨立樣本
├─ C. 評分輸入不嚴格盲化與 oracle 不足（方法缺陷）
│  ├─ C1 5/6 CKRS judge inputs 有 .ckrs* 產物（82/5/58/20/18 個），Native 0/6
│  ├─ C2 judge 輸入缺完整 RFC 原文，147 檔僅 JSON/TXT、0 RFC，但 evidence_traceability 24/24 給 4
│  └─ C3 critical-error 定義不一致：J1 將 S3-07 漏 P3 記 critical，J2 同缺漏記 0
├─ D. 成本尾部失控（產品次級缺陷 + 指標呈現）
│  ├─ D1 budget profile enforcement 為 ADVISORY
│  ├─ D2 search/research 未接上可拒絕超限的 BudgetLedger；只有單次 query 上限
│  └─ D3 pooled mean 稀釋 S3-07 13.03× 的尾部；S3-02 0.196× 反向下拉平均
└─ E. 報告完整性（數值無害但流程應修）
   └─ E1 run-meta manifest hash 2598c945… 與 result.json 626d047e… 不同；自述為事後改聚合文字；原始資料可重算吻合
```

### 2.2 鑑定分類

| 類別 | 判定 | 高信心依據 |
|---|---|---|
| 產品缺陷 | **成立，主因** | 三個入口的 mandatory guard 不對稱；dispatch 無 gate；bootstrap 不是 capability probe；預算無硬限；6/6 cells 未啟動 native orchestration |
| 啟動失效 | **成立，且幾乎全面（0/6）** | 0 次 Goal/Plan/spawn；0 次 bootstrap／receipt／closeout；6/6 未載入 mandatory 契約 |
| 測試方法問題 | **成立，妨礙方向性判決** | 天花板 17/24；盲化洩漏 5/6 vs 0/6；preference 與同分矛盾；judge 不獨立；critical-error 不一致；manifest 事後變更 |
| 效果本身（CKRS 研究能力較弱） | **未成立；不被支持** | 376 vs 375、24/25 vs 24/25、J1 完全平手；唯一有效測得的是部分 CKRS 檢索輔助，不是完整 Native+CKRS 介入 |

### 2.3 產品程式碼接縫證據

- `plugin-dist/ckrs/skills/research/SKILL.md:12` 才開始 `Native Orchestration (MANDATORY)`；`knowledge-search/SKILL.md:8` 只描述檢索、`technical-investigation/SKILL.md:8` 只描述調查，兩者均無同一段入口 guard，frontmatter 亦未提示。
- `plugin-dist/ckrs/scripts/ckrs_runtime/cli.py:61-73` 解析命令後直接 `handler(...)`，沒有 run-dir、bootstrap、activation 或 lane actor 檢查。
- `plugin-dist/ckrs/scripts/ckrs_runtime/orchestration.py:148` 的 bootstrap 只把 `host_capability` 標成 `HOST_RECEIPT_REQUIRED`；它不執行宿主能力探測。
- `plugin-dist/ckrs/scripts/ckrs_runtime/brief.py:438-450` 的 budget profile 明載 `enforcement=ADVISORY_UNLESS_HOST_BUDGET_LEDGER_ENFORCED`。
- `core.py` 已有可拒絕超額的 ledger 機制，但未接入 `search`／`search-batch`／`engineering-research` 的控制流程。
- v0.6 自己已聲明不新增 second runtime（`openspec/changes/native-orchestration-v060/proposal.md:26-27`）；因此重寫核心不能對應這次失敗的實際位置。

### 2.4 角色歸因（為何不是「研究效果本身」）

實驗的介入（treatment）是「Native 能力＋CKRS 的 Goal/ExecPlan/唯讀多子代理研究流程＋證據／JIT／預算治理」。實際被測到的 CKRS 大多只是 `exec_command` 呼叫 `ckrs.py search`／`version`；模型沒有載入契約，宿主工具呼叫為零，harness 也沒有拒收。這在實驗設計上等同 **treatment not delivered**。把未交付的介入歸因成「CKRS 品質較差」是無效推論。

另一方面，R1 仍提供兩個有效產品訊號：**入口可發現性／強制力不足**，以及**預算尾部無法約束**。這兩項足以支持升級；不足以支持宣稱任何一方的品質優勢。

---

## 3. 追加架構裁決｜深度重構還是貼合 Native？

完整 CKRS 研究軌見 `work/ckrs-v06-arch-fit-2026.12.19/research-report.md`；其 JIT O0–O8 已完成，`report-audit` 通過五個 requested dimensions（14 locators、0 errors；926 檔來源清單的 coverage 為 0.0238 僅屬非 strict 警告）。

### 3.1 原始意圖與設計原意

- 核心結論是 **以 Native Codex 為唯一通用 Agent 宿主**、成熟工具可組合、CKRS 為獨立產品、Runtime 不依賴 PA-ASES（`MASTER-BLUEPRINT.md:7`）。
- 原則是 **Native-first、Reuse-first、完整能力先行、避免純 Router**（`MASTER-BLUEPRINT.md:110`）。
- 非目標明列：**不建新的全域 Agent OS／Runtime、Provider registry engine、scheduler、第二 Tracker、第二 RAG 平台、第二 Compiler**（`MASTER-BLUEPRINT.md:175`）。
- Native Subagents 只繼承能力目標，**不繼承固定生命周期與 dispatcher**（`MASTER-BLUEPRINT.md:189`）；工作流是 **Native composition，不是永久狀態機**（`MASTER-BLUEPRINT.md:339`）。
- REQ-CKRS-02 要求優先 Codex Runtime、Skills／MCP／Plugins，能力先行、只補必要接縫，**不設第二通用 Runtime／scheduler／router／knowledge platform**（`MASTER-BLUEPRINT.md:444`）。
- PACK03 也把 Native Codex 列為唯一通用 Agent 宿主，QMD／Docling／RAGFlow／specialists 是被組合的能力（`packs/03-architecture-contracts.md:5`）。

### 3.2 原意與最新要求的張力

原藍圖寫「多子代理預設開、簡單單線合法」（`MASTER-BLUEPRINT.md:350`；REQ-CKRS-15 見 `MASTER-BLUEPRINT.md:678`），而 v0.6 規定每個 research mode 都要求 Native Goal、ExecPlan、至少 2 條唯讀 lanes（`V0.6-CANDIDATE.md:15-17`）。兩者只能在責任邊界清楚時並存：

- **研究任務**：一律 Native Goal／ExecPlan／2–4 唯讀 lanes，Main 唯一 canonical writer；這是使用者最新要求，保留。
- **非研究的原子檢索**（單一授權檔案精確查詢等）：標 `NON_RESEARCH_ATOMIC`，保持低摩擦、不 spawn lanes，也不得冒充完整研究。
- 把原子查詢強制升級成完整研究，會直接違反「簡單任務只用必要步驟」，並把 1+1 的成本優勢變成 1+1 的額外開銷。

### 3.3 裁決與設計理由

**裁決：不深度重構；做控制面薄接縫重構。**

1. CKRS 只需做 Native 不做的研究治理：來源授權與覆蓋、證據軸與位置、JIT 缺口收斂、單一 writer、預算與 manifest。
2. Native 繼續負責：Goal 終止條件、Plan 狀態、subagent 排程與 context 隔離、工具／權限／取消。
3. 目前真正壞掉的是 **控制面未被強制**：入口、dispatch、receipt、budget、harness gate；JIT／evidence／manifest 資料面並無需重寫。
4. 深度重構或另建 orchestrator 會造成兩個狀態源、重複 cancellation／budget／planner，直接違反 Native-first 與非目標；即使功能看似更「完整」，也失去與 Codex 的貼合性。
5. 1+1>2 的來源是 **Native 的平行探索／上下文隔離 × CKRS 的證據、反證、來源覆蓋與缺口收斂**；乘積成立的先決條件是 CKRS guard 能可靠路由、在 rollout 中可觀測、以宿主 receipt 做 fail-closed。這一輪沒有測到這個乘積。

### 3.4 保留／修改邊界

| 保留（核心資產） | 修改（薄接縫） |
|---|---|
| JIT O0–O8 與 O1b/O3b gap loop | 三份 SKILL 的共同前置 guard 與 frontmatter 路由描述 |
| Evidence axes、來源獨立性、反證與 coverage | `cli.py` dispatch 介面：run-dir、actor role、ACTIVE gate |
| QMD／parser／KB／specialist adapters | `orchestration.py`：capability probe、activation/completion receipt、lane 限制 |
| report-audit、manifest、單一 canonical writer | `brief.py`／`core.py`：可選的硬預算 ledger 與 charge |
| 單一 Plugin、單一 Runtime、不依賴 PA-ASES | harness：treatment gate、盲化清理、rubric anchors、ceiling gate |

---

## 4. 可執行升級方案（v0.6.1-gates 候選）

> 工作邊界：另開 worktree 與新 protocol，不改 `main`、`v0.5.0`、已凍結 R1 與舊 protocol。建議：
> `P061 = work/ckrs-v061-gates-2026.12.19/product`  
> `H061 = work/ckrs-v061-ab-2026.12.19/protocol`  
> `R2 = work/ckrs-v061-ab-2026.12.19/ab_native_comparison_r2`

### 4.1 P0：入口與 Runtime 的 fail-closed 契約

**檔案：**

- `plugin-dist/ckrs/skills/research/SKILL.md`
- `plugin-dist/ckrs/skills/knowledge-search/SKILL.md`
- `plugin-dist/ckrs/skills/technical-investigation/SKILL.md`
- `plugin-dist/ckrs/scripts/ckrs_runtime/cli.py`
- `plugin-dist/ckrs/scripts/ckrs_runtime/orchestration.py`
- `plugin-dist/ckrs/scripts/ckrs_runtime/builtin.py`
- `plugin-dist/ckrs/scripts/ckrs_runtime/artifacts.py`

**施工內容：**

1. **三入口同源 guard**：在三個 `SKILL.md` 放入完全相同的 4–5 行 guard，frontmatter description 亦明示「研究任務先走 native Goal／ExecPlan／2–4 唯讀 lanes；純原子檢索標 `NON_RESEARCH_ATOMIC`」。不再只靠 `research` Skill body。
2. **新增 `host-activation-probe`**：接收實際可得工具清單／能力觀測，檢查 Goal、Plan（或明確 portable ExecPlan fallback）、`spawn_agent`、`send_input`、`wait_agent`、`close_agent`。缺少時回非零 `BLOCKED_HOST_CAPABILITY`，不得建立研究 lanes 或任何 search 效果。
3. **run-dir 綁定的生命週期**：
   - `research-bootstrap` 產生 `brief.json`、`goal-card.json`、`execplan.json`、`jit-state.json`、`lane-1..N.md`、`research-gate.json`，初始 `PENDING_HOST_ACTIVATION`。
   - Main 建真 Native Goal／ExecPlan、spawn 2–4 條唯讀 lanes；`host-receipt-verify --phase activation` 驗證至少 2 個不同 agent、唯讀、非 canonical writer、spawn 事件、Goal/Plan 欄位與 run digest 綁定，寫 `host-activation.json`，狀態轉 `ACTIVE`。
   - 完成後以 `host-receipt-verify --phase completion` 驗證 wait/close/completed；`research-closeout` 需 activation＋completion 與 report-audit／ledger／manifest 都成功。
4. **dispatch deny-by-default**：`cli.py` 在 handler 前載入 gate。研究效果命令必須帶 `--run-dir` 且 gate 為 `ACTIVE`；`--actor` 為 `main` 或 `lane:<agent_id>`；lane 對 canonical／final（`report-audit`、`manifest-*`、`research-closeout`、`jit-advance*`）一律 `ACTIVATION_ROLE_FORBIDDEN`。gate 或 brief/execplan 被改動即 `ACTIVATION_STALE`。
5. **相容性**：不帶 `--run-dir` 的舊 `search`／parser 原子操作維持可用並標 `NON_RESEARCH_ATOMIC`；研究型 gated 模式未具 receipt 時拒絕。
6. **manifest 控制檔**：把 gate、receipt、budget control files 加入 manifest control exclusion，避免 manifest 自失效。

**錯誤碼：** `ACTIVATION_REQUIRED`、`ACTIVATION_STALE`、`ACTIVATION_ROLE_FORBIDDEN`、`BLOCKED_HOST_CAPABILITY`、`HOST_AUTHENTICITY_UNVERIFIED`、`NON_RESEARCH_ATOMIC`。  
`host-receipt-verify` 僅驗結構與 run binding，固定 `host_authenticity_verified=false`；正式 treatment 證據必須由 harness 獨立交叉讀 rollout，不能把本機 receipt 當密碼學真證明。

### 4.2 P0：Harness treatment gate 與能力 preflight

**檔案：** `H061/run_fair_ab.py`、`H061/run_rfc_pilot.py`、`H061/aggregate_rfc_results.py`、`H061/PROTOCOL.md`。

1. **Capability preflight**：正式跑任何 cell 前先探測宿主 Goal／Plan／spawn 能力；缺失立刻回 `BLOCKED_HOST_CAPABILITY`，不浪費整批 A/B。
2. **`INVALID_TREATMENT` 條件**：每個 CKRS cell 必須在首次內容檢索前出現 `research-bootstrap`；rollout 中要有 Goal 更新、ExecPlan、至少 2 個不同 `spawn_agent`；首次實質檢索前有 `phase activation` receipt；結尾有 wait/close 與 `research-closeout`；Native arm 零 CKRS CLI／Skill 讀取。任一缺失即該 cell／run 為無效 treatment，不再算有效結果。
3. 保留舊 R1 之有效性欄位不重寫；R2 另開 manifest，不可在 R1 事後套新 gate 改判。

### 4.3 P1：預算硬閘門

**檔案：** `core.py`、`cli.py`、`knowledge-search/ckrs_module.py`、`technical-investigation/references/ckrs_module.py`、profile 設定。

1. bootstrap 建 `tool-budget.json`，只記 runtime 真正觀察到的 deterministic counters（search rounds、queries、drilldowns、gated CLI calls），**不造 token／wall 假 telemetry**。
2. 在 gated handler 前以短檔案鎖／atomic replace 扣款，並發 lanes 不可超額；同一 query 去重後才計費；失敗不可重複扣或留下新 ledger。
3. 初始 profile 上限（E0 校準後、E1 前凍結）：

| profile | lanes | gap rounds | search rounds | total queries | drilldowns | gated CLI calls |
|---|---:|---:|---:|---:|---:|---:|
| `short_fast` | 2 | 1 | 2 | 6 | 0 | 8 |
| `standard` | 2–3 | 2 | 4 | 16 | 1 | 16 |
| `deep` | 2–4 | 2 | 6 | 24 | 3 | 28 |

4. Soft limit 回 `SEARCH_BUDGET_SOFT_LIMIT`，要求停止檢索並以現有證據交 `LIMITED`；hard limit 回 `SEARCH_BUDGET_EXHAUSTED`。不得 reset、靜默擴張、或以無授權 `PASS` 結案；只能依 Owner 明示核准的 extension 留 hash／期限。
5. 宿主若無法可靠 hard-stop token／wall，報告固定 `HOST_BUDGET_ENFORCEMENT=UNAVAILABLE`；不把理論上限寫成已強制。

### 4.4 P0：評測盲化、rubric 與方法重整

**檔案：** `H061/run_fair_ab.py`、`H061/prepare_rfc_judge_inputs.py`、新增 `H061/blind_audit.py`、`H061/aggregate_rfc_results.py`、`H061/rubric.json`、`H061/PROTOCOL.md`。

1. **盲化 fail-closed**：delivery 與 judge copy 排除任何 `.ckrs*`、`.qmd`、`searches`、`__pycache__`、`.git`、工具 ledger／receipt／gate／budget／jit state；內容掃描 `CKRS`、`ckrs.py`、`plugin-dist`、`ckrs-local`、`research-bootstrap` 等 arm marker。prepare 先寫暫存，`blind_audit` 零 findings 才原子更名 `judge_input`；有 hit 即 exit 3，不派 judge。aggregate 必須驗 blind-audit hash／tree digest，缺失或失敗即 `INVALID_BLINDING`。
2. **補 oracle**：judge input 加入 pinned 原始 RFC 全文（或等價可定位 oracle），不再讓評分者在零原文下猜 `evidence_traceability`。
3. **rubric 升解析度**：每個 required point 0/1/2（缺／部分／完整且可核對 locator）；加入 negative items（false premise、未處理反證、把推論寫成 RFC MUST、漏必備點）；保留 critical-error hard gate；定義固定 checklist，分歧由第三人裁決。任務分數正規化 0–1，task 等權。
4. **統計單位改 task**：n=6 的 judge-case 不能當 12 票；主要指標為 paired score delta 與 adjudicated preference 的 task-level 95% CI；次要報 ICC／裁判分歧。預先登錄門檻，不做事後改判。
5. **天花板閘門**：任一臂 `ceiling_rate >=25%`（滿分案件占比）或平均分 ≥90% 滿分，判 `EVAL_INVALID_CEILING`，不得解讀為「雙方一樣好」。
6. **manifest 凍結**：協定 manifest hash 在 run 前鎖定，post-run 改動即 invalid；原 R1 的 2598c945… vs 626d047e… 差異只作為歷史流程缺陷保留，不改舊資料。

### 4.5 回歸與測試矩陣

**產品回歸（P061）：**

- 三份 `SKILL.md` 均含同一 guard markers；缺 guard 即 fail。
- capability 缺 Goal／spawn／send_input → `BLOCKED_HOST_CAPABILITY`；bootstrap 不建 lane。
- 未 bootstrap／未 activation 的 search-batch／engineering-research／evidence-* → 非零；lane 執行 canonical／final → `ACTIVATION_ROLE_FORBIDDEN`；篡改 brief／execplan／跨 run 複製 gate → `ACTIVATION_STALE`。
- closeout 缺 activation／completion／query ledger 或 manifest 驗證失敗 → 非零。
- budget soft/hard、並發扣款、去重、失敗不重扣、無 reset、無授權擴張。
- symlink／reparse／`..`／跨 run path 拒絕；既有 `host-receipt-verify` 十項負測全部保留。
- 全套 `pytest -q`、plugin self-sufficiency、package tree SHA 與 candidate manifest 重簽；workflow 納入新測試檔。

**Protocol 回歸（H061）：**

- 重現 R1 leak fixture 時 blind audit 必須 fail；`.ckrs/`／`.ckrs-ledger/`／`.ckrs-tmp/`／大小寫變體／巢狀目錄全排除；j1/j2 tree hash 相符。
- 任一 treatment 缺失（無 Goal、單 lane、先 search 後 spawn、無 closeout、Native 出現 CKRS activity）→ `INVALID_TREATMENT`。
- 滿分 32/32 fixture → `EVAL_INVALID_CEILING`；盲化缺失優先於品質 verdict → `INVALID_BLINDING`。
- manifest hash 固定的 paired fixture；第三人裁決與 task-level CI；確認 G2 只在 G1 通過後宣稱。

---

## 5. 重新驗收設計與成本控制

### 5.1 兩階段最低可行測試

- **E0｜4 題 dev micro-pilot**：4 題 × 2 arms × 1 repeat = 8 cells。只驗證 capability preflight、ACTIVE treatment、盲化零殘留、budget 扣款／並發與 ceiling gate，不作品質優勢宣稱。
- **E1｜16 題 held-out confirmatory**：16 題 × 2 arms × 1 repeat = **32 cells**。先用 Native-only calibration 題庫篩出非飽和「多跳／false premise／跨版本衝突／規範強度／missing-spec／negative-test」題，約 25% easy、50% medium、25% hard；不以 CKRS 結果選題。這是 R1 12 cells 的 2.67 倍，仍遠低於 288-cell 正式矩陣，符合個人／社群私用的合理成本。
- 若資源縮限到 12 題以下，只准標 `DIRECTIONAL_PILOT`，不得稱高信心確認。兩個固定盲評；偏好不一致或 tie 由第三人裁決；每題 pair 先後順序隨機化。

### 5.2 E1 的成功／失敗閘門

| Gate | 通過條件 | 不通過的正式結果 |
|---|---|---|
| Validity | 所有 cells 有效、exit 0、0 seed mutation／infra error | `INVALID_RUN` |
| Treatment | CKRS cells 有真 Goal／Plan／≥2 spawn、bootstrap→activation→search→closeout 順序；Native 0 CKRS 活動 | `INVALID_TREATMENT` |
| Blinding | blind audit 0 findings、oracle 在 judge input、hash 相符 | `INVALID_BLINDING` |
| Ceiling | 兩臂 ceiling_rate <25%、平均 <90% | `EVAL_INVALID_CEILING` |
| G1 Quality | paired normalized score delta task-level 95% CI 下界 >0；adjudicated preference win rate 下界 >0.5；CKRS critical errors＝0；required-point coverage non-inferior | `QUALITY_NOT_PROVEN` |
| G2 Cost | **只在 G1 通過後**：pooled mean ≤4×（stretch ≤2×），task-ratio mean／median／p90／max 全揭露；無不可控長尾 | 品質勝出已成立，但成本僅部分達標；不得倒推 G1 |

### 5.3 施工順序與停止線

1. **M0 凍結基線**：建 `P061`／`H061`／`R2`，記錄 `cff2073`／tree `cc236662…`／R1 manifest，不改任何冷凍檔。
2. **M1 入口＋activation gate**：三 Skill、probe、gate、dispatch、closeout 與單元／整合測試通過。
3. **M2 Budget＋harness treatment**：硬預算、rollout 交叉核對、capability preflight、protocol fixtures 通過。
4. **M3 盲化＋rubric**：blind audit、oracle、per-point rubric、ceiling gate、task-level 統計 fixtures 通過。
5. **M4 E0 微試**：8 cells；要求 8/8 有效 treatment、0 leak、0 seed mutation、budget 可重現；否則停在對應 `BLOCKED_HOST_CAPABILITY`／`INVALID_*`。
6. **M5 E1 確認性**：32 cells；依預先登錄 gates 判。只有 G1 通過才啟動品質勝出與 G2 成本宣稱。
7. **Rollback**：任一 gate bypass、凍結 hash 變動、blind 漏檢、activation 順序錯判、預算並發超額或完整 pytest 失敗，立即停止新 run、保留證據為 `ABORTED_INVALID`，回復 `cff2073` 或維持現行正式 `v0.5.0`；不得刪改 R1／R2 資料，重跑必開新版本與新 manifest。

---

## 6. 外部資料交叉檢查（透明限制）

本輪外部搜尋受到工具 `web search limit reached for this turn` 截斷，只有部分查詢完成；以下只作設計交叉檢查，**不充當新 benchmark 實證**。

- 官方文件（返回片段未顯示日期，屬無日期證據）：
  - OpenAI Developers, *Skills – Plugins*：Skill 是 `SKILL.md` metadata／instructions 加可選 references、scripts、templates、assets（https://developers.openai.com/plugins/concepts/skills）。
  - OpenAI Developers, *Plugins*：Plugin 統一封裝 skills、MCP、UI／hooks；文件未給同名 skill 的優先序或路由演算法（https://developers.openai.com/plugins/concepts/plugins）。
  - OpenAI Developers, *Multi-agent*：subagent 有獨立 context、可平行且回傳主代理（https://developers.openai.com/api/docs/guides/agents-api/multi-agent）。
  - *Using Goals in Codex* cookbook 存在，但本輪未取得終止／compaction／重試細節（https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex）。
- 2026-11-01 後日期僅來自第三方搜尋摘要：[jqueryscript/codex-timeline](https://github.com/jqueryscript/codex-timeline) 標示 2026-11-06、11-13、11-20、11-24 的 CLI 0.167–0.169 更新（Agent Command Center、opt-in split workspace、多 side-chat tabs 等）；未逐頁核對，且與本研究品質／activation RCA 僅弱相關。官方 [openai/codex releases](https://github.com/openai/codex/releases) 片段未顯示日期。
- 日期未證的 GitHub 回報（僅為社群 issue，不是官方確認）：#54136（Goal 期間 async controls 消失）、#22644（context compaction 後需重述 Goal）、#54393（長 Goal 提前停止並重複 spawn reviewer）、#23067（重複 blocker 應影響終止）。本輪把其轉成設計檢查：Goal 終止／壓縮往返測試、限制 fanout、防重複 reviewer、成本 ledger 分離主代理與子代理；未當成已驗事實。
- **交叉結論：** 外部可得片段支持「Skill 是封裝層、subagent 在原生執行面、CKRS 只補研究治理」的架構分工，也支持以 treatment audit、盲化與 paired evaluation 重建評測；本輪沒有取得任何可支撐「CKRS 研究核心較弱」或「應另建 orchestrator」的一手證據。

---

## 7. 限制與交付狀態

- 本報告沒有修改產品程式碼、`main`、`v0.5.0`、凍結 R1 資料或 protocol manifest；只新增本研究之 RCA／規劃與獨立 CKRS 架構研究軌。
- 主要限制：單一模型（`opencode-go/deepseek-v4.1-flash`、reasoning high）、單一 repeat、6 題、2 位不獨立裁判、judge 缺原始 RFC、外部網路搜尋被限流。上述限制降低方向性外推，但**不降低** activation=0、mandatory contract=0/6、blind leak 5/6 與天花板 17/24 這四項事實的信心。
- 尚未存在任何 v0.6.1 產品或 E1 實測；本報告提出的是已驗證缺陷與可執行修補／驗收方案，不冒稱修補後品質已勝出。

### 最終一句裁決

**CKRS v0.6 不是被證明「研究品質輸 Native」，而是產品在入口／控制面沒有把已寫下的 Native-orchestration 契約交付給受測流程，且測試方法同時失去判別力。正確升級路線是保留 Native 執行面與 CKRS 研究治理核心，只重構五個控制面接縫並重建 fail-closed 的 treatment／盲化／預算／統計閘門；不是深度重寫 CKRS，也不是重作 Native。**

