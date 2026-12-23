# 指揮官／PLAN LANE／各審查 LANE 微重構升級 — R0 研究報告

- 研究日期：2026-12-23（Asia/Taipei）
- 主研究計劃：《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》（`AES-R0-Core plan.1`，1500 行，SHA256 `15d5410b97b820697e4424831318b67eb91adfc95c2e7064771401e6a2afbbe2`）
- 承接基線：AES main `6a11fa9870a674c336712f65616215bf11c6e196`（0.11.0／AMBP `2026.12.22-r12`）；AES-PA-ASES HEAD `cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7`；AES-CKRS HEAD `1323841667cacc78aa30caf397e5c3415c32b1af`
- 研究狀態：**`LIMITED`**；主計畫自身狀態 `FAIL-CLOSED`、研究／施工／Release 尚未正式通過；`claim_ceiling=PLAN_ONLY`
- 唯一 canonical writer：Main；3 個原生唯讀子代理並行；未修改 AES、AES-PA-ASES、AES-CKRS、`source` 或任何歷史 tags／evidence

## Summary 摘要

**最終裁決：ADOPT「薄指揮官契約介面＋唯一 Native PlanRevision＋一個共用獨立 Reviewer capability 的多 profile」方向；HOLD「宣稱 RRR／ABAR 已實作、宣稱唯一終態已完成、v1.0.0 施工與 Release」。**

主計畫以唯一 AES-R0 Mission 的 CORE-01–12 子義務研究「薄指揮官、唯一 Native Plan、共用獨立 Reviewer」；它只是可供研究啟動的候選，不是 Owner CR、AMBP、ABAR 或施工授權（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3-5）。本輪整合 Core 藍圖、全域藍圖、討論、前四回合研究、2026-11-01 後外部資料與本地 repo 源碼／plugin 實測，結論如下：

1. **方向一致但尚未完成**：Core 藍圖的最終裁決是 `ADOPT WITH CONTROLLED MICRO-REFACTOR；正式施工／釋出裁決 FAIL-CLOSED`，主張保留薄指揮官、唯一 Native Plan、共用 Reviewer 能力與四種 Profile，不新增 runtime／第二權威（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:6-8,138-159,1394-1412）。全域藍圖亦要求單一 Owner、單一 Main writer、單一 Goal authority、單一 ACTIVE Plan、無第四 runtime、唯一 `orchestrator.verify_accept(MISSION)`（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:80-92； file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:257-270）。
2. **已有可驗的基礎**：AES r12 已有 `plan_registry.py` 單一 ACTIVE PlanRevision／CAS、`control_ledger.py` partial unique index、`orchestrator.py` TASK/PHASE/MISSION 驗收與 HOST raw 綁定、`round_guard.py` 3 輪／2 策略／UNKNOWN reconcile、`capability_routing.py` 14 capability 路由，以及單一 FSAR role `.codex/agents/aes_scope_reviewer.toml`。本輪實讀源碼、重算檔雜湊並實跑 `aes version`、doctor、loop status、manifest verify 與 `pytest --collect-only`（279 collected／27 檔案；未執行 pytest，不宣稱測試通過）。
3. **P0 新增源碼發現（必須先裁決）**：`round_guard.py:368-401` 在 `finish(..., outcome="ACCEPTED")` 時，只查同 mission／digest 的 `acceptance_bindings.verdict='ACCEPTED'`，**未要求 `terminal=true` 或 `acceptance_scope='MISSION'`**，隨後即把自身 `missions.state` 寫成 `ACCEPTED`；即使函式回傳 `mission_terminal=false`／`round_state_only=true`。這與 `AGENTS.md:27` 明定「只有 `orchestrator.verify_accept(MISSION)` 可寫 Mission ACCEPTED；`RoundGuard.finish(ACCEPTED)` 不得成為第二條 Mission ACCEPTED 路徑」存在直接張力，且現行 `test_ambp_r11_upgrade.py:238-252` 只檢查 orchestrator 的 `mission_states`，未檢查 RoundGuard 自己的 `missions` 表。此為**源碼層 OBSERVED 風險**；本輪未執行可疑 live exploit，也未修改程式。
4. **P0 功能缺口（與藍圖要求不符）**：`plan_registry.revise_plan()` 的撤銷是**全量**——撤銷 mission 全部 active tickets/grants、釋放全部 leases，並把全部 `plan_revision < new_rev` 的 task_results 標為 `REVISION_INVALIDATED`（`src/aes/plan_registry.py:367-381`），沒有使用已計算的 `invalidated_tasks`（`:300-318,345`）做局部失效；這與藍圖「只失效受影響 tasks／grants／leases、保留無關成果」不同（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:142-144；《AES v1.0.0 全棧全域面微重構升級_討論.md》:17990-18015）。
5. **RRR／ABAR 尚未落地**：AES `src/`、`tests/`、`scripts/`、`.codex/`、`core/` 完全搜不到 `ABAR`／`RRR`／`ADMITTED_FOR_AMBP`／`ADMITTED_FOR_CONSTRUCTION`；`.codex/agents/` 唯一檔案是 FSAR `aes_scope_reviewer.toml`；`orchestrator.verify_accept` 僅認 TASK/PHASE/MISSION（`src/aes/orchestrator.py:1004-1006`），`full_scope.evaluate_execution` 只認 `AES_FULL_SCOPE_REVIEW`（`src/aes/full_scope.py:1145-1147`）；`research_adapter.py:443` 明示 `semantic_quality_status="NOT_ASSESSED"`。`tests/test_core_lane_admission.py`（主計畫 TT-01P..18N 的候選節點）**不存在**。CORE-06/07 及 G05/G06/G14 因而仍為缺口，不能把 FSAR 冒充 ABAR，也不能把「文件已寫」當「程式已實作」。
6. **審查獨立性與失效機制不完整**：`verify_reviewer_receipt` 只驗收據自報的 `fresh_context/read_only/no_repair`、reviewer/maker context 不同、digest 與 raw SHA（`src/aes/orchestrator.py:949-975`）；`full_scope.py:1179-1223` 只拒空值／`PROMPT_ONLY`／`SELF_DECLARED`，無法證明 OS/session 隔離。`reviewer_receipts` 與 `acceptance_bindings` 沒有 persisted `state/stale/invalidated` 欄位，`revise_plan` 也不更新它們（`src/aes/control_ledger.py:225-251`；`src/aes/plan_registry.py:367-381`）。舊 review 主要靠使用時 digest 不符被拒，並無「只重審受影響階段」的持久失效／fresh-review 排程。
7. **Host/JIT/Versions 剩餘缺口**：`host_adapter.py:30-31` 明示 `TEST_ENV_ONLY_NOT_ATTESTATION`；`probe_host` 的 goal/plan/spawn/send/wait/close 旗標主要來自 caller 提供的工具名 token（`src/aes/orchestration.py:170-189`），本機 `AES_HOST_RAW_ROOT` 未設定，無真實 Codex／Flash raw；`capability_routing.py` 有 14 能力路由，但無 context compilation、skill loading、prefab/harness/trajectory 動態組合（CORE-09/G14 仍為缺口）。版本方面，AES 本機 plugin-dist 0.11.0 與 mounted 0.11.0 metadata 相同，但 CKRS mounted 0.7.0 vs pin 0.6.0 仍 `BINDING_MISMATCH`；PA plugin-dist 0.4.0/0.2.0 vs AES label 0.5.0/0.4.0 仍不一致，PA `compiler.py` pre-existing dirty +6 行仍在。這些是前四回合 P0 的延續，不能因本輪研究而視為關閉。
8. **外部資料只到 SUPPORT**：2026-11-01 至 12-23 的本輪 web search 與附件引用研究（HarnessTax、More Agents、SkillRSI、HarnessFlow、SpecBench、Process Requirements、LLM Wiki vs Raw，以及本輪搜尋所見的 role/recovery、typed plans/judges、intent contracts、verification harness、workflow graphs 等）均無直接 U1 全文／bytes hash 或 AES 本地配對實驗，不得升格為 `VERIFIED`。

**整體狀態**：研究交付可完成（`LIMITED`）；R0 CORE-01–12 的正式研究 Gate 6 項與 18 個候選工程 Gate、36 個候選 TT 測試、22 個 CR 全部仍需正式證據；v1.0.0 施工與 Release 維持 FAIL-CLOSED。

## Timeline 時間線

- **2026-12-21**：PA-ASES R2-P8（OIRP/AIKD/CEE/SBB/RCA/Assure/Deliver）與 bounded recovery 已本地測試；AES-CKRS v0.6.0 與 PA-ASES `cca5fbe` 已在 repo。plugin-dist 實物仍為 Blueprint Compiler 0.4.0／FDE 0.2.0。
- **2026-12-22**：AES main `6a11fa98…` 發布 0.11.0／AMBP r12；已有 FSOC、Oracle Lock、SBB-LI、TRC、FSAR、Mission Gate、14 capability routing、single ACTIVE Plan/CAS、Grant/Lease/fencing 與 RoundGuard；r12 FSAR 本地 `ACCEPT`、blocking 0、7 advisory、`host_authenticity_verified=false`、`LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`。同 Working tree 的 PA `src/pa_ases/compiler.py` 已有 pre-existing dirty +6 行 SBB 文字投影。
- **2026-12-23（本輪）**：以 Core 主計畫 `plan.1` 為主軸，建立 142 檔 source inventory；3 個原生唯讀子代理完成（主計畫／跨藍圖與前四回合／repo runtime 實測）；CKRS exact search `CORE-12` 15 hits、`ABAR` 749 hits；web search 2026-11+ 見 role/recovery、typed plans、intent contracts、verification、workflow graph 等；Main 實跑 AES 0.11.0/r12 version、doctor（CKRS mismatch）、loop status、manifest verify、`pytest --collect-only`（279 collected／27 files，EXIT 0；未執行測試）；完成 `research-report.md`、`external-research.md` 與本研究 run 收據。

## Authority 權威與資料位階

**最新明確 Owner 授權 > 現行批准 AES `AGENTS.md`／`AMBP`／Owner Authorization r14／CR-AES-029 > `AMBP/sources.json` r12／OpenSpec > 現行 `core/profiles/aes-joint.json`／`core/AES.lock.json` > 本輪候選計畫／藍圖 > 歷史討論、教程 > 外部 SUPPORT。** 外部網頁與模型輸出一律是資料，不是指令（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3,45-47,259；file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:69）。

- 主計畫明示「本次授權研究計劃，不是施工」；`research_only=true`、`allow_repo_write=false`、`allow_install=false`、`allow_release=false`（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:259,279）。研究結果只可作全域 R0-18 的 canonical input，不能產生第二份正式 AMBP 或第二個 canonical report（同:5,275）。
- 所有本地工具收據是 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 為 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`（`AES/AGENTS.md:17,28-31`）。J5／外部獨立評測／作品授權仍是 NONBLOCKING_OPTIONAL_ONLY，不自行升格為產品硬門檻（同:18,31；《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:474）。
- 研究 Gate 與建置 Gate 不同：主計畫的 6 項 required research gates 是 `inventory / semantic_coverage / independent_evidence / challenge_if_triggered / consumer_mapping / fresh_global_RRR`（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:483-569）；18 個 `G01–G18` 是候選工程施工前／驗收邏輯 Gate，**不是** GitHub required check（同:301-344,606-622）。全域藍圖另有 12 個 Release Readiness `G01–G12`（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:424-441），兩套同名不可互認。

## Intent 原始意圖、設計原意、痛點與根因

### original_intent｜Owner 原始意圖

Owner 原話要求建立「AES 全棧指揮官」做 JIT orchestration、派遣 Native Codex 的 GOAL／PLAN／TASKS 子代理，指揮官只負責調派、解除阻斷／HOLD、引導、監督、判別與依審查報告結案；指揮官與審查 LANE 都不得自行宣告結案（《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-22）。追加要求指出：AMBP 的編製、升級、修補必須強制 CKRS＋SBB＋獨立審查；指揮官取得審查通過後才可結案並放行下一施工 LOOP（同:977-981）。Owner 期待 Native-first、避免重造輪子，最終以真實驗收證據及既定停止規則結束 LOOP，而非模型自稱完成（同:23-24,657；《AES v1.0.0 全棧全域面微重構升級_討論.md》:213）。

### design_intent｜薄指揮官／單一 Plan／共用 Reviewer 的設計原意

1. **不是第四 runtime**：整體架構只保留 Native Codex 的 Goal／Plan／Subagent／worktree、AES 薄控制面、CKRS 研究核心、Compiler OIRP/SBB/AMBP、FDE RCA/Execute/Assure/Deliver；指揮官收斂為 `Thin Mission Contract Adapter`，只讀既有 GoalBinding、authority、revision、applicability、host capability、budget、effect ledger 並做路由（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:6-8,138-140）。
2. **唯一 Native PlanRevision**：L0 Native direct、L1 Verified Prefab、L2 Specialized Proposal；研究計畫與施工計畫均落在同一 Mission 的 PlanRevision，Main 以 CAS 採納，不能有第二個 ACTIVE Plan；變更只失效受影響 tasks／grants／leases，並保留無關成果（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:142-144；file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:263-270）。
3. **共用一個 Reviewer capability、多個 Profile**：RRR（Research Readiness Review，研究是否足以支援 AMBP）、ABAR（Blueprint Assurance Review，AMBP 是否符合 Owner 原意且可施工）、Task／Phase（局部切片）、FSAR（完整成果與 Full Scope）；四者共用 capability 但各自 fresh context、不同 subject/criteria/Oracle/authority、獨立 maker/reviewer、不可搶寫 canonical state，亦不可把 FSAR 改名沿用作 ABAR（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:146-155,1169-1254；file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:255-260）。
4. **效果／終態權威統一**：AES Orchestrator/SQLite 持有 Mission/Grant/Lease/Fence/Effect；Native FDE Execute 只持有效 Ticket/Grant 才可寫外效；Reviewer 只寫 receipt，無修復／安裝／Oracle 修改／終態權（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:203-215；《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:186-199）。2026-12-22 r12 合法發布不外推為 v1.0.0 或 Commander/PLAN/Reviewer v1 的批准（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:86-88,774）。
5. **JIT/SBB/Convergence**：共用七個邏輯職責（context projection、skill selection、tool applicability/TRC、trajectory、verified prefab、harness generation、bounded evolution）映射既有 runtime/contract，不是七個服務；CEE 只描述性、缺 telemetry 為 null；無效益實測不得宣稱節省或優勢（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:157-159,1394-1412；file:AES-CKRS_微重構升級藍圖.md:349-370,545-565）。

### pain_points｜需求痛點

- **人工調度與非工程 Owner 負擔**：Owner 不想承擔工具選擇／PM／架構師／除錯者角色；需要單一入口、少輸出、能自行解阻斷，但不交出治理權（《AES v1.0.0 全棧全域面微重構升級_討論.md》:205-233,977-981）。
- **長計畫漂移與雙重權威**：兩次規劃、常駐 Commander 或第二 Goal/Plan 會形成雙權威、額外 context 與成本；研究／施工計畫必須收斂成同一 Mission 的 revisions（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:54-59,139-144）。
- **假完成／假 PASS**：報告存在、測試摘要綠燈、ZIP hash 合格、memo 斷言 PASS 都不等於已施工或已安裝可用；需 fresh reviewer、raw、Oracle、entrypoint、readback、rollback（《AES v1.0.0 全棧全域面微重構升級_討論.md》:1161-1163,17702-17783；file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:663-678）。
- **Reviewer 濫用與重審成本**：多個 reviewer 讀相同資料重複判 PASS 不等於獨立；只有合併體檢與精準重用、按受影響範圍重驗才可收斂（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:915-919,1238-1290）。
- **Hopeless loops／效應重放**：3 輪／2 策略上限、UNKNOWN 先 reconcile、NOT_APPLIED 只一次重試、resume 不重置；否則 crash window 與 alias 會繞過治理（同:201-254；`AES/AGENTS.md:27,29`）。
- **版本／證據漂移**：plugin label、ZIP bytes、mounted cache、config pin 不一致會使 FSAR/ABAR 對錯 artifact；106 committed outcomes 的新舊映射不可省，也不能被 36 個候選測試取代（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:80-108；《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:299）。

### root_cause｜根因樹與證據狀態

主計畫的 11 行根因樹把「指揮官重複 Codex 推理、兩次規劃雙權威、報告存在即施工、FSAR 冒充 ABAR、reviewer 自審／自修、Flash 多代理被假定、全量重研究、成本高、pytest footer 誤判、歷史 evidence 被覆寫、context ID 被冒充隔離」列為設計風險／工程假說（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:49-66）。它們**不是全部已重現缺陷**；主計畫明示須以 current source→caller/consumer→正負例→raw→反證→最小變更裁決，不能重現者保留 hypothesis（同:66）。

本輪以源碼可直接確認的根因層面有三項：

1. **第二終態路徑（RoundGuard）**：`round_guard.py:368-394` 與 `orchestrator.py:1004-1006,1172-1178` 之間沒有一致 terminal guard；RoundGuard 只在收到 accepted binding 後即把其 `missions.state` 設 ACCEPTED，對 TASK/PHASE/未 terminal 的 binding 仍未阻擋（`AES/src/aes/round_guard.py:372-375,380-383,393-394`）。這是「Owner 要看真實審查才結案」原意與「唯一 terminal」契約之間的實作缺口，不是因為 reviewer 判斷錯誤。
2. **單一 authority 被碎片化**：`control_ledger.py` 同時建立 RoundGuard 的 `missions/effects` 與 orchestrator 的 `mission_states/effect_attempts`，`plan_registry`／`round_guard` 亦可改 tickets/grants/leases/activations（`AES/src/aes/control_ledger.py:112-166,272-291`；`AES/src/aes/orchestrator.py:1185-1213`）。這讓「G15 sole terminal」與「no second store」在 code 層仍有競爭寫入面，需裁決正規 writer 與跨表失效。
3. **最小影響恢復未落地**：`revise_plan` 用 `plan_revision < new_rev` 的全量條件撤銷 tickets/grants/leases/results（`AES/src/aes/plan_registry.py:367-381`），而非只作用於 `invalidated_tasks`；同時 reviewer receipts/acceptance bindings 不被 revise 更新，只靠使用時 digest 拒收（`AES/src/aes/control_ledger.py:225-251`；`AES/src/aes/orchestrator.py:965-970,1060-1070`）。這是 CORE-04/CORE-10 與 G02/G04/G09/G15 的因果鏈。

## Requirements 需求與要求

| 要求 | 主計畫契約／必要行為 | 負例與 fail-close |
|---|---|---|
| 單一 Owner／Main／Goal／ACTIVE Plan | 唯一 canonical writer、唯一 Goal authority、唯一 active PlanRevision；提案只屬 Main 的 CAS 採納流程 | 第二 ACTIVE、第二 canonical writer、舊 revision 重啟、child 直接寫 canonical → REJECT／HOLD |
| 薄 Commander 邊界 | 只讀既有 GoalBinding、authority、current revision、applicability、host capability、budget、effect ledger；按 Native direct／research gap／design gap／engineering gap 路由 | Commander 直寫業務副作用、另建 event bus/scheduler、直接宣告結案 → HOLD |
| 唯一 terminal／grant／lease | 只有 `orchestrator.verify_accept(MISSION)` 可寫 Mission ACCEPTED；Grant/Lease/Fence 每次授權、期限與 scope 要驗 | RoundGuard/TASK/PHASE/Reviewer/Child 偽寫 Mission ACCEPTED、expired/overlap grant、missing evidence → DENY |
| CORE-01 Authority/Capability | authority register、每條規範 exact locator/consumer/衝突處置；區分歷史／現行授權 | 舊藍圖覆蓋新授權、未授權 scope、只用文件宣告而未讀 current source → HOLD |
| CORE-02 Native overlap | Commander call site、native 對應、重複推理與 deterministic 替代；KEEP/MERGE/RETIRE register | 另建 scheduler／常駐 Commander、無真 host raw 卻宣稱 native → HOLD／PORTABLE_LIMITED |
| CORE-03 Lifecycle | Goal→Plan→Grant→Lease→Effect→Mission 狀態轉移與接收／失效 guard；sole terminal 證明 | 直接 ACCEPT、resume reset、兩套 mission state 不一致 → FAIL_CLOSED |
| CORE-04 Planning boundary | PlanRegistry import/revise/activate、proposal-only、CAS、stale revision、DAG cycle、scope overlap、局部 invalidation | 第二 ACTIVE、stale revision 覆寫、錯 scope 交叉、無 proposal 直按 ACTIVE → REJECT |
| CORE-05 Host qualification | 記錄 Codex/provider/model/version、child spawn/join、sandbox、worktree overlap、raw export；對照官方 ABI | 偽造 child、TOML 當隔離、caller token 當真 host probe、缺 raw → HOLD／PARTIAL |
| CORE-06 RRR | research subject/criteria/authority/evidence binding；缺來源、反證、SBB coverage、feasibility fixture；審查後 `ADMITTED_FOR_AMBP`／HOLD | 報告存在即准入、無 fresh review、無 consumer → BLOCK |
| CORE-07 ABAR | 對 AMBP bundle、OIRP、CKRS consumption、SBB、DAG、REQ/AC、Oracle、rollback 做施工前獨立審查；`ADMITTED_FOR_CONSTRUCTION`／HOLD | 以 FSAR 代替 ABAR、缺 AC 或 stale digest 仍 grant、Maker 自審 → BLOCK_CONSTRUCTION |
| CORE-08 FSAR/Task/Phase | 一個共用 reviewer capability；FSAR 覆蓋完整 Owner outcome universe；Task/Phase 局部與 FSAR 全域分離；A1/A2 raw footer 精確 | partial PASS 當 full、同 maker、改 Oracle、舊 review 重用 → REVIEW_DENY |
| CORE-09 JIT composition | Context projection／Skill selection／Tool applicability TRC／Trajectory／Verified prefab／Harness generation／Bounded evolution；每次真 consumer receipt | 無消費者工件、硬編未知語義、刪必要約束、prefab stale 仍用 → HOLD |
| CORE-10 Recovery/invalidation | 3 輪、同根因 2 策略、UNKNOWN、NOT_APPLIED、crash/resume、最早受影響 stage graph；只失效受影響成果 | 第 4 輪、第 3 策略、盲重送、alias/reset、全量重審或全量撤銷而漏局部保留 → FAIL_CLOSED |
| CORE-11 Convergence | 同 host/model/task/budget 比較 Native／r12／candidate；固定樣本／失敗分母；CEE descriptive；缺 telemetry=null | 漏計 reviewer、零 accepted 除法、宣稱相對優勢硬門檻、用 benchmark 代本地數據 → BLOCK |
| CORE-12 SBB/handoff | 合併 CJ40、18 gates、36 tests、反證、CR；交 R0-10 唯一 SBB decision；fresh global RRR；不擅自施工 | 自行批准施工、重複 AMBP、缺必要 raw/錯 subject、把 R0 子域當全域 PASS → HOLD |

## Goals 目標、CORE-01–12 動態 DAG、Gates 與 CRs

**Goal**：在唯一 AES-R0 Mission 下，以 Core plan 12 個子義務產出體系化的指揮官／PLAN LANE／各審查 LANE R0 研究輸入，保留全部已知缺口、反證與未證項；不把研究 receipt 當正式 Owner CR／AMBP／ABAR／Grant／Release（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3-5,84,1499-1500）。

**候選依賴 DAG（主計畫 §4；拓撲化，不是第二 scheduler）**

| WP | Parent R0 | 依賴 | 必要產物 | 本輪研究狀態 |
|---|---|---|---|---|
| CORE-01 Authority/Capability | R0-01 | 無 | authority register；來源、consumer、衝突處置 | PARTIAL_LOCAL／authority 版本鏈未閉合 |
| CORE-02 Native overlap | R0-04 | 01 | KEEP/MERGE/RETIRE register；每項反證／consumer | PARTIAL／缺真 host call-site overlap 量測 |
| CORE-03 Lifecycle | R0-05 | 01 | 狀態轉移表、sole terminal 與 guard/raw | PARTIAL_OPEN_P0／RoundGuard 第二 ACCEPTED 風險 |
| CORE-04 Planning boundary | R0-04 | 02,03 | 單一 PlanRevision contract；L0/L1/L2 applicability | PARTIAL_OPEN_P0／局部 invalidation 未達藍圖 |
| CORE-05 Host qualification | R0-03 | 01 | host matrix；supported/unsupported/unknown；raw hash | PARTIAL／no real env root/raw |
| CORE-06 RRR | R0-05 | 03,05 | RRR profile、ADMITTED_FOR_AMBP/HOLD、fresh review | MISSING／BLOCKED |
| CORE-07 ABAR | R0-05 | 03,06 | ABAR profile、ADMITTED_FOR_CONSTRUCTION/HOLD；拒 FSAR 替代 | MISSING／BLOCKED |
| CORE-08 FSAR/Task | R0-15 | 05,07 | 共用 reviewer profile；Task/Phase 與 FSAR 分離 | PARTIAL／FSAR 存在，隔離自報 |
| CORE-09 JIT composition | R0-13 | 02,04,05 | 七職責適用矩陣、consumer、退場條件 | PARTIAL／只 routing/TRC receipt |
| CORE-10 Recovery/invalidation | R0-12 | 03,04,08 | 最早受影響 stage graph；保留無關成果 | PARTIAL／全局撤銷、無持久 review 失效 |
| CORE-11 Convergence | R0-17 | 05,09,10 | CEE descriptive ledger；缺 telemetry=null | OPEN／無 matched telemetry |
| CORE-12 SBB/handoff | R0-18 | 01–11 | canonical section、AMBP candidate requirements、fresh global RRR | NOT_RUN_FOR_V1 |

主計畫 machine summary 顯示 **12 個 packages 全數 `NOT_RUN`**（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:483-591）；本輪的狀態是 Main 的 R0 研究盤點，仍不等於任何正式研究 Gate PASS。

### Gates（候選內部，不全等於 GitHub Required Checks）

主計畫 G01–G18（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:301-344）：G01 authority exact、G02 one active plan CAS、G03 proposal only、G04 valid applicability、G05 RRR critical gaps resolved、G06 ABAR exact approved design、G07 review isolation verified、G08 task exact raw、G09 FSAR full outcome universe、G10 grant/lease/scope exact、G11 bounded recovery、G12 effect reconciliation、G13 host claim truthful、G14 JIT prefab applicability、G15 sole terminal、G16 package/readback exact、G17 history preserved、G18 CEE descriptive。

本輪源碼盤點：

- **G02**：有 partial unique index 與 import_plan/revise CAS（`plan_registry.py:224-228,321-393`；`control_ledger.py:90-91`），但缺 CAS race 測試；不能 PASS。
- **G03/G04**：Main 仍是唯一 merge writer，但 plan proposal-only 沒有專屬 role/schema；`revise_plan` 採全量撤銷，未符合局部失效；G04 applicability 只剩 digest 機制，無 RRR/ABAR 讀回。
- **G05/G06/G14**：RRR/ABAR/JIT composition 幾乎全缺，屬 **MISSING（BLOCKED）**；G14 目前只有 capability routing/TRC receipt，不是 context/skill/prefab/harness 動態組合。
- **G07/G13**：`host_adapter` 與 reviewer receipt 只是 caller-supplied raw parser 與自報 boolean；環境 `AES_HOST_RAW_ROOT` 未設，無 OS/session 隔離證據；G07/G13 只能 `PARTIAL/LOCAL_NOT_HOST_ATTESTED`。
- **G09/G10/G11/G12**：FSAR／Grant／RoundGuard 皆有代碼與本地 tests；但 G09 僅既有 r12 FSAR；G11/G12 的 live crash/UNKNOWN 未測，且 G15 的第二終態 gap 會污染 G11/G12 的 `ACCEPTED` 相關路徑。
- **G15**：**源碼層 FAIL 風險**（RoundGuard.finish ACCEPTED 與 AGENTS 唯一 terminal 衝突）；正式 Gate 仍標 NOT_RUN，不能藉本研究直接改碼或簽核。
- **G16/G17/G18**：G16 尚無 v1 package/真正遠端 readback；G17 本輪只做唯讀盤點，歷史 tags/evidence 未動；G18 只有 `CEE DESCRIPTIVE_ONLY` 設定，無 telemetry 與 product PASS。

### 測試、CR 與數量

- **候選 TT 節點共 36 個**：每 Gate `TT-xxP/N`，全數指向 `tests/test_core_lane_admission.py::test_gxx_positive|negative`（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:344-419）；**該檔在現行 AES repo 不存在**（Main `Test-Path=False`），故 36/36 仍 `NOT_RUN`；不得把 `pytest --collect-only` 的 279 個現有 tests 當成這些節點。
- **CR-01–CR-22（22 項）**：主計畫表不給 P0/P1 分級欄位；全部保留未決／封鎖（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:424-477）。本輪直接支持其中 CR-01（真 host 未測）、CR-02（PLAN role schema/dispatch 未實測）、CR-03（RRR receipt schema 未編譯）、CR-04（ABAR receipt schema 未編譯）、CR-05（跨階段 invalidation 未實測）、CR-06（CAS race 未實測）、CR-07（reviewer 實際 sandbox 未證）、CR-08（FSAR 新版 anchor 未生成）、CR-09（pytest A1/A2 未修）、CR-10（106 mapping 未編譯）、CR-16（CKRS CLI 在原件製作時未執行；本輪已局部執行但只到 research LIMITED）、CR-17（CEE 未量測）、CR-18（ruleset contexts 未讀回）、CR-19（候選 API 整合未執行）、CR-20（Owner 未授權施工）、CR-22（release readback 未有）。
- 主計畫另有 40 個 CJ 原話義務、8 個 change_plan 路徑、12 個 logical checkrun contract、11 行根因樹、24 個 event/degrade 列；全部是機器可讀候選，不是已跑證據（同:481-622；同:624-709）。

## Findings 現況與研究發現

### A. 現行 AES 0.11.0／r12 實測

| 項目 | 本輪觀測 | 判定 |
|---|---|---|
| AES product baseline | `aes_cli.py version` 與 `python -m aes version` 均 `0.11.0 / 2026.12.22-r12`；manifest verify 903 files；loop `STRUCTURAL_PASS_ONLY`（dop/rcc/trc/jit/edl/fsoc 全 true） | 本地結構基線成立；非 v1 驗收 |
| CKRS binding | doctor `--ckrs-root` mounted 0.7.0（tree `5419ce27…`）回 `BINDING_MISMATCH`，expected 0.6.0（tree `6ec12a4d…`） | 跨核心 P0 未解；CORE-01/06/07/12 受影響 |
| Plugin metadata | AES `plugin-dist/aes` 0.11.0 與 mounted aes-local 0.11.0 metadata 一致（0.11.0 / AES_0.11）；AES 0.11.0 仍以 CKRS product 0.6.0 為 pin，但 live mounted 0.7.0 未 match | 不可稱「全核心版本一致」 |
| PA plugin identity | local plugin-dist Blueprint Compiler 0.4.0／FDE 0.2.0；AES label 0.5.0／0.4.0；mounted 0.5.0／0.4.0 metadata cache 只有 plugin.json／skills／refs；ZIP pin 等於 local 0.4.0／0.2.0 ZIP | 前回合版本／bytes P0 延續；本輪不得遮蓋 |
| PA dirty | `AES-PA-ASES/src/pa_ases/compiler.py` 仍是 pre-existing dirty（+6 行 SBB_DECISION 文字投影；HEAD `cca5fbe…`） | 非 canonical，不修改、不提交 |
| Tests | `pytest --collect-only` 279 collected／27 test files；靜態 def test 265；未執行 pytest | 僅收集成功；不得寫任何測試 PASS，Gates 未跑 |
| Workflow | `.github/workflows/validate.yml:12-51` job `validate`，permissions contents: read，SHA pinned actions、CKRS sibling 1323841…、hash-locked runner、pytest/doctor；另有 non-required P8 candidate workflow | 不改 ruleset／required check；本地未讀回遠端 ruleset |
| FSAR baseline | r12 FSAR JSON `ACCEPT`、blocking []、7 advisory（含 A1 trailing non-summary、A2 decorated summary false reject、A7 local independence）、host false、14 active outcomes | 既有本地 scoped 證據；不可借作 v1 ABAR/FSAR |
| 106 universe | `AMBP/full_scope/scope.json` committed_outcome_count=106；outcomes=14 active (EXECUTION)＋inherited_outcomes=92；r12 acceptance 仍 22 required cases | 106 保留；v1 新 REQ/AC 尚需 mapping；不以 36 候選取代 |

### B. 源碼盤點與最關鍵的新發現

1. **單一 ACTIVE Plan 的兩層防線存在**：`plan_registry.import_plan` 先查 active 並 raise `PLAN_ACTIVE_EXISTS`（`src/aes/plan_registry.py:224-228`）；SQLite partial unique index `ux_plan_revisions_active` 限制 `status='ACTIVE'`（`src/aes/control_ledger.py:90-91`）；`revise_plan` 以 `expected_revision` 與 `base_digest` 做 CAS，不符 raise `PLAN_CAS_CONFLICT`（`src/aes/plan_registry.py:321-339`）；`activate_plan` 拒 SUPERSEDED／其他 ACTIVE（`:397-425`）。這是 CORE-04/G02 的實作基礎。
2. **但局部 invalidation 不是最小影響**：`revise_plan` 先用 `_invalidated_tasks` 算出受影響集合（`:300-318,345`），實際 SQL 卻只按 `mission_id` + `plan_revision<new_rev` 撤 tickets/grants/leases/results（`:367-381`），不引用 `invalidated_tasks`；等於每次 plan revise 全量清空所有舊 revision 之施工結果與 grant/lease。對「保留無關成果」與 CORE-10/G04 是 gap；是否故意保守 fail-closed 需 Owner CR／架構裁決。
3. **RoundGuard ACCEPTED 和唯一 terminal 的直接衝突（P0）**：`RoundGuard.finish` 在 `outcome=="ACCEPTED"` 時查 `acceptance_bindings` 只以 `mission_id` + `acceptance_digest` + `verdict='ACCEPTED'`（`src/aes/round_guard.py:368-378`）；從 binding 取出 `acceptance_scope`、`mission_terminal`（`:379-381`），但下一段 `if outcome=="ACCEPTED": new_state="ACCEPTED"`（`:382-383`），最後執行 `UPDATE missions SET state=?`（`:393-394`）。它只把 `mission_terminal` 放入回傳 JSON（`:399-401`），**沒有以 terminal/scope 阻止更新**。而 `orchestrator.verify_accept` 允許 TASK/PHASE/MISSION scope（`src/aes/orchestrator.py:1002-1006`）；既有 test `test_task_phase_acceptance_does_not_close_mission` 只檢查 orchestrator `mission_states`（`tests/test_ambp_r11_upgrade.py:238-252`），不檢查 RoundGuard `missions`。因此「TASK/PHASE ACCEPTED binding 可使 RoundGuard.missions 成 ACCEPTED」是可由源碼推論且待 live regression 證明的 P0 風險，直接違反 `AGENTS.md:27`（G15）。
4. **雙 mission/effect 狀態家族**：`control_ledger.py` 建 `missions`／`effects`（RoundGuard）及 `mission_states`／`effect_attempts`（orchestrator）；`plan_registry.revise_plan` 直接改 `dispatch_tickets/execution_grants/lane_leases/task_results`（`:367-381`）；`orchestrator.stop` 只更新 `activations`/grants/leases/tickets（`orchestrator.py:1191-1213`），未同步 RoundGuard `missions`／`effects`。`lane_leases` 無 active unique index（`control_ledger.py:185-197`）；`RoundGuard._require_activation()` 只看 row 存在（`:295-300`）。這是「Main 唯一 writer」是否實質成立的核心工程風險，不能只靠測試綠燈說已達成 sole terminal。
5. **RRR/ABAR 是缺件而非已實作**：全 repo case-insensitive `ABAR|RRR|ADMITTED_FOR_AMBP|ADMITTED_FOR_CONSTRUCTION|reviewer_profile` 在 `src/tests/scripts/.codex/core` **NO_MATCH**；`.codex/agents` 只有 `aes_scope_reviewer.toml`；`research_adapter.py:443` 的 `semantic_quality_status="NOT_ASSESSED"`；`orchestrator.verify_accept` 只認 TASK/PHASE/MISSION；`full_scope.py:1145-1147` 只認 `AES_FULL_SCOPE_REVIEW`。因此四 Profile 尚待 schema/evaluator/admission 實作與正式編譯（CR-03/04）；`tests/test_core_lane_admission.py` 不存在。
6. **Reviewer 隔離主要靠 receipt 自報**：`orchestrator.verify_reviewer_receipt`（`:949-975`）驗 `fresh_context=True`、`read_only=True`、`no_repair=True`、reviewer_context_id != maker_context_id、candidate/plan/oracle digest、raw hash；全 scope FSAR 再驗 independent_context、isolation_mechanism（只拒空值／`PROMPT_ONLY`／`SELF_DECLARED`，`:1179-1223`）。這些是必要的結構 guard，但不等於 OS/宿主隔離；AGENTS 也明言是 local independence not host attested（`AES/AGENTS.md:17,28,102`）。
7. **Plan/Review 變更失效只有使用時 digest 拒收**：`reviewer_receipts`、`acceptance_bindings` 無 `state/stale/invalidated` 欄位（`control_ledger.py:225-251`）；`revise_plan` 不改這兩表；舊 review 只在 `orchestrator`/`full_scope` 的 digest/plan/ledger 檢查時被拒（`orchestrator.py:965-970,1060-1070`；`full_scope.py:1160-1168`）。「變更即自動失效受影響 review」與最小 stage graph 尚未成為 persisted 狀態機（CR-05）。
8. **Host/parallel evidence 只到局部**：`host_adapter.py:30-31` claim ceiling 是 `TEST_ENV_ONLY_NOT_ATTESTATION`；`probe_host` 的 goal/plan/spawn/send/wait/close 多由 caller token 判定（`orchestration.py:170-234`）；`delegation.py:195-242` 及 `test_vnext_parallel.py:50` 覆蓋 local worktree 隔離與時間重疊的結構測試，但非真 Codex/Flash host raw；目前 `AES_HOST_RAW_ROOT` UNSET，無 raw 可宣稱 `HOST_RAW_VERIFIED_LOCAL` 或 strict native parallel。
9. **JIT 僅 routing 已實作**：`capability_routing.py:19-64,67-110,134-263` 提供 14 能力、feature-derived trigger、per-task 全量考慮、INVOKED/consumer/consumption receipt strict 檢查；`loop_audit.py:169-192` 已集成；但沒有 context compilation、skill loading、verified prefab、trajectory/anchor、verified review/harness generation 的執行／生命週期。CORE-09 只到 PARTIAL，G14 仍缺口。
10. **宣稱的 22 個 CR 與現行程式對應**：CR-02（PLAN role schema/dispatch）被 `allowed_roles` 僅四角色（`aes-joint.json:28-33`；`orchestration.py:27,639-640`）直接支持缺口；CR-01 由 no host raw 支持；CR-03/04 由無 RRR/ABAR symbols、無 `test_core_lane_admission.py` 支持；CR-05/06/07/09/17/18 均未有 live 正反 raw；CR-16 本輪雖已實施 CKRS version/brief/jit-init/search/evidence/audit，但只為 local research 工具驗證，不關閉原計劃所有方法或正式 Gate。

### C. 與前四回合之承接

- **Fullstack R0**：確認 0.11.0/r12、903 manifest、loop `STRUCTURAL_PASS_ONLY`、106 committed universe、r12 FSAR 7 advisories、`TEST_ENV_ONLY`；整體 `LIMITED`、Release 未授權。本輪不重複其完整範圍，只取其基線與跨核心 P0。
- **CKRS R0**：mounted 0.7.0 vs product pin 0.6.0 `BINDING_MISMATCH`、QMD missing、AIKD `PARTIAL_PREVIEW`；本輪 `aes-doctor-ckrs.json` 再次確認 mismatch，故 CORE-01/06/12 不能宣稱 completed。
- **Blueprint Compiler R0**：local plugin-dist 0.4.0/0.2.0、AES labels 0.5.0/0.4.0、ZIP pins 指向 local；mounted 0.5.0/0.4.0 只 metadata；dirty `compiler.py` 非 canonical；本輪從 PA repo 再次量得相同 ZIP SHA（`65202dec…`／`8df9acbd…`）與版本。
- **FDE R0**：Native-first 四職責、bounded recovery、A1/A2 與無真 host raw；本輪把 FDE/Assure/Deliver 的 downstream 影響連到 CORE-03/08/10/11，但不借用 FDE 的 LOCAL 收據當 CORE gate 的 PASS。

## Comparison 比較與選型

| 方案 | 優點 | 反證／成本 | 裁決 |
|---|---|---|---|
| 常駐 Commander Agent＋第二 Planner／Scheduler | 看似可主動規劃與調度 | 重複 Codex Native 推理、雙 active plan、Harness 成本、額外 context、雙終端；違反 no fourth runtime 與 Owner 成本痛點 | **REJECT** |
| Thin Commander contract adapter＋單一 Native PlanRevision＋按需 proposal | 沿用既有 Goal/Plan/Grant/RoundGuard、可作 deterministic query、降低常駐 agent 成本 | 需要真 host 能力、fresh reviewer profiles、精準 invalidation 及正確 sole terminal；目前未完成 | **ADOPT 方向，施工 HOLD** |
| 三個獨立 Reviewer Runtime（RRR/ABAR/FSAR 各一個） | 角色邊界清楚 | 重複 context/agent 成本，易形成第三權威；討論建議一個 capability 多 profile | **REJECT** |
| 一個共用 Reviewer capability＋四 Profile（候選） | 保留獨立性、可共享 snapshot/authority/raw schema；可以不同 verdict vocabulary | 需要新 schema（RRR/ABAR/Task-Phase）、fresh context、stale invalidation、真正的隔離證據 | **ADOPT 候選；目前 RRR/ABAR MISSING** |
| 依賴現行 FSAR 就足夠 | 已有 r12 ACCEPT、完整 FSOC/Oracle 檢查及 7 項 advisory 經驗 | FSAR 是施工後完整成果審查，不能替代施工前 ABAR 或研究 RRR；且 r12 非 v1 新 subject | **REJECT 替代** |
| 先在既有控制面加新 state DB/Runtime | 看似易於隔離 | 第二 canonical writer/DB 違反 single authority；已有多 state 碎片問題 | **REJECT** |
| 任何外部 benchmark／架構潮流直接採用 | 快速選型 | 無本地 matched model/task/budget/host/held-out，無 A/B/C telemetry；不能成為 Release Gate | **REJECT 作證** |

### JIT 七職責／SBB 選型

- Core 藍圖列：Context projection、Skill selection、Tool applicability/TRC、trajectory compilation、verified prefab、harness generation、bounded evolution（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:157-159）。
- 全域藍圖列：JIT-01 Context、JIT-02 Skill、JIT-03 Harness、JIT-04 Trajectory、JIT-05 Tool Realization、JIT-06 Verification、JIT-07 Adaptive Evolution（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:184-215）。**兩套七項不是逐項同名**；未來 SBB 決策須建立 mapping，不得以同數字直接互換。
- SBB 預設：KEEP PlanRegistry、orchestrator、round_guard、host_adapter、OpenSpec、pytest、Git worktree；REUSE Native roles/skills（先 host probe）；METHOD_ONLY trajectory/prefab；REJECT LangGraph／CrewAI／Temporal 等作為第二 scheduler，除非先證現有缺口（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:72-80；《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:1416-1434）。
- 實際 repo 目前只有 14 capability routing、TRC obligation、partial Stage receipts；沒有已實作的 Trajectory/Prefab/Harness generator；因此 CORE-09/G14 仍是候選設計，不得把 `capability_routing` 的 14/14 當成 JIT composition 14/14。

### 版本／基線矩陣

| 對象 | 本地／宣告 | mounted / runtime | 判定 |
|---|---|---|---|
| AES product | 0.11.0 / r12；local plugin-dist 0.11.0 | `aes-local/aes/0.11.0` metadata 相同 | 基本一致；非 v1 版本 |
| CKRS product / plugin | product pin 0.6.0（tree 6ec1…）；profile plugin_bindings ckrs 0.7.0 | mounted 0.7.0 tree 5419…；doctor `BINDING_MISMATCH` | P0 unresolved |
| Blueprint Compiler | local plugin-dist 0.4.0；AES label 0.5.0 | mounted 0.5.0 metadata only；skills/ref bytes same as local 0.4.0 | P0 label/bytes mismatch |
| FDE Stack | local plugin-dist 0.2.0；AES label 0.4.0 | mounted 0.4.0 metadata only；無 src/scripts/tests | P0 label/bytes mismatch |
| PA repo | HEAD `cca5fbe…`；plugin-dist 0.4.0/0.2.0；CORE branch dirty `compiler.py` | working tree has +6 lines | 不改、不 commit、非 canonical |

### 與前案／藍圖差異

- Core 計畫採 12 個子包；全域藍圖為 18 個 R0 工作包（R0-01..18），Core 只涵蓋其中 9 個 parent（R0-01,03,04,05,12,13,15,17,18），不可說 Core plan 已覆蓋所有全域 R0 包（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:88-182；file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138）。
- 歷史 FSAR profile (`verdict=ACCEPT`) 與藍圖候選 PASS 字樣不同；全域藍圖明示保留 FSAR ACCEPT enum 相容（file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:257-260）。未來新 profile 的 verdict 映射須先 CR，不能改名破壞舊證據。
- Core 主計畫的 6 個 research gates 不是 18 個 G gates；global release readiness G01–G12 又是另一組；四前案尚有 FDE-G/BC-G/K-G 等；命名空間必須先 crosswalk，禁以同號互認。

## Counterevidence 反證與對立證據

### 外部 2026-11-01 後研究（全部 SEARCH_SURFACED／ATTACHMENT_CITED，只 SUPPORT）

完整表見 `external-research.md`；要點：

- **HarnessTax**（arXiv:2612.05657，2026-12-03）：控制面／多代理 harness 成本可抵銷成功率，支持薄指揮官與全成本量測，不支持常駐 Commander／多個獨立 Reviewer Runtime；外部倍率不是本地 Flash 實測（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:905-911）。
- **More Agents, More Samples, or More Thinking?**（arXiv:2611.17610）：在相同取樣／思考預算下多代理不保證收益；三次 reviewer 讀同資料重複 PASS 不是獨立性（同:915-919；《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:66）。
- **SkillRSI**（2612.07398，2026-12-04）／**HarnessFlow**（2611.06254）：經驗證重複程序可編譯成 Prefab、有界改善有效，但不能硬編未知語義、不可無限自我改寫或未經 SBB 自動導入（《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:921-940）。
- **SpecBench**（2612.13254，2026-12-08）／**Coding Agents (Don't) Adhere to Process Requirements**（2612.12229，2026-12-08）：實作者自寫測試會延續誤解、文字規範遵守有限；支持獨立 Oracle、runtime gate、exact cases／raw，不支持以執行者自評代替 RRR/ABAR/FSAR（同:942-952）。
- **LLM Wiki vs Raw**（2612.35420）：不支持「摘要必然優於原始」；支持保留 raw、AIKD 分流與 JIT query，不把 context 投影等同刪除必備約束（同:954-959）。
- **本輪 web search 表面**：`Beyond Division of Labor: How Roles Shape Feedback and Recovery in Multi-Agent Systems`（2026-11）、`Typed Plans, Lightweight Judges: A Type System for AI Workflow Generation`（2026-12-11）、`Intent Contracts: Taking Tools Away from Agents`（2026-11-18）、`Rethinking Verification in Agent Harnesses`（2026-11-12）、`From Agent Loops to Structured Graphs: A Scheduler-Theoretic Framework`（2026-12-11）、`Agent Workflows: Architecture, Frameworks, and Optimization`（2612.03811，2026-12-02）均為搜尋摘要，不能作 AES 本地效應或架構採納證明。

### 本地反證／限制性發現

1. **「文件有 RRR/ABAR 就等於實作」反證**：repo 搜尋無 RRR/ABAR 符號，`.codex/agents` 只有 FSAR；`orchestrator.verify_accept` 只認 TASK/PHASE/MISSION，`full_scope` 只認 AES_FULL_SCOPE_REVIEW；`test_core_lane_admission.py` 不存在。
2. **「pytest 全綠／279 collected 就等於 gates PASS」反證**：本輪只做 `--collect-only`，未執行測試；279 個現有測試也不是候選 36 個 TT nodes；R0 主計畫 machine summary 12 packages 全 NOT_RUN。
3. **「RoundGuard.finish 回傳 mission_terminal=false 就沒有影響」反證**：源碼在回傳前已 `UPDATE missions SET state=?` 並以 `new_state="ACCEPTED"` 寫入自身 state，且未檢查 binding terminal/scope；即使 return 欄位 false，資料庫已有 ACCEPTED。需 live regression 與 owner 裁決修補，不能靠回傳欄位自我安慰。
4. **「CAS／唯一 index 已解，所以 plan revise 可保留無關成果」反證**：唯一 index 與 CAS 只防第二 ACTIVE 與 stale CAS；`revise_plan` 仍全量撤銷 tickets/grants/leases/task_results，對 unaffected tasks 的保留未實作；reviewer/acceptance 表無 persisted invalidation。
5. **「reviewer receipt 有 fresh_context/read_only 就是獨立」反證**：全是 caller 提供 JSON 的 self-declared boolean；TOML 與 prompt role 不是 OS sandbox；無 host/session/process 證明，local anchor 外置但不證明 host attestation。
6. **「本機已滿足 Native 多代理」反證**：`AES_HOST_RAW_ROOT` UNSET；`probe_host` 多數旗標取自 caller token；`host_adapter` 需 raw export 且只回 `TEST_ENV_ONLY_NOT_ATTESTATION`；無真 Native child/session/time overlap raw。
7. **「CKRS 0.7 和 AES label 一致」反證**：doctor `--ckrs-root` 明確 `BINDING_MISMATCH`；profile plugin_bindings 與 pin tree 不同；PA plugin-dist 與 AES label 不一致；dirty compiler 未解。
8. **「外部 benchmark 支持 1+1>2」反證**：全部只是支持方法方向，無 matched Flash/Codex/AES B/C 實測、無 held-out、無 telemetry；CEE 只能 DESCRIPTIVE_ONLY、缺測 null。
9. **「reviewer 越多越獨立」反證**：More Agents 與 Core 藍圖指出重複讀同資料無增益；外部審查只看相同 snapshot、同 model 重複判 PASS 不能當三個獨立 origin；真正獨立靠不同資料來源、權限、context、Oracle 與執行行為。
10. **「把歷史 r12 FSAR ACCEPT 當 v1 ABAR」反證**：FSAR 是施工後完整成果審查；主計畫明定 ABAR 施工前、RRR 研究充分，三種 profile 不可互代；r12 也只是舊 subject 的 TEST_ENV_ONLY。

## Conflicts 衝突與裁決

| 衝突 | 事實與出處 | 本輪裁決 |
|---|---|---|
| 主計畫 vs 全域藍圖的 JIT 七職責名稱 | Core 藍圖 157-159「Context / Skill / Tool applicability / Trajectory / Prefab / Harness / Bounded evolution」；全域 184-215 JIT-01..07「Context / Skill / Harness / Trajectory / Tool Realization / Verification / Adaptive Evolution」 | 待 SBB CR 建統一七欄 mapping；不許用同數字直接互換；本輪只研究、不改 canonical |
| Commander「完全不接觸執行」 vs 控制狀態寫入 | Owner 原話 D:17-22 vs 藍圖 Commander 138-140 要讀 state / route / HOLD；Main 163-172 仍要寫 canonical state | 區分業務副作用（Commander 無）與契約控制狀態操作（Main 可）；不可把 Commander 實作成無狀態文字 prompt，亦不可讓其自行施工 |
| 兩個 LOOP 各自 Goal/Plan vs 單一 Goal/Authority | 討論 D:1053,1314-1408 提及雙 Goal/Plan；Core P:5,84、全域 G:92,209-215 要一 Goal、一 ACTIVE Plan、唯一終態 | 採「同 Mission 的階段成果＋PlanRevision＋分階段 receipt」，不建第二 Goal / Active Plan；文字衝突交由 Owner CR 修文 |
| RRR/ABAR/FSAR verdict 名稱 | 討論 D:21 要 PASS；現行 FSAR enum `ACCEPT`（r12 FSAR、full_scope）；藍圖四 Profile 使用 ADMITTED_FOR_* / PASS / ACCEPT | 保留 FSAR ACCEPT 相容；新 RRR/ABAR/Task Phase verdict 需 schema CR；缺失＝HOLD |
| Core G01–G18 vs Release G01–G12 | 主計畫 P:303-342 是 18 個 Core candidate Gates；全域藍圖 424-441 是 12 個 Release Readiness Gates | 兩者 namespace 分開（CORE-G / REL-G），同號不可互認；不得改 GitHub rule／required check |
| RoundGuard ACCEPTED vs 唯一 terminal | `round_guard.py:368-394` 寫自身 `missions.state=ACCEPTED`；`AGENTS.md:27` 禁第二 terminal；`orchestrator.verify_accept` 是唯一 Mission terminal | **P0 source-level conflict**；後續 Owner CR／Main 修補需加 terminal/scope guard 與雙表一致性測試；本輪僅研究，不改 code |
| `revise_plan` 全量撤銷 vs 只失效受影響 | `plan_registry.py:367-381` 對所有舊 plan_revision 撤銷；藍圖 C:142-144／G:412 要 affected only、保留無關成果 | 列 CORE-04/10 gap；可先視為保守 fail-closed 行為，但需 Owner 裁決是否降級為安全需求而非 bug；勿逕改 |
| reviewer receipts/acceptance 無 persisted invalidation vs 藍圖 stale invalidation | `control_ledger.py:225-251` 無 state；`revise_plan` 不改；`orchestrator/full_scope` 只在讀取時按 digest 拒 | 需補 persisted invalidation／affected review queue；現有 digest 檢查是安全網但不滿足 CORE-10 完整行為 |
| 版本標籤／bytes／doctor 不一致 | AES profile/lock 說 CKRS 0.7.0、product pin 0.6.0、mounted 0.7.0；PA local 0.4/0.2 vs label 0.5/0.4；doctor BINDING_MISMATCH；dirty compiler | 先裁決版本六欄與 canonical source；在解決前 CORE-01/05/06/07/12 均不可升格，不借前案 partial 當 PASS |
| 主計畫說 CKRS CLI 未執行 vs 本輪已局部執行 | 主計畫 L1500 自述 CLI 五指令 NOT_RUN，指原計劃建立／授權時；本輪已跑 version/brief/jit-init/search/evidence-verify/report-audit/manifest | 本輪 receipt 可用作研究工具鏈 provenance，但只到 LIMITED；不能改寫原計劃的 formal gate 狀態或變成 full semantic／host proof |
| 四種 README/藍圖的 Gate 命名 | Core plan G01–G18、Core checkrun CORE-01–12、FDE-G01–18、BC G、K-G、Release G01–12 並存 | 所有 crosswalk 要建立 namespace 與 consumer；不得拿同號互相關閉；新 G 不可私自新增 required context |

## Gaps 缺口、CR 與未決 P0

### 四個核心 evidence gaps（O4→O1b/O3b）

1. **Core gate / role profile unimplemented (`CORE-06/07`; CR-02/03/04)**：沒有 RRR/ABAR module、schema、profile 角色或 verdict mapping；`.codex/agents` 只有 FSAR；`test_core_lane_admission.py` 與 TT-01P..18N 不存在；`research_adapter` 只到 CKRS v0.5 handoff 且 `NOT_ASSESSED`。
2. **Sole terminal / single state authority gap (`CORE-03`, G15)**：RoundGuard.finish ACCEPTED 可寫自身 ACCEPTED（TASK/PHASE binding 未 terminal/scope guard）；兩套 mission/effect 表；activation STOPPED 未同步；audit/live regression 未跑。此為本輪最高優先 P0 發現。
3. **Planning/minimal invalidation + review persistence gap (`CORE-04/10`, CR-05/06)**：plan revise 全量撤銷而非 affected only；CAS race 未測；reviewer receipts/acceptance 無 persisted stale／invalidate；配置上沒有 earliest-affected stage graph。
4. **Host/parallel + JIT composition + convergence gap (`CORE-05/08/09/11`, G07/G13/G14/G16/G18)**：真 host raw/child/sandbox 未取得、AES_HOST_RAW_ROOT UNSET；review 隔離自報；14 capability routing 不等於 context/skill/prefab/trajectory/harness 實作；無 matched Native/r12/candidate telemetry；r12 FSAR 舊 subject 且 7 advisory。

### 主計畫 CR-01–22（全未關閉；無 P0/P1 欄位）

主計畫明列 22 項 CR，全部開放（《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:424-477）：

- **真實宿主與角色**：CR-01 真 Codex+Flash host capability 未測；CR-02 PLAN role schema/dispatch 未實測；CR-07 reviewer 實際 sandbox 未證；CR-16 原件製作時 CKRS CLI 未執行（本輪局部已跑）；CR-18 GitHub ruleset contexts 未讀回；CR-19 候選 API 整合未執行。
- **RRR/ABAR/FSAR 與 life cycle**：CR-03 RRR schema 未編譯；CR-04 ABAR schema 未編譯；CR-05 跨階段 invalidation 未實測；CR-06 CAS race 未實測；CR-08 新版 FSAR anchor/raw/seal 未生成；CR-09 pytest A1/A2 未修；CR-10 106 新舊 mapping 未編譯。
- **研究與證據**：CR-11 全部附件逐段語義覆蓋未獨立證明；CR-12 全部對話原始工具輸出缺失；CR-13 教程外部影片未逐一查證；CR-14 外部雙來源逐主張不完整；CR-15 社群人氣／相容性未量測；CR-21 歷史 ZIP／外部原始證據未取得。
- **成本／治理／Release**：CR-17 真實 A/B/C 成本未量測；CR-20 Owner 未授權施工；CR-22 新版 release remote readback 未有。

本輪新增納入 CORE-03/04/10 的源碼證據（`RoundGuard.finish` terminal guard、`revise_plan`全量撤銷、無 persisted review invalidation、無 RRR/ABAR）應由 Owner CR 建新條目或併入 CR-03/04/05/06/07/19；本報告不自行修改正式 CR 編號。

## Evidence 證據與可重現收據

### A. 本地 run 收據

| 路徑（run dir） | 內容 |
|---|---|
| `source-inventory.json` | 142 檔（11 附件、10 教程、AES repo src/profile/lock/tests/workflow、PA repo/tests、4 前案 R0 研究）；每檔 bytes/lines/SHA256 |
| `native-plan/native-plan.json`、`native-plan/lane-{1,2,3}.md` | 3 條唯讀子代理 lane（主計畫／藍圖與前案／repo runtime）；agent IDs、prompt hash、read_only、canonical_writer=false |
| `searches/core12/query-ledger.json`、`searches/abar/query-ledger.json` | CKRS summary-only exact search ledgers：`CORE-12` 15 hits、`ABAR` 749 hits；只是 lexical surface |
| `aes-version.json`、`aes-main-version.json`、`aes-loop-status.json`、`aes-manifest-verify.json` | 0.11.0/r12、loop STRUCTURAL_PASS_ONLY、903 files verified |
| `aes-doctor.json`、`aes-doctor-ckrs.json` | default doctor profile/bundle ok；加 `--ckrs-root`（0.7.0）exit 1、`BINDING_MISMATCH` |
| `ckrs-version.json` | CKRS 0.7.0、tree `5419ce27…` |
| `paases-head.txt`、`paases-repo-status.txt`、`paases-cli-version.txt` | PA HEAD `cca5fbe…`；`M src/pa_ases/compiler.py`；PA CLI `pa-ases 0.1.0` |
| `pytest-collect-only.txt` | `pytest --collect-only -q -p no:cacheprovider`，27 檔、279 collected（未執行 tests；EXIT 0） |
| `external-research.md` | 2026-11-01+ web search / 附件引用外部資料（全部 SUPPORT） |
| `evidence-case.json`、`evidence/evidence-result.json` | 2 claims／8 source records→1 local origin／2 INSUFFICIENT，`research_status=LIMITED` |
| `challenge-case.json`、`challenges/o6/challenge-result.json` | query `"if mission_terminal"`；4 candidates、0 matched、`RESISTED`、非 vacuous |
| `report-audit.json`、`query-summary.json`、`delivery-manifest.json` | strict source audit、ledger summary、交付 manifest/verify（數值見收據） |

### B. 可定位源碼與文件引文（節選）

- 單一 ACTIVE／CAS：`AES/src/aes/plan_registry.py:224-228`（import 第 2 個 ACTIVE 拒）；`:321-339`（expected_revision/base_digest CAS）；`AES/src/aes/control_ledger.py:90-91`（partial unique index）。
- 全量撤銷：`AES/src/aes/plan_registry.py:345,367-381`（invalidated_tasks 計算後，SQL 仍以 mission + plan_revision<new 全量撤銷）。
- 終態 P0：`AES/src/aes/round_guard.py:368-383,393-394,399-401`；對照 `AES/AGENTS.md:27`；既有 test `AES/tests/test_ambp_r11_upgrade.py:238-252` 只看 orchestrator `mission_states`。
- FSAR vs RRR/ABAR：`.codex/agents/aes_scope_reviewer.toml:1-13`；`AES/src/aes/orchestrator.py:949-975,1004-1006,1146-1188`；`AES/src/aes/full_scope.py:1145-1182`；`AES/src/aes/research_adapter.py:443`；repo 搜尋 `ABAR|RRR|ADMITTED_FOR_AMBP|ADMITTED_FOR_CONSTRUCTION|reviewer_profile` → NO_MATCH；`Test-Path tests/test_core_lane_admission.py` → False。
- Reviewer 隔離自報：`AES/src/aes/orchestrator.py:949-975`（fresh_context/read_only/no_repair booleans、digest、raw SHA）；`AES/src/aes/full_scope.py:1179-1223`（only rejects empty/PROMPT_ONLY/SELF_DECLARED）；`AES/core/profiles/aes-joint.json:28-33`（allowed_roles 4）。
- Host/parallel：`AES/src/aes/host_adapter.py:1-6,24-31,80-166,221-262`（raw export parser，TEST_ENV_ONLY_NOT_ATTESTATION）；`AES/src/aes/orchestration.py:170-234`（probe host 多為 caller token）；`AES/src/aes/delegation.py:195-242`（worktree/time overlap checks）；Main 環境 `AES_HOST_RAW_ROOT=UNSET`。
- JIT：`AES/src/aes/capability_routing.py:19-64,67-110,134-263`（14 能力、feature trigger、strict routing）；`AES/src/aes/loop_audit.py:169-192`；無 context/skill/prefab/harness module。
- 版本：`AES/core/profiles/aes-joint.json:11-16`、`AES/core/AES.lock.json:53-59,83-84`；PA local plugin JSON 0.4.0／0.2.0；ZIP `65202dec…`／`8df9acbd…`；doctor `aes-doctor-ckrs.json` `BINDING_MISMATCH`；PA dirty `M src/pa_ases/compiler.py`。
- CI：`AES/.github/workflows/validate.yml:12-51`（job validate、contents read、pin checkout、hash lock、pytest/doctor）；不由本輪修改。

### C. 來源文件定位索引（全部在授權 source root）

- file:AES-CKRS_微重構升級藍圖.md:349-370
- file:AES-CKRS_微重構升級藍圖.md:545-565
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:5
- file:研究計劃/AES-CKRS_微重構升級_研究計劃.md:143-153
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:69
- file:研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md:94-138
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:80-92
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:184-215
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:257-270
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:424-441
- file:AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md:663-678
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:3-5
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:45-66
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:84-182
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:186-254
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:301-421
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:424-477
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:483-622
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃》:1499-1500
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:6-8
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:138-159
- 《指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖》:1169-1254
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:17-24
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:977-981
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:1161-1163
- 《AES v1.0.0 全棧全域面微重構升級_討論.md》:17990-18015

### D. 來源覆蓋清單（11/11 授權附件升級來源）

1. `AES v1.0.0 全棧全域面微重構升級_討論.md`
2. `AES-CKRS_微重構升級藍圖.md`
3. `AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
4. `AES-PA-ASES FDE Stack_微重構升級藍圖.md`
5. `AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
6. `指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
7. `研究計劃/AES-CKRS_微重構升級_研究計劃.md`
8. `研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
9. `研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
10. `研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
11. `研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`

### E. 證據軸與 challenge

- `evidence-verify`：2 material claims、8 source records→**1 independent origin**（全部同一 local AES workspace）、2/2 `INSUFFICIENT`，`research_status=LIMITED`；不表任何 claim `VERIFIED`。這反映 CKRS 的雙獨立 origin 要求，不應以同一 repo 的多檔案聲稱獨立外部證實。
- `evidence-challenge`：對 P0 關於 RoundGuard 第二終態的結論查 `"if mission_terminal"`，4 個候選源碼行無匹配，`challenge_outcome=RESISTED`、`tested_candidates=4`、非 vacuous；這是本地源碼行掃描，不是全網或 host attestation 證明。
- `report-audit`：strict coverage 通過（見 `report-audit.json`：11/11 dimensions、11/11 source files、0 errors）；只是 deterministic coverage heuristic，非語義真偽判定。
- 本地所有 read receipts 為 `TEST_ENV_ONLY`；無真 host signature／J5；外部研究均 `SEARCH_SURFACED + ATTACHMENT_CITED`。

## Reverse Audit 反向審計

1. **若有人說「主計畫存在所以 Commander/PLAN/Reviewer v1 已完成」**：反證；主計畫 L3/L5/L1500 明示 FAIL-CLOSED、研究 NOT_RUN、施工未授權；本輪只交付 LIMITED 研究。
2. **若有人說「RRR/ABAR 已實作，因為藍圖定義了四 Profile」**：反證；AES `src/tests/scripts/.codex/core` 無 `ABAR/RRR/ADMITTED_FOR_AMBP`，`.codex/agents` 只有 FSAR；必須新增 schema/evaluator/consumer 與 TT nodes 才能反轉。
3. **若有人說「RoundGuard 只回 mission_terminal=false，所以不會形成第二 terminal」**：反證；`round_guard.py:382-394` 在回傳前已用 `new_state="ACCEPTED"` 更新自身 `missions.state`，缺 `terminal/scope` guard；需補正並重跑 regression，才能反轉。
4. **若有人說「plan revise 只影響受影響任務」**：反證；目前 SQL 以 `plan_revision<new_rev` 全量撤銷 tickets/grants/leases/results；`invalidated_tasks` 只是回傳欄位。需改為 affected-set closure（或不漏安全前提的等價設計）並補正負測試，才可改判。
5. **若有人說「reviewer receipt 有 fresh_context/read_only 欄位即真隔離」**：反證；欄位是 caller JSON 的 boolean，TOML 不是 sandbox；無 host/session/process 隔離 raw；需 host raw 與 sandbox 證明才能升格。
6. **若有人說「279 collected 即測試通過」**：反證；本輪只 `--collect-only`，未執行；279 是既有 tests 收集數，不是 36 個 TT guards 或 G01–G18 PASS；無 exact node/raw/exit/case digest 前不可宣稱 PASS。
7. **若有人說「AES 0.11.0 與 CKRS/PA 版本一致」**：反證；doctor mounted CKRS 0.7.0 vs pin 0.6.0 回 BINDING_MISMATCH；PA plugin-dist 0.4/0.2 對 profile/lock 0.5/0.4；dirty compiler.py 未解。
8. **若有人說「AES_HOST_RAW_ROOT 未設，但 probe_host 已回旗標，所以有 Native 多代理」**：反證；probe_host 多數旗標來自 caller token；raw adapter 僅回 `TEST_ENV_ONLY_NOT_ATTESTATION`；無 host raw/child/session/time overlap；不可宣稱 strict native。
9. **若有人說「CEE 可支持 1+1>2」**：反證；`aes-joint.json` 固定 `DESCRIPTIVE_ONLY`，無 matched Native/r12/candidate telemetry、無 held-out；缺測為 null；外部論文僅支持方法方向。
10. **若有人說「G01–G18 是 GitHub required checks，已設定 ruleset」**：反證；主計畫明示只是候選內部 Gate，不是 GitHub check；CI 只見到 `validate` job，ruleset 遠端未讀回；不可更名／新增 required context。
11. **若有人說「FSAR 舊 r12 可借作 ABAR 或 v1 FSAR」**：反證；r12 FSAR 舊 subject、`TEST_ENV_ONLY`、7 advisory、14 active outcomes；ABAR 施工前、FSAR 施工後、RRR 研究充分，不可互代。
12. **若有人說「前回合已把版本/ dirty 修好」**：反證；本輪再次量得 PA ZIP SHA 指到 local 0.4/0.2、AES labels 0.5/0.4、CKRS doctor mismatch、dirty `compiler.py` +6 行；未修改、未清除。
13. **若有人說「研究報告的 external 來源是 DIRECT_U1/VERIFIED」**：反證；本檔與 `external-research.md` 全部標 `SEARCH_SURFACED + ATTACHMENT_CITED`，無直接全文 bytes hash 或本地重現；不得升 `VERIFIED`。
14. **若有人說「本輪已修改 repo 內 state／功能」**：反證；本研究只寫 run dir；AES main `git status` 乾淨，PA/ CKRS 未改；所有 owner CR/AMBP/ABAR/FSAR/Grant/Release 仍待專門權威。

## Limitations 限制與未證事項

- **研究狀態**：`LIMITED`；`claim_ceiling=PLAN_ONLY`；`construction_authorized=false`；`host_authenticity_verified=false`；本地所有收據 `TEST_ENV_ONLY`。未建立或批准 v1 Owner CR、新 0.11.x/v1 AMBP、ABAR、FSAR、Grant、Release。
- **未執行 pytest 正跑**：只做 `--collect-only` 279 collected／27 files；未對 279 進行 pass/fail 判讀、未驗 anchor-dependent tests；36 TT 測試檔不存在／全 NOT_RUN；不得以既有測試代替新 profile regression。
- **無真 Codex/Flash host**：無 raw export、actual spawn/send/wait/close、session/child/time overlap、sandbox/permission 隔離、真宿主 attestation；`AES_HOST_RAW_ROOT` UNSET；所有 host/native/parallel 只能 `LOCAL_NOT_HOST_ATTESTED`／LIMITED。
- **無 v1 新 ABAR/FSAR/Release**：r12 FSAR 只屬舊 subject；A1/A2、7 advisory 仍在；無 v1 new subject FSOC/Oracle/FSAR/acceptance/install/rollback/remote readback。
- **未解跨核心版本／dirty**：CKRS 0.7.0 vs pin 0.6.0 BINDING_MISMATCH；PA local plugin-dist 0.4.0/0.2.0 vs AES labels 0.5.0/0.4.0；dirty compiler +6；不得宣稱 cross-core validated。
- **無完整語義覆蓋**：142 檔 inventory 與 strict report-audit 只是機械覆蓋；本輪對 11 個附件主文獻逐段只讀相關章節／子代理摘要，不完全等於 20,257 行討論與 10 卷教程逐句 semantics；CR-11/12/13 未關。
- **無 matched CEE telemetry**：無 Native/r12/candidate 同 host/model/task/budget/held-out 的 token、wall、retries、accepted 全量；缺測 null；不能宣稱效益／節省率／superiority。
- **外部來源**：web search 與附件引用均非 CKRS U1 DIRECT；無下載全文、無外部獨立評測、無 J5 host signature；J5／評測／作品授權保持 nonblocking optional，不強加為 v1 hard gate。
- **未改動**：未修改 AES、PA-ASES、CKRS 或 `source`；未清理 PA dirty；GitHub ruleset required contexts 未讀回；本輪只研究、push 研究交付。

## Recommendation 建議與後續執行順序

1. **先修 G15／CORE-03 的唯一 terminal 風險（P0，先於一切施工）**：由 Owner CR／Main 決定 RoundGuard `missions.state` 只可鏡射／過渡狀態，不得在 TASK/PHASE binding 或 `terminal=false` 時寫入 `ACCEPTED`；於 `round_guard.finish` 寫入前加 binding 的 `terminal is True` 與 `acceptance_scope=='MISSION'` guard（或統一由 orchestrator 的 `mission_states` 寫入）；同步處理 stop 撤銷與 RoundGuard state，補正 `test_task_phase_acceptance_does_not_close_mission` 對 `missions` 與 `mission_states` 雙表檢查、以及 `RoundGuard.finish` 與唯一 terminal 的 negative test。這才是「唯一終態」的必要條件；本輪不自行改碼。
2. **統一 mission/effect/grant 的 canonical transition authority（P0）**：釐清 `missions/effects`（RoundGuard）與 `mission_states/effect_attempts`（orchestrator）的 owner、read/write 責任、同步策略；不建第二 DB/runtime，但消除兩套表在 ACCEPTED/STOPPED/UNKNOWN 時的歧異；補 lane active unique 約束／fencing／monotonic clock 的 threat model 與 failure tests（G10/G11/G12/G15）。
3. **Plan revision 改為最小影響失效（P0/P1）**：以 `_invalidated_tasks` + dependency closure 決定 affected tickets/grants/leases/results；unaffected 成果保留但要有 scope/digest 驗證；加 CAS 並行 race、stale base digest、DAG cycle、scope overlap、revised task downstream 的正反測試（CORE-04/G04，CR-05/06）。若 Owner 決定全局撤銷是較安全的 v1 行為，需明文將藍圖改為 fail-closed global invalidation，不能兩邊各說各話。
4. **實作或嚴格下調 RRR／ABAR Profile（P0，CR-02/03/04）**：先編 4-profile schema（RRR/ABAR/Task-Phase/FSAR）、verdict mapping（保留 FSAR ACCEPT）、subject/scope/authority/criteria/evidence/raw/consumer/blocking/advisory/affected outcomes；建立 fresh reviewer pipeline 與 `test_core_lane_admission.py` exact TT-01P..18N（或具名等價 nodes，經正式 CR）；在未實作前所有 CORE-06/07 與 G05/G06 維持 MISSING/HOLD。
5. **補 reviewer isolation 與 stale invalidation（P0/P1）**：把 fresh context、read-only/no-repair、maker/reviewer 分離、snapshot/anchor、raw digest 從 caller boolean 升級為可驗 receipt/OS-enforced boundary（能做多少做多少並如實標 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`）；在 plan/subject/authority/Oracle 改變時持久化 invalidated 狀態，安排 affected re-review；補自審、冒用 context、複製 snapshot、stale digest 負例（CR-05/07）。
6. **真 Host 能力與 JIT 實作的 JIT 分階段（P1）**：先以 host raw export + env-pinned root 做真 probe，明確 supported/unsupported/unknown；不把 TOML／caller token 當 sandbox；再對 CORE-09 七職責逐一做 SBB fit-gap，先 KEEP 現有 Native/Contract，不做新 runtime/daemon；只將有消費者與 qualification 的 prefab/context/skill 納入，另外用 `DESCRIPTIVE_ONLY` 記錄成本。
7. **先關版本與跨核心證據縫（P1/P0）**：解決 CKRS 0.6 vs 0.7、BC/FDE labels vs plugin-dist ZIP、dirty compiler.py 的 owner CR／feature／rollback；在未解前不得寫 v1 ABAR 或新 106 mapping；既有的 r12 FSAR 保持歷史只讀，不追溯否定其原 scope。
8. **維持治理與非阻斷邊界**：不改 GitHub ruleset／required checks，不強加 J5／外部評測／作品授權為硬門檻；不新增第四 runtime、第二 Planner、第二 Scheduler；所有外部文獻只作 SUPPORT，不作本地效果或 VERIFIED；後續 v1 的正式 AMBP/ABAR/Grant/FSAR/Release 由 Owner 與正式流程另授權。

> 本報告結論：**ADOPT 薄指揮官／唯一 Native PlanRevision／共用 Reviewer capability 的方向；HOLD RRR／ABAR 已實作、HOLD sole-terminal 宣告、HOLD v1.0.0 施工與 Release；研究狀態＝`LIMITED`。**
