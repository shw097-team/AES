# AMBP r17 — Construction Tasks

> **r18 closure supersession:** `AMBP/r18` closes the 78 product ACs (AC-AES-229..306) and 26 construction CRs as `PASS_TESTED` / `CLOSED_R18_CONSTRUCTION_TESTED` using owner-repo code, tests and receipts (see `AMBP/r18/evidence/R18-CLOSURE-RECEIPT.json`). Statements below describing r15/r16/r17 planned statuses are historical baseline records.


| Task | Depends | Owner | Expected | Acceptance |
|---|---|---|---|---|
| T01 |  |  | AES 目標、Owner 授權、三主權/紅線凍結，PRODUCT_HOLD/J5 陳述一致 |  |
| T02 | T01 |  | PA-ASES compile 成功；AMBP bundle digest/成員驗證 PASS |  |
| T03 | T01 |  | profile/schema/GoalCard/ExecPlan/LaneMatrix validator 與 negative tests 全綠 |  |
| T04 | T01 |  | 三輪/早停/UNKNOWN/策略上限/並行交易測試全綠 |  |
| T05 | T04 |  | effect_id 重整測試全綠（APPLIED 重用、UNKNOWN reconcile、NOT_APPLIED 一次重試） |  |
| T06 | T03 |  | 現行 host-probe 只依 caller/fixture token 清單回 portable fallback；此結果不得宣稱宿主永久無 Native Plan；R2-P2 真 adapter 另見 T30 |  |
| T07 | T03 |  | 真 CKRS run 或 fixture gate 通過 binding；tamper/stale/缺 receipt 必拒 |  |
| T08 | T03 |  | CEE 描述性 evaluate、預登記一次、holdout 一次、trial cap 測試全綠 |  |
| T09 | T03;T04;T05;T06;T07;T08 |  | CLI 全命令 JSON 契約、doctor、manifest、AMBP bundle 驗證、隔離無 import 測試全綠 |  |
| T10 | T02;T09 |  | pytest 全綠；真 E2E（host probe/CKRS bind/round demo/CEE demo）raw 與 LOOP log 落地 |  |
| T11 | T10 |  | fresh reviewer 審計完成；RCA/修補/回歸後 0 P0/P1，限制明列 |  |
| T12 | T11 |  | 交付 manifest 驗證 PASS、secret scan 0、GitHub AES repo push readback（commit/tree） |  |
| T13 |  |  | AMBP 更新並以 PA-ASES compile 產生 bundle；verify PASS |  |
| T14 | T13 |  | profile/schema/scope/probe/lanes/activation 契約與負測全綠 |  |
| T15 | T14 |  | activation 強制閘門＋單一 active Goal/Plan＋mission-scoped effects＋CLI JSON errors 全綠 |  |
| T16 | T15 |  | CEE digest/holdout/lock/normalization/synthetic claim_scope 硬化全綠 |  |
| T17 | T15 |  | manifest/bundle/CKRS bridge 硬化與負測全綠 |  |
| T18 | T16;T17 |  | pytest 全綠、真 E2E、fresh review 0 P0/P1、manifest/secret scan/push readback/clean clone 驗證 |  |
| T19 |  |  | P-1 curated clone tree/plugin tree 相符、無 upstream remote、manifest/tag 完整 |  |
| T20 | T19 |  | 歷史 r4 compile 成果：sources r4 經 PA-ASES compile 產生 bundle；v0.5 r5 重編由本輪 T28–T38／r5 交付另證 |  |
| T21 | T20 |  | AES v0.5 profile 綁 CKRS 0.5.0、legacy 0.6.1 拒；v0.4 baseline 回歸保留 |  |
| T22 | T21 |  | v0.5 真 run 正測；tamper/legacy 負測 |  |
| T23 | T21 |  | goal_key alias 不可重置；ACCEPTED 必綁 acceptance digest/evidence |  |
| T24 | T21 |  | ckrs_full 缺 binding 拒；M1 single_lane_reason 必填 |  |
| T25 | T21 |  | 非 synthetic 無 provenance → EVIDENCE_UNVERIFIED；synthetic 與一般結果皆 DESCRIPTIVE_ONLY |  |
| T26 | T22;T23;T24;T25 |  | 全套 pytest/E2E/fresh review/secret scan/build/install verify/push readback；LOOP ≤5；邊界保留 |  |
| T27 | T20;T25 |  | Owner 撤回前版相對優勢需求：需求/驗收/profile/文件移除，CEE 僅 DESCRIPTIVE_ONLY；v0.4 歷史保留 |  |
| T28 |  |  | LOCAL_TESTED（R2-P0/REQ-026）：Owner v05/CR-019、baseline inventories、candidate branch 規劃、狀態分離與 errata；原始上游無 diff、baseline tag 不動、現行測試不倒退 |  |
| T29 | T28 |  | LOCAL_TESTED（R2-P1/REQ-027）：vNext contracts/profile/migration、legacy route 保留；schema 負測與舊 SQLite migration 成功 |  |
| T30 | T29 |  | LOCAL_TESTED（R2-P2/REQ-028）：Codex Native Goal/Plan raw parser、NativeBindingReceipt、evidence_class/freshness；fixture 不得充當 strict；無真 raw 只 LIMITED/BLOCKED |  |
| T31 | T29 |  | LOCAL_TESTED（R2-P2/REQ-029）：GoalBinding、append-only PlanRevision、CAS、supersede、invalidation；每 mission ≤1 ACTIVE，舊版 immutable，過期拒 |  |
| T32 | T30;T31 |  | LOCAL_TESTED（R2-P3/REQ-030）：ExecutionGrant/LaneLease/verify-grant、PA strict execute gate、cross-store UNKNOWN/reconcile；DENY/過期/撤銷/錯 scope exit2 零效果 |  |
| T33 | T32 |  | LOCAL_TESTED（R2-P4/REQ-031）：DispatchTicket/HostEventVerification/DelegationReceipt、≥2 native child IDs/time overlap/2 disjoint worktrees/Main merge/regression；threads/sequential 拒 |  |
| T34 | T33 |  | LOCAL_TESTED（R2-P5/REQ-032）：bounded L3、effect_id/attempt_id、AcceptanceReceipt、telemetry UNKNOWN、budget/no-progress、故障注入；UNKNOWN 不重送、NOT_APPLIED 一次 |  |
| T35 | T32 |  | LOCAL_TESTED（R2-P6/REQ-033）：CKRS v0.5 request/handoff/hash binding、task input_digest 引用、0.6.x 拒；結構完整≠語義品質 |  |
| T36 | T34;T35 |  | LOCAL_TESTED（R2-P7/REQ-034）：PA assure/deliver/install/rollback receipts、fresh ReviewerReceipt、AESIntegrationEvidenceManifest、完整跨核 E2E；缺件/tamper/self-review 拒 |  |
| T37 | T36 |  | IMPLEMENTED_LOCAL_TESTED（R2-P7-PG/REQ-035）：Owner 明示 Promotion Gate 前不得改 main pin/lock/tag/identity；enforcement matrix、claim ceiling、HOLD/license/release 不變 |  |
| T38 | T28;T37 |  | IMPLEMENTED_LOCAL_TESTED（R2-P8/REQ-036）：OIRP/AIKD/SBB/RCA/CEE/CI hardened 各自 CR、可選不阻塞核心；不得新增第五 plugin/runtime/entry/required check；完成後仍不改 HOLD/license/release |  |
| T39 | T38 |  | AUTHORIZED_NOW（REQ-037）：AMBP r8 主用＋可執行施工、CR-AES-025、基線凍結、P8 runtime implemented local tested |  |
| T40 | T39 |  | PASS_TESTED（REQ-045）：CKRS 兩紅修復、strict guard 接入 exporter、request/plan/task binding、tree pin 對帳 |  |
| T41 | T39 |  | PASS_TESTED（REQ-038）：同 DB goal binding adoption、binding_json NULL、activation 單一權威；same-DB E2E |  |
| T42 | T39 |  | PASS_TESTED（REQ-037）：Adaptive Routing need/risk→M0–M4；無 host 不升 M3 |  |
| T43 | T41 |  | PASS_TESTED（REQ-039/040）：OIRP＋AIKD executable runtime 與負測 |  |
| T44 | T43 |  | PASS_TESTED（REQ-041）：CEE DESCRIPTIVE_ONLY、退役 claim 拒、evidence verification 加嚴 |  |
| T45 | T39 |  | PASS_TESTED（REQ-042/043）：SBB 狀態機＋RCA Specialist runtime 與 agent config |  |
| T46 | T41;T43;T44;T45 |  | PASS_TESTED（REQ-044）：strict gate/Assure/Deliver/evidence 加嚴；trusted root/DB/ACL/fencing |  |
| T47 | T46 |  | PASS_TESTED（REQ-046）：host raw export、真實 host probe、local lanes receipts、hash-pinned CI candidate |  |
| T48 | T46;T47 |  | PASS_TESTED（REQ-046）：整合 dogfood T-G28、recompile、fresh review、manifest/secret scan |  |
| T49 | T48 |  | PASS_TESTED（REQ-037/047）：AMBP r8、plugin-dist runtime 同步、lock/profile/bundle、secret scan 0 |  |
| T50 | T49 |  | PASS_TESTED（REQ-046/047）：版本化 promotion／安裝回讀與工具鏈掛載驗證 |  |
| T51 | T50 |  | PASS_TESTED（REQ-048）：R2-P8 remediation 全量回歸、dogfood、fresh review、install/readback、GitHub push |  |
| T52 | T51 |  | PASS_TESTED（REQ-049）：DOP purpose/nonblocking profile＋governance_route 正負測 |  |
| T53 | T52 |  | PASS_TESTED（REQ-049）：advisory 非阻斷、安全仍阻、REPAIR_INTERNAL/DEGRADE_SCOPED_LIMITED |  |
| T54 | T52 |  | PASS_TESTED（REQ-050）：RCC universe/lineage exact-set；孤兒/cycle/降級拒 |  |
| T55 | T54 |  | PASS_TESTED（REQ-051）：closure CLI project/verify/summary 正負測 |  |
| T56 | T54 |  | PASS_TESTED（REQ-052）：TRC obligation 15 欄位/deadline/狀態分離；SBB 零副作用 |  |
| T57 | T56 |  | PASS_TESTED（REQ-053）：tools project/verify CLI；UNRESOLVED pin/orphan/unqualified 拒 |  |
| T58 | T55,T57 |  | PASS_TESTED（REQ-054）：14 能力路由四狀態；triggered 未調用/orphan/未考慮拒 |  |
| T59 | T58 |  | PASS_TESTED（REQ-055）：EDL Tier B 真缺陷 same-task red→green；動態 metadata；REJECTED 負測 |  |
| T60 | T52,T58 |  | PASS_TESTED（REQ-056）：CI pinned sibling/hash-locked/root harness；native missing 負測；ruleset 不變 |  |
| T61 | T55,T56 |  | PASS_TESTED（REQ-057）：closure_preflight positive STRUCTURAL_PASS_ONLY；4 負測 FAIL_CLOSED exit1 |  |
| T62 | T55 |  | PASS_TESTED（REQ-058）：Owner summary；缺值 NOT_MEASURED、不填零 |  |
| T63 | T58,T62 |  | DOC_CONTRACT_TESTED（REQ-059）：具名工具/選型/工作流矩陣；防降級/退役 claim 檢查 |  |
| T64 | T53,T57,T58,T59,T60,T61,T62,T63 |  | PASS_TESTED（REQ-060）：AMBP r9 四 PACK/bundle/OpenSpec/CR-AES-026/AC-78..97；版本 0.8.0；PLANNED=0 |  |
| T65 | T64 |  | PASS_TESTED（REQ-060）：plugin-dist runtime/profile/lock/bundle 同步；verify_bundle digest 一致 |  |
| T66 | T65 |  | PASS_TESTED（REQ-060）：release ZIP v0.8.0、manifest/secret scan/install readback |  |
| T67 | T64,T65 |  | PASS_TESTED（REQ-060）：AES/PA/CKRS 全量回歸＋Tier A dogfood＋EDL＋closure preflight raw |  |
| T68 | T67 |  | PASS_TESTED（REQ-060）：r9 自檢（破壞性缺漏/來源反向/整合回歸/飄移/覆蓋/防降級/可行/治理） |  |
| T69 | T66,T68 |  | PASS_TESTED（REQ-060）：commit/push/tag v0.8.0/remote readback；歷史 bytes 不改寫 |  |
| T70 | T69 |  | PASS_TESTED（REQ-061）：OpenSpec 2.4.1/mise 2026.12.14/REA 7.2.0/Node 24.24.0/zizmor 1.33.1 實際安裝＋版本探針 |  |
| T71 | T70 |  | PASS_TESTED（REQ-062）：qualify_toolchain_r10.py 執行 8 工具真實命令並產生 ACTIVE TRC receipts |  |
| T72 | T69 |  | PASS_TESTED（REQ-063）：D1 closure strict plan_revision/contract_digest/mission identity 修補 |  |
| T73 | T69 |  | PASS_TESTED（REQ-064）：D2 tools project canonical sources.json DAG 與逗號/分號解析修補 |  |
| T74 | T72,T73 |  | PASS_TESTED（REQ-067）：真實缺陷 D1/D2 red→修補→同 oracle 綠 EDL Tier B 報告 |  |
| T75 | T71,T72,T73 |  | PASS_TESTED（REQ-065）：loop audit/status 整合 RCC/TRC/JIT/EDL/DOP fail-closed |  |
| T76 | T75 |  | PASS_TESTED（REQ-066）：14 能力 JIT routing decisions 全量具名並由 loop audit 驗證 |  |
| T77 | T76 |  | PASS_TESTED（REQ-068）：DOP purpose/nonblocking 強制、owner_decision_required=[]、optional 非阻斷 |  |
| T78 | T71,T77 |  | DOC_CONTRACT_TESTED（REQ-069）：r10 具名工具矩陣、無候選/缺口詞樣、防降級 |  |
| T79 | T74,T75,T76,T77,T78 |  | PASS_TESTED（REQ-070）：AMBP r10 sources/四 Blueprint/OpenSpec/CR-027/auth r12/bundle 重編 |  |
| T80 | T79 |  | PASS_TESTED（REQ-070）：版本 0.9.0/r10 profile/lock/plugin-dist/release zip 同步 |  |
| T81 | T80 |  | PASS_TESTED（REQ-071）：r10 evidence（toolchain/EDL/loop audit/pytest/secret scan/install probe/release receipt/self-check） |  |
| T82 | T74,T81 |  | PASS_TESTED（REQ-071）：AES full pytest＋PA/CKRS 回歸＋CI 同 SHA success |  |
| T83 | T82 |  | PASS_TESTED（REQ-072）：commit/push/tag v0.9.0/Release/readback；歷史 r9/舊 tags bytes 保留 |  |
| T84 | T83 |  | PASS_TESTED（REQ-077）：8 工具真實 probe＋下游 consumer receipts；qualification 與 consumption 分離 |  |
| T85 | T84 |  | PASS_TESTED（REQ-073,REQ-074）：generic FSOC/lineage/Oracle Lock/scope preservation |  |
| T86 | T84 |  | PASS_TESTED（REQ-076,REQ-077）：verified execution ledger + FSAR review + 真消費 |  |
| T87 | T85 |  | PASS_TESTED（REQ-075）：TASK/PHASE/MISSION 分離、CAS、idempotent full-scope terminal gate |  |
| T88 | T84 |  | PASS_TESTED（REQ-077）：derived trigger + strict JIT 檔案/kind/digest/consumer 驗證 |  |
| T89 | T85 |  | PASS_TESTED（REQ-078）：SBB decision records、fit-gap、consumer task、rollback |  |
| T90 | T89 |  | PASS_TESTED（REQ-078,REQ-087）：Compiler PACK03 消費 SBB decision_id/output_digest；單核雙入口 |  |
| T91 | T85 |  | PASS_TESTED（REQ-080）：structural projection 隔離、generic IDs、can_accept_mission=false |  |
| T92 | T87 |  | PASS_TESTED（REQ-079）：remaining outcomes、next ready tasks、phase open、bounded counters |  |
| T93 | T84 |  | PASS_TESTED（REQ-081）：D3/D4 red→修補→same oracle 機械比對 report；動態版本 |  |
| T94 | T86,T91 |  | PASS_TESTED（REQ-082）：DF-01..20 + FS/SBB 負向/正向實際測試 |  |
| T95 | T86 |  | PASS_TESTED（REQ-083,REQ-084）：FSAR role + distinct-context 全量 review |  |
| T96 | T85 |  | PASS_TESTED（REQ-085）：lineage、CR-028、auth-r13、current truth |  |
| T97 | T89 |  | DOC_CONTRACT_TESTED（REQ-086）：具名工具/技術/工作流覆蓋矩陣、防降級 |  |
| T98 | T90,T96 |  | PASS_TESTED（REQ-087）：AMBP r11 92 REQ/105 task/153 AC、四 Blueprint/OpenSpec/bundle |  |
| T99 | T98 |  | PASS_TESTED（REQ-087）：GOAL/MASTER/README/profile/plugin bindings 同步 |  |
| T100 | T99 |  | PASS_TESTED（REQ-088）：0.10.0/r11 版本、plugin runtime/scripts、release ZIP |  |
| T101 | T100 |  | PASS_TESTED（REQ-088）：manifest verify、isolated install tree match、LKG rollback |  |
| T102 | T93,T94,T95,T101 |  | PASS_TESTED（REQ-089）：full-scope runner/FSAR acceptance、loop audit STRUCTURAL_PASS_ONLY |  |
| T103 | T102 |  | PASS_TESTED（REQ-089）：AES/PA/CKRS pytest 全綠、secret scan 0 |  |
| T104 | T103 |  | PASS_TESTED（REQ-090）：commit/push/tag v0.10.0/Release/readback；歷史 tags 保留 |  |
| T105 | T97,T103 |  | PASS_TESTED（REQ-091,REQ-092）：self-check/漂移/覆蓋/非阻斷/交接完整 |  |
| T106 | T105 |  | PASS_TESTED（REQ-093,REQ-094,REQ-095）：FSOC v2 full universe/authority/parent/CR/Oracle mapping/metric |  |
| T107 | T106 |  | PASS_TESTED（REQ-096）：full_scope_evidence registration + runner sha + unregistered reject |  |
| T108 | T106 |  | PASS_TESTED（REQ-097）：RoundGuard binding guard / no second Mission terminal |  |
| T109 | T106 |  | PASS_TESTED（REQ-098）：revise_plan revoke tickets/grants, release leases, invalidate results |  |
| T110 | T106 |  | PASS_TESTED（REQ-099）：SBB digest/fit-gap/why-reject/consumer proof |  |
| T111 | T106 |  | PASS_TESTED（REQ-100）：strict derived trigger_basis + artifact digest/kind integrity |  |
| T112 | T106 |  | PASS_TESTED（REQ-101）：TRC probe/consumer strict fields + registry errors fail closed |  |
| T113 | T106 |  | PASS_TESTED（REQ-102）：D5/D6 paired manifests, computed same_oracle, dynamic regression count |  |
| T114 | T113 |  | PASS_TESTED（REQ-103）：docs/version/AGENTS drift sync + forbidden token scan |  |
| T115 | T107,T110,T111,T112,T113 |  | PASS_TESTED（REQ-104）：AMBP r12 106/119/177 + auth r14/CR029 + bundle compile |  |
| T116 | T108,T109,T114,T115 |  | PASS_TESTED（REQ-106）：version 0.11.0/r12 profile/lock/plugin-dist/zip |  |
| T117 | T115 |  | PASS_TESTED（REQ-105,REQ-106）：full pytest + r12 evidence + loop audit + secret/install/manifest |  |
| T118 | T116,T117 |  | LOCAL_MECHANISM_TESTED（REQ-105）：full-scope runner/ledger/trusted registration/Mission Gate E2E 機制本地測試；交付 FSAR ACCEPT/finalization 由 FSAR 後 gate 寫入並以 AMBP/r12/FULL-SCOPE-ACCEPTANCE.json 為準 |  |
| T119 | T118 |  | PENDING_REMOTE_DELIVERY（REQ-106）：commit/push/tag v0.11.0/Release/readback/CI 於交付階段執行，以 evidence/r12/remote-readback.json 為準 |  |
| T120 |  |  | source-authority-intent register；Owner chronology、衝突/撤回、role/missing 全帳 [REQ:109,125] |  |
| T121 |  |  | current capability/contract inventory；SHA tree/API/tests/ruleset/106 outcomes/7 advisory [REQ:107,125] |  |
| T122 |  |  | actual host/model/provider matrix with raw receipts or honest LIMITED boundary [REQ:122,123] |  |
| T123 | T120,T121,T122 |  | native-overlap KEEP/MERGE/EXTEND/RETIRE register 與反證 [REQ:108,114] |  |
| T124 | T123 |  | stage admission/invalidation graph；RRR→ABAR→Grant→FSAR 與 stale propagation [REQ:113,116] |  |
| T125 | T121,T122 |  | CKRS reuse/invoke/discard matrix；六能力、CLI/plugins/fallback [REQ:110] |  |
| T126 | T120,T125 |  | 45 REQ/32 drift/source semantic closure；raw/structural/semantic/JIT 四層 [REQ:110,128] |  |
| T127 | T126,T125 |  | AES-KB/PKW/Code KG 知識體系、ACL/locator、增量策略 [REQ:128] |  |
| T128 | T120,T124,T126 |  | four PACK/六 payload/Delta/domain profiles/OIRP mapping [REQ:112,116] |  |
| T129 | T121,T128 |  | shared SBB decision 與 actual dual consumer；同 decision_id/digest [REQ:111] |  |
| T130 | T124,T129 |  | Execute/Assure/Deliver plan；九閘門、TRC 消費、A1/A2 修補 [REQ:118,119] |  |
| T131 | T130,T125 |  | bounded root-cause contract；RCA R0–R3、UNKNOWN reconcile、3 rounds/2 strategies [REQ:118,123] |  |
| T132 | T123,T125,T127 |  | JIT Context/Skill/Harness applicability/composition/no-overlap [REQ:119,114] |  |
| T133 | T132 |  | qualified prefab lifecycle；version/expiry/positive-negative replay/actual consumer [REQ:119,121] |  |
| T134 | T124,T130,T131 |  | positive/negative/full-scope contracts；exact oracle/FSOC/fresh FSAR [REQ:115,126] |  |
| T135 | T126,T127,T129 |  | all SRC inventory + semantic applicability/adopt-reject；10 卷 242 SRC [REQ:110,128] |  |
| T136 | T122,T132,T133,T134 |  | CEE descriptive + cost/recovery/complexity baseline + held-out [REQ:123] |  |
| T137 | T128,T129,T130,T131,T133,T134,T135,T136 |  | one canonical research report→single AMBP handoff + fresh RRR [REQ:112,126] |  |
| T138 | T204 |  | Baseline+Migration: 106 outcomes/historical bytes preserved；v1 CR active；版本矩陣與 lineage 一致 [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T139 | T138 |  | Thin Commander: 無第二 scheduler；deterministic routing 對非法輸入 fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T140 | T139 |  | Native PLAN & Review: 單一 ACTIVE plan；PLAN 僅提案；fresh reviewer read-only 無 terminal [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T141 | T140 |  | Shared knowledge: raw/source hash/version/ACL/EvidenceSpan；檢索/知識路由與失效可驗 [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T142 | T141 |  | CKRS/AIKD: 六能力+provenance/invalidation；242 語義/AIKD 缺口誠實；無假 QMD [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T143 | T142 |  | OIRP/AMBP vNext: 四 PACK/六 payload/Delta/雙向 trace/向後匯入/schema fail-closed [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T144 | T143 |  | SBB/Tool: Design Decision→TRC qualified/consumed；同 digest 雙消費者；防降級 [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T145 | T144 |  | FDE Execute/Assure/Deliver: 真 task effect/tests/A1-A2/install/readback/rollback；UNKNOWN reconcile [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T146 | T145 |  | RCA/Recovery: 唯一 terminal、受影響失效、無重置、3 rounds/2 strategies、resume 保持 [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T147 | T146 |  | Prefab/RSI: qualified reuse/expiry/positive-negative replay/consumer/rollback [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T148 | T147 |  | Native E2E/Full Regress: 代表任務+106 inherited closure+exact oracle+fresh FSAR；真實 host raw 或如實邊界 [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T149 | T148 |  | Packaging/Release: clean install/CI/readback/release grant/secret scan/LKG rollback [REQ:108,114,119,120,121,124,126,127,129,130] |  |
| T150 | T125 |  | version-matrix; CKRS live binding/receipt；版本 label vs bytes 一致 [REQ:107,110,119,122,123,126,128,130] |  |
| T151 | T150 |  | matched 3-arm CEE raw/provider/held-out；無 raw 保持 null/LIMITED [REQ:107,110,119,122,123,126,128,130] |  |
| T152 | T150 |  | AIKD 45 REQ/32 drift obligations ledger；disposition/反證 [REQ:107,110,119,122,123,126,128,130] |  |
| T153 | T152 |  | corpus coverage；原始 AIKD ZIP/NRTV 或明列 OPEN/HOLD；242 語義獨立 [REQ:107,110,119,122,123,126,128,130] |  |
| T154 | T150 |  | retrieval trials/ACL/raw locator；QMD 模型/能力真實 probe 或 blocked [REQ:107,110,119,122,123,126,128,130] |  |
| T155 | T152,T154 |  | context contract；來源/版本/ACL/需求/預算/consumer [REQ:107,110,119,122,123,126,128,130] |  |
| T156 | T150,T151,T154 |  | JIT state/DAG；trigger_basis、exact-set、receipt、無假冒完成 [REQ:107,110,119,122,123,126,128,130] |  |
| T157 | T155,T156 |  | prefab eval；版本/expiry/positive-negative replay/actual consumer [REQ:107,110,119,122,123,126,128,130] |  |
| T158 | T156 |  | claim ledger/evidence verification；多起源、INSUFFICIENT 保留 [REQ:107,110,119,122,123,126,128,130] |  |
| T159 | T156,T158 |  | RCA handoff/root route；R0–R3、反證、UNKNOWN [REQ:107,110,119,122,123,126,128,130] |  |
| T160 | T152,T154,T155,T158 |  | same-digest OIRP/SBB/FDE consumer receipts；RRR fresh [REQ:107,110,119,122,123,126,128,130] |  |
| T161 | T151,T153,T157,T159,T160 |  | research-handoff + fresh RRR；未全證不升 PASS [REQ:107,110,119,122,123,126,128,130] |  |
| T162 | T121 |  | Compiler capability/version/artifact source map；無未知 P0 [REQ:109,111,112,113,116,125,130] |  |
| T163 | T162 |  | 唯一 writer/plan/terminal；無第四 runtime；權限矩陣 [REQ:109,111,112,113,116,125,130] |  |
| T164 | T162,T163 |  | 全部 mandatory atom disposition；衝突 HOLD；角色/來源裁決 [REQ:109,111,112,113,116,125,130] |  |
| T165 | T164,T152,T158 |  | 原意不被 SUPPORT 升格；CKRS/RRR 同 digest consumer [REQ:109,111,112,113,116,125,130] |  |
| T166 | T162,T165 |  | 一份 SBB decision 兩消費；六級選型；無 grant 不安裝 [REQ:109,111,112,113,116,125,130] |  |
| T167 | T164,T165,T166 |  | AMBP 六 payload/Delta/immutability/受影響節點/零孤兒 [REQ:109,111,112,113,116,125,130] |  |
| T168 | T167 |  | 雙向 traceability/traceability gate；需求↔任務↔AC↔來源 [REQ:109,111,112,113,116,125,130] |  |
| T169 | T163,T167,T168,T155 |  | JIT context/skills/harness/plan；必要約束零遺失 [REQ:109,111,112,113,116,125,130] |  |
| T170 | T169,T157 |  | verified prefab lifecycle；無單次成功自升格；失效 fallback [REQ:109,111,112,113,116,125,130] |  |
| T171 | T169,T170,T151 |  | CEE descriptive；缺值 null；不作 superiority gate [REQ:109,111,112,113,116,125,130] |  |
| T172 | T167,T169,T158 |  | RRR/ABAR/FSAR 分層、fresh、stale invalidation；無自審 [REQ:109,111,112,113,116,125,130] |  |
| T173 | T162,T163,T164,T165,T166,T167,T168,T169,T170,T171,T172,T161 |  | canonical AMBP candidate + admission receipt；不直接施工 [REQ:109,111,112,113,116,125,130] |  |
| T174 | T121 |  | FDE source/version/artifact map；label vs bytes/CKRS pin 正規化 [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T175 | T174,T187 |  | native overlap/duplicate-authority negative；真 child/worktree 或 honest boundary [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T176 | T174,T157,T172 |  | RCA routing contract/case studies/counterevidence；R0–R3 [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T177 | T174,T188 |  | effect state machine/crash matrix/raw-negative；Grant/Lease/Fence [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T178 | T175,T177,T169 |  | task context contract/native host receipts；Task Harness [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T179 | T174,T166 |  | TRC qualification matrix/tools register；actual consumer/rollback [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T180 | T176,T177,T178,T179 |  | Execute case ledger/behavior readback；no caller self-auth [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T181 | T177,T180,T167 |  | Assure tracking/A1-A2 parser patch/raw attacks/tests；Oracle Lock [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T182 | T181,T192,T172 |  | review handoff/attacks；shared reviewer fresh/read-only/no repair [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T183 | T180,T181,T182 |  | delivery trace/install-readback/rollback/LKG；真入口 [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T184 | T176,T180,T183,T160 |  | prefab validity/CEE descriptive ledger；missing=null [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T185 | T174,T175,T176,T177,T178,T179,T180,T181,T182,T183,T184,T197,T161,T173 |  | canonical FDE research/engineering handoff + risk register [REQ:111,113,115,117,118,119,122,123,126,129,130] |  |
| T186 | T120 |  | authority register；exact locator/consumer/conflict disposition [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T187 | T186 |  | native overlap KEEP/MERGE/RETIRE register；counterevidence/consumer [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T188 | T186 |  | state transition/sole-terminal proof；guard/raw per edge [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T189 | T187,T188 |  | single plan revision/L0-L2 planning boundary；affected closure [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T190 | T186 |  | host matrix supported/unsupported/unknown + raw hashes or LIMITED [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T191 | T188,T190 |  | RRR profile；ADMITTED_FOR_AMBP/HOLD；fresh review receipt [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T192 | T188,T191 |  | ABAR profile 12 axes；preconstruction admission；reject FSAR substitution [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T193 | T190,T192 |  | FSAR/Task shared reviewer profile；global vs task/phase distinct [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T194 | T187,T189,T190 |  | JIT seven-duty applicability matrix/consumer receipt/retirement [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T195 | T188,T189,T193 |  | earliest-affected-stage graph；persist stale invalidation；preserve unaffected [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T196 | T190,T194,T195 |  | CEE descriptive ledger；missing telemetry=null；no superiority claim [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T197 | T186,T187,T188,T189,T190,T191,T192,T193,T194,T195,T196 |  | canonical report + AMBP candidate requirements + fresh global RRR [REQ:108,109,113,114,115,116,117,119,121,122,123,126,130] |  |
| T198 | T12,T18,T26,T27,T40,T42,T88,T92,T104,T119 |  | baseline/source index/hash + r12 106-outcome lineage closure；authority, scope, non-goals frozen；no missing blocking [REQ:124,126,129,130] |  |
| T199 | T198,T137 |  | source reverse + six R0 integrated；all source refs/CR crosswalk present [REQ:124,126,129,130] |  |
| T200 | T199,T161,T173,T185,T197 |  | architecture/contracts/roles/tools/workpackages complete；no shrink/downgrade [REQ:124,126,129,130] |  |
| T201 | T200 |  | AMBP compiled；130 REQ/208 DAG/228 AC/bundle digest/OpenSpec two-way trace PASS [REQ:124,126,129,130] |  |
| T202 | T201 |  | all destructive/source-reverse/regression/drift/coverage/tool/feasibility/owner/E2E/unattended/conflict/blocker/link/governance audits complete with findings [REQ:124,126,129,130] |  |
| T203 | T202 |  | RCA + patch + recompile + negative/regression；blocking findings 0 or explicit HOLD [REQ:124,126,129,130] |  |
| T204 | T203 |  | fresh independent ABAR/FSAR ACCEPT on exact subject/digest；no self-review [REQ:124,126,129,130] |  |
| T205 | T204,T148,T149 |  | after E01-E12: Native Plan→Grant/Lease→effect→verify→Mission ACCEPTED E2E+idempotence；unattended resume/reconcile proven or honest boundary [REQ:124,126,129,130] |  |
| T206 | T205,T149 |  | full v1 engineering E01-E12 + manifest/secret scan/clean install/readback/rollback；GitHub push + remote readback verified [REQ:124,126,129,130] |  |
| T207 | T206 |  | final cleanup/hand-off；all CR_OPEN/limits/next steps recorded；no false release claim [REQ:124,126,129,130] |  |
| T208 | T207 |  | complete delivery package；state honest；single owner handoff [REQ:124,126,129,130] |  |
| T209 | T208 | Main | Committed baseline 1d64a46/426ca61/da459e5 與 r14 bundle 4e0ae298 凍結；dirty/untracked WIP 只列吸收清單且 preflight FAIL，不給完成信用 [REQ:135,146] | AC-AES-275,AC-AES-276 |
| T210 | T209 | PA-ASES Owner | 兩個 PA plugin build 內含 canonical src/pa_ases、runtime.json digest/version/build revision、完整 entrypoint；deterministic LF ZIP；installed-only 載入成功 [REQ:131,140] | AC-AES-229,AC-AES-230,AC-AES-256,AC-AES-257 |
| T211 | T210 | PA-ASES Owner | Production CLI/chain/compile 路徑委派 canonical *_v1 modules 並以 compiler_v1 做六 payload 驗證；舊影子模型移除或 deprecated，import-graph/receipt 可證 [REQ:134] | AC-AES-238,AC-AES-239,AC-AES-240 |
| T212 | T210,T211 | PA-ASES Owner | Installed package/entrypoint metadata、release receipt、artifact tests 與 PA status docs 證明無 workspace import 且 v1 module 完整；版本/hash 與證據一致 [REQ:131,140,142,143] | AC-AES-231,AC-AES-258,AC-AES-265 |
| T213 | T209 | CKRS Owner | CKRS production CLI 註冊並消費 knowledge_v1；runtime __version__ 與 plugin.json 0.8.0 一致；stale 0.6 斷言移除，version/capabilities 測試通過 [REQ:133] | AC-AES-235,AC-AES-236,AC-AES-237 |
| T214 | T213 | CKRS Owner | CKRS child builder 產生 unversioned canonical ZIP + deterministic manifest/receipt/report；runtime __version__=0.8.0；receipt 綁 source_commit/source_tree/release_tag v0.8.0/plugin_tree_sha256/plugin_manifest_sha256/release_artifact{path,sha256,bytes}；解壓 tree 與 plugin-dist LF policy 一致；install probe 使用 archive；CKRS status docs/VERSION 同步 [REQ:133,140,142] | AC-AES-237,AC-AES-256,AC-AES-257,AC-AES-258 |
| T215 | T211,T212,T214 | Main | 取得另行 Owner release grant 後從 child repo push 新 commit/immutable namespaced tags/Release assets，並以真實 git ls-remote 與實際 asset bytes 寫入 AES/evidence/r16/remote 與 remote-readback；未取得 grant 時只寫明示 HOLD_NO_RELEASE receipt，不得宣稱 published [REQ:141] | AC-AES-259,AC-AES-260,AC-AES-261 |
| T216 | T209 | AES Owner | Lock-pinned deterministic resolver 拒絕 stale 0.6/metadata/invalid env/ambiguous/corrupt root 與 ambient site-packages；同內容多 copy 可接受，正反/audit 測試通過 [REQ:132] | AC-AES-232,AC-AES-233,AC-AES-234 |
| T217 | T210,T216 | AES Owner | binding/doctor 讀實際 installed cache/marketplace，驗 child commit/tree/runtime hash/archive/release receipt；empty HOME/metadata/tampered fail-closed，最多 DEVELOPMENT_ONLY [REQ:138] | AC-AES-250,AC-AES-251,AC-AES-252 |
| T218 | T209 | Main | r14 130/208/228 snapshot 全保留且不改；active root DAG 歷史 T138-T149 收斂為 closure-only scope（指向 AMBP/r16/legacy-closure），additive r16 T209-T225 無 broad/overlap/owner-mix、明列 v1/tests、無 orphan；root/r16 active mirror 同步；overlap/越界 checker fail-closed [REQ:135,137] | AC-AES-241,AC-AES-242,AC-AES-243 |
| T219 | T218,T211,T212,T213,T214,T215 | Main | Append CR-INNER-CHAIN-CLOSURE-01 與 CR-CLOSURE-AMENDMENT-R16.tsv 指向存在 child canonical module/test/receipt、無 AES facade；MIRROR-SYNC 記錄 immutable r14 baseline+diffs 與 active root/r16 hash pairs；root/r16 README/CR 同步且不修改 r14 任何檔案 [REQ:136,137,142] | AC-AES-244,AC-AES-245,AC-AES-246,AC-AES-247,AC-AES-248,AC-AES-249 |
| T220 | T209,T218 | AES Owner | ADR/matrix/OWNERSHIP-BOUNDARY.json/capability-placement.json 明定 CEE/JIT/prefab 與六個 child capability 的單一 owner/consumer/import boundary；tests 拒 duplicate/unowned import [REQ:144] | AC-AES-268,AC-AES-269,AC-AES-270 |
| T221 | T210,T211,T213,T214,T216,T217,T220,T212,T215,T222 | AES Owner | Fail-closed release gate 檢查四元件 commit/tag/runtime/substance diff/consumer/tests/packages/install/readback；AES-only、version-only、cache-only、dirty WIP、self-report bypass 全 BLOCK [REQ:145] | AC-AES-271,AC-AES-272,AC-AES-273 |
| T222 | T210,T211,T212,T213,T214,T215,T216,T217 | AES Owner | Clean temp HOME/non-workspace cwd 安裝四 artifact，執行 AES facades 與 CKRS/PA production CLIs，loaded paths 僅 installed root；missing/stale/tampered fail [REQ:139,131,132,133,134,138,140,141] | AC-AES-253,AC-AES-254,AC-AES-255,AC-AES-229 |
| T223 | T209,T210,T211,T212,T213,T214,T216,T217,T218,T219,T220,T221,T222 | AES Owner | Required suite 覆蓋 16 REQ；committed HEAD baseline RED、fixed fixture GREEN、negative mutants FAIL；含 stale cache/missing PA/duplicate model/wide scope/mirror/docs drift/dirty WIP/self-report [REQ:143] | AC-AES-265,AC-AES-266,AC-AES-267,AC-AES-275 |
| T224 | T215,T218,T219,T222 | Main | AES 現行 docs 與 errata 同步 canonical v1/packaging/installed/版本/限制及 TEST_ENV_ONLY 邊界；CKRS/PA docs 已由 T214/T212 更新；不以 WIP/版本字串宣稱完成，歷史 bytes 不改 [REQ:142] | AC-AES-262,AC-AES-263,AC-AES-264 |
| T225 | T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224,T235,T236,T237,T238 | Main | Clean-branch 全量 replay：all AC pass、child suites/receipts/install/remote gate 齊全或明示 HOLD_NO_RELEASE；dirty WIP/missing grant 卻宣稱發布必 BLOCK；final receipt 由獨立 receiver/PA consume 可重算並標 TEST_ENV_ONLY [REQ:139,143,145,146] | AC-AES-271,AC-AES-273,AC-AES-274,AC-AES-276 |
| T226 | T209,T211,T143,T144,T145,T162,T163,T164,T165,T166,T167,T168,T169,T170,T171,T172,T173,T174,T175,T176,T178,T180,T183,T185 | PA-ASES Owner | PA OIRP 新增 trusted-pin 驗證入帳：IntentAnchor 全欄位、外部 evidence sha/locator/session/turn/speaker/quote 重算、required locators 覆蓋、append-only digest 與 legacy 降級；self-consistent forged evidence、偽造 Owner explicit 與缺少 current locator fail-closed；輸出 named errors 與 TEST_ENV_ONLY receipt [REQ:147] | AC-AES-277,AC-AES-278,AC-AES-279 |
| T227 | T211,T226 | PA-ASES Owner | 新增 IntentAtom/IntentProjection 與 loss ledger validator；PRESERVED 必須精確等於 quote 按序串接，非 PRESERVED 必備 loss_descriptor、完整 drift_codes、Owner authority 與 semantic review；compiler PACK01/02 保留全原文並附 atom/projection 對應；legacy 無 ledger 僅 read-only [REQ:148] | AC-AES-280,AC-AES-281,AC-AES-282 |
| T228 | T226,T227,T143,T162,T163,T164,T165,T167,T168,T169,T170,T171,T172,T173,T211 | PA-ASES Owner | compiler_v1.validate_bundle_v1 驗 ledger ref/digest 與 PACK01/02 projection coverage；新增 semantic_delta 比對 requirements/AC/turns/non_goals/atoms/projections，same-ID 語意改寫、缺 task/AC mapping、affected cases empty 均 named fail；REVISE 必須重編並記錄 base/new digest [REQ:148,149] | AC-AES-280,AC-AES-281,AC-AES-282,AC-AES-283,AC-AES-284,AC-AES-285 |
| T229 | T227,T03,T06,T14,T21,T24,T29,T31,T41,T42,T52,T109,T139,T140,T163,T175,T188,T189,T195 | AES Owner | validate_goal_card 強制 ledger digest、projection id 與 objective exact text；PlanRevision/TaskSpec 保存 ledger/projection/delta digest 與 stale 化；ResearchRequest 需 projection 或明示 derived_from 加 loss/authority；缺欄位 fail 或 legacy only [REQ:150] | AC-AES-286,AC-AES-287,AC-AES-288 |
| T230 | T213,T227,T141,T142,T150,T151,T152,T153,T154,T155,T156,T157,T158,T159,T160,T161 | CKRS Owner | CKRS production knowledge CLI/knowledge_v1/r5_contracts 消費 PA ledger JSON schema；quote/span/sha 對 raw bytes fail-closed；semantic_pass 不由結構或 caller flag 強制 true，保留 NOT_PERFORMED/INSUFFICIENT 與 basis；store append-only 防覆寫、跨 process 可讀、無 import PA [REQ:152] | AC-AES-292,AC-AES-293,AC-AES-294 |
| T231 | T217,T226,T228,T229,T06,T09,T15,T21,T22,T29,T35,T55,T57,T58,T73,T75,T85,T86,T89,T92,T106,T107,T110,T138,T139,T140,T148,T152,T156,T159,T161,T172,T178,T182,T186,T188,T189,T191,T192,T193,T194,T195,T197,T204,T205 | AES Owner | full_scope/stages_v1/cli/research_adapter 綁 intent ledger 並新增 Review intent_fidelity 軸、doctor VALID/UNVERIFIED_LEGACY/FAIL、HandoffIntentCapsule 自足驗證；link-only、capsule mismatch、orphan MUST 全 fail；legacy 不得產生新 ACCEPTED [REQ:150,151] | AC-AES-286,AC-AES-287,AC-AES-288,AC-AES-289,AC-AES-290,AC-AES-291 |
| T232 | T226,T227,T228,T230,T234,T09,T18,T21,T26,T27,T29,T38,T41,T42,T53,T55,T57,T58,T59,T60,T61,T62,T67,T72,T73,T75,T76,T77,T82,T103,T117 | AES Owner | 建立 required intent-fidelity regression suite 與 fixtures：覆蓋 6 baseline RED probes、19 exact-error-set mutants、owner-authorized lossy positive control 與 verified roundtrip positive；新增 147/148/149/152/153/155 的 v1 positive/negative tests，0 skip，不改 Oracle；baseline 仍 RED、fixed fixture GREEN [REQ:147,148,149,152,153,155] | AC-AES-277,AC-AES-278,AC-AES-280,AC-AES-281,AC-AES-283,AC-AES-284,AC-AES-292,AC-AES-293,AC-AES-295,AC-AES-296,AC-AES-301,AC-AES-302 |
| T233 | T229,T231,T232 | AES Owner | installed-only clean HOME/non-workspace E2E：四 artifact 安裝、AES facade/PA/CKRS CLI、intent roundtrip 到 handoff 新 session 讀回、loaded __file__ 皆 installed root；r14/r15 legacy 僅 UNVERIFIED_LEGACY/HOLD，不改歷史；無 grant 為 HOLD_NO_RELEASE；receipt TEST_ENV_ONLY [REQ:154] | AC-AES-298,AC-AES-299,AC-AES-300 |
| T234 | T226,T227,T228,T211 | PA-ASES Owner | PA intent schema 相容矩陣四格與 migration command/receipt；缺 raw evidence 只 CANDIDATE_MIGRATED_NEEDS_OWNER/UNVERIFIED_LEGACY；old reader 標 intent_binding_ignored=true 並降 ceiling；migration roundtrip 與 rollback 驗證 baseline RED/fixed GREEN [REQ:155] | AC-AES-301,AC-AES-302,AC-AES-303 |
| T235 | T230,T232,T233,T234,T21,T29,T107,T140,T188,T209,T210,T211,T212,T213,T214,T215,T216,T217,T218,T219,T220,T221,T222,T223,T224 | AES Owner | Owner decision/freeze provenance 與 15 類 final audit：治理欄位分離 Owner explicit、AI proposal、reviewer inference，lossy/freeze/release 需 Owner decision；衝突、重複 authority、未知 owner 須 HOLD；final audit 覆蓋 10 REQ→task→workstream→3 AC 與 15 類自檢、r14/r15 immutability、planned status 誠實，輸出可重算 receipt [REQ:156 + r16 final audit] | AC-AES-279,AC-AES-282,AC-AES-285,AC-AES-288,AC-AES-291,AC-AES-294,AC-AES-297,AC-AES-300,AC-AES-303,AC-AES-304,AC-AES-305,AC-AES-306 |
| T236 | T235 | Main | 建立 additive AMBP r17：r14/r16 immutable、r17 revision/refs/10 Owner anchors、r16 RCA/plan/CR 證據整合、12→21 drift 修正、r17 authorization/CR whitelist、R17-MIRROR-SYNC 與完整 159/238/315 血緣；原 156/235/306 與 78 planned AC 不改寫。 [REQ:158,159] | AC-AES-307,AC-AES-308,AC-AES-309,AC-AES-313,AC-AES-314,AC-AES-315 |
| T237 | T236 | AES Owner | validate_r17.py 以 r14/r16 tree pins、evidence/source/attachments hashes、trusted anchor pin、bundle metadata parity、oracle exact case parity、全需求 trace parity 關閉 6 個 false-green；negative mutants 覆蓋全部新拒絕路徑；pytest 正反 audit 實際通過。 [REQ:157] | AC-AES-310,AC-AES-311,AC-AES-312 |
| T238 | T237 | Main | 完成 fresh independent review ACCEPT 0 blocking、secret scan 0、canonical deliverable/manifest、push ambp-r17-20261225 與 git ls-remote/remote bytes readback；無 release grant 明示 HOLD_NO_RELEASE。 [REQ:159] | AC-AES-313,AC-AES-314,AC-AES-315 |
