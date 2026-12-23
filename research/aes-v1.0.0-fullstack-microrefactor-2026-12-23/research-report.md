# AES v1.0.0 全棧完整正式版暨雙核心協同全域微重構升級 — R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 研究基線：AES GitHub `main` commit `6a11fa9870a674c336712f65616215bf11c6e196`（AES 0.11.0／AMBP 2026.12.22-r12）
- 研究方法：CKRS `brief`（exhaustive）+ O0–O8 Outcome-JIT DAG + 3 個原生唯讀子代理 + 2026-11-01 至 2026-12-23 外部檢索 + deterministic report audit
- 本研究狀態：`LIMITED`（非 `COMPLETE`）；`release_authorized=false`；`host_authenticity_verified=false`；本地證據上限 `TEST_ENV_ONLY`

## Summary 摘要

**最終裁決：ADOPT 微重構研究方向；HOLD 正式施工與 v1.0.0 Release。** 應以現行 AES 0.11.0 控制面為基礎，收斂成「一個 Native Codex 執行主體＋兩個核心（CKRS 知識研究、PA-ASES 工程）＋三個 Plugin（CKRS、Blueprint Compiler、FDE Stack）＋七項 JIT 能力＋三種成果成熟度（Research／Blueprint／Engineering）」。這不是第四個 Runtime，不建立第二個 Planner、Scheduler 或 canonical writer。計畫自身的法位是候選 `v1.0.0-R0-plan.1`，明示「不是新增 Runtime、不是預先批准工具、不是宣稱研究已完成」`AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:3-5`。

本次實際驗證現行 repo 的結果：`aes version` 為 0.11.0／2026.12.22-r12；pytest `277 passed, 2 skipped`；`verify-manifest` 903 files verified；`loop status` 為 `STRUCTURAL_PASS_ONLY` 且 `can_accept_mission=false`；r12 FSAR 現有本地收據為 `ACCEPT`、0 blocking、7 advisory，但屬 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`/`TEST_ENV_ONLY`。**發現一個 P0 現況矛盾：** AES profile/README 宣稱 CKRS binding 0.7.0，但 `aes doctor --ckrs-root <mounted>` 實回 `BINDING_MISMATCH`（expected 0.6.0、observed 0.7.0；tree 0.6 `6ec12a4d…` vs mounted 0.7 `5419ce27…`）。

因此本研究交付的是**可審查的 R0 收斂證據、18 包依賴／狀態、決策與 PLAN/TASKS**，不是 v1.0.0 已實作或可發布的證明。所有施工前必須解決 Owner CR、CKRS pin、ABAR 前置、fresh RRR／FSAR 與真宿主證據。

## Timeline 時間線與來源法位

1. **2026-12-22**：AES 0.11.0／AMBP r12 發布主線，tag `v0.11.0`；本地 FSAR ACCEPT、106 committed outcomes（14 active + 92 inherited）、7 項 advisory。此為現行唯一已批准基線，不代表 v1.0.0。
2. **2026-12-23**：出現本輪 v1.0.0 候選研究計畫、總藍圖、討論匯出與 CKRS／Compiler／FDE／Commander 專項藍圖；均自稱候選／FAIL-CLOSED，不是 Owner 已批准的新 AMBP。
3. **2026-12-23 本輪實跑**：CKRS 0.7.0 外掛可執行；AES 0.11.0 `doctor` 對 CKRS 0.7.0 回 `BINDING_MISMATCH`；AES 全量 pytest 277 passed／2 skipped；manifest 903 files verified；loop status 為結構性通過但不能接受 Mission。
4. **外部時間窗**：2026-11-01 至 2026-12-23（含 arXiv、官方文件、Thoughtworks Radar、工程部落格、教學／影片）；全部只作 SUPPORT，不能升格 Owner 規範。

**Authority Stack**：Owner 最新明確授權 > 已批准現行 AGENTS／AMBP／CR／OpenSpec > 本輪候選藍圖（衝突需 CR）> 歷史討論 > 外部 SUPPORT。`AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:69` 明定「研究不能自行升格為規範」。相同 SHA 副本、同一對話衍生的五份文件、同一論文鏡像都不能算多個獨立來源。

## Intent 原始意圖與設計原意

**原始意圖（Owner 層）**：單一非工程背景 Owner，要的是能「掛載後自主完成研究成果與工程交付」的成果導向系統；過程中以 Native Codex 能力優先、避免重造輪子、遇阻斷能分類恢復、結案要有獨立審查而不是模型自認完成。討論原句強調指揮官不親手執行、只在審查通過時結案、阻斷時進 RCA／AMBP 更新，且不要對證據／治理過度繁瑣化：《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-26、9056-9080。

**設計原意（系統層）**：
- 以**薄控制面**承載 Goal／Plan／Grant／Lease／Effect／Acceptance，而不是新增全能 Agent 或大量常駐角色；`AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:17,19-23` 與 `:263-284`。
- **Native-First**：Codex Native Main／Goal／Plan／Subagent／工具為執行主體；AES 只保存狀態、權限與證據，CI／ownership 不重造。
- **雙核心協同**：CKRS 提供知識／研究／證據／RCA 研究；PA-ASES Blueprint Compiler 把 Owner 合法原意編成可施工契約；FDE Stack 執行、驗證、交付並回報根因。
- **微重構不是重寫**：現有 GoalBinding、PlanRevision、Grant、Lease、EffectAttempt、ReviewerReceipt、FSOC、Oracle Lock、TRC 已存在，要改的是使用方式、資料流、准入、重用、失效與跨核心協作。見《AES v1.0.0 全棧全域面微重構升級_討論.md》:18517-18548。

**不可違反的不變量**：Single Owner／Single Main Writer／Single Goal Authority／Single ACTIVE Plan／No Fourth Runtime／Trust Anchor outside subject／RoundGuard persisted budgets／UNKNOWN effect reconcile-first／Oracle not self-edited／Sole `orchestrator.verify_accept(MISSION)`；另含歷史不可變、CEE `DESCRIPTIVE_ONLY`、`host_authenticity_verified=false`、不越權修改 GitHub ruleset（藍圖:92,441）。

## Requirements 需求與要求

| 需求域 | 正式要求 | 驗收證據／負例 |
|---|---|---|
| 治理權威 | 單一 Owner、Main 唯一 canonical writer；PLAN 只提案；Reviewer 無修復／Oracle 修改／終態權 | 第二 ACTIVE Plan、同 maker 自簽、Reviewer 修改 Oracle 必拒（研究計劃:251-268） |
| 三成果閉環 | Research Readiness→RRR；Blueprint Readiness→ABAR；Engineering Delivery→FSAR→唯一 Mission acceptance | 各階段同 current subject／digest；過期 receipt 不得重用（藍圖:226-232） |
| 雙核心與三 Plugin | CKRS、Blueprint Compiler、FDE Stack 共用一个 Native 引擎與 AES 控制面 | 不得新增第四 runtime／第二 Scheduler／第二 SSOT（藍圖:184-201） |
| 七項 JIT | Context、Skill、Harness、Trajectory、Tool Realization、Verification、Adaptive Evolution | 有 trigger、consumer、receipt、expiry／fallback；無效或過期回 native（CKRS 藍圖:260-270） |
| SBB／TRC | 一份 design-time SBB decision 同時供 Compiler PACK03/04 與 FDE TRC，選型≠安裝 | 只有 `fde_execute` 舊 consumer／未 qualify 工具冒充 ACTIVE 必拒（Compiler 藍圖:420-487） |
| 研究證據 | 四軸分離：provenance、independence、semantic alignment、challenge | 同源鏡像、無 quote、無真 challenge 不得 `VERIFIED`（CKRS 藍圖:471-500） |
| 有界恢復 | 最多 3 delivery rounds、同根因 2 策略、UNKNOWN 先 reconcile、APPLIED 不重播 | timeout 當 NOT_APPLIED、alias 重置、盲重試必拒（FDE 藍圖:324-341） |
| 正式發布 | 所有適用 Release Gate、fresh FSAR、真安裝／讀回／回滾、Owner release grant、remote readback | package/CI 綠冒充 install PASS、舊 r12 FSAR 套新 subject 必拒（藍圖:426-441） |

## 痛點與問題點（Pain Points）

Owner 真正痛點不是「少一個功能」，而是多層 harness 讓成本上升、規格與研究報告沒有被下游真正消費、流程要求只靠文字而 Agent 遵守率不足、測試綠燈不揭露缺陷、審查可能假獨立、選擇工具與實際工具實現脫節、恢復沒有邊界、版本與證據口徑漂移。這些痛點分別對應 R0-04/05/06/07/10/12/15/17 與外部 HarnessTax／Process Requirements／SpecEngineeringBench 的反證。

## 現況與 RCA 根因分析

### 已實測的現行基線

| 項目 | 結果 | 判定 |
|---|---|---|
| Git | main `6a11fa9870a674…`；worktree clean；origin `shw097-team/AES` | exact verified（本輪實跑） |
| 版本／manifest | `aes version` 0.11.0／r12；`verify-manifest` 903 files verified、missing/unlisted/hash_mismatch=[] | exact verified |
| 測試 | `277 passed, 2 skipped in 93.30s` | exact verified（本地 TEST_ENV_ONLY） |
| loop status | `STRUCTURAL_PASS_ONLY`；dop/rcc/trc/jit/edl/fsoc=true；`can_accept_mission=false` | 僅結構，不等於語義驗收 |
| FSAR r12 | `ACCEPT`、0 blocking、7 advisory；`covered_outcomes`=14 active；106 為 committed universe（14 active+92 inherited） | 不可寫成「FSAR 逐項審查 106」 |
| CKRS live binding | mounted `ckrs 0.7.0` tree `5419ce27…`；AES doctor expected 0.6.0 tree `6ec12a4d…` → `BINDING_MISMATCH` | **P0 矛盾** |
| v1 新構件 | repo `src/core/.codex/tests` 掃描無 RRR／ABAR／BlueprintAdmission／Prefab／Commander；尚無 `AMBP/r13`、`evidence/r13`、v1 release | absent／候選未落地 |

### 根因整理（區分事實與假設）

**已觀察到的設計缺口／漂移：**
1. **CKRS 版本雙軌**：profile/README 宣稱綁 0.7.0，adapter 與 product pin 仍硬釘 0.6.0；doctor 實回 mismatch。這會令「已掛新版」同時又「研究／doctor 可用」的宣稱自相矛盾。
2. **施工前准入缺口**：`issue_grant` 現時驗 ticket／PlanRevision／scope／lease，未驗 ABAR／AMBP digest；RRR／ABAR 只存在於候選藍圖，未成為現行 grant 前置。
3. **v1 目標只是設計文件**：RRR／ABAR／Triple-Loop stage graph／BlueprintAdmissionReceipt／Prefab／Commander adapter 在現行 code、contracts、roles、tests 均 absent；不能用文件表當成 PASS。
4. **文件分母口徑不一致**：r12 的 106 outcomes 是 14 active＋92 inherited universe；不是 106 全部本輪逐項重測。另有 P/B/C 各自 G01–G12 同號不同義、CR 15 項 vs 20 項、48 子義務與 V01–V48 候選義務不可相加。
5. **遠端 readback 歷史漂移**：現存 remote-readback 記 `c81cc30`，現行 HEAD/tag 已到 `6a11fa9`，v1 尚未有新的 readback。

**RCA 根因假說（未以新實驗重現，不得標已證）：** 重複 native planner/agent/context 造成 Harness 成本；SBB 設計與工具實現混時點；研究報告沒有真正被 OIRP/FDE 消費；同作者／同上下文造成假獨立；effect／lease／plan revision 不一致造成無界恢復；只回摘要不回原文或全量灌 corpus；把 `TEST_ENV_ONLY` 誤升 host attestation（研究計劃:71-79）。微重構的正確方向是「保全既有契約與歷史，重接責任與證據流」，不是再造一套 Agent 系統。

## 比較與對照：現況 vs 候選 v1.0.0

| 面向 | AES 0.11.0 現況 | v1.0.0 候選目標 | 差距判定 |
|---|---|---|---|
| 控制面 | 有 Goal/Plan/Grant/Lease/Effect/FSOC/FSAR | Thin Commander adapter＋Triple-Loop stage admission | P0：缺 stage admission 實作 |
| 研究准入 | 有 CKRS adapter/handoff；無 RRR | 共用 reviewer capability 的 RRR profile、10 軸 | P0：未實作 |
| 藍圖准入 | 有 AMBP bundle、FSAR | ABAR 12 軸、BlueprintAdmissionReceipt 綁 grant | P0：未實作／候選 |
| 工具 | r12 8 工具 TRC 已 QUALIFIED_ACTIVE_CONSUMED | SBB design-time→FDE TRC 同 digest 雙消費 | P1：只覆蓋 bootstrap 8 工具 |
| 知識／研究 | CKRS 0.6 pin / mounted 0.7；O0–O8 可跑 | AIKD 增量、raw 保留、RRR、6 路 retrieval、prefab | P0/P1：版本與 242 語義未閉合 |
| 交付 | r12 本地 FSAR/install-probe | D0–D6 真安裝／真入口／回滾／release readback | P0：v1 尚無新封裝與真宿主證據 |

### 文件衝突裁決（需 CR，不可默默擇一）

1. **Gate 命名碰撞**：主研究計劃 G01–G12 是 R0 研究 gate；總藍圖 G01–G12 是產品 release gate；CORE 專項另有 G01–G18；FDE 有 FDE-G01–G18。建議正式命名空間 `R0-Gxx / R-Gxx / B-Gxx / E-Gxx` 後再編譯，禁止只寫「G07」。
2. **CR 帳本未對齊**：主計劃有 `CR-R0-01..15`，總藍圖有 `CR_OPEN-01..20`，CORE 研究另列 22 項；須做一對一 crosswalk，不得以一表覆蓋另一表。
3. **48 的三種意思**：主計劃 48 是 4 專項×12 子義務；討論另有 V01–V48 候選驗收義務；FDE 有 FJ-01–FJ-40；不得相加或替代現行 106 outcomes。另主計劃 48 子義務未覆蓋 R0-16，需要補子 ID。
4. **治理輕重張力**：Owner 原話要求研究 LOOP 不要過度針對稽核治理（討論:9069），但 RRR 草案要求雙源、反證、fresh independently。建議由新 CR 明定風險分級 RRR：低風險可 lean RRR，但正式 AMBP／高風險必須完整；不可默默降級。
5. **CKRS 版本**：profile 的 bindings=0.7.0 與 product pin=0.6.0 並存；本次實測 doctor mismatch。這是必須先裁決的版本／相容性 CR，不能用文件改字掩蓋。

## Findings 目標架構與責任邊界

### 總體拓撲

`Native Codex Main / Goal / Plan / Tasks / Tools / Worktrees` 為唯一執行主體；`AES Thin Control` 保存 single canonical state、CAS、Grant/Lease/Fence、Effect、Acceptance；`CKRS` 提供研究與證據；`Blueprint Compiler` 提供 OIRP／SBB design-time／AMBP 編譯；`FDE Stack` 提供 Execute／Assure／Deliver／RCA。成果是 **R（Research Readiness）→ RRR**、**B（Blueprint Readiness）→ ABAR→Construction Eligible**、**E（Engineering Delivery）→ FSAR→Mission Gate**，不是三個 Runtime。

### CKRS 核心（六能力保全）
- 六能力：Knowledge Search、AIKD、Research、Technical Investigation、Evidence Verification、RCA Research Provider（CKRS 藍圖:225-300）。
- AIKD 四層 Raw→Structural→Semantic→JIT；保留 DOC-00、EEE、12-slot/8-field、45 REQ／32 drift 原列；來源／語義／正文分開分母，獨立 replacement 尚需 NRTV（CKRS 藍圖:349-407、1736-1840）。
- 研究 DAG：O0 corpus→O1 retrieval→O2 outline→O3 deep read→O4 gap→(只在真有 gap) O1b/O3b→O5 evidence→(觸發才) O6 challenge→O7 single report→O8 audit；快路只能標 `NATIVE_DIRECT/RESEARCH_LIMITED`，不可冒稱 CKRS COMPLETE（CKRS 藍圖:411-440）。
- 證據四軸與 RRR 十軸；同一鏡像不能當第二 origin；無 telemetry 只記 `NOT_MEASURED`（CKRS 藍圖:471-500、445-460）。

### Blueprint Compiler 核心
- OIRP 七能力＋三增量路徑；每次正式 CREATE/REVISE 要有 CKRS applicability receipt，支援 `REUSE_VALID`／`TARGETED_RESEARCH`／`NATIVE_SOURCE_DIRECT`／`INSUFFICIENT_HOLD`，不是每次都 Full Research（Compiler 藍圖:311-357、391-412）。
- SBB：一份 `SBB_DECISION_RECORD`，兩個 consumer（Compiler design 與 FDE TRC）；舊 registry 只有 `fde_execute`，應加版本化 `consumers` 而不破壞舊 reader（Compiler 藍圖:420-487）。
- AMBP 2.0：四 PACK→`packs/01..04`、`dag.tsv`、`discovery.json` 共六 payload，`bundle.json` 為 control manifest；2.0 是語義設計，不是強升 schema 2（Compiler 藍圖:489-571）。
- 五種編譯路徑：Native Direct／Contract Projection／Delta Revision／Full Compile／RCA Revision；雙向追溯 Owner Source→Intent→REQ→Contract/DAG→Oracle→Raw→Delivery（Compiler 藍圖:521-587）。
- ABAR 12 軸與候選 `BlueprintAdmissionReceipt`；唯一 authoritative decision 仍是 AES Grant，Reviewer 不寫 Mission terminal（Compiler 藍圖:673-747）。

### FDE Stack 核心
- RCA Specialist 保留 8 職責；R0 已知直修、R1 本地重現鑑別、R2 跨元件請 CKRS C08、R3 高風險 readback/HOLD；規格根因回 Compiler，code 根因留 FDE（FDE 藍圖:252-286）。
- Execute：最小 TaskRef 須保留 goal/plan/AC/Oracle/permission/rollback/effect 等十項引用；缺一即讀原件或 HOLD；Native→專案既有程序→Prefab→最薄 harness→最小自建；Grant/Lease/Fence 必須在每次 effect 前驗，UNKNOWN 先 reconcile（FDE 藍圖:292-341）。
- Assure：Task/Slice、Phase、Mission Full 三層；九道硬閘門；r12 advisory A1（尾隨非摘要誤收）／A2（合法裝飾摘要誤拒）要修既有 parser，不得換 Oracle；仍以 raw+exit+exact membership 裁決（FDE 藍圖:345-375）。
- Deliver：D0 預檢→D1 build→D2 package hash→D3 真安裝→D4 已安裝版真入口／readback→D5 LKG 回滾 drill→D6 另行 Owner release authority；package/CI 綠不等於 install PASS（FDE 藍圖:379-403）。

### Commander／PLAN／Reviewer（CORE）
- 指揮官 = Thin Mission Contract Adapter：Authority Binding、Outcome Readiness、JIT Capability Routing、Recovery/Acceptance Control；不建立第二 scheduler、不親手施工（CORE 藍圖:981-1057）。
- PLAN LANE = 只產 Plan／PlanDelta proposal，Main 未接受前不改 canonical plan；L0 Native Direct、L1 Verified Planning Prefab、L2 Specialized Planning Lane，不是每 Mission 常駐（CORE 藍圖:1063-1161）。
- Reviewer = 同一 Native Reviewer capability 的四個 stage profiles：RRR、ABAR、TASK_PHASE、FSAR；各有不同 context／subject／criteria／verdict；不設三個 Reviewer Runtime（CORE 藍圖:1169-1288）。

## 18 個 R0 主包、48 子義務與五波

五波是依 DAG ready 分波，不是硬同步、不是 delivery round。下表依 `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-204` 彙整；「本次狀態」為本研究交付的誠實覆蓋等級，非正式 R0 PASS。

| 包／依賴 | 必要成果與最低負例 | 本次狀態 |
|---|---|---|
| R0-01（無） | source-authority-intent register；舊新衝突／撤回混同拒 | 部分：現行＋主要來源已讀，歷史 raw 未逐條重讀 |
| R0-02（無） | current capability／contract inventory；漏 SHA／tree／API／tests／106 outcomes／7 advisory 拒 | 本輪已做本地 version/manifest/tests/loop 與 repo 盤點；遠端 ruleset 未完整重讀 |
| R0-03（無） | actual host/model/provider matrix；fixture 冒充 host 拒 | 有限：只知本宿主/工具版本，沒有 provider raw/telemetry |
| R0-04（01,02,03） | native-overlap／responsibility decision；第二 ACTIVE plan 拒 | 完成桌面交叉分析；待真 host lane 實證 |
| R0-05（04） | stage admission／invalidation graph；stale receipt 拒 | 完成設計分析；RRR/ABAR 尚未實作 |
| R0-06（02,03） | CKRS reuse/invoke/discard matrix；假 CLI/未 invoke/fallback 冒充拒 | CLI 0.7.0 version/plugins 已跑；但 0.6 pin mismatch、未全 capability invoke |
| R0-07（01,06） | 45 REQ／32 drift／source semantic closure；刪源仍命中、錯分母拒 | 僅整理文件引用；原始 AIKD ZIP／NRTV 與語義矩陣未完成 |
| R0-08（07,06） | AES-KB/PKW/Code KG＋ACL/locator；越權／刪源仍命中拒 | 設計審查完成；無新 code graph 評測 |
| R0-09（01,05,07） | 四 PACK／六 payload／Δ／profile／OIRP mapping；缺 payload／舊 schema 破壞拒 | 文件交叉分析完成；schema migration 待正式編譯 |
| R0-10（02,09） | design-time SBB＋TRC consumer；未 qualify 冒充 active 拒 | 方向已定；無新工具 install/卸載測試 |
| R0-11（05,10） | Execute/Assure/Deliver plan；install／rollback 未實測拒 | 設計分析完成；v1 實裝未執行 |
| R0-12（11,06） | bounded root-cause contract；UNKNOWN 盲重試／無重現升格拒 | 現有 code/文件證據整理；無新 RCA 實驗 |
| R0-13（04,06,08） | JIT context/skill/harness/no-overlap；刪硬約束／假並行拒 | 分析完成；JIT 七項未落地成 code |
| R0-14（13） | qualified prefab lifecycle；過期／異環境／一次成功通用拒 | 分析完成；無 qualified prefab |
| R0-15（05,11,12） | positive/negative/full-scope contracts；錯 subject／self-review／A1A2 偽摘要拒 | 本地基線與 r12 7 advisory 讀回；v1 FSAR 未跑 |
| R0-16（07,08,10） | 全 242 SRC inventory／semantic adopt-reject；漏 disposition／鏡像雙源拒 | **僅機械 242/242 列索引，逐條語義審查未完成（OPEN）** |
| R0-17（03,13,14,15） | CEE descriptive＋cost/recovery/complexity baseline；缺 telemetry 填 0／相對優勢硬門拒 | 無新 A/B/C、held-out 或 telemetry；全部 NOT_MEASURED |
| R0-18（09,10,11,12,14,15,16,17） | 單一 canonical report→single AMBP handoff；同作者／stale digest／重複報告拒 | 本報告為研究整合稿，尚未 fresh RRR、未交付 Compiler 正式 AMBP |

**48 子義務結論**：K01–K12、BC01–BC12、FDE-01–FDE-12、CORE-01–CORE-12 是研究工作分類，不是 48 個 Agent；本次已把對映與缺口記入 `research-dag.json`／`PLAN.md`，但尚無足夠 raw 把任何 R0 包宣稱正式 PASS。特別注意：主計劃列出的 48 條子義務沒有對映到 **R0-16**，需補 4 條 R0-16 子義務後才可完成 18×4 守恒（本輪標 CR）。

## 外部研究、反證與不採納項

外部檢索（2026-11-01 至 2026-12-23）詳見 `external-research.md`。核心交叉比對：
- **HarnessTax**（2026-12-03，arXiv 2612.05657）：較重 harness 成本可達 2.1×而成功率未見統計顯著改善 → 支持 Thin Control，不支持常駐 Super-Agent。
- **Process Requirements**（2026-12-08，arXiv 2612.12229）：771 流程要求、4 模型、100 SWE-bench Pro 任務，遵守率約 38.4%–52.5% → 支持 runtime gate／Grant／Receipt，不支持只靠 AGENTS.md。
- **SpecEngineeringBench**（2026-11-24，arXiv 2611.32973）：78 repo／100 cases／7 agents，高測試覆蓋不等於缺陷揭露 → 支持 negative oracle、spec-derived cases、fresh review，不支持「pytest 綠即正式版」。
- **Parallel Subagents**（2026-11-25，arXiv 2611.33893）支持困難任務以獨立檢查與模組化分工獲益；**More Agents...**（2026-11-13，arXiv 2611.17610）則提醒多代理不普遍優於等量資源的取樣/thinking → 採 2–3 唯讀 lane＋必要時觸發，不無差別 fan-out。
- **SkillRSI／S-Code**（arXiv 2612.07398／2612.07455）支持 Verified Prefab；但一次成功≠通用，無 expiry／negative applicability／consumer 不升級。
- **LLM Wiki vs Raw**（arXiv 2612.35420）是反證：不能宣稱 Wiki/AIKD 必然省成本；保留 raw＋AIKD＋JIT query 三分母。
- **Thoughtworks Radar Vol.35（2026-11）** 將 OpenSpec 提升至 Trial、提醒 Markdown 需維護紀律；**LLM4S 1.0.0** 與 **Pia ADR-0118** 支持「1.0=相容性承諾＋工程資格」，不是功能口號。
- **明確不採納**：第四 runtime／第二 planner／每工作包一 Agent／預裝 GraphRAG 或大型 orchestrator／摘要取代 raw／45 或 242 全量當語義完成／一次成功通用 Prefab／無界自我改寫／以相對優勢或缺測 0 當發布 gate／package-only 綠燈冒充真安裝。

**外部證據等級**：本輪為原生 `web_search` 檢索並與附件引用同 URL 交叉比對，屬 `SEARCH_SURFACED + ATTACHMENT_CITED`；未做直接 U1 逐頁 HTTP 抓取與 bytes hash，不能升為 `DIRECT_U1` 或 `VERIFIED`。所有論文百分比為原作者實驗，不是 AES 實測。

## 研究證據與可重現收據

- `brief.json`：CKRS exhaustive OutcomeContract（requested dimensions 11 項：original_intent、design_intent、requirements、pain_points、goals、comparison、counterevidence、root_cause、recommendation、evidence、limitations）。
- `jit-state.json`：O0–O8 動態狀態；O0 inventory、O1 三 lane＋targeted search、O2 coverage outline、O3 合成、O4 gap check、O5 evidence、O6 challenge、O7 唯一報告、O8 audit/manifest。
- `aes-version.json`／`aes-profile.json`／`aes-doctor-ckrs-0.7.0.json`／`ckrs-version.json`：實際版本、profile、binding mismatch 收據。
- `pytest-aes-baseline.txt`：`277 passed, 2 skipped in 93.30s`。
- `source-inventory.json`、`tutorial-volume-inventory.json`：11 份來源／計劃文件＋10 卷教程（4,683,839 bytes、137,106 行、242 SRC rows）＋repo baseline 文件 hash。
- `searches/`：2 個 strict CKRS search ledgers；`rrr` 289 hits、`capability_routing` 257 hits（exact lexical summary-only，未冒充 hybrid）。
- `report-audit-pre-gap.json`：strict coverage 通過，11/11 維度、26 locator matches（25 distinct）、11/11 source files coverage。
- `evidence/evidence-result.json`：`evidence-verify` 實跑 2 個 material claims；因來源同屬同一 `owner_design_corpus_2026_12_23` 起源而被折疊，結果為 `INSUFFICIENT`（2/2）、5 source records / 1 independent origin、`research_status=LIMITED`；未把同源文件硬升 `VERIFIED`。
- `challenges/o6/challenge-result.json`：針對決策翻轉命題「AES v1.0.0 尚未取得施工／發布授權」執行具名 challenge（查詢 `"release_authorized": true`），測試 3 個 candidate lines 無反例，結果 `RESISTED`、`challenge_executed=true`、`tested_candidates=3`；這只是本地來源掃描，不是全網或數學證明。
- `query-summary.json`、`delivery-manifest.json`：由 CKRS ledger-summary／manifest-build／manifest-verify 產生與驗證；結構稽核只代表 deterministic heuristic，不是 semantic truth。

## Reverse Audit 反向審計

1. **候選文件不是 Owner 授權**：主計劃／總藍圖多處自稱 candidate／FAIL-CLOSED；不能把「ADOPT」段落或討論中的模型回答當成 Owner CR。
2. **獨立性不足**：五份設計藍圖都源自同一批討論，互相引用不能當兩個獨立來源；本次 evidence-verify 對多數設計命題會呈 `INSUFFICIENT`（同源）而不是 `VERIFIED`，這是正確限制。
3. **R0 未全完成**：R0-03 host／provider、R0-07 AIKD raw／NRTV、R0-16 242 逐條語義、R0-17 telemetry／held-out 均缺；若把本報告當「所有 R0 已完成」屬超證據宣稱。
4. **錯誤現況宣稱風險**：常見錯寫包括「CKRS 0.7.0 已綁定且 doctor 正常」、「106 outcomes 都經本輪 FSAR 逐項覆蓋」、「r12 檢核直接等於 v1.0.0 PASS」、「v1 code 已全部實作」；本報告已逐一否定。
5. **外部引用風險**：未做直接 U1 fetch 與原始全文下載，僅用搜尋結果＋附件引用；引用日期／數字以來源文本為準，後續正式 RRR 仍要取得原文 bytes／quote。
6. **方法偏差**：本輪只有一個主要模型與本地 Windows 環境；沒有新 A/B、held-out、provider token receipt；不能據此宣稱成本／效能優勢。

## 限制與未證事項（Limitations）

- `research_status=LIMITED`：完成的是 R0 研究的核心整合、現況盤點、設計交叉比對、外部掃描與 PLAN/TASKS；未完成 242 條逐項語義採用、AIKD 原始 corpus/NRTV、真 host E2E、held-out CEE。
- `host_authenticity_verified=false`；所有本地收據為 `TEST_ENV_ONLY`，FSAR 為 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`，不得說 J5／host-signed。
- **CR 仍 OPEN**：主計劃 `CR-R0-01..15` 全部 OPEN；總藍圖另有 20 項 CR_OPEN；CORE 另有 22 項。至少以下 P0 阻塞正式編譯：Owner CR／施工 Grant、CKRS 版本 pin／doctor mismatch、RRR/ABAR schema／grant 前置、R0-16 子義務缺口、原始 AIKD/NRTV、fresh RRR、v1 FSOC/Oracle/FSAR、真宿主 telemetry、真安裝／回滾／release readback。
- 本研究未修改 AES canonical repo，也未发布 v1.0.0；PLAN/TASKS 中的「施工」項目全部是待授權計畫，不是已執行。

## Recommendation 建議與推薦下一步

1. **立即採納的方向**：保留 AES 薄控制面、雙核心三 Plugin、三成果閉環、七 JIT、有界恢復與 reviewer profile；不新增 runtime、不明確重寫現有契約。
2. **先做版本與口徑修復（P0，先於任何 v1 施工）**：
   - 由 Owner CR 裁決 CKRS 產品 pin（保留 0.6.0 或升級 0.7.0）；若升 0.7.0，同步更新 `research_adapter.py`、bridge、profile、tests、doctor，並保留舊收據可讀；不要只改 README。
   - 建立 canonical gate namespace（R0／Research／Blueprint／Engineering 分開）與 15 vs 20 CR crosswalk；補 R0-16 四項子義務；明文區分 106 committed universe（14 active+92 inherited）與新 v1 outcome 分母。
3. **依 DAG 完成 R0**：W1 先 R0-01/02/03（最多 3 唯讀 lane）；R0-03 無真 host receipt 即 `LIMITED` 串行。W2 依賴 R0-04/05/06/07/08；W3 R0-09/10/11/12；W4 R0-13/14/15/16/17；最後 R0-18 單一報告交 fresh RRR。任何缺 raw／錯 subject 即 HOLD。
4. **只有 RRR ACCEPT 後**：由 Blueprint Compiler 編唯一 AMBP r13（四 PACK、六 payload、雙向 traceability、delta impact）；fresh ABAR（12 軸）後才可向 Owner 申請 v1 施工 Grant。
5. **v1 施工後**：保留 106 outcomes 與 7 advisory 的 lineage、新 FSOC/Oracle lock、v1 evidence subject；以 FDE 有界修復（3 rounds／2 strategies／UNKNOWN reconcile）執行；最終由 fresh FSAR＋`orchestrator.verify_accept(MISSION)` 唯一終態，另由 Owner release grant 才發布。
6. **不要使用**：以本報告或 r12 FSAR 冒充 v1.0.0 PASS；以文件數／pytest 綠燈替代真入口、真安裝、回滾與 host 證據；把外部論文數字當 AES 實測。

> 交付定位：本報告與 PLAN/TASKS/companion artifacts 可供外部 AI 與工程團隊直接參照；但它們是 **R0 研究輸入**，不是 Owner CR、施工 Grant 或 v1.0.0 正式發布證明。

## 定位索引（Locator Index）

- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:251-268
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:272-286
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:293-295
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:92
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:226-232
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:426-441
- file:AES-CKRS_微重構升級藍圖.md:225-300
- file:AES-CKRS_微重構升級藍圖.md:411-500
- file:AES-CKRS_微重構升級藍圖.md:1065-1108
- 《AES-PA-ASES Blueprint Compiler_微重構升級藍圖》:420-487
- 《AES-PA-ASES Blueprint Compiler_微重構升級藍圖》:673-747
- 《AES-PA-ASES FDE Stack_微重構升級藍圖》:290-341
- 《AES-PA-ASES FDE Stack_微重構升級藍圖》:345-403
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:981-1057
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:645-661
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:18517-18548

## 來源清單與檔案覆蓋

本輪授權來源根目錄 `source/AES v1.0.0 全棧全域面微重構升級` 下 11 份文件均納入 manifest；完整 hash 見 `source-manifest.json`：
- `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
- `AES v1.0.0 全棧全域面微重構升級_討論.md`
- `研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
- `AES-CKRS_微重構升級藍圖.md`
- `AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
- `AES-PA-ASES FDE Stack_微重構升級藍圖.md`
- `指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
- `研究計劃/AES-CKRS_微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
- `研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
- `研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`
- 外加之十卷 AI 教程：`source/AI教程_1208/AI教程_1208_vol-01.md` 至 `vol-10.md`（機械 242 source index；語義採納仍 OPEN）

