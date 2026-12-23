# TASKS — 指揮官／PLAN LANE／各審查 LANE R0（研究）

> `DONE_LOCAL`＝本輪有 receipt；`PARTIAL`＝有現況／局部；`BLOCKED_*`＝需 Owner CR／raw；施工類全部 `BLOCKED_NOT_AUTHORIZED`。研究 receipt 不當正式 RG／ABAR／FSAR／Grant。

## A. 本輪已完成（DONE_LOCAL）

- [x] `CORE-ENV-01` AES/CKRS version、doctor（含 `--ckrs-root` BINDING_MISMATCH）、loop status、manifest verify → `DONE_LOCAL`
- [x] `CORE-ENV-02` PA/CKRS/AES head、plugin-dist 版本、ZIP hash、cache bindings → `DONE_LOCAL`
- [x] `CORE-ENV-03` PA pre-existing dirty `compiler.py` 保留、未修改 → `DONE_LOCAL`
- [x] `CORE-METHOD-01` CKRS brief→jit-init O0–O8；`CORE-12` 15 hits／`ABAR` 749 hits → `DONE_LOCAL`
- [x] `CORE-LANE-01` 3 原生唯讀子代理（主計畫／藍圖與前案／repo runtime）→ `DONE_LOCAL`
- [x] `CORE-EXT-01` 2026-11-01+ web search 與附件引用外部研究（SUPPORT only）→ `DONE_LOCAL`
- [x] `CORE-CODE-01` repo/runtime 盤點、`pytest --collect-only` 279 collected／27 檔（未執行 pytest）→ `DONE_LOCAL`
- [x] `CORE-CANON-01` canonical `research-report.md`、strict report audit 95 locators、coverage 1.0 → `DONE_LOCAL`
- [x] `CORE-EVID-01` evidence-verify 2 claims／8 records→1 origin／2 INSUFFICIENT；challenge 4 candidates RESISTED → `DONE_LOCAL`
- [x] `CORE-GAP-01` O4 四 gaps→O1b/O3b 定向重讀；殘餘 gaps OPEN → `DONE_LOCAL`
- [x] `CORE-PLAN-01` CORE01–12 DAG、gates/TT/CR、coverage/current-state matrices → `DONE_LOCAL`
- [x] `CORE-DELIV-01` source manifest、evidence ledger、reverse audit、manifest verify → `DONE_LOCAL`

## B. CORE-01–CORE-12 工作包

| ID | 必要 artifact | 依賴 | 本輪研究狀態 | 下一步 |
|---|---|---|---|---|
| CORE-01 Authority/Capability | authority register、exact locator/consumer/conflict disposition | 無 | PARTIAL_LOCAL | 釘 versions/current authority；解 CKRS/BC/FDE 版本縫 |
| CORE-02 Native overlap | KEEP/MERGE/RETIRE register、反證＋consumer | 01 | PARTIAL | commander call-site inventory、重複推理量測；不得加 scheduler |
| CORE-03 Lifecycle | 狀態轉移表、sole terminal 證明、guard/raw | 01 | PARTIAL_OPEN_P0 | **修／裁決 RoundGuard 第二 ACCEPTED；統一双表與 stop 同步** |
| CORE-04 Planning boundary | 單一 PlanRevision contract、L0/L1/L2 applicability | 02,03 | PARTIAL_OPEN_P0 | **改 affected-only invalidation 或明文 global fail-closed CR；補 CAS race** |
| CORE-05 Host qualification | host matrix（supported/unsupported/unknown）＋raw hash | 01 | PARTIAL | 真 host raw（AES_HOST_RAW_ROOT）／顯式 LIMITED |
| CORE-06 RRR | RRR profile、ADMITTED_FOR_AMBP/HOLD、fresh review | 03,05 | MISSING_BLOCKED | 新 schema/verdict/consumer/exact tests；目前完全缺件 |
| CORE-07 ABAR | ABAR profile、ADMITTED_FOR_CONSTRUCTION/HOLD；拒 FSAR 替代 | 03,06 | MISSING_BLOCKED | 同上；施工前 gate 與 FSAR 分離 |
| CORE-08 FSAR/Task | 共用 reviewer profile、Task/Phase 與 FSAR 分明 | 05,07 | PARTIAL | reviewer isolation、四 profile、新鮮 context/raw |
| CORE-09 JIT composition | 七職責適用矩陣、consumer、退場條件 | 02,04,05 | PARTIAL | 從 routing/TRC 擴到 context/skill/prefab/trajectory/harness |
| CORE-10 Recovery/invalidation | earliest-affected stage graph；保留無關成果 | 03,04,08 | PARTIAL_OPEN_P0 | persisted review invalidation；affected-only plan recovery；crash tests |
| CORE-11 Convergence | CEE descriptive ledger；缺測 null；不宣稱優勢 | 05,09,10 | OPEN | matched Native/r12/candidate 同 host/model/task/budget/heldout |
| CORE-12 SBB/handoff | canonical report section＋AMBP candidate、fresh global RRR | 01–11 | NOT_RUN_FOR_V1 | 待上游與 Owner CR；本輪只交 R0 子域研究輸入 |

## C. 優先 CR／決策（本 run 新增 LOCAL-CR 僅候選，不是正式 CR 號）

- [ ] `LOCAL-CR-01` **P0** RoundGuard.finish ACCEPT 寫自身 missions.state=ACCEPTED 未檢查 binding `terminal=true`／`scope=MISSION`；與 `AGENTS.md:27` 衝突 → `BLOCKED_OWNER_DECISION`
- [ ] `LOCAL-CR-02` **P0** plan revise 全量撤銷 tickets/grants/leases/results，未用 `invalidated_tasks` → `OPEN`
- [ ] `LOCAL-CR-03` **P0** reviewer_receipts/acceptance 無 persisted invalidation；需 affected review queue → `OPEN`
- [ ] `LOCAL-CR-04` **P0** RRR/ABAR profile/schema/verdict/consumer 與 `tests/test_core_lane_admission.py` 缺失 → `BLOCKED_OWNER_DECISION`
- [ ] `LOCAL-CR-05` **P0** reviewer/host 隔離只靠 caller boolean；無真 host raw sandbox → `OPEN`
- [ ] `LOCAL-CR-06` **P1** JIT 只有 capability routing/TRC，不是 context/skill/prefab/harness → `OPEN`
- [ ] `LOCAL-CR-07` **P0** CKRS/BC/FDE 版本與 ZIP pin 不一致；PA dirty 未決 → `BLOCKED_OWNER_DECISION`
- [ ] 主計畫 `CR-01..CR-22` 全 OPEN（未分 P0/P1）：真 host、PLAN role、RRR/ABAR schema、invalidation、CAS race、reviewer sandbox、FSAR anchor、A1/A2、106 mapping、語義覆蓋、歷史 raw、教程、外部兩源、熱度、CKRS CLI、CEE、ruleset、候選 API、Owner 施工、歷史 ZIP、release readback。

## D. 後續施工（全部未授權）

- [ ] `CORE-BUILD-01` Owner CR → 唯一 AMBP → fresh ABAR 12 軸 → AES Grant → `BLOCKED_NOT_AUTHORIZED`
- [ ] `CORE-BUILD-02` 實作／編譯 RRR/ABAR+共用 reviewer profile（含 exact tests、fresh context、verdict mapping）→ `BLOCKED_NOT_AUTHORIZED`
- [ ] `CORE-BUILD-03` 修 sole terminal RoundGuard gap、統一 state transition authority、persisted invalidation → `BLOCKED_NOT_AUTHORIZED`
- [ ] `CORE-BUILD-04` 真 host raw qualification/E2E、matched CEE telemetry → `BLOCKED_NOT_AUTHORIZED`
- [ ] `CORE-BUILD-05` fresh FSOC/Oracle/FSAR、唯一 verify_accept(MISSION)、另 release grant → `BLOCKED_NOT_AUTHORIZED`

## E. DoD

- R0 研究：strict audit、manifest、evidence axes、challenge、gap closure、外部反證、CORE01–12 DAG、PLAN/TASKS、推送皆完成；狀態可為 `LIMITED`，不得假 `COMPLETE`。
- CORE 完成：每 RG 有 exact raw、source locator、同 subject/digest、正反例、consumer、fresh reviewer；不得用 caller token、自報 boolean、舊 r12 FSAR 或文件宣告當 PASS。
- 施工／Release：Owner CR、唯一正式 AMBP、ABAR ACCEPT、Grant、fresh FSAR、真 install/rollback/remote readback；本輪未做。
