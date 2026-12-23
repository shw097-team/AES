# AES v1.0.0 全棧完整正式版暨雙核心協同 — AMBP 微重構升級定案（`2026.12.23-r14`）

> **法位**：本文件是 v1.0.0 AMBP 的主定案藍圖；canonical 行為規格為 `sources.json` 與 `openspec/changes/build-aes/specs/aes/spec.md`。本文件不得自行變更那些需求的含義。  
> **狀態**：`AMBP_AUTHORIZED_FOR_CONSTRUCTION`；Owner 已明確授權依本 r14 AMBP 進行全量施工（授權見 `OWNER-AUTHORIZATION-2026-12-23-r14-construction.md` 與 `../../checks/owner-construction-authorization.json`）；本包已完成 self-check（0 blocking）與 fresh 獨立 review ACCEPT（sha256 `d2fb53965e4148fe7f390f336fa1c59bcc6de8985838b3df875b69baee76fdf7`）；runtime v1.0.0 與 Release 尚未實作，施工前仍依 ABAR/Grant/Lease/FSAR 分層與 P0 CR gates 取得正式收據。  
> **宣稱邊界**：本地證據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。v1 runtime 與 Release 尚未由本 AMBP 宣稱完成。

## 0. 執行摘要與最終決議

**ADOPT**：以 AES 0.11.0 控制面為基線，在不新增第四 runtime/第二 planner/第二 scheduler/第二 canonical writer 的前提下，微重構為 **一個 Native Codex 引擎 + 雙核心（AES-CKRS、PA-ASES）+ 三個功能外掛（CKRS、Blueprint Compiler、FDE Stack）+ 七個 JIT 能力 + 三成果 + 三收斂**。

**HOLD**：v1 runtime 施工與 Release 仍受真 P0 缺口阻塞。本 AMBP 不是把它們藏起來，而是把每一項轉成 active 工作要求、gate 與 negative test：版本/綁定真實性、RRR/ABAR 准入、唯一 Mission terminal、plan 失效擴散、SBB 雙消費者、AMBP 六 payload、pytest A1/A2、真 host、242 教程語義、AIKD 原始/NRTV、CEE held-out、真 install/readback/rollback。

**NO-SHRINK**：施工 LOOP 允許 R0→E→K/BC/FDE/CORE→Gate 分階段解鎖，但**最終必須全量落地** 18 R0 + 12 E + 12 K + 12 BC + 12 FDE + 12 CORE = **78 個具名工作包**，另有 11 個 Gate/Delivery tasks；不接受 MVP、sample、P0-only、後補或把必要義務變 optional。

## 1. 現況基線與真實缺口（來源導向）

- 基線：AES `0.11.0` / AMBP `2026.12.22-r12` / commit `6a11fa9870a674c336712f65616215bf11c6e196`；r13 前置 bundle digest `dc3d83e0bed291fe93b405e235cb722d661ab7967e57b780e88aa87518dfed69`；r12 FSAR 本地 ACCEPT 只覆蓋 r12 舊 subject（14 active + 92 inherited），不是 v1。
- 版本真相：mounted CKRS `0.7.0` vs AES product pin `0.6.0` 回 `BINDING_MISMATCH`；PA label `0.5.0/0.4.0` vs 本地 plugin-dist/ZIP bytes `0.4.0/0.2.0` 不一致；metadata cache 不是 runtime 升級證明。
- 准入缺陷：`RRR`／`ABAR` 無 profile/receipt/consumer；FSAR 不得借用；`.codex/agents` 只有 FSAR 角色。
- 終態缺陷：`RoundGuard.finish(ACCEPTED)` 存在繞過 `orchestrator.verify_accept(MISSION)` 成為第二 Mission terminal 的風險；missions 雙表須一致。
- 變更缺陷：plan revision 全量撤銷 tickets/grants/leases，但 reviewer/acceptance stale 狀態未持久化；需受影響 closure 或 CR 明文全域 fail-closed。
- 工具選型：SBB design consumer 與 FDE TRC consumer 未同 `decision_id/digest` 雙消費；六 payload bundle 與舊 reader 相容未全驗；dirty PA `compiler.py` 不 canonical。
- 驗收：`A1` 尾隨非摘要接受、`A2` 合法 decorated pytest summary 被拒；未取得真 host/provider/sandbox/subagent/worktree raw；CEE 缺 matched held-out；無真入口 install/readback/rollback。
- 語料：10 卷／4,683,839 bytes／137,106 行／242 SRC 已完成機械索引；**不是** 242 條語義採用 PASS；AIKD 原始 ZIP/NRTV/45 REQ/32 drift 仍未全證。

完整 pin 與 hash 見 `../../inputs/source-index.json`、`../../lanes/` 與各前序研究收據；原始文件位於 workspace `source/`（唯讀）。

## 2. Authority Stack 與衝突裁決

優先序：**Owner 最新明示 > `OWNER-AUTHORIZATION-2026-12-23-r14.md` > `sources.json`/OpenSpec > 本 MASTER-BLUEPRINT > research reports/AI 教程/模型建議（SUPPORT）**。

已裁決衝突：
1. **縮 scope vs 全量**：Owner 明確要求不可縮小/切片 → 採全量最終交付 + 分階段施工，拒絕 MVP/後補。
2. **常駐 Super-Agent vs thin control plane**：外部 HarnessTax/More Agents/研究藍圖均支持 thin Native-first；採 Thin Commander + JIT PLAN + 共用 Reviewer，拒絕第四 runtime/常駐 agent。
3. **AI 教程/模型建議法位**：只可 SUPPORT 或候選方法/schema；不得升格 Owner 明示；242 條需逐源 disposition，不得把機械計數當語義 PASS。
4. **研究 LIMITED vs 正式就緒**：保留 LIMITED 事實，本 AMBP 以 active closure tasks/gates 處理；不由文件自稱已關閉。
5. **r12 accepted vs v1**：r12 只作 lineage/回歸基線；v1 要 fresh subject、fresh review、fresh evidence。
6. **治理與交付**：保留 RRR/ABAR/FSAR、Grant/Lease、唯一 terminal 等必要閘門；不新增重複 registry、常駐角色或 daemon；以 bounded overhead metrics 檢查治理過重。

## 3. Owner 原始意圖、需求與目標

Owner 原始痛點：非工程背景單人 Owner 需要一套能從意圖/研究一路到可靠施工與交付的 AES 全棧系統；痛點包含 AI 假完成、需求漂移、研究證據不足、工具版本失真、施工超出 scope、自我審查、無界修復、歷史 bytes 被污染、無法遠端參照與復現。

目標（`sources.json` 完整 130 REQ）：
- **Research Readiness**：OIRP、CKRS/AIKD、來源/ACL/EvidenceSpan、RRR、完整 242 語義與缺口透明。
- **Blueprint Readiness**：共享 SBB、AMBP 2.0 四 PACK/六 payload/OpenSpec/Delta/雙向 trace、ABAR 12 軸、Owner CR/Grant。
- **Engineering Delivery**：Native Plan、single ACTIVE revision、Grant/Lease/Fence、RCA R0–R3、Execute/Assure/Deliver、TRC、七 JIT、Oracle/FSOC/FSAR、Mission Gate、真安裝/readback/rollback。
- **三收斂**：COST_LATENCY、BOUNDED_REPAIR、ARCHITECTURE_COMPLEXITY；缺測=null/NOT_MEASURED；CEE 描述性、不作 superiority gate。

不可破壞的不變量：單一 Owner/Main writer；無第四 runtime；歷史 bytes/tags/evidence 唯讀；三層 review 分離；唯一 terminal；effect exactly-once/reconcile；3 rounds/2 strategies/3 children；resume 不重置；全量不縮水；邊界誠實；憑證不外洩；0 blocking 才交付。

## 4. 目標架構（唯一權威）

```text
Owner (單一)
  └─ Native Codex：Goal / Plan / TASKS / subagent / worktree / resume / sandbox / auto-review
       └─ AES 1.0 thin control plane（唯一 mission/activation/grant/lease/effect/acceptance）
            ├─ PA Blueprint Compiler：OIRP → SBB → AMBP 2.0 → OpenSpec → ABAR
            ├─ PA FDE Stack：RCA Specialist → Execute → Assure → Deliver
            ├─ AES-CKRS：Knowledge Search / AIKD / Adaptive Research / Evidence / RRR
            └─ JIT Harness 7 + TRC + Oracle/FSOC + EDL/CEE + Evidence/Readback
```

**唯一權威關係**：Main 是唯一 canonical writer 與 effect 授權決策者；所有子代理在授權/互斥 write scope 工作或只讀；Reviewer 只讀、fresh、無修補/terminal 權；工具只是被 TRC 管制的 consumer，不具狀態主權。

## 5. 完整施工範圍（不可縮減）

| 類別 | 工作包 | 任務 IDs | 義務摘要 |
|---|---|---|---|
| R0 | R0-01..18 | T120..T137 | 來源/意圖/現況/host 矩陣、Native overlap、stage graph、CKRS/AIKD、知識、OIRP/AMBP、SBB、FDE、RCA、JIT、prefab、Oracle/FSOC、242 教程、CEE、單一 R0 報告 |
| E | E01..E12 | T138..T149 | baseline/migration、Thin Commander、Native Plan/Review、shared knowledge、CKRS/AIKD、Compiler/AMBP、SBB/Tool、FDE、RCA/recovery、Prefab/RSI、Native E2E/full regression、Packaging/Release |
| K | K01..K12 | T150..T161 | CKRS 版本矩陣、CEE raw、AIKD 義務、corpus 覆蓋、retrieval/ACL、Context、JIT state、Prefab、claim ledger、RCA handoff、同 digest consumer、research handoff/fresh RRR |
| BC | BC01..BC12 | T162..T173 | Compiler 能力/版本、單一主權、mandatory atoms、CKRS/RRR、SBB 兩消費、六 payload/Delta、雙向 trace、JIT context/skills、prefab、CEE、審查分層、canonical handoff |
| FDE | FDE-01..12 | T174..T185 | FDE source map、Native overlap、RCA、effect/crash、Task Harness、TRC、Execute、Assure A1/A2、review handoff、Deliver/install/rollback、prefab/CEE、FDE handoff |
| CORE | CORE-01..12 | T186..T197 | Authority、Native overlap、lifecycle/sole terminal、plan boundary、host qualification、RRR、ABAR、FSAR/task、JIT composition、recovery/invalidation、CEE/convergence、global handoff |
| Gate | G00..G09/FINAL | T198..T208 | baseline、source/R0、architecture、compile、destructive audit、remediation、fresh review、Native E2E、release/readback、cleanup/handoff |

總計：**130 REQ / 208 DAG / 228 AC / 89 workstream rows（78 工作包 + 11 gate）**。`WORKSTREAMS.tsv`、`dag.tsv`、`acceptance/cases.tsv` 為機器清單；任何階段不得只取其中一子集當最終。

## 6. 核心工作流與契約

### 6.1 Stage Admission / Review
`Owner/Intent → OIRP → CKRS R0 → RRR → AMBP 2.0 Compile → ABAR 12 軸 → Owner CR/Grant → Plan/Lease → Execute/Effect → Oracle/Assure → FSAR → Mission E2E → Deliver/Readback`

- RRR/ABAR/FSAR 共用 Native Reviewer 能力但**獨立 profile/收據**；fresh context、read-only、不得自我修補、不得 terminal；review root 必須在 candidate subject/digest 上。
- ABAR 12 軸：來源/法位、Owner 意圖、現況/RCA、範圍非縮水、需求/驗收雙向、架構/主權、工具/SBB/TRC、安全/邊界、施工可行性、測試/負例、治理/收斂、交付/rollback。
- review 後的任何 in-subject 變更使舊 digest 失效；對 plan/source/scope 變更，必須持久化 stale/invalidated 並重跑受影響階段。

### 6.2 唯一 terminal 與 plan lifecycle
只有 `orchestrator.verify_accept(MISSION)` 可寫 Mission ACCEPTED。RoundGuard、Reviewer、子代理、工具與文件不能寫 terminal；RoundGuard.finish(ACCEPTED) 必被 guard 拒絕或導向 orchestrator。Plan revision 使用 CAS（expected_revision/base_digest），同 mission 只能一個 ACTIVE；修改必須回報 invalidated tasks/tickets/grants/leases/reviews/acceptance，保留 applied effects，UNKNOWN 先 reconcile；resume 不重置回合/策略/UNKNOWN。

### 6.3 共享 SBB → AMBP → TRC
一份 SBB Decision Record 須有 `decision_id`、`output_digest`、候選集合/ disposition/fit-gap/why-reject、版本/freshness/expiry、consumer；Compiler 的 PACK03/04 與 FDE Execute/TRC 必須讀到同 digest 的決策；工具安裝前必須有授權/scope/probe/consumer receipt/rollback。任何必要工具不得降級為 optional 或以別名/fixture 代替。

### 6.4 AMBP 2.0 與六 payload
Canonical Blueprint Compiler 輸出四 PACK、`dag.tsv`、`discovery.json`；bundle schema_version=1、`scope_state=OPEN`、member sha/digest 自洽、所有 ref 非空；CREATE/COMPILE/REVISE、Delta/影響案例、RCA 重編、向後匯入、雙向 traceability 零孤兒；不得另造第二行為規格或第二 DAG SSOT。

### 6.5 CKRS / AIKD / 教程
- 來源/ACL/版本/locator/EvidenceSpan；raw→structure→semantics→JIT；負面發現保留；檢索路由/失敗降級可驗。
- AI 教程 10 卷 242 SRC：只 SUPPORT/候選，逐源 semantic disposition 未完成前不得 PASS；`LIMITED` 如實保留。
- AIKD 原始 ZIP/NRTV/45 REQ/32 drift 是 active obligation；部分 runtime 不等於語義替代。

### 6.6 FDE Execute/Assure/Deliver
- Execute：Grant/Lease/Fence + current plan/subject；effect_id 穩定；NOT_APPLIED 一次重試；UNKNOWN reconcile；crash-window recovery 正反例；子代理/worktree 隔離。
- Assure：Oracle Lock、九道硬閘、exact case-outcome、metric schema 分離、fresh review；修正 A1/A2 pytest parser 並保留 approved summary 全部 token；部分 checks 不作 complete。
- Deliver：真封裝/入口 install/readback/LKG/rollback/SHA256SUMS/remote readback；缺真安裝不宣稱 delivered/released。
- RCA：R0–R3 證據主導、反證/UNKNOWN、同根因≤2 策略、總 3 rounds。

### 6.7 JIT 七能力
Context、Skill、Harness、Trajectory、Tool Realization、Verification、Evolution；每 task 的 exact-set、trigger_basis、INVOKED/NOT_TRIGGERED/BLOCKED/SKIPPED_BY_POLICY、consumer/consumption_ref/digest；漸進揭露、預算；verified prefab 需版本/expiry/positive-negative replay/consumer，不得一次成功通用；不得以 JIT 取代 Native scheduler 或無界演化。

### 6.8 工具/技術/選型/工作流/開源 registry
`TOOLCHAIN-REGISTRY.json` 逐項 named、disposition、consumer、required_by、probe/consumer/授權/rollback 與 anti-degradation rule；8 個 mandatory toolchain 不得降級；JIT_ON_DEMAND 未觸發/未授權不預裝；CANDIDATE 需 SBB+評測；REJECTED anti-pattern 必須有 negative test。完整表見 `TOOL-COVERAGE.md`。

### 6.9 治理、CEE 與安全
- 單一 CR namespace/crosswalk、Owner 決策、影響分析；不改 GitHub ruleset/required checks；CEE 固定 DESCRIPTIVE_ONLY；作品授權/外部評測/J5/宿主簽章非阻斷可選。
- 治理重量不得壓過交付：無新 runtime/daemon；共享 Reviewer；overhead 度量與回滚。
- 憑證只在記憶體，不在 log/argv/repo/artifact；secret scan 0 findings；least privilege；依賴版本/sha/SBOM/rollback。

## 7. 施工計畫（JIT + HARNESS + LOOP + 動態 DAG）

1. **S0 baseline**：讀 `AGENTS.md`、r12 sources、full scope、CR、6 組 R0；固定 baseline/source index；不可改原上游。
2. **S1 research consolidation**：R0-01..18 + K/BC/FDE/CORE 中研究包；按 ready 動態解鎖；缺真 raw 即 `LIMITED`，O4 gap 時加 O1b/O3b 節點。
3. **S2 design freeze**：完成架構/契約/角色/tool registry/78 工作包 no-shrink gate；不得在 gate 前施工。
4. **S3 compile**：以 Blueprint Compiler canonical 流程編譯 130 REQ/208 DAG/228 AC/六 payload/OpenSpec；目標版本 0.5.0 的 live source/tree/tests/ZIP 尚未全證，依 CR-V1-01/02 保留為 open P0，本 AMBP 用現有已掛載 compiler 產生候選 bundle 並記錄版本邊界。
5. **S4 audit**：跑全部 13 類自檢：destructive-gap、source-reverse、integration-regression、drift、requirements-coverage、tool-coverage-anti-degradation、feasibility、single-owner、native-e2e-autonomy、unattended-resume、internal-conflict、blocker-linkage、governance-weight。
6. **S5 repair loop**：`Detect → RCA → Patch → Recompile → Negative + Regression → Recheck`；blocking 必須修補或 HOLD；每種根因最多 2 策略、總 3 rounds、resume 不重置。
7. **S6 fresh review**：以 immutable snapshot、outside anchor、fresh context 做 ABAR/FSAR 分層審查；作者不得自審；0 blocking。
8. **S7 blueprint E2E drill**：以 `blueprint-e2e-drill` 做結構演練（非真 runtime E2E）；真正的 Native Plan→Grant/Lease→effect→Assure→orchestrator.verify_accept(MISSION)→idempotent read/verify 屬 DAG G07，必須在 E01–E12 全量施工完成後執行；真 raw 缺失即明示 LOCAL/LIMITED，不得偽造。
9. **S8 deliver**：manifest、secret scan、clean install/readback/rollback、GitHub branch/commit/release/readback、Owner handoff。

失敗路由見 `../../PLAN.md` 與 `../../checks/task-ledger.json`；不允許固定 barrier 假等待、無界重試、繞過 grant 直接寫 state、或把未跑項目標 DONE。

## 8. 自檢、修補與驗收閘門（詳見 `../../checks/`）

必須全部有機器讀數與正反例，結果以報告為準：
1. `destructive-gap-tests.json`：破壞性缺漏/負例（缺 payload/digest 篡改/orphan/cycle/scope shrink/optional 降級/self-auth/second terminal/stale review）。
2. `source-reverse.json`：所有核心/子域/教程來源與研究包反向可追，未覆蓋列入 backlog。
3. `integration-regression.json`：r12 106 REQ/119 DAG/177 AC 精確保留；v1 130/208/228 一致；bundle/OpenSpec/blueprint 同步。
4. `drift.json`：版本/計數/邊界/禁止主張無漂移；r12 不冒充 v1。
5. `requirements-coverage.json`：24 新 REQ 每個有來源、DAG、AC 正反、workstream；無孤兒。
6. `tool-coverage-anti-degradation.json`：所有 named 工具/技術/工作流/開源有 disposition；mandatory 無降級。
7. `feasibility.json`：DAG acyclic、scope 可寫、閘門/round/策略/UNKNOWN 邊界完整。
8. `single-owner.json`：Main 唯一 writer、Reviewer 無 terminal、No fourth runtime。
9. `native-e2e-autonomy.json` / `unattended-resume.json`：Goal/Plan/TASKS/DAG/Grant/Effect/Resume 規則、3 rounds/2 strategies、idempotence、UNKNOWN reconcile。
10. `internal-conflict.json`、`blocker-linkage.json`、`governance-weight.json`：矛盾=0、CR/gap 全有 linked REQ/gate/owner/closure、runtime=0 與 overhead 指標在界內。
11. `final-gate.json`：所有 structural checks 0 blocking、checker negative receipt 綁定當前 `run_checks.py` sha、fresh independent review schema 完整且綁定 bundle/content/sources digest；若任何 false → `FAIL_CLOSED`。交付 manifest/SHA256SUMS/remote readback 由交付後 `../../delivery/readback-verification.json` 另行 fail-closed 驗證，不由 final-gate 冒充。

自檢通過後仍不可自稱正式 Release；需由 Owner 依真實驗收結果 release。

## 9. CR_OPEN、風險與誠實邊界

完整 20 條 CR 見 `governance/CR-REGISTER.md`。重點 P0：CR-V1-01/02（版本/live binding）、03（RRR/ABAR）、04（唯一 terminal）、05（invalidation/resume）、06（真 host raw）、07（SBB 雙消費）、08（六 payload/legacy）、09（pytest A1/A2）、10/11/12（242 語義、AIKD raw/NRTV、QMD/ACL）、13（CEE telemetry）、14（prefab）、15（install/rollback/readback）、19（tool anti-degradation）、20（remote readback/release grant）。P1：16/17/18。

**本研究已實際做到**：來源 hash/盤點、6 組 R0 研究收斂整合、130 REQ/208 DAG/228 AC AMBP 生成、Blueprint Compiler 編譯/validate、自檢與負例演練、交付上傳（若 readback 成功）。**未做到**：runtime v1.0.0 實作、242 逐源語義、AIKD 原始/NRTV、真 host/provider attestation、匹配 CEE、真入口 install/rollback、v1 Release。不得把前者說成後者。

外部獨立評測、J5/宿主簽章、作品授權為非阻斷可選；本地一切收據 `TEST_ENV_ONLY`；`host_authenticity_verified=false`；FSAR 獨立性 `LOCAL_INDEPENDENCE_NOT_HOST_ATTESTED`；CEE `DESCRIPTIVE_ONLY`。

## 10. 來源清單與反向覆蓋

### 核心藍圖、研究計劃與討論（全部唯讀納入）
- `source/AES v1.0.0 全棧全域面微重構升級/AES v1.0.0 全棧全域面微重構升級_討論.md`
- `source/AES v1.0.0 全棧全域面微重構升級/AES-CKRS_微重構升級藍圖.md`
- `source/AES v1.0.0 全棧全域面微重構升級/AES-PA-ASES Blueprint Compiler_微重構升級藍圖.md`
- `source/AES v1.0.0 全棧全域面微重構升級/AES-PA-ASES FDE Stack_微重構升級藍圖.md`
- `source/AES v1.0.0 全棧全域面微重構升級/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級藍圖.md`
- `source/AES v1.0.0 全棧全域面微重構升級/指揮官／PLAN LANE／各審查 LANE_微重構升級藍圖.md`
- `source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-CKRS_微重構升級_研究計劃.md`
- `source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES Blueprint Compiler_微重構升級_研究計劃.md`
- `source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES-PA-ASES FDE Stack_微重構升級_研究計劃.md`
- `source/AES v1.0.0 全棧全域面微重構升級/研究計劃/AES_v1.0.0_全棧完整正式版暨雙核心協同全域微重構升級_研究計劃.md`
- `source/AES v1.0.0 全棧全域面微重構升級/研究計劃/指揮官／PLAN LANE／各審查 LANE_微重構升級_研究計劃.md`
- `source/AI教程_1208/AI教程_1208_vol-01.md`
- `source/AI教程_1208/AI教程_1208_vol-02.md`
- `source/AI教程_1208/AI教程_1208_vol-03.md`
- `source/AI教程_1208/AI教程_1208_vol-04.md`
- `source/AI教程_1208/AI教程_1208_vol-05.md`
- `source/AI教程_1208/AI教程_1208_vol-06.md`
- `source/AI教程_1208/AI教程_1208_vol-07.md`
- `source/AI教程_1208/AI教程_1208_vol-08.md`
- `source/AI教程_1208/AI教程_1208_vol-09.md`
- `source/AI教程_1208/AI教程_1208_vol-10.md`

來源索引範圍註記：`../../inputs/source-index.json` 的 354 個檔案僅覆蓋 8 個已宣告 roots（`source/AES v1.0.0 全棧全域面微重構升級`、`source/AI教程_1208` 與 6 組前序研究 packs），不是整個 workspace 的完整檔案清單，也不把未列入的檔案宣稱為已索引。

### 六組前序 R0 研究收斂包（跨 SESSION）
- `research/aes-v1.0.0-fullstack-microrefactor-2026-12-23/`
- `research/aes-ckrs-microrefactor-2026-12-23/`
- `research/aes-paases-blueprint-compiler-microrefactor-2026-12-23/`
- `research/aes-paases-fde-stack-microrefactor-2026-12-23/`
- `research/aes-command-plan-lanes-microrefactor-2026-12-23/`
- `research/aes-ai-tutorials-extract-microrefactor-2026-12-23/`

### 來源反向規則
每個核心文件至少映射到 PACK02/03/04、R0/DAG 或 lane report；教程 SRC 逐源 disposition 未完成者明列 OPEN，不由 242 機械索引推論語義 PASS；子域藍圖之間的衝突以 Owner/sources 為上位裁決並保留於 `sources.json`、`governance/CR-REGISTER.md`、`../../lanes/`。

## 11. 結案定義與下一步
**交付完成**：本 AMBP 130 REQ/208 DAG/228 AC/78 workstreams 通過結構/負例/覆蓋/防降級/可行性/治理檢查；bundle 可獨立 validate；fresh Review ACCEPT；E2E/readback 實證；GitHub 遠端 readback 一致。
**實作施工入口**：Owner CR + ABAR + AES Grant 後，Main 依 `WORKSTREAMS.tsv`/`dag.tsv` 全量施工；任何只取 R0/K/BC/FDE/CORE 一部分的提案必須拒絕；施工完成以 `orchestrator.verify_accept(MISSION)` + fresh FSAR + real install/rollback/readback 為唯一終態。

## 12. r14 審查修補註記（相對 r13）
- 保留 r13 全量 130 REQ / 208 DAG / 228 AC / 78 具名工作包 + 11 gates / 229 tools / 20 CR；不刪除、不降級、不切片。
- `acceptance/cases.tsv` 額外攜帶 r12 原 `phase`/`status` 欄位；v1 新 AC 已由 `v1/tests` 正反節點與 `evidence/v1` 實測，`status=PASS_TESTED`。
- destructive-gap 改用真實 validator 負例（非 synthetic label）；final-gate 加嚴 fresh review schema/axes/evidence/claim_boundary/revision 綁定；保存 checker negative generator。
