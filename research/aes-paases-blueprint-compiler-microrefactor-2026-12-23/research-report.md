# AES-PA-ASES Blueprint Compiler 微重構升級 — R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 主研究計劃：`《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》`（`AES-R0-BC plan.1`，1316 行，SHA256 `3927f2500c25daec9c6fa3c276acf42e3d67d653fbfa216d91e085178ad457fd`）
- 承接基線：AES v1.0.0 全棧 R0、AES-CKRS R0、AES 0.11.0/r12、AES-PA-ASES main `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`
- 研究狀態：**`LIMITED`**（研究整合、BC01–BC12 DAG、現況／缺口、PLAN/TASKS 與證據已交付；v1 施工與 Release 仍 `FAIL-CLOSED`／未授權；`host_authenticity_verified=false`）
- 唯一 canonical writer：Main；3 個原生唯讀子代理併行；未修改 AES、AES-PA-ASES、AES-CKRS、`source` 或任何歷史證據

## Summary 摘要

**最終裁決：ADOPT「保留既有 Blueprint Compiler 並補契約接縫」的微重構方向；HOLD v1.0.0 正式施工與 Release。**

應保留 OIRP、AIKD 消費證據、SBB、CEE、四 PACK／六 payload 的 AMBP、CEE 描述性評測與 ABAR，借用 Native Codex Goal/Plan、OpenSpec 持久規格權威與 CKRS 研究證據；不另造第四 Runtime、第二 Planner、第二 Scheduler 或第二 SSOT。此方向與主計畫「保留 OIRP/SBB/CEE/AMBP，借用 Native Goal/Plan、OpenSpec 與 CKRS」一致（《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:5）。

本輪把 BC01–BC12 逐包依賴、RG-BC01–12 研究 exit、G-BC01–14 工程 gate、BC-T01–36 正反例與 BC-CR01–24 風險登帳，並對現行 AES-PA-ASES repo、mounted plugin cache、AES profile／lock／bridge 做實測。結論不是「已完成」，而是可交付的 **R0 LIMITED** 研究整合：

1. **P0 版本／位元不一致**：AES profile/lock 以 **Blueprint Compiler 0.5.0／FDE 0.4.0** 命名，但 workspace 可驗證的 `AES-PA-ASES` repo（HEAD `cca5fbe`）之 `plugin-dist` 與 ZIP 實物是 **0.4.0／0.2.0**（ZIP SHAs `65202dec…`／`8df9acbd…`）。AES lock 的 `plugin_zip_sha256` 恰好就是這兩個 0.4.0／0.2.0 ZIP bytes，因此版本標籤與被 pin 的 bytes 不一致。
2. **0.5.0／0.4.0 只有 metadata 快取，不是已證 runtime**：宿主 `created-by-me-remote` 快取存在 plugin.json 版本 0.5.0／0.4.0，但 compiler 9 個檔案中只有 plugin.json 與 `.codex-plugin/plugin.json` 不同；skills/references 全部 bytes 相同，且沒有 `src`／`scripts`／`tests`，只證明 metadata 標籤，不能證明新版可執行核心或 live loader。
3. **pre-existing dirty 變更不可當 canonical**：`AES-PA-ASES/src/pa_ases/compiler.py` 有未提交的 +6 行（把 `SBB_DECISION:` contract 投影到 PACK04），worktree SHA-256 `a17f9553…` vs HEAD committed `4302b1d8…`；無 decision digest／consumer 驗證，不能當已批准 SBB 實作，也不能擅自清除。
4. **AES doctor 不查 PA live version**：doctor 只驗 profile／既有 bundle／可選 CKRS；PA `--version` 只回 `pa-ases 0.1.0`，不證明 plugin semver。故不能用 AES doctor 綠燈或舊 r12 成果宣稱 Blueprint Compiler 0.5.0 已驗收。
5. **ABAR 前置與 SBB 雙消費仍未閉合**：OIRP/SBB/CEE/AMBP code 有部分實作，但 r12 後沒有 ABAR 對 grant 的前置、沒有 Compiler design-time 與 FDE TRC 同一 SBB decision digest 的完整消費閉環、沒有六 payload 版本遷移與舊 reader 全證據；CEE 仍 `DESCRIPTIVE_ONLY`、缺 telemetry 一律 `null`。

## Timeline 時間線

- **2026-12-21**：AES-PA-ASES `cca5fbe`，`plugin-dist` 0.4.0／0.2.0；R2-P8 runtime、OIRP/SBB/RCA/Assure/Deliver 收據；PA CLI `pa-ases 0.1.0`。同日後續與宿主快取出現 0.5.0／0.4.0 的 metadata knobs，但未見對應完整 source／tests／ZIP。
- **2026-12-22**：`AES-PA-ASES/src/pa_ases/compiler.py` 本地工作樹出現未提交 +6 行 SBB 投影；同時 AES 0.11.0／AMBP r12 已 release，AES main `6a11fa9…`；前兩回合 R0 研究已交付。
- **2026-12-23**：本回合 Blueprint Compiler 主計畫 `AES-R0-BC plan.1`（文件格式 PASS；研究／施工 FAIL-CLOSED），與 CKRS R0 報告、前 fullstack R0 報告並存；本輪以 3 個唯讀子代理、2 個 CKRS 精確搜尋（BC12 34 hits、OIRP 721 hits）、實測 repo/cache/CLI 建立新研究 run。

## Authority 權威與資料法位

Owner 最新明確授權／撤回 > 已批准現行 AES AGENTS／AMBP／CR／OpenSpec > 本輪候選全域及專項藍圖／研究計畫（研究範圍，不自動升格）> 歷史討論、教材 > 外部 SUPPORT。研究不能把 assistant 的 ABAR/ADOPT 建議當成 Owner 決策；文件格式存在≠語義驗收≠施工 Grant（《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:3,9,49；AES `AGENTS.md`）。

**研究與產品狀態分離**：主計畫本文自述 `文件交付：PASS（格式）｜研究准入及施工：FAIL-CLOSED`、`claim_ceiling=PLAN_ONLY`；這正確，不是矛盾。舊 AES r12 為現行合法本地證據（`TEST_ENV_ONLY`），不因本輪 v1 未證而被追溯否定，也不能借它關閉新版 BC/ABAR。

## Intent 原始意圖與設計原意

### Owner 原始意圖與痛點
Owner 要保持「單一 Owner、單人、非工程背景、Native AI Agent Coding 為實際執行引擎、雙核心研究與工程能力、自主收斂交付」；不願意逐輪手填所有工具選型、不接受模型自行宣稱完成，也不要成為另一個企業級 Multi-Agent Platform。前回合討論與本輪主計畫均將「自然語言入口、成果導向、授權內自主、外部副作用須授權」列為原則（《AES v1.0.0 全棧全域面微重構升級_討論.md》:18560-18618；《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:5,49）。

本輪主計畫的 12 個根因**假說**（非已重現根因）是：SBB 放錯時點、原意遺失、AMBP 重編成本、雙權威、過度研究、形式化假 PASS、審查過期、工具副作用、泛用過度、成本假改善、歷史破壞、根因誤路由。對應鑑別實驗包括 decision digest→PACK03/04→TRC、植入撤回/衝突、full/delta 未變節點 hash、雙 ACTIVE 負例、TRC 無 grant 拒絕、missing=null、舊 bundle 讀回與 106 映射、同 repro 分 CODE/SPEC/INTENT（《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:53-64）。

### Blueprint Compiler 設計原意
- **OIRP 不是摘要器**：保存 Owner 原句、來源 ID/SHA/locator、角色權威、決策演進（`supersedes`）、撤回與衝突，區分 Owner 直接／合法委託／助理推論／外部／未知；不能把模型摘要升格為 Owner 意思。
- **AIKD 判知識語義、OIRP 判意圖權威、SBB 判設計選型、Compiler 編工程契約、FDE 做施工**：責任不交叉覆寫。
- **每次正式 CREATE/REVISE 都需要 CKRS applicability／研究消費收據**，但不要求每次重新做完整市場研究；`REUSE_VALID`、`TARGETED_RESEARCH`、`NATIVE_SOURCE_DIRECT`、`INSUFFICIENT/HOLD` 各有條件。
- **SBB 一份決策、兩個消費者、零新選型 Runtime**：Compiler 的 PACK03/04 讀同一 decision ID/digest，FDE TRC 再用同 digest 選型／安裝／資格化／消費；選型不等於安裝。
- **AMBP 2.0 是語義世代，不是 schema 2**：四 PACK＋`dag.tsv`＋`discovery.json` 為六 payload，`bundle.json` 是控制 manifest；不得偷塞第七個未登記 member，不得把舊五 member 測試當新版六 member 業界預設。
- **JIT context 投影**只縮小當次 context，不刪需保留的 Owner 約束、安全、rollback、Oracle 分母、Grant/fence 引用；Skill 按 progressive disclosure。
- **Prefab 只重用驗證過的程序**：版本、環境 pin、正負例、consumer、expiry、失效回退；不把一次成功當通用，不自演化 canonical 規格。
- **CEE 只編 evaluation contract**：E0 不比較、E1 同 Oracle RED/GREEN、E2 代表性交付絕對驗收、E3 配對描述；缺 telemetry `null/NOT_MEASURED`，不新增相對優勢優勢 Release Gate。
- **ABAR 是施工前 fresh independent review**：十二軸；通過才可有施工資格；它不等於 Grant，也不等於施工後 FSAR，更不能以 Maker 自審或舊 bundle receipt 冒充。

## Requirements 需求與要求

| 要求 | 必要契約／行為 | 驗收與負例 |
|---|---|---|
| 唯一權威 | 一個 Owner/Main/Goal/ACTIVE Plan；Compiler 只產 candidate AMBP；Main 唯一 merge；Grant/effect 仍 AES | 第二 ACTIVE plan、第二 mutable spec、同一 Maker 自審、Reviewer 寫 Oracle/terminal 必拒 |
| OIRP 源意保真 | 七能力＋來源/意圖 atom＋三增量路徑；原句、授權、撤回與衝突可追 | 缺必要來源、top-k 漏撤回、assistant 升格 Owner、角色衝突擅猜必 HOLD |
| CKRS 消費 | 每次正式 CREATE/REVISE 記 applicability、手寫來源 refs、run digest、consumer、四軸證據、限制與 expiry | 只有 producer/孤兒收據、同 mirror 兩源、無 quote/challenge 不得 `VERIFIED` |
| SBB／TRC | 一份 SBB decision；PACK03 ADR/PACK04 Task/Tool 與 FDE TRC 同 ID/digest；選型≠安裝 | 無決策晚裝、//latest、未知 license、無 Grant 安裝、Compiler 與 FDE decision 分叉必拒 |
| AMBP 2.0／相容 | schema 1、六 payload、`bundle.json` control；四 PACK、五邏輯路徑、雙向 traceability、delta impact | 缺 discovery、第七 member、path traversal/UNC/大小寫重複、舊 hash 覆蓋、schema 硬升 2 必拒 |
| JIT Context／Skill | 十欄不可漏；Skill 先 metadata 再按觸發載入；Reviewer 取完整 Outcome Universe | 刪 safety/rollback/AC 約束、242 教材全量灌入、過期版本仍載入必拒 |
| Traceability | OE→Owner Atom→REQ/OpenSpec→Contract/Task/DAG→AC/Oracle→raw→Review/Delivery 雙向 | 孤兒、cycle、缺依賴、未變節點漂移、受影響不失效、分母縮水必拒 |
| CEE／Convergence | E0–E3；prescriptive 描述性、三成本收斂；配對同 task/model/budget/holdout | 缺測填 0、相對優勢硬門檻、以模型 benchmark 當本地實測必拒 |
| ABAR／FSAR | ABAR 12 軸、fresh raw reviewer、同 digest；FSAR 同 subject 實物、安裝／rollback、release 另授權 | 舊 ABAR 重用、無 Grant 施工、r12 receipt 冒充 v1、package exist 冒充安裝必拒 |
| 有界恢復 | 最多 3 delivery rounds、同根因 2 策略、UNKNOWN 先 reconcile、NOT_APPLIED 至多一次、stable effect ID | timeout 當 NOT_APPLIED、alias/resume 重置、盲重送、reviewer 修碼必拒 |

## Goals 目標與成果

主計畫 12 個 BC 包（不是 12 個 Agent/Runtime）與必要 artifact；依主計畫:93-187 與 machine summary:373-505：

| BC 包 | 對應 R0／依賴 | 必要成果（RG 退出） |
|---|---|---|
| BC01 | R0-02／無 | `capability-map.tsv`：exact PA tree、lock、入口、schema、tests；能力有實際函式／測試／版本；無未知 P0 |
| BC02 | R0-04／BC01 | `responsibility.tsv`：真 Native Goal/Plan/agents 對 orchestrator；唯一 writer/plan/terminal，無第四 runtime |
| BC03 | R0-09／BC01,BC02 | `intent-atoms.jsonl`：actor/source/decision/supersedes/conflict；全 mandatory atom disposition；撤回與 spoof 負例 |
| BC04 | R0-07／BC03,K03,K09 | `knowledge-handoff.json`：CKRS/AIKD→OIRP 同 digest 真消費；SUPPORT 不升格；缺源／鏡像負例 |
| BC05 | R0-10／BC01,BC04 | `sbb-decision.json`：native-first fit-gap、版本/安全/授權、PACK/TRC；一份 decision 兩消費；無 Grant 不安裝 |
| BC06 | R0-09／BC03,BC04,BC05 | `bundle-diff.json`：六 member/manifest、full vs delta、舊 reader、cycle/path/tamper、REQ↔Oracle 雙向；零孤兒 |
| BC07 | R0-09／BC06 | `domain-profiles.tsv`：CLI/Web/RAG/plugin/brownfield 五 fixture；官方 MUST/SHOULD/MAY；不漏 mandatory、不強制不適用工具 |
| BC08 | R0-13／BC02,BC06,BC07,K06 | `context-contract.json`：JIT 投影十欄零遺失；安全/rollback/AC 負例；唯一 plan |
| BC09 | R0-14／BC08,K08 | `prefab-register.json`：跨任務 held-out、scope/version/expiry、真消費；無單次成功自升格、失效 fallback |
| BC10 | R0-17／BC08,BC09,K02 | `cee-ledger.json`：預註冊 Native/r12/candidate 同 task/model/budget；wall/tokens/rework/complexity；缺值 null、描述性 |
| BC11 | R0-05／BC06,BC08,K09 | `admission-matrix.json`：fresh reviewer 原始全集、RRR/ABAR/Grant 同 digest、revise/revoke、CODE/SPEC 分流；無自審 |
| BC12 | R0-18／BC01–BC11 | `canonical report + handoff`：合 CR、反證、SBB、全域 FDE/TRC、106 映射、fresh RRR；P0 關閉或阻斷；不直接施工 |

**退出原則**：每包正例必須有 raw receipt；缺證記 `INSUFFICIENT`，不造 `N/A`；上游未就緒記 `BLOCKED`；下游只能消費同 digest；不得用主計畫表格當成已執行（《...研究計劃》:93-187,229-325,1316）。

## Findings 現況與研究發現

### A. 本次實測基線

| 對象 | 實測 | 判定 |
|---|---|---|
| AES main | `6a11fa987…`；0.11.0／r12；manifest 903 files verified；loop status `STRUCTURAL_PASS_ONLY`（dop/rcc/trc/jit/edl/fsoc 全 true，`can_accept_mission=false`） | 現行基線；非 v1；`TEST_ENV_ONLY` |
| AES-PA-ASES repo | main HEAD `cca5fbe2d…`；tag `pa-ases-blueprint-compiler-v0.4.0`、`pa-ases-fde-stack-v0.2.0`；plugin-dist 0.4.0／0.2.0；ZIP SHA `65202dec…`／`8df9acbd…`；產品 CLI `pa-ases 0.1.0` | 本地可驗證發行物為 0.4.0／0.2.0 |
| AES-PA-ASES dirty | `src/pa_ases/compiler.py` 未提交，+6 行；HEAD file SHA `4302b1d8…` vs worktree `a17f9553…`；mtime 2026-12-22 18:37 | 候選 dirty；非 canonical；未經 review/tests；不得冒充實作 |
| 宿主快取 | `created-by-me-remote/pa-ases-blueprint-compiler/0.5.0` 與 `pa-ases-fde-stack/0.4.0`；plugin.json versions match，但 compiler displayName 仍寫 `-0.4.0` | metadata-only 快取；與 0.4.0／0.2.0 差 2/9 檔僅 plugin.json；skills/reference bytes 相同；無 src/scripts/tests |
| AES profile/lock | profile bindings Blueprint 0.5.0、FDE 0.4.0；lock plugin_zip_sha256 與實際 0.4.0／0.2.0 ZIP 相同；AGENTS/README 同敘事 | P0 版本標籤／bytes 交叉不一致 |
| AES-CKRS 接縫 | mounted CKRS 0.7.0 與 product pin 0.6.0 `BINDING_MISMATCH` | 前回合 P0 未解；Blueprint BC04 所用 CKRS 消費仍受限 |
| AES doctor | doctor 只驗 profile/既有 bundle/可選 CKRS；不檢查 PA live plugin semver | doctor 綠不等於 PA 0.5.0／ABAR 合格 |
| Python / ruff / tests | 本輪未重跑 PA 全量 pytest；預設唯讀研究不替產品 PASS 背書；AGENTS/README 記載舊 675 passed/1 skipped、R2-P8 750 passed/1 skipped | 歷史測試數字不能作 `0.5.0` 或 v1 驗收；需 exact command/raw/exit |

### B. 現行實作與 BC01–BC12 判定

| BC | 現況 | 可否本輪補證 | 狀態 |
|---|---|---|---|
| 01 版本 | PA repo 0.4.0/0.2.0、mounted metadata 0.5.0/0.4.0、AES labels 0.5.0/0.4.0、lock zip SHA 實為 0.4.0/0.2.0；dirty compiler.py 未提交 | 可出示 receipt、ZIP hash、cache diff、dirty hash；不能產生未取得的 0.5.0 runtime | **INSUFFICIENT／OPEN P0** |
| 02 Native overlap | AES orchestrator/Grant/Plan CAS 與 capability routing 存在；但 PA repo 本機未見真 host worktree/lane raw；HarnessTax 僅 SUPPORT | 可做靜態對照；需真 host receipt | **PARTIAL** |
| 03 OIRP 增量 | `src/pa_ases/oirp.py`、compiler role strict；可用 source summary；真實全 Owner corpus 語義與撤回/exact dispositions 未跑 | 可盤點模組與 schema；不能完成全量語義 | **PARTIAL** |
| 04 CKRS/AIKD 消費 | AES `research_adapter.py` 對 CKRS 0.7 拒絕；CKRS 0.7 被 doctor 判 mismatch；K03/04/09 未 RAW 齊；AIKD 預設 PARTIAL_PREVIEW | 可查接口與摘要；需版本/原件/真 consumer | **BLOCKED/PARTIAL** |
| 05 SBB 設計 | PA `sbb.py`、`tool_realization.py`；AES capability_routing 只驗 receipts/trigger；`DESIGN_COMPILE`/雙 consumer 記載有落差 | 可核 schema/欄位；缺真 PACK03/04 同 digest readback 與 legacy negative | **PARTIAL／OPEN P0** |
| 06 AMBP 增量 | HEAD compiler 四 PACK＋REVISE；AES paases_bridge 接 5 required + optional discovery? 需確認六 payload/舊 reader；dirty projection 未提交 | 可比較六 member/舊 reader；缺完整遷移/全域失效 raw | **PARTIAL／OPEN P0** |
| 07 領域標準 | `profiles.py` 有 general/quant/semantic；無 Core/Conditional 五域完整 fixture 證據 | 可列標準候選；需實際五域測試 | **PARTIAL** |
| 08 JIT context | AES 有 exact-set routing/PlanRevision；無完整十欄 projection 與 negative raw | 方法可查；真 host/負例未跑 | **PARTIAL** |
| 09 Prefab | 前回合 CKRS vault/freshness 局部；無 qualified Blueprint/Verification Prefab lifecycle/held-out | 只能候選；不能稱重用通過 | **OPEN** |
| 10 CEE | `src/aes/cee.py` descriptive；無新配對/held-out telemetry；K02 COST_FAIL 尚在 | 可盤點 E0–E3 契約；不能量效益 | **OPEN** |
| 11 ABAR/RCA | PA `rca.py` 與 AES FSAR 存在；無 new ABAR pre-grant / 同 digest invalidation live；前回合 CKRS evidence-verify 同源 INSUFFICIENT | 可核契約與缺口；不能完成獨立 RRR/ABAR | **BLOCKED** |
| 12 整合 | 無新 v1 ABAR/Grant/FSAR/release readback；r12 已批准成果可作基線，不可作 v1 | 只能交付研究報告與 handoff 草稿 | **NOT_RUN** |

### C. 舊版／新版／metadata 的三層分離

- **產品版本**：PA 核心 `0.1.0`（pyproject & `pa_ases --version`）；**Repo 插件實物**：Blueprint Compiler `0.4.0`、FDE Stack `0.2.0`（plugin-dist/zip/plugin.json）。
- **宿主 metadata 快取**：Blueprint Compiler `0.5.0`、FDE Stack `0.4.0`（plugin.json/.codex-plugin；skills/reference mtime/content 不變、沒有 runtime code/tests）。
- **AES 宣告**：profile/lock/AGENTS/README 稱 Blueprint `0.5.0`、FDE `0.4.0`；但 lock 的 ZIP SHA 恰是本地 0.4.0/0.2.0 bytes。這不是單一版本數字問題，而是版本標籤、artifact bytes、runtime tree、consumer pin 四者未綁定。
- **結論**：合法陳述只能是「workspace repo 可驗證 0.4.0/0.2.0 bytes；宿主 cache 有 0.5.0/0.4.0 metadata；AES 宣告 0.5.0/0.4.0；0.5.0 runtime 未找到／未證」，不能簡化為「PA 0.5.0 已可用」。

### D. 跨回合依賴與狀態

- **前 fullstack R0**：AES 0.11.0/r12 main；表現 `277 passed/2 skipped`、manifest 903 verified、loop `STRUCTURAL_PASS_ONLY`、r12 FSAR local ACCEPT（14 active＋92 inherited、7 advisory、`TEST_ENV_ONLY`）；整體研究 `LIMITED`。
- **前 CKRS R0**：CKRS product 0.6.0 pin vs mounted 0.7.0 `BINDING_MISMATCH`；QMD models missing；AIKD `PARTIAL_PREVIEW`；evidence-verify 2/2 `INSUFFICIENT`；研究 `LIMITED`，K02/K04/K05/K11 OPEN。
- **本回合 BC**：BC04 依賴 K03/K09、BC08 依賴 K06、BC09 依賴 K08、BC10 依賴 K02、BC11 依賴 K09；前回合的 OPEN 不是本輪可跳過的 PASS。只能把前回合 `HIGH-LEVEL`、`STRUCTURAL` 或 `LIMITED` 記錄作 **inputs**，不可借來關閉 BC。**
- **跨核心交接限制**：CKRS 的人工/鎖定證據可以作 BC04 的輸入候選，但在 CKRS producer 未被 AES adapter 接受、無同 digest Consumer 之前，BC04 只能 `BLOCKED`，不是「CKRS 完成所以 Compiler 完成」。

## Comparison 比較與對照

### 主計畫 vs Blueprint／藍圖／討論

| 面向 | 主計畫 `AES-R0-BC plan.1` | Blueprint／整體藍圖 | 本輪判讀 |
|---|---|---|---|
| Gate 命名 | `RG-BC01–12` 研究 exit；`G-BC01–14` candidate engineering | 早期 Blueprint 有 `BC-Gxx` 混稱；全域有 G01–G12 | 主計畫分層較正確，但舊 `BCG` mapping 與 `G-BC` 需表；不可按同號互認 |
| BC 依賴 | BC05 依賴 BC04；BC04 依賴 K03/K09；BC11 依賴 K09；BC12 依賴全包 | 早期藍圖允許部分並行；全域計畫有 18 R0 五波 | 不可將局部候選 artifact 當父 R0 gate 完成；保留「輸入 snapshot／局部 receipt」與「父包 accepted」分欄 |
| AMBP payload | 主計畫明記 r12 六 payload（四 PACK＋dag＋discovery） | 早期全域描述容易只講四 PACK；舊 reader 為五 member | 以 r12 六 payload 為現況；migration/backcompat P0；不自行丟 discovery 或新增第七 member |
| `106` | 保 106 outcomes、新舊映射 | 早期舊稿常把 106 當單次逐項覆蓋 | 正確口徑是 **106 committed universe = 14 active + 92 inherited**；非 106 全部 new raw |
| ABAR | BC11 首建 ABAR preconstruction profile | 全域討論期望 ABAR + RRR + FSAR 分層 | RRR 研究准入→ABAR 藍圖施工前准入→FSAR 施工後確認；三者不可互代；RRR 也不等於 Grant |
| CEE | BC10 描述性 E0–E3／null | 舊研究曾提相對比較；Owner 已撤回 superior 硬門檻 | 只描述性；缺 telemetry 不填 0、不建立優越性 Release Gate |
| 版本 | 主計畫稱 PA0.5 exact tree | 工作區實際 0.4.0/0.2.0；mounted metadata 0.5.0/0.4.0 | BC01 先解版本身份；在版本未釘前所有 path/檔名/line 精確 patch 只能 `PROPOSED`，不得逞 |
| 來源與 242 條 | 主計畫 21 個去重身分／48 歷史候選義務；242 索引仍在附錄 | 前回合 10 卷 242 SRC rows 僅機械盤點 | 242/242 不是語義採納；BC04/BC11 需按需實際讀取與 disposition |
| 外部研究 | W01–W05＋SBB 矩陣 | 前回合 HarnessTax/SkillRSI/SpecEngineeringBench/LLM Wiki 等 | 都只是 SUPPORT、無 DIRECT_U1；不可把平台搜索結果當 AES 效益 |

### 版本／artifact 對照表

| 觀察位置 | Blueprint Compiler | FDE Stack | 備註 |
|---|---|---|---|
| `AES-PA-ASES/plugin-dist/*/plugin.json` | 0.4.0 | 0.2.0 | 本地實物 |
| `AES-PA-ASES/plugin-dist/*.zip` SHA-256 | `65202dec…` | `8df9acbd…` | 與 AES.lock plugin zip pin 相同 |
| `AES/core/profiles/aes-joint.json` | 0.5.0 | 0.4.0 | AES binding labels |
| `AES/core/AES.lock.json` | 0.5.0 | 0.4.0 | 但 zip SHA 指向本地 0.4.0/0.2.0 |
| `created-by-me-remote` cache | 0.5.0 | 0.4.0 | metadata；skills/ref bytes 同舊版；無 src/tests/scripts |
| `AES-PA-ASES/src/pa_ases` | CLI product 0.1.0，core `core/2026.12.07-r1` | （同一個 PA core repo） | 產品版本≠plugin semver；勿混 |

## Counterevidence 反證與反例

1. **「裝了 plugin 就等於有新版 runtime」反證**：宿主 0.5.0/0.4.0 cache 只有 metadata 與同版 skills/reference，沒有 `src`/`scripts`/`tests`；本地 repo/plugin-dist 仍是 0.4.0/0.2.0。版本標示不能替代 bytes、runtime tree 與同 tree regression。
2. **「AES doctor 綠燈等於 PA live 驗收」反證**：`cli.py` 的 doctor 不檢查 PA plugin semver；只驗 profile/bundle/optional CKRS。零 `BINDING_MISMATCH`（CKRS）之外，PA 相關版本仍未閉。
3. **「dirty compiler 已經實作 SBB」反證**：dirty 只把 `SBB_DECISION` 的名字/rule 文字注入 PACK04，無 decision digest/消費者合約/負例；且檔案未提交，不能作 canonical evidence。正式 SBB 仍需 BC05/BC06/BC11。
4. **「六 member 已就緒」反證**：AES `paases_bridge.py` 對 six member 有 required/optional 處理；本輪需核對 prompt 的 exact member、舊 reader、`discovery.json` 與 `revision.json`。未實讀/遷移全鏈前只能更正申訛，不得冠 PASS。
5. **「ABAR 只是再蓋一層」反證**：ABAR preconstruction 與 RRR postresearch、FSAR postbuild 各有 subject/digest；舊 ABAR receipt 在 revise 後必須失效，否則重演 stale准入。
6. **「外部 benchmark 證明 SDD 有效」反證**：W03 有實證反例，SpecEngineeringBench 顯示覆蓋/綠燈不等於缺陷揭露，LLM Wiki vs Raw 顯示編譯資料不是必然更省/更好；都需本地同 task/Oracle/held-out/telemetry。
7. **「CEE 可做 release 優越門檻」反證**：`AES/src/aes/cee.py` 固定 `DESCRIPTIVE_ONLY`，缺測 `null`；無新 matched 三臂數據。
8. **「多 Agent/多規劃一定更快」反證**：HarnessTax 與 More Agents 等反對無條件全開；`max active children=3`、2–4 lanes 須分波與真 host receipt；Python thread/fixture 不算 Native subagent。
9. **「把 106 全部重跑才叫歸零」反證**：106 是 14 active＋92 inherited 的 committed universe；若 R0-16 新教材或新 AC 加入，需依法 CR 增量 mapping，不能縮分母也不能把歷史 106 當本輪全部逐項新驗。
10. **「工作區 0.4.0/0.2.0 比 0.5.0/0.4.0 舊，所以應直接忽略」反證**：Owner 的可驗證 bytes 才是 BC01 根；0.5.0 只有 metadata cache 時，不能為迎合版本敘事而選尚未驗證的目標；需 Owner CR / 新 release builder 重新產出、測試與 pack。

## Conflicts 衝突與裁決

| 衝突 | 事實 | 裁決／CR |
|---|---|---|
| P0 Artifact vs labels | AES labels 0.5.0/0.4.0；local repo zips 0.4.0/0.2.0；lock zip SHA 又 pin 實際 0.4.0/0.2.0 | `BC01-CR1`：先鎖 single expected artifact/version；不以新 label 改寫舊 bytes；更新 profile/lock/doctor 需明文遷移 |
| P0 Metadata cache vs source runtime | 宿主 0.5.0/0.4.0 只有 plugin.json/skills/refs；無 src/scripts/tests | `BC01-CR2`：0.5.0 runtime `NOT_CONFIGURED/NOT_FOUND`；有真實 source/tests/ZIP/commit 再驗；不可將 cache 當 live 資格 |
| P0 Dirty compiler | `compiler.py` 工作樹 +6 行、未提交、無 digest/consumer/負例 | `BC01-CR3`：不 reset、不 commit、不用作 baseline；由 Owner/作者決定回滾或正式 feature CR；不得在 dirty tree 上跑正式驗收 |
| P0 PA 0.5 exact tree | 主計畫自述未讀取 0.5.0 exact tree，只有 0.4.0 本地證據 | `BC01-CR4`：取得 exact PA0.5 tree 前，所有 file-line patch/qualification 只 `PROPOSED`，不得稱已核 |
| P0 SBB 雙消費 | `capability_routing.pa_sbb` 的 consumer 是 FDE；`consumer=D…` 與 PACK readme 記載存在落差；dirty projection 無 digest | `BC05-CR1`：版本化新增 `consumers` binding（Compiler PACK03/04＋FDE TRC），保留 legacy reader；同 decision digest readback |
| P0 AMBP 六 member vs 舊五 | PA bridge/既有 reader 有 5 required + optional discovery；r12 source 可能有六 payload；history 曾用五 | `BC06-CR1`：決定 current schema1 六 payload exact set；舊讀者可讀／顯式 reject unknown；`revision.json` 不能偷偷塞進 seventh member |
| P0 ABAR pre-grant | r12 FSAR post-hoc；未有新 ABAR 同 bundle/scope/oracle bind grant | `BC11-CR1`：在既有 orchestrator grant 前置新增 ABAR receipt，不新增 terminal；舊 ABAR 於 revise 後撤；缺 receipt HOLD |
| P0 scope/Oracle/106 | r12 106=14+92；v1 scope/REQ/AC 未正式核 | `BC11-CR2`：做新舊映射/撤回 ledger；不得縮分母；106 不能拿當 v1 全部 PAS |
| P0 dirty + version 交叉 | dirty compiler.py 是 0.4.0 tree 的本地 candidate，卻被拿來推導 0.5.0 SBB 支援 | 禁止：先釘 version/source；dirty diff 只能作為待審研究輸入，不進 evidence bundle 的 canonical |
| P0 Gate naming | `BC-G01..14` vs `RG-BC01..12` vs CKRS 的 `K-G` vs R0/Release/GFSAR Gxx | 建 namespace `RG-BCxx / G-BCxx / K-Gxx / R0-Gxx / E-Gxx`；同號不可互認 |
| P0 cycle | BC04→K03/K09；K09→K07→K02；K02→R0-17→R0-15→K09 等鏈可循環 | 分離「局部 input snapshot」與「整包 gate」；K02 baseline 可先服務 K07/BC10，完整 R0-17 後結算；K09 preliminary claim ledger 不得自稱 RRR |
| P1 RRR / ABAR / FSAR 分層 | 討論 9056–9071 要求研究→藍圖→施工三個 loop；Owner 同時要求輕薄治理 | RRR 研究准入、ABAR 藍圖准入、FSAR 施工後；依風險分級，高風險/正式變更不可跳；不可把 RRR 當 Grant |
| P1 Checkrun / preflight 語義 | preflight 要求 BC 全 PASS + evidence non-empty + open_p0=[]；summary 初始全 NOT_RUN/open_p0 只列 5 P0 | preflight 只是格式 smoke、非准入授權；在完成 BC 證據前不得使用 `PASS`；summary open_p0 與完整 17 個 P0 風險表需 crosswalk |
| P1 R0-16 子義務 | 48 子義務/4 專項計畫未分配 R0-16 項；BC04 用 K04 未列依存 | CR 補 4 子義務／映射；未補前 BC04/BC12 不得宣稱全覆蓋 |

## Gaps 缺口、CR_OPEN 與未決 P0

- **BC-CR 風險帳**：計畫列 `BC-CR01–24`；其中 P0 共 17 項（01–14、19、22、23）、P1 共 7 項（15–18、20、21、24），但 `machine_summary.open_p0` 只列 01/02/03/05/08；這不代表其餘 P0 被關閉，只是 metadata 摘要不足，需補 crosswalk。
- **P0 前五名**：01 新 Owner CR；02 PA 0.5 exact tree／source；03 20,257 行討論/認同語義；05 CKRS CLI/真來源；08 ABAR pre-grant。其餘 P0（04 AIKD raw/NRTV、06 SBB 雙 consumer、07 正式變更適用性、09 六 payload、10 Owner role spoof、11 scope/Oracle/106、12 真 host、13 CI/release 授權、14 自簽、19 FSAR A1/A2、22 UNKNOWN effect、23 bundle/plan/Grant 失效）仍是正式 v1 阻斷。
- **本輪四個核心實證缺口（O4 dynamic O1b/O3b）**：
  1. `BC01_PA050_source_tree_test_artifact`：PA 0.5.0/0.4.0 local source/runtime/tests/ZIP 缺失；mounted cache 只 metadata；AES lock hash 與 label 不一致。
  2. `BC04_BC08_BC11_K_consumer_RRR`：CKRS R0 OPEN、adapter/doctor 仍 `BINDING_MISMATCH`、無同 digest 真 consumer 與 fresh RRR/ABAR。
  3. `BC05_BC06_SBB_dual_consumer_six_payload_migration`：SBB 兩個 consumer 條款未有真 PACK reader 與 legacy migration；六 member/舊五相容未全測；dirty compiler 只文字投影。
  4. `BC10_BC12_CEE_telemetry_FSAR_release`：無 matched 三臂 telemetry/held-out、無新 FSOC/Oracle/FSAR/安裝回滾/release readback；r12 結果不可借作 v1。
- **未驗清單**：0.5.0 source commit/tree/API/tests、0.4.0/0.2.0 vs 0.5.0/0.4.0 差異實證、dirty compiler 的正式提交/審查、PA live loader 掛載、OS ACL/真 worktree、全 Owner corpus 語義、SBB/PACK03/04/TRC 真 readback、六 member 舊 reader、ABAR 12 軸 raw、CEE/telemetry、遠端 release 收據。
- **研究狀態**：`LIMITED`（不是 `COMPLETE`）；所有 12 BC 均未達正式 RG PASS（最高僅 `PARTIAL_LOCAL` 或 `INSUFFICIENT`）。本報告只交研究輸入，不交 v1 AMBP/ABAR/FSAR。

## Evidence 證據與可重現收據

### 已實跑／已查看的收據
- 環境：`aes-version.json`（AES 0.11.0/r12）、`aes-doctor.json`（CKRS `BINDING_MISMATCH`，PA 不被 doctor 檢查）、`ckrs-version.json`（CKRS 0.7.0 tree `5419…`）。
- ROC：`aes-main-version.json`、`aes-loop-status.json`（STRUCTURAL_PASS_ONLY）、`aes-manifest-verify.json`（903 files verified）。
- PA repo：`paases-head.txt`（`cca5fbe…`）、`paases-repo-status.txt`（`M src/pa_ases/compiler.py`）、`paases-preexisting-dirty-diff.txt`（+6 lines）、`paases-dirty-compiler-sha256.txt`（`a17f9553…`）；本地 plugin-dist version 0.4.0/0.2.0、ZIP SHA `65202dec…`/`8df9acbd…`；PA CLI `paases 0.1.0`。
- `paases-plugin-version-matrix.json`：local vs mounted metadata files 9 個，只有 `plugin.json` 與 `.codex-plugin/plugin.json` 不同；skills/refs 全 SAME；dirty vs HEAD compiler hash。
- `source-inventory.json`：102 files（11 sources/plans、10 tutorials、19 PA repo、37 PA tests、3 compiler plugin skill files、10 AES files、12 prior R0）。
- CKRS strict searches：`searches/bc12/query-ledger.json`（34 exact hits）、`searches/oirp/query-ledger.json`（721 exact hits）——均 `summary-only` lexical，未冒充 hybrid/語義。
- `report-audit.json`：strict coverage 通過（11/11 requested dimensions、11/11 source files coverage、26 locator matches）；但仍只是 heuristic，非語義／宿主證明。
- `evidence/evidence-result.json`：`evidence-verify` 實跑 2 個 material claims；7 個 source records 因同屬同一 local workspace corpus 折疊為 1 independent origin，2/2 皆 `INSUFFICIENT`、`research_status=LIMITED`；未把同源資料硬升 `VERIFIED`。
- `challenges/o6/challenge-result.json`：O6 對「Blueprint Compiler v1 尚未取得研究准入、施工或 Release 授權」執行具名 challenge（查詢 `"status": "PASS"`），4 個 candidate lines 無反例，結果 `RESISTED`、`tested_candidates=4`；僅本地來源掃描，不是全網或語義證明。
- `query-summary.json`、`delivery-manifest.json`：由 CKRS `ledger-summary`／`manifest-build`／`manifest-verify` 實跑產生；manifest 只保證 portable 相對路徑、byte/hash 一致，不代表語義或授權。

### Locator Index（exact files）
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:5
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:143-153
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:69
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138
- file:AES-CKRS_微重構升級藍圖.md:349-407
- file:AES-CKRS_微重構升級藍圖.md:545-569
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:92
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:226-232
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:3-5
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:9-49
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:53-64
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:68-88
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:93-187
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:189-227
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:229-325
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:331-367
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:373-548
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:550-604
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:605-850
- 《AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃》:1315-1316

### 來源覆蓋清單（11/11）
- `AES v1.0.0 全棧全域面微重構升級_討論.md`
- `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
- `AES-CKRS_微重構升級藍圖.md`
- `AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
- `AES-PA-ASES FDE Stack_微重構升級藍圖.md`
- `指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
- `研究計劃/AES-CKRS_微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
- `研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
- `研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`

另十卷教程 `AI教程_1208_vol-01..10.md` 僅機械盤點（242 SRC rows）作 SUPPORT，不是逐句 semantic PASS。

### 外部來源證據
`external-research.md`（2026-11-01 至 2026-12-23 增量）＋前兩回合 `external-research.md`。當前 web_search 結果為 `SEARCH_SURFACED + ATTACHMENT_CITED`，沒有直接 U1 bytes hash；不升格 `VERIFIED`。主要來源：Thoughtworks Radar Vol.35、OpenSpec 官方、Spec Kit、AWS SpecLens、OST SDD、GitHub Secure Use、OpenSSF Scorecard、HarnessTax、Process Requirements、SpecEngineeringBench、LLM Wiki vs Raw、SkillRSI、HarnessFlow。

## Reverse Audit 反向審計

1. **若說「mounted 0.5.0/0.4.0 即新版完成」**：cache 檔案與 skills/refs 相同、無 src/scripts/tests；只能說 metadata。除非未來取得對應 source commit/完整 ZIP/同 tree tests，否則不反轉。
2. **若說「local 0.4.0/0.2.0 已因 AES lock pin 而等於 0.5.0/0.4.0」**：ZIP SHA 與 plugin.json 版本實為 0.4.0/0.2.0；這是 P0 標籤不一致，不能混同。
3. **若說「dirty compiler.py 就是 SBB 實作」**：只 +6 行文字投影，無 digest/consumer/負例且未提交；若 Owner 將其正式 commit 並驗過，才可重新判定。
4. **若說「doctor ok」**：doctor 只檢 profile/bundle/optional CKRS；CKRS 0.7 mismatch 仍被拒；PA live plugin semver 未驗。
5. **若說「AES r12 通過可借到 PA v1」**：r12 FSAR 僅 old subject、14 active＋92 inherited、7 advisory、`TEST_ENV_ONLY`；ABAR/FSAR 新 subject 未跑，不能借。
6. **若說「ABAR 等於 RRR 等於 FSAR」**：三者主體、時點、reviewer、digest 與失敗處理不同；偷換即治療無效。
7. **若說「SBB/PACK03/04 只要 documented response 就夠」**：必須讀回同一 decision ID/digest、PACK03/04 與 TRC consumer 收據；文件命名不是 implementation。
8. **若說「六 member/舊五相容已完成」**：必須有 source/manifest、舊 reader、缺/多/改 hash 正負例；目前只做靜態面對照，仍為 gap。
9. **若說「R0 全 106 要逐項重驗」**：正確口徑為 106 committed universe=14 active+92 inherited；新增 v1 需求由 CR mapping，不縮分母。
10. **若說「外部 benchmark 證明效益」**：W01–W05 與各論文是 SUPPORT，無 DIRECT_U1，無同 task/host/budget/holdout telemetry；不得把作者數字當 AES 實測。
11. **若說「本報告已完成實作」**：沒改任何 code/config/repo；產物僅研究 run-dir/後續推送。故所有 BC 仍非正式 RG/ABAR PASS。
12. **若說「preflight PASS」**：preflight 只認 12 BC ids + PASS + evidence non-empty + open_p0 empty；不驗 evidence 真/語義/簽章/授权，也不檢蓋所有 P0 CR；只能作 metadata smoke。
13. **若質疑子代理檢查完整度**：3 lanes 是唯讀候選；本洞見部分經 Main 實跑 doctor/version/plugin hash/compare 與 plan JSON parse；其餘需後續真測，不視為已驗。

## Limitations 限制與未證事項

- 研究狀態 `LIMITED`；沒有正式 RG-BCxx/G-BCxx PASS；所有 12 BC 仍在 partial/not_run；文件格式 PASS 不等於研究完成、AMBP 可施工或 v1 可發布。
- 未取得：PA 0.5.0/0.4.0 full source tree/commit/tests/release ZIP；`0.4.0` vs `0.5.0` exact API diff；dirty compiler 的 Owner CR/審查/commit；真 host Native Goal/Plan/subagents/worktree raw；所有 Owner 對話／來源語義驗證；PA adapter 0.7 CKRS 封焊與同 digest consumer；SBB 同 ID 兩個真讀回；六 payload 全 migration/舊 reader；ABAR fresh reviewer；held-out CEE telemetry；FSOC/Oracle/FSAR/install/rollback/release readback。
- 未重跑 PA 675/750 測試、AES 277 tests；也不改寫前兩回合 `TEST_ENV_ONLY` 收据；所有測試數字需以當前 exact command/raw/exit 重新取得。
- 未直接 HTTP GET 外部全文；外部只作 SUPPORT、不作 `VERIFIED`。無 host 簽章，無 J5，無 `PRODUCT_QUALIFIED`，無相對優勢宣稱。
- 本報告只提出研究裁決；Owner CR、Grant、ABAR/FSAR 與 release 由正確權威動作執行。

## 建議與推薦方案

1. **BC01 先行（P0）**：在同一張版本矩陣釘出 `expected product version`、`artifact version`、`plugin zip SHA`、`runtime tree SHA`、`mounted plugin cache version`、`AES consumer binding` 六欄；目前值必須誠實列 local 0.4.0/0.2.0、mounted 0.5.0/0.4.0、AES labels 0.5.0/0.4.0。任何升 0.5.0/0.4.0 都應由正文 Owner CR 指定新 source/commit/tests/repack，不改舊 ZIP bytes、不重貼 hash。
2. **Dirty worktree 治理**：保留 `src/pa_ases/compiler.py` diff 作研究證據，不在 dirty tree 上做正式驗收；由作者/ Owner 決定提 feature branch + test + review 或回退。不得執行 `git reset/checkout` 清除。
3. **SBB 雙消費契約**：將 `SBB_DECISION` 綁定 `decision_id/version/digest`，在 PACK03 ADR、PACK04 Task、FDE TRC 三處讀回相同 digest；保留 legacy `consumer` 相容版本。若工具未授權/未 qualify，TRC 只能 HOLD／NO_INSTALL。
4. **AMBP 六 member 與 migration**：先決定 `schema_version=1` 精確 payload 集合（四 PACK + dag + discovery）與 control `bundle.json`；用舊五 member/新增六 member 的 legacy reader/unsupported reject 負例；規格新增欄位走版本化，不把 schema 直接跳 2。
5. **ABAR/FSAR/RRR 分層**：BC11/R0-18 先做 RRR；same digest 後進入 ABAR 12 軸 pre-grant；ABAR 無 ACCEPT 不能 grant；施工後 fresh FSAR；release 另授權。保留 106=14+92 口徑與新舊 REQ mapping。
6. **移除跨回合循環**：只用「局部 input snapshot」（K02 baseline、K09 可驗 claim 子集、K06 context contract 方法）餵入相應 BC，不能把父 R0 gate 或完整 RRR/ABAR 當子包前置；建立全域 DAG 拓撲與 namespace `RG-BC/G-BC`.
7. **先做負例再看效益**：pytest 綠、六 member hash、mounted metadata version 都不是最終證據；先建 ABAR、SBB dual digest、six-member tamper、old ABAR stale、dirty/unsupported version、UNKNOWN effect 等負例，再談 CEE/optimization；所有缺測 `null`。
8. **維持現有邊界**：不新增第四 runtime、不改 GitHub Required Checks、不把 r12 或前 CKRS R0 的 partial 當 v1 PASS；一切以同 subject raw/consumer/reviewer 為證。
