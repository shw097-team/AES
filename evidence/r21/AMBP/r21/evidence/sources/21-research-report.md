# AES 工程收斂與鏈路優化｜RCA、實況鑑定與升級規劃

**Goal**：`G-AES-CONVERGENCE-LINK-OPT-20261226`  
**Plan**：`P-AES-CL-20261226-R1`（JIT × HARNESS × LOOP × dynamic DAG）  
**研究日**：2026-12-26（Asia/Taipei）  
**被審基準**：AES `1.1.2` / AMBP `2026.12.26-r20-ckrs-0.9.0-fullstack-promotion`；AES repo HEAD `037a561499bea62a4024773ab6c2d337cf3d64bd`；CKRS `0.9.0`；PA Compiler `0.6.1`；PA FDE `0.5.1`。  
**Claim ceiling**：`RESEARCH_AND_PLANNING_ONLY`；本地證據為 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；`production_release=false`。

## Summary｜白話裁決

**原鑑定的方向基本正確：AES 的嚴格獨立驗證不能砍，該砍的是「任何變更都以整棵 subject 重跑」的粗粒度收費方式。** 但原報告不能原樣當施工基線：有可重現的數字錯誤、把治理政策誤寫成自動硬 gate、低估並行 writer 的風險，且外部錨點不在 2026-12-01 後。本研究用四個唯讀 lane、官方工具鏈、獨立反查與 33 篇窗口內外部來源後，裁決如下：

1. **已證實的機制缺口**：AES 1.1.2 沒有 affected-only 驗證、content-addressed receipt cache、兩段式 gate、增量 manifest、family breaker、severity floor、property/fuzz campaign；AES runtime 也不呼叫 CKRS `jit-advance` 或 `knowledge validate-ledger`。見 `AES/src/aes/plan_registry.py:321-339`、`AES/scripts/full_scope_gate.py:151-195`、`AES/src/aes/research_adapter.py:98-113`。
2. **比原報告更嚴重的兩個新事實**：(a) CI 不帶路徑跑 pytest，因 `AES/pyproject.toml:19` 的 `testpaths=["tests"]` 只收 300/557，漏掉 `v1/tests` 257 項；(b) `AES/src/aes/release_gate_r16.py:397-430` 不直接驗 r20 full-scope/FSAR/anchor，so「任何改動必全量重跑」是 AGENTS/HANDOFF 的**政策指令**，不是目前自動硬 gate。
3. **真正的根因不是單一工具慢**，而是三個設計縫：(i) invalidation 邊界是整棵 subject；(ii) REQ-116/121 的 acceptance oracle 比字面要求窄，讓 task-level invalidation／結構比率 PASS 被誤讀成檔案級證據經濟已落地；(iii) claim、register、governance 不在主 gate 路徑上。
4. **正確施工順序必須反轉**：先 G0（negative validator 唯讀化、CI/release-gate 強制力、generated CURRENT、convergence baseline），再 G1（完整圖 + content-addressed cache + **只量不跳的 shadow router** + 全量 backstop），通過高嚴重度漏抓=0才啟用分級；之後才是打地鼠四件套、claim/register/chore fence、五鏈與 eval。
5. **不可照原案做的三件事**：active writer 存在時立即搬 root 控制檔；對 372 ZIP（含 66 個 tracked release/pin）做內容去重合併；沒有 A/B 就把 router 砍成官方直連。
6. **JIT 三要素增補已完成**：Dynamic Harness、Runtime Feedback Loop、Stopping Rules 以 `WP-JH-01 / WP-JF-01 / WP-JS-01` 併入 G0–G4 映射；總裁決是「模型外兜底強制、deterministic receipt-first 短閉環、成功與停機雙軌」。研究交付後即停，不自動施工、不新增 runtime/scheduler。詳見 `deliverables/JIT_CONVERGENCE_ADDENDUM.md`。

## Scope and Method｜研究範圍與方法

- **Toolchain 實跑**：AES `version`/`doctor`（含 `--ckrs-root`）全綠、CKRS `0.9.0` tree `7ed12f86…e6aa`、PA CLI 可呼叫；收據在 `evidence/toolchain/toolchain-and-snapshot.json`。PA CLI `--version` 印 `pa-ases 0.1.0` 是 CLI 套件版，不是元件 `0.6.1/0.5.1`。
- **實際執行**：AES `loop audit` 得 `STRUCTURAL_PASS_ONLY`、`can_accept_mission=false`；EDL 顯示 `status=IMPROVED` 但 `cost/tokens=NOT_MEASURED`（`evidence/toolchain/loop-audit.json`）。沒有重跑 554-test full scope，因本研究不修改 subject 且全套會寫入時間/收據；r20 封存 log 重新計數為 554 passed（dots）、3 skipped（3 個 `s` marker）、receipt exit 0；封存 log 無 elapsed summary。
- **四個並行唯讀子代理**：L1 SESSION 量化、L2 AES/PA/CKRS 源碼鏈路、L3 原報告紅隊反查、L4 2026-12-01 後外部研究；各寫專屬 lane，主代理唯一整合。所有子代理為 native subagents；原型 harness 是 Python 測試，不冒充子代理證據。
- **JIT/CKRS**：依 CKRS research skill 跑 `brief → jit-init`，O0–O8 狀態存 `jit-state.json`；`control/dag.json` 保存研究 DAG，`control/authorized-scope.json` 保存授權範圍。
- **Repo 策略**：`AES/`、`AES-CKRS/`、`AES-PA-ASES/` 全程未修改；AES HEAD 在本研究快照期為 `037a561…`。觀察期間另有活躍 r21/AMBP session 修改 root 與其自有目標，本研究只讀並在結果中標時間。

## Evidence｜主要證據與現場校正

### 1. r20 收據、版本與工具鏈

| 主張 | 本研究證據 | 判定 |
|---|---|---|
| AES 1.1.2 / r20 已本地發布 | `AES/CLOSEOUT.md:1-8`；`AES/evidence/r20/full-scope/acceptance-result.json`（87 cases、29 outcomes、errors=[]）；`AES/evidence/r20/review/review.json`（ACCEPT 0 blocking/6 advisory） | 收據層 VERIFIED；只屬 `TEST_ENV_ONLY` |
| r20 subject 911 files | `AES/evidence/r20/full-scope/acceptance-result.json:1-134`、`AES/evidence/r20/full-scope/snapshot-MANIFEST.json` | 原報告 910 是錯誤 |
| 套件全綠 | `AES/evidence/r20/tests/pytest-aes-full.txt`（554 passed dots、3 skipped `s` marker）；`AES/evidence/r20/tests/pytest-aes-full.receipt.json` exit 0；`AES-CKRS/releases/ckrs-0.9.0-pytest.txt` 153 passed | VERIFIED（封存 log） |
| manifest / secret scan | `AES/DELIVERY-MANIFEST.json` 3,577 entries；`AES/evidence/r20/security/secret-scan.json` 0 findings、9,438 files + 6,071 ZIP members | VERIFIED（收據層） |
| 安裝快照對齊 | L2：安裝 `fullstack-v112-20261226/aes/runtime` 與 `AES/` 的 `src/aes` 51/51、`scripts` 32/32、`AMBP/r20` 62/62 hash 相等 | VERIFIED（抽驗） |
| Plugin tree | CKRS tree `7ed12f86…e6aa`；AES doctor `ok=true`；PA Compiler `0.6.1` / FDE `0.5.1` 在 `AES/core/AES.lock.json:58-76` | VERIFIED |

### 2. 2026-12-26 Codex Session 實況

L1 以 `response_item` 的 `function_call/custom_tool_call/web_search_call` 去重，不合併 `event_msg.item_completed` 重複投影，且合併同 session 多段 rollout；完整方法在 `lanes/L1-session/REPORT.md:§7`。快照 20:33:45：

| 角色 | Session | 牆鐘／扣 pause | 主代理呼叫 | Compaction | Spawn 成功 |
|---|---|---:|---:|---:|---:|
| 08:39 AES 修補、v1.1.2/r20 | `01a2afc9-…` | 11:25:54／09:19:48 | **1,819** | **3** | 15/16 |
| 雙 AMBP 全量編譯 | `01a2afe2-…` | 01:17:04 | 203 | 0 | 5/5 |
| 雙 AMBP 再審計＋活躍 R21 | `01a2b033-…` | 09:54:11／07:47:06 | **1,029（≥）** | **2** | 36/37 |
| CMITP R1/R2/R3 | `01a2b1c2-…` | 02:21:18 | 402 | 0 | 7/7 |

- 08:39 session 14:58:35 首次完成後至 19:45:06 實為 **+564 calls**（1,202→1,766；非 +346）；19:45 第二次 goal complete 後至 20:05 仍有 **+53 calls**。CMITP 18:38 首次完成後仍有 **179 calls／1:35:42**（R2 128、R3 51）。來源：`lanes/L1-session/REPORT.md:§4`、`lanes/L3-audit-recheck/REPORT.md:§2.1`。
- 雙 AMBP 至 20:33 有 **R1–R20** 的 reject/blocking 通知線索；R16 同一 digest 一位 ACCEPT、adversarial REJECT 3；20:22 才啟動 R21 兩位 reviewer，快照無 verdict，session 無 goal complete。來源：`lanes/L1-session/REPORT.md:§5`。這證明的是「反覆重建 subject 再送審的高成本」，不是單一缺陷的完整因果比例。
- 原始投影若把 `item_completed` 直接相加，S0 會由 1,819 膨脹到 3,378（+85.7%）；subagent/guardian rollout 不可當主代理呼叫。研究方法限制見 `lanes/L1-session/REPORT.md:§9`。

### 3. 現版實作地圖：什麼有、什麼真沒有

| 機制 | 狀態 | 精確證據 |
|---|---|---|
| 全量 oracle gate | EXISTS，無條件跑 87 個 EXECUTION cases | `AES/scripts/full_scope_gate.py:151-195` |
| 全量 manifest | EXISTS，每次全樹並寫 `created_at` | `AES/src/aes/evidence.py:98-136` |
| task 級 affected closure | PARTIAL，只作用 plan task_results | `AES/src/aes/plan_registry.py:321-339,388-450` |
| source→test/oracle affected-only | **ABSENT** | L2 `source_map.json`；全 `src/scripts/.github/docs` 精確掃描 |
| content-addressed receipt cache | **ABSENT**；`reused:true` 是同 digest 重放 | `AES/src/aes/orchestrator.py:227,942`；`research_adapter.py:490-496` |
| 兩段式 gate／增量 manifest | **ABSENT** | CI 單一路線 `AES/.github/workflows/validate.yml:26-45`；manifest 無 delta 分支 |
| negative validator 唯讀 | 否，`OUT` 直接指封存檔 | `AES/AMBP/r20/validation/validate_r20_negative.py:16,228`；ADV-1 |
| family breaker／severity floor／fuzz campaign | **ABSENT** | `AES/src/aes/full_scope.py:1478-1479`；`AES/pyproject.toml:10`；`round_guard.py:213-227,328` |
| FSAR finding schema 驗證 | 程式存在但無生產 caller | `AES/src/aes/full_scope.py:1755-1789` |
| Claim 由 gate 產生 | 只有 `FULL_SCOPE_ACCEPTED`；`RELEASED_*` 是常數/模板 | `AES/scripts/full_scope_gate.py:235-252`；`AES/src/aes/__init__.py:16`；`build_gpt_release.py:125-178` |
| finding register 對帳 | 手動相等，gate 不讀 | `AES/AMBP/r20/evidence/R20-GAP-REGISTER.json`（37 筆）；`validate_r20.py` 無 GAP 字樣；`intent_audit_v1.py:242-245` |
| 治理 runtime 執行 | 邊路；AES 不呼叫 jit-advance | `AES/src/aes/research_adapter.py:98-113`；`cli.py:275-367`；`orchestrator.py:831-911`；CKRS `jit.py:356-414` |
| host neutral | 否 | `AES/src/aes/orchestration.py:142-203,774-781`；`host_adapter.py:104-105`；`jit_v1.py:40`；`binding_v1.py:134` |
| CLI 自解釋 | 部分：argparse 可用，但 3/288 `add_argument` 有 help | `AES/src/aes/cli.py:152-153,270,409,437` |
| CI 完整度 | **缺口**：只收 300/557，漏 v1/tests 257 | `AES/.github/workflows/validate.yml:43`；`AES/pyproject.toml:19`；L2 §2.11 |
| release gate 對 r20 FSAR | **缺口**：不直接驗 full-scope/FSAR/anchor | `AES/src/aes/release_gate_r16.py:397-430` |
| CKRS knowledge ledger 接線 | 收據檔橋 EXISTS；AES runtime 不 call `validate-ledger` | `AES/src/aes/ckrs_v050_bridge.py:487-533`；`AES/src/aes/knowledge_v1.py:1-13` |

### 4. 主要 Errata：原報告必須先修正的數字與措辭

1. `+346` → 14:58:35 到 19:45:06 是 **+564**（1,202→1,766）；且 19:45 後仍 +53（L1）。
2. r20 subject `910` → **911 files**。
3. finding `53/9/47` → r19 round1 **55 findings / 47 register / 8 missing**，後補 62；r20 register 37 與 lanes 10+15+12 手動相等。
4. `workstreams 4 棵整樹複本` → 4 個目錄、3 個非空；`research 66 目錄` → 66 個即時項目（含檔案）。
5. 「R14 仍 REJECT、14+ 輪」→ 19:36 已有 v18，後續 v20 reject；本研究快照 R1–R20 通知，R21 啟動未判。
6. 「改任何檔自動強制全量」→ **政策要求**，不是 automatic gate；CI/release gate 都需補 enforcement。
7. 「舊缺陷從未複測」→ 多個測試已存在並被本地全套涵蓋；缺的是逐缺陷 receipt 與三地矩陣。
8. 「catalog parallel=False / 無 Code Mode / 僅 text」→ 與 L3 所讀 wired catalog 相反且原報告無 locator；改判 **需重收/UNKNOWN**。
9. 「全部 validator 會覆寫」→ 只有 `validate_r20_negative.py`；`validate_r20.py` 預設 stdout。
10. 「372 ZIP 內容定址去重」→ **不安全**；66 個 tracked ZIP、54 重複群/348 重複參照多在 history/pins/workstreams。

### 5. 外部窗口內資料交叉（2026-12-01 至 2026-12-26）

L4 查到 **33 篇**窗口內來源（完整欄位 `lanes/L4-external/sources.json`，摘要索引 `deliverables/SOURCES.json`）；`NO_MATCH_AFTER_CUTOFF` 已明列，不以舊文冒充。關鍵三角：

| 來源（日期） | 支持 | 反證／限制 | AES 動作 |
|---|---|---|---|
| Tuist — Picking a selective testing strategy（12-19） | path/graph/file-trace/coverage/predictive 選擇可減回饋 | 歷史式選測最多省 96% 時間卻漏 55% 失敗；全量是 backstop | 只 shadow；高嚴重度漏抓=0 才啟用；週期全量 |
| Nx Cloud/CLI（12-08、12-17、12-22） | task input hash/遠端 cache、AI 執行時預設 JSON、穩定 exit code | vendor benchmark 10.6× 不可當 AES 倍率；未找到 12 月直接密碼學 CAS 規格 | receipt cache 加 explain；CLI JSON/examples |
| GitHub Adaptive review effort / Copilot Fusion（12-17） | 依風險選 effort、有政策上限、tier 可見；動態模型路由 | 不代表 AES 自建 router 被驗證；模型一週內可退役/上新 | 分級顯示 tier/reason；capability admission 動態化 |
| arXiv 2612.33596（12-20） | LLM generated test-fail 多數不可靠 | 不是說 fuzz 無用；需 curation/獨立重現 | fuzz finding 先確認，再轉 deterministic regression |
| arXiv 2612.32959（12-20） | 同模型重試錯誤相關 | 無直接「failure-family circuit breaker」文獻 | family 第 2 次 blocking 即換策略/獨立監工/人工；標本地假設 |
| arXiv 2612.10222（12-07） | outcome predicate alone determines closure；降 false completion | 特定 benchmark | claim 由 gate receipt 產生 |
| arXiv 2612.32876、2612.25781（12-20/16） | 固定 artifact digest 綁不住解析後 skill/指令面；額外工具參數可外傳 | 安全 threat model 仍是本地邊界 | 解析後 policy/tool/skill 閉包進 cache key；schema default-deny |
| arXiv 2612.37982、2612.39037、2612.02283（12-22/23/01） | slice/compaction 可減 context | 過壓縮失真；具身任務不可直接外推 coding | lane slice + return schema，且 paired fidelity test |

無直接窗口內證據的主題：flaky quarantine 流程、failure-family circuit breaker 軟體實作、DORA/Google Testing 12 月新公告、精確 `--help` 自解釋格式、純密碼學 CAS/SLSA 12 月更新；均列 `NO_MATCH_AFTER_CUTOFF` 或鄰近支持。主代理已實查 `web_search` 核對 Tuist、Nx CLI、arXiv 2612.33596 的 URL/主題/日期與短摘，與 L4 一致（工具查詢額度耗盡後其餘以 L4 已保存的官方 feed/API 日期與短摘為據）。

## Root Cause｜11 個根因與 12 項問題的 RCA

完整矩陣：`deliverables/RCA_MATRIX.json`；人類摘要：`deliverables/RCA.md`。

| RC | 根因 | 機制與證據 | 對應問題 |
|---|---|---|---|
| RC-01 | 整棵 subject 的粗粒度 invalidation | 任一 byte 變更令 review/full-scope/anchor/manifest 全失效；`AES/AGENTS.md:25`、`full_scope_gate.py:46-68`、`full_scope.py:1459-1469` | 1 |
| RC-02 | 沒有可執行影響圖與內容定址 cache | 只有 task 級 BFS；receipt `reused` 是同 digest 重放；無 file→oracle 圖 | 1,2,12 |
| RC-03 | Acceptance oracle 比 requirement 窄 | AC-196 只測 plan 任務級；AC-206 overhead 是 `(REQ+CR)/workstreams` 比率；release gate/CI 缺 full-scope | 1,11 |
| RC-04 | 開放式黑名單驗證，缺 family/floor/curated fuzz | blocking 布林；`validate_fsar_findings` 未接線；`round_guard` 只計總輪數 | 3 |
| RC-05 | 治理是可選邊路、DONE 可無產物 | AES 不呼叫 jit-advance；16 命令要手動 state；record-result 收純 JSON | 7 |
| RC-06 | Claim 在 gate 外人工寫、register 無對帳 | RELEASED 常數/模板；只有 FULL_SCOPE_ACCEPTED gate-generated；register 無 gate | 5,6 |
| RC-07 | 無 change-class router/closeout scope fence | closeout 後 follow-up 仍耗 calls；無 non-shipped 雜務降規格 | 4 |
| RC-08 | Context/evidence 重複搬運與 CLI 摩擦 | 全 context fork、長回文、3/288 help；cached 重讀高 | 2,9 |
| RC-09 | Workspace 無 generated current truth 與 writer lock | root r17 README vs AES r20；active GOAL/PLAN/TASKS；live top 103→90 | 10 |
| RC-10 | Host/model 抽象未完成 | 探 codex 執行檔、只收 host_family=codex、~/.codex cache；無 A/B | 8,12 |
| RC-11 | 成本/價值 telemetry 不在 acceptance path | EDL okay 不要求 cost/tokens measured；無 eval/pass^k | 2,4,8 |

原始 12 問題逐項裁決（完整見 JSON）：ISS-01 QUALIFIED、ISS-02 QUALIFIED、ISS-03 QUALIFIED、ISS-04 QUALIFIED、ISS-05 VERIFIED、ISS-06 QUALIFIED、ISS-07 QUALIFIED、ISS-08 CONTRADICTED_AS_STATED、ISS-09 QUALIFIED、ISS-10 QUALIFIED、ISS-11 CONTRADICTED_AS_STATED、ISS-12 VERIFIED。**「收斂結果尚未發生」本身只能判未證明**，不能拿缺量測當已量測；需 convergence receipt。

## Recommendation｜可施工升級、修補與鏈路規劃

完整契約、資料模型、分級算法、不變量與負向測試：`deliverables/ARCHITECTURE_CONTRACT.md`；25 個工作包：`deliverables/UPGRADE_BACKLOG.json`；依賴 DAG：`deliverables/EXECUTION_DAG.json`；路線圖：`deliverables/ROADMAP.md`；Owner 決策：`deliverables/OWNER_DECISIONS.md`。

### 1. G0 先補「宣稱強制但實際沒做」的安全／量測地基

- **WP-00C**：**不原地改 r20**。在新 additive r21+ 路徑（或 repo 外工具）新增唯讀 wrapper/validator：固定 r20 輸入唯讀、`--out` 預設新 temp、移除 volatile temp path/duration、加 pre/post r20 tree digest assertion；`AMBP/r20/**` 一個 byte 都不改且 r20 validator 續綠。需 Owner 的 additive revision/grant。
- **WP-00D**：CI 真跑 `v1/tests tests`；release gate（或聯合 gate）必須直接檢 current full-scope acceptance + FSAR digest + anchor + manifest，否則 fail-closed。這比原報告更優先，因目前「政策全量」沒有被自動強制。
- **WP-00B**：additive convergence receipt 記 wall/phase minutes、zero-change re-seals、selected oracle ratio、cache hit/miss、evidence bytes moved、blocking family/round、post-closeout calls、governance execution rate；未量是 `null/NOT_MEASURED`。
- **WP-00A**：新增 generated `CURRENT.json/README`；active writer 未清空不搬檔；quiescence 後才 copy→hash→redirect→Owner move。

### 2. G1 證據經濟學：先 shadow 證明不漏，才允許跳

- **WP-01A 證據圖**：source/fixture/contract/tool/policy→oracle/test；缺圖、stale、unknown dynamic input → FULL。raw byte digest 與 LF-BOM semantic digest 分開，raw pin 絕不放寬。
- **WP-01B receipt cache**：key = SHA256(canonical CHECK_SPEC_V1)，納入 check id/version/command、全部 raw input digests、可分離的非權威 semantic digests、oracle/test/assertion/fixture/helper closure、scope/policy/toolchain/runner/platform/Python/dependency/env flags；任一改變即 miss。cache 放非封存可清除位置；命中寫 `REUSED_VERIFIED_RECEIPT`；fresh independent FSAR 永不被 cache 取代。
- **WP-01C tier router**：`LIGHT / EVIDENCE / AFFECTED / FULL / RELEASE_FULL`；每次 `--explain` 顯示 selected/excluded/reasons。**LIGHT 仍須 fresh independent FSAR**，只省重型 deterministic tests/oracle；README/AGENTS/HANDOFF/OWNER/contract 仍是 governed subject。Shipped plugin/release ZIP 內 docs 是 product change，不可當輕雜務。
- **WP-01E1/01E2 replay & backstop**：WP-01E1 先凍結 20–50 歷史/負向案例（不依賴 router）；WP-01E2 在 shadow 後把 proposed subset 對 full run 校準，至少 30 samples 或 2 release cycles、high-severity false negative=0、歷史高風險 replay 100%、Owner 明示才啟用 AFFECTED。每 N 次與每個 release 仍全量校準。
- **WP-01D incremental manifest**：directory Merkle tree 只重建變更目錄；release/readback 仍全量 verify；不替換既有 v1 manifest bytes。

### 3. G2 打地鼠四件套：把開放世界規則改封閉

- **WP-02A**：machine contracts 用 JSON Schema/typed parser，unknown field 拒絕；AES 不複製 PA compiler。
- **WP-02B**：family_id 是 invariant/rule ID；同族 blocking 連續 2 輪即 `ESCALATE_REQUIRE_RCA_AND_CLASS_FIX`，禁止同實例第 3 次 patch；沿用現有 loop state，不加 daemon。
- **WP-02C**：protected floor（security、evidence forgery、scope bypass、credential exposure、historical rewrite、claim-before-evidence）永不自動降級；純風格才可 advisory。
- **WP-02D**：bounded property/fuzz 對 digest/manifest/path/schema/cache invariant；counterexample 最小化→確認→deterministic regression；LLM test-fail 未 curation 不直接 blocking；auto-rerun 不等於 quarantine。

### 4. G3 Claim／Registry／Chore

- 由 gate 產生獨立 `CLAIM_RECEIPT_V1`（verdict、subject/receipt/scope/oracle/plan digest、ceiling、有效期）；文件只引用。不要讓 gate 直接改 tracked README 造成自參照/重封循環。
- **WP-03C**：lane finding ID 集合∪ vs register 做 missing/extra/duplicate/terminal-disposition/proof 驗證；`count` 不代替集合。
- **WP-03A**：change class `PRODUCT_CHANGE / EVIDENCE_REBUILD / NON_SHIPPED_CHORE / FOLLOWUP_NEW_GOAL / OPERATIONAL_FOLLOWUP`；closeout 後 install/readback/cleanup 只算 operational follow-up，真缺陷另開 additive CR。

### 5. G4 五鏈＋兩斷點

- **模型（WP-04A）**：先重收真正 wired catalog；capability admission = task∩model∩provider∩harness∩policy∩health；隔離 profile 做同一冰凍任務集 A/B（quality/false-completion、wall、turns、tool error、token/cache）；未 parity 前 router 保留 fallback；不說 parallel=false/text-only 已證。
- **工具（WP-04B）**：每 subcommand help、example、error-code→fix、JSON output、穩定 exit code；examples 進 CI smoke。
- **證據（WP-04C）**：U1 或 local-bridge 單一裁決；AES 真正消費 CKRS `knowledge validate-ledger/evidence-span`；evidence body 以 hash 單存，報告只放短摘；U1 未設 = NOT_CONFIGURED，不自寫 web-fetch 繞過。
- **上下文（WP-04D）**：lane 不預設全 context fork；request 帶 task slice + intent/acceptance digest + output schema；回傳固定短契約與 digest；paired measure quality/fidelity，不只 cached 降幅。
- **治理（WP-04E）**：現有 CLI 加單一 loop step wrapper；DONE 綁 artifact 存在 + sha256 + verifier PASS + evidence node 可解析；未跑 orchestrate 在 CLOSEOUT 明示 `GOVERNANCE_NOT_RUN_DECLARED`。
- **入口／三地（WP-05A）**：同一 verification matrix 對 PC/Hermes/VM；scope 大小寫、route M1/M2、bind-goal/import-native 串跑、binding_v1 LF、anchor shipped bytes、task_id、install/readback；VM 先證明可連線與 LKG rollback，不以 MEMORY 當現況。
- **宿主（WP-05B）**：HostAdapter 契約包住 Codex 專屬；在沒有 `codex` PATH 的乾淨 VM/container 做 conformance；未過不宣稱 pure Hermes。

### 6. G5 價值、eval 與衛生

- 私有 20–50 真失敗任務、pass^k、false-completion、critical mutant kill；CEE 續 `DESCRIPTIVE_ONLY`，不作相對優勢 gate。
- 372 ZIP：只做內容/引用索引與非 tracked/可重生副本清理；**拒絕** tracked history/pins 去重。

### 7. JIT 三要素增補：Dynamic Harness × Runtime Feedback Loop × Stopping Rules

| 要素 | 高信心裁決 | AES r20 實況（J4） | 增補 WP 與 G 映射 |
|---|---|---|---|
| **Dynamic Harness** | Prompt 不是權限邊界；每 step 編譯封閉 `RuntimePolicyEnvelopeV1`（tools/skills/schema digest、action scope、衰減委派、egress default-deny、預算），宿主在副作用前 fail-closed 攔截；宿主無 enforceable hook 只能標 `HOST_NOT_ENFORCEABLE`。 | ticket/grant/lease/capability routing 已有；無 runtime tool/skill allowlist、per-call action 授權、host pre-tool gate；routing/14 能力多為離線稽核。 | `WP-JH-01` → **G0、G2、G4** |
| **Runtime Feedback Loop** | PASS 只由 deterministic receipt 產生，LLM judge 只排序；每次輸出即跑 schema/parse/compile/unit/property/path/digest/postcondition；數值任務有 `ConstraintSpec+ResidualReceipt`；generated test-fail 先 `PROPOSED`，經沙箱重現+獨立 oracle+minimize 才 blocking；target+prior-passing ratchet。 | `record_result` 不驗 expected schema/artifact/evidence；無 post-tool feedback；`verify_accept` 失敗不落可消費回饋；CKRS evidence-ref 不驗存在、O8 不強制 report-audit。 | `WP-JF-01` → **G0、G1、G2、G4** |
| **Stopping Rules** | 成功與停機雙軌：只有 outcome predicate receipt 可判 ACCEPTED；預算/無進展/family/UNKNOWN/escalation 只能 STOPPED/ESCALATED/DEGRADED。動作前原子預留複合預算；無進展用正規化 state/action/result signature；同 family 第 2 次 blocking 升級；ε 只限有定義 residual 的子系統；UNKNOWN 不重送；degrade 交缺口+resume cursor。 | RoundGuard max_rounds/strategies、effects UNKNOWN、CKRS/PA budget 已有；但 deadline 只在入口、no_progress helper 未接主路徑、families 與統一 budget ledger 缺失、`verify_accept` 不檢查 UNKNOWN effect、human escalation 無狀態/receipt。 | `WP-JS-01` → **G0、G2、G3、G4** |

**共同邊界**：三 WP 全部 additive、接到現有 AES/CKRS/PA 介面，零新 runtime/scheduler/daemon/registry；零覆寫 r14–r20；研究交付後立即停止，不自動展開施工，任何 repo/runtime 修改需 Owner 新 CR/grant。外部窗口內證據 78 筆 per-lane entries（J1 21、J2 23、J3 34）與完整交叉比對見 `deliverables/JIT_CONVERGENCE_ADDENDUM.md`、`deliverables/JIT_SOURCES.json`；核心 NO_MATCH 包括通用 family circuit breaker、通用語義 ε、通用 SIEM termination controller 與最佳 N/confidence 的普世門檻。

## Verification｜可執行原型與 HARNESS

本研究提供 isolation 原型 `scripts/convergence_harness.py` 與 `scripts/test_convergence_harness.py`，用 stdlib 測試 proposed contracts：docs-only→LIGHT（仍含 fresh FSAR）、CODE→AFFECTED、未映射/critical→FULL、raw cache key 遇 CRLF/BOM 失效而 semantic index 僅非權威、oracle/test/assertion/fixture/helper/context tamper 全部失效、fresh FSAR never reused、family 第 2 次 escalate、finding missing/duplicate/disposition proof、protected severity、claim receipt binding。`evidence/harness/receipt.json`：**17 tests，exit 0，OK**。這不是 AES runtime 已修改，只是把設計變成可反駁 oracle。JIT 三要素目前是 `J1/J2/J3` 外部交叉與 `J4` 本地 gap_map 的規劃交付，未新增 runtime 測試。

**驗收數字目標（提案，不是已達成）**：high-severity shadow false-negative=0；歷史高風險 replay 100%；protected downgrade 0；目標 G1 後重封 p50/p95 與 zero-change re-seal 較 baseline 降 ≥50% 才稱收斂結果發生；治理執行率、family repeat、cached re-read、lane bytes 必須同時不惡化 correctness/fidelity。

## Limitations｜限制與未證事項

- **未修改 AES/CKRS/PA runtime**、未重跑 87-case full-scope、未對 GitHub/GitHub Release 重新讀回；r20 收據數字是封存收據重讀，只有 validator/loop audit/CLI/doctor 與原型 harness 實跑。正式升級仍需 additive revision + Owner grant。
- **SESSION 數字是快照/下限**：S2、S4 等在 20:33 仍 active；牆鐘包含 tool/API 等待，pause 只扣明示狀態；主代理 calls 不等於有效推理步數；blocking 是 notification-level 線索。
- **41 分/6h16/1h、2–3 倍 unit cost、239 檔重複**缺原始 timing/ledger（原報告引用路徑不存在），判 INSUFFICIENT/QUALIFIED；不能拿來當精確 ROI。
- **L3 所查 wired catalog 與原報告相反**；模型鏈慢因與 direct/parallel 加速仍未做 A/B，不可宣稱。
- **VM Muse 1.1.2** 無可讀 live receipt；只可說 12-24 1.0.0 baseline 存在。Hermes 收據是同 PC profile，非獨立第三地。
- **外部資料**：33 篇窗口內來源含預印本/廠商工程；效果量不可直接外推 AES。`web_search` 工具額度用盡後改用官方 feed/API/原文 GET；NO_MATCH 只代表已查來源窗口內未找到。無直接 flaky quarantine、failure-family breaker、DORA/Google 12 月新文、精確 help 格式證據。
- **Workspace live 數字會變**：研究期間有並行 writer，top-level 103→90；本研究快照與 19:47 原報告分開列，不當常數。
- **Live active r21/AMBP**：本研究不影響其狀態，也不把其 R21 未回覆寫成通過。
- **JIT 三要素外部證據**：78 筆 per-lane entries 都是 2026-11-01～12-26；多數 arXiv 是預印本，廠商效果量未在 AES 重現。`web_search` 配額用盡後以官方 feed/API/原文 GET 對照；NO_MATCH 是已檢索範圍結論。J1 中 AES 宿主是否已有 pre-tool hook 依 J4 只判 `HOST_NOT_ENFORCEABLE` 現況，無外部 runtime 實測。

## Owner Decisions｜待決

見 `deliverables/OWNER_DECISIONS.md`：D1 errata+CR 與 owner-gated WP 映射、D2 CURRENT/cutover、D3 G1 shadow/cache、D4 模型/治理/宿主/ eval、D5 衛生/VM、D6 JIT 三要素併入 G0–G4 且研究交付後即停。建議順序：**D1 先批 additive WP-00C/00D/00B；D2 只 additive；D3 shadow only；D4 先重收 catalog；D5 拒絕 tracked ZIP 去重；D6 僅收規劃，不啟動施工。**

## Evidence Index｜交付索引

- RCA：`deliverables/RCA_MATRIX.json`、`deliverables/RCA.md`
- 三角驗證：`deliverables/TRIANGULATION.md`、`deliverables/SOURCES.json`、`lanes/L4-external/REPORT.md`、`lanes/L4-external/sources.json`
- 規劃：`deliverables/ARCHITECTURE_CONTRACT.md`、`deliverables/UPGRADE_BACKLOG.json`、`deliverables/EXECUTION_DAG.json`、`deliverables/ROADMAP.md`、`deliverables/OWNER_DECISIONS.md`
- JIT 增補：`deliverables/JIT_CONVERGENCE_ADDENDUM.md`、`deliverables/JIT_SOURCES.json`、`lanes/J1-dynamic-harness/`、`lanes/J2-runtime-feedback/`、`lanes/J3-stopping-rules/`、`lanes/J4-local-gap/{REPORT.md,gap_map.json}`
- 現場 lanes：`lanes/L1-session/{REPORT.md,metrics.json,analyze_sessions.py}`；`lanes/L2-codebase/{REPORT.md,source_map.json,measurements.json,commands-executed.md}`；`lanes/L3-audit-recheck/{REPORT.md,claim_audit.json,rework_candidates.json}`
- Harness：`scripts/convergence_harness.py`、`scripts/test_convergence_harness.py`、`evidence/harness/{unittest.log,receipt.json}`
- Toolchain/snapshot：`evidence/toolchain/toolchain-and-snapshot.json`、`evidence/toolchain/loop-audit.json`
- JIT/CKRS：`brief.json`、`jit-state.json`、`report-audit.json`、`control/{dag.json,authorized-scope.json}`

## Citation Anchors（機器可讀定位）

以下為本報告主要引用的唯讀定位；完整語料快照、SHA-256 與原路徑見 `evidence/report-corpus/MANIFEST.json`。

| Locator | 用途 |
|---|---|
| `AES/AGENTS.md:25` | 任何 subject 變更需 fresh full-scope/FSAR/manifest 的政策 |
| `AES/HANDOFF.md:39` | 全量重驗政策的 handoff 條款 |
| `AES/README.md:1` | AES repo 1.1.2/r20 入口真相 |
| `AES/CLOSEOUT.md:1` | r20 本地 release 收據摘要 |
| `AES/evidence/r20/full-scope/acceptance-result.json:1` | full-scope 結果與 digest 綁定 |
| `AES/evidence/r20/full-scope/fsar-review.json:2` | 獨立 FSAR 判定與 advisory |
| `AES/evidence/r20/full-scope/snapshot-MANIFEST.json:3` | 911-file frozen subject |
| `AES/AMBP/r20/evidence/R20-GAP-REGISTER.json:1` | 37 findings 登記冊 |
| `AES/evidence/r20/tests/pytest-aes-full.txt:1` | 554 passed dots / 3 skipped marker 的封存 log |
| `AES/evidence/r20/tests/pytest-aes-full.receipt.json:1` | exit_code=0 的測試 receipt |
| `AES/evidence/r20/security/secret-scan.json:5` | 0 findings、掃描範圍 |
| `AES/core/AES.lock.json:58` | PA Compiler/FDE 元件版本 pin |
| `AES/core/profiles/aes-joint.json:18` | max_delivery_rounds 與預設政策 |
| `AES/AMBP/r20/full_scope/scope.json:1` | 29 required outcomes / 87 cases 的 scope |
| `AES/AMBP/r20/full_scope/oracle-lock.json:1` | 87 個 EXECUTION oracle case |
| `AES/AMBP/r20/sources.json:1` | 159 REQ / DAG sources |
| `AES/RELEASE-v1.1.2.md:1` | v1.1.2 release notes 與 claim ceiling |
| `AES/AMBP/r20/TOOL-COVERAGE.md:189` | engineering-convergence 工具覆蓋與 REQ 對映 |

