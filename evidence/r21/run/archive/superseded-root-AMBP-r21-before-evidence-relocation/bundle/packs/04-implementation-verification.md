# PACK04 · 施工、驗收與交付（AES）

## 切片 DAG（投影原生 tasks.md，不另立清單）

| 任務 | 依賴 | 退出 |
|---|---|---|
| T01 |  | AES 目標、Owner 授權、三主權/紅線凍結，PRODUCT_HOLD/J5 陳述一致 |
| T02 | T01 | PA-ASES compile 成功；AMBP bundle digest/成員驗證 PASS |
| T03 | T01 | profile/schema/GoalCard/ExecPlan/LaneMatrix validator 與 negative tests 全綠 |
| T04 | T01 | 三輪/早停/UNKNOWN/策略上限/並行交易測試全綠 |
| T05 | T04 | effect_id 重整測試全綠（APPLIED 重用、UNKNOWN reconcile、NOT_APPLIED 一次重試） |
| T06 | T03 | 現行 host-probe 只依 caller/fixture token 清單回 portable fallback；此結果不得宣稱宿主永久無 Native Plan；R2-P2 真 adapter 另見 T30 |
| T07 | T03 | 真 CKRS run 或 fixture gate 通過 binding；tamper/stale/缺 receipt 必拒 |
| T08 | T03 | CEE 描述性 evaluate、預登記一次、holdout 一次、trial cap 測試全綠 |
| T09 | T03;T04;T05;T06;T07;T08 | CLI 全命令 JSON 契約、doctor、manifest、AMBP bundle 驗證、隔離無 import 測試全綠 |
| T10 | T02;T09 | pytest 全綠；真 E2E（host probe/CKRS bind/round demo/CEE demo）raw 與 LOOP log 落地 |
| T11 | T10 | fresh reviewer 審計完成；RCA/修補/回歸後 0 P0/P1，限制明列 |
| T12 | T11 | 交付 manifest 驗證 PASS、secret scan 0、GitHub AES repo push readback（commit/tree） |
| T13 |  | AMBP 更新並以 PA-ASES compile 產生 bundle；verify PASS |
| T14 | T13 | profile/schema/scope/probe/lanes/activation 契約與負測全綠 |
| T15 | T14 | activation 強制閘門＋單一 active Goal/Plan＋mission-scoped effects＋CLI JSON errors 全綠 |
| T16 | T15 | CEE digest/holdout/lock/normalization/synthetic claim_scope 硬化全綠 |
| T17 | T15 | manifest/bundle/CKRS bridge 硬化與負測全綠 |
| T18 | T16;T17 | pytest 全綠、真 E2E、fresh review 0 P0/P1、manifest/secret scan/push readback/clean clone 驗證 |
| T19 |  | P-1 curated clone tree/plugin tree 相符、無 upstream remote、manifest/tag 完整 |
| T20 | T19 | 歷史 r4 compile 成果：sources r4 經 PA-ASES compile 產生 bundle；v0.5 r5 重編由本輪 T28–T38／r5 交付另證 |
| T21 | T20 | AES v0.5 profile 綁 CKRS 0.5.0、legacy 0.6.1 拒；v0.4 baseline 回歸保留 |
| T22 | T21 | v0.5 真 run 正測；tamper/legacy 負測 |
| T23 | T21 | goal_key alias 不可重置；ACCEPTED 必綁 acceptance digest/evidence |
| T24 | T21 | ckrs_full 缺 binding 拒；M1 single_lane_reason 必填 |
| T25 | T21 | 非 synthetic 無 provenance → EVIDENCE_UNVERIFIED；synthetic 與一般結果皆 DESCRIPTIVE_ONLY |
| T26 | T22;T23;T24;T25 | 全套 pytest/E2E/fresh review/secret scan/build/install verify/push readback；LOOP ≤5；邊界保留 |
| T27 | T20;T25 | Owner 撤回前版相對優勢需求：需求/驗收/profile/文件移除，CEE 僅 DESCRIPTIVE_ONLY；v0.4 歷史保留 |
| T28 |  | LOCAL_TESTED（R2-P0/REQ-026）：Owner v05/CR-019、baseline inventories、candidate branch 規劃、狀態分離與 errata；原始上游無 diff、baseline tag 不動、現行測試不倒退 |
| T29 | T28 | LOCAL_TESTED（R2-P1/REQ-027）：vNext contracts/profile/migration、legacy route 保留；schema 負測與舊 SQLite migration 成功 |
| T30 | T29 | LOCAL_TESTED（R2-P2/REQ-028）：Codex Native Goal/Plan raw parser、NativeBindingReceipt、evidence_class/freshness；fixture 不得充當 strict；無真 raw 只 LIMITED/BLOCKED |
| T31 | T29 | LOCAL_TESTED（R2-P2/REQ-029）：GoalBinding、append-only PlanRevision、CAS、supersede、invalidation；每 mission ≤1 ACTIVE，舊版 immutable，過期拒 |
| T32 | T30;T31 | LOCAL_TESTED（R2-P3/REQ-030）：ExecutionGrant/LaneLease/verify-grant、PA strict execute gate、cross-store UNKNOWN/reconcile；DENY/過期/撤銷/錯 scope exit2 零效果 |
| T33 | T32 | LOCAL_TESTED（R2-P4/REQ-031）：DispatchTicket/HostEventVerification/DelegationReceipt、≥2 native child IDs/time overlap/2 disjoint worktrees/Main merge/regression；threads/sequential 拒 |
| T34 | T33 | LOCAL_TESTED（R2-P5/REQ-032）：bounded L3、effect_id/attempt_id、AcceptanceReceipt、telemetry UNKNOWN、budget/no-progress、故障注入；UNKNOWN 不重送、NOT_APPLIED 一次 |
| T35 | T32 | LOCAL_TESTED（R2-P6/REQ-033）：CKRS v0.5 request/handoff/hash binding、task input_digest 引用、0.6.x 拒；結構完整≠語義品質 |
| T36 | T34;T35 | LOCAL_TESTED（R2-P7/REQ-034）：PA assure/deliver/install/rollback receipts、fresh ReviewerReceipt、AESIntegrationEvidenceManifest、完整跨核 E2E；缺件/tamper/self-review 拒 |
| T37 | T36 | IMPLEMENTED_LOCAL_TESTED（R2-P7-PG/REQ-035）：Owner 明示 Promotion Gate 前不得改 main pin/lock/tag/identity；enforcement matrix、claim ceiling、HOLD/license/release 不變 |
| T38 | T28;T37 | IMPLEMENTED_LOCAL_TESTED（R2-P8/REQ-036）：OIRP/AIKD/SBB/RCA/CEE/CI hardened 各自 CR、可選不阻塞核心；不得新增第五 plugin/runtime/entry/required check；完成後仍不改 HOLD/license/release |
| T39 | T38 | AUTHORIZED_NOW（REQ-037）：AMBP r8 主用＋可執行施工、CR-AES-025、基線凍結、P8 runtime implemented local tested |
| T40 | T39 | PASS_TESTED（REQ-045）：CKRS 兩紅修復、strict guard 接入 exporter、request/plan/task binding、tree pin 對帳 |
| T41 | T39 | PASS_TESTED（REQ-038）：同 DB goal binding adoption、binding_json NULL、activation 單一權威；same-DB E2E |
| T42 | T39 | PASS_TESTED（REQ-037）：Adaptive Routing need/risk→M0–M4；無 host 不升 M3 |
| T43 | T41 | PASS_TESTED（REQ-039/040）：OIRP＋AIKD executable runtime 與負測 |
| T44 | T43 | PASS_TESTED（REQ-041）：CEE DESCRIPTIVE_ONLY、退役 claim 拒、evidence verification 加嚴 |
| T45 | T39 | PASS_TESTED（REQ-042/043）：SBB 狀態機＋RCA Specialist runtime 與 agent config |
| T46 | T41;T43;T44;T45 | PASS_TESTED（REQ-044）：strict gate/Assure/Deliver/evidence 加嚴；trusted root/DB/ACL/fencing |
| T47 | T46 | PASS_TESTED（REQ-046）：host raw export、真實 host probe、local lanes receipts、hash-pinned CI candidate |
| T48 | T46;T47 | PASS_TESTED（REQ-046）：整合 dogfood T-G28、recompile、fresh review、manifest/secret scan |
| T49 | T48 | PASS_TESTED（REQ-037/047）：AMBP r8、plugin-dist runtime 同步、lock/profile/bundle、secret scan 0 |
| T50 | T49 | PASS_TESTED（REQ-046/047）：版本化 promotion／安裝回讀與工具鏈掛載驗證 |
| T51 | T50 | PASS_TESTED（REQ-048）：R2-P8 remediation 全量回歸、dogfood、fresh review、install/readback、GitHub push |
| T52 | T51 | PASS_TESTED（REQ-049）：DOP purpose/nonblocking profile＋governance_route 正負測 |
| T53 | T52 | PASS_TESTED（REQ-049）：advisory 非阻斷、安全仍阻、REPAIR_INTERNAL/DEGRADE_SCOPED_LIMITED |
| T54 | T52 | PASS_TESTED（REQ-050）：RCC universe/lineage exact-set；孤兒/cycle/降級拒 |
| T55 | T54 | PASS_TESTED（REQ-051）：closure CLI project/verify/summary 正負測 |
| T56 | T54 | PASS_TESTED（REQ-052）：TRC obligation 15 欄位/deadline/狀態分離；SBB 零副作用 |
| T57 | T56 | PASS_TESTED（REQ-053）：tools project/verify CLI；UNRESOLVED pin/orphan/unqualified 拒 |
| T58 | T55,T57 | PASS_TESTED（REQ-054）：14 能力路由四狀態；triggered 未調用/orphan/未考慮拒 |
| T59 | T58 | PASS_TESTED（REQ-055）：EDL Tier B 真缺陷 same-task red→green；動態 metadata；REJECTED 負測 |
| T60 | T52,T58 | PASS_TESTED（REQ-056）：CI pinned sibling/hash-locked/root harness；native missing 負測；ruleset 不變 |
| T61 | T55,T56 | PASS_TESTED（REQ-057）：closure_preflight positive STRUCTURAL_PASS_ONLY；4 負測 FAIL_CLOSED exit1 |
| T62 | T55 | PASS_TESTED（REQ-058）：Owner summary；缺值 NOT_MEASURED、不填零 |
| T63 | T58,T62 | DOC_CONTRACT_TESTED（REQ-059）：具名工具/選型/工作流矩陣；防降級/退役 claim 檢查 |
| T64 | T53,T57,T58,T59,T60,T61,T62,T63 | PASS_TESTED（REQ-060）：AMBP r9 四 PACK/bundle/OpenSpec/CR-AES-026/AC-78..97；版本 0.8.0；PLANNED=0 |
| T65 | T64 | PASS_TESTED（REQ-060）：plugin-dist runtime/profile/lock/bundle 同步；verify_bundle digest 一致 |
| T66 | T65 | PASS_TESTED（REQ-060）：release ZIP v0.8.0、manifest/secret scan/install readback |
| T67 | T64,T65 | PASS_TESTED（REQ-060）：AES/PA/CKRS 全量回歸＋Tier A dogfood＋EDL＋closure preflight raw |
| T68 | T67 | PASS_TESTED（REQ-060）：r9 自檢（破壞性缺漏/來源反向/整合回歸/飄移/覆蓋/防降級/可行/治理） |
| T69 | T66,T68 | PASS_TESTED（REQ-060）：commit/push/tag v0.8.0/remote readback；歷史 bytes 不改寫 |
| T70 | T69 | PASS_TESTED（REQ-061）：OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/Node 24.24.0/zizmor 1.33.1 實際安裝＋版本探針 |
| T71 | T70 | PASS_TESTED（REQ-062）：qualify_toolchain_r10.py 執行 8 工具真實命令並產生 ACTIVE TRC receipts |
| T72 | T69 | PASS_TESTED（REQ-063）：D1 closure strict plan_revision/contract_digest/mission identity 修補 |
| T73 | T69 | PASS_TESTED（REQ-064）：D2 tools project canonical sources.json DAG 與逗號/分號解析修補 |
| T74 | T72,T73 | PASS_TESTED（REQ-067）：真實缺陷 D1/D2 red→修補→同 oracle 綠 EDL Tier B 報告 |
| T75 | T71,T72,T73 | PASS_TESTED（REQ-065）：loop audit|status 整合 RCC/TRC/JIT/EDL/DOP fail-closed |
| T76 | T75 | PASS_TESTED（REQ-066）：14 能力 JIT routing decisions 全量具名並由 loop audit 驗證 |
| T77 | T76 | PASS_TESTED（REQ-068）：DOP purpose/nonblocking 強制、owner_decision_required=[]、optional 非阻斷 |
| T78 | T71,T77 | DOC_CONTRACT_TESTED（REQ-069）：r10 具名工具矩陣、無候選/缺口詞樣、防降級 |
| T79 | T74,T75,T76,T77,T78 | PASS_TESTED（REQ-070）：AMBP r10 sources/四 Blueprint/OpenSpec/CR-027/auth r12/bundle 重編 |
| T80 | T79 | PASS_TESTED（REQ-070）：版本 0.9.0/r10 profile/lock/plugin-dist/release zip 同步 |
| T81 | T80 | PASS_TESTED（REQ-071）：r10 evidence（toolchain/EDL/loop audit/pytest/secret scan/install probe/release receipt/self-check） |
| T82 | T74,T81 | PASS_TESTED（REQ-071）：AES full pytest＋PA/CKRS 回歸＋CI 同 SHA success |
| T83 | T82 | PASS_TESTED（REQ-072）：commit/push/tag v0.9.0/Release/readback；歷史 r9/舊 tags bytes 保留 |
| T84 | T83 | PASS_TESTED（REQ-077）：8 工具真實 probe＋下游 consumer receipts；qualification 與 consumption 分離 |
| T85 | T84 | PASS_TESTED（REQ-073,REQ-074）：generic FSOC/lineage/Oracle Lock/scope preservation |
| T86 | T84 | PASS_TESTED（REQ-076,REQ-077）：verified execution ledger + FSAR review + 真消費 |
| T87 | T85 | PASS_TESTED（REQ-075）：TASK/PHASE/MISSION 分離、CAS、idempotent full-scope terminal gate |
| T88 | T84 | PASS_TESTED（REQ-077）：derived trigger + strict JIT 檔案/kind/digest/consumer 驗證 |
| T89 | T85 | PASS_TESTED（REQ-078）：SBB decision records、fit-gap、consumer task、rollback |
| T90 | T89 | PASS_TESTED（REQ-078,REQ-087）：Compiler PACK03 消費 SBB decision_id/output_digest；單核雙入口 |
| T91 | T85 | PASS_TESTED（REQ-080）：structural projection 隔離、generic IDs、can_accept_mission=false |
| T92 | T87 | PASS_TESTED（REQ-079）：remaining outcomes、next ready tasks、phase open、bounded counters |
| T93 | T84 | PASS_TESTED（REQ-081）：D3/D4 red→修補→same oracle 機械比對 report；動態版本 |
| T94 | T86,T91 | PASS_TESTED（REQ-082）：DF-01..20 + FS/SBB 負向/正向實際測試 |
| T95 | T86 | PASS_TESTED（REQ-083,REQ-084）：FSAR role + distinct-context 全量 review |
| T96 | T85 | PASS_TESTED（REQ-085）：lineage、CR-028、auth-r13、current truth |
| T97 | T89 | DOC_CONTRACT_TESTED（REQ-086）：具名工具/技術/工作流覆蓋矩陣、防降級 |
| T98 | T90,T96 | PASS_TESTED（REQ-087）：AMBP r11 92 REQ/105 task/153 AC、四 Blueprint/OpenSpec/bundle |
| T99 | T98 | PASS_TESTED（REQ-087）：GOAL/MASTER/README/profile/plugin bindings 同步 |
| T100 | T99 | PASS_TESTED（REQ-088）：0.10.0/r11 版本、plugin runtime/scripts、release ZIP |
| T101 | T100 | PASS_TESTED（REQ-088）：manifest verify、isolated install tree match、LKG rollback |
| T102 | T93,T94,T95,T101 | PASS_TESTED（REQ-089）：full-scope runner/FSAR acceptance、loop audit STRUCTURAL_PASS_ONLY |
| T103 | T102 | PASS_TESTED（REQ-089）：AES/PA/CKRS pytest 全綠、secret scan 0 |
| T104 | T103 | PASS_TESTED（REQ-090）：commit/push/tag v0.10.0/Release/readback；歷史 tags 保留 |
| T105 | T97,T103 | PASS_TESTED（REQ-091,REQ-092）：self-check/漂移/覆蓋/非阻斷/交接完整 |
| T106 | T105 | PASS_TESTED（REQ-093,REQ-094,REQ-095）：FSOC v2 full universe/authority/parent/CR/Oracle mapping/metric |
| T107 | T106 | PASS_TESTED（REQ-096）：full_scope_evidence registration + runner sha + unregistered reject |
| T108 | T106 | PASS_TESTED（REQ-097）：RoundGuard binding guard / no second Mission terminal |
| T109 | T106 | PASS_TESTED（REQ-098）：revise_plan revoke tickets/grants, release leases, invalidate results |
| T110 | T106 | PASS_TESTED（REQ-099）：SBB digest/fit-gap/why-reject/consumer proof |
| T111 | T106 | PASS_TESTED（REQ-100）：strict derived trigger_basis + artifact digest/kind integrity |
| T112 | T106 | PASS_TESTED（REQ-101）：TRC probe/consumer strict fields + registry errors fail closed |
| T113 | T106 | PASS_TESTED（REQ-102）：D5/D6 paired manifests, computed same_oracle, dynamic regression count |
| T114 | T113 | PASS_TESTED（REQ-103）：docs/version/AGENTS drift sync + forbidden token scan |
| T115 | T107,T110,T111,T112,T113 | PASS_TESTED（REQ-104）：AMBP r12 106/119/177 + auth r14/CR029 + bundle compile |
| T116 | T108,T109,T114,T115 | PASS_TESTED（REQ-106）：version 0.11.0/r12 profile/lock/plugin-dist/zip |
| T117 | T115 | PASS_TESTED（REQ-105,REQ-106）：full pytest + r12 evidence + loop audit + secret/install/manifest |
| T118 | T116,T117 | LOCAL_MECHANISM_TESTED（REQ-105）：full-scope runner/ledger/trusted registration/Mission Gate E2E 機制本地測試；交付 FSAR ACCEPT/finalization 由 FSAR 後 gate 寫入並以 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json 為準 |
| T119 | T118 | PENDING_REMOTE_DELIVERY（REQ-106）：commit/push/tag v0.11.0/Release/readback/CI 於交付階段執行，以 evidence/r12/remote-readback.json 為準 |
| T120 |  | source-authority-intent register；Owner chronology、衝突/撤回、role/missing 全帳 [REQ:109,125] |
| T121 |  | current capability/contract inventory；SHA tree/API/tests/ruleset/106 outcomes/7 advisory [REQ:107,125] |
| T122 |  | actual host/model/provider matrix with raw receipts or honest LIMITED boundary [REQ:122,123] |
| T123 | T120,T121,T122 | native-overlap KEEP/MERGE/EXTEND/RETIRE register 與反證 [REQ:108,114] |
| T124 | T123 | stage admission/invalidation graph；RRR→ABAR→Grant→FSAR 與 stale propagation [REQ:113,116] |
| T125 | T121,T122 | CKRS reuse/invoke/discard matrix；六能力、CLI/plugins/fallback [REQ:110] |
| T126 | T120,T125 | 45 REQ/32 drift/source semantic closure；raw/structural/semantic/JIT 四層 [REQ:110,128] |
| T127 | T126,T125 | AES-KB/PKW/Code KG 知識體系、ACL/locator、增量策略 [REQ:128] |
| T128 | T120,T124,T126 | four PACK/六 payload/Delta/domain profiles/OIRP mapping [REQ:112,116] |
| T129 | T121,T128 | shared SBB decision 與 actual dual consumer；同 decision_id/digest [REQ:111] |
| T130 | T124,T129 | Execute/Assure/Deliver plan；九閘門、TRC 消費、A1/A2 修補 [REQ:118,119] |
| T131 | T130,T125 | bounded root-cause contract；RCA R0–R3、UNKNOWN reconcile、3 rounds/2 strategies [REQ:118,123] |
| T132 | T123,T125,T127 | JIT Context/Skill/Harness applicability/composition/no-overlap [REQ:119,114] |
| T133 | T132 | qualified prefab lifecycle；version/expiry/positive-negative replay/actual consumer [REQ:119,121] |
| T134 | T124,T130,T131 | positive/negative/full-scope contracts；exact oracle/FSOC/fresh FSAR [REQ:115,126] |
| T135 | T126,T127,T129 | all SRC inventory + semantic applicability/adopt-reject；10 卷 242 SRC [REQ:110,128] |
| T136 | T122,T132,T133,T134 | CEE descriptive + cost/recovery/complexity baseline + held-out [REQ:123] |
| T137 | T128,T129,T130,T131,T133,T134,T135,T136 | one canonical research report→single AMBP handoff + fresh RRR [REQ:112,126] |
| T138 | T204 | Baseline+Migration: 106 outcomes/historical bytes preserved；v1 CR active；版本矩陣與 lineage 一致 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T139 | T138 | Thin Commander: 無第二 scheduler；deterministic routing 對非法輸入 fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |
| T140 | T139 | Native PLAN & Review: 單一 ACTIVE plan；PLAN 僅提案；fresh reviewer read-only 無 terminal [REQ:108,114,119,120,121,124,126,127,129,130] |
| T141 | T140 | Shared knowledge: raw/source hash/version/ACL/EvidenceSpan；檢索/知識路由與失效可驗 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T142 | T141 | CKRS/AIKD: 六能力+provenance/invalidation；242 語義/AIKD 缺口誠實；無假 QMD [REQ:108,114,119,120,121,124,126,127,129,130] |
| T143 | T142 | OIRP/AMBP vNext: 四 PACK/六 payload/Delta/雙向 trace/向後匯入/schema fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |
| T144 | T143 | SBB/Tool: Design Decision→TRC qualified/consumed；同 digest 雙消費者；防降級 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T145 | T144 | FDE Execute/Assure/Deliver: 真 task effect/tests/A1-A2/install/readback/rollback；UNKNOWN reconcile [REQ:108,114,119,120,121,124,126,127,129,130] |
| T146 | T145 | RCA/Recovery: 唯一 terminal、受影響失效、無重置、3 rounds/2 strategies、resume 保持 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T147 | T146 | Prefab/RSI: qualified reuse/expiry/positive-negative replay/consumer/rollback [REQ:108,114,119,120,121,124,126,127,129,130] |
| T148 | T147 | Native E2E/Full Regress: 代表任務+106 inherited closure+exact oracle+fresh FSAR；真實 host raw 或如實邊界 [REQ:108,114,119,120,121,124,126,127,129,130] |
| T149 | T148 | Packaging/Release: clean install/CI/readback/release grant/secret scan/LKG rollback [REQ:108,114,119,120,121,124,126,127,129,130] |
| T150 | T125 | version-matrix; CKRS live binding/receipt；版本 label vs bytes 一致 [REQ:107,110,119,122,123,126,128,130] |
| T151 | T150 | matched 3-arm CEE raw/provider/held-out；無 raw 保持 null/LIMITED [REQ:107,110,119,122,123,126,128,130] |
| T152 | T150 | AIKD 45 REQ/32 drift obligations ledger；disposition/反證 [REQ:107,110,119,122,123,126,128,130] |
| T153 | T152 | corpus coverage；原始 AIKD ZIP/NRTV 或明列 OPEN/HOLD；242 語義獨立 [REQ:107,110,119,122,123,126,128,130] |
| T154 | T150 | retrieval trials/ACL/raw locator；QMD 模型/能力真實 probe 或 blocked [REQ:107,110,119,122,123,126,128,130] |
| T155 | T152,T154 | context contract；來源/版本/ACL/需求/預算/consumer [REQ:107,110,119,122,123,126,128,130] |
| T156 | T150,T151,T154 | JIT state/DAG；trigger_basis、exact-set、receipt、無假冒完成 [REQ:107,110,119,122,123,126,128,130] |
| T157 | T155,T156 | prefab eval；版本/expiry/positive-negative replay/actual consumer [REQ:107,110,119,122,123,126,128,130] |
| T158 | T156 | claim ledger/evidence verification；多起源、INSUFFICIENT 保留 [REQ:107,110,119,122,123,126,128,130] |
| T159 | T156,T158 | RCA handoff/root route；R0–R3、反證、UNKNOWN [REQ:107,110,119,122,123,126,128,130] |
| T160 | T152,T154,T155,T158 | same-digest OIRP/SBB/FDE consumer receipts；RRR fresh [REQ:107,110,119,122,123,126,128,130] |
| T161 | T151,T153,T157,T159,T160 | research-handoff + fresh RRR；未全證不升 PASS [REQ:107,110,119,122,123,126,128,130] |
| T162 | T121 | Compiler capability/version/artifact source map；無未知 P0 [REQ:109,111,112,113,116,125,130] |
| T163 | T162 | 唯一 writer/plan/terminal；無第四 runtime；權限矩陣 [REQ:109,111,112,113,116,125,130] |
| T164 | T162,T163 | 全部 mandatory atom disposition；衝突 HOLD；角色/來源裁決 [REQ:109,111,112,113,116,125,130] |
| T165 | T164,T152,T158 | 原意不被 SUPPORT 升格；CKRS/RRR 同 digest consumer [REQ:109,111,112,113,116,125,130] |
| T166 | T162,T165 | 一份 SBB decision 兩消費；六級選型；無 grant 不安裝 [REQ:109,111,112,113,116,125,130] |
| T167 | T164,T165,T166 | AMBP 六 payload/Delta/immutability/受影響節點/零孤兒 [REQ:109,111,112,113,116,125,130] |
| T168 | T167 | 雙向 traceability/traceability gate；需求↔任務↔AC↔來源 [REQ:109,111,112,113,116,125,130] |
| T169 | T163,T167,T168,T155 | JIT context/skills/harness/plan；必要約束零遺失 [REQ:109,111,112,113,116,125,130] |
| T170 | T169,T157 | verified prefab lifecycle；無單次成功自升格；失效 fallback [REQ:109,111,112,113,116,125,130] |
| T171 | T169,T170,T151 | CEE descriptive；缺值 null；不作 superiority gate [REQ:109,111,112,113,116,125,130] |
| T172 | T167,T169,T158 | RRR/ABAR/FSAR 分層、fresh、stale invalidation；無自審 [REQ:109,111,112,113,116,125,130] |
| T173 | T162,T163,T164,T165,T166,T167,T168,T169,T170,T171,T172,T161 | canonical AMBP candidate + admission receipt；不直接施工 [REQ:109,111,112,113,116,125,130] |
| T174 | T121 | FDE source/version/artifact map；label vs bytes/CKRS pin 正規化 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T175 | T174,T187 | native overlap/duplicate-authority negative；真 child/worktree 或 honest boundary [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T176 | T174,T157,T172 | RCA routing contract/case studies/counterevidence；R0–R3 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T177 | T174,T188 | effect state machine/crash matrix/raw-negative；Grant/Lease/Fence [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T178 | T175,T177,T169 | task context contract/native host receipts；Task Harness [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T179 | T174,T166 | TRC qualification matrix/tools register；actual consumer/rollback [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T180 | T176,T177,T178,T179 | Execute case ledger/behavior readback；no caller self-auth [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T181 | T177,T180,T167 | Assure tracking/A1-A2 parser patch/raw attacks/tests；Oracle Lock [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T182 | T181,T192,T172 | review handoff/attacks；shared reviewer fresh/read-only/no repair [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T183 | T180,T181,T182 | delivery trace/install-readback/rollback/LKG；真入口 [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T184 | T176,T180,T183,T160 | prefab validity/CEE descriptive ledger；missing=null [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T185 | T174,T175,T176,T177,T178,T179,T180,T181,T182,T183,T184,T197,T161,T173 | canonical FDE research/engineering handoff + risk register [REQ:111,113,115,117,118,119,122,123,126,129,130] |
| T186 | T120 | authority register；exact locator/consumer/conflict disposition [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T187 | T186 | native overlap KEEP/MERGE/RETIRE register；counterevidence/consumer [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T188 | T186 | state transition/sole-terminal proof；guard/raw per edge [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T189 | T187,T188 | single plan revision/L0-L2 planning boundary；affected closure [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T190 | T186 | host matrix supported/unsupported/unknown + raw hashes or LIMITED [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T191 | T188,T190 | RRR profile；ADMITTED_FOR_AMBP/HOLD；fresh review receipt [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T192 | T188,T191 | ABAR profile 12 axes；preconstruction admission；reject FSAR substitution [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T193 | T190,T192 | FSAR/Task shared reviewer profile；global vs task/phase distinct [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T194 | T187,T189,T190 | JIT seven-duty applicability matrix/consumer receipt/retirement [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T195 | T188,T189,T193 | earliest-affected-stage graph；persist stale invalidation；preserve unaffected [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T196 | T190,T194,T195 | CEE descriptive ledger；missing telemetry=null；no superiority claim [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T197 | T186,T187,T188,T189,T190,T191,T192,T193,T194,T195,T196 | canonical report + AMBP candidate requirements + fresh global RRR [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |
| T198 | T12,T18,T26,T27,T40,T42,T88,T92,T104,T119 | baseline/source index/hash + r12 106-outcome lineage closure；authority, scope, non-goals frozen；no missing blocking [REQ:124,126,129,130] |
| T199 | T198,T137 | source reverse + six R0 integrated；all source refs/CR crosswalk present [REQ:124,126,129,130] |
| T200 | T199,T161,T173,T185,T197 | architecture/contracts/roles/tools/workpackages complete；no shrink/downgrade [REQ:124,126,129,130] |
| T201 | T200 | AMBP compiled；130 REQ/208 DAG/228 AC/bundle digest/OpenSpec two-way trace PASS [REQ:124,126,129,130] |
| T202 | T201 | all destructive/source-reverse/regression/drift/coverage/tool/feasibility/owner/E2E/unattended/conflict/blocker/link/governance audits complete with findings [REQ:124,126,129,130] |
| T203 | T202 | RCA + patch + recompile + negative/regression；blocking findings 0 or explicit HOLD [REQ:124,126,129,130] |
| T204 | T203 | fresh independent ABAR/FSAR ACCEPT on exact subject/digest；no self-review [REQ:124,126,129,130] |
| T205 | T204,T148,T149 | after E01-E12: Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E+idempotence；unattended resume/reconcile proven or honest boundary [REQ:124,126,129,130] |
| T206 | T205,T149 | full v1 engineering E01-E12 + manifest/secret scan/clean install/readback/rollback；GitHub push + remote readback verified [REQ:124,126,129,130] |
| T207 | T206 | final cleanup/hand-off；all CR_OPEN/limits/next steps recorded；no false release claim [REQ:124,126,129,130] |
| T208 | T207 | complete delivery package；state honest；single owner handoff [REQ:124,126,129,130] |
| T209 | T208 | Committed baseline 1d64a46/426ca61/da459e5 與 r14 bundle 4e0ae298 凍結；dirty/untracked WIP 只列吸收清單且 preflight FAIL，不給完成信用 [REQ:135,146] |
| T210 | T209 | 兩個 PA plugin build 內含 canonical src/pa_ases、runtime.json digest/version/build revision、完整 entrypoint；deterministic LF ZIP；installed-only 載入成功 [REQ:131,140] |
| T211 | T210 | Production CLI/chain/compile 路徑委派 canonical *_v1 modules 並以 compiler_v1 做六 payload 驗證；舊影子模型移除或 deprecated，import-graph/receipt 可證 [REQ:134] |
| T212 | T210,T211 | Installed package/entrypoint metadata、release receipt、artifact tests 與 PA status docs 證明無 workspace import 且 v1 module 完整；版本/hash 與證據一致 [REQ:131,140,142,143] |
| T213 | T209 | CKRS production CLI 註冊並消費 knowledge_v1；runtime __version__ 與 plugin.json 0.8.0 一致；stale 0.6 斷言移除，version/capabilities 測試通過 [REQ:133] |
| T214 | T213 | CKRS child builder 產生 unversioned canonical ZIP + deterministic manifest/receipt/report；runtime __version__=0.8.0；receipt 綁 source_commit/source_tree/release_tag v0.8.0/plugin_tree_sha256/plugin_manifest_sha256/release_artifact{path,sha256,bytes}；解壓 tree 與 plugin-dist LF policy 一致；install probe 使用 archive；CKRS status docs/VERSION 同步 [REQ:133,140,142] |
| T215 | T211,T212,T214 | 取得另行 Owner release grant 後從 child repo push 新 commit/immutable namespaced tags/Release assets，並以真實 git ls-remote 與實際 asset bytes 寫入 AES/evidence/r16/remote 與 remote-readback；未取得 grant 時只寫明示 HOLD_NO_RELEASE receipt，不得宣稱 published [REQ:141] |
| T216 | T209 | Lock-pinned deterministic resolver 拒絕 stale 0.6/metadata/invalid env/ambiguous/corrupt root 與 ambient site-packages；同內容多 copy 可接受，正反/audit 測試通過 [REQ:132] |
| T217 | T210,T216 | binding/doctor 讀實際 installed cache/marketplace，驗 child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata/tampered fail-closed，最多 DEVELOPMENT_ONLY [REQ:138] |
| T218 | T209 | r14 130/208/228 snapshot 全保留且不改；active root DAG 歷史 T138-T149 收斂為 closure-only scope（指向 AMBP/r16/legacy-closure），additive r16 T209-T225 無 broad/overlap/owner-mix、明列 v1/tests、無 orphan；root/r16 active mirror 同步；overlap/越界 checker fail-closed [REQ:135,137] |
| T219 | T218,T211,T212,T213,T214,T215 | Append CR-INNER-CHAIN-CLOSURE-01 與 CR-CLOSURE-AMENDMENT-R16.tsv 指向存在 child canonical module/test/receipt、無 AES facade；MIRROR-SYNC 記錄 immutable r14 baseline+diffs 與 active root/r16 hash pairs；root/r16 README/CR 同步且不修改 r14 任何檔案 [REQ:136,137,142] |
| T220 | T209,T218 | ADR/matrix/OWNERSHIP-BOUNDARY.json/capability-placement.json 明定 CEE/JIT/prefab 與六個 child capability 的單一 owner/consumer/import boundary；tests 拒 duplicate/unowned import [REQ:144] |
| T221 | T210,T211,T213,T214,T216,T217,T220,T212,T215,T222 | Fail-closed release gate 檢查四元件 commit/tag/runtime/substance diff/consumer/tests/packages/install/readback；AES-only、version-only、cache-only、dirty WIP、self-report bypass 全 BLOCK [REQ:145] |
| T222 | T210,T211,T212,T213,T214,T215,T216,T217 | Clean temp HOME/non-workspace cwd 安裝四 artifact，執行 AES facades 與 CKRS/PA production CLIs，loaded paths 僅 installed root；missing/stale/tampered fail [REQ:139,131,132,133,134,138,140,141] |
| T223 | T209,T210,T211,T212,T213,T214,T216,T217,T218,T219,T220,T221,T222 | Required suite 覆蓋 16 REQ；committed HEAD baseline RED、fixed fixture GREEN、negative mutants FAIL；含 stale cache/missing PA/duplicate model/wide scope/mirror/docs drift/dirty WIP/self-report [REQ:143] |
| T224 | T215,T218,T219,T222 | AES 現行 docs 與 errata 同步 canonical v1/packaging/installed/版本/限制及 TEST_ENV_ONLY 邊界；CKRS/PA docs 已由 T214/T212 更新；不以 WIP/版本字串宣稱完成，歷史 bytes 不改 [REQ:142] |
| T225 | T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224,T235,T236,T237,T238 | Clean-branch 全量 replay：all AC pass、child suites/receipts/install/remote gate 齊全或明示 HOLD_NO_RELEASE；dirty WIP/missing grant 卻宣稱發布必 BLOCK；final receipt 由獨立 receiver/PA consume 可重算並標 TEST_ENV_ONLY [REQ:139,143,145,146] |
| T226 | T209,T211,T143,T144,T145,T162,T163,T164,T165,T166,T167,T168,T169,T170,T171,T172,T173,T174,T175,T176,T178,T180,T183,T185 | PA OIRP 新增 trusted-pin 驗證入帳：IntentAnchor 全欄位、外部 evidence sha/locator/session/turn/speaker/quote 重算、required locators 覆蓋、append-only digest 與 legacy 降級；self-consistent forged evidence、偽造 Owner explicit 與缺少 current locator fail-closed；輸出 named errors 與 TEST_ENV_ONLY receipt [REQ:147] |
| T227 | T211,T226 | 新增 IntentAtom/IntentProjection 與 loss ledger validator；PRESERVED 必須精確等於 quote 按序串接，非 PRESERVED 必備 loss_descriptor、完整 drift_codes、Owner authority 與 semantic review；compiler PACK01/02 保留全原文並附 atom/projection 對應；legacy 無 ledger 僅 read-only [REQ:148] |
| T228 | T226,T227,T143,T162,T163,T164,T165,T167,T168,T169,T170,T171,T172,T173,T211 | compiler_v1.validate_bundle_v1 驗 ledger ref/digest 與 PACK01/02 projection coverage；新增 semantic_delta 比對 requirements/AC/turns/non_goals/atoms/projections，same-ID 語意改寫、缺 task/AC mapping、affected cases empty 均 named fail；REVISE 必須重編並記錄 base/new digest [REQ:148,149] |
| T229 | T227,T03,T06,T14,T21,T24,T29,T31,T41,T42,T52,T109,T139,T140,T163,T175,T188,T189,T195 | validate_goal_card 強制 ledger digest、projection id 與 objective exact text；PlanRevision/TaskSpec 保存 ledger/projection/delta digest 與 stale 化；ResearchRequest 需 projection 或明示 derived_from 加 loss/authority；缺欄位 fail 或 legacy only [REQ:150] |
| T230 | T213,T227,T141,T142,T150,T151,T152,T153,T154,T155,T156,T157,T158,T159,T160,T161 | CKRS production knowledge CLI/knowledge_v1/r5_contracts 消費 PA ledger JSON schema；quote/span/sha 對 raw bytes fail-closed；semantic_pass 不由結構或 caller flag 強制 true，保留 NOT_PERFORMED/INSUFFICIENT 與 basis；store append-only 防覆寫、跨 process 可讀、無 import PA [REQ:152] |
| T231 | T217,T226,T228,T229,T06,T09,T15,T21,T22,T29,T35,T55,T57,T58,T73,T75,T85,T86,T89,T92,T106,T107,T110,T138,T139,T140,T148,T152,T156,T159,T161,T172,T178,T182,T186,T188,T189,T191,T192,T193,T194,T195,T197,T204,T205 | full_scope/stages_v1/cli/research_adapter 綁 intent ledger 並新增 Review intent_fidelity 軸、doctor VALID/UNVERIFIED_LEGACY/FAIL、HandoffIntentCapsule 自足驗證；link-only、capsule mismatch、orphan MUST 全 fail；legacy 不得產生新 ACCEPTED [REQ:150,151] |
| T232 | T226,T227,T228,T230,T234,T09,T18,T21,T26,T27,T29,T38,T41,T42,T53,T55,T57,T58,T59,T60,T61,T62,T67,T72,T73,T75,T76,T77,T82,T103,T117 | 建立 required intent-fidelity regression suite 與 fixtures：覆蓋 6 baseline RED probes、19 exact-error-set mutants、owner-authorized lossy positive control 與 verified roundtrip positive；新增 147/148/149/152/153/155 的 v1 positive/negative tests，0 skip，不改 Oracle；baseline 仍 RED、fixed fixture GREEN [REQ:147,148,149,152,153,155] |
| T233 | T229,T231,T232 | installed-only clean HOME/non-workspace E2E：四 artifact 安裝、AES facade/PA/CKRS CLI、intent roundtrip 到 handoff 新 session 讀回、loaded __file__ 皆 installed root；r14/r15 legacy 僅 UNVERIFIED_LEGACY/HOLD，不改歷史；無 grant 為 HOLD_NO_RELEASE；receipt TEST_ENV_ONLY [REQ:154] |
| T234 | T226,T227,T228,T211 | PA intent schema 相容矩陣四格與 migration command/receipt；缺 raw evidence 只 CANDIDATE_MIGRATED_NEEDS_OWNER/UNVERIFIED_LEGACY；old reader 標 intent_binding_ignored=true 並降 ceiling；migration roundtrip 與 rollback 驗證 baseline RED/fixed GREEN [REQ:155] |
| T235 | T230,T232,T233,T234,T21,T29,T107,T140,T188,T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224 | Owner decision/freeze provenance 與 15 類 final audit：治理欄位分離 Owner explicit、AI proposal、reviewer inference，lossy/freeze/release 需 Owner decision；衝突、重複 authority、未知 owner 須 HOLD；final audit 覆蓋 10 REQ→task→workstream→3 AC 與 15 類自檢、r14/r15 immutability、planned status 誠實，輸出可重算 receipt [REQ:156 + r16 final audit] |
| T236 | T235 | 建立 additive AMBP r17：r14/r16 immutable、r17 revision/refs/10 Owner anchors、r16 RCA/plan/CR 證據整合、12→21 drift 修正、r17 authorization/CR whitelist、R17-MIRROR-SYNC 與完整 159/238/315 血緣；原 156/235/306 與 78 planned AC 不改寫。 [REQ:158,159] |
| T237 | T236 | validate_r17.py 以 r14/r16 tree pins、evidence/source/attachments hashes、trusted anchor pin、bundle metadata parity、oracle exact case parity、全需求 trace parity 關閉 6 個 false-green；negative mutants 覆蓋全部新拒絕路徑；pytest 正反 audit 實際通過。 [REQ:157] |
| T238 | T237 | 完成 fresh independent review ACCEPT 0 blocking、secret scan 0、canonical deliverable/manifest、push ambp-r17-20261225 與 git ls-remote/remote bytes readback；無 release grant 明示 HOLD_NO_RELEASE。 [REQ:159] |
| T239 |  | Current-truth pointer and fenced archive cutover — new session reading CURRENT.json resolves to exact r20 or newer release in ≤1 hop | active root files remain byte-identical before/after pointer addition | archive dry-run lists 0 unresolved references and 0 active writers; evidence-backed receipt; full-scope, no scope reduction |
| T240 | T239 | Convergence telemetry baseline and ledger — baseline receipt has wall/phase/tool/blocking/cache fields with formulas and source hashes | replay of 2026-12-26 S0/S2/S3 reproduces declared metrics within documented projection rules | schema rejects pre-filled PASS or fabricated telemetry; evidence-backed receipt; full-scope, no scope reduction |
| T241 |  | Additive read-only negative validator wrapper (r20 untouched) — pre/post r20 tree digest and validate_r20.py PASS identical | running new wrapper leaves AES git status and sealed R20-NEGATIVE-TESTS.json byte-identical | two runs yield identical payload digest; missing/unwritable out fails before mutants; evidence-backed receipt; full-scope, no scope reduction |
| T242 |  | Close CI/release-gate enforcement gaps — CI collect log lists tests/ and v1/tests counts | gate negative: subject mutated without fresh FSAR ⇒ DENY | current v1.1.2 release evidence remains reproducible; evidence-backed receipt; full-scope, no scope reduction |
| T243 | T240 | Executable evidence dependency graph — every one of 87 r20 cases has an owner file set or explicit UNKNOWN | removing any case, changing oracle, or adding unmapped source escalates to FULL | explain output lists selected/excluded case IDs and reasons; evidence-backed receipt; full-scope, no scope reduction |
| T244 | T243 | Content-addressed deterministic receipt reuse — oracle/test/assertion/fixture/helper/scope/toolchain/runner/platform/Python/dependency/env tamper each invalidates key | CRLF/BOM-only variant invalidates raw cache key and raw pin, while separate semantic index may match | content/tool/policy tamper invalidates key; corrupted/missing cache reruns | cache-hit receipt cannot substitute for final FSAR; evidence-backed receipt; full-scope, no scope reduction |
| T245 | T243;T244;T242 | Tiered gate router with shadow mode and full backstop — shadow comparisons show false-negative rate per severity | all historical high-severity cases replayed before enable | tier & reason visible in every gate receipt | per-tier negative tests cover unknown graph, critical path, shipped artifact; evidence-backed receipt; full-scope, no scope reduction |
| T246 | T244 | Incremental Merkle manifest with full reconcile — delta update equals full rebuild digest on same tree | missing/unlisted/duplicate/tamper mutations rejected | full release verify still scans 100% leaves; evidence-backed receipt; full-scope, no scope reduction |
| T247 | T240 | Historical-hole replay corpus v1 — 100% high-severity recall and 0 false accept on frozen corpus | each case has immutable source hash and expected verdict | pass^k and false-completion fields defined before shadow; evidence-backed receipt; full-scope, no scope reduction |
| T248 | T245;T247 | Shadow router calibration and full backstop gate — shadow report lists per-tier disagreements by severity | zero high-severity false negative and replay recall 100% | Owner approval receipt exists before any non-full skip; evidence-backed receipt; full-scope, no scope reduction |
| T249 | T243 | Closed schemas and typed validator generation — positive fixtures pass, missing/extra/wrong-type/foreign-key fail | round-trip generated tests agree on all existing contract fixtures | mutation of schema produces deterministic rejection diff; evidence-backed receipt; full-scope, no scope reduction |
| T250 | T240;T249 | Failure-family registry and circuit breaker — two consecutive blocking observations of same family trigger escalate | unrelated family doesn't inherit count | resolved family resets only with regression receipt; evidence-backed receipt; full-scope, no scope reduction |
| T251 | T249 | Severity policy with protected floor — mutation tests downgrade style→allowed, protected→blocking | all advisory downgrade records include policy/version/reason | FSAR schema validates qualifying findings, not just blocking boolean; evidence-backed receipt; full-scope, no scope reduction |
| T252 | T249;T247 | Property/fuzz invariants with curated promotion — property suite finds seeded counterexample | counterexample stored and replayed deterministically | no false blocking from uncurated generated test; evidence-backed receipt; full-scope, no scope reduction |
| T253 | T245;T240 | Chore lane and post-closeout scope fence — post-closeout chore consumes no new product revision | new goal requires owner/authorized turn receipt | shipped-doc edit classified PRODUCT_CHANGE; evidence-backed receipt; full-scope, no scope reduction |
| T254 | T242;T253 | Gate-emitted claim receipts and document references — unbacked/mismatched/subject-mismatch structured claim rejected | narrative text with 'release' not falsely blocked | receipt changes after seal require new revision; evidence-backed receipt; full-scope, no scope reduction |
| T255 | T242 | Finding registry set reconciliation and disposition proof — drop/add/duplicate/unknown disposition mutations fail | r20 register passes set reconciliation only if per-row proof added in additive view; original bytes unchanged | count cannot compensate for mismatch; evidence-backed receipt; full-scope, no scope reduction |
| T256 | T240 | Model capability admission and isolated A/B — A/B protocol/seed/task set frozen before run | results include correctness, wall, turns, false completion, token/cache breakdown | reversible profile switch to current path; evidence-backed receipt; full-scope, no scope reduction |
| T257 | T240 | Self-explaining CLI with examples and error catalog — each command has help+example+error mapping | smoke runs examples and checks exit code | new session reaches valid invocation without reading runtime source; evidence-backed receipt; full-scope, no scope reduction |
| T258 | T240 | CKRS evidence bridge and U1 single-channel decision — A sample intent ledger passes CKRS validate-ledger through AES entry | duplicate body bytes drop only for new, non-historical, non-pinned evidence while refs resolve | r14-r20 sealed tree hashes unchanged; channel status + operator-fed ratio shown; evidence-backed receipt; full-scope, no scope reduction |
| T259 | T240 | Lane slice and compact return contract — pilot compares total input tokens, wall, calls, quality against baseline | all lane outputs conform to return schema and locators resolve | compaction record explains kept/dropped facts; evidence-backed receipt; full-scope, no scope reduction |
| T260 | T242;T255 | Governance execution receipts and reduced-friction wrapper — node without artifact rejects DONE | empty/renamed/tampered artifact fails verify | one command path completes one bounded step in sample workflow; evidence-backed receipt; full-scope, no scope reduction |
| T261 | T240;T249 | Dynamic Harness: compiled RuntimePolicyEnvelope and host action gate — out-of-envelope tool/arg/path/egress attempts have 0 side effects and a decision receipt | child expansion attempt denied; stale policy/schema digest denied; timeout/unknown tool denied | effective surface digest deterministic; HOST_NOT_ENFORCEABLE never counted as enforced closure; evidence-backed receipt; full-scope, no scope reduction |
| T262 | T240;T249;T252 | Runtime Feedback Loop: deterministic receipt-first feedback packet — malformed/duplicate/unknown/missing digest/NaN/timeout yields not-PASS; judge-only creates 0 PASS | generated fail stays PROPOSED until clean reproduce + independent oracle; target PASS plus old regression FAIL -> PARTIAL_SUCCESS_REGRESSION | residual schema missing tolerance rejected; feedback packet references verified digest and next action; evidence-backed receipt; full-scope, no scope reduction |
| T263 | T240;T250 | Stopping Rules: pre-sealed policy, dual-track termination, budget reservation and escalation — third same-family patch denied; repeated signature routes strategy switch then stops without ACCEPTED | over-budget call denied before dispatch; unknown effect retry denied; budget telemetry missing not zero | ACCEPTED requires acceptance digest; degrade never accepted; escalation receipt produced for exhausted/unknown/host-blocked states; evidence-backed receipt; full-scope, no scope reduction |
| T264 | T242 | Three-site release and legacy verification matrix — same matrix passes on each reachable site; unavailable site marked NOT_VERIFIED | rollback dry-run receipt exists | identical failing test cannot be hidden by version bump; evidence-backed receipt; full-scope, no scope reduction |
| T265 | T242 | Host-neutral adapter contract and no-Codex conformance test — no-codex environment completes read-only plan + doctor + sample loop | adapter conformance suite passes for Codex and fake second host | host receipt names adapter/version, not host binary path; evidence-backed receipt; full-scope, no scope reduction |
| T266 | T247;T256 | Private eval, pass^k, false-completion and semantic mutants — baseline and candidate scored on identical frozen tasks | false-completion reported separately from pass^k | mutant survival and confidence intervals included; evidence-backed receipt; full-scope, no scope reduction |
| T267 | T239 | Safe hygiene index; no tracked-history dedupe — inventory shows protected vs candidate classes | dry-run delete list has zero tracked/historical paths | post-cleanup pinned fixtures still verify; evidence-backed receipt; full-scope, no scope reduction |
| T268 |  | 政策包正本與 additive pin（OWNER_POLICY.lock.json） — pin digest equals shipped draft bytes | r20 validator still PASS after additive pin | task write to policy path -> FB-01 FORBID receipt; evidence-backed receipt; full-scope, no scope reduction |
| T269 | T268 | AES_POLICY_DECISION_V1 收據型別、hash 鏈與 additive tables — tamper detection tests (digest/chain/seq/decision_id) | deterministic replay equality | no credentials/thoughts in receipt; evidence-backed receipt; full-scope, no scope reduction |
| T270 | T268;T269 | PDP 模組（純函式封閉查表）＋property/fuzz suite — prototype 38 tests ported and green | no unknown field accepted | unknown action -> ESCALATE POLICY_NOT_COVERED owner_facing | pdp_wall_ns measured O(1) table lookup; evidence-backed receipt; full-scope, no scope reduction |
| T271 | T269;T270 | ticket/grant 綁 policy_pack_digest 與 decision_id；verify_grant 三態以上路由 — negative: stale policy_digest grant -> DENY | negative: ticket without decision_id -> reject | receipt fields survive PA gate digest recomputation; evidence-backed receipt; full-scope, no scope reduction |
| T272 | T271 | PA-ASES gate 契約與 effects_v2.begin_effect 驗證接線 — three-phase exit/deny matrix tested | fail-closed on gate crash/timeout | no silent allow on unknown verdict; evidence-backed receipt; full-scope, no scope reduction |
| T273 | T269;T271 | record_result / verify_accept / CLOSEOUT 政策收據與治理執行率 — negative: pure JSON result without decision_id -> reject | claim without gate receipt -> FB-09 | closeout shows exercised vs mounted governance; evidence-backed receipt; full-scope, no scope reduction |
| T274 | T269 | 預算帳本（單次/累計/rolling 24h、多單位、防拆單、先預留後結算） — split-by-rename/subagent still aggregates | unknown cost reserves conservatively | overrun produces owner-facing proposed clause and zero further side effects; evidence-backed receipt; full-scope, no scope reduction |
| T275 | T269 | family breaker / protected severity floor / settled-loop 偵測 — 2nd same-family blocking -> ESCALATE_REQUIRE_RCA_AND_CLASS_FIX | protected downgrade attempts rejected | fixed round cap not the only stop signal; evidence-backed receipt; full-scope, no scope reduction |
| T276 | T270;T275 | 修憲 pipeline（RELAX/TIGHTEN/CLARIFY、guardian review、回放、生效五條件、revert） — relax without guardian+replay+notice rejected | tighten/clarify auto after guardian+replay | revert restores previous signed digest and invalidates old grants; evidence-backed receipt; full-scope, no scope reduction |
| T277 | T271 | 宿主 PEP 能力宣告與 fail-closed hook 契約 — claim without enforcement evidence downgraded | hook fault tests deny | no reliance on model self-report; evidence-backed receipt; full-scope, no scope reduction |
| T278 | T270 | shadow_pdp（audit-only）與 PP-GS golden set 種子標記/回放校準 — shadow unexplained disagreement=0 before enablement | high-severity false-allow=0 | >=30 samples or 2 release cycles, owner-visible report; evidence-backed receipt; full-scope, no scope reduction |
| T279 | T269 | convergence receipt（WP-00B）政策欄位 — recomputable from receipts | unmeasured fields null | feeds G0 calibration of caps/thresholds; evidence-backed receipt; full-scope, no scope reduction |
| T280 | T270 | CLI policy explain / 拒絕碼 / Owner 白話報告產生器 — refusal names violated argument only | plain summary contains no engineering jargon | 4 exception cards format; evidence-backed receipt; full-scope, no scope reduction |
| T281 | T268;T269;T270;T271;T272;T273;T274;T275;T276;T277;T278;T279;T280 | 獨立審查、紅隊 12+ 類與 CI differential（Cedar/OPA 可選） — 0 blocking findings | red team cases recorded with verdicts | differential engine only in CI/shadow; no runtime dependency; evidence-backed receipt; full-scope, no scope reduction |
| T282 | T239;T240;T241;T242;T264;T267;T268;T269;T270;T271;T279 | G0 foundation: current truth, telemetry, read-only validation, CI/release gate, policy pin/PDP/telemetry and safe hygiene all pass |
| T283 | T243;T244;T245;T246;T248;T278 | G1 evidence economy and shadow calibration: graph/cache/manifest/router plus policy shadow and replay corpus satisfy sealed activation predicate |
| T284 | T249;T250;T251;T252;T261;T262;T263;T274;T275;T277 | G2 convergence: closed schemas, family breaker, protected severity floor, fuzz curation, Dynamic Harness, Runtime Feedback and Stopping Rules pass |
| T285 | T253;T254;T255;T273;T276 | G3 claim/registry/amendment: gate-emitted claims, finding registry reconciliation, chore lane and policy amendment controls pass |
| T286 | T256;T257;T258;T259;T260;T272;T280;T263 | G4 link/execution: model/CLI/evidence/lane links, loop-step governance and policy runtime integration pass |
| T287 | T266;T265;T267;T281;T247;T278 | G5 value/host/policy review: private eval, host-neutral adapter, safe hygiene and full policy red-team pass |
| T288 | T282;T283;T284;T285;T286;T287 | Full implementation closure: all 43/43 source WPs implemented/tested, G0-G5 passed, zero blocking findings, full coverage and final independent review |

## 驗收

- `AC-AES-01`：version 0.7.0/2026.12.21-r8/aes-joint；profile ckrs=0.6.0＋plugin tree 6ec12a4d、三輪、early stop、resume 不重置、lanes 3/2/4、require_single_lane_reason、claim_status 僅 native_plan_e2e/formal_release；doctor 唯讀且 profile+AMBP bundle ok
- `AC-AES-02`：AMBP bundle 由 PA-ASES compile 產生；bundle.json 必需欄位、成員 SHA、bundle_digest/content_digest 全過 files_verified>=6；tamper/未申報/不安全路徑/缺成員拒絕
- `AC-AES-03`：本機工具清單 goal/spawn/send/wait/close 可用、無 plan → ok/AVAILABLE、plan_available=false、plan_mode=portable_execplan_fallback、host_authenticity_verified=false；有 plan 則 native_plan；缺必要群組 BLOCKED_HOST_CAPABILITY + missing
- `AC-AES-04`：合法 DAG deterministic topological order 與 independent_slices；cycle/unknown dep/duplicate/缺 lane/缺 scope/goal_id mismatch/bad plan_version 全拒；平行跨 lane write_scope 重疊 WRITE_SCOPE_OVERLAP；同 lane/有依賴序共享允許
- `AC-AES-05`：round1/2 FAILED→READY；ACCEPTED 需 acceptance_digest/evidence_ref 且立即 terminal；round3 FAILED→EXHAUSTED；第4次 begin exit2 TERMINAL_STATE；rounds_used 保持 3；CLI flow 一致
- `AC-AES-06`：UNKNOWN→BLOCKED_UNKNOWN 不得 reopen；stable 64-hex goal_key 必填、同 key 換 mission/binding → GOAL_KEY_CONFLICT；同 mission binding/deadline/max_rounds 不同 MISSION_BINDING_CHANGED；resume/init 不重置 rounds_used；逾期 SCOPE_EXPIRED；stale STALE_ROUND
- `AC-AES-07`：同 mission/root cause 接受 2 個 distinct strategies；重複冪等不增 count；第 3 個 distinct → STRATEGY_CAP exit2；不同 root cause 獨立
- `AC-AES-08`：APPLIED 重複 begin/complete 重用不重送；UNKNOWN 未 reconcile begin → UNKNOWN_BLOCKS_RECONCILE；空白 evidence → EVIDENCE_REQUIRED；NOT_APPLIED 恰一次 retry，之後 RETRY_EXHAUSTED；STALE_ATTEMPT；非 UNKNOWN reconcile NOT_RECONCILABLE；effect 單列與 attempt_id 記錄
- `AC-AES-09`：CEE 描述性比較：preregister/holdout/trial_cap/duplicate/provenance 驗證；完整配對輸出描述性 metrics；claim_scope 固定 DESCRIPTIVE_ONLY；不產生任何相對優勢主張或需求
- `AC-AES-10`：歷史 legacy CKRS 0.6.1 reader 僅供既有證據遷移稽核（AES_CKRS_BINDING_RECEIPT）；不是現行 active baseline、不得被 activation 接受；v0.5 現行 binding 見 AC-AES-28
- `AC-AES-11`：CKRS full lanes 2–4（1 lane LANE_COUNT）；4 lanes 分波 [3,1]；lane scope 重疊 LANE_SCOPE_OVERLAP；canonical_writer=true 拒；重複 lane_id 拒；activation M1 必須 single_lane_reason
- `AC-AES-12`：manifest build/verify roundtrip ok；tamper 偵測 hash/bytes mismatch、unlisted、missing；absolute/backslash/../: 進 unsafe_paths ok=false
- `AC-AES-13`：src/aes 無 import pa_ases/ckrs（含 from）；原始碼無寫入 PA-ASES_Workspace/CKRS_Workspace 路徑；stdlib-only；CR-AES-001..018 存在、無虛構簽章
- `AC-AES-14`：全套 v0.5 pytest 全部通過、exit0、0 failed/0 error、named skip；raw stdout/stderr/exit 存 evidence/tests/pytest-v05.txt 與 pytest-v05-receipt.json
- `AC-AES-15`：E2E summary v0.5.0 ok=true：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2 成功＋未激活 begin 拒；round3 EXHAUSTED；CKRS v0.5 binding 被 activation --ckrs-full 接受；CEE synthetic DESCRIPTIVE_ONLY；CKRS v0.5 doctor VERIFIED_READBACK；AMBP r5 bundle verify
- `AC-AES-16`：工程 LOOP log v0.5 iterations 1..N（N<=5）具名且含 execute/review/test/research/rca/repair/regression/acceptance；產品 L3 仍 ≤3、兩者分層；未完成列 partial/HOLD、不開第6次；v0.1/v0.2/v0.3 歷史 log 保留
- `AC-AES-17`：push 前 secret scan 0 findings；repo 無 token/credential/私鑰內容；憑證僅本機 helper 程序記憶體、不 echo 至 argv/log/文件
- `AC-AES-18`：shw097-team/AES remote main branch/commit/tree 與本地一致；CI 狀態按實情記錄，不冒充 required check；無網路或未 push 記 UNVERIFIED 不標 PASS
- `AC-AES-19`：activation gate：M2 缺 Goal/Plan/LaneMatrix/Host receipt → ACTIVATION_REQUIRED；DRAFT plan、bad host、bare/legacy CKRS binding 拒；M2–M4 --ckrs-full 需 v0.5 binding；M1 需 single_lane_reason；單一 active activation 衝突拒
- `AC-AES-20`：effect mission scope：所有 effect API/CLI 缺 mission_id 拒；跨 mission complete/unknown/reconcile/status → EFFECT_MISSION_MISMATCH；合法流程 APPLIED/UNKNOWN reconcile/一次重試不變
- `AC-AES-21`：CEE 硬化：prereg digest tamper 拒；holdout 未 seal 前 record 拒、未 open 前 evaluate 拒；open/evaluate 重驗 hash；holdout tamper/缺失拒；lock 衝突 STUDY_BUSY；confidence!=1-alpha 拒；pair 空白正規化重複拒；負 cost/tokens/wall 拒；synthetic claim_scope=DESCRIPTIVE_ONLY
- `AC-AES-22`：profile/scope/probe/lanes：profile 欄位竄改/缺欄 PROFILE_INVALID；scope 絕對/drive/UNC/.././別名重疊拒；probe substring 偽陽性拒、真 catalog 正測；multi-lane 缺/重複 worktree 或非法 base_commit 拒、同 base_commit 多 worktree 允許
- `AC-AES-23`：manifest：exclude 相對路徑 roundtrip；out 在 run-dir 內自我排除；duplicate/total_bytes/file_count/sha 結構 tamper 偵測；symlink/reparse 不跟隨（不支援時 skip 具名）
- `AC-AES-24`：bundle 必要成員、unique、role、安全路徑、digest、unexpected 拒；legacy ckrs_bridge 非物件 JSON/drive/traversal 拒（僅 legacy）；argparse 缺參數/未知命令/錯型別 → JSON BAD_ARGUMENTS exit2
- `AC-AES-25`：v0.5.0 E2E：host probe fixture AVAILABLE/portable fallback (no host-capability inference)；activation M2；round3 EXHAUSTED；v0.5 binding／CKRS full；CEE synthetic DESCRIPTIVE_ONLY；AMBP r5 bundle；doctor live VERIFIED_READBACK
- `AC-AES-26`：最終 v0.5 交付：pytest raw、fresh review 0 P0/P1、secret scan 0、commit/push readback、clean clone 同 digest、DELIVERY-MANIFEST 驗證 PASS、工程 LOOP ≤5、可選待辦邊界保留
- `AC-AES-27`：P-1：AES-PA-ASES tree 54b886d 與 AES-CKRS tree b48c570/plugin tree 6fbabda 相符；新 clone 無 origin；plugin identity/上游檔案未改；SHA inventory 完整
- `AC-AES-28`：CKRS v0.6.0：profile 0.6.0＋tree 6ec12a4d；bind-ckrs 對 fresh run 成功、tamper/legacy artifact/unlisted/manifest-O6 拒；doctor --ckrs-root 只在 name/version/tree/runtime_dependency 全符才 VERIFIED_READBACK
- `AC-AES-29`：GoalKey：同 goal_key 換 mission_id 被 GOAL_KEY_CONFLICT 拒；既有 mission 三輪狀態不可重置或擴張。
- `AC-AES-30`：缺 acceptance_digest/evidence_ref → ACCEPTANCE_EVIDENCE_REQUIRED 且保持 IN_FLIGHT；齊備才 ACCEPTED 且 round 記錄綁定
- `AC-AES-31`：M2–M4 --ckrs-full 無 v0.5 binding → CKRS_BINDING_REQUIRED；M1 缺 single_lane_reason → SINGLE_LANE_JUSTIFIED_REQUIRED；M1 非物件 lane → LANES_INVALID；合規 v0.5 binding 成功
- `AC-AES-32`：非 synthetic trial 缺 telemetry_verified/raw_ref/judge_provenance → EVIDENCE_UNVERIFIED、G0 false；型別錯 record_trial 拒；synthetic 僅 DESCRIPTIVE_ONLY、evidence_provenance_verified=false
- `AC-AES-33`：sources 2026.12.21-r8（21 turns/48 REQ/51 DAG/77 AC）由 PA-ASES compile 產生 bundle/discovery，bundle/content digest 與 members 驗證 PASS；四 PACK 與 acceptance/OpenSpec 同步
- `AC-AES-34`：全套 v0.5 pytest（含 legacy 相容修正＋新 v0.5 tests）全綠；真 CKRS v0.5 run binding、PA bundle verify、activation/round/effect/reconcile、doctor live、manifest 均實際執行
- `AC-AES-35`：fresh reviewer 0 P0/P1；secret scan 0；build wheel/isolated install verify/LKG restore drill；push/remote readback/clean clone 同 digest；工程 LOOP ≤5；作品授權與可選待辦邊界保留
- `AC-AES-36`：Owner 2026-12-20 撤回前版相對優勢需求：現行 AMBP requirements/acceptance、profile claim_status、CEE result、README/AGENTS/current docs 不再要求或產生該目標；profile 不得含退役 claim key；CEE claim_scope 固定 DESCRIPTIVE_ONLY；歷史 evidence 不改寫
- `AC-AES-37`：AMBP r8 自足內嵌 P0 治理/狀態分離/副本版本升級/原始上游唯讀/可選待辦；R2-P0..R2-P8 全數實作並本地測試（TEST_ENV_ONLY）
- `AC-AES-38`：AMBP bundle PACK02/03/04 與 OpenSpec 含 vNext 契約清單、SQLite migration tables、legacy feature flag 與 fail-closed 負測設計；無第四 runtime
- `AC-AES-39`：AMBP 明定 Native Plan 是 Codex 原生能力、fixture 不得判無能力、strict 只 HOST_RAW_VERIFIED_LOCAL、COOPERATIVE 不進 strict、無 raw 才 LIMITED/BLOCKED
- `AC-AES-40`：AMBP 明定 GoalBinding/TaskSpec/PlanRevision append-only/CAS/supersede/invalidation、每 mission 一 ACTIVE、唯一活計畫權威分層
- `AC-AES-41`：AMBP 明定 AES 唯一 execution/lease 權威、ExecutionGrant/GrantVerificationReceipt/verify-grant 每次 freshness、PA subordinate checkpoint、crash UNKNOWN、strict single-lane justification
- `AC-AES-42`：AMBP 明定 DispatchTicket/HostEventEnvelope/Verification/DelegationReceipt/LaneLease、真 native 並行門檻與拒絕 threads/sequential/共享 scope/偽造 raw
- `AC-AES-43`：AMBP 明定 bounded L3、EffectAttempt 公式、AcceptanceReceipt 欄位、UNKNOWN/NOT_APPLIED 規則、telemetry UNKNOWN/null、no-progress 與故障注入
- `AC-AES-44`：AMBP 明定 CKRS v0.5 ResearchRequest/Handoff digest 清單、task input_digest 綁定、0.6.x 拒、read-only candidate handoff、結構≠語義品質
- `AC-AES-45`：AMBP 明定 PA assure/deliver/install/rollback 收據鏈、統一 manifest、fresh ReviewerReceipt 新 context/唯讀/不修補、完整 E2E 最低門檻
- `AC-AES-46`：AMBP 明定 Owner promotion 邊界、enforcement matrix、claim ceiling、CEE DESCRIPTIVE_ONLY、作品授權與外部簽章為可選待辦、退役 claim 不得恢復
- `AC-AES-47`：AMBP 明定 R2-P8 全部 runtime 已實作並通過 targeted／full test；不新增第四 plugin/runtime/scheduler；CI candidate 非 required；DoR 與防降級清單完整
- `AC-AES-48`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P0 baseline inventory/tag 未移動、原始上游 zero diff、candidate branch/version 命名與 evidence 可讀回；需 exact test node＋pytest raw；非 host E2E
- `AC-AES-49`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P1 vNext schemas/migration additive tables 建立與 legacy regression 通過、negative fixtures fail-closed；pytest raw 見 evidence/tests/pytest-v06.txt
- `AC-AES-50`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 host_adapter 對 pinned AES_HOST_RAW_ROOT 下本機合成 raw export fixture 驗 parser/NativeBindingReceipt 正負例；caller 自填或 root 外只 cooperative；非真實 Codex host raw／host attestation
- `AC-AES-51`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P2 PlanRevision revision1→2 CAS 成功、舊版拒、受影響 task/下游 invalidated、多 ACTIVE 拒；本機 pytest
- `AC-AES-52`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P3 以本機 CLI/PA candidate 測試 activate→grant→verify-grant ALLOW 與 deny/過期撤銷/錯 scope 零效果；崩潰 UNKNOWN 不重送；非 host 正式 E2E
- `AC-AES-53`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P4 以授權 temp git repo 真 worktree/scope 檢查與 HostEvent/DelegationReceipt 結構測試；child IDs/timestamps 為測試 fixture，非真實 native subagent 證據；sequential/threads 拒
- `AC-AES-54`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P5 effect/recovery 故障注入：第4輪/alias/UNKNOWN/二次 retry/tamper/AcceptanceReceipt 缺件；telemetry 缺=UNKNOWN/null、no-progress 停、early stop；本機 pytest
- `AC-AES-55`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P6 以本地 CKRS v0.5 run/fixture 測 handoff digest、task input_digest 引用、0.6.x 拒；結構 binding，不宣語義品質或新 host 研究
- `AC-AES-56`：RUNTIME LOCAL STRUCTURAL PASS_TESTED（TEST_ENV_ONLY）：R2-P7 以 fixture PA assure/install receipts 與 unified manifest 結構測試 digest/tamper/self-review 拒；非實際 PA 交付鏈或正式 deliver 證據
- `AC-AES-57`：RUNTIME：Owner 明示 promotion guard；native direct 不標 strict；receipt 邊界與退役 claim 檢查 fail-closed；不改既有 tag/plugin identity
- `AC-AES-58`：RUNTIME：R2-P8 全量 runtime 已實作並通過；不新增第四 plugin/runtime/scheduler；CI 僅 candidate 非 required；作品授權、外部評測、J5／宿主簽章列可選待辦不阻斷
- `AC-AES-59`：DOC CONTRACT_TESTED：AMBP r8 主用＋可執行施工定案；sources 21 turns/48 REQ/51 DAG/77 AC 一致；CR-AES-025 與 Owner authorization r10 存在；R2-P8 IMPLEMENTED_LOCAL_TESTED 且所有 P8 runtime AC PASS_TESTED
- `AC-AES-60`：RUNTIME PASS_TESTED：同 DB plan import-native→round init→orchestrate activate→round begin→grant/result→effect→finish 全綠；goal binding adoption、binding_json NULL 具名處理、activation 單一權威
- `AC-AES-61`：RUNTIME PASS_TESTED：OIRP compiler role strict projection＋runtime；role missing 拒、AI 建議不得升 explicit、source→atom→body→REQ→case 反向閉合與 CLI
- `AC-AES-62`：RUNTIME PASS_TESTED：AIKD executable runtime；DOC-00/EEE/12-slot/body+NRTV、non-AIKD corpus、未達門檻 PARTIAL_PREVIEW、達門檻 replacement 契約
- `AC-AES-63`：RUNTIME PASS_TESTED：CEE DESCRIPTIVE_ONLY 與退役 claim 拒；evidence-verify semantic/independence/triggered challenge 加嚴並有正負測
- `AC-AES-64`：RUNTIME PASS_TESTED：SBB Named→Selected→Qualified→Active 狀態機；per-tool pin/license/smoke/exit/grant；不自動安裝；SBB-DECISIONS 輸出
- `AC-AES-65`：RUNTIME PASS_TESTED：PA fde-rca＋rca_investigator.toml；R0–R3／八責任與 minimal fix handoff；CKRS C08 可重放材料；oracle digest 不變
- `AC-AES-66`：RUNTIME PASS_TESTED：strict gate trusted root/DB/ACL/fencing；每 phase verify-grant；paases_evidence trusted expected IDs＋explicit raw root；缺件負測全拒
- `AC-AES-67`：RUNTIME PASS_TESTED：CKRS 兩紅修復；strict_guard 接入 exporter；exact ledger rows/path/manifest/extension、duplicate JSON 拒；request/brief/scope/plan/task binding；tree pin 對帳
- `AC-AES-68`：RUNTIME PASS_TESTED：host raw export→AES_HOST_RAW_ROOT、真實本機 process/git probe、M2–M4 gating；worktree/local host receipts；hash-pinned CI candidate；規則分離
- `AC-AES-69`：DOC CONTRACT_TESTED：plugin-dist/aes/runtime 與 repo 同步 r8；aes doctor 與 manifest verify 通過；secret scan 0
- `AC-AES-70`：DOC CONTRACT_TESTED：工具鏈／技術／選型／工作流／開源項目具名覆蓋矩陣存在於 AMBP r8，含 R2-P8 runtime 與可選待辦分欄
- `AC-AES-71`：DOC CONTRACT_TESTED：三藍圖追溯矩陣（I00–I11／P0–P9／C00–C10、T-G／TT／T、CR-G／CR）存在於 AMBP r8 與 evidence/r8
- `AC-AES-72`：RUNTIME PASS_TESTED：T-G28 七類整合 dogfood（greenfield/brownfield/skill/doc/bug/corpus/resume）≤3 rounds／2 strategies、fresh reviewer、raw artifacts
- `AC-AES-73`：DOC CONTRACT_TESTED：撤回相對優勢比較與 DESCRIPTIVE_ONLY 文件紀律；現行文件不含退役 claim 或優勢門檻字樣
- `AC-AES-74`：RUNTIME PASS_TESTED：paases_bridge 版本化 exact-member profile；cache/.DS_Store/未知/重複/symlink 拒；paases_evidence strict trusted expected/raw 必拒缺件
- `AC-AES-75`：RUNTIME PASS_TESTED：tree pin 對帳（v0.5.0 6fbabda baseline、0972acb candidate、remote b5a4a6a 紀錄、v0.5.2 1ba016ff、v0.6.0 6ec12a4d current）；aes doctor --ckrs-root 對正式 pin 回 ok=true
- `AC-AES-76`：DOC CONTRACT_TESTED：破壞性缺漏／來源反向／整合回歸／飄移／需求覆蓋／工具覆蓋／防降級／可行性／治理過重 自檢報告與 evidence/r8 存在
- `AC-AES-77`：RUNTIME PASS_TESTED：R2-P8 全量 runtime 實作、三 repo 全量回歸、dogfood、fresh review、manifest/secret scan、版本化 install/readback 與 GitHub push
- `AC-AES-78`：RUNTIME PASS_TESTED：profile purpose=PERSONAL_PRIVATE_COMMUNITY、nonblocking 三項、capability_routing/tool_realization 契約；load_profile 拒竄改
- `AC-AES-79`：RUNTIME PASS_TESTED：governance_route optional→ADVISORY_NONBLOCKING 不阻斷；安全/秘密/未授權公開發布/不可逆/越權→BLOCK_AFFECTED_SCOPE；內部缺陷 REPAIR_INTERNAL；宿主缺失 DEGRADE_SCOPED_LIMITED
- `AC-AES-80`：RUNTIME PASS_TESTED：closure.project_universe 全 60 REQ/69 DAG/97 AC exact-set；r8 baseline VERIFIED_SAME_OUTCOME；r9 cohort 必具 task+case；孤兒/cycle/降級 fail-closed
- `AC-AES-81`：RUNTIME PASS_TESTED：aes closure project/verify CLI；ledger PASS→STRUCTURAL_PASS_ONLY；stale subject/unmet dep/缺 raw ref/unexpected case→FAIL_CLOSED
- `AC-AES-82`：RUNTIME PASS_TESTED：TRC obligation 15 欄位與 7 policy enum；deadline 為 consumer DAG 硬依賴邊；consumer 不存在/非依賴邊被拒
- `AC-AES-83`：RUNTIME PASS_TESTED：tool realization verify 拒 UNRESOLVED/latest/mismatch pin、未 QUALIFIED/ACTIVE、缺 probe/auth/readback/install ref、consumer 未 consumed；合法 ACTIVE+consumed 通過
- `AC-AES-84`：RUNTIME PASS_TESTED：capability registry 14 具名能力；四狀態決策全覆蓋通過；未考慮能力為 defect
- `AC-AES-85`：RUNTIME PASS_TESTED：triggered+authorized 未 INVOKED→ROUTING_VIOLATION；INVOKED 缺 consumer→ORPHAN_OUTPUT；SKIPPED_BY_POLICY 未 trigger→拒；重複決策拒
- `AC-AES-86`：RUNTIME PASS_TESTED：EDL Tier B 真缺陷 before red→修補→after green、same oracle digest→IMPROVED；version/ambp_revision 動態等於現行套件而非硬編
- `AC-AES-87`：RUNTIME PASS_TESTED：EDL --no-fix 重跑仍失敗→REJECTED exit1；tokens/cost 缺值 NOT_MEASURED；不冒充 IMPROVED
- `AC-AES-88`：RUNTIME PASS_TESTED：workflows pin CKRS sibling commit、--require-hashes、doctor --ckrs-root、verify-manifest；conftest root harness＋probe fixture；不改 ruleset/required check identity
- `AC-AES-89`：RUNTIME PASS_TESTED：missing codex 負測仍 BLOCKED_HOST_CAPABILITY；contract probe fixture 不得產生 host_authenticity_verified=true；AES_CKRS_TEST_ROOT 可解析 clean-clone sibling
- `AC-AES-90`：RUNTIME PASS_TESTED：closure_preflight 合法 frozen contract+ledger→STRUCTURAL_PASS_ONLY exit0（含 native pin/element 齊備）
- `AC-AES-91`：RUNTIME PASS_TESTED：closure_preflight missing install/stale subject/unmet dependency/wrong case 四負測→FAIL_CLOSED exit1
- `AC-AES-92`：RUNTIME PASS_TESTED：Owner summary 缺值＝NOT_MEASURED、derived 比率 null、不補 0；齊備值輸出色算比率
- `AC-AES-93`：DOC CONTRACT_TESTED：TOOLCHAIN-COVERAGE.tsv 具名列出 Native/OpenSpec/mise/REA/zizmor/Promptfoo/Inspect/Ragas/TruLens/DeepEval/Temporal/LangGraph 等 disposition；無第四 runtime；CEE DESCRIPTIVE_ONLY；未恢復退役 claim
- `AC-AES-94`：RUNTIME PASS_TESTED：AMBP r9 sources/blueprint/OpenSpec/acceptance/bundle 一致（27 turns/60 REQ/69 DAG/97 AC）；PA compile 四 PACK＋bundle validate 通過
- `AC-AES-95`：RUNTIME PASS_TESTED：CR-AES-026＋Owner authorization r11＋GOAL/MASTER/README/r9 自檢存在；docs 與 acceptance 一致無 PLANNED
- `AC-AES-96`：RUNTIME PASS_TESTED：plugin-dist runtime/version 0.8.0 同步、lock/profile/bundle digest 一致、release/aes-0.8.0-plugin.zip 存在且成員同源
- `AC-AES-97`：RUNTIME PASS_TESTED：evidence/r9 自檢/回歸/EDL/dogfood/closure/release receipt 存在；歷史 r8 evidence 與舊 tag/ZIP bytes 保留不改寫
- `AC-AES-98`：RUNTIME PASS_TESTED：OpenSpec 2.4.1、mise 2026.12.14、REA 7.2.0、Node 24.24.0、zizmor 1.33.1 真實 probe 相符、MIT 授權、rollback 記錄
- `AC-AES-99`：RUNTIME PASS_TESTED：core/toolchains/r10-toolchain.json 8 工具全部 state=ACTIVE、executable_sha256/output_sha256 存在、evaluate_realization 全部 ok
- `AC-AES-100`：RUNTIME PASS_TESTED：execute_qualification_command 真實執行 python/mise 等命令；missing command → EXECUTABLE_NOT_FOUND；非零 exit fail-closed
- `AC-AES-101`：RUNTIME PASS_TESTED：build_qualification_receipt 版本不符 → TOOL_VERSION_MISMATCH；命令失敗 → TOOL_QUALIFICATION_FAILED；版本相符 → ACTIVE receipt
- `AC-AES-102`：RUNTIME PASS_TESTED：D1 closure evaluate_ledger 拒 wrong plan_revision（LEDGER_PLAN_REVISION_MISMATCH）與 missing/wrong contract_digest；正確 ledger 通過
- `AC-AES-103`：RUNTIME PASS_TESTED：D2 `aes tools project --dag AMBP/sources.json` 成功解析 canonical dag list 與逗號/分號 depends_on；obligations 正確輸出
- `AC-AES-104`：RUNTIME PASS_TESTED：aes loop audit 對 r10 實物回 ok=true/STRUCTURAL_PASS_ONLY；checks dop/rcc/trc/jit/edl 全 ok；status 摘要 owner_decision_required=[]
- `AC-AES-105`：RUNTIME PASS_TESTED：loop audit fail-closed：缺 toolchain/EDL/decisions 或篡改 version/state/plan_revision → FAIL_CLOSED exit 1
- `AC-AES-106`：RUNTIME PASS_TESTED：capability-routing-decisions.json 覆蓋全部 14 能力；INVOKED 均具 raw_ref/producer/consumer/consumption_ref；NOT_TRIGGERED 具理由
- `AC-AES-107`：RUNTIME PASS_TESTED：routing violation 偵測（triggered+authorized 未調用、INVOKED 缺 consumer、未考慮能力、重複）
- `AC-AES-108`：RUNTIME PASS_TESTED：edl-r10-report.json status=IMPROVED、same_oracle=true、repaired_defects=2/actual_defects=2、baseline 98adb7e、red/after raw 存在
- `AC-AES-109`：RUNTIME PASS_TESTED：EDL 報告 version/ambp_revision 動態等於現行套件；tokens/cost 缺值 NOT_MEASURED；腳本無硬編版本
- `AC-AES-110`：RUNTIME PASS_TESTED：DOP purpose/nonblocking 有效；governance_route optional→ADVISORY；loop status 無 owner decision；acceptance 全 PASS/DOC 無阻斷狀態
- `AC-AES-111`：RUNTIME PASS_TESTED：r10 現行文件（GOAL/MASTER/README/blueprints/r10 目錄/top-level README/AGENTS/RELEASE）不含候選/未實作/阻斷詞樣；CEE DESCRIPTIVE_ONLY
- `AC-AES-112`：DOC CONTRACT_TESTED：AMBP/r10/TOOLCHAIN-COVERAGE.tsv 具名列出所有工具/技術/選型/工作流/開源方法與 disposition；FOURTH_RUNTIME=0、RUNTIME_GAP=0
- `AC-AES-113`：RUNTIME PASS_TESTED：無第四 runtime/scheduler；CEE 固定 DESCRIPTIVE_ONLY；退役相對優勢 claim 不恢復；ruleset 不改
- `AC-AES-114`：RUNTIME PASS_TESTED：sources r10 28 turns/72 REQ/83 DAG/117 AC；bundle compile+verify 6 members；OpenSpec 四 Blueprint 一致
- `AC-AES-115`：RUNTIME PASS_TESTED：CR-AES-027、Owner authorization r12、GOAL/MASTER/README、AMBP/r10 self-check/traceability/drift/gap-tests 存在且一致
- `AC-AES-116`：RUNTIME PASS_TESTED：plugin-dist runtime/version 0.9.0 同步、lock/profile/bundle digest 一致、release/aes-0.9.0-plugin.zip 同源；evidence/r10 全套存在
- `AC-AES-117`：RUNTIME PASS_TESTED：CI workflows 保留 pinned CKRS sibling/hash lock/manifest-before-deps；歷史 r9 evidence 與 v0.8.0 zip bytes 保留不改寫
- `AC-AES-118`：RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_contract_generic_ids_and_lineage
- `AC-AES-119`：RUNTIME PASS_TESTED（REQ-AES-073）：test_scope_preservation_blocks_removal_and_optional
- `AC-AES-120`：RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_blocks_downgrade
- `AC-AES-121`：RUNTIME PASS_TESTED（REQ-AES-074）：test_oracle_lock_opaque_domain_preserved
- `AC-AES-122`：RUNTIME PASS_TESTED（REQ-AES-075）：test_task_phase_acceptance_does_not_close_mission
- `AC-AES-123`：RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_rejects_partial_exact_cases
- `AC-AES-124`：RUNTIME PASS_TESTED（REQ-AES-075）：test_mission_gate_accepts_verified_full_scope_and_idempotent
- `AC-AES-125`：RUNTIME PASS_TESTED（REQ-AES-075）：test_acceptance_revision_cas_conflict
- `AC-AES-126`：RUNTIME PASS_TESTED（REQ-AES-076）：test_execution_evidence_provenance_fail_closed
- `AC-AES-127`：RUNTIME PASS_TESTED（REQ-AES-076）：test_structural_ledger_cannot_authorize_mission
- `AC-AES-128`：RUNTIME PASS_TESTED（REQ-AES-076）：test_fsar_review_binding_and_self_review_rejected
- `AC-AES-129`：RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_strict_missing_refs_and_kind_mismatch
- `AC-AES-130`：RUNTIME PASS_TESTED（REQ-AES-077）：test_jit_trigger_derived_and_mismatch_rejected
- `AC-AES-131`：RUNTIME PASS_TESTED（REQ-AES-077）：test_trc_rejects_self_consumption_and_requires_downstream
- `AC-AES-132`：RUNTIME PASS_TESTED（REQ-AES-077）：test_r11_toolchain_real_registry_and_consumption
- `AC-AES-133`：RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_decision_record_and_compiler_consumption
- `AC-AES-134`：RUNTIME PASS_TESTED（REQ-AES-078）：test_sbb_trigger_derivation_and_no_illegal_install
- `AC-AES-135`：RUNTIME PASS_TESTED（REQ-AES-079）：test_remaining_outcomes_drive_next_ready_tasks
- `AC-AES-136`：RUNTIME PASS_TESTED（REQ-AES-079）：test_phase_acceptance_keeps_remaining_and_no_reset
- `AC-AES-137`：RUNTIME PASS_TESTED（REQ-AES-080）：test_loop_audit_is_structural_only
- `AC-AES-138`：RUNTIME PASS_TESTED（REQ-AES-081）：test_edl_r11_report_same_oracle_and_dynamic_version
- `AC-AES-139`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_oracle_and_prototype_scope
- `AC-AES-140`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_execution_provenance_and_assertions
- `AC-AES-141`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_reviewer_binding_and_stale_review
- `AC-AES-142`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_semantic_kinds_and_not_run
- `AC-AES-143`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_current_truth_and_scope_coverage
- `AC-AES-144`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_partial_structural_phase_and_jit
- `AC-AES-145`：RUNTIME PASS_TESTED（REQ-AES-082）：test_dogfood_positive_full_scope_and_regression
- `AC-AES-146`：RUNTIME PASS_TESTED（REQ-AES-083）：test_fsar_role_and_r11_scope_evidence_exists
- `AC-AES-147`：RUNTIME PASS_TESTED（REQ-AES-085）：test_lineage_cr_auth_and_current_truth
- `AC-AES-148`：RUNTIME PASS_TESTED（REQ-AES-086）：test_tool_coverage_matrix_and_anti_downgrade
- `AC-AES-149`：RUNTIME PASS_TESTED（REQ-AES-087）：test_ambp_r11_sources_bundle_and_blueprints
- `AC-AES-150`：RUNTIME PASS_TESTED（REQ-AES-088）：test_release_version_profile_lock_and_manifest
- `AC-AES-151`：RUNTIME PASS_TESTED（REQ-AES-089）：test_r11_evidence_secret_scan_and_historical_preservation
- `AC-AES-152`：RUNTIME PASS_TESTED（REQ-AES-090）：test_ci_workflow_and_readback_contract
- `AC-AES-153`：RUNTIME PASS_TESTED（REQ-AES-092）：test_single_owner_nonblocking_boundaries
- `AC-AES-154`：RUNTIME PASS_TESTED（REQ-AES-084）：test_fsar_finding_to_repair_validation
- `AC-AES-155`：RUNTIME PASS_TESTED（REQ-AES-091）：test_dogfood_current_truth_and_scope_coverage
- `AC-AES-156`：RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope
- `AC-AES-157`：RUNTIME PASS_TESTED（REQ-AES-093）：test_r12_full_committed_scope
- `AC-AES-158`：RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-159`：RUNTIME PASS_TESTED（REQ-AES-095）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-160`：RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_change_requires_real_cr_file
- `AC-AES-161`：RUNTIME PASS_TESTED（REQ-AES-096）：test_r12_unregistered_mission_bundle_rejected
- `AC-AES-162`：RUNTIME PASS_TESTED（REQ-AES-097）：test_r12_round_guard_requires_binding_in_integrated_db
- `AC-AES-163`：RUNTIME PASS_TESTED（REQ-AES-098）：test_r12_revise_plan_revokes_stale_execution
- `AC-AES-164`：RUNTIME PASS_TESTED（REQ-AES-099）：test_r12_sbb_decision_digest_and_candidate_fitgap
- `AC-AES-165`：RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict
- `AC-AES-166`：RUNTIME PASS_TESTED（REQ-AES-100）：test_r12_jit_trigger_basis_and_artifact_digest_strict
- `AC-AES-167`：RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_trc_strict_receipt_fields
- `AC-AES-168`：RUNTIME PASS_TESTED（REQ-AES-101）：test_r12_loop_audit_registry_errors_fail
- `AC-AES-169`：RUNTIME PASS_TESTED（REQ-AES-102）：test_r12_edl_report_paired_manifest
- `AC-AES-170`：RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-171`：RUNTIME PASS_TESTED（REQ-AES-104）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-172`：LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_registered_full_scope_acceptance_e2e；交付 full-scope acceptance 結果於 FSAR ACCEPT 後 finalize 寫入 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json
- `AC-AES-173`：LOCAL_MECHANISM_TESTED（REQ-AES-105）：test_r12_mission_e2e_tampered_bundle_replay_rejected；交付 Mission E2E 結果於 FSAR ACCEPT 後 finalize 寫入 evidence/r12/full-scope/mission-acceptance-e2e.json
- `AC-AES-174`：RUNTIME PASS_TESTED（REQ-AES-106）：test_r12_release_package_manifest_binding
- `AC-AES-175`：LOCAL_MECHANISM_TESTED（REQ-AES-106）：test_r12_release_version_manifest_evidence_and_history；遠端交付 readback 於交付後寫入 evidence/r12/remote-readback.json
- `AC-AES-176`：RUNTIME PASS_TESTED（REQ-AES-094）：test_r12_scope_authority_parent_and_oracle_mapping
- `AC-AES-177`：RUNTIME PASS_TESTED（REQ-AES-103）：test_r12_sources_bundle_and_docs_sync
- `AC-AES-178`：REQ-AES-107 positive: 版本矩陣/live binding：AES doctor 對 product、AMBP、CKRS、Compiler、FDE、ZIP sha、commit/tree 回一致；不一致回 BINDING_MISMATCH。
- `AC-AES-179`：REQ-AES-107 negative: label 0.5.0 而 ZIP bytes 0.4.0、CKRS pin 0.6.0 vs mounted 0.7.0，或 metadata cache 冒充 runtime → BINDING_MISMATCH/HOLD。
- `AC-AES-180`：REQ-AES-108 positive: 單一 Native Codex 引擎 + 雙核心 + 三功能外掛；active plan/goal 唯一；無第四 runtime/planner/scheduler/daemon。
- `AC-AES-181`：REQ-AES-108 negative: 新增第四 runtime/第二 planner/scheduler/second canonical writer 或第二 Goal/Plan ledger → FAIL_CLOSED/REJECTED。
- `AC-AES-182`：REQ-AES-109 positive: OIRP 逐條保存 Owner turns/attachments、role、supersedes、sha256；Native Direct/Contract Projection/Delta Revision 與五路徑可用。
- `AC-AES-183`：REQ-AES-109 negative: 模型建議/研究報告升格 Owner 明示、缺來源仍生成、無 sha 或 role 缺失 → HOLD/MISSING_MEMBER。
- `AC-AES-184`：REQ-AES-110 positive: RRR 同 subject/digest；CKRS O0–O8/EvidenceSpan/負面發現保留；242 SRC 有逐源 evidence locator/disposition 或明列 OPEN。
- `AC-AES-185`：REQ-AES-110 negative: 以 242/242 機械索引或 45/45 REQ 標題宣稱語義 PASS、缺 RRR 或 source span 仍入 AMBP → HOLD。
- `AC-AES-186`：REQ-AES-111 positive: 同一 SBB decision_id/output_digest 同時被 PACK03/04 與 FDE TRC 消費；candidate fit-gap/why-reject/expiry/rollback 完整。
- `AC-AES-187`：REQ-AES-111 negative: 第二套 SBB registry、同概念兩份不同 digest/選型、未授權安裝或無 consumer receipt → FAIL_CLOSED。
- `AC-AES-188`：REQ-AES-112 positive: Blueprint Compiler 由 canonical sources 產生四 PACK+dag.tsv+discovery.json 六 payload；schema_version=1/scope OPEN/digest/member sha 自洽；CREATE/REVISE/Delta/RCA 重編可驗。
- `AC-AES-189`：REQ-AES-112 negative: 缺 member/多 member/member sha 篡改/digest 不符/scope HOLD/orphan trace/第二 DAG → 拒收。
- `AC-AES-190`：REQ-AES-113 positive: RRR/ABAR/FSAR 各有獨立 profile、receipt、gate、subject/digest；fresh、read-only、無修補/terminal 權。
- `AC-AES-191`：REQ-AES-113 negative: 以 FSAR 借用 RRR/ABAR、過期/他 subject review、作者自審、reviewer 修補或寫 terminal → REJECT。
- `AC-AES-192`：REQ-AES-114 positive: Thin Commander/PLAN LANE 只提案；Native Goal/Plan/subagent/worktree/resume 為唯一宿主；CAS 單一 ACTIVE plan；active children ≤3 與 scope 重疊檢查。
- `AC-AES-193`：REQ-AES-114 negative: 常駐 Super-Agent/第二 planner、未 CAS 更新 plan、active children >3、write scope 重疊仍 dispatch → 拒。
- `AC-AES-194`：REQ-AES-115 positive: 唯一 Mission terminal = orchestrator.verify_accept(MISSION)；缺 binding/scope 回 ACCEPTANCE_BINDING_REQUIRED/SCOPE_MISMATCH；missions/state/effects/attempts 交易一致。
- `AC-AES-195`：REQ-AES-115 negative: RoundGuard.finish(ACCEPTED) 繞過 orchestrator、雙表不一致、無 binding 寫 ACCEPTED、重複 terminal → 拒且零副作用。
- `AC-AES-196`：REQ-AES-116 positive: plan revision CAS 失效傳播：affected closure 或明文全域 fail-closed；tickets/grants/leases/reviews/acceptance 持久 stale；保留 applied effect 與 UNKNOWN reconcile。
- `AC-AES-197`：REQ-AES-116 negative: 變更後舊 review/acceptance 仍被重用、UNKNOWN 未 reconcile 即重送、只改讀取時 digest 不持久失效 → FAIL_CLOSED。
- `AC-AES-198`：REQ-AES-117 positive: effect 前驗 current plan/subject/scope/lease/fence/grant；effect_id 穩定；NOT_APPLIED 恰一次重試；UNKNOWN 先 reconcile；worktree/child 隔離或誠實 LIMITED。
- `AC-AES-199`：REQ-AES-117 negative: 缺 mission_id/grant、過期/錯 scope、caller-supplied authorized_by 冒充、盲重送 UNKNOWN 或 crash-window 漏帳 → 拒。
- `AC-AES-200`：REQ-AES-118 positive: FDE RCA R0–R3 有反證/UNKNOWN；Assure Oracle Lock/九閘/exact case-outcome；A1/A2 parser 正反測；Deliver 真封裝/install/readback/LKG/rollback/SHA256SUMS。
- `AC-AES-201`：REQ-AES-118 negative: pytest A1 接受尾隨非摘要、A2 拒 decorated summary、無真安裝宣稱 delivered/released、RCA 越權或 partial checks 宣稱 complete → FAIL_CLOSED。
- `AC-AES-202`：REQ-AES-119 positive: JIT 七能力 per-task exact-set：trigger_basis/INVOKED|NOT_TRIGGERED|BLOCKED|SKIPPED_BY_POLICY/consumer/consumption_ref/digest；skill 漸進揭露；prefab version/expiry/正反 replay/consumer。
- `AC-AES-203`：REQ-AES-119 negative: 常駐全開工具、缺 consumer/digest、以 JIT 取代 Native scheduler、一次成功即通用或無界 Evolution → REJECT。
- `AC-AES-204`：REQ-AES-120 positive: 單一 registry 逐項 named/disposition/consumer/required_by/probe/consumer receipt/授權/rollback/version/sha；8 mandatory ACTIVE_REQUIRED；r10/r12 具名 union 全覆蓋；alias disposition 無衝突。
- `AC-AES-205`：REQ-AES-120 negative: 必要工具降級 optional、靜默 alias/rename、候選預裝、未知/空/重複 required_by、未綁 ADR 或 r12 REJECTED 被復活 → FAIL_CLOSED。
- `AC-AES-206`：REQ-AES-121 positive: 單一 CR namespace/crosswalk；Owner 決策/影響分析；CEE 固定 DESCRIPTIVE_ONLY；外部評測/J5/授權非阻斷；無新常駐角色/daemon；overhead metrics 可算。
- `AC-AES-207`：REQ-AES-121 negative: 第二 SBB/Plan/需求 SSOT、改 ruleset/required check、CEE 相對優勢發布 gate、治理膨脹或例外缺 CR/到期/rollback → 拒。
- `AC-AES-208`：REQ-AES-122 positive: Goal/Plan/TASKS/subagent/worktree/resume/sandbox/auto-review 可在無人值守沿 DAG 前進與自動路由；3 rounds/2 strategies 上限；resume 不重置；host raw 或 host_authenticity_verified=false。
- `AC-AES-209`：REQ-AES-122 negative: 以 Python worker/ZIP hash/fixture/caller 自報冒充 Native host、resume 重置預算、缺 raw 仍宣稱 host attested/Native E2E PASS → 拒。
- `AC-AES-210`：REQ-AES-123 positive: 三收斂 COST_LATENCY/BOUNDED_REPAIR/ARCHITECTURE_COMPLEXITY 有契約/分母/原始資料；缺測=null/NOT_MEASURED；CEE 匹配 held-out+blind judge 才描述性比較。
- `AC-AES-211`：REQ-AES-123 negative: 缺測填 0、以論文/r12 結果冒充 v1 實測、CEE 建相對優勢 release gate 或無 judge provenance 宣告優越 → 拒。
- `AC-AES-212`：REQ-AES-124 positive: 單一 Mission LOOP 全量落地 R0 18/E 12/K 12/BC 12/FDE 12/CORE 12 共 78 工作包 + 11 gates 與 130 REQ；分階段只排序，不減 scope。
- `AC-AES-213`：REQ-AES-124 negative: MVP/sample/P0-only/後補/optional 取代最終全量、移除任一 family、缺 active outcome 或 gate 即宣稱完成 → HOLD。
- `AC-AES-214`：REQ-AES-125 positive: r12 106 REQ/119 DAG/177 AC 核心文字與 r13 130/208/228 全量保留；additive IDs/lineage/base digest；相容與遷移/rollback 正反測；歷史 bytes/tags 不改。
- `AC-AES-215`：REQ-AES-125 negative: 重寫歷史 tags/ZIP/evidence、縮減或覆蓋舊 REQ/AC、未知欄位/舊 reader 無遷移測試、v1 冒充 r12 → FAIL_CLOSED。
- `AC-AES-216`：REQ-AES-126 positive: 每個 PASS 有 executable code/exact test node/raw 輸出/subject-digest/時間/工具/環境/失敗重跑紀錄；本地 TEST_ENV_ONLY/host_authenticity_verified=false；claim ceiling/CR_OPEN 可見。
- `AC-AES-217`：REQ-AES-126 negative: 以文件數/pytest 綠燈/STRUCTURAL_PASS_ONLY/can_accept_mission=false/摘要冒充語義或宿主 PASS、缺 raw/digest 仍標 PASS → 拒。
- `AC-AES-218`：REQ-AES-127 positive: 憑證只記憶體、不入 repo/log/argv/artifact；push 前 secret scan 0；最小權限/allowlist/SBOM/pin/rollback 與異常拒絕測試。
- `AC-AES-219`：REQ-AES-127 negative: token 外洩或入 argv/log/artifact、繞過網路/權限授權、secret scan 有 finding 仍 push、CI 改 ruleset 或未授權副作用 → 停止。
- `AC-AES-220`：REQ-AES-128 positive: AES-KB/PKW/Code KG/AI教程/AIKD 單一知識來源；raw→structure→semantics→JIT；每項有來源/版本/ACL/span/route/consumer；檢索失敗 fallback 與增量失效可驗。
- `AC-AES-221`：REQ-AES-128 negative: Wiki/AIKD/摘要取代 raw、缺 ACL/span/consumer、242 機器索引當語義 PASS、離線/在線失敗降級未驗仍宣稱可用 → 拒。
- `AC-AES-222`：REQ-AES-129 positive: delivery manifest/SHA256SUMS/版本化 plugin ZIP/GPT 包/manifest 驗證/secret scan/CI/Owner release grant；真入口 install→readback→rollback/LKG raw；GitHub commit/tag/Release/branch readback 一致。
- `AC-AES-223`：REQ-AES-129 negative: 缺真 install/readback/rollback/LKG 仍宣稱 delivered/released、manifest 缺漏/篡改/不安全路徑、remote readback 不一致或覆蓋未授權遠端 → FAIL_CLOSED。
- `AC-AES-224`：REQ-AES-130 positive: 交付前跑並留 destructive-gap/source-reverse/integration-regression/drift/requirements-coverage/tool-coverage-anti-degradation/feasibility/single-owner/native-e2e-autonomy/unattended-resume/internal-conflict/blocker-linkage/governance-weight + checker-negative + final-gate；0 blocking + fresh ACCEPT。
- `AC-AES-225`：REQ-AES-130 negative: 任一 required 審查缺 report/正反例/證據、存在 blocking 或未解 P0、final-gate fail-open 仍標 PASS 或交付 → FAIL_CLOSED。
- `AC-AES-226`：REQ-AES-130 audit: 全部 13 類指定審查均存在檢查器/report/證據，0 blocking 且 fresh ACCEPT。
- `AC-AES-227`：REQ-AES-124 audit: 78 個工作包及 24 個新需求全部為 v1 active scope；最終施工必須全量落地，不得 slice/MVP。
- `AC-AES-228`：REQ-AES-129 audit: GitHub 交付可行且 readback commit/branch/物件 digest 一致；token 0 外洩。
- `AC-AES-229`：REQ-AES-131 positive: Compiler/FDE plugin-dist 與新 ZIP 均含 src/pa_ases、runtime.json 與六個 v1 runtime；clean temp HOME/non-workspace 載入全部 module 成功，ZIP 可重現且不覆寫舊檔。
- `AC-AES-230`：REQ-AES-131 negative: 任一 plugin 只有 skills/references、缺 runtime.json/必要 module、tampered digest、依賴 workspace/PYTHONPATH 或在非 pinned env 可載入 → RELEASE BLOCK。
- `AC-AES-231`：REQ-AES-131 audit: 兩個 PA plugin artifact 的檔案清單、runtime_digest、manifest、ZIP bytes 與 installed-only import 收據交叉一致且無 workspace 路徑。
- `AC-AES-232`：REQ-AES-132 positive: lock-pinned version/tree/digest 在舊 0.6 cache、新 pinned cache、明示 env 與同內容多 copy 下選到唯一有效 runtime，load path 位於 pinned root。
- `AC-AES-233`：REQ-AES-132 negative: metadata-only 0.6、錯誤 tree/hash、invalid explicit env、兩個內容不同的 pinned candidates、ambient site-packages 或缺少必要 module → named fail-closed error。
- `AC-AES-234`：REQ-AES-132 audit: cache 解析決策記錄 pinned version/tree/digest、candidate 清單與選中 root；所有來源與 child lock/commit 一致，無 reverse-lexicographic fallback。
- `AC-AES-235`：REQ-AES-133 positive: CKRS production CLI 註冊並實際執行 knowledge-v1 command/store path，plugin.json、__version__、manifest、ZIP 與 version/capabilities 全一致為 0.8.0。
- `AC-AES-236`：REQ-AES-133 negative: knowledge_v1 僅被 test/facade import、CLI 無 production consumer、__version__ 仍 0.6.0、ZIP/manifest 版本不一致或 stale 0.6 測試仍斷言 → FAIL。
- `AC-AES-237`：REQ-AES-133 audit: CKRS source/import graph/CLI raw receipt/package manifest/ZIP 五方對照一致，production consumer 數大於 0 且非 test-only。
- `AC-AES-238`：REQ-AES-134 positive: PA production compile/chain/CLI 路徑呼叫 canonical *_v1 modules 並產生 validation/consumer receipt；compatibility wrapper 明確只委派。
- `AC-AES-239`：REQ-AES-134 negative: 標準 CLI/chain 仍走舊 oirp/compiler/sbb/rca/gate/deliver 影子模型、無 v1 validation receipt、或只有 tests/AES facade 使用 *_v1 → FAIL。
- `AC-AES-240`：REQ-AES-134 audit: PA production import graph 與 CLI receipt 證明六個 v1 modules 均有 production consumer，duplicate legacy path 已移除或標示 deprecated 且不參與決策。
- `AC-AES-241`：REQ-AES-135 positive: root active T209-T225 每 task 只有單一 owner/repo scope、無 broad/overlap；active T138-T149 已收斂為 closure-only 或保持有效單一 repo scope；AES/v1/tests 被明列；r14 snapshot 130/208/228 全保留且 additive compile 有效。
- `AC-AES-242`：REQ-AES-135 negative: task scope 跨 AES/PA/CKRS、未列 v1/tests、owner mismatch、任兩 task scope 重疊（含目錄前綴）、改動 r14 rows 或產生 orphan task/AC → FAIL_CLOSED。
- `AC-AES-243`：REQ-AES-135 audit: 對 16 REQ/17 task/48 AC 做雙向 trace 與 scope 聯集/交集檢查，overlap=0、out-of-repo=0、orphan=0、v1/tests covered=true。
- `AC-AES-244`：REQ-AES-136 positive: CR-CLOSURE-AMENDMENT-R16.tsv 與 CR-INNER-CHAIN-CLOSURE-01 將受影響 CR closure 指向存在且實際的 child canonical module、child production consumer/test、child receipt 與 installed E2E/readback；r14 CR 歷史列不改。
- `AC-AES-245`：REQ-AES-136 negative: 仍以 src/aes/*_v1 facade、trust_anchors.py、舊 binding_v1、版本字串或 AES-only test 單獨 CLOSED、引用不存在的 child path、覆寫歷史 r14 CR 列或省去 child/test/receipt 證據 → HOLD/FAIL。
- `AC-AES-246`：REQ-AES-136 audit: 每個受影響 CR 均有 child 路徑/task/AC/receipt 對照；歷史 bytes 未變，未完成者狀態為 OPEN/HOLD 而非 CLOSED。
- `AC-AES-247`：REQ-AES-137 positive: AMBP/MIRROR-SYNC.json 聲明 immutable r14 snapshot baseline commit 與全檔案 sha256、active root/r16 mirror hash pairs；r14 與 baseline bytes 相符，root 與 r16 逐檔 byte-identical。
- `AC-AES-248`：REQ-AES-137 negative: 任一共用 active root/r16 檔案 hash/bytes 不同、r14 檔案與 baseline/manifest 不同、未申報 hash pair、symlink 或改寫 r14 sources/bundle/README/CR → FAIL。
- `AC-AES-249`：REQ-AES-137 audit: manifest 逐檔重算 sha256，active root/r16 mismatch=0、undeclared active pair=0、r14 baseline commit 物件存在且 bytes unchanged=true。
- `AC-AES-250`：REQ-AES-138 positive: binding/doctor 讀取實際 installed cache/marketplace，驗證 version/commit/tree/runtime hashes/archive/release receipt 並在真實 mount 產生 PASS receipt。
- `AC-AES-251`：REQ-AES-138 negative: 空 HOME、legacy hardcoded cache、metadata-only、stale 0.6、tampered runtime hash、dirty child、缺 receipt 或 conflict marketplace → FAIL，不得以 workspace-only 宣稱 installed PASS。
- `AC-AES-252`：REQ-AES-138 audit: doctor/binding raw receipt 記錄實際 cache path、runtime hashes、commit/tree、archive/receipt digests；無 hardcoded legacy path，空 HOME 結果非 PASS。
- `AC-AES-253`：REQ-AES-139 positive: 乾淨 TEMP HOME、非 workspace cwd、無 PYTHONPATH/sibling 時，四個 installed plugin 可完成 AES facade、CKRS CLI、PA CLI/compile/validate/assure 的 installed-only E2E。
- `AC-AES-254`：REQ-AES-139 negative: 任一 runtime 來自 workspace/sibling/site-packages、cache 缺 PA runtime 或命中舊 0.6、tampered package、或使用測試 stub 冒充 child consumer → FAIL_CLOSED。
- `AC-AES-255`：REQ-AES-139 audit: E2E raw 記錄所有 loaded module __file__ 均在 temp installed root，四 plugin version/digest 與 manifest 一致，receipt 標 TEST_ENV_ONLY 且 host_authenticity_verified=false。
- `AC-AES-256`：REQ-AES-140 positive: child builder 產生 deterministic LF ZIP + manifest/report；解壓 tree 與 plugin-dist 明示 policy 一致；install 從 archive 解出且 identity 相符。
- `AC-AES-257`：REQ-AES-140 negative: AES 重封、repo dist 冒充 archive install、ZIP 解壓 tree≠source、timestamp/換行不穩定、覆寫歷史 ZIP 或 plugin.json/runtime/manifest 版本不一致 → FAIL。
- `AC-AES-258`：REQ-AES-140 audit: CKRS/PA archive sha、manifest sha、source tree、extracted tree、installed cache tree 與 commit 可重算一致，歷史 artifact hash 未改變。
- `AC-AES-259`：REQ-AES-141 positive: 取得另行 Owner release grant 後，child remote refs/tags/Release assets 的 commit/tree/ZIP sha 與 local/readback 一致且無 secret 外洩。
- `AC-AES-260`：REQ-AES-141 negative: 未取得 grant 即 push/release、移動舊 tag/main、remote readback 缺 commit/asset/hash、只上傳 asset 無 git ref 血緣或 secret scan finding → HOLD/FAIL。
- `AC-AES-261`：REQ-AES-141 audit: publication receipt 列 remote URL/refs/commit/tree/tag/asset digests 與 grant id，readback 全相符且 secret scan 0 findings。
- `AC-AES-262`：REQ-AES-142 positive: AES README/AGENTS/CLOSEOUT/HANDOFF、AMBP active/r16 README、CKRS README/AGENTS/RELEASE-STATUS/VERSION 與 PA README/AGENTS/QUALIFICATION-STATUS 同步描述 canonical v1、installed runtime、版本、production consumer、測試與 TEST_ENV_ONLY 邊界；r14 snapshot 不改字。
- `AC-AES-263`：REQ-AES-142 negative: 文件仍稱 runtime 未實作/skills-only/legacy cache、把 WIP/版本字串/pytest 當 release、缺少 child 文件或改寫歷史/r14 bytes → FAIL。
- `AC-AES-264`：REQ-AES-142 audit: AES/AMBP/CKRS/PA 文件與 VERSION.json、實際 package/版本/receipt 交叉比對，stale claim=0；r14 snapshot bytes unchanged=true；TEST_ENV_ONLY 邊界存在。
- `AC-AES-265`：REQ-AES-143 positive: required suite 對 committed HEAD baseline 呈現 RED、對 synthetic fixed fixture 呈現 GREEN，所有新增正反/audit 節點可重現。
- `AC-AES-266`：REQ-AES-143 negative: 任一 negative mutant（stale cache、missing PA、shadow model、wide scope、mirror/docs drift、dirty WIP、self-report、missing readback）仍 PASS，或 baseline 未先 RED → FAIL。
- `AC-AES-267`：REQ-AES-143 audit: 產生 baseline-red 與 fixed-green raw 清單、pytest 節點計數、mutant map；所有 16 REQ 至少各有 positive/negative/audit 節點且 CI/release required。
- `AC-AES-268`：REQ-AES-144 positive: ADR/matrix 明定 cee_v1/jit_v1/prefab_v1 單一 owner、canonical path、consumer 與 import 邊界；預設 AES shared harness 或經 CR 的單一遷移分支可驗。
- `AC-AES-269`：REQ-AES-144 negative: 無 owner、雙重 ownership、child 靜默複製/import AES、CEE 成為 superiority/release gate 或留模糊 HOLD → FAIL。
- `AC-AES-270`：REQ-AES-144 audit: ownership matrix 與 import graph/tests 一致，三個模組各僅一個 canonical home/owner，consumer 清單具體且無越界 copy。
- `AC-AES-271`：REQ-AES-145 positive: release gate 在四元件 clean commit/tree/tag/runtime diff/consumer/tests/receipts/package/install/readback（或明示 no-grant HOLD_NO_RELEASE）齊全且 CR closure 完成時才 PASS。
- `AC-AES-272`：REQ-AES-145 negative: AES-only tests、version-only/tag-only、metadata cache、workspace PYTHONPATH fallback、dirty WIP、self-report、resealed forged subject、缺 child commit/consumer/package/install/remote receipt 或未完成 CR → BLOCK，禁止自動 release。
- `AC-AES-273`：REQ-AES-145 audit: gate receipt 列每個 required evidence 的 path/digest/result 與 error codes；任何 PASS 均可追溯四元件 substance，無 bypass 欄位或 fallback。
- `AC-AES-274`：REQ-AES-146 positive: baseline 固定於 committed HEAD；從 clean branch/worktree 套用 WIP 候選、補測試、commit 後才獲得 acceptance credit。
- `AC-AES-275`：REQ-AES-146 negative: dirty/untracked WIP 被計為完成、preflight 在 dirty tree 仍 PASS、以 stash/工作樹存在或未提交版號替代 commit/test/receipt → FAIL_CLOSED。
- `AC-AES-276`：REQ-AES-146 audit: baseline commit/tree、WIP file→task/REQ map、preflight dirty-FAIL 與 clean-commit 後 acceptance 收據齊全，WIP 零提前得分。
- `AC-AES-277`：以 host/config trusted manifest 攝入 verbatim_text/sha256/locator/session/timestamp/speaker=Owner 的 anchor；ledger append-only digest 與 required locators 全覆蓋；合成/AI proposal 只可 SYNTHESIZED/INFERRED 且不計 owner_explicit；重讀 digest 不變。
- `AC-AES-278`：evidence 未命中 trusted pin、sha/locator/session/turn_index/speaker/quote 任一不符、self-consistent forged evidence、缺 required current Owner locator、legacy r15 無 evidence 卻宣稱 Owner explicit → 對應 named fail code、owner_explicit_count=0，不得 ACCEPT。
- `AC-AES-279`：抽檢 ledger 每筆 OWNER_EXPLICIT 均指存在 trusted pin 與 raw locator/sha；redaction 欄位/range hash/policy 可重算；legacy turns 全標 LEGACY_UNVERIFIED；模型 prompt 不計入 Owner explicit；digest/receipt/claim ceiling 一致。
- `AC-AES-280`：verified anchor 建 atoms/modality/priority/status，Active atom 全覆蓋；PRESERVED projection 精確 quote 串接；Owner 批准 lossy projection 有完整 drift_codes/ref/review；bundle 綁 ledger ref/digest 且 PACK01/02 全文對齊，通過。
- `AC-AES-281`：quote 改寫摘要、PRESERVED 外加矛盾/新義務、silent omission、unmapped atom、MUST/MUST_NOT 弱化反轉無 Owner、loss_descriptor/drift_codes 缺空/錯誤/未知、supersede unknown、越權 exclusion、ledger digest mismatch 或重封 bundle → exact fail codes 且 bundle invalid。
- `AC-AES-282`：交叉核對 10 條 r16 新 REQ 的 quote/atom/projection/authority 欄位；Active atom coverage=100%；PRESERVED 無多餘文字；lossy 均有 owner_authority_ref 與 semantic_review_ref；legacy 無 ledger 僅 UNVERIFIED_LEGACY 且無新 ACCEPTED。
- `AC-AES-283`：base→new 同 ID 語意改寫、requirements 增刪、AC expected 變更、turn text/role/supersedes、non_goals、atoms/projections 變更皆令 requires_recompile=true，產生已映射 affected tasks/cases 與 DAG downstream closure；REVISE receipt 記 base/new digest。
- `AC-AES-284`：metadata-only 同 ID 反轉且 caller 未枚舉 ID 仍須被偵測；缺 task mapping→INTENT_DELTA_TASK_UNMAPPED、缺 AC mapping→INTENT_DELTA_CASE_UNMAPPED、affected cases 空→INTENT_DELTA_CASE_SET_EMPTY；空 change/metadata-only/舊 ID-only caller 不得回 ok=true。
- `AC-AES-285`：重算 base/new ledger/digest 與 computed diff，核對 changed requirements/tasks/cases 與 transitive closure，保留 unaffected；REVISE receipt 與新 compiled bundle digest 一致；舊 delta_impact 不得作新 ACCEPTED 證據。
- `AC-AES-286`：GoalCard 綁有效 ledger digest/projection id 且 objective 等於 projection text；PlanRevision/TaskSpec 綁 ledger/projection/delta digest 與 affected cases；ResearchRequest question 為 projection 或明示 derived_from 加 loss/authority；修訂後舊 acceptance stale。
- `AC-AES-287`：矛盾 objective 持合法 digest、任意 objective、錯 projection id、stale ledger digest、SUPERSEDED plan、舊 PlanRevision acceptance、無綁定 ResearchRequest、derived 無 loss/authority、缺欄位 → named fail codes；legacy 僅 UNVERIFIED_LEGACY 不得新 ACCEPTED。
- `AC-AES-288`：追溯 GoalCard objective→projection→atom→anchor、PlanRevision→ledger/delta/tasks/cases、ResearchRequest→projection/loss；重算 digests；AES 無重寫 intent parser/第二 ledger；舊 artifact 標 legacy 且狀態誠實。
- `AC-AES-289`：scope contract 綁 ledger digest/active atoms/projection text；execution outcome statement 精確一致；review admission 有 intent_fidelity 軸與獨立 reviewer 對照 raw quote；doctor 報 VALID；HandoffIntentCapsule 自足且新 session 可讀回。
- `AC-AES-290`：projection/objective 不一致、stale ledger、active atom orphan、review 軸 NOT_PERFORMED/INSUFFICIENT 不得 PASS/ACCEPT、caller 自填 fresh/reviewer flags、doctor legacy 冒 VERIFIED、link-only handoff/缺 capsule/digest mismatch → fail codes 或 HOLD；CURRENT_OWNER_INTENT_MISSING 阻止 ACCEPT。
- `AC-AES-291`：交叉核對 scope contract、evaluate_execution、review receipt、doctor 狀態與 handoff capsule 對同一 ledger digest；NOT_PERFORMED/INSUFFICIENT 不可標 PASS；legacy 不得產生新 ACCEPTED；claim ceiling 與 receipt 一致。
- `AC-AES-292`：CKRS 以 JSON contract 消費 PA ledger；對 raw bytes 驗 quote substring/span/sha 成功；append-only store 跨 process 重讀保留版本；有效 semantic review 回 OK 並附 basis；未執行回 NOT_PERFORMED/INSUFFICIENT 且標 STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH；無 import PA。
- `AC-AES-293`：缺 quote、來源 volume 缺失、hash/span/raw bytes 不符、ledger 自洽假 quote、caller 宣告 semantic_pass=true 無 excerpt、重複 source_id 不同 bytes 試圖覆寫、production import PA → DENY/error；不得 ALLOW 或靜默覆寫舊版本。
- `AC-AES-294`：稽核 import graph 無 PA runtime import、store 跨 process persist/append-only journal、quote span 與 raw digest 對齊、semantic_pass 未由結構強制 true、receipt 邊界欄位正確；失敗 mutation 不破壞先前版本。
- `AC-AES-295`：harness 對 committed HEAD/r14 pinned subtree 呈現 B01–B06 6/6 named RED；fixed fixtures 含 owner-authorized lossy 與 verified roundtrip 正對照全 GREEN；19 類 mutants 全被抓 exact error set、0 skip；receipt 有 hash 且標 TEST_ENV_ONLY。
- `AC-AES-296`：任一 mutant 被跳過/放寬 error set、Oracle 被改綠、baseline 硬編碼 RED、研究 candidate 當產品安裝、r15 假 explicit 被容許、mutant<19、缺 positive control → suite 自檢 FAIL，不得給 required PASS。
- `AC-AES-297`：核對 pinned baseline identity/digest、baseline 仍 RED、fixed GREEN、19/19 exact-set caught、0 skip、Oracle diff 未放寬、required suite 非 advisory、receipt 無假 PASS；r14 原有 status 未被改寫。
- `AC-AES-298`：clean temp HOME、非 workspace cwd、無 PYTHONPATH/siblings，安裝授權 artifacts 後完成 verified prompt→anchor/atom/projection→Goal/Plan/Request→scope/Oracle/receipt→capsule→新 session 讀回；所有 __file__ 在 installed root；r14/r15 legacy 僅 UNVERIFIED_LEGACY/HOLD；無 grant 為 HOLD_NO_RELEASE。
- `AC-AES-299`：workspace/sibling/PYTHONPATH fallback、installed root 缺檔或 tampered、capsule digest/locator 遺失、r15 O-R15 合成 turn 升 Owner explicit、改寫 r14 bytes、r16 新 AC 標 PASS_TESTED、無 grant 卻宣稱 published → fail-closed/HOLD。
- `AC-AES-300`：核對 installed module 路徑、artifact/commit/tree hash、E2E raw receipt、roundtrip digest chain、legacy audit 計數與 immutability hash；確認未改歷史、claim ceiling 正確、remote 狀態明示 HOLD_NO_RELEASE。
- `AC-AES-301`：四格 schema 相容矩陣皆符合契約；old reader 讀新 artifact 標 intent_binding_ignored=true 並降 ceiling；new reader 讀舊 artifact 回 UNVERIFIED_LEGACY；legacy migration 無 raw evidence 只 CANDIDATE_MIGRATED_NEEDS_OWNER；roundtrip receipt 重現 digest；rollback 後 baseline RED/fixed GREEN。
- `AC-AES-302`：new reader 將缺證 legacy 靜默升 VERIFIED/OWNER_EXPLICIT、old reader 忽略新欄位未標旗標或降 ceiling、migration 覆寫既有 ledger/evidence、schema version 缺漏/未知未拒、rollback 破壞 baseline RED/fixed GREEN 或改寫歷史 bytes、矩陣儲存格缺失 → fail。
- `AC-AES-303`：驗 schema 文件/檔案/四格 receipts、migration receipts 行號與 digest、missing-source flags、歷史 bytes 未變、rollback 指令實測、owner-needed 與 TEST_ENV_ONLY/legacy ceiling 標記完整。
- `AC-AES-304`：Owner decision/CR 綁 lossy/freeze/release 變更 locator/hash；AI proposal 不佔 Owner 欄；Owner correction supersede 舊 assumption 並觸發 downstream invalidation；衝突/重複 authority/未知 owner repo 觸發 HOLD；15 類 final audit 誠實輸出 PASS/PLANNED/HOLD；T02 未綁定 placeholder 不標 OWNER_EXPLICIT。
- `AC-AES-305`：AI/版本字串/研究建議冒充 Owner decision、重複或重疊 ownership、未知 owner repo、改寫 r14 或凍結 r15、r16 planned AC 標 PASS_TESTED、15 類自檢任一缺證或假 PASS、未決衝突靜默擇一、偽造 Owner anchor quote → fail-closed/nonzero。
- `AC-AES-306`：獨立 final audit 重算 10/10 REQ→task→workstream（限 78 IDs）→3 AC→source_refs，無 orphan、broad、跨 repo 或互相重疊 scope；15 類自檢收據齊全；Owner anchor placeholder 與 verified 分離且無虛構引文；r14/r15 immutable、新 AC planned、無 overclaim。
- `AC-AES-307`：r17 sources/build 為 159 REQ/238 DAG/315 AC；r14 34 files、r16 84 files tree digest 不變；r16 156/235/306 全文前綴保留；r17 revision/refs/10 anchors/evidence 完整；r17 文件只使用 21 negative mutants，r16 仍 byte-exact。
- `AC-AES-308`：r14/r16 tree、r16 ancestor requirement/task/AC、12→21 drift、scope_revision、r17 refs、anchor O-R17-01、O-R15 fake owner、r16 immutable 任一漂移均 named fail。
- `AC-AES-309`：R17-MIRROR-SYNC/source manifest/attachments/evidence/CR map 與 3 個 r17 CR 可重算；r17 bundle/blueprint/mirror parity；舊 26 CR、78 planned AC、53 planned paths、229 tools/30 ADR/89 workstreams 未縮水。
- `AC-AES-310`：validate_r17 self-check PASS；bundle metadata exact parity；anchor redacted sha/10 anchors/trusted pin 驗證；R17 source manifest/attachments hashes、oracle exact parity、all-trace authority parity 全 PASS。
- `AC-AES-311`：以 temp copy 重算 digest 的 bundle 注入、evidence/source manifest/attachments 改 bytes、anchor provenance 同步改、oracle test_node 注入、r14/r16 tree+manifest 同步改、r14 trace swap 全部被 validate_r17 拒絕。
- `AC-AES-312`：negative harness 至少 31 mutants 全拒；R17-SELF-CHECK/R17-NEGATIVE-TESTS receipt digest 可重算；baseline r16 對 6 probes 為 false-green、r17 全 fail-closed 的 RED→GREEN 記錄一致。
- `AC-AES-313`：targeted pytest 9 個 r17 AC 函式全 PASS；r17 self-check/negative 全 PASS；r14 legacy 228 不變、r15/r16 78 AC 仍 planned、r17 9 AC 為 PASS_TESTED。
- `AC-AES-314`：任何把 78 planned AC 改 PASS、刪除 planned path、把 O-R15 當 Owner、宣稱 release/PASS beyond evidence、或 r17 9 AC 未通過仍標 PASS 均 fail-closed。
- `AC-AES-315`：final audit 驗 159 REQ/238 DAG/315 AC/159 traces、15 類檢查、完整保留 26 CR+78 planned AC、governance 無重複權威/衝突、單一 owner/無第四 runtime；交付 receipt 固定 TEST_ENV_ONLY 與 HOLD_NO_RELEASE。
- `AC-AES-316`：r21 狀態文件、CR register、Owner authority 均明載 AMBP_R21_ADMITTED_PRIMARY_EXECUTABLE_CONSTRUCTION_LOCAL_TEST_ENV_ONLY、主用、可施工、TEST_ENV_ONLY、host_authenticity_verified=false。
- `AC-AES-317`：43 個來源 WP 的 CR 全部 owner_decision_required=false 且有 AI 工程裁決依據，不存在 pending_owner_decisions 或待裁決問題清單。
- `AC-AES-318`：變更任何 CR 為 pending Owner、移除 authorization 或改寫 runtime 版本時，r21 validator 與負向破壞測試必須拒絕。
- `AC-AES-319`：R21-SOURCE-MANIFEST.json 列出兩個 SESSION 的 HANDOFF、主報告、RCA/政策包與整合檔，逐檔 bytes/sha256 與實檔一致。
- `AC-AES-320`：43/43 來源 WP 均可反查到 convergence 或 policy backlog、研究報告與 r21 CR/task；24 條新需求皆有來源與 source_refs。
- `AC-AES-321`：刪除、替換或竄改任一列帳來源後，來源反向檢查與負向破壞測試必須失敗而非降級為摘要通過。
- `AC-AES-322`：r20 tree digest、sources.json SHA-256、bundle digest 與既有 59-file pinned tree 在 r21 建置前後完全相同。
- `AC-AES-323`：r20 validator 在 r21 建置後仍回傳 ok=true、159 REQ/238 DAG/315 AC 與 0 errors。
- `AC-AES-324`：負向測試修改任一 r20 檔案、sources 或歷史 evidence 時，r21 validator 必須回報 history mutation 並拒絕。
- `AC-AES-325`：WP-COVERAGE/CR-REGISTER/DAG 三份投影一致列出 43 個唯一來源 WP、43 個唯一 r21 task，且全部狀態為 ADMITTED_FOR_CONSTRUCTION / NOT_STARTED。
- `AC-AES-326`：FINAL-FULL-CLOSE 必須依賴 GATE-G0..GATE-G5，所有 gate 依賴具名 WP task；scope_reduction_allowed=false、partial_acceptance_allowed=false、full_quantity_required=true。
- `AC-AES-327`：負向測試移除任一 WP、把任一 WP 標成 OPTIONAL/DONE/PASS_TESTED、或讓 final gate 不依賴任一 G0–G5 gate 時必須被拒絕。
- `AC-AES-328`：R21-DECISION-RECORDS.json 逐條列出 D1–D6 的 ADOPTED_DECISION、C-01..C-16 的 resolution、12 errata 與 11 root causes 的採納位置。
- `AC-AES-329`：所有 decision 狀態為 ADOPTED_BY_AI_UNDER_OWNER_AUTHORIZATION 或 ADOPTED_BY_POLICY，pending_owner_decisions=[]。
- `AC-AES-330`：負向測試寫入 PENDING_OWNER、遺漏任一 C-01..C-16、或把 policy conflict 改回待決時必須失敗。
- `AC-AES-331`：G0 實作清單、所有權、依賴、回滾與 receipt schema 均存在；CURRENT 產生器只輸出 verified refs，root move 受 quiescence lock 保護。
- `AC-AES-332`：CI 收集日誌同時包含 v1/tests 與 tests；release gate 以突變 subject 負測回傳 DENY；唯讀 negative wrapper 執行前後 r20 tree/sources hash 不變。
- `AC-AES-333`：convergence receipt 對缺值回傳 null/NOT_MEASURED，安全衛生索引 dry-run 對 tracked/history/唯一副本 0 路徑；任一項違反即 G0 fail-closed。
- `AC-AES-334`：evidence graph 對全部既有 315 AC 與新增 72 AC 皆有 owner-file set 或明示 UNKNOWN；未知節點升級 FULL，不得跳過。
- `AC-AES-335`：cache key 對政策 digest、oracle、fixture、helper、scope、toolchain、runner、platform、Python、依賴、env 任一變動皆 miss；raw 與 LF/BOM 正規化 semantic index 分離。
- `AC-AES-336`：增量 manifest 結果与 full rebuild 相同、完整 verify 仍掃 100% leaves；shadow gate 每次都跑 full backstop 且 fresh FSAR 永不由 cache 取代。
- `AC-AES-337`：replay corpus 至少含假完成、digest/quote 偽造、finding 缺項、severity 白名單、未知依賴、CRLF/BOM、cache tamper、docs-only chore 等案例，全部凍結來源 hash 與 expected verdict。
- `AC-AES-338`：shadow_router/shadow_pdp 指標可從 receipts 重算；未達門檻、任一高危 miss 或未解差異時自動維持 shadow，activation predicate 回傳 HOLD 而非 ACCEPT。
- `AC-AES-339`：負向測試刪除案例、降低門檻、把未量測值填 0、或以單一 shadow 旗標控制另一個 shadow 時必須拒絕。
- `AC-AES-340`：封閉 schema 正測通過，missing/extra/wrong-type/foreign-key 全部拒絕；validator 由單一 schema 生成且不複製 PA/CKRS 領域邏輯到 AES。
- `AC-AES-341`：同 family 連續第 2 次 blocking 觸發 ESCALATE_REQUIRE_RCA_AND_CLASS_FIX；不同 family 不共用計數；第 3 次同實例 patch 被阻塞。
- `AC-AES-342`：安全、證據偽造、scope bypass、credential exposure、historical rewrite、claim-before-evidence 等 protected classes 降級嘗試全部拒絕；未 curation 的 fuzz finding 不得 blocking 或 PASS。
- `AC-AES-343`：feedback envelope 必含 execution/stdout/artifact digests、checks 狀態、verdict、advisory_judge；malformed/duplicate key/missing digest/timeout/crash 永不 PASS。
- `AC-AES-344`：generated test-fail 未經 clean N/N reproduce 與 independent oracle digest 不得轉 CONFIRMED/blocking；刪除或 skip 舊測/未許可 mock 被 ratchet 阻塞。
- `AC-AES-345`：負向測試以 judge-only、NaN/Inf、缺 tolerance、partial-success 或無 next_action feedback 嘗試 PASS 時全部拒絕。
- `AC-AES-346`：envelope 編譯結果列出 effective tools/egress/sandbox/obligations 與 policy/schema digest；out-of-envelope 動作在副作用前 0 效果。
- `AC-AES-347`：子 grant 提高權限、工具輸出注入新指令、stale policy/schema digest、或無有效 lease 的呼叫全部拒絕。
- `AC-AES-348`：宿主 hook 缺失或崩潰/逾時時 fail-closed 且 claim 帶 HOST_NOT_ENFORCEABLE/HOST_NOT_ENFORCED；不得以模型自報替代實際 gate 收據。
- `AC-AES-349`：超過單次/累計/rolling budget 或未知 cost 保守預留時，dispatch 前 DENY；拆單/改名/子代理不重置累計。
- `AC-AES-350`：BLOCKED_UNKNOWN 只允許 RECONCILE 或有權限人工路徑；family 第 3 次同實例 patch 被阻塞；非 outcome-predicate PASS 的 verdict 的 acceptance_digest=null。
- `AC-AES-351`：DEGRADED_PARTIAL 必列 artifact digest、完成/遺漏、critical invariant 狀態、resume cursor 與不可自動續跑原因，永不標 ACCEPTED。
- `AC-AES-352`：record-result 缺有效 decision_id、artifact manifest 或 verifier PASS 時拒絕；CLI 與既有 runtime 均經同一 wrapper，無旁路 DONE。
- `AC-AES-353`：CKRS jit-advance 由 wrapper 真實呼叫；O8/節點 DONE 必須有 canonical artifact/evidence，不接受純字串或空 JSON。
- `AC-AES-354`：CLOSEOUT 的治理欄位可從 receipts 重算；未量測為 null，且明確呈報實際執行 vs 只掛載差異。
- `AC-AES-355`：文件宣稱均可反向解析到 gate receipt/digest；缺 receipt 的 RELEASED/ACCEPTED/COMPLETE 字串被判未宣稱且 gate FAIL。
- `AC-AES-356`：registry 對帳以 ID set 比對，missing/duplicate/unknown ID 需 disposition proof；只改 count 或人工對齊不通過。
- `AC-AES-357`：負向測試加入 claim-before-evidence、遺失 finding 或重複 ID 時皆拒絕結案。
- `AC-AES-358`：模型能力准入交集（model∩provider∩harness∩policy）有真實 catalog/A-B receipt；無證據前 router 與 fallback 保留，不發優越/變慢因果宣稱。
- `AC-AES-359`：所有 CLI 入口 --help 含最小範例與錯誤碼；驗證命令可從文件直接重跑，猜參數格式次數目標為 0。
- `AC-AES-360`：CKRS evidence 通道有單一 owner 與實際 consumer receipt；lane 回傳只帶 digest/切片且通過 fidelity 測試；host-neutral adapter 在無 Codex 執行檔環境回報明確 UNKNOWN/HOST_NOT_ENFORCEABLE 而非硬編路徑。
- `AC-AES-361`：policy_pack.v1.0.admitted.json 通過 policy_pack.schema.json 封閉 schema 驗證，policy_digest 與 R21-POLICY-ADMISSION.json 一致。
- `AC-AES-362`：計數固定 14 decision classes、14 forbid rules、4 exception classes、5 content defaults、18 terminology entries；所有未量測門檻仍為 null/NOT_MEASURED。
- `AC-AES-363`：policy pack 狀態為 ADMITTED_PRIMARY_POLICY_PACK_R21、effective=true，且 bound 到 r21 Owner authority；負向測試修改 forbid 或加入 unknown top-level field 時 schema 失敗。
- `AC-AES-364`：policy pin、decision_id 與 hash chain 在相同輸入下 deterministic，竄改 receipt/seq/prev hash 或 stale policy_digest grant 均 DENY。
- `AC-AES-365`：verify_grant 覆蓋 ALLOW/ESCALATE_HOLD/DENY_FORBID 三態與 PA 三 phase；effects begin、record-result、acceptance 缺 decision/obligation 證據時 fail-closed。
- `AC-AES-366`：預算 ledger 涵蓋 wall/tool/tokens/verification 四單位與 single/cumulative/24h，UNKNOWN 保守預留且不可拆單；RELAX 需 guardian+replay+plain-language notice，TIGHTEN/CLARIFY 自動且可 revert。
- `AC-AES-367`：shadow_pdp 只記錄不裁決、旗標逐 decision class；未達 shadow 門檻時不影響 runtime verdict。
- `AC-AES-368`：工具 registry 中 OPA/Cedar/cedarpy 為 SUPPORT_ONLY、OpenFGA/Gatekeeper 為 CANDIDATE_EVAL；runtime dependency 檢查 0 命中。
- `AC-AES-369`：差異工具缺失/版本不符/崩潰時回傳 NOT_RUN/INSUFFICIENT，不得阻斷 runtime 或以差異結果冒充 PASS。
- `AC-AES-370`：r21 TOOLCHAIN-REGISTRY.json 至少 234 項、id 唯一，所有 r20 229 項逐 id/disposition 保留，5 個新增政策差異工具具名且有 anti_degradation_rule。
- `AC-AES-371`：所有 ACTIVE_REQUIRED/ACTIVE_REQUIRED_CONSUMED 與新增工具均填 owner/consumer/acceptance/rollback/source_refs；空白或未具名項目為 0。
- `AC-AES-372`：負向測試移除任一 r20 項目、把 ACTIVE_REQUIRED 降為 SUPPORT_ONLY/REJECTED、或移除 anti_degradation_rule 時 validator 必須拒絕。
- `AC-AES-373`：Ownership matrix 對 43 WP 均指派明確 owner repo/角色，Main 是唯一 canonical merge/state writer；並行 lane 重疊 write_scope 拒絕。
- `AC-AES-374`：architecture scan 顯示 new_runtimes=0、new_schedulers=0、new_daemons=0、new_registries=0、owner_count=1、canonical_writer=Main。
- `AC-AES-375`：負向測試加入第二 canonical writer/重疊平行 write scope/第四 runtime 宣稱時必須失敗。
- `AC-AES-376`：IMPLEMENTATION-ENTRY 與 runbook 把 43 WP 映射到 Native Goal/Plan/task/write_scope/gate 命令，含 resume/rollback 與停止條件。
- `AC-AES-377`：resume 測試不重置回合、預算、family count 或 active effect；四例外以外無 Owner 互動需求；逾時/缺證據自動 hold。
- `AC-AES-378`：文件與 receipts 不出現 J5/formal qualification/production release/host authenticity 的超額宣稱；可選待辦明列且不阻斷本地施工。
- `AC-AES-379`：AES intent_binding_v1 與 PA compiler_v1 對 r21 ledger、anchor、atom、PRESERVED projection 驗證成功；ledger_digest 與 bundle/scope 一致。
- `AC-AES-380`：bundle PACK01/PACK02 均包含 active atom quote 與 projection text；r21 scope 的 intent_active_atoms/projection 與 ledger exact 相等。
- `AC-AES-381`：負向測試改動 quote、projection、trusted pin、raw evidence sha 或把 legacy/unverified 升為 OWNER_EXPLICIT 時拒絕。
- `AC-AES-382`：validate_r21.py 自檢 0 errors，r20 validator、r20 pinned tree、strict bundle、scope/oracle、policy schema、intent ledger 全部 PASS。
- `AC-AES-383`：negative harness 在 temp copy 內執行全部突變且全數 rejected；不得覆寫 sealed 證據；AES 全套 pytest 通過。
- `AC-AES-384`：fresh independent review receipt 對最終 subject digest 回報 ACCEPT、blocking=0；gap register 明列 43 WP NOT_STARTED、HOST_NOT_ENFORCEABLE、unmeasured null 與 optional 非阻斷邊界。
- `AC-AES-385`：delivery manifest 覆蓋 r21 tree、run artifacts、review receipts 與 policy pack，檔案 sha256/bytes 全數一致。
- `AC-AES-386`：secret scan findings=0，未出現憑證值或私鑰；push 不使用 force、不改 ruleset、不覆寫歷史 tag/ZIP。
- `AC-AES-387`：remote readback 的 target branch/commit/tree 與本地推送相符；closeout/handoff 明列已完成、未施工 WPs、後續入口與限制。

## SBB decision consumption（PACK03→PACK04 投影）

- `SBB_DECISION:R16-shared-owner-cee-jit-prefab`：預設 AES control-plane shared harness 單一 owner：CEE DESCRIPTIVE_ONLY、JIT/prefab AES orchestration consumer；CKRS/PA 不 import/copy AES；遷移至 Compiler 需明確 CR 同次完成單一 owner/consumer/duplicate 移除。
- `SBB_DECISION:R16-release-gate-anti-substance-bypass`：release gate 無 fallback：四元件 clean commit/tree/tag/substance diff/consumer/tests/package/install/readback 缺一即 BLOCK；AES-only、version-only、cache-only、dirty WIP、self-report 全拒，未全關不得自動 release。
